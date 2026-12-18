"""Pillar 1 analysis table: class rules, tie-breaks and the cohort figures the specification quotes."""
from pathlib import Path

import pandas as pd
import pytest

from discern.pillar1_data import (
    CLASS_ORDER,
    WILDTYPE,
    build_analysis_table,
    dominant_class,
    load_lineage,
    variant_class,
)

PROCESSED = Path("data/processed")
GENOMES = Path("data/external_cryptic_v34/GENOMES.parquet")
needs_data = pytest.mark.skipif(
    not (PROCESSED / "samples.parquet").exists() or not GENOMES.exists(), reason="cohort tables are not present")


@pytest.mark.parametrize("gene,flags,pos,expected", [
    ("Rv0678", {"is_indel": True}, float("nan"), "Rv0678_lof"),
    ("Rv0678", {"is_stop": True}, 131.0, "Rv0678_lof"),
    ("Rv0678", {"is_prom": True}, float("nan"), "Rv0678_promoter"),
    ("Rv0678", {"is_mis": True}, 50.0, "Rv0678_missense_dbd"),
    ("Rv0678", {"is_mis": True}, 34.0, "Rv0678_missense_dbd"),
    ("Rv0678", {"is_mis": True}, 99.0, "Rv0678_missense_dbd"),
    ("Rv0678", {"is_mis": True}, 100.0, "Rv0678_missense_other"),
    ("Rv0678", {"is_mis": True}, 33.0, "Rv0678_missense_other"),
    ("pepQ", {"is_indel": True}, float("nan"), "pepQ_lof"),
    ("pepQ", {"is_mis": True}, 197.0, "pepQ_missense"),
    ("pepQ", {"is_prom": True}, float("nan"), "pepQ_missense"),
    ("atpE", {"is_mis": True}, 63.0, "atpE_missense"),
    ("atpE", {"is_indel": True}, float("nan"), "atpE_other"),
    ("atpE", {"is_prom": True}, float("nan"), "atpE_other"),
    ("mmpL5", {"is_indel": True}, float("nan"), None),
])
def test_variant_class_follows_the_registered_definitions(gene, flags, pos, expected):
    args = {"is_mis": False, "is_indel": False, "is_stop": False, "is_prom": False}
    args.update(flags)
    assert variant_class(gene, pos=pos, **args) == expected


def _rows(*items):
    return pd.DataFrame(items, columns=["UNIQUEID", "FRSf", "cls"])


def test_dominant_class_is_the_highest_allele_fraction():
    kept = _rows(("a", 0.30, "Rv0678_lof"), ("a", 0.90, "pepQ_missense"))
    assert dominant_class(kept)["a"] == "pepQ_missense"


def test_ties_follow_the_registered_order():
    kept = _rows(("a", 1.0, "pepQ_missense"), ("a", 1.0, "Rv0678_lof"), ("b", 1.0, "atpE_other"),
                 ("b", 1.0, "Rv0678_promoter"))
    out = dominant_class(kept)
    assert out["a"] == "Rv0678_lof"
    assert out["b"] == "Rv0678_promoter"
    assert CLASS_ORDER.index("Rv0678_lof") < CLASS_ORDER.index("pepQ_missense")


@needs_data
def test_the_table_reproduces_the_cohort_figures_in_the_specification():
    samples = pd.read_parquet(PROCESSED / "samples.parquet")
    mutations = pd.read_parquet(PROCESSED / "mutations.parquet")
    table = build_analysis_table(samples, mutations, load_lineage(GENOMES))
    assert len(table) == 11868
    assert int((table.wildtype & (table.y == 1)).sum()) == 137          # genotype-invisible resistant isolates
    assert int(table.solo_c11a.sum()) == 102
    assert int(table[table.solo_c11a].y.sum()) == 9
    assert int(table.has_c11a.sum()) == 147
    assert int(table[table.has_c11a].y.sum()) == 38
    assert set(table.dominant_class) - {WILDTYPE} <= set(CLASS_ORDER)
    assert table.groupby("SRC").mic_band.apply(lambda s: s.notna().sum()).to_dict() == {"CRyPTIC": 10704, "NICD": 612}
    assert table.lineage.notna().mean() > 0.97
