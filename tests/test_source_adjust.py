"""D031: source-adjusted model (M1), balanced Youden point (T1), the synthetic test bed, and the registered E38 to E40."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from discern import synthetic as sy
from discern.api.app import app
from discern.model import fit_nested, score, thresholds
from discern.source_adjust import (
    CELLS,
    add_source_column,
    at_reference,
    balanced_youden,
    fit_nested_source,
    run_fold,
)

ROOT = Path(__file__).resolve().parents[1]
E38 = ROOT / "results/approaches/source_confounding/e38_error_anatomy"
E39 = ROOT / "results/approaches/source_confounding/e39_synthetic_pipeline"
E40 = ROOT / "results/approaches/source_confounding/e40_source_adjusted"


def v_rule_on() -> bool:
    import yaml

    return bool(yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))["enhanced"]["lof_expert_rule"])


def _obs(folder: Path) -> dict:
    return json.loads((folder / "results.json").read_text(encoding="utf-8"))["observed"]


# ---------------------------------------------------------------- helpers
def test_source_column_is_last_and_reference_scoring_does_not_mutate_the_input():
    X = np.arange(6, dtype=float).reshape(3, 2)
    e = np.array([0, 1, 1])
    Xs = add_source_column(X, e)
    assert Xs.shape == (3, 3) and list(Xs[:, -1]) == [0, 1, 1] and np.array_equal(Xs[:, :2], X)
    X0 = at_reference(Xs)
    assert list(X0[:, -1]) == [0, 0, 0] and list(Xs[:, -1]) == [0, 1, 1]
    assert np.array_equal(X0[:, :2], X)


def test_balanced_youden_ignores_a_neutral_group_that_pooling_would_flag():
    """A group whose resistance is below each source's own rate, but above the pooled rate, is flagged by the
    pooled rule and not by the balanced one (the Simpson pattern of D031)."""
    rng = np.random.default_rng(0)
    # unselected source: 5,000 isolates, 1% resistant. Variant A (score .9) is strongly linked; B (.06) is neutral.
    # enriched source: 600 isolates, 60% resistant. Variant A again strong; B is below that source's own rate.
    def block(n, rate_none, a, b, rate_a, rate_b, src):
        score_ = np.concatenate([np.full(a, .9), np.full(b, .06), np.full(n - a - b, .01)])
        y_ = np.concatenate([rng.random(a) < rate_a, rng.random(b) < rate_b, rng.random(n - a - b) < rate_none]).astype(int)
        return score_, y_, np.full(n, src)
    s1, y1, e1 = block(5000, .002, 100, 80, .5, .0, 0)
    s2, y2, e2 = block(600, .25, 150, 150, .97, .20, 1)
    sc, y, e = np.concatenate([s1, s2]), np.concatenate([y1, y2]), np.concatenate([e1, e2])
    t_pooled = thresholds(sc, y)["t_bin"]
    t_bal = balanced_youden(sc, y, e)
    assert t_pooled <= 0.06 < t_bal <= 0.9, (t_pooled, t_bal)


def test_balanced_youden_skips_a_source_without_both_classes_and_is_deterministic():
    sc = np.array([.1, .2, .3, .8, .9, .95])
    y = np.array([0, 0, 0, 1, 1, 1])
    only_one = np.array([0, 0, 0, 0, 0, 0])
    assert balanced_youden(sc, y, only_one) == balanced_youden(sc, y, only_one)
    assert balanced_youden(sc, y, np.array([0, 0, 0, 1, 1, 1])) == thresholds(sc, y)["t_bin"]  # source 1 has no S: skipped


# ---------------------------------------------------------------- the synthetic test bed
def test_generator_frequencies_and_exact_truth_are_consistent():
    assert sy.F_UNSEL.sum() == pytest.approx(1) and sy.F_ENRICHED.sum() == pytest.approx(1)
    t_un, t_en = sy.truth(False), sy.truth(True)
    assert 0.007 < t_un["prevalence"] < 0.009 and 0.6 < t_en["prevalence"] < 0.7
    assert "neutral_c11a_like" not in t_un["flagged_classes"]
    assert 0.8 < t_un["bayes_auc"] < 0.9 and 0 < t_un["bayes_J"] < 1
    # enriched resistance is the pure odds shift: odds ratio between sources is the same for every class
    p_u, p_e = sy.resistance_probability(False), sy.resistance_probability(True)
    ratio = (p_e / (1 - p_e)) / (p_u / (1 - p_u))
    assert np.allclose(ratio, sy.KAPPA)


def test_generator_is_deterministic_for_a_seed():
    a = sy.simulate(np.random.default_rng(3), 800, 100)
    b = sy.simulate(np.random.default_rng(3), 800, 100)
    pd.testing.assert_frame_equal(a, b)
    assert set(a.enriched) == {0, 1} and a.y.isin([0, 1]).all()


def test_pipeline_is_calibrated_without_selection_and_m1_removes_the_confounded_neutral_class():
    rng = np.random.default_rng(1)
    df = sy.simulate(rng, 10704, 1164, confounded=True)
    X, y, e = sy.features(df), df.y.to_numpy(), df.enriched.to_numpy()
    neutral_un = (df.cls.to_numpy() == sy.NEUTRAL) & (e == 0)
    final, platt, _ = fit_nested(X, y, np.arange(len(df)))
    _, p_base = score(final, platt, X)
    fin2, platt2, _po, _pr = fit_nested_source(add_source_column(X, e), y, np.arange(len(df)))
    _, p_m1 = score(fin2, platt2, at_reference(add_source_column(X, e)))
    assert p_base[neutral_un].mean() > 5 * sy.P_UNSEL[sy.NEUTRAL]          # the pooled model inflates the neutral class
    assert p_m1[neutral_un].mean() < 2 * sy.P_UNSEL[sy.NEUTRAL]            # the source term removes most of it
    assert fin2.coef_[0, -1] > 2                                           # the source effect is large and positive


def test_run_fold_learns_only_from_training_rows():
    """Thresholds depend on the training rows only; test labels are never passed in, and the order of test rows is irrelevant."""
    rng = np.random.default_rng(2)
    df = sy.simulate(rng, 3000, 400)
    X, y, e = sy.features(df), df.y.to_numpy(), df.enriched.to_numpy()
    g = np.arange(len(df))
    tr, te = np.arange(0, 2400), np.arange(2400, len(df))
    a = run_fold(X[tr], y[tr], g[tr], e[tr], X[te], e[te])
    b = run_fold(X[tr], y[tr], g[tr], e[tr], X[te][::-1], e[te][::-1])
    assert a["t"] == b["t"] and set(a["t"]) == set(CELLS)
    assert np.allclose(a["p_base"][::-1], b["p_base"]) and np.allclose(a["p_m_ref"][::-1], b["p_m_ref"])
    assert (a["p_m_ref"] <= a["p_m_own"] + 1e-12).all()   # a positive source term: reference level scores no higher


# ---------------------------------------------------------------- registered results
def test_e38_counts_are_internally_consistent():
    o = _obs(E38)
    assert o["s1_pooled_n"] == o["s1_cryptic_n"] + o["s1_nicd_n"] == 11868
    assert o["s1_pooled_n_resistant"] == o["s1_cryptic_n_resistant"] + o["s1_nicd_n_resistant"] == 866
    assert o["c11a_alone_pooled_n"] == o["c11a_alone_CRyPTIC_n"] + o["c11a_alone_NICD_n"]
    assert o["c11a_alone_pooled_resistant"] == o["c11a_alone_CRyPTIC_resistant"] + o["c11a_alone_NICD_resistant"]
    # the Simpson pattern: below its own source's rate in every source, above the pooled rate when pooled
    for src in ("CRyPTIC", "NICD", "KM"):
        rate = o[f"c11a_alone_{src}_resistant"] / o[f"c11a_alone_{src}_n"]
        assert rate <= o[f"c11a_alone_{src}_source_baseline"]
    assert o["c11a_alone_pooled_resistant"] / o["c11a_alone_pooled_n"] > o["pooled_baseline"]
    assert o["sensitivity_ceiling_core_genes"] == pytest.approx(1 - o["resistant_without_core_variant"] / o["resistant_total"])
    assert o["s1_fn_only_pump_or_no_variant"] == o["resistant_without_core_variant"]
    fp = pd.read_csv(E38 / "s1_false_positives.csv")
    assert fp.n.sum() == o["s1_false_positives"]


def test_e39_reports_its_missed_checks_instead_of_hiding_them():
    o = _obs(E39)
    assert o["replicates"] == 20
    assert o["s1_check_auc_within_0.01"] is False and o["s3_check_m1_auc_within_0.01"] is False
    assert o["s1_check_ece_below_0.02"] is True
    # the post-hoc diagnostic: the gap to the exact optimum closes as resistant isolates accumulate
    gaps = [o[f"diag_s1_gap_to_bayes_x{k}"] for k in (1, 4, 16)]
    assert gaps[0] > gaps[1] > gaps[2] > 0
    assert o["s2_neutral_mean_p_base"] > 10 * o["s2_neutral_mean_p_m1"]


def test_e40_support_rule_is_applied_as_registered():
    o = _obs(E40)
    assert o["control_E04_scores_reproduced"] is True
    assert o["control_KM_auc_B0"] == pytest.approx(0.868183, abs=1e-5)
    for cell in CELLS[1:]:
        i, ii, iii = (o[f"{cell}_rule_i_balanced_J_rise"], o[f"{cell}_rule_ii_no_auc_loss"],
                      o[f"{cell}_rule_iii_km_J_not_lower"])
        assert o[f"{cell}_supported"] == (i and ii and iii)
        assert i == (o[f"{cell}_delta_balanced_J"] >= 0.02 and o[f"{cell}_delta_balanced_J_ci_low"] > 0)
        assert ii == (o[f"{cell}_delta_auc_unselected"] >= -0.01 and o[f"{cell}_delta_auc_enriched"] >= -0.01)
        assert iii == (o[f"km_J_{cell}"] >= o["km_J_B0"])
    assert o["any_cell_supported"] == any(o[f"{c}_supported"] for c in CELLS[1:])
    # balanced J is the mean of the two within-source J values
    for cell in CELLS:
        assert o[f"s1_balanced_J_{cell}"] == pytest.approx((o[f"s1_J_unselected_{cell}"] + o[f"s1_J_enriched_{cell}"]) / 2)
    # the threshold change alone is not what carries the result
    assert o["B1_supported"] is False


def test_e40_reproduces_the_golden_flags_for_the_reference_cell():
    o40, o38 = _obs(E40), _obs(E38)
    assert o40["s1_unselected_auc_B0"] == pytest.approx(o38["s1_cryptic_auc"])
    assert o40["s1_enriched_auc_B0"] == pytest.approx(o38["s1_nicd_auc"])
    assert o40["s1_unselected_sens_B0"] == pytest.approx(o38["s1_cryptic_flag_sens"])
    assert o40["km_auc_B0"] == pytest.approx(o38["km_auc"])
    assert o40["km_false_alarms_B0"] == o38["km_false_positives"]


# ---------------------------------------------------------------- the page
def test_validation_page_leads_with_r2_and_states_the_limits_of_the_source_adjusted_result():
    o = _obs(E40)
    with TestClient(app) as client:
        response = client.get("/validation")
    assert response.status_code == 200
    page = response.text
    assert "Requirement 2 at a glance" in page and "Where the model struggles" in page
    assert f"{o['who0.75_s1_spec_M1T1'] * 100:.1f}%" in page and f"{o['who0.75_km_spec_M1T1'] * 100:.1f}%" in page
    assert "not an independent test" in page and "not</strong> in the live scorer" in page
    assert "grades c-11a as susceptible explicitly" in page and "treats an unlisted variant" not in page
    assert "Two checks fixed in advance were missed" in page
    # the page must describe the loss-of-function rule the way config.yaml sets it, not the other way round
    assert ("The rule is switched on in this build" in page) == (v_rule_on() is True)
    assert ("Live, switched on in this build" in page) == (v_rule_on() is True)
    lowered = page.lower()
    for phrase in ("validated in hospital", "works on indian", "diagnoses", "recommends treatment", "saves money",
                   "predicts new variants", "more accurate than"):
        assert phrase not in lowered
