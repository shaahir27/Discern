# E34 · Calibration (reliability) of out-of-fold probabilities

> **Approach:** `calibration` · **Test:** `e34_calibration` · **DESCRIPTIVE •**

Pooled calibration at the training prevalence (7.3%). Per-source rows show that calibration does not transfer between a low-prevalence and a resistance-enriched source.

## Metrics

| Metric | Value |
|---|---|
| `n_isolates` | 11868 |
| `bins` | 10 |
| `pooled_ece` | 0.0075 |
| `pooled_brier` | 0.0338 |
| `pooled_mean_predicted` | 0.0728 |
| `pooled_observed_rate` | 0.0730 |
| `cryptic_ece` | 0.0295 |
| `cryptic_brier` | 0.0149 |
| `cryptic_mean_predicted` | 0.0373 |
| `cryptic_observed_rate` | 0.0078 |
| `nicd_ece` | 0.2733 |
| `nicd_brier` | 0.2077 |
| `nicd_mean_predicted` | 0.3994 |
| `nicd_observed_rate` | 0.6727 |

- **pooled_ece_below_0.03:** `True`

## Method
Patient-grouped 5-fold out-of-fold calibrated probabilities (results/oof_predictions.parquet), 10 quantile bins, observed resistance rate with Wilson 95% intervals; ECE as in E10.

## Novelty claim
Hackathon R2 check 4 (calibration plot of predicted vs observed resistance).

## Caveats / negative results
Valid only at the training prevalence; at another prevalence the probability must be corrected (see E10). NICD is enriched for resistance, so read per-source rows.

## Reproduce
```bash
python eval/e34_calibration.py
```

## Provenance
- **Date (UTC):** 2026-12-19T04:01:41.835629+00:00
- **Git commit:** 1a9e144
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `reliability.csv`
