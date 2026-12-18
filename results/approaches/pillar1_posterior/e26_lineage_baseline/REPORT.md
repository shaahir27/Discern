# E26 · Wild-type MIC baseline by lineage

> **Approach:** `pillar1_posterior` · **Test:** `e26_lineage_baseline` · **DESCRIPTIVE •**

A lineage term is kept only where the shift is at least 0.5 dilution and its interval excludes zero.

## Metrics

| Metric | Value |
|---|---|
| `n_lineage1` | 517 |
| `n_lineage2` | 3615 |
| `n_lineage3` | 682 |
| `n_lineage4` | 4834 |

- **include_term_lineage1:** `True`
- **include_term_lineage3:** `False`

## Method
D020 experiment 3. CRyPTIC wild-type isolates (no retained core variant) with a plate MIC; lineage from CRyPTIC v3.4.0; mixed lineages dropped; lineages need at least 30 isolates. Censored-normal location per lineage and the difference from lineage 4, with 1,000 patient-clustered bootstrap resamples. A Student-t (4 df) fit is shown as a sensitivity check.

## Novelty claim
Verify v3 section 12 experiment 3

## Caveats / negative results
Wild-type here means no variant in Rv0678, atpE or pepQ, so a resistant mechanism outside those genes would sit in this group. CRyPTIC contamination is about 0.2%. Plate floors hide the lowest MICs, which the censored fit handles but cannot recover.

## Reproduce
```bash
python eval/pillar1_experiments.py e26
```

## Provenance
- **Date (UTC):** 2026-12-18T14:00:54.927507+00:00
- **Git commit:** 4942a4f
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `lineage_shifts.csv`
