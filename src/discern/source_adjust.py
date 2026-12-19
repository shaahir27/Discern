"""Source-adjusted model (M1) and balanced Youden point (T1). Candidates registered in docs/DECISIONS.md D031.

Why. The training table mixes an unselected source (CRyPTIC, 0.8% resistant) with a resistance-enriched one (NICD,
67% resistant). The enriched source differs from the unselected one mainly by an intercept (outcome-dependent
sampling keeps odds ratios), but it also carries different variant frequencies. A model without a source term
therefore lends the enriched source's high base rate to the variants that are common there. A neutral variant such
as Rv0678 c-11a then looks mildly enriched in the pooled data while sitting at or below baseline inside every source.

M1 adds one column, `is_NICD` (the enriched-source indicator), and scores at the unselected reference level (0).
T1 picks the binary threshold from the mean of the within-source Youden indices, so the enriched source's resistant
isolates and the unselected source's susceptible isolates are never compared with each other.

Live use is a switch, off by default (`enhanced.source_adjusted_model`, D033): D013 is not met, so the golden model,
thresholds and calls stay the default. The functions below the E40 helpers build and apply the optional artefact.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from .model import fit_nested, logit, score, thresholds

SOURCE_COLUMN = "is_NICD"
CELLS = ("B0", "B1", "M1T0", "M1T1")
CELL_LABELS = {
    "B0": "Current model, pooled Youden point",
    "B1": "Current model, balanced Youden point (T1)",
    "M1T0": "Source-adjusted model (M1), pooled Youden point",
    "M1T1": "Source-adjusted model (M1), balanced Youden point (T1)",
}


def add_source_column(X: np.ndarray, enriched: np.ndarray) -> np.ndarray:
    """Append the enriched-source indicator as the LAST column."""
    return np.hstack([np.asarray(X, float), np.asarray(enriched, float).reshape(-1, 1)])


def at_reference(Xs: np.ndarray) -> np.ndarray:
    """Return a copy with the source indicator set to 0 (the unselected reference level)."""
    out = np.array(Xs, float, copy=True)
    out[:, -1] = 0.0
    return out


def fit_nested_source(Xs, y, groups, C=0.3, max_iter=4000):
    """Same procedure as model.fit_nested, with the source column in X (last column).

    Returns final, platt, poof_own (each row scored at its own source) and poof_ref (scored at the reference
    level, one common scale for both sources). The calibrator is fitted on the own-source scores.
    """
    n_groups = len(np.unique(groups))
    X0 = at_reference(Xs)
    oof_own = np.zeros(len(y))
    oof_ref = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=min(5, n_groups)).split(Xs, y, groups):
        lr = LogisticRegression(C=C, penalty="l2", max_iter=max_iter).fit(Xs[tr], y[tr])
        oof_own[te] = lr.predict_proba(Xs[te])[:, 1]
        oof_ref[te] = lr.predict_proba(X0[te])[:, 1]
    platt = LogisticRegression(C=1e6).fit(logit(oof_own).reshape(-1, 1), y)

    def cal(raw):
        return platt.predict_proba(logit(raw).reshape(-1, 1))[:, 1]

    final = LogisticRegression(C=C, penalty="l2", max_iter=max_iter).fit(Xs, y)
    return final, platt, cal(oof_own), cal(oof_ref)


def balanced_youden(scores, y, source) -> float:
    """Threshold maximising the mean over sources of (sensitivity + specificity - 1), each source on its own.

    Candidates are the unique values of round(score, 4); ties go to the smaller threshold, as in model.thresholds.
    A source with no resistant or no susceptible rows contributes nothing (it is skipped, not counted as 0).
    """
    scores, y, source = np.asarray(scores, float), np.asarray(y), np.asarray(source)
    groups = []
    for s in np.unique(source):
        sel = source == s
        nR, nS = int((y[sel] == 1).sum()), int((y[sel] == 0).sum())
        if nR and nS:
            groups.append((scores[sel], y[sel] == 1, nR, nS))
    if not groups:
        return float(thresholds(scores, y)["t_bin"])
    best, tb = -9.0, 0.5
    for t in np.unique(np.round(scores, 4)):
        j = 0.0
        for sc, pos, nR, nS in groups:
            flag = sc >= t
            j += (flag & pos).sum() / nR + ((~flag) & ~pos).sum() / nS - 1.0
        j /= len(groups)
        if j > best:
            best, tb = j, float(t)
    return tb


def run_fold(Xtr, ytr, gtr, etr, Xte, ete, C=0.3, max_iter=4000) -> dict:
    """Fit the four cells on one training fold and score the held-out rows.

    Xtr, Xte are the ordinary feature matrices (no source column). etr, ete are 0/1 enriched-source indicators.
    Everything that is learned (coefficients, calibrator, thresholds) uses the training rows only.
    """
    final, platt, poof = fit_nested(Xtr, ytr, gtr, C, max_iter)
    th = thresholds(poof, ytr)
    t_b0 = th["t_bin"]
    t_b1 = balanced_youden(poof, ytr, etr)
    _, p_base = score(final, platt, Xte)

    Xs_tr, Xs_te = add_source_column(Xtr, etr), add_source_column(Xte, ete)
    fin2, platt2, _poof_own, poof_ref = fit_nested_source(Xs_tr, ytr, gtr, C, max_iter)
    t_m0 = thresholds(poof_ref, ytr)["t_bin"]
    t_m1 = balanced_youden(poof_ref, ytr, etr)
    _, p_own = score(fin2, platt2, Xs_te)
    _, p_ref = score(fin2, platt2, at_reference(Xs_te))
    return {
        "p_base": p_base, "p_m_own": p_own, "p_m_ref": p_ref,
        "t": {"B0": t_b0, "B1": t_b1, "M1T0": t_m0, "M1T1": t_m1},
        "coef_source": float(fin2.coef_[0, -1]),
    }


CELL_SCORE = {"B0": "p_base", "B1": "p_base", "M1T0": "p_m_ref", "M1T1": "p_m_ref"}


def evaluate_cells(y, enriched, scores: dict, thresholds_by_cell: dict) -> list[dict]:
    """Within-source metrics for every cell. `scores` maps p_base / p_m_ref to per-row arrays; `thresholds_by_cell`
    maps each cell to a per-row array of the threshold its fold used. Each source is judged on its own rows only."""
    from sklearn.metrics import average_precision_score, roc_auc_score

    y, enriched = np.asarray(y), np.asarray(enriched)
    rows = []
    for cell in CELLS:
        p = np.asarray(scores[CELL_SCORE[cell]], float)
        flag = p >= np.asarray(thresholds_by_cell[cell], float)
        for name, sel in (("unselected", enriched == 0), ("enriched", enriched == 1)):
            ys, ps, fs = y[sel], p[sel], flag[sel]
            nR, nS = int((ys == 1).sum()), int((ys == 0).sum())
            sens = float((fs & (ys == 1)).sum() / nR) if nR else float("nan")
            spec = float(((~fs) & (ys == 0)).sum() / nS) if nS else float("nan")
            rows.append({
                "cell": cell, "source": name, "n": int(sel.sum()), "n_resistant": nR,
                "auc": float(roc_auc_score(ys, ps)) if nR and nS else float("nan"),
                "auprc": float(average_precision_score(ys, ps)) if nR else float("nan"),
                "flag_sens": sens, "flag_spec": spec, "J": sens + spec - 1.0,
                "flag_rate": float(fs.mean()),
            })
    return rows


# ---------------------------------------------------------------------------------------------- live option (D033)
def reference_prevalence(y, enriched) -> float:
    """Resistant fraction of the unselected source (is_NICD == 0): the prevalence the reference-level score refers to."""
    y, enriched = np.asarray(y), np.asarray(enriched)
    return float(y[enriched == 0].mean())


def thresholds_at_prevalence(poof, y, pi_target, npv=0.985, ppv=0.80, min_n=20) -> dict:
    """`lo` and `hi` by the section 9 rules, with weighted NPV and PPV at a target prevalence (section 10).

    Resistant rows weigh pi_target / pi_pooled and susceptible rows (1 - pi_target) / (1 - pi_pooled), where pi_pooled is
    the resistant fraction of the rows given. At least `min_n` UNWEIGHTED rows must qualify. If no value qualifies, the
    section 9 convention applies (lo = -1, hi = 2: that warning cannot fire). hi >= lo + 1e-6.
    """
    poof, y = np.asarray(poof, float), np.asarray(y)
    pooled = float(y.mean())
    w = np.where(y == 1, pi_target / pooled, (1 - pi_target) / (1 - pooled))
    cands = np.unique(np.round(poof, 4))
    lo = None
    for t in cands[::-1]:
        sel = poof <= t
        if sel.sum() >= min_n and (w[sel] * (y[sel] == 0)).sum() / w[sel].sum() >= npv:
            lo = t
            break
    hi = None
    for t in cands:
        sel = poof >= t
        if sel.sum() >= min_n and (w[sel] * (y[sel] == 1)).sum() / w[sel].sum() >= ppv:
            hi = t
            break
    lo = -1.0 if lo is None else float(lo)
    hi = 2.0 if hi is None else float(hi)
    return {"lo": lo, "hi": max(hi, lo + 1e-6)}


def score_reference(final, platt, X):
    """Raw and calibrated probability at the reference level for ordinary features X (source column added as 0)."""
    from .model import score

    return score(final, platt, add_source_column(X, np.zeros(len(X))))
