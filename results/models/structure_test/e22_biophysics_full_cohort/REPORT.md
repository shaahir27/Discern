# E22 · Biophysical features on the full cohort (S1 and KM)

> **Approach:** `structure_test` · **Test:** `e22_biophysics_full_cohort` · **DESCRIPTIVE •**

Compares the golden model with and without the biophysical columns. Neither arm is promoted: D013 requires an S1 AUC above the golden value by more than 0.005 and a KM AUC no lower.

## Metrics

| Metric | Value |
|---|---|
| `n_samples` | 11868 |
| `n_resistant` | 866 |
| `auc_baseline` | 0.9085 |
| `auc_biophysics` | 0.9063 |
| `auprc_baseline` | 0.6836 |
| `auprc_biophysics` | 0.6853 |
| `sens_at_spec_0.985_baseline` | 0.6039 |
| `sens_at_spec_0.985_biophysics` | 0.6282 |
| `km_n_isolates` | 792 |
| `km_n_resistant` | 35 |
| `km_auc_baseline` | 0.8682 |
| `km_auc_biophysics` | 0.8721 |

- **km_evaluated:** `True`

## Method
Golden F2 logistic regression (C 0.3, nested Platt) on the 11,868 isolates with the S1 patient-grouped folds, against the same model plus six Rv0678 biophysical columns (Grantham distance, recognition helix, helix breaker, distance to DNA, burial, charge). The KM comparison refits plain logistic regressions on all training isolates. Distance to DNA and burial come from Rv0678_WT.pdb with residue numbers converted to gene numbering.

## Novelty claim
Tests whether structure and substitution features improve on the golden model across the full cohort.

## Caveats / negative results
Research evaluation only. The KM cohort has 35 resistant isolates. The structure is a modelled DNA complex. The recognition-helix range (62 to 68) has an unverified source. These features are not in the production model.

## Reproduce
```bash
python eval/e22_biophysics_full_cohort.py
```

## Provenance
- **Date (UTC):** 2026-12-18T15:09:53.382004+00:00
- **Git commit:** 64283be
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `metrics.csv`
