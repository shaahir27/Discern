"""Pillar 1 experiments 1, 3, 4, 5, 6 and 12 (D020 to D023).

Each experiment reads the processed cohort and the CRyPTIC v3.4.0 lineage table, writes one registered result
under results/approaches/pillar1_posterior/, and changes nothing else. Run: python eval/pillar1_experiments.py all
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, "src")

import numpy as np
import pandas as pd
import yaml
from scipy import stats

from discern.passenger import passenger_candidates
from discern.pillar1_data import CLASS_ORDER, build_analysis_table, load_lineage
from discern.posterior import central_count_interval, class_predictive
from discern.results_io import write_result
from discern.transport import fit_censored_location, logit

APPROACH = "pillar1_posterior"
TAUS = (0.5, 0.85, 1.2)
PRIMARY_TAU = 0.85
MIN_CELL = 20
MIN_CONCLUSIVE_CELLS = 10
CLASSES = tuple(c for c in CLASS_ORDER if c != "Rv0678_other")
PLATE_BORDERLINE_R, MGIT_BORDERLINE_R = 0.5, 2.0


def load_table() -> tuple[pd.DataFrame, dict]:
    cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    proc = Path(cfg["paths"]["processed"])
    table = build_analysis_table(
        pd.read_parquet(proc / "samples.parquet"), pd.read_parquet(proc / "mutations.parquet"),
        load_lineage(Path("data/external_cryptic_v34/GENOMES.parquet")), floor=cfg["features"]["frs_min"])
    return table, cfg


def _plain(value):
    """Python scalars only, with NaN written as null, so every result file is strict JSON."""
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def record(test: str, observed: dict, tables: dict, method: str, interpretation: str, caveats: str,
           supports: str, extra: dict | None = None) -> Path:
    observed, extra = _plain(observed), _plain(extra or {})
    return write_result(
        APPROACH, test, observed, tables=tables, method=method, interpretation=interpretation, caveats=caveats,
        reproduce="python eval/pillar1_experiments.py " + test.split("_")[0], supports=supports, extra=extra)


# ---------------------------------------------------------------------------------------------------------
# Cluster bootstrap of censored locations
# ---------------------------------------------------------------------------------------------------------

def cluster_locations(d: pd.DataFrame, reps: int, seed: int, df: float | None = None) -> dict[str, dict]:
    """Censored-normal location per group with a patient-clustered bootstrap.

    `d` has SUBJID, group, mic_lo and mic_hi. All groups are resampled together by patient, so a patient that
    appears in two groups moves both. Returns {group: {"location", "scale", "n", "boot": array}}.
    """
    d = d.reset_index(drop=True)
    key = d.group + "|" + d.mic_lo.astype(str) + "|" + d.mic_hi.astype(str)
    cols, col_index = np.unique(key.to_numpy(), return_inverse=True)
    clusters, cluster_index = np.unique(d.SUBJID.to_numpy(), return_inverse=True)
    counts = np.zeros((len(clusters), len(cols)))
    np.add.at(counts, (cluster_index, col_index), 1.0)
    first = pd.Series(np.arange(len(d))).groupby(col_index).first().to_numpy()
    lo, hi, group_of = d.mic_lo.to_numpy()[first], d.mic_hi.to_numpy()[first], d.group.to_numpy()[first]
    groups = sorted(set(group_of))

    def fit(weights: np.ndarray) -> dict[str, tuple[float, float, float]]:
        out = {}
        for g in groups:
            m = (group_of == g) & (weights > 0)
            if weights[m].sum() < 2:
                out[g] = (np.nan, np.nan, weights[group_of == g].sum())
                continue
            f = fit_censored_location(lo[m], hi[m], df=df, weights=weights[m])
            out[g] = (f.location, f.scale, f.n)
        return out

    point = fit(counts.sum(axis=0))
    rng = np.random.default_rng(seed)
    boot = {g: np.empty(reps) for g in groups}
    for r in range(reps):
        draw = np.bincount(rng.integers(0, len(clusters), len(clusters)), minlength=len(clusters))
        for g, (loc, _, _) in fit(draw @ counts).items():
            boot[g][r] = loc
    return {g: {"location": point[g][0], "scale": point[g][1], "n": point[g][2], "boot": boot[g]} for g in groups}


def shift_summary(fits: dict[str, dict], a: str, b: str) -> dict:
    """Location of group a minus group b in log2 units, with the bootstrap 95% interval."""
    diff = fits[a]["location"] - fits[b]["location"]
    boot = fits[a]["boot"] - fits[b]["boot"]
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return {"a": a, "b": b, "n_a": int(fits[a]["n"]), "n_b": int(fits[b]["n"]),
            "location_a": fits[a]["location"], "location_b": fits[b]["location"],
            "shift_log2": diff, "ci_low": float(lo), "ci_high": float(hi)}


def _intervals(d: pd.DataFrame, group: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"SUBJID": d.SUBJID.to_numpy(), "group": group.to_numpy(),
                         "mic_lo": d.mic_lo.to_numpy(), "mic_hi": d.mic_hi.to_numpy()})


# ---------------------------------------------------------------------------------------------------------
# Experiment 1: MIC of the genotype-invisible resistant isolates
# ---------------------------------------------------------------------------------------------------------

def exp1(table: pd.DataFrame, cfg: dict) -> Path:
    rows, readings, observed = [], [], {}
    verdict_parts = []
    for src, g in table[table.mic_band.notna()].groupby("SRC"):
        resistant = g[g.y == 1]
        groups = {"invisible_resistant": resistant[resistant.wildtype], "visible_resistant": resistant[~resistant.wildtype],
                  "wildtype_susceptible": g[g.wildtype & (g.y == 0)]}
        for name, d in groups.items():
            bands = d.mic_band.value_counts()
            n = len(d)
            rows.append({"source": src, "group": name, "n_with_mic": n,
                         "clear_s": int(bands.get("clear_s", 0)), "borderline": int(bands.get("borderline", 0)),
                         "clear_r": int(bands.get("clear_r", 0)),
                         "borderline_share": float(bands.get("borderline", 0) / n) if n else float("nan")})
            for reading, count in d.METHOD_MIC.value_counts().items():
                readings.append({"source": src, "group": name, "reading": reading, "n": int(count)})
        inv = groups["invisible_resistant"]
        share = float((inv.mic_band == "borderline").mean()) if len(inv) else float("nan")
        observed[f"{src}_invisible_resistant_with_mic"] = len(inv)
        observed[f"{src}_invisible_borderline_share"] = share
        verdict_parts.append((src, len(inv), share))
    failed = [f"{s}: {n} isolates with an MIC, borderline share {sh:.2f}" for s, n, sh in verdict_parts
              if n < 20 or not sh >= 0.5]
    supported = len(verdict_parts) == 2 and not failed
    observed["noise_explanation_supported"] = bool(supported)
    return record(
        "e25_invisible_mic", observed, {"band_counts": pd.DataFrame(rows), "readings": pd.DataFrame(readings)},
        method="D020 experiment 1. Resistant isolates with no retained core variant (0.10 floor) are compared by MIC "
               "band with resistant isolates that carry a variant and with wild-type susceptible isolates, per source.",
        interpretation=("Noise supported: at least half of the invisible isolates in each source sit one dilution above "
                        "the cutoff." if supported else
                        "Noise explanation not supported under the registered condition. Failed: " + "; ".join(failed)),
        caveats="NICD reports an MIC for 612 of 1,164 isolates, so its invisible group may be too small to decide. "
                "Resistant here means MIC above the assay cutoff, so every invisible isolate is at least one dilution above it.",
        supports="Verify v3 section 12 experiment 1", extra={"failed_conditions": failed})


# ---------------------------------------------------------------------------------------------------------
# Experiment 3: wild-type baseline by lineage
# ---------------------------------------------------------------------------------------------------------

def exp3(table: pd.DataFrame, cfg: dict) -> Path:
    reps, seed = 1000, cfg["seeds"]["bootstrap"]
    wt = table[(table.SRC == "CRyPTIC") & table.wildtype & table.mic_band.notna() & table.lineage.isin(
        ["lineage1", "lineage2", "lineage3", "lineage4"])]
    sizes = wt.lineage.value_counts()
    keep = [lin for lin in sizes.index if sizes[lin] >= 30]
    d = wt[wt.lineage.isin(keep)]
    result_rows, observed = [], {f"n_{lin}": int(sizes.get(lin, 0)) for lin in ("lineage1", "lineage2", "lineage3", "lineage4")}
    include = {}
    for label, df in (("normal", None), ("t4", 4.0)):
        fits = cluster_locations(_intervals(d, d.lineage), reps, seed, df)
        for lin in ("lineage1", "lineage2", "lineage3"):
            if lin not in fits or "lineage4" not in fits:
                continue
            s = shift_summary(fits, lin, "lineage4")
            s.update({"errors": label, "excludes_zero": not (s["ci_low"] <= 0 <= s["ci_high"]),
                      "meets_half_dilution": abs(s["shift_log2"]) >= 0.5})
            result_rows.append(s)
            if label == "normal":
                include[lin] = bool(s["excludes_zero"] and s["meets_half_dilution"])
    for lin in ("lineage1", "lineage3"):
        observed[f"include_term_{lin}"] = include.get(lin)
    return record(
        "e26_lineage_baseline", observed, {"lineage_shifts": pd.DataFrame(result_rows)},
        method="D020 experiment 3. CRyPTIC wild-type isolates (no retained core variant) with a plate MIC; lineage from "
               "CRyPTIC v3.4.0; mixed lineages dropped; lineages need at least 30 isolates. Censored-normal location per "
               "lineage and the difference from lineage 4, with 1,000 patient-clustered bootstrap resamples. A Student-t "
               "(4 df) fit is shown as a sensitivity check.",
        interpretation="A lineage term is kept only where the shift is at least 0.5 dilution and its interval excludes zero.",
        caveats="Wild-type here means no variant in Rv0678, atpE or pepQ, so a resistant mechanism outside those genes "
                "would sit in this group. CRyPTIC contamination is about 0.2%. Plate floors hide the lowest MICs, which "
                "the censored fit handles but cannot recover.",
        supports="Verify v3 section 12 experiment 3", extra={"minimum_isolates_per_lineage": 30})


# ---------------------------------------------------------------------------------------------------------
# Experiments 4 and 12: leave-one-site-out coverage and pooled against stratified ratios
# ---------------------------------------------------------------------------------------------------------

def _cells(table: pd.DataFrame) -> pd.DataFrame:
    carriers = table[~table.wildtype]
    return carriers.groupby(["dominant_class", "SITEID"]).y.agg(n="size", k="sum").reset_index()


def exp4_exp12(table: pd.DataFrame, cfg: dict) -> tuple[Path, Path]:
    cells = _cells(table)
    prevalence = table.groupby("SITEID").y.agg(n="size", k="sum")
    rows = []
    for cls in CLASSES:
        c = cells[cells.dominant_class == cls]
        for _, cell in c[c.n >= MIN_CELL].iterrows():
            train = c[(c.SITEID != cell.SITEID) & (c.n > 0)]
            if len(train) < 2:
                continue
            site = int(cell.SITEID)
            other = prevalence.drop(index=site)
            rho_site = prevalence.loc[site, "k"] / prevalence.loc[site, "n"]
            rho_train = other.k.sum() / other.n.sum()
            shift = logit(float(rho_site)) - logit(float(rho_train))
            for tau in TAUS:
                for variant, offset in (("pooled", 0.0), ("oracle_prevalence", shift)):
                    pmf = class_predictive(train.k.to_numpy(), train.n.to_numpy(), tau, int(cell.n), shift=offset)
                    low, high = central_count_interval(pmf, 0.90)
                    rows.append({"class": cls, "site": site, "n": int(cell.n), "k": int(cell.k),
                                 "training_sites": len(train), "tau": tau, "model": variant,
                                 "interval_low": low, "interval_high": high,
                                 "predicted_mean": float((np.arange(len(pmf)) * pmf).sum()),
                                 "inside": bool(low <= cell.k <= high)})
    detail = pd.DataFrame(rows)
    summary = (detail.groupby(["model", "tau"]).agg(cells=("inside", "size"), inside=("inside", "sum")).reset_index()
               if len(detail) else pd.DataFrame(columns=["model", "tau", "cells", "inside"]))
    summary["coverage"] = summary.inside / summary.cells

    def cov(model: str, tau: float) -> float:
        m = summary[(summary.model == model) & (summary.tau == tau)]
        return float(m.coverage.iloc[0]) if len(m) else float("nan")

    n_cells = int(summary[(summary.model == "pooled") & (summary.tau == PRIMARY_TAU)].cells.sum()) if len(summary) else 0
    primary = cov("pooled", PRIMARY_TAU)
    if n_cells < MIN_CONCLUSIVE_CELLS:
        verdict = "inconclusive"
    elif primary >= 0.85:
        verdict = "pass"
    elif primary < 0.80:
        verdict = "demote_to_descriptive"
    else:
        verdict = "between_thresholds"
    observed = {"qualifying_cells": n_cells, "coverage_primary_tau": primary, "verdict": verdict,
                **{f"coverage_pooled_tau_{t}": cov("pooled", t) for t in TAUS}}
    p4 = record(
        "e27_class_site_coverage", observed, {"coverage_summary": summary, "cells": detail},
        method="D020 experiment 4 under D021 and D022. For each mechanism class and held-out site with at least 20 carriers, "
               "a class-by-site logit random-effects model fitted on the other sites predicts the carrier resistant count; "
               "the observed count is checked against the central 90% predictive interval. Primary tau is 0.85.",
        interpretation={"pass": "Coverage meets the 85% bar at the primary tau.",
                        "demote_to_descriptive": "Coverage is below 80%, so the engine is descriptive display only.",
                        "between_thresholds": "Coverage lies between 80% and 85%; neither pass nor demotion applies.",
                        "inconclusive": "Fewer than 10 qualifying cells, so no pass or demotion is claimed."}[verdict],
        caveats="Site 10 pools CRyPTIC South Africa with NICD, so its cells mix two assays. Cells are not independent: "
                "several classes share a site and a lab. The predictive interval ignores lineage structure.",
        supports="Verify v3 section 12 experiment 4")

    # Experiment 12: stratified against pooled ratios, and pooled-model coverage against the oracle-prevalence variant.
    totals = {s: (int(g.y.sum()), int((1 - g.y).sum())) for s, g in table.groupby("SRC")}
    cls_counts = (table[~table.wildtype].groupby(["dominant_class", "SRC"]).y.agg(n_carriers="size", n_resistant="sum")
                  .reset_index().rename(columns={"dominant_class": "variant", "SRC": "source"}))
    class_table = passenger_candidates(cls_counts, totals)
    evidence = pd.read_csv("models/lr_model/evidence_store.csv")
    variant_counts = pd.concat([
        evidence.rename(columns={"CRyPTIC_n": "n_carriers", "CRyPTIC_r": "n_resistant"}).assign(source="CRyPTIC")
        [["variant", "source", "n_carriers", "n_resistant"]],
        evidence.rename(columns={"NICD_n": "n_carriers", "NICD_r": "n_resistant"}).assign(source="NICD")
        [["variant", "source", "n_carriers", "n_resistant"]]])
    variant_table = passenger_candidates(variant_counts[variant_counts.n_carriers > 0], totals)
    flagged = variant_table[variant_table.lowers_resistance_candidate]
    gain = cov("oracle_prevalence", PRIMARY_TAU) - primary
    observed12 = {"coverage_pooled": primary, "coverage_oracle_prevalence": cov("oracle_prevalence", PRIMARY_TAU),
                  "oracle_gain": gain, "improves": bool(gain > 0),
                  "classes_with_pooled_vs_stratified_gap": int(((class_table.lr_pooled / class_table.lr_stratified) > 2).sum()),
                  "variants_flagged_lowers_resistance": len(flagged),
                  "variants_with_source_conflict": int(variant_table.source_conflict.sum())}
    p12 = record(
        "e30_stratified_vs_pooled", observed12,
        {"class_ratios": class_table, "variant_ratios": variant_table, "coverage_by_model": summary},
        method="D020 experiment 12. Class and variant likelihood ratios pooled over sources against Mantel-Haenszel "
               "ratios stratified by source, and experiment 4 coverage with and without the held-out site's own "
               "prevalence as a logit offset.",
        interpretation="Pooling is compared with stratification directly. The oracle variant uses held-out labels, so it "
                       "bounds the benefit of a prevalence offset and is not a deployable estimate.",
        caveats="The oracle prevalence includes the held-out cell's own outcomes. Two sources give one degree of freedom for "
                "source heterogeneity.",
        supports="Verify v3 section 12 experiment 12 and defect N9")
    return p4, p12


# ---------------------------------------------------------------------------------------------------------
# Experiment 5: demotion rule derived from training sites
# ---------------------------------------------------------------------------------------------------------

def cp_upper(k: int, n: int, level: float = 0.95) -> float:
    return 1.0 if n == 0 or k >= n else float(stats.beta.ppf(level, k + 1, n - k))


def exp5(table: pd.DataFrame, cfg: dict) -> Path:
    rows = []
    for cls in ("pepQ_missense", "atpE_other"):
        solo = table[table.classes.apply(lambda s, c=cls: s == {c})]
        splits = [("site", int(s), solo.SITEID.eq(s)) for s in sorted(solo.SITEID.unique())]
        splits += [("source", s, solo.SRC.eq(s)) for s in sorted(solo.SRC.unique())]
        for kind, name, held in splits:
            train, test = solo[~held], solo[held]
            k_tr, n_tr = int(train.y.sum()), len(train)
            upper = cp_upper(k_tr, n_tr)
            demoted = n_tr > 0 and upper <= 0.05
            rows.append({"class": cls, "split": kind, "held_out": name, "train_n": n_tr, "train_resistant": k_tr,
                         "train_upper95": upper, "demoted": bool(demoted), "heldout_n": len(test),
                         "heldout_patients": int(test.SUBJID.nunique()), "heldout_resistant": int(test.y.sum()),
                         "heldout_resistant_patients": int(test[test.y == 1].SUBJID.nunique())})
    detail = pd.DataFrame(rows)
    observed, verdicts = {}, {}
    for cls in ("pepQ_missense", "atpE_other"):
        site = detail[(detail["class"] == cls) & (detail.split == "site") & detail.demoted]
        n_eff, k_eff = int(site.heldout_patients.sum()), int(site.heldout_resistant_patients.sum())
        upper = cp_upper(k_eff, n_eff) if n_eff else float("nan")
        enough = n_eff >= 72  # the smallest count that can show an upper 95% bound of 5% with no resistant carrier
        verdict = "inconclusive" if not enough else ("pass" if upper <= 0.05 else "fail")
        verdicts[cls] = verdict
        observed.update({f"{cls}_heldout_patients": n_eff, f"{cls}_heldout_resistant_patients": k_eff,
                         f"{cls}_upper95": upper, f"{cls}_verdict": verdict})
        by_source = detail[(detail["class"] == cls) & (detail.split == "source")]
        for _, r in by_source.iterrows():
            observed[f"{cls}_heldout_{r.held_out}_resistant"] = f"{int(r.heldout_resistant)}/{int(r.heldout_n)}"
    return record(
        "e28_demotion_holdout", observed, {"holdout_cells": detail},
        method="D020 experiment 5 as corrected by D023. Carriers have the class as their only retained class. For each "
               "held-out site the class is demoted when the Clopper-Pearson upper 95% bound of the resistant rate in the "
               "other sites is at most 5%. Held-out carriers of demoted classes are pooled by patient and bounded the "
               "same way. Leaving one source out is reported beside it.",
        interpretation="; ".join(f"{c}: {v}" for c, v in verdicts.items()),
        caveats="The demotion was identified after viewing the data. Pooled bounds count patients, not isolates. A "
                "verdict of inconclusive means too few held-out carriers to show a 5% bound even with no resistant isolate.",
        supports="Verify v3 section 12 experiment 5", extra={"minimum_patients_for_pass": 72})


# ---------------------------------------------------------------------------------------------------------
# Experiment 6: c-11a as a modifier
# ---------------------------------------------------------------------------------------------------------

def exp6(table: pd.DataFrame, cfg: dict) -> Path:
    reps, seed = 1000, cfg["seeds"]["bootstrap"]
    rows = []
    for src in ("CRyPTIC", "NICD"):
        t = table[(table.SRC == src) & table.mic_band.notna()]
        groups = {
            "solo_c11a": t.solo_c11a,
            "wildtype_lineage2.2.1": t.wildtype & t.sublineage.eq("lineage2.2.1"),
            "wildtype_lineage2": t.wildtype & t.lineage.eq("lineage2"),
            "lof_with_c11a": t.lof_carrier & t.has_c11a,
            "lof_without_c11a": t.lof_carrier & ~t.has_c11a,
        }
        sizes = {k: int(v.sum()) for k, v in groups.items()}
        comparisons = [("solo_c11a", "wildtype_lineage2.2.1", "primary"), ("solo_c11a", "wildtype_lineage2", "secondary"),
                       ("lof_with_c11a", "lof_without_c11a", "loss_of_function")]
        for a, b, role in comparisons:
            if sizes[a] < 20 or sizes[b] < 20:
                rows.append({"source": src, "role": role, "a": a, "b": b, "n_a": sizes[a], "n_b": sizes[b],
                             "shift_log2": np.nan, "ci_low": np.nan, "ci_high": np.nan, "modifier": None,
                             "note": "fewer than 20 isolates with an MIC in a group"})
                continue
            sel = t[groups[a] | groups[b]]
            label = pd.Series(np.where(groups[a].loc[sel.index], a, b), index=sel.index)
            fits = cluster_locations(_intervals(sel, label), reps, seed)
            s = shift_summary(fits, a, b)
            s.update({"source": src, "role": role, "modifier": bool(s["shift_log2"] <= -1.0), "note": ""})
            rows.append(s)
    detail = pd.DataFrame(rows)
    primary = detail[(detail.source == "CRyPTIC") & (detail.role == "primary")].iloc[0]
    observed = {"primary_shift_log2": float(primary.shift_log2), "primary_ci_low": float(primary.ci_low),
                "primary_ci_high": float(primary.ci_high), "primary_n_solo": int(primary.n_a),
                "primary_n_comparator": int(primary.n_b), "c11a_is_modifier": bool(primary.modifier)}
    return record(
        "e29_c11a_modifier", observed, {"shifts": detail},
        method="D020 experiment 6 under D022. Censored-normal location of the log2 MIC for solo c-11a isolates against "
               "wild-type isolates of sublineage 2.2.1 in the same assay (secondary: all lineage 2), and for loss-of-function "
               "carriers with against without c-11a. Patient-clustered bootstrap, 1,000 resamples. A downward shift of "
               "one dilution or more makes c-11a a modifier term.",
        interpretation="The decision uses the CRyPTIC plate. A modifier term is warranted only if the shift is at least "
                       "one dilution downward.",
        caveats="c-11a occurs only in sublineage 2.2.1, so a lineage-matched comparator matters. Wild-type here means no "
                "variant in Rv0678, atpE or pepQ. NICD uses a different assay and is reported separately.",
        supports="Verify v3 section 12 experiment 6")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=("e25", "e26", "e27", "e28", "e29", "e30", "all"))
    args = parser.parse_args()
    table, cfg = load_table()
    todo = {"e25": exp1, "e26": exp3, "e28": exp5, "e29": exp6}
    wanted = args.experiment
    for name, fn in todo.items():
        if wanted in ("all", name):
            print(fn(table, cfg))
    if wanted in ("all", "e27", "e30"):
        for path in exp4_exp12(table, cfg):
            print(path)


if __name__ == "__main__":
    main()
