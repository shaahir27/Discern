# Intake

> **Approach:** `verify_v3_fixes` · **Test:** `intake` · **DESCRIPTIVE •**

## Metrics

| Metric | Value |
|---|---|
| `raw_rows` | 95076 |
| `in_cohort` | 25554 |
| `numeric_indels` | 0 |
| `exclusion_changed` | 0 |

## Method
One outcome per raw input row. Compare the original synonym check to the corrected parser.

## Caveats / negative results
Source is assigned from the selected phenotype cohort. Rows outside it have no cohort source.

## Reproduce
```bash
python eval/verify_v3_audits.py intake --results-dir results --scratch scratch/verify-v3-audits
```

## Provenance
- **Date (UTC):** 2026-12-18T12:22:46.236508+00:00
- **Git commit:** 5e3432e
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `row_accounting.csv`
