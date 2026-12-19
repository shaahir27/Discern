"""E38: where the model struggles (descriptive record behind D031). No model is fitted here.

Reads the saved S1 out-of-fold predictions, the processed tables and the production model (for the external KM
cohort). Whole-dataset carrier groups are used for description only, never for prediction.
Flag = calibrated probability at or above the t_bin of that fold (S1) or the production t_bin (KM).
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import joblib
import numpy as np
import pandas as pd
import yaml
from km_cohort import load_km_cohort
from sklearn.metrics import average_precision_score, roc_auc_score

from discern.features import design, sample_tables
from discern.model import score, sens_at_spec
from discern.results_io import write_result

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
proc = Path(cfg["paths"]["processed"])
md = Path(cfg["paths"]["models"]) / "lr_model"
s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
oof = pd.read_parquet("results/oof_predictions.parquet").reset_index(drop=True)
th = pd.read_csv("results/models/lr_model/e04_s1_patient_cv/thresholds_per_fold.csv")
oof["flag"] = oof.p.to_numpy() >= oof.fold.map(lambda k: float(th.iloc[int(k)]["t_bin"])).to_numpy()

LABEL = {1: "atpE", 2: "Rv0678 truncating", 3: "pepQ truncating", 4: "Rv0678 promoter", 5: "Rv0678 missense",
         6: "pepQ missense", 9: "only mmpL5/mmpS5"}


def dominant(muts: pd.DataFrame, ids) -> np.ndarray:
    """Most resistance-linked variant class carried by each isolate (priority order below), else 'no variant'."""
    v = muts[~muts.IS_SYN & ~muts.IS_NULL & (muts.FRSf >= 0.1) & muts.UNIQUEID.isin(set(ids))].copy()
    v["rank"] = np.select([
        v.GENE == "atpE",
        (v.GENE == "Rv0678") & (v.is_stop | v.is_indel),
        (v.GENE == "pepQ") & (v.is_stop | v.is_indel),
        (v.GENE == "Rv0678") & v.is_prom,
        (v.GENE == "Rv0678") & v.is_mis,
        v.GENE == "pepQ",
    ], [1, 2, 3, 4, 5, 6], 9)
    best = v.sort_values("rank").drop_duplicates("UNIQUEID").set_index("UNIQUEID")["rank"].map(LABEL)
    return pd.Series(ids).map(best).fillna("no variant").to_numpy()


oof["dominant"] = dominant(m, oof.UNIQUEID.to_numpy())
tables: dict = {}
obs: dict = {}

# ---- 1. within-source performance (S1 out-of-fold, KM) ------------------------------------------------------
km, mk = load_km_cohort(Path("data/external_cryptic_v34"), proc)
art = joblib.load(md / "bdq_lr.joblib")
core, a = sample_tables(mk, km.UNIQUEID.to_numpy(), art["frs_min"], tuple(art["dbd"]))
_, p_km = score(art["final"], art["platt"], design(core, a, art["vocab"], "F2").values)
km["p"] = p_km
km["flag"] = p_km >= art["thresholds"]["t_bin"]


def perf(y, p, flag, label, n_note=""):
    y, p, flag = np.asarray(y), np.asarray(p), np.asarray(flag)
    nR, nS = int((y == 1).sum()), int((y == 0).sum())
    sens, spec = (flag & (y == 1)).sum() / nR, ((~flag) & (y == 0)).sum() / nS
    return {"group": label, "n": len(y), "n_resistant": nR, "prevalence": nR / len(y),
            "auc": float(roc_auc_score(y, p)), "auprc": float(average_precision_score(y, p)),
            "flag_sens": float(sens), "flag_spec": float(spec), "J": float(sens + spec - 1),
            "sens_at_spec_0.95": sens_at_spec(y, p, 0.95)}


rows = [perf(oof.y, oof.p, oof.flag, "S1 pooled")]
for src in ("CRyPTIC", "NICD"):
    g = oof[oof.SRC == src]
    rows.append(perf(g.y, g.p, g.flag, f"S1 {src}"))
rows.append(perf(km.y, km.p, km.flag, "External KM"))
within = pd.DataFrame(rows)
tables["within_source"] = within
for _, r in within.iterrows():
    tag = r.group.replace("S1 ", "s1_").replace("External ", "").replace(" ", "_").lower()
    for k in ("n", "n_resistant", "auc", "flag_sens", "flag_spec"):
        obs[f"{tag}_{k}"] = float(r[k]) if k not in ("n", "n_resistant") else int(r[k])
obs["share_of_resistant_from_NICD"] = float(((oof.SRC == "NICD") & (oof.y == 1)).sum() / (oof.y == 1).sum())
obs["share_of_susceptible_from_CRyPTIC"] = float(((oof.SRC == "CRyPTIC") & (oof.y == 0)).sum() / (oof.y == 0).sum())

# ---- 2. false negatives and false positives by dominant class (S1) -------------------------------------------
fn, fp = oof[(oof.y == 1) & ~oof.flag], oof[(oof.y == 0) & oof.flag]
tables["s1_false_negatives"] = fn.dominant.value_counts().rename_axis("dominant_class").reset_index(name="n")
tables["s1_false_positives"] = fp.dominant.value_counts().rename_axis("dominant_class").reset_index(name="n")
obs["s1_false_negatives"], obs["s1_false_positives"] = len(fn), len(fp)
obs["s1_fn_only_pump_or_no_variant"] = int(fn.dominant.isin(["only mmpL5/mmpS5", "no variant"]).sum())

# ---- 3. resistance and flag rate by dominant class and source --------------------------------------------
byclass = (oof.groupby(["SRC", "dominant"]).agg(n=("y", "size"), n_resistant=("y", "sum"), resistant_rate=("y", "mean"),
                                                flagged=("flag", "mean")).reset_index())
tables["class_by_source"] = byclass.sort_values(["SRC", "n"], ascending=[True, False])

# ---- 4. the c-11a table: carrier resistance against each source's own baseline -----------------------------
def c11_flags(samples: pd.DataFrame, muts: pd.DataFrame) -> pd.DataFrame:
    v = muts[(muts.FRSf >= 0.1) & muts.GENE.isin(["Rv0678", "pepQ", "atpE"])]
    if "IS_SYN" in v:
        v = v[~v.IS_SYN & ~v.IS_NULL]
    c11 = set(v[v.MUT == "Rv0678@c-11a"].UNIQUEID)
    other = set(v[v.MUT != "Rv0678@c-11a"].UNIQUEID)
    d = samples[["UNIQUEID", "y"]].copy()
    d["c11_alone"] = d.UNIQUEID.isin(c11 - other)
    d["any_core"] = d.UNIQUEID.isin(set(v.UNIQUEID))
    return d


d_tr = c11_flags(s, m)
d_tr["SRC"] = s.SRC.to_numpy()
d_km = c11_flags(km, mk)
d_km["SRC"] = "KM"
dd = pd.concat([d_tr, d_km], ignore_index=True)
crow = []
for src, g in dd.groupby("SRC"):
    base = g.y.mean()
    for nm, col in (("c-11a alone", "c11_alone"), ("any core-gene variant", "any_core")):
        x, rest = g[g[col]], g[~g[col]]
        n, r = len(x), int(x.y.sum())
        odds = ((r + .5) / (n - r + .5)) / ((rest.y.sum() + .5) / (len(rest) - rest.y.sum() + .5))
        crow.append({"source": src, "group": nm, "n": n, "n_resistant": r, "resistant_rate": r / n,
                     "source_baseline": base, "odds_ratio_vs_rest": float(odds)})
c11 = pd.DataFrame(crow)
tables["c11a_by_source"] = c11
pooled = dd[dd.SRC != "KM"]
obs["c11a_alone_pooled_n"] = int(pooled.c11_alone.sum())
obs["c11a_alone_pooled_resistant"] = int(pooled[pooled.c11_alone].y.sum())
obs["pooled_baseline"] = float(pooled.y.mean())
for src in ("CRyPTIC", "NICD", "KM"):
    r = c11[(c11.source == src) & (c11.group == "c-11a alone")].iloc[0]
    obs[f"c11a_alone_{src}_n"], obs[f"c11a_alone_{src}_resistant"] = int(r.n), int(r.n_resistant)
    obs[f"c11a_alone_{src}_odds_ratio"] = float(r.odds_ratio_vs_rest)
    obs[f"c11a_alone_{src}_source_baseline"] = float(r.source_baseline)

# ---- 5. KM false positives by variant set -------------------------------------------------------------------
v = mk[(~mk.IS_SYN) & (~mk.IS_NULL) & (mk.FRSf >= 0.1) & mk.GENE.isin(["Rv0678", "atpE", "pepQ"])]
key = v.groupby("UNIQUEID").MUT.apply(lambda x: " | ".join(sorted(set(x))))
km["variant_set"] = km.UNIQUEID.map(key).fillna("(none in core genes)")
kfp = km[(km.y == 0) & km.flag]
tables["km_false_positives_by_set"] = kfp.variant_set.value_counts().head(12).rename_axis("variant_set").reset_index(name="n")
obs["km_false_positives"] = len(kfp)
obs["km_false_positives_c11a_alone"] = int((kfp.variant_set == "Rv0678@c-11a").sum())
obs["km_c11a_alone_mean_p"] = float(km[km.variant_set == "Rv0678@c-11a"].p.mean())
obs["km_t_bin"] = float(art["thresholds"]["t_bin"])

# ---- 6. ceiling and headroom --------------------------------------------------------------------------------
vs = m[~m.IS_SYN & ~m.IS_NULL & (m.FRSf >= 0.1)]
oof["variant_set"] = oof.UNIQUEID.map(vs.groupby("UNIQUEID").MUT.apply(lambda x: "|".join(sorted(set(x))))).fillna("")
core_any = set(m[(~m.IS_SYN) & (~m.IS_NULL) & (m.FRSf >= 0.1) & m.GENE.isin(["Rv0678", "atpE", "pepQ"])].UNIQUEID)
res = oof[oof.y == 1]
obs["resistant_without_core_variant"] = int((~res.UNIQUEID.isin(core_any)).sum())
obs["resistant_total"] = len(res)
obs["sensitivity_ceiling_core_genes"] = float(1 - obs["resistant_without_core_variant"] / len(res))
obs["auc_model_oof"] = float(roc_auc_score(oof.y, oof.p))
obs["auc_in_sample_oracle_exact_variant_set"] = float(roc_auc_score(oof.y, oof.groupby("variant_set").y.transform("mean")))
obs["n_distinct_variant_sets"] = int(oof.variant_set.nunique())

write_result(
    "source_confounding", "e38_error_anatomy", obs, tables=tables,
    method="Descriptive. S1 patient-grouped out-of-fold predictions (flag = p at or above the fold's t_bin) and the "
           "production model on the external KM cohort (production t_bin). Isolates are grouped by their most "
           "resistance-linked variant class. c-11a carriers are compared with each source's own baseline using an "
           "odds ratio against all other isolates of that source (0.5 added to each cell).",
    interpretation="Pooled figures mix a resistance-enriched source (most of the resistant isolates, see "
                   "share_of_resistant_from_NICD) with an unselected one (most of the susceptible isolates, see "
                   "share_of_susceptible_from_CRyPTIC). The unselected source is the realistic deployment "
                   "population and it behaves worse than the pooled figure. Missed resistance is almost all "
                   "invisible. False alarms concentrate in four intermediate classes, and c-11a alone sits at or "
                   "below baseline in every source while looking enriched when the sources are pooled.",
    caveats="Descriptive only. Whole-dataset carrier groups. Odds ratios are crude (no site or lineage adjustment). "
            "c-11a alone in KM rests on 2 resistant isolates. The oracle AUC is an in-sample upper bound, not a "
            "target.",
    reproduce="python eval/e38_error_anatomy.py",
    supports="D031 diagnosis: where the model struggles.",
)
for k, v_ in obs.items():
    print(f"{k:46s} {v_}")
for nm, tab in tables.items():
    print("\n" + nm)
    print(tab.round(3).to_string(index=False))
