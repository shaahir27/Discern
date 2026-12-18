"""Pillar 1 assay anchoring and transport (Verify v3 section 4.1 and 4.4).

Everything here works on the log2 MIC scale of the assay that produced a label, and on source-stratified
class likelihood ratios. It reads tables and returns numbers. It never edits a call.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np
from scipy import optimize, special, stats

# Critical concentrations in mg/L. A reading above the cutoff is resistant.
CUTOFF = {"UKMYC": 0.25, "MGIT960": 1.0}
SOURCE_ASSAY = {"CRyPTIC": "UKMYC", "NICD": "MGIT960"}
BORDERLINE_DILUTIONS = 1

_MIC = re.compile(r"\s*(<=|>=|<|>|=)?\s*([0-9]*\.?[0-9]+)\s*")


def parse_mic(value) -> tuple[float, float] | None:
    """Interval of log2 MIC implied by one reading, or None when there is no reading.

    A reading of x on a two-fold dilution series means the true MIC lies in (x / 2, x], so the interval is
    (log2 x - 1, log2 x]. "<=x" has no lower bound, and ">x" has no upper bound.
    """
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    match = _MIC.fullmatch(str(value))
    if not match:
        raise ValueError(f"cannot read MIC value: {value!r}")
    op, number = match.group(1) or "=", float(match.group(2))
    if number <= 0:
        raise ValueError(f"MIC must be positive: {value!r}")
    top = math.log2(number)
    if op in ("<=", "<"):
        return -math.inf, top
    if op in (">", ">="):
        return top, math.inf
    return top - 1.0, top


def reading_log2(value) -> float | None:
    """log2 of the reported concentration, ignoring any inequality sign."""
    if parse_mic(value) is None:
        return None
    return math.log2(float(_MIC.fullmatch(str(value)).group(2)))


def mic_band(value, assay: str) -> str | None:
    """clear_s, borderline or clear_r for one reading under the assay's cutoff.

    Borderline is within one dilution of the cutoff on either side. A censored reading ("<=x" or ">x") is
    assigned at its bound, as registered in D020.
    """
    reading = reading_log2(value)
    if reading is None:
        return None
    steps = round(reading - math.log2(CUTOFF[assay]))
    if steps < -BORDERLINE_DILUTIONS:
        return "clear_s"
    if steps > BORDERLINE_DILUTIONS:
        return "clear_r"
    return "borderline"


# ---------------------------------------------------------------------------------------------------------
# Section 4.1: wild-type contamination at high-prevalence sites
# ---------------------------------------------------------------------------------------------------------

def wildtype_contamination(prevalence: float, genotypic_sensitivity: float) -> float:
    """Share of genotype-wild-type isolates that are phenotypically resistant.

    Resistant isolates without a known variant sit among the wild-type ones. At 84% genotypic sensitivity this
    is about 0.3% at 2% prevalence, 3.8% at 20% and 13.8% at 50%.
    """
    if not 0.0 <= prevalence <= 1.0 or not 0.0 <= genotypic_sensitivity <= 1.0:
        raise ValueError("prevalence and sensitivity must be fractions")
    invisible = prevalence * (1.0 - genotypic_sensitivity)
    return invisible / (invisible + (1.0 - prevalence))


def anchor_status(has_interval_mic: bool) -> str:
    """Binary-only sites cannot identify headroom beyond the wild-type false-resistant rate."""
    return "mic_anchored" if has_interval_mic else "prior_driven"


# ---------------------------------------------------------------------------------------------------------
# Censored location estimation (used for wild-type baselines and modifier shifts)
# ---------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class CensoredFit:
    location: float
    scale: float
    n: int
    log_likelihood: float


def fit_censored_location(lower, upper, df: float | None = None, weights=None) -> CensoredFit:
    """Maximum-likelihood location and scale for interval-censored log2 MICs.

    `lower` and `upper` are per-isolate interval bounds (use -inf and +inf for open ends). Errors are normal
    when df is None and Student-t with `df` degrees of freedom otherwise. `weights` are optional case counts,
    so a table of unique intervals gives the same fit as the expanded data.
    """
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    if lo.shape != hi.shape or lo.ndim != 1 or lo.size == 0:
        raise ValueError("lower and upper must be non-empty one-dimensional arrays of equal length")
    if np.any(hi < lo):
        raise ValueError("every upper bound must be at least its lower bound")
    w = np.ones(lo.shape) if weights is None else np.asarray(weights, dtype=float)
    if w.shape != lo.shape or np.any(w < 0) or w.sum() <= 0:
        raise ValueError("weights must be non-negative, match the data and not all be zero")
    dist = stats.norm if df is None else stats.t(df)
    finite = np.concatenate([lo[np.isfinite(lo)], hi[np.isfinite(hi)]])
    start = float(np.median(finite)) if finite.size else 0.0

    def negative(params: np.ndarray) -> float:
        loc, log_scale = params
        scale = math.exp(log_scale)
        upper_cdf = dist.cdf((hi - loc) / scale)
        lower_cdf = dist.cdf((lo - loc) / scale)
        mass = np.clip(upper_cdf - lower_cdf, 1e-300, None)
        return float(-(w * np.log(mass)).sum())

    result = optimize.minimize(negative, x0=np.array([start, 0.0]), method="Nelder-Mead",
                               options={"xatol": 1e-7, "fatol": 1e-9, "maxiter": 2000})
    return CensoredFit(float(result.x[0]), float(math.exp(result.x[1])), round(w.sum()), float(-result.fun))


# ---------------------------------------------------------------------------------------------------------
# Section 4.4: source-stratified likelihood ratios and the transport offset
# ---------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class StratifiedRatio:
    ratio: float
    log_ratio: float
    log_se: float
    lower: float
    upper: float
    strata: int


def mantel_haenszel_lr(class_resistant, class_susceptible, total_resistant, total_susceptible) -> StratifiedRatio:
    """Mantel-Haenszel common ratio of P(class | R) to P(class | S) across strata.

    Each stratum is a source (or assay). Pooling the counts first mixes sources with different prevalence and
    can manufacture a signal; the stratified estimator cannot. The interval uses the Greenland-Robins variance.
    """
    a = np.asarray(class_resistant, dtype=float)
    b = np.asarray(class_susceptible, dtype=float)
    n1 = np.asarray(total_resistant, dtype=float)
    n0 = np.asarray(total_susceptible, dtype=float)
    if not (a.shape == b.shape == n1.shape == n0.shape) or a.ndim != 1:
        raise ValueError("all four inputs must be one-dimensional arrays of equal length")
    if np.any(a > n1) or np.any(b > n0) or np.any(a < 0) or np.any(b < 0):
        raise ValueError("class counts must lie between 0 and their group totals")
    total = n1 + n0
    keep = total > 0
    a, b, n1, n0, total = a[keep], b[keep], n1[keep], n0[keep], total[keep]
    numerator = float((a * n0 / total).sum())
    denominator = float((b * n1 / total).sum())
    if numerator == 0.0 or denominator == 0.0:
        return StratifiedRatio(float("nan"), float("nan"), float("nan"), float("nan"), float("nan"), int(keep.sum()))
    ratio = numerator / denominator
    cases = a + b
    variance = float(((n1 * n0 * cases - a * b * total) / total ** 2).sum()) / (numerator * denominator)
    se = math.sqrt(max(variance, 0.0))
    log_ratio = math.log(ratio)
    return StratifiedRatio(ratio, log_ratio, se, math.exp(log_ratio - 1.959964 * se),
                           math.exp(log_ratio + 1.959964 * se), int(keep.sum()))


def pooled_lr(class_resistant, class_susceptible, total_resistant, total_susceptible) -> float:
    """P(class | R) / P(class | S) with the strata added together first. Shown only to expose the pooling bias."""
    a = float(np.sum(class_resistant))
    b = float(np.sum(class_susceptible))
    n1 = float(np.sum(total_resistant))
    n0 = float(np.sum(total_susceptible))
    if a == 0 or b == 0 or n1 == 0 or n0 == 0:
        return float("nan")
    return (a / n1) / (b / n0)


def logit(p: float) -> float:
    return float(special.logit(min(max(p, 1e-12), 1.0 - 1e-12)))


def transport_logit(p_joint: float, rho_site: float, rho_train: float, delta: float = 0.0) -> float:
    """logit P_site = logit P_joint + [logit rho_site - logit rho_train] + delta, on the log-odds scale.

    `delta` is log[LR_site(c) / LR_train(c)] for the dominant class only. With the training prevalence and no
    class shift it returns the input unchanged.
    """
    return logit(p_joint) + logit(rho_site) - logit(rho_train) + delta


def transport_probability(p_joint: float, rho_site: float, rho_train: float, delta: float = 0.0) -> float:
    return float(special.expit(transport_logit(p_joint, rho_site, rho_train, delta)))


def class_shift(lr_site: float, lr_train: float) -> float:
    """Delta_s(c) = log[LR_s(c) / LR_train(c)]. Zero when either ratio is undefined, so a class never shifts on no evidence."""
    if not (lr_site > 0 and lr_train > 0) or math.isnan(lr_site) or math.isnan(lr_train):
        return 0.0
    return math.log(lr_site / lr_train)
