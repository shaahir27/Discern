"""Pillar 1 posterior arithmetic, checked against the figures quoted in the Verify v3 specification."""
import numpy as np
import pytest

from discern.posterior import (
    KAPPA_CAP,
    beta_pseudo_count,
    false_susceptible_risk,
    fit_logit_random_effects,
    frechet_bounds,
    gaussian_flattened_tail,
    naive_t_scale_tail,
    odds_interval,
    prob_above,
    prob_above_exact,
    tau_posterior,
    v2_closed_form_tail,
    veto_state,
)
from discern.shrinkage import beta_prior_moments

# --- section 4.2: Student-t errors -------------------------------------------------------------------------

def test_exact_tail_risk_matches_the_specification():
    assert prob_above_exact(-4.0, 1.0, 0.5) == pytest.approx(0.00899, abs=5e-6)
    assert prob_above_exact(-4.0, 1.0, 1.0) == pytest.approx(0.01310, abs=5e-6)


def test_the_three_approximations_misstate_the_tail_by_the_quoted_factors():
    exact_half = prob_above_exact(-4.0, 1.0, 0.5)
    assert gaussian_flattened_tail(4.0, 1.0, 0.5) == pytest.approx(0.00383, abs=5e-6)
    assert exact_half / gaussian_flattened_tail(4.0, 1.0, 0.5) == pytest.approx(2.35, abs=0.02)
    assert round(v2_closed_form_tail(4.0, 1.0, 0.5), 5) == 0.00017  # the specification prints two figures
    assert exact_half / v2_closed_form_tail(4.0, 1.0, 0.5) == pytest.approx(52.0, abs=1.0)
    exact_one = prob_above_exact(-4.0, 1.0, 1.0)
    assert naive_t_scale_tail(4.0, 1.0, 1.0) == pytest.approx(0.02371, abs=5e-6)
    assert naive_t_scale_tail(4.0, 1.0, 1.0) / exact_one == pytest.approx(1.81, abs=0.02)


def test_scale_mixture_agrees_with_adaptive_quadrature_over_the_operating_range():
    worst = 0.0
    for margin in (-4.0, -2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0, 4.0):
        for sigma in (0.25, 0.5, 1.0):
            for tau in (0.0, 0.25, 0.5, 1.0, 2.0):
                fast = prob_above(margin, sigma, tau)
                exact = prob_above_exact(margin, sigma, tau)
                worst = max(worst, abs(fast - exact))
    assert worst < 1e-4


def test_scale_mixture_is_accurate_at_the_point_where_gauss_hermite_fails():
    assert prob_above(-0.5, 0.25, 2.0) == pytest.approx(prob_above_exact(-0.5, 0.25, 2.0), abs=5e-5)


def test_prob_above_is_vectorised_and_monotone():
    margins = np.linspace(-3, 3, 13)
    values = prob_above(margins, 0.5, 0.5)
    assert values.shape == margins.shape
    assert np.all(np.diff(values) > 0)
    assert false_susceptible_risk(4.0, 1.0, 0.5) == pytest.approx(prob_above(-4.0, 1.0, 0.5))


@pytest.mark.parametrize("sigma,tau", [(0.0, 0.5), (-1.0, 0.5), (1.0, -0.1)])
def test_invalid_scales_are_rejected(sigma, tau):
    with pytest.raises(ValueError):
        prob_above_exact(0.0, sigma, tau)


# --- section 4.4: Frechet bounds ---------------------------------------------------------------------------

def test_frechet_bounds_distinguish_the_two_cases_the_product_feature_confuses():
    assert frechet_bounds(0.95, 0.15) == pytest.approx((0.80, 0.85))
    assert frechet_bounds(0.15, 0.95) == pytest.approx((0.0, 0.05))
    assert 0.95 * 0.15 == pytest.approx(0.15 * 0.95)  # the symmetric product cannot tell them apart


def test_veto_state_follows_the_bounds():
    assert veto_state(0.95, 0.15) == "veto_off"
    assert veto_state(0.15, 0.95) == "veto_on"
    assert veto_state(0.20, 0.15) == "refer"
    assert veto_state(0.0, 0.9) == "not_applicable"
    assert veto_state(0.30, 0.30, theta=0.40) == "veto_on"


@pytest.mark.parametrize("a,b", [(-0.1, 0.2), (0.2, 1.1)])
def test_frechet_rejects_values_that_are_not_fractions(a, b):
    with pytest.raises(ValueError):
        frechet_bounds(a, b)


# --- section 4.3: logit random effects (N2) ----------------------------------------------------------------

def test_odds_interval_reproduces_the_quoted_example():
    factor, low, high = odds_interval(0.41, 0.85)
    assert factor == pytest.approx(5.3, abs=0.02)
    assert (round(low, 2), round(high, 2)) == (0.12, 0.79)
    assert round(odds_interval(0.89, 0.85)[2], 2) == 0.98


def test_pseudo_count_is_capped_so_a_class_cannot_pool_completely():
    assert beta_pseudo_count(0.5, 0.85) == pytest.approx(5.54, abs=0.01)
    assert beta_pseudo_count(0.5, 1e-4) == KAPPA_CAP
    assert beta_pseudo_count(1e-9, 0.85) == KAPPA_CAP


def test_the_legacy_moment_estimator_collapses_when_variants_look_alike():
    # N2: identical proportions give a variance floor of 1e-6 and an enormous pseudo-count.
    a, b = beta_prior_moments(np.array([5, 10, 20, 30]), np.array([50, 100, 200, 300]))
    assert a + b > 1e4


def test_large_groups_keep_their_own_estimate():
    fit = fit_logit_random_effects([5, 40, 300], [100, 200, 600], tau=0.85)
    for group, expected in zip(fit.groups, (0.05, 0.20, 0.50)):
        assert group.mean == pytest.approx(expected, abs=0.04)
        assert group.weight_local > 0.5
        assert group.lower <= group.mean <= group.upper


def test_empty_groups_fall_back_to_the_class_with_a_wide_interval():
    fit = fit_logit_random_effects([20, 30, 25, 0], [100, 100, 100, 0], tau=0.85)
    empty = fit.groups[3]
    assert empty.mean == pytest.approx(0.25, abs=0.06)
    assert empty.upper - empty.lower > 0.4
    assert fit.effective_kappa <= KAPPA_CAP


def test_small_groups_are_shrunk_toward_the_class_but_not_to_a_point():
    fit = fit_logit_random_effects([0, 0, 8, 50], [3, 4, 10, 200], tau=0.85)
    small = fit.groups[0]
    assert small.raw == 0.0
    assert 0.0 < small.mean < 0.25
    assert small.weight_local < 0.5
    assert fit.groups[3].mean == pytest.approx(0.25, abs=0.05)


def test_tau_with_no_information_is_flagged_prior_driven():
    posterior = tau_posterior([0, 0, 0], [0, 0, 0], prior_scale=0.85)
    assert posterior.prior_driven
    assert posterior.contraction < 0.2


def test_tau_with_clear_heterogeneity_contracts():
    k = [2, 10, 60, 150, 5, 90]
    n = [400, 400, 400, 400, 400, 400]
    posterior = tau_posterior(k, n, prior_scale=0.85)
    assert not posterior.prior_driven
    assert posterior.mean > 0.5


@pytest.mark.parametrize("k,n,tau", [([3], [2], 0.5), ([1, 2], [5], 0.5), ([1], [5], 0.0), ([-1], [5], 0.5)])
def test_shrinkage_rejects_inconsistent_input(k, n, tau):
    with pytest.raises(ValueError):
        fit_logit_random_effects(k, n, tau)


# --- predictive counts for a new site -----------------------------------------------------------------------

def test_predictive_counts_form_a_distribution_centred_on_the_training_rate():
    from discern.posterior import central_count_interval, class_predictive

    pmf = class_predictive([20, 40, 30], [200, 400, 300], tau=0.5, n_new=50)
    assert pmf.sum() == pytest.approx(1.0)
    assert (pmf >= 0).all()
    mean = float((np.arange(51) * pmf).sum())
    assert mean == pytest.approx(5.0, abs=0.7)
    low, high = central_count_interval(pmf, 0.90)
    assert low <= 5 <= high


def test_a_wider_site_spread_widens_the_predictive_interval():
    from discern.posterior import central_count_interval, class_predictive

    narrow = central_count_interval(class_predictive([20, 40, 30], [200, 400, 300], 0.5, 50))
    wide = central_count_interval(class_predictive([20, 40, 30], [200, 400, 300], 1.2, 50))
    assert (wide[1] - wide[0]) > (narrow[1] - narrow[0])


def test_a_logit_shift_moves_the_predictive_mean():
    from discern.posterior import class_predictive

    base = class_predictive([20, 40, 30], [200, 400, 300], 0.5, 40)
    up = class_predictive([20, 40, 30], [200, 400, 300], 0.5, 40, shift=1.0)
    assert (np.arange(41) * up).sum() > (np.arange(41) * base).sum()


@pytest.mark.parametrize("k,n,tau,n_new", [([], [], 0.5, 5), ([3], [2], 0.5, 5), ([1], [5], 0.0, 5), ([1], [5], 0.5, -1)])
def test_predictive_rejects_bad_input(k, n, tau, n_new):
    from discern.posterior import class_predictive

    with pytest.raises(ValueError):
        class_predictive(k, n, tau, n_new)
