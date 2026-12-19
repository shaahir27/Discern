"""E37: candidate C3, the loss-of-function expert rule (docs/DECISIONS.md D030, locked before this run).

Catalogue U + (frameshift or stop in Rv0678 or pepQ, allele fraction >= 0.1) -> R. Variant-specific R/S never overridden.
Judged against the laboratory result. Production is not changed.
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import numpy as np
import pandas as pd
import piezo
import yaml
from km_cohort import load_km_cohort

from discern.catalogue import cat_muts, who_as_is
from discern.grammar import is_truncating
from discern.metrics import agreement_with_reference, ternary_metrics
from discern.results_io import write_result

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
models_dir = Path(cfg["paths"]["models"]) / "lr_model"
FRS_MIN = cfg["features"]["frs_min"]
who_rc = piezo.ResistanceCatalogue(str(raw / "catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"))


def is_lof(df: pd.DataFrame) -> pd.Series:
    """The product's own rule (discern.grammar.is_truncating), applied row by row."""
    return pd.Series([is_truncating(g, sfx) for g, sfx in zip(df.GENE, df.suffix, strict=True)], index=df.index)


def agg(series):
    return "R" if (series == "R").any() else ("U" if (series == "U").any() else "S")


def call_samples(ids, m, rc, with_rule: bool):
    x = cat_muts(m[m.UNIQUEID.isin(set(ids)) & (m.FRSf >= FRS_MIN)]).copy()
    cache = {}
    for v in x.MUT.unique():
        try:
            r = rc.predict(v)
            cache[v] = r.get("BDQ", "S") if isinstance(r, dict) else str(r)
        except Exception:  # noqa: BLE001 - same rule as apply_catalogue
            cache[v] = "S"
    x["c"] = x.MUT.map(cache)
    if with_rule:
        x.loc[(x.c == "U") & is_lof(x), "c"] = "R"
    per = x.groupby("UNIQUEID").c.agg(agg)
    return pd.Series(ids).map(per).fillna("S").to_numpy(dtype=object)


# ------------------------------------------------------------------ S1: per-fold catalogues (cached from E03)
s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
oof = pd.read_parquet("results/oof_predictions.parquet").reset_index(drop=True)
base = np.empty(len(oof), dtype=object)
c3 = np.empty(len(oof), dtype=object)
for k in sorted(oof.fold.unique()):
    sel = (oof.fold == k).to_numpy()
    rc = piezo.ResistanceCatalogue(str(proc / "cache" / f"cat_fold{int(k)}.csv"))
    ids = oof.UNIQUEID[sel].to_numpy()
    base[sel] = call_samples(ids, m, rc, False)
    c3[sel] = call_samples(ids, m, rc, True)
assert (base == oof.cat_call.to_numpy()).all(), "baseline re-aggregation must reproduce the stored out-of-fold calls"
s = s.set_index("UNIQUEID").loc[oof.UNIQUEID].reset_index()
who075, _ = who_as_is(who_rc, s, m, 0.75)
y, src = oof.y.to_numpy(), oof.SRC.to_numpy()

rows = []


def evaluate(cohort, yy, calls_by_name, who):
    for name, calls in calls_by_name.items():
        lab = ternary_metrics(yy, calls)
        ag = agreement_with_reference(who, calls == "R", calls == "S", cohort)
        r = calls == "R"
        rows.append({
            "cohort": cohort, "candidate": name, "n": len(yy), "n_U": lab["n_U"], "n_U_resistant": lab["n_U_resistant"],
            "firm": lab["firm"], "lab_sens_firm": lab["sens_firm"], "lab_spec_firm": lab["spec_firm"],
            "lab_sens_U_as_S": lab["sens_U_as_S"], "lab_spec_U_as_S": lab["spec_U_as_S"],
            "n_R_calls": int(r.sum()), "R_calls_lab_resistant": int((r & (yy == 1)).sum()),
            "who_agree_sens": ag["sens"], "who_agree_sens_lo": ag["sens_lo"], "who_agree_sens_hi": ag["sens_hi"],
            "who_agree_spec": ag["spec"], "who_agree_spec_lo": ag["spec_lo"], "who_agree_spec_hi": ag["spec_hi"],
        })


calls = {"current catalogue": base, "C3 loss-of-function rule": c3}
evaluate("S1 pooled", y, calls, who075)
for label in ("CRyPTIC", "NICD"):
    sel = src == label
    evaluate(f"S1 {label}", y[sel], {k: v[sel] for k, v in calls.items()}, who075[sel])

# ------------------------------------------------------------------ external cohort (production catalogue)
km, mk = load_km_cohort(Path("data/external_cryptic_v34"), proc)
prod_rc = piezo.ResistanceCatalogue(str(models_dir / "catalogue_bdq.csv"))
ids = km.UNIQUEID.to_numpy()
km_calls = {"current catalogue": call_samples(ids, mk, prod_rc, False), "C3 loss-of-function rule": call_samples(ids, mk, prod_rc, True)}
km_who075, _ = who_as_is(who_rc, km[["UNIQUEID", "y"]], mk, 0.75)
evaluate("External KM cohort", km.y.to_numpy(), km_calls, km_who075)

table = pd.DataFrame(rows)
obs: dict = {}
ok = True
for cohort in ("S1 pooled", "S1 CRyPTIC"):
    b = table[(table.cohort == cohort) & (table.candidate == "current catalogue")].iloc[0]
    c = table[(table.cohort == cohort) & (table.candidate == "C3 loss-of-function rule")].iloc[0]
    key = cohort.replace(" ", "_")
    g1, g2, g3 = bool(b.lab_spec_firm - c.lab_spec_firm <= 0.010), bool(c.lab_sens_U_as_S >= b.lab_sens_U_as_S), bool(c.n_U < b.n_U)
    obs[f"C3_{key}_G1_spec_drop_ok"], obs[f"C3_{key}_G2_sens_not_lower"], obs[f"C3_{key}_G3_fewer_U"] = g1, g2, g3
    ok &= g1 and g2 and g3
    if cohort == "S1 CRyPTIC":
        added, added_r = int(c.n_R_calls - b.n_R_calls), int(c.R_calls_lab_resistant - b.R_calls_lab_resistant)
        obs["C3_CRyPTIC_added_R_calls"], obs["C3_CRyPTIC_added_R_lab_resistant"] = added, added_r
        obs["C3_CRyPTIC_added_R_resistant_share"] = added_r / added if added else None
        obs["C3_G4_added_R_share_at_least_0.80"] = bool(added and added_r / added >= 0.80)
obs["C3_lab_gates_G1_G3_pass"] = bool(ok)
obs["C3_all_gates_pass"] = bool(ok and obs["C3_G4_added_R_share_at_least_0.80"])

write_result(
    "who_agreement", "e37_lof_rule", obs, tables={"candidates": table},
    method="Per-fold cached catalogues (E03). Variant calls U that are frameshift or stop in Rv0678 or pepQ at allele "
           "fraction >= 0.1 become R; sample calls aggregate R>U>S. Baseline re-aggregation checked equal to the stored "
           "out-of-fold calls. Judged against the lab result. Locked in D030.",
    interpretation="Tests whether the WHO-style loss-of-function rule, as the only addition to the data-driven catalogue, "
                   "improves accuracy against the lab without adding R calls that fail Discern's own 0.80 definition.",
    caveats="Added after C1/C2 were seen (disclosed in D030). Rare truncating variants are about 17% lab-resistant in the "
            "unselected source, so G4 was expected to fail. External cohort has 35 resistant isolates. No production change.",
    reproduce="python eval/e37_lof_rule.py",
    supports="Root-cause test of the R2 final-call miss (D030).",
)
pd.set_option("display.width", 250)
print(table.round(3).to_string(index=False))
print(obs)
