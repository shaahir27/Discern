"""Pillar 1 passenger and modifier candidates (Verify v3 section 4.5).

A variant that looks resistant only because it travels with a lineage or a source is a passenger. A variant
that lowers resistance in the presence of a driver is a modifier. This module flags candidates from carrier
counts split by source. A flag lowers priority through the posterior and the capacity threshold. It never sets
a hard rule and never makes a call Susceptible.
"""
from __future__ import annotations

import math

import pandas as pd

from .transport import mantel_haenszel_lr, pooled_lr

MIN_CARRIERS = 20
MIN_SOURCES = 2
MIN_SOURCE_CARRIERS = 5

COLUMNS = ["variant", "source", "n_carriers", "n_resistant"]


def passenger_candidates(counts: pd.DataFrame, totals: dict[str, tuple[int, int]]) -> pd.DataFrame:
    """One row per variant with pooled and source-stratified likelihood ratios and a flag.

    `counts` has one row per variant and source: variant, source, n_carriers, n_resistant. `totals` gives each
    source's (resistant, susceptible) isolates. The ratio is P(carrier | resistant) / P(carrier | susceptible).
    A candidate has at least 20 carriers, at least two sources with five or more, and a stratified ratio whose
    95% interval lies below 1.
    """
    missing = [c for c in COLUMNS if c not in counts.columns]
    if missing:
        raise ValueError(f"counts is missing columns: {missing}")
    unknown = set(counts.source) - set(totals)
    if unknown:
        raise ValueError(f"no totals for sources: {sorted(unknown)}")
    if (counts.n_resistant > counts.n_carriers).any() or (counts[["n_carriers", "n_resistant"]] < 0).any().any():
        raise ValueError("resistant carriers must lie between 0 and carriers")

    rows = []
    for variant, group in counts.groupby("variant", sort=True):
        by_source = group.set_index("source")
        sources = list(totals)
        a = [int(by_source.n_resistant.get(s, 0)) for s in sources]
        carriers = [int(by_source.n_carriers.get(s, 0)) for s in sources]
        b = [c - r for c, r in zip(carriers, a)]
        n_r = [totals[s][0] for s in sources]
        n_s = [totals[s][1] for s in sources]
        stratified = mantel_haenszel_lr(a, b, n_r, n_s)
        per_source = {}
        for s, ak, bk, r_tot, s_tot in zip(sources, a, b, n_r, n_s):
            per_source[s] = (ak / r_tot) / (bk / s_tot) if ak > 0 and bk > 0 and r_tot and s_tot else float("nan")
        informative = [v for v in per_source.values() if not math.isnan(v) and v > 0]
        conflict = bool(informative) and min(informative) < 1.0 < max(informative)
        enough = (sum(carriers) >= MIN_CARRIERS
                  and sum(c >= MIN_SOURCE_CARRIERS for c in carriers) >= MIN_SOURCES)
        rows.append({
            "variant": variant,
            "n_carriers": sum(carriers),
            "n_resistant": sum(a),
            "pct_resistant": sum(a) / sum(carriers) if sum(carriers) else float("nan"),
            "lr_pooled": pooled_lr(a, b, n_r, n_s),
            "lr_stratified": stratified.ratio,
            "lr_lower": stratified.lower,
            "lr_upper": stratified.upper,
            **{f"lr_{s}": v for s, v in per_source.items()},
            "source_conflict": conflict,
            "enough_evidence": enough,
            "lowers_resistance_candidate": bool(enough and not math.isnan(stratified.upper) and stratified.upper < 1.0),
        })
    return pd.DataFrame(rows)
