"""Sequencing-assay and tNGS panel profile definitions and blind-spot auditing."""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from .grammar import classify

ALL_BDQ_GENES = ["Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"]
CORE_BDQ_GENES = ["Rv0678", "atpE", "pepQ"]


@dataclass(frozen=True)
class PanelProfile:
    key: str
    label: str
    platform: Literal["illumina", "nanopore", "mixed"]
    covered_genes: frozenset[str]
    vaf_floor: float
    notes: str


PANELS: dict[str, PanelProfile] = {
    "wgs": PanelProfile(
        key="wgs",
        label="Whole Genome Sequencing (WGS) — All 5 loci",
        platform="mixed",
        covered_genes=frozenset({"Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"}),
        vaf_floor=0.10,
        notes="Comprehensive 5-locus coverage (default).",
    ),
    "deeplex_myc_tb": PanelProfile(
        key="deeplex_myc_tb",
        label="GenoScreen Deeplex Myc-TB (Commercial tNGS)",
        platform="illumina",
        covered_genes=frozenset({"Rv0678"}),
        vaf_floor=0.03,
        notes="Targeted Illumina panel; sequences Rv0678 only (missing atpE, pepQ, mmpL5, mmpS5).",
    ),
    "deeplex_xl": PanelProfile(
        key="deeplex_xl",
        label="Deeplex Myc-TB XL (Expanded beta tNGS)",
        platform="illumina",
        covered_genes=frozenset({"Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"}),
        vaf_floor=0.03,
        notes="Expanded research panel covering all 5 bedaquiline resistance loci.",
    ),
    "ampore_tb": PanelProfile(
        key="ampore_tb",
        label="ONT AmPORE-TB / wf-tb-amr (Nanopore)",
        platform="nanopore",
        covered_genes=frozenset({"Rv0678", "atpE"}),
        vaf_floor=0.15,
        notes="Targeted Oxford Nanopore amplicon panel; missing pepQ and mmpL5/mmpS5.",
    ),
    "icmr_nirt_minion": PanelProfile(
        key="icmr_nirt_minion",
        label="ICMR-NIRT India MinION Pilot",
        platform="nanopore",
        covered_genes=frozenset({"Rv0678"}),
        vaf_floor=0.15,
        notes="Targeted MinION sequencing for Indian surveillance; sequences Rv0678 only.",
    ),
}


def _parse_indel_pos(suffix: str) -> int | None:
    """Extract 1-based nucleotide position from an indel mutation suffix."""
    m = re.match(r"^(-?\d+)", suffix)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


def audit_sample_panel(variants: list[dict], assay_key: str = "wgs", scoring_floor: float | None = None) -> dict:
    """Audit a sample's variant list against a specific sequencing assay/panel.

    The panel's own detection limit decides what the assay can report. ``scoring_floor`` is the separate fraction
    below which the catalogue and model ignore a reported variant. A gene whose only reported findings fall below
    it gets the status ``mutated_below_scoring_floor``, is listed in ``below_scoring_floor``, and raises a warning,
    so a reported variant is never mistaken for one that was scored.
    """
    panel = PANELS.get(assay_key, PANELS["wgs"])
    warnings: list[str] = []

    if assay_key not in PANELS:
        warnings.append("UNKNOWN_ASSAY_FALLBACK_WGS")

    # Determine per-gene mutation presence
    gene_mutated: dict[str, bool] = {g: False for g in ALL_BDQ_GENES}
    below_limit: set[str] = set()
    reported_unscored: set[str] = set()
    scored: set[str] = set()
    has_homopolymer_risk = False
    has_below_lod = False

    for v in variants:
        gene = v.get("gene", "")
        mut = v.get("mutation", "")
        suffix = mut.split("@")[-1]
        frs = float(v.get("frs", 1.0))

        flags = classify(suffix)
        if gene in panel.covered_genes and not (flags["IS_SYN"] or flags["IS_NULL"]):
            if frs >= panel.vaf_floor:
                gene_mutated[gene] = True
                if scoring_floor is not None:
                    (reported_unscored if frs < scoring_floor else scored).add(gene)
            else:
                below_limit.add(gene)

                has_below_lod |= frs > 0

        # Check homopolymer artifact risk on Rv0678
        if gene == "Rv0678" and flags.get("is_indel", False):
            pos = _parse_indel_pos(suffix)
            if pos is not None and ((192 <= pos <= 198) or (138 <= pos <= 144)) and (frs < 0.25 or panel.platform == "nanopore"):
                has_homopolymer_risk = True

    # Gene status
    unscored_only = reported_unscored - scored
    gene_status: dict[str, str] = {}
    for g in ALL_BDQ_GENES:
        if g not in panel.covered_genes:
            gene_status[g] = "not_interrogated"
        elif g in unscored_only:
            gene_status[g] = "mutated_below_scoring_floor"
        elif gene_mutated[g]:
            gene_status[g] = "mutated"
        elif g in below_limit:
            gene_status[g] = "below_detection_limit"
        else:
            gene_status[g] = "wild_type"

    # Epistatic veto status
    has_pump_genes = frozenset({"mmpL5", "mmpS5"}).issubset(panel.covered_genes)
    epistatic_veto_status = "active" if has_pump_genes else "blind_missing_pump_genes"

    if epistatic_veto_status != "active":
        warnings.append("EPISTATIC_VETO_BLIND")

    if not frozenset({"atpE", "pepQ"}).issubset(panel.covered_genes):
        warnings.append("UNSEQUENCED_CORE_LOCI")

    if has_homopolymer_risk:
        warnings.append("HOMOPOLYMER_ARTIFACT_RISK")

    if has_below_lod:
        warnings.append("BELOW_PANEL_LOD")

    if unscored_only:
        warnings.append("PANEL_FINDING_BELOW_SCORING_FLOOR")

    return {
        "assay_key": panel.key,
        "assay_label": panel.label,
        "platform": panel.platform,
        "vaf_floor": panel.vaf_floor,
        "scoring_floor": scoring_floor,
        "covered_genes": sorted(panel.covered_genes),
        "unsequenced_genes": sorted(set(ALL_BDQ_GENES) - panel.covered_genes),
        "below_scoring_floor": sorted(unscored_only),
        "gene_status": gene_status,
        "epistatic_veto_status": epistatic_veto_status,
        "warnings": warnings,
        "notes": panel.notes,
    }


def compute_cohort_panel_coverage(
    covered_genes: frozenset[str], resistant_gene_sets: Mapping[frozenset[str], int],
) -> dict:
    """Count each resistant isolate once if the panel intersects its observed core loci."""
    total = sum(resistant_gene_sets.values())
    known = total - resistant_gene_sets.get(frozenset(), 0)
    covered = sum(n for genes, n in resistant_gene_sets.items() if genes & covered_genes)
    sens_known = covered / known if known else 0.0
    missed_loci = sorted(set(ALL_BDQ_GENES) - covered_genes)

    return {
        "covered_resistant": covered,
        "known_locus_sensitivity": round(sens_known, 4),
        "overall_sensitivity_upper_bound": round(covered / total, 4) if total else 0.0,
        "missed_known_pct": round((1.0 - sens_known) * 100, 2),
        "missed_loci": missed_loci,
    }
