"""Pillar 1 candidate features (Verify v3 section 4.4, 4.5, 5 and defect N5).

Every option has a default that reproduces the golden F2 tables exactly, so a candidate differs from the golden
model only in the one setting it changes. Nothing here is used by the live predictor.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features import CORE

AGGREGATIONS = ("max", "capped_sum", "noisy_or")
EPISTASIS = ("product", "minus", "min", "minus_and_min")
AGG1_GOLDEN = ["rv_missense", "rv_mis_dbd", "rv_indel", "rv_stop", "rv_prom", "atpE_any", "pepQ_any"]
AGG1_SPLIT = ["rv_missense", "rv_mis_dbd", "rv_indel", "rv_stop", "rv_prom",
              "atpE_missense", "atpE_other", "pepQ_lof", "pepQ_missense"]
AGG2 = {
    "product": ["mmpL5_LoF", "rv_x_L5LoF"],
    "minus": ["mmpL5_LoF", "rv_minus_L5"],
    "min": ["mmpL5_LoF", "rv_min_L5"],
    "minus_and_min": ["mmpL5_LoF", "rv_minus_L5", "rv_min_L5"],
}


def hill(frs: np.ndarray | pd.Series, k: float) -> np.ndarray | pd.Series:
    """Concave allele-fraction response g(f) = f / (f + K)."""
    if k <= 0:
        raise ValueError("K must be positive")
    return frs / (frs + k)


def combine(values: pd.Series, how: str) -> float:
    """Combine the allele fractions of distinct variants in one class."""
    if how == "max":
        return float(values.max())
    if how == "capped_sum":
        return float(min(1.0, values.sum()))
    if how == "noisy_or":
        return float(1.0 - np.prod(1.0 - values.clip(0.0, 1.0)))
    raise ValueError(f"unknown aggregation: {how}")


def candidate_tables(m: pd.DataFrame, ids, frs_min: float = 0.1, dbd=(34, 99), aggregation: str = "max",
                     hill_k: float | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(core, aggregates) for a candidate. Defaults equal `features.sample_tables`.

    The floor applies to the recorded allele fraction. A Hill response is applied after the floor.
    """
    if aggregation not in AGGREGATIONS:
        raise ValueError(f"aggregation must be one of {AGGREGATIONS}")
    index = pd.Index(ids)
    mm = m[~m.IS_SYN & ~m.IS_NULL & (m.FRSf >= frs_min)].copy()
    if hill_k is not None:
        mm["FRSf"] = hill(mm.FRSf, hill_k)
    core = mm[mm.GENE.isin(CORE)].groupby(["UNIQUEID", "MUT"]).FRSf.max().unstack(fill_value=0.0).reindex(index, fill_value=0.0)

    # One value per distinct variant first, so a repeated row never counts twice.
    distinct = mm.groupby(["UNIQUEID", "GENE", "MUT"], as_index=False).agg(
        FRSf=("FRSf", "max"), is_mis=("is_mis", "first"), is_indel=("is_indel", "first"), is_stop=("is_stop", "first"),
        is_prom=("is_prom", "first"), pos=("pos", "first"))
    rv = distinct[distinct.GENE == "Rv0678"]
    lof = distinct.is_indel | distinct.is_stop

    def agg(frame: pd.DataFrame) -> pd.Series:
        if frame.empty:
            return pd.Series(0.0, index=index)
        return frame.groupby("UNIQUEID").FRSf.apply(lambda s: combine(s, aggregation)).reindex(index, fill_value=0.0)

    out = pd.DataFrame(index=index)
    out["rv_missense"] = agg(rv[rv.is_mis])
    out["rv_mis_dbd"] = agg(rv[rv.is_mis & rv.pos.between(dbd[0], dbd[1])])
    out["rv_indel"] = agg(rv[rv.is_indel])
    out["rv_stop"] = agg(rv[rv.is_stop])
    out["rv_prom"] = agg(rv[rv.is_prom])
    out["atpE_any"] = agg(distinct[distinct.GENE == "atpE"])
    out["pepQ_any"] = agg(distinct[distinct.GENE == "pepQ"])
    out["atpE_missense"] = agg(distinct[(distinct.GENE == "atpE") & distinct.is_mis & ~lof])
    out["atpE_other"] = agg(distinct[(distinct.GENE == "atpE") & ~(distinct.is_mis & ~lof)])
    out["pepQ_lof"] = agg(distinct[(distinct.GENE == "pepQ") & lof])
    out["pepQ_missense"] = agg(distinct[(distinct.GENE == "pepQ") & ~lof])
    out["mmpL5_LoF"] = agg(distinct[(distinct.GENE == "mmpL5") & lof])
    out["rv_any"] = agg(rv[rv.is_mis | rv.is_indel | rv.is_stop | rv.is_prom])
    if aggregation == "max":
        out["rv_any"] = out[["rv_missense", "rv_indel", "rv_stop", "rv_prom"]].max(axis=1)
    a, b = out.rv_any, out.mmpL5_LoF
    out["rv_x_L5LoF"] = a * b
    out["rv_minus_L5"] = (a - b).clip(lower=0.0)
    out["rv_min_L5"] = np.minimum(a, b)
    return core, out


def design_matrix(core: pd.DataFrame, a: pd.DataFrame, vocab: list[str], split: bool = False,
                  epistasis: str = "product") -> pd.DataFrame:
    """Vocabulary columns followed by the chosen aggregates."""
    if epistasis not in EPISTASIS:
        raise ValueError(f"epistasis must be one of {EPISTASIS}")
    columns = (AGG1_SPLIT if split else AGG1_GOLDEN) + AGG2[epistasis]
    return pd.concat([core.reindex(columns=vocab, fill_value=0.0), a[columns]], axis=1)
