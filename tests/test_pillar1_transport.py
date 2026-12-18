"""Pillar 1 anchoring and transport arithmetic."""
import math

import numpy as np
import pytest

from discern.prevalence import adjust
from discern.transport import (
    anchor_status,
    class_shift,
    fit_censored_location,
    mantel_haenszel_lr,
    mic_band,
    parse_mic,
    pooled_lr,
    transport_logit,
    transport_probability,
    wildtype_contamination,
)

# --- MIC readings ------------------------------------------------------------------------------------------


def test_a_reading_is_the_interval_below_it_on_the_dilution_grid():
    low, high = parse_mic("0.06")
    assert high == pytest.approx(math.log2(0.06))
    assert high - low == pytest.approx(1.0)


def test_censored_readings_are_open_on_one_side():
    assert parse_mic("<=0.015") == (-math.inf, pytest.approx(math.log2(0.015)))
    assert parse_mic(">8") == (3.0, math.inf)


def test_missing_reading_gives_no_interval():
    assert parse_mic(None) is None
    assert parse_mic(float("nan")) is None


@pytest.mark.parametrize("bad", ["abc", "0", "-1", "0.5.5", ""])
def test_unreadable_readings_are_rejected(bad):
    with pytest.raises(ValueError):
        parse_mic(bad)


@pytest.mark.parametrize("reading,band", [
    ("0.03", "clear_s"), ("0.06", "clear_s"), ("<=0.008", "clear_s"),
    ("0.12", "borderline"), ("0.25", "borderline"), ("0.5", "borderline"),
    ("1", "clear_r"), (">1", "clear_r"), ("2", "clear_r"),
])
def test_plate_bands_follow_the_registered_definition(reading, band):
    assert mic_band(reading, "UKMYC") == band


@pytest.mark.parametrize("reading,band", [
    ("<=0.125", "clear_s"), ("0.25", "clear_s"),
    ("0.5", "borderline"), ("1", "borderline"), ("2", "borderline"),
    ("4", "clear_r"), ("8", "clear_r"), (">8", "clear_r"),
])
def test_mgit_bands_follow_the_registered_definition(reading, band):
    assert mic_band(reading, "MGIT960") == band


def test_a_missing_reading_has_no_band():
    assert mic_band(None, "UKMYC") is None


# --- wild-type contamination -------------------------------------------------------------------------------


def test_contamination_matches_the_specification_at_84_percent_sensitivity():
    assert round(wildtype_contamination(0.02, 0.84), 3) == 0.003
    assert round(wildtype_contamination(0.20, 0.84), 3) == 0.038
    assert round(wildtype_contamination(0.50, 0.84), 3) == 0.138


def test_contamination_vanishes_when_everything_is_detected():
    assert wildtype_contamination(0.3, 1.0) == 0.0


@pytest.mark.parametrize("prevalence,sensitivity", [(-0.1, 0.8), (0.1, 1.2)])
def test_contamination_rejects_non_fractions(prevalence, sensitivity):
    with pytest.raises(ValueError):
        wildtype_contamination(prevalence, sensitivity)


def test_binary_only_sites_are_labelled_prior_driven():
    assert anchor_status(False) == "prior_driven"
    assert anchor_status(True) == "mic_anchored"


# --- censored location -------------------------------------------------------------------------------------


def _readings(z: np.ndarray, floor: float):
    top = np.ceil(z)
    lower = np.where(top <= floor, -np.inf, top - 1.0)
    upper = np.where(top <= floor, floor, top)
    return lower, upper


def test_censored_fit_recovers_the_location_despite_a_floor():
    rng = np.random.default_rng(7)
    z = rng.normal(-5.0, 1.0, 6000)
    lower, upper = _readings(z, floor=-6.0)
    assert (upper == -6.0).mean() > 0.15  # a large share is censored at the floor
    fit = fit_censored_location(lower, upper)
    assert fit.location == pytest.approx(-5.0, abs=0.08)
    assert fit.scale == pytest.approx(1.0, abs=0.08)
    naive_mean = float(upper.mean())  # reading the reported dilution as if it were the value
    assert abs(naive_mean - (-5.0)) > 5 * abs(fit.location - (-5.0))


def test_censored_fit_supports_student_t_errors():
    rng = np.random.default_rng(11)
    z = -4.0 + 0.7 * rng.standard_t(4, 6000)
    lower, upper = _readings(z, floor=-7.0)
    fit = fit_censored_location(lower, upper, df=4)
    assert fit.location == pytest.approx(-4.0, abs=0.08)
    assert fit.scale == pytest.approx(0.7, abs=0.08)


@pytest.mark.parametrize("lower,upper", [([], []), ([0.0], [0.0, 1.0]), ([2.0], [1.0])])
def test_censored_fit_rejects_bad_intervals(lower, upper):
    with pytest.raises(ValueError):
        fit_censored_location(lower, upper)


# --- source-stratified likelihood ratios -------------------------------------------------------------------


def test_stratification_removes_a_signal_that_only_comes_from_pooling_sources():
    # Each source has no association (ratio 1), but the sources differ in prevalence and in class frequency.
    a = [10, 450]
    b = [90, 50]
    n_resistant = [100, 900]
    n_susceptible = [900, 100]
    assert pooled_lr(a, b, n_resistant, n_susceptible) == pytest.approx(3.29, abs=0.01)
    stratified = mantel_haenszel_lr(a, b, n_resistant, n_susceptible)
    assert stratified.ratio == pytest.approx(1.0, abs=1e-9)
    assert stratified.lower < 1.0 < stratified.upper
    assert stratified.strata == 2


def test_one_stratum_equals_the_ordinary_ratio():
    stratified = mantel_haenszel_lr([30], [20], [100], [400])
    assert stratified.ratio == pytest.approx((30 / 100) / (20 / 400))


def test_a_real_association_survives_stratification():
    stratified = mantel_haenszel_lr([60, 150], [20, 40], [200, 400], [800, 600])
    assert stratified.ratio > 4
    assert stratified.lower > 1


def test_undefined_ratio_is_reported_not_guessed():
    assert math.isnan(mantel_haenszel_lr([0], [5], [100], [500]).ratio)
    assert math.isnan(pooled_lr([0], [5], [100], [500]))


@pytest.mark.parametrize("args", [
    ([5], [5], [3], [10]),          # class count above its group
    ([-1], [5], [10], [10]),        # negative count
    ([1, 2], [1], [10], [10]),      # ragged
])
def test_stratified_ratio_rejects_inconsistent_counts(args):
    with pytest.raises(ValueError):
        mantel_haenszel_lr(*args)


# --- transport offset --------------------------------------------------------------------------------------


def test_transport_is_the_identity_at_training_prevalence_with_no_class_shift():
    for p in (0.02, 0.3, 0.9):
        assert transport_probability(p, 0.073, 0.073) == pytest.approx(p)


def test_transport_agrees_with_the_existing_prevalence_correction():
    for p in (0.05, 0.4, 0.8):
        assert transport_probability(p, 0.02, 0.073) == pytest.approx(float(adjust(p, 0.073, 0.02)))


def test_class_shift_moves_the_log_odds_by_the_log_ratio():
    shift = class_shift(2.0, 1.0)
    assert shift == pytest.approx(math.log(2.0))
    assert transport_logit(0.5, 0.073, 0.073, shift) == pytest.approx(shift)


@pytest.mark.parametrize("site,train", [(0.0, 1.0), (1.0, 0.0), (float("nan"), 1.0), (1.0, float("nan"))])
def test_class_shift_is_zero_without_evidence(site, train):
    assert class_shift(site, train) == 0.0


def test_weighted_fit_equals_the_expanded_fit():
    lower = np.array([-np.inf, -4.0, -3.0, -2.0])
    upper = np.array([-5.0, -3.0, -2.0, -1.0])
    counts = np.array([30, 120, 60, 10])
    weighted = fit_censored_location(lower, upper, weights=counts)
    expanded = fit_censored_location(np.repeat(lower, counts), np.repeat(upper, counts))
    assert weighted.location == pytest.approx(expanded.location, abs=1e-4)
    assert weighted.scale == pytest.approx(expanded.scale, abs=1e-4)
    assert weighted.n == 220


@pytest.mark.parametrize("weights", [[1.0, 1.0], [-1.0, 1.0, 1.0], [0.0, 0.0, 0.0]])
def test_weighted_fit_rejects_bad_weights(weights):
    with pytest.raises(ValueError):
        fit_censored_location([-3.0, -2.0, -1.0], [-2.0, -1.0, 0.0], weights=weights)
