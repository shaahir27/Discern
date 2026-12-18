# E29 · c-11a MIC shift against wild-type

> **Approach:** `pillar1_posterior` · **Test:** `e29_c11a_modifier` · **DESCRIPTIVE •**

The decision uses the CRyPTIC plate. A modifier term is warranted only if the shift is at least one dilution downward.

## Metrics

| Metric | Value |
|---|---|
| `primary_shift_log2` | -2.4764 |
| `primary_ci_low` | -2.6876 |
| `primary_ci_high` | -2.2664 |
| `primary_n_solo` | 57 |
| `primary_n_comparator` | 188 |

- **c11a_is_modifier:** `True`

## Method
D020 experiment 6 under D022. Censored-normal location of the log2 MIC for solo c-11a isolates against wild-type isolates of sublineage 2.2.1 in the same assay (secondary: all lineage 2), and for loss-of-function carriers with against without c-11a. Patient-clustered bootstrap, 1,000 resamples. A downward shift of one dilution or more makes c-11a a modifier term.

## Novelty claim
Verify v3 section 12 experiment 6

## Caveats / negative results
c-11a occurs only in sublineage 2.2.1, so a lineage-matched comparator matters. Wild-type here means no variant in Rv0678, atpE or pepQ. NICD uses a different assay and is reported separately.

## Reproduce
```bash
python eval/pillar1_experiments.py e29
```

## Provenance
- **Date (UTC):** 2026-12-18T14:02:28.303479+00:00
- **Git commit:** 4942a4f
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `shifts.csv`
