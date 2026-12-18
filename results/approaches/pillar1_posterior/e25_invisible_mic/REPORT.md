# E25 · MIC of genotype-invisible resistant isolates

> **Approach:** `pillar1_posterior` · **Test:** `e25_invisible_mic` · **DESCRIPTIVE •**

Noise explanation not supported under the registered condition. Failed: CRyPTIC: 26 isolates with an MIC, borderline share 0.35; NICD: 29 isolates with an MIC, borderline share 0.48

## Metrics

| Metric | Value |
|---|---|
| `CRyPTIC_invisible_resistant_with_mic` | 26 |
| `CRyPTIC_invisible_borderline_share` | 0.3462 |
| `NICD_invisible_resistant_with_mic` | 29 |
| `NICD_invisible_borderline_share` | 0.4828 |

- **noise_explanation_supported:** `False`

## Method
D020 experiment 1. Resistant isolates with no retained core variant (0.10 floor) are compared by MIC band with resistant isolates that carry a variant and with wild-type susceptible isolates, per source.

## Novelty claim
Verify v3 section 12 experiment 1

## Caveats / negative results
NICD reports an MIC for 612 of 1,164 isolates, so its invisible group may be too small to decide. Resistant here means MIC above the assay cutoff, so every invisible isolate is at least one dilution above it.

## Reproduce
```bash
python eval/pillar1_experiments.py e25
```

## Provenance
- **Date (UTC):** 2026-12-18T13:58:24.751287+00:00
- **Git commit:** 4942a4f
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `band_counts.csv`
- `readings.csv`
