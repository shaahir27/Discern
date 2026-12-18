"""Pillar 1 posterior arithmetic (Verify v3 section 4.2, 4.3 and 4.4).

Three pieces, each checked against an independent reference in the tests:

* Exact prediction under Student-t errors. The v2 closed form pairs t errors with a Gaussian-only identity.
  The exact tail is a scale mixture of normals, evaluated with generalised Gauss-Laguerre nodes and validated
  against adaptive quadrature.
* Frechet bounds for subclonal Rv0678 and mmpL5 loss of function that short reads cannot phase.
* A logit random-effects model for rare-variant resistance proportions. It replaces the moment-matched Beta
  prior whose pseudo-count was uncapped (Verify v3 N2).

Nothing here changes a call. Callers decide how a probability is shown.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy import integrate, special, stats

T_DF = 4.0
LAGUERRE_NODES = 40
KAPPA_CAP = 100.0
TAU_GRID = np.exp(np.linspace(np.log(0.05), np.log(3.0), 60))
TAU_PRIOR_FLOOR = 0.3
PRIOR_DRIVEN_CONTRACTION = 0.2
THETA_DEFAULT = 0.10


# ---------------------------------------------------------------------------------------------------------
# Section 4.2: prediction under Student-t errors
# ---------------------------------------------------------------------------------------------------------

def prob_above_exact(excess: float, sigma: float, tau: float, df: float = T_DF) -> float:
    """P(z > cutoff) for z = cutoff + excess + delta + sigma * eps, delta ~ N(0, tau^2), eps ~ t(df).

    Adaptive quadrature over delta. This is the reference the fast form is validated against.
    """
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    if tau < 0:
        raise ValueError("tau must not be negative")
    if tau == 0:
        return float(stats.t.cdf(excess / sigma, df))
    width = 14.0 * tau

    def integrand(delta: float) -> float:
        return float(stats.t.cdf((excess + delta) / sigma, df) * stats.norm.pdf(delta, scale=tau))

    value, _ = integrate.quad(integrand, -width, width, limit=400, epsabs=1e-13, epsrel=1e-12)
    return float(value)


def prob_above(excess: float | np.ndarray, sigma: float, tau: float, df: float = T_DF,
               nodes: int = LAGUERRE_NODES) -> float | np.ndarray:
    """Fast form of `prob_above_exact`: E over lambda ~ Gamma(df/2, rate df/2) of Phi(excess / sqrt(s^2/l + t^2)).

    A t variate is a normal variate with variance sigma^2 / lambda, so the delta integral is closed form given
    lambda. Forty generalised Gauss-Laguerre nodes had a worst error of 3.7e-5 on the specification's grid.
    """
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    alpha = df / 2.0
    x, w = special.roots_genlaguerre(nodes, alpha - 1.0)
    lam = x / alpha
    excess_arr = np.asarray(excess, dtype=float)
    scale = np.sqrt(sigma ** 2 / lam + tau ** 2)
    values = stats.norm.cdf(excess_arr[..., None] / scale)
    out = (values * w).sum(axis=-1) / special.gamma(alpha)
    return float(out) if np.ndim(excess) == 0 else out


def false_susceptible_risk(margin: float, sigma: float, tau: float, df: float = T_DF) -> float:
    """P(latent value falls below the cutoff) for a class whose mean sits `margin` above it."""
    return float(prob_above(-margin, sigma, tau, df))


def gaussian_flattened_tail(margin: float, sigma: float, tau: float, df: float = T_DF) -> float:
    """Variance-matched Gaussian approximation. It understates the algebraic t tail."""
    variance = sigma ** 2 * df / (df - 2.0) + tau ** 2
    return float(stats.norm.cdf(-margin / np.sqrt(variance)))


def v2_closed_form_tail(margin: float, sigma: float, tau: float) -> float:
    """The v2 identity E Phi[(mu + delta) / sigma] = Phi[mu / sqrt(sigma^2 + tau^2)]. Valid for Gaussian errors only."""
    return float(stats.norm.cdf(-margin / np.sqrt(sigma ** 2 + tau ** 2)))


def naive_t_scale_tail(margin: float, sigma: float, tau: float, df: float = T_DF) -> float:
    """t CDF at the Gaussian-combined scale. It overstates the tail when tau is large."""
    return float(stats.t.cdf(-margin / np.sqrt(sigma ** 2 + tau ** 2), df))


# ---------------------------------------------------------------------------------------------------------
# Section 4.4: Frechet bounds for subclonal epistasis
# ---------------------------------------------------------------------------------------------------------

def frechet_bounds(rv_lof: float, pump_lof: float) -> tuple[float, float]:
    """Bounds on the fraction of cells with Rv0678 loss of function and an intact mmpL5.

    Short reads give the two marginal fractions A and B but not their overlap. The joint fraction of
    "A and not B" lies in [max(0, A - B), min(A, 1 - B)].
    """
    for name, value in (("rv_lof", rv_lof), ("pump_lof", pump_lof)):
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be a fraction between 0 and 1")
    return max(0.0, rv_lof - pump_lof), min(rv_lof, 1.0 - pump_lof)


VetoState = Literal["not_applicable", "veto_off", "veto_on", "refer"]


def veto_state(rv_lof: float, pump_lof: float, theta: float = THETA_DEFAULT) -> VetoState:
    """Compare the bounds with the critical resistant proportion theta.

    The lower bound at or above theta means resistant cells remain, so the veto is off. An upper bound below
    theta means too few resistant cells remain, so the veto is on. In between the data cannot decide and the
    sample goes to the laboratory. The veto lowers a Resistant call to unresolved and never to Susceptible.
    """
    if rv_lof <= 0.0:
        return "not_applicable"
    lower, upper = frechet_bounds(rv_lof, pump_lof)
    if lower >= theta:
        return "veto_off"
    if upper < theta:
        return "veto_on"
    return "refer"


# ---------------------------------------------------------------------------------------------------------
# Section 4.3: logit random-effects shrinkage (replaces the moment-matched Beta prior, N2)
# ---------------------------------------------------------------------------------------------------------

def beta_pseudo_count(mean: float, tau: float, cap: float = KAPPA_CAP) -> float:
    """Beta approximation of a logit-normal prior: kappa = 1 / (tau^2 * f * (1 - f)), capped."""
    mean = min(max(float(mean), 1e-6), 1.0 - 1e-6)
    if tau <= 0:
        return float(cap)
    return float(min(1.0 / (tau ** 2 * mean * (1.0 - mean)), cap))


@dataclass(frozen=True)
class GroupPosterior:
    """Posterior summary of one group's resistance proportion."""

    k: int
    n: int
    raw: float
    mean: float
    lower: float
    upper: float
    weight_local: float


@dataclass(frozen=True)
class ClassFit:
    """A fitted class: shared logit mean mu, between-group spread tau and each group's posterior."""

    mu: float
    tau: float
    groups: list[GroupPosterior]
    log_marginal: float

    @property
    def effective_kappa(self) -> float:
        """Pseudo-isolates implied by tau at the class mean."""
        return beta_pseudo_count(float(special.expit(self.mu)), self.tau)


_U_GRID = np.linspace(-7.0, 7.0, 1401)
_U_STEP = float(_U_GRID[1] - _U_GRID[0])
_U_WEIGHT = stats.norm.pdf(_U_GRID) * _U_STEP


def _group_log_terms(k: np.ndarray, n: np.ndarray, mu: float, tau: float) -> np.ndarray:
    """log P(k_j | u_i) + log phi(u_i) * step, shape (groups, grid)."""
    p = special.expit(mu + tau * _U_GRID)
    p = np.clip(p, 1e-12, 1.0 - 1e-12)
    log_binom = k[:, None] * np.log(p)[None, :] + (n - k)[:, None] * np.log1p(-p)[None, :]
    return log_binom + np.log(_U_WEIGHT)[None, :]


def _log_marginal(k: np.ndarray, n: np.ndarray, mu: float, tau: float) -> float:
    terms = _group_log_terms(k, n, mu, tau)
    return float(special.logsumexp(terms, axis=1).sum())


def _best_mu(k: np.ndarray, n: np.ndarray, tau: float) -> tuple[float, float]:
    """Profile the shared mean on a grid, then refine. Returns (mu, log marginal)."""
    coarse = np.linspace(-9.0, 5.0, 57)
    values = np.array([_log_marginal(k, n, m, tau) for m in coarse])
    centre = float(coarse[int(values.argmax())])
    fine = np.linspace(centre - 0.5, centre + 0.5, 41)
    fine_values = np.array([_log_marginal(k, n, m, tau) for m in fine])
    i = int(fine_values.argmax())
    return float(fine[i]), float(fine_values[i])


def _group_posteriors(k: np.ndarray, n: np.ndarray, mu: float, tau: float) -> list[GroupPosterior]:
    p = special.expit(mu + tau * _U_GRID)
    order = np.argsort(p)
    out: list[GroupPosterior] = []
    kappa = beta_pseudo_count(float(special.expit(mu)), tau)
    terms = _group_log_terms(k, n, mu, tau)
    for j in range(len(k)):
        post = np.exp(terms[j] - special.logsumexp(terms[j]))
        cdf = np.cumsum(post[order])
        lo = float(p[order][np.searchsorted(cdf, 0.025)])
        hi = float(p[order][min(np.searchsorted(cdf, 0.975), len(p) - 1)])
        out.append(GroupPosterior(
            k=int(k[j]), n=int(n[j]), raw=float(k[j] / n[j]) if n[j] else float("nan"),
            mean=float((post * p).sum()), lower=lo, upper=hi,
            weight_local=float(n[j] / (n[j] + kappa)),
        ))
    return out


def fit_logit_random_effects(k, n, tau: float) -> ClassFit:
    """Fit mu by marginal likelihood at a fixed tau and return every group's posterior.

    Rows are the groups of one class (sites, lineages or variants). Groups with n == 0 keep the class prior.
    """
    k = np.asarray(k, dtype=float)
    n = np.asarray(n, dtype=float)
    if k.shape != n.shape or k.ndim != 1:
        raise ValueError("k and n must be one-dimensional arrays of equal length")
    if np.any(k < 0) or np.any(k > n):
        raise ValueError("k must lie between 0 and n")
    if tau <= 0:
        raise ValueError("tau must be positive")
    mu, log_marginal = _best_mu(k, n, tau)
    return ClassFit(mu=mu, tau=float(tau), groups=_group_posteriors(k, n, mu, tau), log_marginal=log_marginal)


@dataclass(frozen=True)
class TauPosterior:
    """Posterior of the between-group spread with its contraction diagnostic."""

    grid: np.ndarray
    density: np.ndarray
    mean: float
    sd: float
    prior_sd: float
    contraction: float

    @property
    def prior_driven(self) -> bool:
        return self.contraction < PRIOR_DRIVEN_CONTRACTION


def tau_posterior(k, n, prior_scale: float) -> TauPosterior:
    """Posterior of tau under a half-normal prior with scale `max(prior_scale, 0.3)`.

    Contraction is 1 - posterior variance / prior variance. A value below 0.2 means the data barely moved the
    prior, so any statement that depends on tau is prior-driven.
    """
    k = np.asarray(k, dtype=float)
    n = np.asarray(n, dtype=float)
    scale = max(float(prior_scale), TAU_PRIOR_FLOOR)
    log_like = np.array([_best_mu(k, n, float(t))[1] for t in TAU_GRID])
    log_prior = stats.halfnorm.logpdf(TAU_GRID, scale=scale)
    jacobian = np.log(TAU_GRID)  # the grid is uniform in log tau
    log_post = log_like + log_prior + jacobian
    post = np.exp(log_post - special.logsumexp(log_post))
    prior = np.exp(log_prior + jacobian - special.logsumexp(log_prior + jacobian))
    mean = float((post * TAU_GRID).sum())
    sd = float(np.sqrt((post * (TAU_GRID - mean) ** 2).sum()))
    prior_mean = float((prior * TAU_GRID).sum())
    prior_sd = float(np.sqrt((prior * (TAU_GRID - prior_mean) ** 2).sum()))
    contraction = float(1.0 - sd ** 2 / prior_sd ** 2)
    return TauPosterior(TAU_GRID, post, mean, sd, prior_sd, contraction)


def class_predictive(k_train, n_train, tau: float, n_new: int, shift: float = 0.0) -> np.ndarray:
    """Predictive distribution of the resistant count among `n_new` carriers at a site not seen in training.

    The class mean has a flat prior on a grid and is integrated out, and the new site draws its own deviation
    from N(0, tau^2). `shift` moves the class logit, for example by a prevalence offset. Returns P(K = 0..n_new).
    """
    k = np.asarray(k_train, dtype=float)
    n = np.asarray(n_train, dtype=float)
    if k.shape != n.shape or k.ndim != 1 or k.size == 0:
        raise ValueError("training counts must be non-empty one-dimensional arrays of equal length")
    if np.any(k < 0) or np.any(k > n):
        raise ValueError("k must lie between 0 and n")
    if tau <= 0 or n_new < 0:
        raise ValueError("tau must be positive and n_new must not be negative")
    mu_grid = np.linspace(-10.0, 6.0, 161)
    log_post = np.array([_log_marginal(k, n, float(m), tau) for m in mu_grid])
    weights = np.exp(log_post - special.logsumexp(log_post))
    counts = np.arange(n_new + 1)
    pmf = np.zeros(n_new + 1)
    for m, w in zip(mu_grid, weights):
        if w < 1e-12:
            continue
        p = np.clip(special.expit(m + shift + tau * _U_GRID), 1e-12, 1.0 - 1e-12)
        log_binom = (special.gammaln(n_new + 1) - special.gammaln(counts + 1) - special.gammaln(n_new - counts + 1))
        log_pk = log_binom[:, None] + counts[:, None] * np.log(p)[None, :] + (n_new - counts)[:, None] * np.log1p(-p)[None, :]
        pmf += w * (np.exp(log_pk) * _U_WEIGHT[None, :]).sum(axis=1)
    return pmf / pmf.sum()


def central_count_interval(pmf: np.ndarray, level: float = 0.90) -> tuple[int, int]:
    """Smallest central interval of counts holding at least `level` probability, tail mass split evenly."""
    tail = (1.0 - level) / 2.0
    cdf = np.cumsum(pmf)
    low = int(np.searchsorted(cdf, tail, side="left"))
    high = int(np.searchsorted(cdf, 1.0 - tail, side="left"))
    return low, min(high, len(pmf) - 1)


def odds_interval(probability: float, tau: float, z: float = 1.959964) -> tuple[float, float, float]:
    """Multiplicative odds factor exp(z * tau) and the interval it gives around a probability.

    With no local resistant isolates a class probability keeps only the hierarchy's spread. For tau = 0.85 the
    factor is 5.3, so a 41% probability becomes [12%, 79%].
    """
    factor = float(np.exp(z * tau))
    odds = probability / (1.0 - probability)
    low, high = odds / factor, odds * factor
    return factor, float(low / (1.0 + low)), float(high / (1.0 + high))
