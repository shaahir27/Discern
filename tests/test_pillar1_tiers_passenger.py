"""Pillar 1 decision labels and passenger candidates."""
import math
from pathlib import Path

import pandas as pd
import pytest

from discern import tiers
from discern.passenger import passenger_candidates
from discern.tiers import assign_tier, tau_cap

EVIDENCE = Path("models/lr_model/evidence_store.csv")
TOTALS = {"CRyPTIC": (83, 10704 - 83), "NICD": (783, 1164 - 783)}


# --- labels ------------------------------------------------------------------------------------------------

def test_no_label_is_susceptible():
    assert all("susceptible" not in label.lower() for label in tiers.LABELS)
    assert len(tiers.LABELS) == 5


@pytest.mark.parametrize("p,lo,hi,stable,expected", [
    (0.95, 0.60, 0.99, True, tiers.RESISTANT_PROBABLE),
    (0.95, 0.60, 0.99, False, tiers.INDETERMINATE),   # not stable across tau
    (0.92, 0.45, 0.99, True, tiers.LIKELY_CONFIRM),   # floor below 0.5
    (0.60, 0.20, 0.90, True, tiers.LIKELY_CONFIRM),
    (0.70, 0.55, 0.85, True, tiers.INDETERMINATE),    # above 0.5 but short of Resistant-probable
    (0.02, 0.00, 0.04, True, tiers.LOW_CONCERN),
    (0.10, 0.01, 0.30, True, tiers.POSSIBLE),
])
def test_labels_follow_the_registered_rules(p, lo, hi, stable, expected):
    assert assign_tier(p, lo, hi, stable).label == expected


def test_boundaries_are_inclusive_where_the_specification_says_at_least():
    assert assign_tier(0.90, 0.50, 1.0).label == tiers.RESISTANT_PROBABLE
    assert assign_tier(0.50, 0.49, 0.9).label == tiers.LIKELY_CONFIRM
    assert assign_tier(0.04, 0.0, 0.05).label == tiers.POSSIBLE   # U = 0.05 is not below 0.05


def test_only_low_concern_does_not_refer():
    for label_args in [(0.95, 0.6, 0.99), (0.6, 0.2, 0.9), (0.1, 0.01, 0.3), (0.7, 0.55, 0.85)]:
        assert assign_tier(*label_args).refer
    assert not assign_tier(0.02, 0.0, 0.04).refer


def test_capacity_threshold_separates_possible_from_indeterminate():
    assert assign_tier(0.10, 0.01, 0.30, cap=0.25).label == tiers.POSSIBLE
    held_back = assign_tier(0.10, 0.01, 0.20, cap=0.25)
    assert held_back.label == tiers.INDETERMINATE and held_back.refer


@pytest.mark.parametrize("args", [(1.2, 0.0, 1.0), (0.5, 0.6, 0.9), (float("nan"), 0.0, 1.0), (0.5, 0.0, 1.5)])
def test_invalid_posteriors_are_rejected(args):
    with pytest.raises(ValueError):
        assign_tier(*args)


def test_tau_cap_refers_at_most_the_capacity():
    uppers = [0.9, 0.5, 0.3, 0.2, 0.1]
    for capacity in range(6):
        cap = tau_cap(uppers, capacity)
        assert sum(u >= cap for u in uppers) <= capacity
        if capacity < len(uppers):
            assert cap > 0
    assert tau_cap(uppers, 5) == 0.0
    assert tau_cap(uppers, 99) == 0.0


def test_tau_cap_does_not_refer_tied_values_beyond_capacity():
    cap = tau_cap([0.4, 0.3, 0.3, 0.3, 0.1], 2)   # three tied at 0.3 but only room for one more
    assert sum(u >= cap for u in [0.4, 0.3, 0.3, 0.3, 0.1]) == 1


@pytest.mark.parametrize("uppers,capacity", [([0.5, 2.0], 1), ([0.5], -1), ([float("nan")], 0)])
def test_tau_cap_rejects_bad_input(uppers, capacity):
    with pytest.raises(ValueError):
        tau_cap(uppers, capacity)


# --- passenger candidates ----------------------------------------------------------------------------------

def _counts_from_store(variant: str) -> pd.DataFrame:
    row = pd.read_csv(EVIDENCE).set_index("variant").loc[variant]
    return pd.DataFrame([
        {"variant": variant, "source": "CRyPTIC", "n_carriers": int(row.CRyPTIC_n), "n_resistant": int(row.CRyPTIC_r)},
        {"variant": variant, "source": "NICD", "n_carriers": int(row.NICD_n), "n_resistant": int(row.NICD_r)},
    ])


def test_c11a_reproduces_the_source_adjusted_ratio_in_the_specification():
    out = passenger_candidates(_counts_from_store("Rv0678@c-11a"), TOTALS).iloc[0]
    assert out.n_carriers == 147 and out.n_resistant == 38
    assert out.lr_pooled > 4.0                      # pooling the sources manufactures a signal
    assert round(out.lr_stratified, 1) == 0.5       # the specification's source-adjusted ratio
    assert out.lr_lower < out.lr_stratified < out.lr_upper
    assert out.source_conflict


def test_a_strong_driver_is_not_flagged():
    out = passenger_candidates(_counts_from_store("Rv0678@141_ins_c"), TOTALS).iloc[0]
    assert out.lr_stratified > 1.0
    assert not out.lowers_resistance_candidate


def test_a_variant_that_never_travels_with_resistance_is_flagged():
    counts = pd.DataFrame([
        {"variant": "pepQ@X1Y", "source": "CRyPTIC", "n_carriers": 60, "n_resistant": 0},
        {"variant": "pepQ@X1Y", "source": "NICD", "n_carriers": 40, "n_resistant": 4},
    ])
    out = passenger_candidates(counts, TOTALS).iloc[0]
    assert out.enough_evidence
    assert out.lr_upper < 1.0
    assert out.lowers_resistance_candidate


def test_thin_evidence_is_never_flagged():
    counts = pd.DataFrame([{"variant": "pepQ@Z", "source": "CRyPTIC", "n_carriers": 8, "n_resistant": 0}])
    out = passenger_candidates(counts, TOTALS).iloc[0]
    assert not out.enough_evidence
    assert not out.lowers_resistance_candidate


def test_one_source_is_not_enough_evidence():
    counts = pd.DataFrame([{"variant": "pepQ@Z", "source": "CRyPTIC", "n_carriers": 90, "n_resistant": 0}])
    out = passenger_candidates(counts, TOTALS).iloc[0]
    assert not out.enough_evidence


@pytest.mark.parametrize("frame,totals", [
    (pd.DataFrame({"variant": ["a"], "source": ["CRyPTIC"], "n_carriers": [5]}), TOTALS),
    (pd.DataFrame({"variant": ["a"], "source": ["Other"], "n_carriers": [5], "n_resistant": [1]}), TOTALS),
    (pd.DataFrame({"variant": ["a"], "source": ["NICD"], "n_carriers": [5], "n_resistant": [9]}), TOTALS),
])
def test_passenger_input_is_validated(frame, totals):
    with pytest.raises(ValueError):
        passenger_candidates(frame, totals)


def test_nan_ratio_is_not_a_candidate():
    counts = pd.DataFrame([
        {"variant": "v", "source": "CRyPTIC", "n_carriers": 30, "n_resistant": 0},
        {"variant": "v", "source": "NICD", "n_carriers": 30, "n_resistant": 0},
    ])
    out = passenger_candidates(counts, TOTALS).iloc[0]
    assert math.isnan(out.lr_stratified)
    assert not out.lowers_resistance_candidate
