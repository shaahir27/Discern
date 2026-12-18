# Discern Verify v3 bug-fix plan

> Research use only. Draft for implementation and preregistration. Reviewed against `main` at `5e3432e`.

Merge the bug-fix phase into `main` before opening the Pillar 1 branch. Complete the regression tests, audit reports, API and UI wiring, and documentation for the fixes in this phase. Evaluate changes to live calls individually and together. Establish the golden comparison before changing any shared parser or decision rule.

The [Verify v3 master specification](../Discern%20Verify%20v3%20%E2%80%94%20Master%20Specification.pdf), §§7–8 and §12, defines the defects and experiments. The PDF is local and Git-ignored. [AGENTS.md](../AGENTS.md) governs baseline reproduction. [D011 and D013](DECISIONS.md) govern catalogue policy and model promotion respectively.

## Scope and order

| Order | Work | Exit evidence |
| --- | --- | --- |
| 0 | Pin the baseline, preregister comparisons, and add row accounting | Existing behavior captured, source artifacts hashed, B7 baseline audit recorded |
| 1 | B7, B5, B1, B12 — variant intake and evidence display | Row counts reconcile, equivalent inputs agree, invalid or ambiguous inputs have explicit outcomes |
| 2 | B3, B8, B4, B2, N1 veto bypass, B14 — catalogue safeguards | Each policy change has a call-drift report, independent resistant calls survive, live metrics match the released policy |
| 3 | B6, B9, B10, B11 — metadata, panel interpretation, and coverage reporting | Inputs preserve context, API and upload agree, panel figures come from cohort-derived counts |
| 4 | N3, N4, N6 — threshold reporting, prevalence estimation, and queue evaluation | Band risk reported, estimator assessed against its fallback, queue comparison uses equal lab-test budgets |
| 5 | Merge the completed phase after regression and offline verification | Signed-off change summary, passing gates, and reproducible outputs |

N1 feature definitions, N2 shrinkage, N5 allele-fraction and interaction experiments, N7 Student-t integration, N9 transport likelihoods, and N10 assay anchoring belong to Pillar 1. N8 audit variance belongs to Pillar 2. Their current constraints belong in the handoff. The bug-fix phase includes the N1 **live veto-bypass correction** because that decision already exists. New feature columns and score changes go through the Pillar 1 experiments.

## 0. Baseline and preregistration

1. Start the implementation branch, proposed name `verify-v3/bug-fixes`, from the current `main` after incorporating the plan. Use the repository's Python 3.12 environment. Record the commit, dependency versions, local data manifest hash, and the actual input and artifact paths. Use the current results registry to enumerate the acceptance files.
2. Run the existing acceptance verifier and pytest. Pin hashes for the golden acceptance records, saved OOF predictions, replay fixtures, and frozen catalogue and LR artifacts. Compare file bytes where the PDF requires byte identity. When reproducing a generated report, document timestamp, version, and commit fields separately and compare the underlying predictions and metrics as well. Preserve the published snapshots.
3. Capture saved replay calls and probabilities, live responses under the default policy, and live responses with the modifier disabled. Include catalogue errors, empty input, unsupported assay input, panel warnings, unresolved queue entries, and evidence with promoter coordinates. Record call and score comparisons separately from presentation changes.
4. In [DECISIONS.md](DECISIONS.md), preregister the data membership, sources, grouped splits, metrics, denominators, before/after policies, and fallback for each experiment. Explicitly resolve the PDF's two requirements. Golden and replay calls retain their recorded values. A live call change requires attribution to a specific fix and a policy review. A change outside the registered matrix blocks the merge.
5. Establish isolated output paths before running historical scripts. [E16](../eval/e16_mechanism.py) writes both tracked reports and the annotation CSV that live startup reads. [E24](../eval/panel_audit.py) also writes checked-in results directly. Use a scratch output root or separate evaluation worktree, including its cache. Keep legacy replay and acceptance files out of write paths. Publish new reports under distinct result IDs and let the registry generate their report and index entries.

**Baseline gate.** The verifier checks saved values. A fresh reconstruction checks that the implementation still produces the same predictions on the same split. Record both kinds of evidence where relevant. If baseline acceptance fails, follow AGENTS.md and record the exact diff in `results/ACCEPTANCE_FAILURES.md` before proceeding.

## 1. Variant intake and evidence

### B7 — Reconcile rows before fixing classification

- Trace raw mutation rows in [prep.py](../src/discern/prep.py) and live rows in [importers.py](../src/discern/importers.py), [quality.py](../src/discern/quality.py), and the shared upload handler. Count each input row once as retained, deliberately filtered with a reason, or rejected with a reason. Account separately for duplicate collapsing. A normalized row still represents its original input row. Count distinct records as another metric where relevant.
- First run accounting with the original classifier. Compare raw input and baseline output by source, gene, and notation class. Include rows excluded by cohort membership and rows that reach each eligibility filter. Keep public reports aggregate and request text out of logs. The earlier read-only check reproduced the parser defect with a synthetic token but found no numeric-length indels in the processed cohort. The raw-row audit, required by §12 experiment 2, is still due.
- Fix [grammar.py](../src/discern/grammar.py) so recognized indels reach the indel branch. Explicitly agree which no-change spellings the validator accepts. Keep synonymous calls and null calls distinct. Run the B7 comparison against the pinned E16 inputs before applying other policy fixes.
- **Tests and outputs.** Numeric-length insertion and deletion, repeated first and last characters, ordinary no-change substitution, explicit no-change notation if accepted, null, malformed token, out-of-scope gene, and duplicate rows. Exercise both prepared data and the real import path. Publish the before/after row reconciliation, class counts, and call drift, including a zero-drift result if observed.

### B5 and B1 — Preserve the reported change and match equivalent spellings

- Fix HGVS range handling at the vendor import boundary. Preserve the full reported span. Reject reversed or impossible ranges, and return a field-level error for protein-only frameshift shorthand that cannot identify the underlying nucleotide change. Use reference sequence resolution only where the reference and coordinates are verified. Preserve a supported length-only form when the exact bases are unavailable and the representation is unambiguous. An unresolved input stays unknown in later decision checks.
- Wire the existing [IndelIndex](../src/discern/indel_canon.py) into one shared normalization path for eligible coding indels. Validate coordinates and stated reference bases before lookup. Define deterministic treatment of equivalent catalogue names. If multiple curated names imply conflicting calls, surface ambiguity and retain the original observation for traceability. Use the same canonical identity for the catalogue, features, evidence lookup, and live reason codes. Verify the lookup can be built from artifact inputs packaged with the app.
- **Tests and outputs.** Existing canonical spelling, equivalent spelling from a vendor import, numeric length versus known sequence, unrecognized and ambiguous changes, reference mismatch, empty profile, and repeated normalization. Include an end-to-end API and web test showing that equivalent accepted inputs produce the same live output. Check duplicate aliases for the same sample and ensure scoring counts them according to existing duplicate policy. Give B1 and B5 their own drift entries if they alter call or feature inputs.

### B12 — Keep signed coordinates in evidence

Use the same signed-position convention on live cards, replay cards, and domain tracks where they share the fallback. Test an upstream coordinate, an ordinary coding position, and a token without a position. Pin replay calls and probabilities while verifying the presentation field independently. [Live evidence](../src/discern/decision.py) · [Replay evidence](../src/discern/research.py) · [Domain tracks](../src/discern/domains.py)

## 2. Live catalogue safeguards

Start B3 design first because a broad veto can defer a genuinely resistant result. Run B3, B7, and B8 independently against the pinned baseline before evaluating their combined result. Freeze the order of combined changes in the audit. [Mechanism rules](../src/discern/mechanism.py) · [Predictor](../src/discern/decision.py) · [Historical evaluation](../eval/e16_mechanism.py)

| ID | Change | Regression requirement |
| --- | --- | --- |
| B3 | Require valid coding evidence for modifier eligibility and account for net frame where the records support a combined interpretation. Treat uncertain position, phase, or sequence information as insufficient for an automatic downgrade. Narrow formal eligibility as specified in §8. | In-frame, upstream, ambiguous, unsupported, and sequencing-artifact records cannot trigger a downgrade by themselves. A qualifying downgrade is `R → U` for the qualifying driver. Independent resistant calls remain resistant. |
| B8 | Fix the case mismatch in the repeated-base quality check. Rebuild candidate annotations using the corrected check and version the artifact paired with the audit. | Uppercase and lowercase reference representations produce the same evidence. Matched synthetic repeat and non-repeat examples verify the quality check. Compare the changed annotations and calls with E16 before promoting the new artifact. |
| B4 | Apply the existing truncation classifier to unlisted input when reference and notation are sufficient. Keep evidence annotations available even if the input cannot justify a policy action. | An unlisted input can gain a reproducible annotation. It cannot acquire a new resistant grade from the annotation. Ambiguous annotations leave the independent catalogue and referral rules intact. |
| B2 | Report the investigational modifier observation independently from the formal veto. | A warning can be present without turning on a veto or changing the frozen feature vector. The UI distinguishes evidence from a call driver. |
| N1, bypass | Narrow the blanket bypass to the variant class described in §8, subject to the independent-driver safeguard. Evaluate the bypass change in its own comparison. | Unrelated or ineligible variants do not block a valid referral. A genuinely independent resistant catalogue call remains resistant. |
| B14 | Document and test the intentional error-handling distinction. The historical benchmark preserves its baseline behavior. An eligible live catalogue error produces referral with an explicit failure reason. | Test an exception and an unsupported catalogue response. Verify the banner, safe error text, and the endpoint's reported state. |

**Audit design.** Run the historical E16 comparator and a separate live-policy comparator. E16 uses a historical candidate screen and aggregate calls. It cannot certify correct per-variant behavior in `Predictor`. Use aligned sample IDs, immutable phenotype labels, patient-grouped S1 folds, both cross-source directions, and the fixed KM cohort for the D011 review. Record inputs that a variant-level comparison requires and fail explicitly if historical artifacts lack them. Reconstruct held-out calls from their fold-specific catalogue when needed. Never substitute predictions from the full-data catalogue for held-out calls.

For each fix, record the comparator policy, candidate policy, cohort and fold, transition matrix, reasons at the affected stage, and resistant and susceptible denominators. Record firm sensitivity, specificity, coverage, and the burden of referrals by phenotype and source. Include changes from an old `U` back to `R` when an invalid veto is removed. Review the individual changed cases in a local artifact. Publish aggregate results. Repeat for the combined candidate, including overlaps between fixes. Report observed drift without tuning to recover the archived headline.

**Promotion gate.** Enforce D011 and check every independent resistant driver. The veto itself must never create a susceptible result. Use the dataset manifest, policy version, and report ID to pair the deployed rule and annotation artifact with the metrics the API reports. Live PPV and NPV must use rates for the selected live policy. If a revised live policy lacks the required evidence, keep it unpromoted and expose its audit status. Preserve the tested baseline fallback. [Release decision](DECISIONS.md#d011--e19-production-ship-decision-veto-rule-locked-2026-11-19t055121z)

## 3. Metadata, panel logic, and cohort coverage

| ID | Change | Tests and gate |
| --- | --- | --- |
| B6 | Carry TB-Profiler lineage and sublineage as optional sample metadata through import, batch state, and the prediction context. Preserve unknown and mixed states. | Verify presence, missing values, mixed lineage, metadata consistency across rows, and a profile with no reported variants. Lineage metadata alone changes neither the frozen feature vector nor the call. |
| B9 | Add the validated sequencing-assay field to `PredictRequest` with the existing WGS default. Route API, CSV, vendor inference, and form choices through the same registry. Document precedence between caller-supplied, file-supplied, and inferred assay. Reserve the phenotype method and cutoff fields for their separate purpose. | An omitted field preserves the legacy response. A supported panel reaches the audit code. Unknown and conflicting values get a typed error at supported write boundaries. Exercise the actual JSON request, since direct `Predictor` tests miss schema rejection. |
| B10 | Use the panel's own detection limit in the panel audit. Limit the below-detection warning to eligible covered calls. Keep the catalogue and LR feature threshold separate from the panel detection threshold. | Test below, at, and above the panel limit, plus uncovered, null, and synonymous inputs. Make it clear when a finding is reported by a panel but falls below the scoring threshold. Treat nominal panel coverage as distinct from measured coverage in an individual sample. |
| B11 | Derive E24 from the processed evaluation cohort. Build one eligible core-gene set per resistant isolate and count an isolate once when its set intersects the panel. Use the same explicit filters and denominator across the report, API fields, and UI. Bundle the resulting compact summary for offline runtime. | Compare every configured panel against a direct cohort calculation. Add a synthetic overlap fixture where one multi-gene case shares neither gene with another panel. Test whole-panel, single-gene, no-core, and empty-panel controls. Record the corrected counts under a new E24 report version. |

The local B11 check found a mismatch between the current panel arithmetic and direct cohort membership. The implementation report should reproduce that check from the processed tables with the denominator and policy recorded. Panel coverage estimates describe detectable findings under the stated assumptions. Present measured classifier sensitivity through the evaluation reports. [Request schema](../src/discern/api/schemas.py) · [Upload handling](../src/discern/api/app.py) · [Panel logic](../src/discern/panels.py) · [E24 generator](../eval/panel_audit.py)

## 4. Statistical and evaluation defects

### N3 — Report the inverted band without changing the golden thresholds

Use the PDF's band-reporting option for the bug-fix phase. Compare each held-out row to its fold's saved thresholds and document the endpoint inclusivity and denominator. Report the band size, resistant count, and band NPV when `lo` exceeds `t_bin`. Handle ties, an empty band, and an absent threshold. Identify production-threshold summaries separately when used, since pooled OOF scores and fold-specific thresholds answer a different question. Keep the locked binary and ternary scores for comparison. A changed threshold policy belongs in its own candidate evaluation. [Thresholds](../src/discern/model.py) · [OOF runner](../src/discern/runner.py)

### N4 — Detect boundary collapse and evaluate the Beta-anchored candidate

Keep the current estimator as the comparison and fallback. Add a boundary-collapse status based on the likelihood diagnostic and propagate it through the live batch and result views. A failed or collapsed estimate cannot silently prefill a local prevalence. Preserve manual input precedence. Compare the raw and PDF-specified Beta-anchored estimators on the same held-out sites, with identical scores, eligibility, and seeds. Record absolute error, RMSE, boundary cases, coverage, and uncertainty due to shifts between labs. Preregister the minimum site sizes, reference prevalence, and rules for method choice before running.

**Gate.** Promote the anchored method only if both MAE and RMSE meet §12 experiment 9 and collapse is visible to the user. Otherwise keep raw estimation with an explicit warning and manual follow-through. Distinguish sampling intervals from evidence of transfer. Keep estimated prevalence outside conformal certification unless the applicable method has a validated shift margin. Test insufficient patients, repeated visits, a forced boundary case, nonconvergence, and manual prevalence. [Estimator](../src/discern/label_shift.py) · [Live batch and result](../src/discern/api/app.py)

### N6 — Give the queue experiment an equal lab-test budget

Create a new version of the retrospective E15 analysis. Establish the cases the proxy already resolves at zero tests. Count each newly phenotyped isolate once and compare strategies at identical lab-test budgets. Keep evidence for distinct variants separate when they co-occur. Fit or select the comparison prior from permitted training evidence. Preserve the date and assumptions behind the original E15 result.

**Gate.** Test an overlapping cohort, repeated samples, a zero-budget baseline, tie-breaking, and label access only after a simulated test. Report the baseline, labels revealed, additional unrevealed cases resolved, and remaining unresolved cases as separate quantities. A negative result is acceptable. A change to the live probability-ranked queue would require a separate evaluation of the proposed policy. [Queue simulation](../eval/e15_voi.py) · [Ranking helpers](../src/discern/voi.py)

## 5. Merge checklist

- [ ] Record the preregistration and final decisions in `docs/DECISIONS.md`. Reproduce each bug before the fix where a local fixture or dataset can demonstrate it. Add a regression test at the narrowest layer and an integration test for each changed public path.
- [ ] Run the B7 raw-row audit, the isolated and combined E16 comparisons, the D011 external review, the corrected E24 audit, and the N3, N4, and N6 comparisons. Record denominators and report identifiers. Capture fallbacks explicitly.
- [ ] Verify byte identity of pinned golden artifacts and saved replay outputs. Verify the intended live policy and presentation changes separately. Investigation is required for an unexpected call drift or acceptance miss.
- [ ] Run `make verify` with the project Python 3.12 environment and run Ruff on touched Python files. Use the supported Python equivalents if the shell cannot invoke Make. Record actual output in `docs/PROGRESS.md` and update `CHANGELOG.md`.
- [ ] Smoke-test live JSON, batch CSV, vendor uploads, replay, evidence, panel reporting, and the unresolved queue. Verify the built container serves the app with network access disabled at runtime. Confirm local assets, research-use banners, and errors that do not echo submitted records.
- [ ] Check that the default policy, loaded model and annotation versions, displayed predictive values, README, and model card describe the same shipped behavior. Generate public metrics from reports. Keep raw rows and case-level audit traces local.
- [ ] Review the diff and merge only after the above evidence is attached to the branch review. Retain the prior working artifact and documented policy fallback as the rollback path.

## Handoff to Pillar 1

Open the next branch from merged `main`. Carry the tested input contract, phenotype method and cutoff distinction, normalized variant identities, coverage semantics, policy and model versions, and traceable referral reasons into the posterior design. Carry the failed comparisons and remaining data gaps as explicit constraints. Use D013 when proposing a new scoring model. The archived catalogue, golden LR, and replay remain the comparison points for that work.
