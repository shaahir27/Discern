"""Count distinct resistant isolates with eligible variants covered by each configured panel."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd
import yaml

from discern.panels import CORE_BDQ_GENES, PANELS, compute_cohort_panel_coverage
from discern.results_io import write_result


def run_cohort_panel_audit(processed: Path, results: Path, floor: float) -> Path:
    samples = pd.read_parquet(processed / "samples.parquet", columns=["UNIQUEID", "y"])
    mutations = pd.read_parquet(processed / "mutations.parquet")
    resistant_ids = samples.loc[samples.y.eq(1), "UNIQUEID"]
    eligible = mutations[
        mutations.UNIQUEID.isin(resistant_ids) & mutations.GENE.isin(CORE_BDQ_GENES)
        & ~mutations.IS_SYN & ~mutations.IS_NULL & mutations.FRSf.ge(floor)
    ]
    by_isolate = eligible.groupby("UNIQUEID").GENE.agg(frozenset)
    counts = Counter(by_isolate)
    counts[frozenset()] = len(resistant_ids) - len(by_isolate)
    panels = {}
    for key, panel in PANELS.items():
        coverage = compute_cohort_panel_coverage(panel.covered_genes, counts)
        panels[key] = {
            "panel_key": key, "panel_label": panel.label, "platform": panel.platform,
            "vaf_floor": panel.vaf_floor, "covered_genes": ",".join(sorted(panel.covered_genes)),
            **coverage, "notes": panel.notes,
        }
    totals = {
        "total_resistant": len(resistant_ids), "known_locus_resistant": len(by_isolate),
        "invisible_resistant_no_core_variant": counts[frozenset()],
    }
    return write_result(
        "panel_audit", "e24_distinct_isolate_coverage", totals, results_root=results,
        tables={"panel_summary": pd.DataFrame(panels.values())},
        extra={"panels": panels, "reference_counts": totals, "reference_frs_floor": floor},
        method="Count each phenotypically resistant isolate once if any eligible core locus is covered. "
               "Use the frozen scoring floor across panels for this cohort comparison.",
        caveats="Nominal locus coverage is distinct from measured sequencing callability and sensitivity.",
        reproduce="python eval/panel_audit.py --results-dir results",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, required=True)
    args = parser.parse_args()
    config = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    print(run_cohort_panel_audit(Path(config["paths"]["processed"]), args.results_dir, config["features"]["frs_min"]))
