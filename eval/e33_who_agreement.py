"""E33: agreement with the WHO v2 catalogue on held-out isolates (hackathon R2 check 1).

Definition locked in docs/DECISIONS.md D028 BEFORE this script was run:
  reference  = the WHO v2 catalogue's own call (E02 rule), primary allele-fraction cut 0.75, secondary 0.1
  WHO U      = no reference label, excluded (count reported)
  output A   = Discern final (catalogue) call; a Discern U counts as a disagreement
  output B   = risk model, two-class (p >= t_bin of the fold / production t_bin)
  data       = S1 patient-grouped out-of-fold (11,868) and the external KM cohort (792)
  pass mark  = sensitivity >= 0.90 and specificity >= 0.90 on S1, primary cut, for A and for B separately
No threshold, model or catalogue is changed to reach a pass mark.
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import joblib
import numpy as np
import pandas as pd
import piezo
import yaml
from km_cohort import load_km_cohort

from discern.catalogue import apply_catalogue, who_as_is
from discern.features import design, sample_tables
from discern.model import score
from discern.results_io import write_result
from discern.shrinkage import wilson

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
models_dir = Path(cfg["paths"]["models"]) / "lr_model"
PASS = 0.90
CUTS = (0.75, 0.1)
PRIMARY_CUT = 0.75

who_rc = piezo.ResistanceCatalogue(str(raw / "catalogues/WHOv2/NC_000962.3_WHO-UCN-TB-2023.5_v2.0_GARC1_RFUS.csv"))


def agreement(who, ours_r, ours_s, label):
    """Agreement of one Discern output with the WHO calls. ours_r / ours_s: boolean arrays (called R / called S)."""
    who = np.asarray(who)
    nR, nS = int((who == "R").sum()), int((who == "S").sum())
    hit_r = int((ours_r & (who == "R")).sum())
    hit_s = int((ours_s & (who == "S")).sum())
    ours_firm = ours_r | ours_s
    firm_r = int((ours_r & (who == "R") & ours_firm).sum())
    n_r_firm = int(((who == "R") & ours_firm).sum())
    firm_s = int((ours_s & (who == "S") & ours_firm).sum())
    n_s_firm = int(((who == "S") & ours_firm).sum())
    lo_r, hi_r = wilson(hit_r, nR)
    lo_s, hi_s = wilson(hit_s, nS)
    return {
        "group": label, "n_who_R": nR, "n_who_S": nS, "n_who_U_excluded": int((who == "U").sum()),
        "sens": hit_r / nR if nR else float("nan"), "sens_lo": lo_r, "sens_hi": hi_r,
        "spec": hit_s / nS if nS else float("nan"), "spec_lo": lo_s, "spec_hi": hi_s,
        "sens_firm_only": firm_r / n_r_firm if n_r_firm else float("nan"),
        "spec_firm_only": firm_s / n_s_firm if n_s_firm else float("nan"),
        "n_ours_U_among_who_R": int(((who == "R") & ~ours_firm).sum()),
        "n_ours_U_among_who_S": int(((who == "S") & ~ours_firm).sum()),
    }


# ---------------------------------------------------------------- S1 out-of-fold
s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
oof = pd.read_parquet("results/oof_predictions.parquet").reset_index(drop=True)
assert list(oof.UNIQUEID) == list(s.UNIQUEID) or set(oof.UNIQUEID) == set(s.UNIQUEID)
s = s.set_index("UNIQUEID").loc[oof.UNIQUEID].reset_index()
th = pd.read_csv(Path("results/models/lr_model/e04_s1_patient_cv/thresholds_per_fold.csv"))
t_bin = oof.fold.map(lambda k: float(th.iloc[int(k)]["t_bin"])).to_numpy()
model_r = (oof.p.to_numpy() >= t_bin)
# sanity: this must reproduce the registered E04 binary figures
y = oof.y.to_numpy()
assert abs((model_r & (y == 1)).sum() / (y == 1).sum() - 0.8348729792147807) < 1e-9
assert abs(((~model_r) & (y == 0)).sum() / (y == 0).sum() - 0.9481003453917469) < 1e-9
cat = oof.cat_call.to_numpy()
src = oof.SRC.to_numpy()

rows = []
who_calls = {}
for cut in CUTS:
    w, _ = who_as_is(who_rc, s, m, cut)
    who_calls[cut] = w
    for label, sel in (("S1 pooled", np.ones(len(oof), bool)), ("S1 CRyPTIC", src == "CRyPTIC"),
                       ("S1 NICD", src == "NICD")):
        for out_name, r_, s_ in (("A final call", cat == "R", cat == "S"),
                                 ("B risk model", model_r, ~model_r)):
            rows.append({"cut": cut, "output": out_name, **agreement(w[sel], r_[sel], s_[sel], label)})

# ---------------------------------------------------------------- external KM cohort
km, mk = load_km_cohort(Path("data/external_cryptic_v34"), proc)
ids = km.UNIQUEID.values
s_ext = km[["UNIQUEID", "y"]].copy()
prod_rc = piezo.ResistanceCatalogue(str(models_dir / "catalogue_bdq.csv"))
km_cat = apply_catalogue(prod_rc, s_ext, mk, frs_min=cfg["features"]["frs_min"])
art = joblib.load(models_dir / "bdq_lr.joblib")
core, a = sample_tables(mk, ids, art["frs_min"], tuple(art["dbd"]))
_, P = score(art["final"], art["platt"], design(core, a, art["vocab"], "F2").values)
km_model_r = P >= art["thresholds"]["t_bin"]
for cut in CUTS:
    w, _ = who_as_is(who_rc, s_ext, mk, cut)
    for out_name, r_, s_ in (("A final call", km_cat == "R", km_cat == "S"),
                             ("B risk model", km_model_r, ~km_model_r)):
        rows.append({"cut": cut, "output": out_name, **agreement(w, r_, s_, "External KM cohort")})

table = pd.DataFrame(rows)

# ---------------------------------------------------------------- headline figures
obs: dict = {"who_cut_primary": PRIMARY_CUT, "pass_mark": PASS}
prim = table[(table.cut == PRIMARY_CUT) & (table.group == "S1 pooled")].set_index("output")
for tag, name in (("A", "A final call"), ("B", "B risk model")):
    r = prim.loc[name]
    obs[f"s1_{tag}_sens_vs_who"] = float(r.sens)
    obs[f"s1_{tag}_spec_vs_who"] = float(r.spec)
    obs[f"s1_{tag}_both_at_least_0.90"] = bool(r.sens >= PASS and r.spec >= PASS)
    k = table[(table.cut == PRIMARY_CUT) & (table.group == "External KM cohort") & (table.output == name)].iloc[0]
    obs[f"km_{tag}_sens_vs_who"] = float(k.sens)
    obs[f"km_{tag}_spec_vs_who"] = float(k.spec)
obs["s1_n_who_R"] = int(prim.iloc[0].n_who_R)
obs["s1_n_who_S"] = int(prim.iloc[0].n_who_S)
obs["s1_n_who_U_excluded"] = int(prim.iloc[0].n_who_U_excluded)
sec = table[(table.cut == 0.1) & (table.group == "S1 pooled")].set_index("output")
for tag, name in (("A", "A final call"), ("B", "B risk model")):
    obs[f"s1_{tag}_sens_vs_who_cut0.1"] = float(sec.loc[name].sens)
    obs[f"s1_{tag}_spec_vs_who_cut0.1"] = float(sec.loc[name].spec)

out = write_result(
    "who_agreement", "e33_who_agreement", obs,
    tables={"agreement": table},
    method="Reference = WHO v2 catalogue call per isolate (E02 rule, cut 0.75 primary, 0.1 secondary; WHO U excluded). "
           "Output A = Discern final catalogue call (S1: out-of-fold calls; KM: production catalogue; a U counts as "
           "a disagreement). Output B = calibrated model p >= t_bin (S1: per-fold t_bin; KM: production t_bin). "
           "Wilson 95% intervals. Locked in docs/DECISIONS.md D028 before this run.",
    interpretation="Concordance with the WHO catalogue, NOT accuracy against the laboratory test. Accuracy against "
                   "lab phenotype is E03/E04/E_km and stays below 90% sensitivity.",
    caveats="WHO v2 may have been built partly from these CRyPTIC isolates, so agreement is not independent. "
            "Discern's catalogue uses the same method family on the same kind of data. No thresholds were tuned.",
    reproduce="python eval/e33_who_agreement.py",
    supports="Hackathon R2 check 1 (agreement with the WHO catalogue on held-out data).",
)
print(table.round(4).to_string())
print({k: v for k, v in obs.items()})
print(out)
