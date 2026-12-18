from __future__ import annotations

import json
from collections import Counter

import numpy as np
import pytest
from fastapi.testclient import TestClient

from discern import model
from discern.api.app import app
from discern.decision import Predictor
from discern.grammar import classify, valid_mutation
from discern.importers import detect_and_parse_upload, hgvs_to_garc
from discern.label_shift import estimate_prevalence_mlls
from discern.mechanism import _is_homopolymer
from discern.panels import audit_sample_panel, compute_cohort_panel_coverage
from discern.research import UploadError


@pytest.mark.parametrize("suffix", ["1_ins_1", "12_del_1"])
def test_numeric_length_indel_is_not_synonymous(suffix):
    assert valid_mutation(suffix)
    flags = classify(suffix)
    assert flags["is_indel"]
    assert not flags["IS_SYN"]


def test_no_change_notation_stays_synonymous():
    assert valid_mutation("M15=")
    assert classify("M15=")["IS_SYN"]
    assert classify("a-11a")["IS_SYN"]
    assert classify("M15Z")["IS_NULL"]


def test_hgvs_deletion_preserves_range_without_stated_bases():
    assert hgvs_to_garc("c.3_5del") == "3_del_3"
    assert not valid_mutation(hgvs_to_garc("c.5_3del"))
    assert not valid_mutation(hgvs_to_garc("c.3_5delA"))


def test_protein_frameshift_gets_a_field_level_error():
    payload = b"gene,change,freq\nRv0678,p.Gln22fs,0.8\n"
    with pytest.raises(UploadError) as error:
        detect_and_parse_upload(payload)
    assert (error.value.code, error.value.line, error.value.column) == (
        "nucleotide_change_required", 2, "mutation",
    )


def test_vendor_validation_preserves_line_after_an_ignored_record():
    payload = b"gene,change,freq\nother,p.Ala2Val,0.5\nRv0678,c.5_3del,0.8\n"
    with pytest.raises(UploadError) as error:
        detect_and_parse_upload(payload)
    assert (error.value.code, error.value.line, error.value.column) == ("invalid_profile", 3, "mutation")


def test_equivalent_spelling_uses_the_same_live_evidence():
    predictor = Predictor()
    variant = {"gene": "Rv0678", "mutation": "192_ins_g", "frs": 0.5}
    alias = {**variant, "mutation": "198_ins_g"}
    canonical = predictor.predict([variant])
    result = predictor.predict([alias, variant])
    assert result["call"] == canonical["call"]
    assert result["model"] == canonical["model"]
    assert result["evidence"] == canonical["evidence"]


def test_live_promoter_evidence_uses_a_signed_position():
    result = Predictor().predict([{"gene": "Rv0678", "mutation": "c-11a", "frs": 1}])
    assert result["evidence"][0]["pos"] == -11


def test_vendor_intake_tracks_discarded_rows_and_keeps_lineage():
    data = {
        "id": "v3-metadata",
        "main_lin": "lineage2",
        "sublin": "lineage2.2.1",
        "dr_variants": [{"gene": "unrelated", "change": "p.Ala2Val", "freq": 0.5}],
        "other_variants": [],
    }
    parsed = detect_and_parse_upload(json.dumps(data).encode())
    assert parsed["rows"] == []
    assert parsed["metadata"] == {"lineage": "lineage2", "sublineage": "lineage2.2.1"}
    assert parsed["row_accounting"] == {"input": 1, "retained": 0, "outside_target_genes": 1}
    with TestClient(app) as client:
        response = client.post("/review", data={"csv": json.dumps(data)})
    assert response.status_code == 200
    assert "lineage2.2.1" in response.text


def test_json_request_accepts_supported_panel_and_rejects_unknown_panel():
    with TestClient(app) as client:
        result = client.post("/predict", json={"variants": [], "assay": "deeplex_myc_tb"})
        invalid = client.post("/predict", json={"variants": [], "assay": "invented"})
    assert result.status_code == 200
    assert result.json()["panel_audit"]["assay_key"] == "deeplex_myc_tb"
    assert invalid.status_code == 422
    assert "invented" not in invalid.text


def test_panel_detection_limit_is_independent_of_scoring_floor():
    result = audit_sample_panel(
        [{"gene": "Rv0678", "mutation": "M146T", "frs": 0.05}],
        "deeplex_myc_tb",
    )
    assert result["gene_status"]["Rv0678"] == "mutated"


def test_panel_ignores_uncovered_and_synonymous_rows_for_lod_warning():
    rows = [
        {"gene": "atpE", "mutation": "M15V", "frs": 0.02},
        {"gene": "Rv0678", "mutation": "M15M", "frs": 0.02},
    ]
    assert "BELOW_PANEL_LOD" not in audit_sample_panel(rows, "deeplex_myc_tb")["warnings"]


def test_cohort_panel_does_not_credit_uncovered_multi_gene_isolates():
    counts = Counter({
        frozenset({"Rv0678"}): 2,
        frozenset({"atpE", "pepQ"}): 3,
        frozenset(): 5,
    })
    result = compute_cohort_panel_coverage(frozenset({"Rv0678"}), counts)
    assert result["known_locus_sensitivity"] == 0.4
    assert result["overall_sensitivity_upper_bound"] == 0.2


def test_repeat_quality_uses_the_same_case_for_sequence_and_edit():
    assert _is_homopolymer("TAAAT", 3, 1, "a")
    assert _is_homopolymer("taaat", 3, 1, "A")
    assert not _is_homopolymer("TACGT", 2, 1, "a")


@pytest.mark.parametrize("modifier", [
    {"gene": "mmpL5", "mutation": "141_del_3", "frs": 1.0},
    {"gene": "mmpL5", "mutation": "-2_ins_1", "frs": 1.0},
    {"gene": "mmpS5", "mutation": "A10!", "frs": 1.0},
])
def test_unverified_modifier_does_not_defer_an_independent_catalogue_call(modifier):
    predictor = Predictor()
    result = predictor.predict([{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}, modifier])
    assert result["call"] == "R"
    assert not result["tier_a"].get("epistatic_veto_applied")


def test_threshold_report_exposes_risk_between_conflicting_thresholds():
    p = np.array([0.01, 0.02, 0.05, 0.05, 0.09])
    y = np.array([0, 1, 0, 1, 1])
    t_bin = np.array([0.02, 0.02, 0.02, 0.06, 0.02])
    lo = np.full(5, 0.05)
    assert model.inversion_band(p, y, t_bin, lo) == {"n": 2, "n_resistant": 1, "npv": 0.5}


def test_prevalence_floor_is_not_reported_as_a_usable_estimate():
    result = estimate_prevalence_mlls(np.full(50, 0.01), 0.1, n_bootstrap=2)
    assert result["status"] == "boundary"
    assert result["boundary_collapse"] is True
    assert result["usable_for_prefill"] is False


def test_anchored_estimate_is_interior_and_preserves_raw_collapse_warning():
    result = estimate_prevalence_mlls(np.full(50, 0.01), 0.1, n_bootstrap=2, beta_anchor=True)
    assert result["status"] == "estimated"
    assert 0.001 < result["pi_hat"] < 0.1
    assert result["boundary_collapse"] is True
    assert result["usable_for_prefill"] is False


def test_queue_budget_counts_unique_tests_above_the_zero_test_baseline():
    from discern import voi

    profiles = {"baseline": ("a",), "test": ("b", "c"), "neighbor": ("b",)}
    counts = {"a": (3, 3), "b": (2, 2), "c": (1, 0)}
    labels = {"test": 1}  # Other cases must not have their labels opened.
    result = voi.test_budget_summary(profiles, ["baseline", "test", "test", "neighbor"], counts, labels, 1)
    assert result == {"baseline": 1, "tested": 1, "new_unretested": 1, "unresolved": 0}


def test_catalogue_audit_identity_survives_checkout_line_endings(tmp_path):
    from discern import catalogue

    linux = tmp_path / "linux.csv"
    windows = tmp_path / "windows.csv"
    linux.write_bytes(b"MUTATION,PREDICTION\nA1B,U\n")
    windows.write_bytes(b"MUTATION,PREDICTION\r\nA1B,U\r\n")
    assert catalogue.catalogue_digest(linux) == catalogue.catalogue_digest(windows)
    windows.write_bytes(b"MUTATION,PREDICTION\r\nA1B,R\r\n")
    assert catalogue.catalogue_digest(linux) != catalogue.catalogue_digest(windows)
