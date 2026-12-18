# E30 · Source-stratified against pooled class ratios

> **Approach:** `pillar1_posterior` · **Test:** `e30_stratified_vs_pooled` · **DESCRIPTIVE •**

Pooling is compared with stratification directly. The oracle variant uses held-out labels, so it bounds the benefit of a prevalence offset and is not a deployable estimate.

## Metrics

| Metric | Value |
|---|---|
| `coverage_pooled` | 0.4545 |
| `coverage_oracle_prevalence` | 0.9091 |
| `oracle_gain` | 0.4545 |
| `classes_with_pooled_vs_stratified_gap` | 2 |
| `variants_flagged_lowers_resistance` | 1 |
| `variants_with_source_conflict` | 1 |

- **improves:** `True`

## Method
D020 experiment 12. Class and variant likelihood ratios pooled over sources against Mantel-Haenszel ratios stratified by source, and experiment 4 coverage with and without the held-out site's own prevalence as a logit offset.

## Novelty claim
Verify v3 section 12 experiment 12 and defect N9

## Caveats / negative results
The oracle prevalence includes the held-out cell's own outcomes. Two sources give one degree of freedom for source heterogeneity.

## Reproduce
```bash
python eval/pillar1_experiments.py e30
```

## Provenance
- **Date (UTC):** 2026-12-18T14:03:59.510965+00:00
- **Git commit:** 03f7834
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `class_ratios.csv`
- `variant_ratios.csv`
- `coverage_by_model.csv`
