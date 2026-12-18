# E24 · Distinct Isolate Coverage

> **Approach:** `panel_audit` · **Test:** `e24_distinct_isolate_coverage` · **DESCRIPTIVE •**

## Metrics

| Metric | Value |
|---|---|
| `total_resistant` | 866 |
| `known_locus_resistant` | 729 |
| `invisible_resistant_no_core_variant` | 137 |

## Method
Count each phenotypically resistant isolate once if any eligible core locus is covered. Use the frozen scoring floor across panels for this cohort comparison.

## Caveats / negative results
Nominal locus coverage is distinct from measured sequencing callability and sensitivity.

## Reproduce
```bash
python eval/panel_audit.py --results-dir results
```

## Provenance
- **Date (UTC):** 2026-12-18T12:16:51.081248+00:00
- **Git commit:** 5e3432e
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `panel_summary.csv`
