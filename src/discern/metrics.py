"""Ternary R/S/U metrics shared across experiments."""
from __future__ import annotations

import numpy as np


def ternary_metrics(y, c) -> dict:
    y = np.asarray(y)
    c = np.asarray(c)
    firm = c != "U"
    R = c == "R"
    S = c == "S"
    nR = max((y == 1).sum(), 1)
    nS = max((y == 0).sum(), 1)
    nRfirm = max(((y == 1) & firm).sum(), 1)
    nSfirm = max(((y == 0) & firm).sum(), 1)
    return {
        "firm": float(firm.mean()),
        "sens_firm": float((R & (y == 1)).sum() / nRfirm),
        "spec_firm": float((S & (y == 0)).sum() / nSfirm),
        "sens_U_as_S": float((R & (y == 1)).sum() / nR),
        "spec_U_as_S": float(((~R) & (y == 0)).sum() / nS),
        "sens_U_as_R": float(((R | (c == "U")) & (y == 1)).sum() / nR),
        "spec_U_as_R": float((S & (y == 0)).sum() / nS),
        "n_U": int((c == "U").sum()),
        "n_U_resistant": int(((c == "U") & (y == 1)).sum()),
    }


def agreement_with_reference(who, ours_r, ours_s, label: str) -> dict:
    """Agreement of one Discern output with a reference catalogue call (R/S/U per isolate).

    ours_r / ours_s are boolean arrays (Discern called R / called S). Anything else is a deferral and counts as a
    disagreement. Reference U isolates carry no label and are excluded (their number is reported).
    """
    from .shrinkage import wilson

    who = np.asarray(who)
    nR, nS = int((who == "R").sum()), int((who == "S").sum())
    hit_r = int((ours_r & (who == "R")).sum())
    hit_s = int((ours_s & (who == "S")).sum())
    ours_firm = ours_r | ours_s
    n_r_firm = int(((who == "R") & ours_firm).sum())
    n_s_firm = int(((who == "S") & ours_firm).sum())
    lo_r, hi_r = wilson(hit_r, nR)
    lo_s, hi_s = wilson(hit_s, nS)
    return {
        "group": label, "n_who_R": nR, "n_who_S": nS, "n_who_U_excluded": int((who == "U").sum()),
        "sens": hit_r / nR if nR else float("nan"), "sens_lo": lo_r, "sens_hi": hi_r,
        "spec": hit_s / nS if nS else float("nan"), "spec_lo": lo_s, "spec_hi": hi_s,
        "sens_firm_only": hit_r / n_r_firm if n_r_firm else float("nan"),
        "spec_firm_only": hit_s / n_s_firm if n_s_firm else float("nan"),
        "n_ours_U_among_who_R": int(((who == "R") & ~ours_firm).sum()),
        "n_ours_U_among_who_S": int(((who == "S") & ~ours_firm).sum()),
    }

