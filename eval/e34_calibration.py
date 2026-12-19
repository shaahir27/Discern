"""E34: calibration (reliability) of the S1 out-of-fold probabilities (hackathon R2 check 4).

Pre-registered in docs/DECISIONS.md D028: 10 quantile bins (E10's ECE convention), pooled and per source,
ECE and Brier. Probabilities hold at the training prevalence only; the plot says so.
"""
import sys

sys.path.insert(0, "src")
import numpy as np
import pandas as pd

from discern.prevalence import brier, ece
from discern.results_io import write_result
from discern.shrinkage import wilson

BINS = 10
oof = pd.read_parquet("results/oof_predictions.parquet").reset_index(drop=True)


def reliability(y, p, label):
    y, p = np.asarray(y, float), np.clip(np.asarray(p, float), 0, 1)
    edges = np.percentile(p, np.linspace(0, 100, BINS + 1))
    edges[0], edges[-1] = 0.0, 1.0
    idx = np.searchsorted(edges[1:-1], p, side="right")
    rows = []
    for b in range(BINS):
        sel = idx == b
        n = int(sel.sum())
        if not n:
            continue
        k = int(y[sel].sum())
        lo, hi = wilson(k, n)
        rows.append({"group": label, "bin": b + 1, "n": n, "n_resistant": k,
                     "mean_predicted": float(p[sel].mean()), "observed_rate": k / n,
                     "obs_ci_low": lo, "obs_ci_high": hi})
    return rows


rows = []
obs: dict = {"n_isolates": len(oof), "bins": BINS}
for label, sel in (("Pooled", np.ones(len(oof), bool)), ("CRyPTIC", (oof.SRC == "CRyPTIC").to_numpy()),
                   ("NICD", (oof.SRC == "NICD").to_numpy())):
    y, p = oof.y.to_numpy()[sel], oof.p.to_numpy()[sel]
    rows += reliability(y, p, label)
    key = label.lower()
    obs[f"{key}_ece"] = ece(y, p, BINS)
    obs[f"{key}_brier"] = brier(y, p)
    obs[f"{key}_mean_predicted"] = float(p.mean())
    obs[f"{key}_observed_rate"] = float(y.mean())
table = pd.DataFrame(rows)
obs["pooled_ece_below_0.03"] = bool(obs["pooled_ece"] < 0.03)

out = write_result(
    "calibration", "e34_calibration", obs, tables={"reliability": table},
    method="Patient-grouped 5-fold out-of-fold calibrated probabilities (results/oof_predictions.parquet), "
           "10 quantile bins, observed resistance rate with Wilson 95% intervals; ECE as in E10.",
    interpretation="Pooled calibration at the training prevalence (7.3%). Per-source rows show that calibration "
                   "does not transfer between a low-prevalence and a resistance-enriched source.",
    caveats="Valid only at the training prevalence; at another prevalence the probability must be corrected "
            "(see E10). NICD is enriched for resistance, so read per-source rows.",
    reproduce="python eval/e34_calibration.py",
    supports="Hackathon R2 check 4 (calibration plot of predicted vs observed resistance).",
)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 2, figsize=(10.4, 5.2), dpi=150)
for ax, lim, zoom in ((axes[0], 1.0, False), (axes[1], 0.06, True)):
    ax.plot([0, lim], [0, lim], color="#888", ls="--", lw=1, label="Perfect calibration")
    for label, colour in (("Pooled", "#1f4e79"), ("CRyPTIC", "#2a9d8f"), ("NICD", "#c0392b")):
        t = table[table.group == label]
        ax.errorbar(t.mean_predicted, t.observed_rate,
                    yerr=[(t.observed_rate - t.obs_ci_low).clip(lower=0), (t.obs_ci_high - t.observed_rate).clip(lower=0)],
                    marker="o", ms=4, lw=1.2, capsize=2, color=colour,
                    label=f"{label} (ECE {obs[label.lower() + '_ece']:.3f})")
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_xlabel("Predicted probability of resistance (mean per bin)")
    ax.grid(alpha=0.2)
    if zoom:
        ax.set_title("Zoom on the low-probability end (0 to 0.06)", fontsize=10)
    else:
        ax.set_title("Calibration, held-out patients (S1)\nvalid at the training prevalence only", fontsize=10)
        ax.set_ylabel("Observed resistance rate (95% interval)")
        ax.legend(fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(out.parent / "reliability.png")
print(table.round(4).to_string())
print({k: v for k, v in obs.items()})
print(out.parent)
