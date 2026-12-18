"""E08: novel-variant test S4 + structure features (AGENTS.md section 11.1) and novel biophysical extension."""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import json
import numpy as np
import pandas as pd
import yaml
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

from discern.results_io import write_result
from discern.structure import parse_pdb, sample_features, sample_biophysical_features

cfg = yaml.safe_load(open("config.yaml"))
raw, proc = Path(cfg["paths"]["raw"]), Path(cfg["paths"]["processed"])
s = pd.read_parquet(proc / "samples.parquet")
m = pd.read_parquet(proc / "mutations.parquet")
struct = parse_pdb(raw / "data/Rv0678_WT.pdb")

# The record written before the residue numbering was corrected (D027), kept beside the new one.
BEFORE = Path("results/models/structure_test/e08_novel_variant/before_offset_fix.json")
before = json.loads(BEFORE.read_text(encoding="utf-8"))["observed"] if BEFORE.is_file() else {}

mm = m[~m.IS_SYN & ~m.IS_NULL & (m.FRSf >= 0.1)]
# subset: Rv0678 variants all missense, no atpE/pepQ variant
rv = mm[mm.GENE == "Rv0678"]
other = mm[mm.GENE.isin(["atpE", "pepQ"])]
has_other = set(other.UNIQUEID)
rv_all_mis = rv.groupby("UNIQUEID").is_mis.all()
cand = rv_all_mis[rv_all_mis].index
ids = [i for i in cand if i not in has_other]
sub = s[s.UNIQUEID.isin(ids)].reset_index(drop=True)
rv_sub = rv[rv.UNIQUEID.isin(ids)]
pos_by = rv_sub[rv_sub.is_mis].groupby("UNIQUEID").pos.apply(list)
key_by = rv_sub.groupby("UNIQUEID").MUT.apply(lambda x: "|".join(sorted(x)))

feats = []
bio_feats = []
for uid in sub.UNIQUEID:
    f = sample_features(pos_by.get(uid, []), struct, tuple(cfg["features"]["dbd_range"]))
    feats.append(f)
    u_rv = rv_sub[rv_sub.UNIQUEID == uid]
    bf = sample_biophysical_features(u_rv, struct, tuple(cfg["features"]["dbd_range"]))
    bio_feats.append(bf)

F = pd.DataFrame(feats)
F_bio = pd.DataFrame(bio_feats)
y = sub.y.values
keys = sub.UNIQUEID.map(key_by).values
base_cols = ["dbd_flag", "n_pos"]
struct_cols = ["min_dna_dist", "max_burial", "outside_structure"]
bio_cols = ["max_grantham", "rec_helix", "helix_breaker"]


def cv_auc(df, cols, C=0.5):
    X = df[cols].values
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=5).split(X, y, keys):
        sc = StandardScaler().fit(X[tr])
        lr = LogisticRegression(C=C, class_weight="balanced", max_iter=4000).fit(sc.transform(X[tr]), y[tr])
        oof[te] = lr.predict_proba(sc.transform(X[te]))[:, 1]
    return float(roc_auc_score(y, oof))


auc_base = cv_auc(F, base_cols)
auc_struct = cv_auc(F, base_cols + struct_cols)
auc_bio = cv_auc(F_bio, bio_cols)
auc_full_novel = cv_auc(F_bio, ["dbd_flag"] + bio_cols)

obs = {
    "n_samples": len(sub), "n_distinct_sets": int(pd.Series(keys).nunique()),
    "n_resistant": int(y.sum()), "auc_region_count": auc_base, "auc_plus_structure": auc_struct,
    "auc_plus_biophysics": auc_bio, "auc_full_novel": auc_full_novel,
}
out = write_result("structure_test", "e08_novel_variant", obs,
                   expected={"auc_plus_structure": 0.57}, tolerance={"auc_plus_structure": 0.08},
                   tables={"subset": pd.DataFrame({"UNIQUEID": sub.UNIQUEID, "y": y, "key": keys})},
                   method=f"Subset: Rv0678 all-missense, no atpE/pepQ (n={obs['n_samples']}, {obs['n_distinct_sets']} clusters). "
                          "GroupKFold(5) by variant-set key. StandardScaler + LR(C=0.5, balanced). Baseline structure vs "
                          "exploratory biophysical (Grantham distance, recognition helix alpha4, helix breakers). Distances to DNA "
                          "and burial use Rv0678_WT.pdb with residue numbers converted to gene numbering (PDB number minus 2, D027).",
                   interpretation=f"Adding the structure columns gives AUC {obs['auc_plus_structure']:.4f} against "
                                  f"{obs['auc_region_count']:.4f} for region and count alone, so structure does not rescue "
                                  "prediction for unseen missense variants (pre-registered negative baseline). The exploratory "
                                  f"biophysical features give AUC {obs['auc_plus_biophysics']:.4f} on this small subset without "
                                  "external validation and are NOT in the production model."
                                  + (f" Before the numbering correction the structure value was {before['auc_plus_structure']:.4f}; "
                                     "the other three values did not change." if before else ""),
                   caveats="DNA chains are a modeled complex. Grantham matrix captures radical vs conservative substitutions. "
                           "Exploratory subset only; balanced class weighting deviates from production calibration. "
                           "The recognition-helix range (62 to 68) has an unverified source (D027).",
                   reproduce="python eval/e08_novel_variant.py",
                   supports="Reproduces the pre-registered E08 negative baseline; documents an exploratory subset hypothesis.",
                   extra={"before_offset_fix": before} if before else None)
print(json.dumps(obs, indent=1))
