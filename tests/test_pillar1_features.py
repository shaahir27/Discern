"""Pillar 1 candidate features reproduce the golden tables by default and differ only where asked."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from discern.features import design, sample_tables, vocab_from
from discern.pillar1_features import (
    AGG1_SPLIT,
    candidate_tables,
    combine,
    design_matrix,
    hill,
)

PROCESSED = Path("data/processed")
needs_data = pytest.mark.skipif(not (PROCESSED / "mutations.parquet").exists(), reason="cohort tables are not present")


def _mut(uid, gene, name, frs, **flags):
    row = {"UNIQUEID": uid, "GENE": gene, "MUT": f"{gene}@{name}", "FRSf": frs, "IS_SYN": False, "IS_NULL": False,
           "is_mis": False, "is_indel": False, "is_stop": False, "is_prom": False, "pos": np.nan}
    row.update(flags)
    return row


FRAME = pd.DataFrame([
    _mut("a", "Rv0678", "141_ins_c", 0.95, is_indel=True),
    _mut("a", "mmpL5", "10_del_g", 0.15, is_indel=True),
    _mut("b", "Rv0678", "141_ins_c", 0.15, is_indel=True),
    _mut("b", "mmpL5", "10_del_g", 0.95, is_indel=True),
    _mut("c", "Rv0678", "R50Q", 0.30, is_mis=True, pos=50.0),
    _mut("c", "Rv0678", "L70P", 0.40, is_mis=True, pos=70.0),
    _mut("d", "pepQ", "G197R", 1.0, is_mis=True, pos=197.0),
    _mut("d", "atpE", "Q10!", 1.0, is_stop=True),
    _mut("e", "pepQ", "5_ins_a", 1.0, is_indel=True),
    _mut("e", "atpE", "A63P", 1.0, is_mis=True, pos=63.0),
])
IDS = list("abcdef")


def test_asymmetric_epistasis_separates_the_cases_the_product_confuses():
    _, a = candidate_tables(FRAME, IDS)
    assert a.loc["a", "rv_x_L5LoF"] == pytest.approx(a.loc["b", "rv_x_L5LoF"])      # 0.1425 for both
    assert a.loc["a", "rv_minus_L5"] == pytest.approx(0.80)
    assert a.loc["b", "rv_minus_L5"] == 0.0
    assert a.loc["a", "rv_min_L5"] == pytest.approx(0.15)
    assert a.loc["b", "rv_min_L5"] == pytest.approx(0.15)


def test_aggregation_changes_only_classes_with_several_variants():
    _, mx = candidate_tables(FRAME, IDS, aggregation="max")
    _, cs = candidate_tables(FRAME, IDS, aggregation="capped_sum")
    _, no = candidate_tables(FRAME, IDS, aggregation="noisy_or")
    assert mx.loc["c", "rv_missense"] == pytest.approx(0.40)
    assert cs.loc["c", "rv_missense"] == pytest.approx(0.70)
    assert no.loc["c", "rv_missense"] == pytest.approx(1 - 0.7 * 0.6)
    assert mx.loc["a", "rv_indel"] == cs.loc["a", "rv_indel"] == no.loc["a", "rv_indel"] == pytest.approx(0.95)


def test_the_cap_and_noisy_or_stay_inside_the_unit_interval():
    values = pd.Series([0.9, 0.8, 0.7])
    assert combine(values, "capped_sum") == 1.0
    assert 0.0 < combine(values, "noisy_or") < 1.0
    assert combine(pd.Series([0.4]), "noisy_or") == pytest.approx(0.4)


def test_hill_response_is_concave_and_monotone():
    f = np.linspace(0.1, 1.0, 10)
    g = hill(f, 0.25)
    assert (np.diff(g) > 0).all()
    assert (np.diff(g, 2) < 0).all()
    assert hill(0.25, 0.25) == pytest.approx(0.5)
    _, a = candidate_tables(FRAME, IDS, hill_k=0.25)
    assert a.loc["a", "rv_indel"] == pytest.approx(0.95 / 1.20)


def test_class_splits_separate_pepq_and_atpe_mechanisms():
    _, a = candidate_tables(FRAME, IDS)
    assert a.loc["d", "pepQ_missense"] == 1.0 and a.loc["d", "pepQ_lof"] == 0.0
    assert a.loc["e", "pepQ_lof"] == 1.0 and a.loc["e", "pepQ_missense"] == 0.0
    assert a.loc["d", "atpE_other"] == 1.0 and a.loc["d", "atpE_missense"] == 0.0
    assert a.loc["e", "atpE_missense"] == 1.0
    assert a.loc["d", "atpE_any"] == 1.0   # the golden aggregate still sees both


def test_the_floor_is_applied_before_any_transform():
    low = pd.concat([FRAME, pd.DataFrame([_mut("f", "Rv0678", "R90Q", 0.05, is_mis=True, pos=90.0)])], ignore_index=True)
    _, a = candidate_tables(low, IDS, frs_min=0.10)
    assert a.loc["f", "rv_missense"] == 0.0
    _, a = candidate_tables(low, IDS, frs_min=0.04)
    assert a.loc["f", "rv_missense"] == pytest.approx(0.05)


def test_design_matrix_columns_follow_the_options():
    core, a = candidate_tables(FRAME, IDS)
    vocab = ["Rv0678@141_ins_c"]
    base = design_matrix(core, a, vocab)
    assert list(base.columns)[-2:] == ["mmpL5_LoF", "rv_x_L5LoF"]
    split = design_matrix(core, a, vocab, split=True)
    assert [c for c in split.columns if c in AGG1_SPLIT] == AGG1_SPLIT
    both = design_matrix(core, a, vocab, epistasis="minus_and_min")
    assert "rv_x_L5LoF" not in both.columns and {"rv_minus_L5", "rv_min_L5"} <= set(both.columns)


@pytest.mark.parametrize("kwargs", [{"aggregation": "mean"}, {"hill_k": 0.0}, {"hill_k": -1.0}])
def test_invalid_options_are_rejected(kwargs):
    with pytest.raises(ValueError):
        candidate_tables(FRAME, IDS, **kwargs)


def test_unknown_epistasis_is_rejected():
    core, a = candidate_tables(FRAME, IDS)
    with pytest.raises(ValueError):
        design_matrix(core, a, [], epistasis="sum")


@needs_data
def test_defaults_reproduce_the_golden_f2_matrix_exactly():
    samples = pd.read_parquet(PROCESSED / "samples.parquet")
    mutations = pd.read_parquet(PROCESSED / "mutations.parquet")
    ids = samples.UNIQUEID.values
    core_g, a_g = sample_tables(mutations, ids, 0.1, (34, 99))
    core_c, a_c = candidate_tables(mutations, ids, 0.1, (34, 99))
    train = np.arange(0, len(ids), 2)
    vocab = vocab_from(core_g, train, 3)
    assert vocab == vocab_from(core_c, train, 3)
    golden = design(core_g, a_g, vocab, "F2")
    candidate = design_matrix(core_c, a_c, vocab)
    assert list(golden.columns) == list(candidate.columns)
    np.testing.assert_allclose(golden.to_numpy(), candidate.to_numpy(), atol=0, rtol=0)
