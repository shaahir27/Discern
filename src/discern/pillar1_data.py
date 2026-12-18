"""Pillar 1 analysis table: one row per cohort isolate with assay, MIC interval, lineage and mechanism class.

Definitions follow D020 and D021. Nothing here is fitted, so it can be built for any split.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from .transport import SOURCE_ASSAY, mic_band, parse_mic

CORE = ("Rv0678", "atpE", "pepQ")
DBD = (34, 99)
C11A = "Rv0678@c-11a"

# Tie-break order for the dominant class (D021).
CLASS_ORDER = (
    "Rv0678_lof", "atpE_missense", "pepQ_lof", "Rv0678_missense_dbd", "Rv0678_promoter",
    "Rv0678_missense_other", "atpE_other", "pepQ_missense", "Rv0678_other",
)
LOF_CLASSES = ("Rv0678_lof", "pepQ_lof")
WILDTYPE = "wildtype"


def variant_class(gene: str, is_mis: bool, is_indel: bool, is_stop: bool, is_prom: bool, pos: float) -> str | None:
    """Mechanism class of one retained core-gene variant, or None outside the core genes."""
    lof = bool(is_indel or is_stop)
    if gene == "Rv0678":
        if lof:
            return "Rv0678_lof"
        if is_prom:
            return "Rv0678_promoter"
        if is_mis:
            return "Rv0678_missense_dbd" if DBD[0] <= pos <= DBD[1] else "Rv0678_missense_other"
        return "Rv0678_other"
    if gene == "pepQ":
        return "pepQ_lof" if lof else "pepQ_missense"
    if gene == "atpE":
        return "atpE_missense" if (is_mis and not lof) else "atpE_other"
    return None


def retained_core(mutations: pd.DataFrame, floor: float = 0.1) -> pd.DataFrame:
    """Core-gene rows that count as variants: non-synonymous, non-null, at or above the scoring floor."""
    keep = mutations[~mutations.IS_SYN & ~mutations.IS_NULL & mutations.GENE.isin(CORE) & (mutations.FRSf >= floor)].copy()
    keep["cls"] = [
        variant_class(g, bool(a), bool(b), bool(c), bool(d), math.nan if pd.isna(p) else float(p))
        for g, a, b, c, d, p in zip(keep.GENE, keep.is_mis, keep.is_indel, keep.is_stop, keep.is_prom, keep.pos)
    ]
    return keep


def dominant_class(retained: pd.DataFrame) -> pd.Series:
    """Class of each isolate's highest-allele-fraction retained variant; ties follow CLASS_ORDER."""
    order = {name: i for i, name in enumerate(CLASS_ORDER)}
    ranked = retained.assign(_rank=retained.cls.map(order)).sort_values(["UNIQUEID", "FRSf", "_rank"],
                                                                         ascending=[True, False, True])
    return ranked.drop_duplicates("UNIQUEID").set_index("UNIQUEID").cls


def mic_columns(samples: pd.DataFrame) -> pd.DataFrame:
    """Assay, log2 MIC interval and band for each sample's recorded reading."""
    assay = samples.SRC.map(SOURCE_ASSAY)
    intervals = [parse_mic(v) for v in samples.METHOD_MIC]
    low = np.array([i[0] if i else np.nan for i in intervals], dtype=float)
    high = np.array([i[1] if i else np.nan for i in intervals], dtype=float)
    bands = [mic_band(v, a) if i else None for v, a, i in zip(samples.METHOD_MIC, assay, intervals)]
    return pd.DataFrame({"assay": assay.values, "mic_lo": low, "mic_hi": high, "mic_band": bands}, index=samples.index)


def load_lineage(genomes_path: Path) -> pd.DataFrame:
    """LINEAGE and SUBLINEAGE per UNIQUEID from the CRyPTIC v3.4.0 genome table."""
    genomes = pd.read_parquet(genomes_path, columns=["LINEAGE", "SUBLINEAGE"])
    return genomes[~genomes.index.duplicated(keep="first")]


def build_analysis_table(samples: pd.DataFrame, mutations: pd.DataFrame, lineage: pd.DataFrame | None = None,
                         floor: float = 0.1) -> pd.DataFrame:
    """One row per isolate. `samples` and `mutations` are the processed cohort tables."""
    table = samples[["UNIQUEID", "SRC", "SITEID", "SUBJID", "y", "METHOD_MIC"]].copy().reset_index(drop=True)
    table = pd.concat([table, mic_columns(table)], axis=1)
    kept = retained_core(mutations, floor)
    dom = dominant_class(kept)
    table["dominant_class"] = table.UNIQUEID.map(dom).fillna(WILDTYPE)
    table["wildtype"] = table.dominant_class == WILDTYPE
    classes = kept.groupby("UNIQUEID").cls.agg(set)
    variants = kept.groupby("UNIQUEID").apply(lambda g: set(zip(g.GENE, g.MUT)), include_groups=False)
    table["classes"] = table.UNIQUEID.map(classes).apply(lambda s: s if isinstance(s, set) else set())
    table["has_c11a"] = table.UNIQUEID.map(variants).apply(lambda s: isinstance(s, set) and ("Rv0678", C11A) in s)
    table["solo_c11a"] = table.has_c11a & table.UNIQUEID.map(variants).apply(lambda s: isinstance(s, set) and len(s) == 1)
    table["lof_carrier"] = table.classes.apply(lambda s: bool(s & set(LOF_CLASSES)))
    if lineage is not None:
        joined = lineage.reindex(table.UNIQUEID)
        table["lineage"] = joined.LINEAGE.values
        table["sublineage"] = joined.SUBLINEAGE.values
    return table
