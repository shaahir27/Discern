# Statistics

> **Approach:** `verify_v3_fixes` · **Test:** `statistics` · **DESCRIPTIVE •**

## Metrics

| Metric | Value |
|---|---|
| `band_n` | 114 |
| `band_resistant` | 13 |
| `band_npv` | 0.8860 |
| `raw_mae` | 0.0068 |
| `anchored_mae` | 0.0061 |
| `raw_rmse` | 0.0134 |
| `anchored_rmse` | 0.0115 |

## Method
Audit fold-specific threshold inversion. Compare both prevalence methods at the same sites using saved patient-grouped OOF scores and a common reference prior.

## Caveats / negative results
Patients were held out within S1. Whole sites were not withheld during S1 training. Bootstrap intervals measure sampling variability under label-shift assumptions.

## Reproduce
```bash
python eval/verify_v3_audits.py statistics --results-dir results --scratch scratch/verify-v3-audits
```

## Provenance
- **Date (UTC):** 2026-12-18T12:22:41.148354+00:00
- **Git commit:** 5e3432e
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `site_prevalence.csv`
