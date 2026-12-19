from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from discern import model
from discern.api.app import app, parse_upload
from discern.catalogue import apply_catalogue
from discern.decision import Predictor
from discern.domains import build_domain_track
from discern.grammar import classify, mutation_position, valid_mutation
from discern.importers import detect_and_parse_upload, hgvs_to_garc
from discern.indel_canon import RV0678_CDS, apply_garc
from discern.label_shift import estimate_prevalence_mlls
from discern.mechanism import _is_homopolymer, annotate_unlisted_truncation
from discern.panels import audit_sample_panel, compute_cohort_panel_coverage
from discern.research import Archive, UploadError


def veto_driver(predictor: Predictor) -> str:
    """An audited Rv0678 truncation that the frozen catalogue grades Resistant."""
    name = next(name for name in sorted(predictor.veto_high_conf) if predictor._call_variant(name, 1.0) == "R")
    return name.split("@", 1)[1]


@pytest.mark.parametrize("suffix", ["1_ins_1", "141_ins_1", "12_del_1", "25_del_2"])
def test_numeric_length_indel_is_not_synonymous(suffix):
    assert valid_mutation(suffix)
    flags = classify(suffix)
    assert flags["is_indel"]
    assert not flags["IS_SYN"]


def test_no_change_notation_stays_synonymous():
    assert valid_mutation("M15=")
    assert classify("M15=")["IS_SYN"]
    for suffix in ("a-11a", "c-11c"):
        assert valid_mutation(suffix)
        flags = classify(suffix)
        assert not flags["IS_SYN"]
        assert flags["is_prom"]
    assert classify("M15Z")["IS_NULL"]


def test_promoter_import_keeps_row_and_accounts_for_out_of_scope_row():
    payload = b"gene,change,freq\nRv0678,c-11c,0.5\nunrelated,p.Ala2Val,0.5\n"
    parsed = detect_and_parse_upload(payload)

    assert [row["mutation"] for row in parsed["rows"]] == ["c-11c"]
    accounting = parsed["row_accounting"]
    assert accounting["input"] == accounting["retained"] + accounting["outside_target_genes"]
    assert accounting == {"input": 2, "retained": 1, "outside_target_genes": 1}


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


# --- B4: reference-derived annotation for Rv0678 truncations the archive does not list -------------------------


def _truncation_card(predictor: Predictor, mutation: str, frs: float = 1.0) -> tuple[dict, dict]:
    result = predictor.predict([{"gene": "Rv0678", "mutation": mutation, "frs": frs}])
    return result, result["evidence"][0]


def _catalogue_only_predictor() -> Predictor:
    """The annotation never grades a variant, so this check holds the optional loss-of-function rule (D030, D032)
    off; the rule's own behaviour is tested in test_lof_rule.py."""
    predictor = Predictor()
    predictor.lof_rule = False
    return predictor


def test_unlisted_stop_gets_a_reference_derived_annotation_and_no_grade():
    result, card = _truncation_card(_catalogue_only_predictor(), "F100!")  # residue 100 of Rv0678 is Phe
    assert card["annotation_status"] == "reference_derived"
    assert card["lof_annotation"]["annotation_source"] == "reference_derived"
    assert (card["lof_annotation"]["type"], card["lof_annotation"]["first_stop_aa"]) == ("stop", 100)
    assert card["lof_annotation"]["region"] == "mid"
    assert result["call"] == "U"  # the frozen catalogue still supplies the only grade
    assert not result["tier_a"].get("epistatic_veto_applied")


@pytest.mark.parametrize("mutation", ["A100!", "F200!", "300_ins_1", "-5_ins_a", "500_indel"])
def test_unresolvable_truncation_stays_an_unverified_observation(mutation):
    result, card = _truncation_card(Predictor(), mutation)  # rule ON: an unverifiable name must still not become R
    assert card["lof_annotation"] is None
    assert card["annotation_status"].startswith("unverified_")
    assert result["call"] != "R"


def test_unlisted_frameshift_is_derived_from_the_reference_sequence():
    _, card = _truncation_card(Predictor(), "300_ins_a")
    assert card["annotation_status"] == "reference_derived"
    assert card["lof_annotation"]["type"] == "frameshift"
    assert card["lof_annotation"]["first_stop_aa"] == 106


def test_deletion_must_match_the_reference_bases():
    stated = RV0678_CDS[149:152].lower()
    assert annotate_unlisted_truncation(RV0678_CDS, f"150_del_{stated}")["type"] == "inframe_indel"
    wrong = "t" if stated[0] != "t" else "a"
    assert annotate_unlisted_truncation(RV0678_CDS, f"150_del_{wrong}{stated[1:]}") is None
    assert annotate_unlisted_truncation(RV0678_CDS, "9999_del_a") is None


def test_derived_annotation_reproduces_every_archived_annotation():
    archived = pd.read_csv("models/lr_mechanism/lof_effects.csv")
    resolved = 0
    for row in archived.itertuples():
        derived = annotate_unlisted_truncation(RV0678_CDS, row.MUT.split("@", 1)[1])
        if derived is None:  # names that carry no sequence, such as 138_indel or del_1.0
            continue
        resolved += 1
        assert (derived["type"], derived["first_stop_aa"], derived["region"], derived["late_preserved"]) == (
            row.type, row.first_stop_aa, row.region, row.late_preserved), row.MUT
    assert resolved >= 138


def test_late_derived_truncation_reaches_the_interpretation_note():
    result, _ = _truncation_card(Predictor(), "G162!")  # residue 162 of Rv0678 is Gly
    assert any("Late Rv0678 truncation" in note for note in result["clinical_reflex"])


def test_derived_annotation_cannot_extend_the_audited_downgrade(monkeypatch):
    predictor = Predictor()
    monkeypatch.setattr(predictor, "_call_variant", lambda *_: "R")  # grade an unlisted truncation as R
    result = predictor.predict([
        {"gene": "Rv0678", "mutation": "300_ins_a", "frs": 1.0},
        {"gene": "mmpL5", "mutation": "A10!", "frs": 1.0},
    ])
    assert "Rv0678@300_ins_a" not in predictor.veto_high_conf
    assert result["call"] == "R"
    assert not result["tier_a"].get("epistatic_veto_applied")


def test_card_flag_follows_the_audited_set_not_the_pinned_annotation_file():
    predictor = Predictor()
    homopolymer = predictor.lof_effects["Rv0678@141_ins_c"]
    assert homopolymer["high_conf"] is False
    assert predictor.lof_effects[f"Rv0678@{veto_driver(predictor)}"]["high_conf"] is True


# --- B2, B3, N1: modifier safeguards ---------------------------------------------------------------------------


def test_mmps5_loss_is_reported_but_never_acts_like_the_veto():
    predictor = Predictor()
    driver = [{"gene": "Rv0678", "mutation": veto_driver(predictor), "frs": 1.0}]
    with_s5 = predictor.predict(driver + [{"gene": "mmpS5", "mutation": "A10!", "frs": 1.0}])
    without = predictor.predict(driver)
    assert "INVESTIGATIONAL_MODIFIER" in with_s5["warnings"]
    assert "PUMP_DAMAGE_MODIFIER" not in with_s5["warnings"]
    assert with_s5["call"] == without["call"] == "R"
    assert not with_s5["tier_a"].get("epistatic_veto_applied")
    assert with_s5["model"] == without["model"]


@pytest.mark.parametrize(("modifier", "downgrades"), [
    ({"gene": "mmpL5", "mutation": "A10!", "frs": 1.0}, True),
    ({"gene": "mmpL5", "mutation": "del_1.0", "frs": 1.0}, True),
    ({"gene": "mmpL5", "mutation": "A10!", "frs": 0.85}, False),  # unaffected cells could exceed the floor
    ({"gene": "mmpL5", "mutation": "A965!", "frs": 1.0}, False),  # beyond the 964-residue protein
    ({"gene": "mmpL5", "mutation": "500_ins_a", "frs": 1.0}, False),  # frame and repeat context unverified
    ({"gene": "mmpL5", "mutation": "A10!", "frs": 0.05}, False),  # below the scoring floor
])
def test_modifier_eligibility_boundaries(modifier, downgrades):
    predictor = Predictor()
    result = predictor.predict([{"gene": "Rv0678", "mutation": veto_driver(predictor), "frs": 1.0}, modifier])
    assert bool(result["tier_a"].get("epistatic_veto_applied")) is downgrades
    assert result["call"] == ("U" if downgrades else "R")  # a downgrade is R to U, never S


def test_downgrade_is_not_offered_without_pump_gene_coverage():
    predictor = Predictor()
    result = predictor.predict(
        [{"gene": "Rv0678", "mutation": veto_driver(predictor), "frs": 1.0},
         {"gene": "mmpL5", "mutation": "A10!", "frs": 1.0}],
        assay="deeplex_myc_tb",
    )
    assert result["call"] == "R"
    assert "EPISTATIC_VETO_BLIND" in result["warnings"]


def test_only_a_scored_atpe_missense_blocks_the_downgrade():
    predictor = Predictor()
    pair = [{"gene": "Rv0678", "mutation": veto_driver(predictor), "frs": 1.0},
            {"gene": "mmpL5", "mutation": "A10!", "frs": 1.0}]
    other = predictor.predict(pair + [{"gene": "atpE", "mutation": "c-11a", "frs": 1.0}])
    assert other["tier_a"]["epistatic_veto_applied"] is True
    unscored = predictor.predict(pair + [{"gene": "atpE", "mutation": "A63P", "frs": 0.05}])
    assert unscored["tier_a"]["epistatic_veto_applied"] is True
    missense = predictor.predict(pair + [{"gene": "atpE", "mutation": "A63P", "frs": 1.0}])
    assert not missense["tier_a"].get("epistatic_veto_applied")
    assert missense["call"] == "R"


# --- B1: one canonical identity for the live path and the evidence lookup --------------------------------------


def test_evidence_endpoint_accepts_an_equivalent_spelling():
    with TestClient(app) as client:
        canonical = client.get("/evidence/Rv0678/192_ins_g")
        alias = client.get("/evidence/Rv0678/198_ins_g")
        missing = client.get("/evidence/Rv0678/999_ins_g")
    assert canonical.status_code == alias.status_code == 200
    assert alias.json()["variant"] == canonical.json()["variant"] == "Rv0678@192_ins_g"
    assert alias.json()["requested"] == "Rv0678@198_ins_g"
    assert "requested" not in canonical.json()
    assert missing.status_code == 404


def test_conflicting_curated_spellings_stay_ambiguous_and_are_referred(monkeypatch):
    predictor = Predictor()
    sequence = apply_garc(RV0678_CDS, "198_ins_g")
    monkeypatch.setattr(predictor, "ambiguous_indels", {sequence})
    assert predictor.canonical_mutation("Rv0678", "198_ins_g") == ("198_ins_g", True)
    result = predictor.predict([{"gene": "Rv0678", "mutation": "198_ins_g", "frs": 1.0}])
    assert result["call"] == "U"
    assert "AMBIGUOUS_VARIANT_REPRESENTATION" in result["warnings"]
    assert result["evidence"][0]["variant"] == "Rv0678@198_ins_g"


# --- B6: lineage metadata -------------------------------------------------------------------------------------


def test_mixed_lineage_is_preserved_exactly_as_reported():
    data = {"id": "mixed", "main_lin": "lineage1;lineage2", "sublin": "lineage1.2.1;lineage2.2.1",
            "dr_variants": [], "other_variants": []}
    parsed = detect_and_parse_upload(json.dumps(data).encode())
    assert parsed["metadata"] == {"lineage": "lineage1;lineage2", "sublineage": "lineage1.2.1;lineage2.2.1"}


@pytest.mark.parametrize("fields", [{}, {"main_lin": None, "sublin": ""}, {"main_lin": "<script>", "sublin": 4}])
def test_missing_or_unsafe_lineage_is_left_out(fields):
    data = {"id": "unknown", "dr_variants": [], "other_variants": [], **fields}
    assert detect_and_parse_upload(json.dumps(data).encode())["metadata"] == {}


def test_lineage_metadata_alone_changes_neither_call_nor_score():
    predictor = Predictor()
    variants = [{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}]
    plain = predictor.predict(variants)
    tagged = predictor.predict(variants, metadata={"lineage": "lineage2", "sublineage": "lineage2.2.1"})
    assert tagged["sample_metadata"] == {"lineage": "lineage2", "sublineage": "lineage2.2.1"}
    assert (tagged["call"], tagged["model"], tagged["warnings"]) == (plain["call"], plain["model"], plain["warnings"])


# --- B9: assay precedence --------------------------------------------------------------------------------------

DEEPLEX_EXPORT = b"gene name,variant,variant frequency (%)\nRv0678,c.141_142insC,95\n"


@pytest.fixture(scope="module")
def archive() -> Archive:
    return Archive(Path("."))


@pytest.mark.parametrize(("form_assay", "expected"), [("wgs", "deeplex_myc_tb"), ("ampore_tb", "ampore_tb")])
def test_form_choice_beats_vendor_inference_unless_it_is_the_default(archive, form_assay, expected):
    samples, _, archived = parse_upload(DEEPLEX_EXPORT, form_assay, archive)
    assert not archived
    assert {sample["assay"] for sample in samples.values()} == {expected}


def test_assay_column_in_a_file_beats_the_form_choice(archive):
    payload = b"sample_id,gene,mutation,frs,assay\nS1,Rv0678,141_ins_c,1,deeplex_xl\n"
    samples, _, _ = parse_upload(payload, "ampore_tb", archive)
    assert samples["S1"]["assay"] == "deeplex_xl"


@pytest.mark.parametrize("payload", [
    b"sample_id,gene,mutation,frs,assay\nS1,Rv0678,141_ins_c,1,invented\n",
    b"sample_id,gene,mutation,frs,assay\nS1,Rv0678,141_ins_c,1,deeplex_xl\nS1,Rv0678,M146T,1,ampore_tb\n",
])
def test_unknown_or_conflicting_assay_in_a_file_gets_a_typed_error(archive, payload):
    with pytest.raises(UploadError) as error:
        parse_upload(payload, "wgs", archive)
    assert error.value.column in {"assay"}


# --- B10: panel findings below the scoring floor ---------------------------------------------------------------


def test_panel_reported_finding_below_the_scoring_floor_is_labelled_not_scored():
    predictor = Predictor()
    result = predictor.predict([{"gene": "Rv0678", "mutation": "M146T", "frs": 0.05}], assay="deeplex_myc_tb")
    audit = result["panel_audit"]
    assert result["call"] == "S"
    assert audit["gene_status"]["Rv0678"] == "mutated_below_scoring_floor"
    assert audit["below_scoring_floor"] == ["Rv0678"]
    assert "PANEL_FINDING_BELOW_SCORING_FLOOR" in result["warnings"]
    scored = predictor.predict([{"gene": "Rv0678", "mutation": "M146T", "frs": 0.12}], assay="deeplex_myc_tb")
    assert scored["panel_audit"]["gene_status"]["Rv0678"] == "mutated"
    assert "PANEL_FINDING_BELOW_SCORING_FLOOR" not in scored["warnings"]


def test_gene_with_a_scored_variant_is_not_relabelled():
    rows = [{"gene": "Rv0678", "mutation": "M146T", "frs": 0.05}, {"gene": "Rv0678", "mutation": "141_ins_c", "frs": 0.5}]
    audit = audit_sample_panel(rows, "deeplex_myc_tb", scoring_floor=0.1)
    assert audit["gene_status"]["Rv0678"] == "mutated"
    assert audit["below_scoring_floor"] == []


def test_scoring_floor_is_optional_and_never_applies_to_whole_genome_input():
    row = [{"gene": "Rv0678", "mutation": "M146T", "frs": 0.05}]
    assert audit_sample_panel(row, "deeplex_myc_tb")["gene_status"]["Rv0678"] == "mutated"
    wgs = audit_sample_panel(row, "wgs", scoring_floor=0.1)
    assert wgs["gene_status"]["Rv0678"] == "below_detection_limit"
    assert "PANEL_FINDING_BELOW_SCORING_FLOOR" not in wgs["warnings"]


def test_result_page_explains_a_reported_but_unscored_finding():
    with TestClient(app) as client:
        form = {"csv": "sample_id,gene,mutation,frs\nU1,Rv0678,M146T,0.05\n", "assay": "deeplex_myc_tb"}
        page = client.post("/review", data=form, follow_redirects=True)
    assert page.status_code == 200
    assert "Reported, not scored" in page.text
    assert "scoring threshold" in page.text


# --- B12: signed coordinates -----------------------------------------------------------------------------------


@pytest.mark.parametrize(("suffix", "position"), [
    ("c-11a", -11), ("R50Q", 50), ("Q131!", 131), ("141_ins_c", 141), ("-5_ins_a", -5), ("del_1.0", None),
])
def test_one_signed_position_convention(suffix, position):
    assert mutation_position(suffix) == position


def test_domain_track_keeps_the_upstream_sign():
    assert build_domain_track("Rv0678", "c-11a")["nt_pos"] == -11


# --- B14: deliberate error-handling asymmetry ------------------------------------------------------------------


def test_historical_benchmark_treats_a_catalogue_exception_as_susceptible():
    class Broken:
        def predict(self, _variant):
            raise RuntimeError("catalogue unavailable")

    samples = pd.DataFrame({"UNIQUEID": ["a", "b"]})
    mutations = pd.DataFrame({"UNIQUEID": ["a"], "GENE": ["Rv0678"], "MUT": ["Rv0678@M146T"], "FRSf": [1.0],
                              "IS_SYN": [False], "IS_NULL": [False]})
    assert list(apply_catalogue(Broken(), samples, mutations)) == ["S", "S"]


def test_live_endpoint_refers_instead_of_guessing_when_the_catalogue_fails(monkeypatch):
    def unavailable(_variant):
        raise RuntimeError("private detail")

    with TestClient(app) as client:
        monkeypatch.setattr(client.app.state.predictor, "rc", SimpleNamespace(predict=unavailable))
        response = client.post("/predict", json={"variants": [{"gene": "Rv0678", "mutation": "141_ins_c"}]})
    body = response.json()
    assert response.status_code == 200
    assert (body["call"], "CATALOGUE_EVALUATION_FAILED" in body["warnings"]) == ("U", True)
    assert body["banner"]
    assert "private detail" not in response.text


# --- N3: both threshold views of the inverted band -------------------------------------------------------------


def test_production_threshold_band_reproduces_the_specification_counts():
    oof = pd.read_parquet("results/oof_predictions.parquet")
    production = json.loads(Path("models/lr_model/metadata.json").read_text(encoding="utf-8"))["thresholds"]
    band = model.inversion_band(oof.p, oof.y, production["t_bin"], production["lo"])
    assert (band["n"], band["n_resistant"]) == (157, 24)
    assert band["npv"] == pytest.approx(1 - 24 / 157)


def test_empty_inverted_band_has_no_npv():
    assert model.inversion_band([0.5], [1], 0.05, 0.02) == {"n": 0, "n_resistant": 0, "npv": None}
