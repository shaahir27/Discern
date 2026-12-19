"""The synthetic cohort (demo/synthetic_cohort*.csv): software checks against an answer key written by construction.

These tests prove the app behaves as designed on hundreds of samples. They say nothing about accuracy: the "truth"
is the scenario we chose, so no sensitivity or specificity is ever computed from this file.
"""
from __future__ import annotations

import importlib.util
import io
import sys
import time
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from discern.api.app import app
from discern.decision import GENES, Predictor
from discern.grammar import valid_mutation

ROOT = Path(__file__).resolve().parents[1]


def _load_generator():
    spec = importlib.util.spec_from_file_location("make_synthetic_cohort", ROOT / "scripts/make_synthetic_cohort.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["make_synthetic_cohort"] = module
    spec.loader.exec_module(module)
    return module


gen = _load_generator()


@pytest.fixture(scope="module")
def context():
    return gen.Context()


@pytest.fixture(scope="module")
def cohort():
    return pd.read_csv(ROOT / "demo/synthetic_cohort.csv"), pd.read_csv(ROOT / "demo/synthetic_cohort_key.csv").fillna("")


def _variants(table: pd.DataFrame, sample_id: str) -> list[dict]:
    rows = table[table.sample_id == sample_id]
    return [{"gene": r.gene, "mutation": r.mutation, "frs": float(r.frs)} for r in rows.itertuples()]


# ---------------------------------------------------------------- the files
def test_committed_files_match_the_generator_so_they_cannot_drift(context, cohort):
    table, key = gen.build(gen.DEFAULT_N, gen.DEFAULT_SEED, context)
    pd.testing.assert_frame_equal(table, cohort[0], check_dtype=False)
    pd.testing.assert_frame_equal(key.fillna(""), cohort[1], check_dtype=False)


def test_generator_is_deterministic_and_the_sizes_add_up(context):
    a = gen.build(60, 7, context)
    b = gen.build(60, 7, context)
    pd.testing.assert_frame_equal(a[0], b[0])
    pd.testing.assert_frame_equal(a[1], b[1])
    assert sum(gen.counts(60).values()) == 60 and sum(gen.counts(1000).values()) == 1000
    assert a[1].sample_id.is_unique and len(a[1]) == 60
    assert not a[0].equals(gen.build(60, 8, context)[0])        # another seed gives another table


def test_every_row_is_well_formed_and_every_scenario_is_present(cohort):
    table, key = cohort
    assert set(table.gene) <= GENES and table.frs.between(0, 1).all()
    assert all(valid_mutation(m) for m in table.mutation)
    assert set(key.scenario) == set(gen.SCENARIOS) and set(key.sample_id) == set(table.sample_id)
    assert key.sample_id.str.fullmatch(r"[A-Za-z0-9_-]{1,40}").all()


# ---------------------------------------------------------------- the app against the answer key
@pytest.mark.parametrize("rule", [True, False])
def test_the_app_matches_the_answer_key_with_the_expert_rule_on_and_off(cohort, rule):
    table, key = cohort
    predictor = Predictor()
    predictor.lof_rule = rule
    side = "on" if rule else "off"
    wrong = []
    for k in key.itertuples():
        result = predictor.predict(_variants(table, k.sample_id), sample_id=k.sample_id)
        expected = getattr(k, f"expected_call_rule_{side}")
        need = [w for w in getattr(k, f"must_warn_rule_{side}").split("|") if w]
        if result["call"] != expected or not set(need) <= set(result["warnings"]):
            wrong.append((k.sample_id, k.scenario, expected, result["call"], need, result["warnings"]))
    by_scenario = pd.Series([w[1] for w in wrong]).value_counts().to_dict()
    assert not wrong, f"{len(wrong)} of {len(key)} differ from the key (rule {side}): {by_scenario}; first: {wrong[:3]}"


def test_unverifiable_and_in_frame_names_never_become_resistant_even_with_the_rule_on(cohort):
    table, key = cohort
    predictor = Predictor()
    predictor.lof_rule = True
    for k in key[key.scenario.isin(["unverifiable_stop", "inframe_insertion", "below_floor", "null_call"])].itertuples():
        result = predictor.predict(_variants(table, k.sample_id), sample_id=k.sample_id)
        assert result["call"] != "R", (k.sample_id, k.scenario)
        assert "LOF_EXPERT_RULE" not in result["warnings"], (k.sample_id, k.scenario)


# ---------------------------------------------------------------- the real upload path
def test_batch_upload_scores_every_sample_quickly_and_agrees_with_the_key(cohort):
    _table, key = cohort
    rule = Predictor().lof_rule
    side = "on" if rule else "off"
    with TestClient(app) as client:
        started = time.perf_counter()
        response = client.post("/batch", content=(ROOT / "demo/synthetic_cohort.csv").read_bytes(),
                               headers={"Content-Type": "text/csv"})
        seconds = time.perf_counter() - started
    assert response.status_code == 200
    out = pd.read_csv(io.StringIO(response.text)).set_index("sample_id")
    assert len(out) == len(key) and set(out.index) == set(key.sample_id)
    assert seconds < 60, f"{len(key)} samples took {seconds:.1f}s (requirement: 100 samples in under a minute)"
    expected = key.set_index("sample_id")[f"expected_call_rule_{side}"]
    assert (out.call == expected.loc[out.index]).all(), out.call[out.call != expected.loc[out.index]].head().to_dict()
    # only unresolved samples are ranked, and the ranking is by probability, highest first
    ranked = out[out.call == "U"].sort_values("rank")
    assert ranked["rank"].notna().all() and out[out.call != "U"]["rank"].isna().all()
    assert ranked.probability.is_monotonic_decreasing


# ---------------------------------------------------------------- rows the API must refuse
GOOD = {"gene": "Rv0678", "mutation": "R50Q", "frs": 1.0}


@pytest.mark.parametrize("payload", [
    {"sample_id": "BAD-1", "variants": [{**GOOD, "gene": "rpoB"}]},                    # gene not in the allowed five
    {"sample_id": "BAD-1", "variants": [{**GOOD, "mutation": "resistant maybe"}]},      # free text, not variant notation
    {"sample_id": "BAD-1", "variants": [{**GOOD, "frs": 1.5}]},                         # allele fraction above 1
    {"sample_id": "BAD-1", "variants": [{**GOOD, "frs": -0.1}]},                        # allele fraction below 0
    {"sample_id": "bad id with spaces", "variants": [GOOD]},                            # sample ID outside the allowed pattern
    {"sample_id": "x" * 41, "variants": [GOOD]},                                        # sample ID too long
])
def test_invalid_input_is_refused_with_422(payload):
    with TestClient(app) as client:
        assert client.post("/predict", json=payload).status_code == 422


def test_the_same_request_with_valid_input_is_accepted():
    """Guards the refusals above: each one fails because of its single bad field, not because the request shape is wrong."""
    with TestClient(app) as client:
        assert client.post("/predict", json={"sample_id": "OK-1", "variants": [GOOD]}).status_code == 200
