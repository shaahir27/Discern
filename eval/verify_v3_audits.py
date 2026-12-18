"""Reproduce Verify v3 bug-fix comparisons with explicit output and scratch destinations."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd
import piezo
import yaml
from km_cohort import load_km_cohort

from discern.catalogue import _aggregate, cat_muts, catalogue_digest
from discern.grammar import classify
from discern.label_shift import _prior_fit, estimate_prevalence_mlls
from discern.mechanism import (
    apply_veto,
    live_veto_targets,
    load_cds,
    sample_mech_flags,
    variant_effects,
)
from discern.metrics import ternary_metrics
from discern.model import inversion_band
from discern.prevalence import adjust
from discern.results_io import write_result
from discern.splits import cross_source_folds
from discern.voi import expected_info_gain, test_budget_summary


def write(name: str, observed: dict, output: Path, **kwargs) -> Path:
    return write_result(
        "verify_v3_fixes", name, observed, results_root=output,
        reproduce=f"python eval/verify_v3_audits.py {name} --results-dir results --scratch scratch/verify-v3-audits",
        **kwargs,
    )


def intake_audit(samples: pd.DataFrame, raw: Path, floor: float, output: Path) -> Path:
    rows = pd.read_csv(
        raw / "data/MUTATIONS_BDQ.csv.gz",
        usecols=["UNIQUEID", "GENE", "MUTATION", "IS_MINOR_ALLELE", "MINOR_MUTATION", "FRS"],
    )
    src = rows.UNIQUEID.map(samples.set_index("UNIQUEID").SRC)
    minor = rows.IS_MINOR_ALLELE.astype(bool)
    suffix = rows.MUTATION.where(~minor, rows.MINOR_MUTATION).fillna("").astype(str).str.split("@").str[-1]
    frs = rows.FRS.where(minor, 1.0)
    legacy_syn = suffix.str[0].eq(suffix.str[-1])
    flags = pd.DataFrame(suffix.map(classify).tolist())
    null = flags.IS_NULL
    before = np.select(
        [src.isna(), null, legacy_syn, frs.lt(floor)],
        ["outside_cohort", "null", "synonymous", "below_floor"], default="eligible",
    )
    after = np.select(
        [src.isna(), null, flags.IS_SYN, frs.lt(floor)],
        ["outside_cohort", "null", "synonymous", "below_floor"], default="eligible",
    )
    numeric = suffix.str.fullmatch(r"-?\d+_(?:ins|del)_\d+")
    notation = np.select(
        [numeric, flags.is_indel, flags.is_stop, flags.is_prom, flags.is_mis],
        ["numeric_indel", "other_indel", "stop", "promoter", "missense"], default="other",
    )
    groups = pd.DataFrame({
        "source": src.fillna("outside_cohort"), "gene": rows.GENE, "notation": notation,
        "before": before, "after": after,
    }).value_counts().rename("n").reset_index()
    assert groups.n.sum() == len(rows)
    return write(
        "intake", {
            "raw_rows": len(rows), "in_cohort": int(src.notna().sum()),
            "numeric_indels": int(numeric.sum()), "exclusion_changed": int((before != after).sum()),
        }, output, tables={"row_accounting": groups},
        method="One outcome per raw input row. Compare the original synonym check to the corrected parser.",
        caveats="Source is assigned from the selected phenotype cohort. Rows outside it have no cohort source.",
    )


def statistics(output: Path) -> Path:
    oof = pd.read_parquet("results/oof_predictions.parquet")
    e04 = json.loads(Path("results/models/lr_model/e04_s1_patient_cv/results.json").read_text(encoding="utf-8"))
    thresholds = pd.DataFrame(e04["extra"]["thresholds_per_fold"])
    bins, low = (oof.fold.map(thresholds[name]).to_numpy() for name in ("t_bin", "lo"))
    band = inversion_band(oof.p, oof.y, bins, low)
    # The specification counts the band with the single production thresholds on the pooled scores. That answers
    # a different question from each fold's own thresholds, so both views are reported side by side.
    production = json.loads(Path("models/lr_model/metadata.json").read_text(encoding="utf-8"))["thresholds"]
    pooled = inversion_band(oof.p, oof.y, production["t_bin"], production["lo"])
    at_or_below_lo = oof.y[oof.p <= production["lo"]]
    estimates = []
    for site, data in oof.groupby("SITEID", sort=True):
        if len(data) < 100:
            continue
        training = [oof.loc[oof.fold.ne(fold), "y"].mean() for fold in data.fold.unique()]
        # Put estimates from the different outer folds on a common reference prior first.
        ref = float(np.mean(training))
        fold_prior = oof.groupby("fold").y.agg(["size", "sum"])
        prevalence = ((oof.y.sum() - fold_prior["sum"]) / (len(oof) - fold_prior["size"]))
        loc = np.asarray(adjust(data.p.to_numpy(), data.fold.map(prevalence).to_numpy(), ref))
        for anchored in (False, True):
            p, _, _, boundary = _prior_fit(loc, ref, anchored)
            estimate = estimate_prevalence_mlls(loc, ref, beta_anchor=anchored)
            actual = float(data.y.mean())
            estimates.append({
                "site": int(site), "n": len(data), "actual": actual, "anchored": anchored, "estimate": p,
                "boundary": boundary, "error": p - actual,
                "sampling_interval_contains_actual": estimate["ci95_low"] <= actual <= estimate["ci95_high"],
            })
    table = pd.DataFrame(estimates)
    errors = table.groupby("anchored").error
    mae, rmse = errors.apply(lambda x: x.abs().mean()), errors.apply(lambda x: np.sqrt(x.pow(2).mean()))
    promotes = bool(mae[True] <= mae[False] and rmse[True] <= rmse[False])
    return write(
        "statistics", {
            "band_n": band["n"], "band_resistant": band["n_resistant"], "band_npv": band["npv"],
            "production_t_bin": float(production["t_bin"]), "production_lo": float(production["lo"]),
            "production_band_n": pooled["n"], "production_band_resistant": pooled["n_resistant"],
            "production_band_npv": pooled["npv"],
            "production_npv_at_or_below_lo": float(1 - at_or_below_lo.mean()),
            "raw_mae": float(mae[False]), "anchored_mae": float(mae[True]),
            "raw_rmse": float(rmse[False]), "anchored_rmse": float(rmse[True]),
        }, output, tables={"site_prevalence": table}, extra={"promote_beta_anchor": promotes},
        method="Audit threshold inversion twice: with each fold's own thresholds (band_*) and with the single "
               "production thresholds on the pooled out-of-fold scores (production_*). Compare both prevalence "
               "methods at the same sites using saved patient-grouped OOF scores and a common reference prior.",
        caveats="Patients were held out within S1. Whole sites were not withheld during S1 training. "
                "Bootstrap intervals measure sampling variability under label-shift assumptions. The pooled "
                "production view applies thresholds fitted on all rows to scores from five fold models, so it "
                "describes the shipped thresholds and is not a held-out estimate.",
    )


def queue_audit(mutations: pd.DataFrame, floor: float, seed: int, output: Path) -> Path:
    oof = pd.read_parquet("results/oof_predictions.parquet").set_index("UNIQUEID")
    eligible = cat_muts(mutations[mutations.FRSf.ge(floor)]).drop_duplicates(["UNIQUEID", "MUT"])
    eligible = eligible[eligible.UNIQUEID.isin(oof.index)]
    referred = oof.loc[oof.cat_call.eq("U")]
    firm = eligible[~eligible.UNIQUEID.isin(referred.index)].copy()
    firm["y"] = firm.UNIQUEID.map(oof.y)
    summaries = firm.groupby("MUT").y.agg(["size", "sum"])
    counts = {variant: (int(n), int(k)) for variant, n, k in summaries.itertuples()}
    # Use source-cohort firm evidence to estimate a modest gene-level prior.
    priors = firm.drop_duplicates(["GENE", "UNIQUEID"]).groupby("GENE").y.agg(["size", "sum"])
    firm_labels = oof.loc[oof.cat_call.ne("U"), "y"]
    profiles = {sid: () for sid in referred.index}
    profiles.update(eligible[eligible.UNIQUEID.isin(referred.index)].groupby("UNIQUEID").MUT.agg(tuple))
    waiting = Counter(variant for variants in profiles.values() for variant in variants)
    gain = {}
    for variant in waiting:
        gene = variant.split("@", 1)[0]
        n, k = priors.loc[gene] if gene in priors.index else (len(firm_labels), firm_labels.sum())
        mean = (k + 1) / (n + 2)
        n, k = counts.get(variant, (0, 0))
        gain[variant] = waiting[variant] * expected_info_gain(10 * mean + k, 10 * (1 - mean) + n - k)

    def order(scores: Mapping[str, float]) -> list[str]:
        return sorted(profiles, key=lambda sid: (-max((scores[v] for v in profiles[sid]), default=0), sid))

    random_order = sorted(profiles)
    np.random.default_rng(seed).shuffle(random_order)
    rows = []
    for strategy, ordering in (("info_gain", order(gain)), ("count", order(waiting)), ("random", random_order)):
        for budget in (0, 1, 2, 5, 10, 20, 50):
            summary = test_budget_summary(profiles, ordering, counts, referred.y.to_dict(), budget)
            rows.append({"strategy": strategy, "budget": budget, **summary})
    table = pd.DataFrame(rows)
    assert table.groupby("budget").tested.nunique().le(1).all()
    assert table[["baseline", "tested", "new_unretested", "unresolved"]].sum(axis=1).eq(len(referred)).all()
    return write(
        "queue", {"referred": len(referred), "zero_budget_proxy_resolution": int(table.baseline.iloc[0])},
        output, tables={"equal_test_budget": table},
        method="Retrospective label reveal at equal numbers of unique tests. Remove already proxy-resolved "
               "cases from the lab queue and keep evidence distinct per variant.",
        caveats="This is a retrospective unlock proxy on a fixed archive. Live ranking remains probability-based.",
    )


def catalogue_grades(catalogue: Path, rows: pd.DataFrame) -> pd.Series:
    rc = piezo.ResistanceCatalogue(str(catalogue))
    grades = {}
    for variant in rows.MUT.unique():
        try:
            prediction = rc.predict(variant)
            grades[variant] = prediction.get("BDQ", "S") if isinstance(prediction, dict) else str(prediction)
        except Exception:  # noqa: BLE001 — preserve historical comparator error handling
            grades[variant] = "S"
    return rows.MUT.map(grades)


def isolate_calls(ids: pd.Series, variant_ids: pd.Series, grades: pd.Series,
                  selected: pd.Series | None = None) -> np.ndarray:
    if selected is not None:
        grades = grades.mask(grades.eq("R") & selected.reindex(grades.index, fill_value=False), "U")
    return ids.map(grades.groupby(variant_ids).agg(_aggregate)).fillna("S").to_numpy()


def veto_policy(samples: pd.DataFrame, mutations: pd.DataFrame, processed: Path, floor: float,
                external: Path, output: Path, scratch: Path) -> Path:
    cds = load_cds(processed / "rv0678_cds.fasta")
    revised = variant_effects(mutations, cds)
    high_conf = set(revised.loc[revised.high_conf, "MUT"])
    archived = pd.read_csv("models/lr_mechanism/lof_effects.csv")
    old = set(archived.loc[archived.high_conf, "MUT"])
    oof = pd.read_parquet("results/oof_predictions.parquet").set_index("UNIQUEID")
    archived_changes = pd.read_csv("results/models/lr_mechanism/e16_lof_ablation/call_flips.csv")
    km, km_rows = load_km_cohort(external, processed)
    km_ids = km.UNIQUEID
    assert set(samples.UNIQUEID).isdisjoint(km_ids)
    split_inputs = [
        (f"S1_{fold}", samples.loc[samples.UNIQUEID.isin(data.index)], mutations,
         processed / f"cache/cat_fold{fold}.csv")
        for fold, data in oof.groupby("fold")
    ]
    split_inputs += [
        (name, samples.iloc[test], mutations, processed / f"cache/cat_e16_{name}.csv")
        for name, _, test in cross_source_folds(samples)
    ]
    split_inputs.append(("KM", km, km_rows, Path("models/lr_model/catalogue_bdq.csv")))
    audits = []
    for name, cohort, all_rows, catalogue in split_inputs:
        rows = all_rows[all_rows.UNIQUEID.isin(cohort.UNIQUEID) & all_rows.FRSf.ge(floor)]
        rows = rows[~rows.IS_SYN & ~rows.IS_NULL]
        core_rows = cat_muts(rows)
        grades = catalogue_grades(catalogue, core_rows)

        off = isolate_calls(cohort.UNIQUEID, core_rows.UNIQUEID, grades)
        if name.startswith("S1"):
            assert np.array_equal(off, cohort.UNIQUEID.map(oof.cat_call).to_numpy()), name
        _, legacy = sample_mech_flags(all_rows[all_rows.UNIQUEID.isin(cohort.UNIQUEID)],
                                      cohort.UNIQUEID, cds, frs_min=floor)
        archived_split = "S1" if name.startswith("S1") else name
        archived_referrals = archived_changes.loc[archived_changes.split.eq(archived_split), "UNIQUEID"]
        candidates = {
            "archived_E16": apply_veto(off, cohort.UNIQUEID.isin(archived_referrals).to_numpy()),
            "current_E16_reconstruction": apply_veto(off, legacy.veto_fire.to_numpy()),
        }
        for mode, high, strict_modifier, missense_bypass in (
            ("live_baseline", old, False, False),
            ("B7_only", old, False, False),
            ("B8_only", old & high_conf, False, False),
            ("B3_only", old, True, False),
            ("N1_only", old, False, True),
            ("combined", high_conf, True, True),
        ):
            selected = live_veto_targets(rows, high, strict_modifier=strict_modifier, missense_bypass=missense_bypass)
            candidates[mode] = isolate_calls(cohort.UNIQUEID, core_rows.UNIQUEID, grades, selected)
        for mode, prediction in {"off": off, **candidates}.items():
            audits.append(pd.DataFrame({
                "id": cohort.UNIQUEID.to_numpy(), "split": name,
                "source": cohort.get("SRC", pd.Series("KM", index=cohort.index)).to_numpy(),
                "y": cohort.y.to_numpy(), "mode": mode, "off": off,
                "before": candidates["live_baseline"], "call": prediction,
            }))
    all_calls = pd.concat(audits, ignore_index=True)
    assert (all_calls.loc[all_calls["mode"].eq("B7_only"), "before"] ==
            all_calls.loc[all_calls["mode"].eq("B7_only"), "call"]).all()
    scratch.mkdir(parents=True, exist_ok=True)
    all_calls.loc[all_calls.before.ne(all_calls.call)].to_parquet(scratch / "veto_call_changes.parquet", index=False)
    all_calls["scope"] = all_calls.split.str.replace(r"^S1_\d+$", "S1", regex=True)
    summary = []
    for (scope, mode), section in all_calls.groupby(["scope", "mode"]):
        summary.append({
            "scope": scope, "mode": mode, "resistant": int(section.y.sum()),
            "susceptible": int(section.y.eq(0).sum()), **ternary_metrics(section.y, section.call),
        })
    report = pd.DataFrame(summary).set_index(["scope", "mode"])
    s1 = report.loc[("S1", "combined")].to_dict()
    km_checks = all_calls[all_calls.scope.eq("KM") & all_calls["mode"].eq("combined")]
    km_changed = km_checks[km_checks.off.ne(km_checks.call)]
    s1_reduction = report.loc[("S1", "off"), "sens_firm"] - s1["sens_firm"]
    gates = {
        "km_specificity_preserved": bool(
            report.loc[("KM", "combined"), "spec_firm"] >= report.loc[("KM", "off"), "spec_firm"]
        ),
        "km_all_changes_are_referrals": bool((km_changed.off.eq("R") & km_changed.call.eq("U")).all()),
        "s1_sensitivity_reduction_within_margin": bool(s1_reduction <= 0.005),
        "no_susceptible_calls_created_by_modifier": bool(
            ~((all_calls["mode"].eq("combined") & all_calls.off.ne("S")) & all_calls.call.eq("S")).any()
        ),
    }
    transitions = all_calls.groupby(["scope", "split", "source", "mode", "before", "call", "y"]).size()
    return write(
        "veto_policy", {
            "promoted": all(gates.values()), "s1_sens_firm_reduction": float(s1_reduction),
            "km_call_changes": len(km_changed), "annotation_eligibility_changes": len(old ^ high_conf),
        }, output, tables={
            "cohort_metrics": report.reset_index(), "transitions": transitions.rename("n").reset_index(),
        }, extra={
            "promoted": all(gates.values()), "gates": gates, "s1_metrics": s1, "high_conf": sorted(high_conf),
            "policy": "verify-v3-modifier",
            "catalogue_sha256": catalogue_digest(Path("models/lr_model/catalogue_bdq.csv")),
        },
        method="Verify saved S1 calls with the frozen fold catalogues. Compare each candidate with the "
               "historical E16 policy and with the per-variant live policy. Apply D011 on S1 and KM.",
        caveats="B7 has no numeric-length cases in these source inputs. Unverified or unphased modifier "
                "indels remain ineligible. KM has limited positives and undocumented assay information.",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", choices=("intake", "statistics", "queue", "veto_policy"))
    parser.add_argument("--results-dir", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    args = parser.parse_args()
    config = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    processed = Path(config["paths"]["processed"])
    floor = config["features"]["frs_min"]
    if args.audit == "statistics":  # reads only saved out-of-fold scores and thresholds, so no raw data is needed
        print(statistics(args.results_dir))
        return
    samples = pd.read_parquet(processed / "samples.parquet")
    if args.audit == "intake":
        result = intake_audit(samples, Path(config["paths"]["raw"]), floor, args.results_dir)
    elif args.audit == "queue":
        result = queue_audit(pd.read_parquet(processed / "mutations.parquet"), floor,
                             config["seeds"]["bootstrap"], args.results_dir)
    else:
        result = veto_policy(
            samples, pd.read_parquet(processed / "mutations.parquet"), processed, floor,
            Path("data/external_cryptic_v34"), args.results_dir, args.scratch,
        )
    print(result)


if __name__ == "__main__":
    main()
