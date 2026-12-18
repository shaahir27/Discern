"""Unsupervised local prevalence estimation using Maximum Likelihood Label Shift (MLLS).

Applies the Saerens-Latinne-Decaestecker / Alexandari et al. EM fixed-point solver
on Platt-calibrated Tier B probabilities to recover true local bedaquiline resistance
prevalence from unlabeled batch sequences with bootstrap confidence intervals.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from scipy.optimize import brentq

from .longitudinal import parse_timepoint_date

MIN_BATCH_N = 30
PI_MIN = 1e-4
PI_MAX = 0.99
MAX_ITER = 200
TOL = 1e-7


def _mlls_em(p: np.ndarray, pi_tr: float) -> tuple[float, bool, int]:
    """Fixed-point EM solver for label shift likelihood maximization."""
    pi_hat = float(np.clip(pi_tr, PI_MIN, PI_MAX))
    for it in range(1, MAX_ITER + 1):
        w1 = pi_hat / pi_tr
        w0 = (1.0 - pi_hat) / (1.0 - pi_tr)
        denom = w1 * p + w0 * (1.0 - p)
        q = (w1 * p) / np.maximum(denom, 1e-12)
        pi_next = float(np.clip(q.mean(), PI_MIN, PI_MAX))
        if abs(pi_next - pi_hat) < TOL:
            return pi_next, True, it
        pi_hat = pi_next
    return pi_hat, False, MAX_ITER


def _prior_fit(p: np.ndarray, pi_tr: float, beta_anchor: bool) -> tuple[float, bool, int, bool]:
    positive = p / pi_tr
    negative = (1 - p) / (1 - pi_tr)
    slope = positive - negative
    boundary = bool(np.sum(slope / (negative + PI_MIN * slope)) <= 0)
    if not beta_anchor:
        estimate, converged, iterations = (PI_MIN, True, 0) if boundary else _mlls_em(p, pi_tr)
        return estimate, converged, iterations, boundary

    def derivative(pi: float) -> float:
        # Beta(1.5, 28.5) adds its log-density to the label-shift likelihood.
        return float(np.sum(slope / (negative + pi * slope)) + 0.5 / pi - 27.5 / (1 - pi))

    estimate = brentq(derivative, 1e-12, 1 - 1e-12, xtol=1e-10)
    return float(estimate), True, 0, boundary


def estimate_prevalence_mlls(
    probs_train_prior: Sequence[float],
    pi_tr: float,
    *,
    n_bootstrap: int = 200,
    seed: int = 42,
    beta_anchor: bool = False,
) -> dict[str, Any]:
    """Estimate true local prevalence from Platt-calibrated probabilities under label shift."""
    arr = np.asarray(probs_train_prior, dtype=float)
    arr = np.clip(arr, 1e-6, 1.0 - 1e-6)
    n = len(arr)

    if n < MIN_BATCH_N:
        return {
            "status": "insufficient_n",
            "n": n,
            "min_n": MIN_BATCH_N,
            "pi_hat": None,
            "ci95_low": None,
            "ci95_high": None,
            "converged": False,
            "usable_for_prefill": False,
            "boundary_collapse": False,
            "n_iter": 0,
            "note": (
                f"Batch has {n} distinct patients (minimum {MIN_BATCH_N} required for reliable "
                "prevalence estimation). Using manual/default prevalence."
            ),
        }

    pi_hat, converged, n_iter, boundary = _prior_fit(arr, pi_tr, beta_anchor)

    # Bootstrap 95% confidence intervals
    rng = np.random.default_rng(seed)
    boot_estimates = np.empty(n_bootstrap, dtype=float)
    for b in range(n_bootstrap):
        resample = rng.choice(arr, size=n, replace=True)
        b_pi, _, _, _ = _prior_fit(resample, pi_tr, beta_anchor)
        boot_estimates[b] = b_pi

    ci_low = float(np.percentile(boot_estimates, 2.5))
    ci_high = float(np.percentile(boot_estimates, 97.5))

    return {
        "status": "boundary" if boundary and not beta_anchor else "estimated",
        "n": n,
        "min_n": MIN_BATCH_N,
        "pi_hat": round(pi_hat, 4),
        "ci95_low": round(ci_low, 4),
        "ci95_high": round(ci_high, 4),
        "converged": converged,
        "usable_for_prefill": converged and not boundary,
        "boundary_collapse": boundary,
        "n_iter": n_iter,
        "method": "Beta-anchored MLLS" if beta_anchor else "MLLS (Saerens/Alexandari EM)",
        "note": "The unanchored estimate hits its lower boundary. Enter a local prevalence."
        if boundary else "",
    }


def deduplicate_patient_probabilities(records: Sequence[dict[str, Any]]) -> list[float]:
    """Extract exactly one baseline probability per distinct patient to avoid longitudinal bias."""
    baselines: dict[tuple[bool, str], tuple[tuple[float, str], float]] = {}
    for r in records:
        sid = str(r.get("sample_id") or "").strip()
        patient = str(r.get("patient_id") or "").strip()
        if not patient and not sid:
            continue
        p = r.get("probability_train")
        if p is None:
            p = r.get("probability")
        if p is not None:
            date, _ = parse_timepoint_date(r.get("collection_date"))
            key = (bool(patient), patient or sid)
            order = (date if date is not None else float("inf"), sid)
            if key not in baselines or order < baselines[key][0]:
                baselines[key] = (order, float(p))
    return [probability for _, probability in baselines.values()]
