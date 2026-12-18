# Queue

> **Approach:** `verify_v3_fixes` · **Test:** `queue` · **DESCRIPTIVE •**

## Metrics

| Metric | Value |
|---|---|
| `referred` | 661 |
| `zero_budget_proxy_resolution` | 127 |

## Method
Retrospective label reveal at equal numbers of unique tests. Remove already proxy-resolved cases from the lab queue and keep evidence distinct per variant.

## Caveats / negative results
This is a retrospective unlock proxy on a fixed archive. Live ranking remains probability-based.

## Reproduce
```bash
python eval/verify_v3_audits.py queue --results-dir results --scratch scratch/verify-v3-audits
```

## Provenance
- **Date (UTC):** 2026-12-18T12:29:33.621642+00:00
- **Git commit:** 5e3432e
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `equal_test_budget.csv`
