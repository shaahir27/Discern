"""E36: why the final call defers (descriptive diagnosis behind D029). No model is fitted here.

Everything is read from the held-out predictions, the processed tables and the WHO v2 catalogue.
Rare/recurrent groups use whole-dataset carrier counts and are for description only, never for prediction.
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import numpy as np
import pandas as pd
import piezo
import yaml

from discern.catalogue import who_as_is
from discern.results_io import write_result

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
rc = piezo.ResistanceCatalogue(str(raw / "catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"))
s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
oof = pd.read_parquet("results/oof_predictions.parquet").reset_index(drop=True)
s = s.set_index("UNIQUEID").loc[oof.UNIQUEID].reset_index()
who075, cache075 = who_as_is(rc, s, m, 0.75)
oof["who"] = who075


def klass(df):
    return np.select([df.is_stop, df.is_indel, df.is_prom, df.is_mis], ["stop", "indel", "promoter", "missense"], "other")


obs: dict = {}
tables: dict = {}

# 1. WHO R, Discern U ----------------------------------------------------------------
g = oof[(oof.who == "R") & (oof.cat_call == "U")]
obs["n_who_R"] = int((oof.who == "R").sum())
obs["n_who_R_discern_U"] = len(g)
obs["n_who_R_discern_U_lab_resistant"] = int(g.y.sum())
obs["who_R_discern_U_median_probability"] = float(g.p.median())
mm = m[~m.IS_SYN & ~m.IS_NULL & (m.FRSf >= 0.75) & m.UNIQUEID.isin(set(g.UNIQUEID))].copy()
mm = mm[mm.MUT.map(cache075) == "R"]
mm["class"] = klass(mm)
tables["who_R_discern_U_by_class"] = (
    mm.groupby(["GENE", "class"]).UNIQUEID.nunique().rename("isolates").reset_index().sort_values("isolates", ascending=False)
)

# 2. WHO S, Discern U ----------------------------------------------------------------
g2 = oof[(oof.who == "S") & (oof.cat_call == "U")]
obs["n_who_S_discern_U"] = len(g2)
obs["n_who_S_discern_U_lab_resistant"] = int(g2.y.sum())
q = m[~m.IS_SYN & ~m.IS_NULL & (m.FRSf >= 0.1) & m.UNIQUEID.isin(set(g2.UNIQUEID))
      & ~m.GENE.isin(["mmpL5", "mmpS5"])]
tables["who_S_discern_U_by_variant"] = (
    q.groupby("MUT").UNIQUEID.nunique().rename("isolates").reset_index().sort_values("isolates", ascending=False).head(12)
)

# 3. ceiling -------------------------------------------------------------------------
v3 = m[~m.IS_SYN & ~m.IS_NULL & (m.FRSf >= 0.1) & m.GENE.isin(["Rv0678", "atpE", "pepQ"])]
res = s[s.y == 1]
none = int((~res.UNIQUEID.isin(set(v3.UNIQUEID))).sum())
obs["n_resistant"] = len(res)
obs["n_resistant_no_core_variant"] = none
obs["max_sensitivity_core_genes"] = 1 - none / len(res)

# 4. Rv0678 truncating variants: raw rate against likelihood ratio, by source ---------
lab = s.set_index("UNIQUEID")[["y", "SRC", "METHOD_MIC"]]
t = m[(m.GENE == "Rv0678") & (m.FRSf >= 0.75) & ((m.is_indel & (m.INDEL_LENGTH.fillna(0) % 3 != 0)) | m.is_stop)]
t = t.drop_duplicates(["UNIQUEID", "MUT"]).copy()
t["carriers"] = t.MUT.map(t.groupby("MUT").UNIQUEID.nunique())
t = t.join(lab, on="UNIQUEID")
smp = t.groupby("UNIQUEID").agg(carriers=("carriers", "max"), y=("y", "first"), SRC=("SRC", "first"))
smp["group"] = np.where(smp.carriers >= 3, "recurrent (3 or more carriers)", "rare (1 or 2 carriers)")
tot = s.groupby("SRC").y.agg(n="size", resistant="sum")
rows = []
for (grp, src), d in smp.groupby(["group", "SRC"]):
    n_r, n_s = int(tot.loc[src, "resistant"]), int(tot.loc[src, "n"] - tot.loc[src, "resistant"])
    k_r, k_s = int(d.y.sum()), int((1 - d.y).sum())
    lr = ((k_r + 0.5) / (n_r + 1)) / ((k_s + 0.5) / (n_s + 1))     # 0.5 added to each cell so a zero cell stays finite
    prior_odds = 0.05 / 0.95
    rows.append({"group": grp, "source": src, "isolates": len(d), "resistant": k_r, "raw_rate": k_r / len(d),
                 "source_resistant_share": n_r / (n_r + n_s), "likelihood_ratio": lr,
                 "probability_at_5pct_prevalence": prior_odds * lr / (1 + prior_odds * lr)})
tables["rv0678_truncating_rate_vs_ratio"] = pd.DataFrame(rows)
rare = tables["rv0678_truncating_rate_vs_ratio"].query("group.str.startswith('rare')", engine="python").set_index("source")
for src in ("CRyPTIC", "NICD"):
    obs[f"rare_truncating_{src}_raw_rate"] = float(rare.loc[src, "raw_rate"])
    obs[f"rare_truncating_{src}_likelihood_ratio"] = float(rare.loc[src, "likelihood_ratio"])
geo_lr = float(np.sqrt(rare.likelihood_ratio.prod()))          # the two sources agree, so combine them
obs["rare_truncating_geometric_mean_likelihood_ratio"] = geo_lr
odds_at_5pct = geo_lr * 0.05 / 0.95
obs["rare_truncating_probability_at_5pct"] = odds_at_5pct / (1 + odds_at_5pct)
# prior odds needed so that posterior odds reach 4 (probability 0.80): 4 / LR
obs["rare_truncating_prevalence_needed_for_0.80"] = (4 / geo_lr) / (1 + 4 / geo_lr)

# 5. CRyPTIC MIC of Rv0678 frameshift/stop carriers ----------------------------------
c = t[t.SRC == "CRyPTIC"].drop_duplicates("UNIQUEID").copy()
c["mic"] = pd.to_numeric(c.METHOD_MIC.astype(str).str.replace("<=", "", regex=False).str.replace(">", "", regex=False),
                         errors="coerce")
obs["cryptic_truncating_isolates"] = len(c)
obs["cryptic_truncating_resistant"] = int(c.y.sum())
obs["cryptic_truncating_mic_exactly_0.25"] = int((c.mic == 0.25).sum())
obs["cryptic_truncating_mic_at_or_below_0.015"] = int((c.mic <= 0.015).sum())
obs["cryptic_resistant_means_mic_above"] = 0.25
tables["cryptic_mic_of_truncating_carriers"] = c.groupby("mic").y.agg(isolates="size", resistant="sum").reset_index()
ins192 = t[(t.MUT == "Rv0678@192_ins_g") & (t.SRC == "CRyPTIC")].drop_duplicates("UNIQUEID")
obs["cryptic_192_ins_g_isolates"] = len(ins192)
obs["cryptic_192_ins_g_from_site_5"] = int(s.set_index("UNIQUEID").loc[ins192.UNIQUEID].SITEID.eq(5).sum())
obs["cryptic_192_ins_g_resistant"] = int(ins192.y.sum())

write_result(
    "who_agreement", "e36_deferral_diagnosis", obs, tables=tables,
    method="Descriptive diagnosis of the S1 out-of-fold catalogue calls against the WHO v2 call (cut 0.75): which "
           "isolates are deferred and why, the sensitivity ceiling of the three core genes, and the raw resistance rate "
           "against the likelihood ratio of rare Rv0678 truncating variants in each source (0.5 added to each cell).",
    interpretation="Rare truncating variants have the same evidence strength in both sources; the raw rates differ "
                   "because the sources differ in prevalence. At a 5% prevalence that evidence gives a probability "
                   "below the 0.80 bar for calling R, so deferral is the prevalence-safe behaviour.",
    caveats="Descriptive only. Rare/recurrent groups use whole-dataset carrier counts. Likelihood ratios are crude "
            "(no site or lineage adjustment) and rest on small counts for the rare group. WHO v2 may include these "
            "isolates.",
    reproduce="python eval/e36_deferral_diagnosis.py",
    supports="Root cause of the R2 final-call miss (D029).",
)
for k, v in obs.items():
    print(f"{k:50s} {v}")
for name, tab in tables.items():
    print("\n" + name)
    print(tab.round(3).to_string(index=False))
