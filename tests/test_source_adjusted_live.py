"""The source-adjusted model as a live option (docs/DECISIONS.md D033, E41).

It must be off by default (it does not meet D013), leave the golden artefacts and outputs alone when off, and change
only the probability, its reference prevalence, the queue-rank scale and the MODEL_DISAGREES cut-offs when on.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml
from fastapi.testclient import TestClient

from discern.api.app import app
from discern.decision import Predictor
from discern.model import score

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models/lr_model"
C11A = [{"gene": "Rv0678", "mutation": "c-11a", "frs": 1.0}]


def _predictor(tmp_path: Path, on: bool) -> Predictor:
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    config["enhanced"]["source_adjusted_model"] = on
    path = tmp_path / f"config_{'on' if on else 'off'}.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return Predictor(config_path=path)


@pytest.fixture(scope="module")
def pair(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("m1")
    return _predictor(tmp, False), _predictor(tmp, True)


@pytest.fixture(scope="module")
def cohort():
    table = pd.read_csv(ROOT / "demo/synthetic_cohort.csv")
    return {sid: [{"gene": r.gene, "mutation": r.mutation, "frs": float(r.frs)} for r in rows.itertuples()]
            for sid, rows in table.groupby("sample_id")}


@pytest.fixture(scope="module")
def results(pair, cohort):
    off, on = pair
    return ({sid: off.predict(v, sample_id=sid) for sid, v in cohort.items()},
            {sid: on.predict(v, sample_id=sid) for sid, v in cohort.items()})


# ---------------------------------------------------------------- the switch and the artefacts
def test_the_switch_is_off_by_default_and_the_default_predictor_is_golden():
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    assert config["enhanced"]["source_adjusted_model"] is False
    default = Predictor()
    assert default.m1 is None and default.pi_tr == pytest.approx(866 / 11868) and default.th["hi"] == pytest.approx(0.7273)


def test_the_artefact_records_that_d013_is_not_met_and_that_the_golden_file_is_untouched():
    meta = json.loads((MODELS / "bdq_lr_m1.json").read_text(encoding="utf-8"))
    assert meta["default"] == "off" and meta["d013"]["met"] is False
    assert meta["golden_artefact_sha256"] == hashlib.sha256((MODELS / "bdq_lr.joblib").read_bytes()).hexdigest()


def test_a_missing_artefact_fails_loudly_with_the_build_command(tmp_path):
    copy = tmp_path / "models/lr_model"
    shutil.copytree(MODELS, copy, ignore=shutil.ignore_patterns("bdq_lr_m1.*"))
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    config["enhanced"]["source_adjusted_model"] = True
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="e41_source_adjusted_live"):
        Predictor(models_dir=copy, config_path=tmp_path / "config.yaml")


# ---------------------------------------------------------------- switch off: exactly the golden model
def test_switch_off_scores_with_the_golden_artefact(pair):
    off, _on = pair
    result = off.predict(C11A, sample_id="C11")
    assert off.m1 is None and "model_variant" not in result["versions"]
    from discern.features import design, sample_tables
    mdf = off._mutation_rows(C11A, "C11")
    core, a = sample_tables(mdf, ["C11"], off.art["frs_min"], tuple(off.art["dbd"]))
    _raw, p = score(off.art["final"], off.art["platt"], design(core, a, off.vocab, "F2").values)
    assert result["model"]["probability_train_prevalence"] == pytest.approx(float(p[0]))


# ---------------------------------------------------------------- switch on: what changes and what does not
def _other_warnings(result: dict) -> list[str]:
    return sorted(w for w in result["warnings"] if w != "MODEL_DISAGREES")


def test_switch_on_never_changes_a_call_an_evidence_card_or_any_other_warning(results):
    off, on = results
    assert off.keys() == on.keys() and len(on) == 300
    for sid in on:
        assert on[sid]["call"] == off[sid]["call"], sid
        assert on[sid]["evidence"] == off[sid]["evidence"], sid
        assert on[sid]["tier_a"] == off[sid]["tier_a"], sid
        assert _other_warnings(on[sid]) == _other_warnings(off[sid]), sid
        assert on[sid]["versions"]["model_variant"].startswith("source-adjusted")


def test_cut_offs_are_sane_and_the_reference_prevalence_is_the_unselected_source(pair):
    _off, on = pair
    assert 0 < on.th["lo"] < on.th["hi"] < 1, on.th          # the first, reweighted rule gave lo = 0.95 and hi = 2.0
    assert on.pi_tr == pytest.approx(83 / 10704)


def test_probability_at_the_reference_prevalence_equals_the_raw_probability(pair):
    _off, on = pair
    result = on.predict(C11A, prevalence=on.pi_tr)
    assert result["model"]["probability_at_prevalence"] == pytest.approx(result["model"]["probability_train_prevalence"], rel=1e-6)


def test_neutral_c11a_is_scored_below_the_golden_model_and_below_the_base_rate(pair):
    off, on = pair
    p_off = off.predict(C11A, prevalence=0.05)["model"]["probability_at_prevalence"]
    p_on = on.predict(C11A, prevalence=0.05)["model"]["probability_at_prevalence"]
    assert p_on < p_off and p_on < 0.05


def test_queue_rank_percentiles_are_on_the_adjusted_scale(results):
    off, on = results
    ranks = pd.Series({sid: r["model"]["queue_rank_percentile"] for sid, r in on.items()})
    assert ranks.between(0, 100).all()
    unresolved = [sid for sid, r in on.items() if r["call"] == "U"]
    assert unresolved and any(on[s]["model"]["queue_rank_percentile"] != off[s]["model"]["queue_rank_percentile"] for s in unresolved)


# ---------------------------------------------------------------- through the API
def test_predict_endpoint_serves_the_adjusted_model_when_it_is_switched_on(pair):
    _off, on = pair
    with TestClient(app) as client:
        client.app.state.predictor = on
        body = client.post("/predict", json={"sample_id": "C11", "variants": C11A, "prevalence": 0.05}).json()
    assert body["call"] == "U" and body["versions"]["model_variant"].startswith("source-adjusted")
    assert body["model"]["probability_at_prevalence"] < 0.05 and body["banner"]


def test_validation_page_reports_the_switch_and_the_failed_d013_gate_from_the_registered_result():
    observed = json.loads((ROOT / "results/approaches/source_confounding/e41_source_adjusted_live/results.json")
                          .read_text(encoding="utf-8"))["observed"]
    assert observed["d013_met"] is False
    with TestClient(app) as client:
        html = client.get("/validation").text
    assert "Available as a switch, off by default" in html and "D013" in html
    assert f"{observed['d013_km_auc_m1']:.4f}" in html and f"{observed['m1_production_hi']:.3f}" in html
    assert "Not in the live scorer" not in html
