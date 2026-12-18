"""Write models/transport/parameters.json from the registered Pillar 1 reports (D020 to D024).

The file holds descriptive context only. It is read when `enhanced.pillar1_context` is true and never changes a call,
a score or a queue order.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")

from discern.research import REPORTS, Reports


def main() -> None:
    reports = Reports(Path("."))
    lineage = reports.frame("p1_lineage", "lineage_shifts.csv")
    lineage = lineage[lineage.errors == "normal"].set_index("a")
    included = reports.observed("p1_lineage")
    terms = {
        lin: {"shift_log2": round(float(lineage.loc[lin, "shift_log2"]), 4),
              "ci95": [round(float(lineage.loc[lin, "ci_low"]), 4), round(float(lineage.loc[lin, "ci_high"]), 4)],
              "kept": bool(included[f"include_term_{lin}"])}
        for lin in ("lineage1", "lineage3")}
    mod = reports.observed("p1_c11a")
    variants = reports.frame("p1_ratios", "variant_ratios.csv")
    c11a = variants.set_index("variant").loc["Rv0678@c-11a"]
    dem = reports.observed("p1_demotion")
    classes = reports.frame("p1_ratios", "class_ratios.csv")
    flagged = variants[variants.lowers_resistance_candidate]
    params = {
        "schema": 1,
        "use": "descriptive context only; never changes a call, a score or a queue order",
        "decisions": ["D020", "D021", "D022", "D023", "D024"],
        "lineage_terms": terms,
        "modifiers": {"Rv0678@c-11a": {
            "shift_log2": round(mod["primary_shift_log2"], 4),
            "ci95": [round(mod["primary_ci_low"], 4), round(mod["primary_ci_high"], 4)],
            "n_solo": mod["primary_n_solo"], "n_comparator": mod["primary_n_comparator"],
            "lr_stratified": round(float(c11a.lr_stratified), 4), "lr_pooled": round(float(c11a.lr_pooled), 4)}},
        "held_out_low_resistance_classes": {"pepQ_missense": {
            "resistant_patients": dem["pepQ_missense_heldout_resistant_patients"],
            "patients": dem["pepQ_missense_heldout_patients"], "upper95": round(dem["pepQ_missense_upper95"], 4)}},
        "inconclusive_classes": {"atpE_other": {"patients": dem["atpE_other_heldout_patients"]}},
        "passenger_variants": {
            row.variant: {"lr_stratified": round(float(row.lr_stratified), 4),
                          "ci95": [round(float(row.lr_lower), 4), round(float(row.lr_upper), 4)],
                          "n_carriers": int(row.n_carriers)}
            for row in flagged.itertuples()},
        "passenger_classes": sorted(classes[classes.lowers_resistance_candidate].variant),
        "source_reports": {key: hashlib.sha256(reports.paths[REPORTS[key]].read_bytes()).hexdigest()
                           for key in sorted(k for k in REPORTS if k.startswith("p1_"))},
    }
    out = Path("models/transport/parameters.json")
    out.write_text(json.dumps(params, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
