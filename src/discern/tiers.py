"""Pillar 1 decision labels (Verify v3 section 4.6).

The labels describe what a posterior and its 95% interval support. None of them is "Susceptible": a model
that cannot see a mechanism must not clear a sample. A label never replaces the Tier A catalogue call.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

RESISTANT_PROBABLE: Final = "Resistant-probable"
LIKELY_CONFIRM: Final = "Likely, confirm"
POSSIBLE: Final = "Possible, test if capacity"
LOW_CONCERN: Final = "Low concern"
INDETERMINATE: Final = "Indeterminate"
LABELS: Final = (RESISTANT_PROBABLE, LIKELY_CONFIRM, POSSIBLE, LOW_CONCERN, INDETERMINATE)

P_PROBABLE: Final = 0.90
L_PROBABLE: Final = 0.50
P_LIKELY: Final = 0.50
U_LOW: Final = 0.05


@dataclass(frozen=True)
class Tier:
    """A label with the reason it was chosen and whether it asks for a laboratory test."""

    label: str
    refer: bool
    reason: str


def tau_cap(upper_bounds, capacity: int) -> float:
    """Smallest threshold t with at most `capacity` upper bounds at or above it.

    With room for everyone the threshold is 0. Otherwise it is the float just above the (capacity + 1)-th largest
    upper bound, so ties at the boundary are not referred beyond capacity.
    """
    if capacity < 0:
        raise ValueError("capacity must not be negative")
    values = sorted((float(u) for u in upper_bounds), reverse=True)
    for value in values:
        if math.isnan(value) or not 0.0 <= value <= 1.0:
            raise ValueError("upper bounds must be probabilities")
    if len(values) <= capacity:
        return 0.0
    return math.nextafter(values[capacity], math.inf)


def assign_tier(p: float, lower: float, upper: float, stable: bool = True, cap: float | None = None) -> Tier:
    """Label one sample from its posterior P and 95% interval [lower, upper].

    `stable` says the label holds at tau_R = 0.5, 0.85 and 1.2. `cap` is the capacity threshold; when absent
    it equals the low-concern bound, so every sample that is not low concern may be tested.
    """
    for name, value in (("p", p), ("lower", lower), ("upper", upper)):
        if math.isnan(value) or not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be a probability")
    if not lower <= p <= upper:
        raise ValueError("the posterior must lie inside its interval")
    cap = U_LOW if cap is None else cap
    if p >= P_PROBABLE and lower >= L_PROBABLE and stable:
        return Tier(RESISTANT_PROBABLE, True, "posterior at least 0.90, interval floor at least 0.50, stable across tau")
    if p >= P_LIKELY and lower < L_PROBABLE:
        return Tier(LIKELY_CONFIRM, True, "posterior at least 0.50 but the interval reaches below 0.50")
    if p >= P_LIKELY:
        return Tier(INDETERMINATE, True, "posterior at least 0.50 without meeting the Resistant-probable conditions")
    if upper < U_LOW:
        return Tier(LOW_CONCERN, False, "upper bound below 0.05")
    if upper >= cap:
        return Tier(POSSIBLE, True, "upper bound reaches the capacity threshold")
    return Tier(INDETERMINATE, True, "upper bound is not low concern and falls below the capacity threshold")
