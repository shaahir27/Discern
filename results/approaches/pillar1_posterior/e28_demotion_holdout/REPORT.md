# E28 · Held-out test of the pepQ and atpE demotions

> **Approach:** `pillar1_posterior` · **Test:** `e28_demotion_holdout` · **DESCRIPTIVE •**

pepQ_missense: pass; atpE_other: inconclusive

## Metrics

| Metric | Value |
|---|---|
| `pepQ_missense_heldout_patients` | 178 |
| `pepQ_missense_heldout_resistant_patients` | 1 |
| `pepQ_missense_upper95` | 0.0264 |
| `atpE_other_heldout_patients` | 0 |
| `atpE_other_heldout_resistant_patients` | 0 |

- **pepQ_missense_verdict:** `pass`
- **pepQ_missense_heldout_CRyPTIC_resistant:** `0/176`
- **pepQ_missense_heldout_NICD_resistant:** `1/7`
- **atpE_other_upper95:** `None`
- **atpE_other_verdict:** `inconclusive`
- **atpE_other_heldout_CRyPTIC_resistant:** `0/2`

## Method
D020 experiment 5 as corrected by D023. Carriers have the class as their only retained class. For each held-out site the class is demoted when the Clopper-Pearson upper 95% bound of the resistant rate in the other sites is at most 5%. Held-out carriers of demoted classes are pooled by patient and bounded the same way. Leaving one source out is reported beside it.

## Novelty claim
Verify v3 section 12 experiment 5

## Caveats / negative results
The demotion was identified after viewing the data. Pooled bounds count patients, not isolates. A verdict of inconclusive means too few held-out carriers to show a 5% bound even with no resistant isolate.

## Reproduce
```bash
python eval/pillar1_experiments.py e28
```

## Provenance
- **Date (UTC):** 2026-12-18T14:01:06.815263+00:00
- **Git commit:** 4942a4f
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `holdout_cells.csv`
