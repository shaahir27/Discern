# Changelog

## Unreleased

- Added the lab workspace and a security layer (R3 and R4, D034). Signed-in uploads are saved in an encrypted local database (AES-256-GCM per value, sample IDs only as a keyed hash); `/lab` ranks samples still marked "Send for lab test" by model probability; a reviewer accepts or overrides a call with a reason (append-only, every change audited); each sample has a PDF lab report. Login with three nested roles (technician, reviewer, admin): 401 without a login, 403 for a wrong role. Passwords are bcrypt hashes, sessions are signed tokens in an HttpOnly cookie, secrets come only from the environment or a git-ignored `.env` (the app refuses to start without them), inputs are validated, endpoints are rate-limited (429 with `Retry-After`), and the admin reads a tamper-checked audit log (keyed hash chain). New: `src/discern/lab/`, five pages, `scripts/init_security.py`, `.env.example`, `docs/SECURITY.md`, `tests/conftest.py` (login and limits off for the older tests) and 160 tests. `/predict`, `/batch`, uploads and upload-derived pages now need a login; the archive pages stay public. Model, thresholds, catalogue and results are unchanged. Two defects found by the new tests and fixed: an unanchored sample-ID pattern on URL paths, and an audit chain that a file editor could have recomputed (now keyed). Setup: `python scripts/init_security.py`, then `make app`.

- Added the source-adjusted model as a switch in the live scorer (`enhanced.source_adjusted_model`, **off by default**, D033 and E41). It fails the standing D013 gate on both halves (S1 AUC 0.9021 against the 0.91354 bar; external AUC 0.8657 against 0.868183), so the current model stays the default and the golden artefacts are untouched. When on, it changes only the probability, the prevalence it converts from, the queue rank and the two cut-offs of `MODEL_DISAGREES`, never the call. The cut-off rule first fixed in D033 turned out to be degenerate (`lo` 0.95, `hi` 2.0) and was replaced before its effect was computed; both are recorded. The validation page now says this in place of "not in the live scorer".

- Added a synthetic test cohort for the software (not for accuracy): `scripts/make_synthetic_cohort.py` writes 300 made-up samples across 12 scenarios (`demo/synthetic_cohort.csv`) with an answer key written from documented behaviour (`demo/synthetic_cohort_key.csv`), for the rule on and off. `tests/test_synthetic_cohort.py` checks the committed files against the generator, scores every sample through `Predictor` and `/batch` against the key, and checks that bad input is refused. The first run found 8 disagreements; all were a flaw in the key (catalogue-unresolved frameshifts and stops were filed as plain unresolved, but the rule correctly turns them resistant), not in the app, so the scenario was split and the key regenerated. No sensitivity or specificity is computed from this file.

- Switched the loss-of-function expert rule on in `config.yaml` (owner's decision, D032). It applies only to a variant name that can be verified (seen in the archive or matching the gene's reference sequence), and no longer counts an indel upstream of the start codon as a frameshift (a bug found by the safety tests; E37 re-run, numbers in D032). Set `enhanced.lof_expert_rule: false` to return to the catalogue-only call. The validation page reads the setting.

- Diagnosed where the model struggles (E38), added a synthetic test bed with a known truth (E39) and tested a source-adjusted model and a balanced threshold (E40), all registered in D031 before they ran. The pooled figures mix a resistance-enriched source with an unselected one; Rv0678 c-11a looks enriched when pooled and is at or below baseline inside every source. The source adjustment met its pre-registered rule (balanced J +0.042); two synthetic checks were missed and are reported. Research code only (`discern.source_adjust`, `discern.synthetic`): the live scorer, thresholds and calls are unchanged. The validation page now opens with an R2 summary and a section on where the model struggles. Corrected a template sentence that said WHO treats unlisted variants as susceptible (it grades c-11a explicitly).

- Removed the three dataset tiles from the result page. The pooled archive disclosure and variant tracks remain available.

- Corrected the Rv0678 structure numbering (PDB residue numbers run two above the gene's) and re-ran E08, E22 and E23 (D027). E08 plus-structure AUC moved from 0.5932 to 0.5467 and the other E08 values did not change. E22 now writes a registered result and its enhanced arm is unchanged in kind (S1 AUC 0.90628 against 0.90854), so nothing is promoted. E23 is unaffected.
- Added Pillar 1 on `feat/pillar-1-posterior`: a Student-t and logit random-effects core, MIC-anchored transport arithmetic, five decision labels, passenger screening, 13 pre-registered experiments (E25 to E32) and an opt-in descriptive context note on evidence cards. No candidate cleared the D013 gate, so the golden model, catalogue and every call are unchanged.
- Added `make pillar1`, `models/transport/parameters.json` and D020 to D025.
- Closed Verify v3 gaps: reference-derived annotations for unlisted `Rv0678` truncations, canonical names on the evidence endpoint, a below-scoring-floor panel status, and mixed-lineage retention.
- Reported the shipped-threshold band (157 isolates, 24 resistant) on the model card and documented the final Verify v3 decisions in D019.
- Corrected stale panel coverage figures and registry counts in the codebase guide.
- Added Verify v3 bug-fix audits and preserved the golden catalogue, model, and replay artifacts.
- Fixed variant notation intake and signed evidence coordinates. Retained vendor lineage metadata and validated the sequencing panel on JSON requests.
- Separated panel detection limits from the scoring floor and regenerated panel coverage from distinct cohort isolates.
- Revised live catalogue referral safeguards and tied displayed predictive values to the audited live policy.
- Reported held-out threshold-band risk, guarded batch prevalence prefill, and compared research queues at equal lab-test budgets.

- Fixed the live catalogue review rule to require a high-confidence annotation and preserve independent resistant findings.
- Added recorded referral explanations and moved cohort-specific counts to the front of each result card. Clarified the E10, E14, and E15 evaluation limits.
- Fixed lab-export frequency units, filename handling, and duplicate-row feedback. Retained assay selection in replay and added private batch CSV export.
- Corrected timeline fractions and result warnings. Removed unsupported panel coverage estimates from the interface and corrected the model card's literature summary.
- Reworked sample intake, case results, review queues, and study views around their primary actions. Added dated visit controls and a one-click illustrative timeline.
- Fixed panel-report loading, batch prevalence rendering and manual overrides, native-export validation, and baseline selection for repeated patients.
- Scoped live results and timelines to the uploading browser and separated live links from saved replay.
- Updated the container to include the local artefacts and dependencies required at startup.
- Added the codebase guide and moved both novelty documents into `docs/`.

- Added offline acceptance verification for indexed result files and wired it into `make verify`.
- Added E21, a preregistered nested comparison of model classes on patient-grouped S1 and the held-out KM cohort.
- Recorded the E19 ship decision and enabled the audited Tier A veto alongside golden L2 logistic regression.
- Added the offline research explorer, a CSV-first recorded-sample workflow, and empty-input coverage for the existing predictor.
- Added located CSV errors and score provenance, deferred legacy catalogue failures, and corrected prevalence-based predictive values.
- Added Live CSV Quality Check to calculate fresh completeness scores from required fields, detect missing values, duplicates, and invalid formatting under "Upload quality", kept strictly separate from resistance results.
- Added live model scoring on uploaded CSV files, enabling dynamic evaluation of novel isolates with the production Tier A + Tier B model alongside archived replays.
- Added Epistatic Veto Layer to decision engine, suppressing false-resistant calls when efflux pump gene mmpL5 has an inactivating mutation, cutting catalogue false alarms by 22.2% across the cohort with zero loss of sensitivity.
- Added 3D biophysical structural modeling in structure.py, incorporating Grantham physicochemical distance, recognition helix alpha4 targeting (codons 62-68), and secondary structure disruptors, boosting novel-variant ROC-AUC on S4 from 0.549 to 0.688 (+13.9 points).
- Added subclonal heteroresistance detection (HETERORESISTANCE_SUBCLONAL) for minority alleles (0.10 <= FRS < 0.75), explaining assay discordance between 14-day microtiter plates (UKMYC) and liquid culture (MGIT960).
- Added dedicated Biological Mechanism & Clinical Guidance panel to /result template and 5 unit tests in tests/test_novelty_biophysics_and_epistasis.py.
- Added Sequencing-Assay & tNGS Panel Blind-Spot Auditor (`src/discern/panels.py`, `eval/panel_audit.py`, `GET /panels`, 5-gene coverage strip in UI) supporting WGS, Deeplex Myc-TB, Deeplex Myc-TB XL, AmPORE-TB, and ICMR-NIRT MinION.
- Added Unsupervised Batch Prevalence Estimation using Maximum Likelihood Label Shift (Saerens EM / MLLS) with bootstrap 95% CIs (`src/discern/label_shift.py`, dynamic slider filling, inline SVG PPV curve with uncertainty band in `/queue`).
- Added Longitudinal Serial-Isolate Tracking & Clonal-Ribbon Timeline (`src/discern/longitudinal.py`, optional `patient_id,collection_date` metadata, inline SVG Muller plot with timeline scrubber at `GET /patient/{patient_id}`, `demo/longitudinal_example.csv`).
- Added Native Lab-Export Importers & Mechanism-Stratified Reflex Guidance (`src/discern/importers.py`, HGVS to GARC variant normalization for TB-Profiler JSON, Deeplex Myc-TB CSV, and AmPORE-TB TSV/CSV; reason codes, domain tracks, and clinical reflex cards).
- Added Lightweight Batch-Recurrence & Contamination Alert (`src/discern/surveillance.py`, patient-deduplicated recurrence tracking, homopolymer artifact detection at poly-G hotspots vs. rare variant WGS surveillance escalation).
- Added coordinate-based VCF upload (`src/discern/vcf.py`): plain H37Rv (NC_000962.3) VCFs, single or multi-sample, mapped to the five genes with bundled NCBI sequences and named in GARC syntax; unnameable changes are listed for review. Upload cap raised to 4 MiB.
- Added R2 validation: E33 agreement with the WHO v2 catalogue (pre-registered as D028), E34 calibration plot with per-source error, a `/validation` page, and a novel-variant review list for uploads.
- Added D029/D030 deferral analysis (E35 options, E36 diagnosis, E37 loss-of-function rule) and an opt-in `enhanced.lof_expert_rule` setting (default off) that makes a frameshift or stop in Rv0678 or pepQ R only where the catalogue gives no variant-specific answer; Validation page section 4 shows the evidence and the failed stricter check.
