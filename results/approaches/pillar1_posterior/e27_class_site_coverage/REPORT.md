# E27 · Leave-one-site-out class interval coverage

> **Approach:** `pillar1_posterior` · **Test:** `e27_class_site_coverage` · **DESCRIPTIVE •**

Coverage is below 80%, so the engine is descriptive display only.

## Metrics

| Metric | Value |
|---|---|
| `qualifying_cells` | 11 |
| `coverage_primary_tau` | 0.4545 |
| `coverage_pooled_tau_0.5` | 0.3636 |
| `coverage_pooled_tau_0.85` | 0.4545 |
| `coverage_pooled_tau_1.2` | 0.4545 |

- **verdict:** `demote_to_descriptive`

## Method
D020 experiment 4 under D021 and D022. For each mechanism class and held-out site with at least 20 carriers, a class-by-site logit random-effects model fitted on the other sites predicts the carrier resistant count; the observed count is checked against the central 90% predictive interval. Primary tau is 0.85.

## Novelty claim
Verify v3 section 12 experiment 4

## Caveats / negative results
Site 10 pools CRyPTIC South Africa with NICD, so its cells mix two assays. Cells are not independent: several classes share a site and a lab. The predictive interval ignores lineage structure.

## Reproduce
```bash
python eval/pillar1_experiments.py e27
```

## Provenance
- **Date (UTC):** 2026-12-18T14:03:59.108584+00:00
- **Git commit:** 03f7834
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `coverage_summary.csv`
- `cells.csv`
