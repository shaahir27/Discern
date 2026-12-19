"""Synthetic two-source genotype/phenotype generator with a known truth (docs/DECISIONS.md D031, experiment E39).

This is a TEST BED for the pipeline, not a model of tuberculosis. It answers two questions about method behaviour:
does the pipeline recover a known answer, and does a source-confounded training table distort a neutral variant the
way the real data seem to. It says nothing about the real data beyond that.

Eight variant classes, one class per isolate. The unselected source follows the class frequencies and resistance
probabilities below (rounded from the CRyPTIC training rows). The enriched source has its own class frequencies
(exposed, referred patients carry more variants) and its resistance probability is shifted on the logit scale by
ln(KAPPA), the pure outcome-dependent-sampling shift. `confounded=False` gives the enriched source the unselected
class frequencies, so the two sources then differ by the intercept only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CLASSES = ("none", "rv_truncating", "rv_missense", "pepq_missense", "neutral_c11a_like",
           "other_promoter", "atpE", "pepq_truncating")
NEUTRAL = CLASSES.index("neutral_c11a_like")
P_UNSEL = np.array([0.0024, 0.173, 0.106, 0.002, 0.004, 0.01, 0.10, 0.33])
F_UNSEL = np.array([0.9396, 0.019, 0.015, 0.0165, 0.0053, 0.002, 0.0018, 0.0008])
F_ENRICHED = np.array([0.38, 0.34, 0.17, 0.03, 0.04, 0.01, 0.02, 0.01])
KAPPA = 139.0

assert abs(F_UNSEL.sum() - 1) < 1e-9 and abs(F_ENRICHED.sum() - 1) < 1e-9


def _expit(z):
    return 1.0 / (1.0 + np.exp(-z))


def _logit(p):
    return np.log(p / (1 - p))


def resistance_probability(enriched: bool) -> np.ndarray:
    """True P(resistant | class) inside one source."""
    return _expit(_logit(P_UNSEL) + (np.log(KAPPA) if enriched else 0.0))


def class_frequency(enriched: bool, confounded: bool) -> np.ndarray:
    return F_ENRICHED if (enriched and confounded) else F_UNSEL


def simulate(rng: np.random.Generator, n_unselected: int = 10704, n_enriched: int = 1164,
             confounded: bool = True) -> pd.DataFrame:
    parts = []
    for enriched, n in ((False, n_unselected), (True, n_enriched)):
        if n <= 0:
            continue
        k = rng.choice(len(CLASSES), size=n, p=class_frequency(enriched, confounded))
        y = (rng.random(n) < resistance_probability(enriched)[k]).astype(int)
        parts.append(pd.DataFrame({"cls": k, "enriched": int(enriched), "y": y}))
    df = pd.concat(parts, ignore_index=True)
    return df.sample(frac=1.0, random_state=int(rng.integers(0, 2**31 - 1))).reset_index(drop=True)


def features(df: pd.DataFrame) -> np.ndarray:
    """One 0/1 column per variant class except 'none'."""
    return np.eye(len(CLASSES))[df.cls.to_numpy()][:, 1:]


def truth(enriched: bool, confounded: bool = True) -> dict:
    """Exact Bayes-optimal AUC and Youden J inside one source, from the class probabilities."""
    f, p = class_frequency(enriched, confounded), resistance_probability(enriched)
    r_mass, s_mass = f * p, f * (1 - p)
    nR, nS = r_mass.sum(), s_mass.sum()
    auc = 0.0
    for a in range(len(f)):
        for b in range(len(f)):
            w = r_mass[a] * s_mass[b] / (nR * nS)
            auc += w * (1.0 if p[a] > p[b] else 0.5 if p[a] == p[b] else 0.0)
    flagged = p > nR  # likelihood ratio above 1 <=> P(R | class) above the source prevalence
    j = r_mass[flagged].sum() / nR - s_mass[flagged].sum() / nS
    return {"prevalence": float(nR), "bayes_auc": float(auc), "bayes_J": float(j),
            "flagged_classes": [CLASSES[i] for i in np.where(flagged)[0]]}
