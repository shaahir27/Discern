# Veto Policy

> **Approach:** `verify_v3_fixes` · **Test:** `veto_policy` · **DESCRIPTIVE •**

## Metrics

| Metric | Value |
|---|---|
| `s1_sens_firm_reduction` | 0.0000 |
| `km_call_changes` | 0 |
| `annotation_eligibility_changes` | 14 |

- **promoted:** `True`

## Method
Verify saved S1 calls with the frozen fold catalogues. Compare each candidate with the historical E16 policy and with the per-variant live policy. Apply D011 on S1 and KM.

## Caveats / negative results
B7 has no numeric-length cases in these source inputs. Unverified or unphased modifier indels remain ineligible. KM has limited positives and undocumented assay information.

## Reproduce
```bash
python eval/verify_v3_audits.py veto_policy --results-dir results --scratch scratch/verify-v3-audits
```

## Provenance
- **Date (UTC):** 2026-12-18T12:31:49.400021+00:00
- **Git commit:** 5e3432e
- **Data manifest:** `40a4ac904529…`
- **Versions:** scikit-learn 1.9.1 · pandas 3.1.1 · numpy 2.5.5 · scipy 1.18.1 · catomatic 0.2.3 · piezo 0.9.2 · pyarrow 26.0.1

## Files
- `results.json` (source of truth)
- `cohort_metrics.csv`
- `transitions.csv`
