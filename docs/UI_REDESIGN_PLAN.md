# Discern — UI and UX redesign plan

**Research use only.** Discern interprets bedaquiline-related DNA variants in tuberculosis samples to support laboratory research and triage. Laboratory confirmation remains essential.

**Status** — Proposed design for review before implementation. This plan covers the existing application, its scientific explanations, and the demonstration flow. The visual specifications and usability targets are design proposals.

## 1. What the product needs to communicate

Discern has a specific job. A laboratory already has sequencing findings from a tuberculosis sample. It needs to understand whether those findings suggest bedaquiline resistance, what published evidence supports the interpretation, and which uncertain samples should receive further laboratory testing first.

The product has four distinct pieces of information that users need to recognise immediately.

| Information | Meaning to the user | Source of authority |
| --- | --- | --- |
| Final triage call | What the reported DNA changes imply under the current catalogue rules | Frozen catalogue and applicable audited referral safeguards |
| Estimated resistance probability | How likely the statistical model estimates resistance to be at an assumed local resistance rate | Calibrated logistic regression and prevalence adjustment |
| Scientific evidence | Where the DNA change is, how many comparable samples carried it, and their laboratory results | Archived carrier evidence and functional annotations |
| Lab-test priority | The order in which unresolved samples can be reviewed within an uploaded group | Existing probability-based ranking |

The desired first impression is **an explainable path from a genetic finding to an evidence-based laboratory review decision**. The main interaction should be understandable to somebody who has never encountered the words allele fraction, epistasis or calibration.

The proposed audiences are based on the lab workflow and hackathon documentation. Validate these assumptions in usability sessions.

- **Lab analyst:** uploads sequencing results, checks whether findings were interpreted, understands the reason for a call and identifies what needs review.
- **Lab lead:** reviews a group of samples, prioritises unresolved ones, sees limitations and exports results.
- **Researcher or evaluator:** checks denominators, study cohorts, reproducibility, references, and experimental limitations.
- **Pitch audience:** understands the problem and follows a real sample from input to evidence and onward to a testing queue, without needing a lesson in genomic notation beforehand.

## 2. Audit of the existing repository

The review traced the repository inventory, the Jinja pages and shared interface templates, CSS and client-side interaction code, API route handlers, prediction and replay paths, input validation and importers, evidence/annotation/panel logic, prevalence and longitudinal analysis, the evaluation registry and relevant saved results, tests, and the project, model and jury documentation. The checked-out package is `src/discern`, the current implementation of the original BDQ-Triage specification. Recent research includes the audited modifier rule, panel handling, VCF conversion, batch prevalence estimation and Pillar 1 experiments.

This is a source-based UX audit. Python 3.12 is available on this machine but the application dependencies, including FastAPI, are absent from that interpreter. Live screenshots, interaction timing and visual rendering still need to be checked in the implementation phase. The saved-results verifier ran successfully (`python eval/verify.py` returned `14/14 acceptance tests passed`). Browser usability and the full test suite have yet to be verified here.

| Finding in current UI | Why it matters | Proposed priority |
| --- | --- | --- |
| The home screen is primarily an upload form with manual entry, paste and study examples inside disclosures. A new visitor gets very little explanation of the product, and the example workflow is hard to discover. | Visitors must infer what they can upload, what they will receive, and how to get started without their own file. | P0 |
| `result.html` and `app.js` use a green/amber/red probability gauge with fixed 5% and 80% labels that resemble decision boundaries. `queue.html` uses matching score colours. Actual calls follow the catalogue and its safeguards. | The model can appear to issue a second resistance decision, particularly when its score disagrees with the actual call. | P0 |
| The result view presumes strong evidence for all R calls, gives cautionary biology very technical names, describes a pump modifier as physically cancelling resistance, and puts some important limits in collapsed warnings. | A catalogue flag can be based on few carriers. Functional annotations and a modifier hypothesis carry uncertainty. Users need to understand the role of each finding. | P0 |
| Per-source evidence counts exist in `result.html` inside a hidden description list. Pooled evidence is collapsed and protein-domain diagrams receive substantial visual space. | A critical distinction between the study populations is difficult to find visually. The source cohorts have very different resistance enrichment. | P0 |
| Upload validation, sequencing coverage, reported read fractions, private batch state and recurrence warnings use different patterns and appear at multiple points in the workflow. | A user may mistake a valid file for a complete biological profile, or miss a change that was reported but could not be scored. | P0 |
| The queue defaults to recorded cases when opened without a batch ID. The queue uses default-prevalence scores, whereas a live result can prefill a usable batch estimate. Several study values are presented as decimals or technical field names. | Users may lose their active upload or see different probability values for the same sample without realising the assumptions changed. | P0 |
| `performance.html` mostly exposes a report selector and raw tables. It has a few hard-coded headline numbers and terminology such as “firm” and “Youden”. `validation.html` begins with a dense WHO-agreement table. | A pitch visitor needs to see the evidence, reference standard, uncertainty and failures before inspecting experiment details. | P0 |
| The timeline stacks read fractions into a remainder and describes change patterns using clonal terminology. The backend records unphased variant fractions, and fractions can overlap. | A stacked area can imply known bacterial population composition or causal change between observations. | P1 |
| Variant priorities, panel comparison and model card contain useful scientific material but have limited visual explanation of what the data answer. | Secondary pages are difficult to connect to the primary laboratory task. | P1 |

Relevant implementation files include [home.html](../src/discern/ui/templates/home.html), [result.html](../src/discern/ui/templates/result.html), [queue.html](../src/discern/ui/templates/queue.html), [app.js](../src/discern/ui/static/app.js), [app.py](../src/discern/api/app.py), [decision.py](../src/discern/decision.py), [research.py](../src/discern/research.py), [longitudinal.py](../src/discern/longitudinal.py), and [DECISIONS.md](DECISIONS.md) (especially D015–D019, D025 and D028).

## 3. Design principles and visual direction

### Interaction and communication principles

| Principle | Application to Discern |
| --- | --- |
| Match the user's language and show system status | “Analyze sample”, “Send for lab test”, “Reads with this change”, and actionable file feedback. Show loading, completion, and recoverable error states. [Nielsen Norman Group usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) |
| Reveal detail progressively | Put the outcome, reason and material limitations first. Let a single expansion expose specialist notation, underlying rows and study method. [Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/) |
| Front-load the user's task | Each page gets a clear title, an obvious next action, and short context. Explain terms at their first point of use. [GOV.UK interface writing](https://www.gov.uk/service-manual/design/writing-for-user-interfaces) |
| Communicate health information with a clear main message | State the meaning of each result directly. Pair important visuals with explanatory text and keep uncertainty beside the number it qualifies. [CDC Clear Communication Index](https://www.cdc.gov/ccindex/pdf/clear-communication-user-guide.pdf) |
| Make risks comprehensible | Show frequencies with denominators, equivalent denominators for comparable estimates, and both expected correct and incorrect calls where helpful. Apply these communication techniques to research estimates. [NICE risk communication guidance, section 1.4](https://www.nice.org.uk/guidance/NG197/chapter/recommendations) |
| Prevent errors and support recovery | Use structured entry, format examples, precise row/field validation, and preserved input where practical. [USWDS file input](https://designsystem.digital.gov/components/file-input/) |
| Make every core task accessible | Target WCAG 2.2 AA, including contrast, keyboard navigation, meaningful focus, labelled controls and equivalent text/table descriptions for charts. [WCAG 2.2](https://www.w3.org/TR/WCAG22/) |

### Visual identity

The proposed aesthetic is a light, restrained scientific workbench. Keep the Discern brand and use the existing local symbol. Design the result page as a readable laboratory report with a strong visual hierarchy. The research pages should feel like part of the same product.

| Element | Proposed visual system |
| --- | --- |
| Surfaces | Off-white `#F5F7F8` canvas, white `#FFFFFF` panels, subtle `#DCE4E8` separators |
| Text | Deep navy `#142838`, secondary slate `#526675`. Use the existing local system font stack with readable regular and semibold weights. Use monospace sparingly for sample IDs, mutation names and technical values. |
| Brand/action | Deep teal `#08736B`, with a pale teal selection state. Use one primary button per workflow section. |
| R | Deep red on pale red with a flag icon and the full word “Resistant”. |
| U | Dark amber on pale amber with a flask or review icon and the full phrase “Send for lab test”. Give unresolved results appropriate prominence. |
| S | Muted blue/slate with an information icon and “Susceptible (catalogue call)”. Avoid a celebratory all-clear treatment. |
| Model and data visuals | Neutral blue/teal magnitude scale, consistent axes, legible values and stated denominators. Reserve outcome colours for the actual call. |
| Hierarchy | Large outcome heading, readable page titles, clear section headings, normal-sized explanatory text, then metadata. Use generous vertical spacing and consistently aligned columns. |
| Layout | Main work area with a compact side navigation on desktop, responsive navigation and one-column priority order on small screens. Preserve space for scientific tables and diagrams. |
| Motion | Brief feedback for selection and loading, optional user-controlled timeline playback, and support for reduced motion. |

Aim for a 16 px default body, 14 px readable secondary information, 28–32 px page titles, and a 36–44 px result headline at desktop widths. Use a consistent spacing scale and sufficiently large controls. These are proposed UI sizes, with contrast and scaling to be checked rather than assumed. Design for a laptop and a projected demonstration, then verify mobile widths, browser zoom and keyboard operation. Use local assets, CSS and small purposeful diagrams throughout.

### Navigation and task structure

Keep existing URLs and deep links. The labels should explain the destination to a first-time visitor.

```text
Discern · Bedaquiline resistance research                    Offline
Research-use notice

WORKSPACE                     EVIDENCE & RESEARCH
Analyze samples  /            Study results      /performance
Lab-test queue   /queue       Validation         /validation
                              Variant priorities /priority
                              Sequencing coverage /panels

HELP & METHOD
How Discern works /about
Model card        /model-card
```

Sample results and patient timelines remain contextual pages with breadcrumbs into their upload or study collection. Maintain the active batch link while navigating within a session. Offer a clear way to return to recorded study cases. Avoid introducing a second dashboard full of summary cards before users can analyse their first sample.

## 4. Page-by-page specification

### 4.1 Analyze samples — `/` (P0)

**User question:** What does Discern do, and how can I check my sample?

Proposed first screen:

```text
Understand bedaquiline resistance from DNA changes
Review the genetic evidence and identify samples that need lab testing.

  [Upload a file]  [Enter variants]          Try a guided example
  ┌───────────────────────────────┐         ┌──────────────────────┐
  │ Drop a lab variant file       │         │ Resistance flagged   │
  │ or choose a file              │         │ Uncertain finding    │
  │ Supported formats · example   │         │ No resistance flagged│
  └───────────────────────────────┘         └──────────────────────┘
  Sequencing method       Resistance rate
  Auto-detected / assumed [placeholder %]
  [Analyze file]                            View recorded study cases

  Reported DNA changes → Review known evidence → Triage result
```

- Explain bedaquiline as the drug under review and define a variant as a change in DNA. The feature reads lab-generated variant results. Use a small labelled workflow diagram, with the catalogue deciding the call and the model contributing a probability/priority.
- Give upload and manual entry visible controls. Make paste an accessible alternative in the file workspace. Use one shared intake component on Home and Queue. Show the supported CSV/TSV, TB-Profiler JSON, VCF and compressed VCF types with reference requirements and format limits using the real application settings.
- Provide a downloadable format example and a preview of columns. For manual input, offer the actual allowed genes with a short role label, a mutation example, and “Reads with this change (%)”. Convert the displayed percentage to the existing 0–1 fraction when submitting. Explain that read support measures DNA reads. Display editable/removable entered rows and support an explicitly empty variant profile through the existing validated path.
- Show the sequencing method selection with a clear explanation of inferred, supplied and assumed values. Explain that an assumed whole-genome profile describes configured targets and leaves actual read coverage unknown. Respect existing assay precedence, including per-row and vendor metadata.
- Introduce local resistance prevalence as “Out of 100 TB samples in your lab, how many are expected to resist bedaquiline?” Show the configured placeholder and its source. Allow an explicit assumption and explain the consequence of changing it. Wire it through the validated web workflow with the existing prevalence formula and manual-over-batch precedence.
- Distinguish file selected, local pre-check, submitting, server-accepted, failed row, and analysis complete. Show the file/row/sample counts from the parser. Do not label pre-check completion as sequencing quality. Preserve the user's selected form values where feasible without persisting genomic payloads beyond the existing private session.
- Surface the bundled examples without requiring file creation. Offer live illustrative examples from `demo/jury_demo.csv`, a held-out replay selection, and the existing synthetic serial-visit example with visible mode labels. Use the same validated analysis paths as a real upload. One sample opens the result, a group opens the queue.

**Acceptance:** A new visitor can state the product's purpose and run an example from the first screen. They can upload a file or enter a variant without learning CSV grammar from the documentation. A malformed file explains the field and correction.

### 4.2 Sample results — `/result` (P0, highest design priority)

**User question:** What is the call, why was it made, and how much trust should I place in the evidence?

Proposed layout for a live `Rv0678@c-11a` example. Counts below come from the saved E12 evidence-card table. The score and prevalence are populated by the application during analysis.

```text
← Your upload / DEMO-U1                         Live model · full public training data
┌──────────────────────────────────┬───────────────────────────────────┐
│ FINAL TRIAGE CALL                 │ ESTIMATED RESISTANCE PROBABILITY  │
│ Send for lab test                 │ [calculated %]                    │
│ The catalogue leaves this        │ At [assumed resistance rate]       │
│ finding unresolved.              │ [Change lab resistance rate]      │
│ Further laboratory confirmation.│ Used to prioritise unresolved cases│
└──────────────────────────────────┴───────────────────────────────────┘
  Review before interpreting · relevant input/evidence limitations

Why this call?
  Rv0678 · c-11a              Regulatory DNA change · [read support]
  C changed to A, upstream of the gene that regulates a drug pump.
  Catalogue grade: unresolved
  Resistance among past samples with this change
    CRyPTIC   1 / 74       [labelled bar]
    NICD     37 / 73       [labelled bar]
  NICD contains a higher share of resistant samples.
  [Pooled observation and uncertainty] [View gene location]

What could this test see?      Local estimates and provenance
  [Gene coverage strip]         [Expected correct R and S calls]
  [Input observations]          [Technical details]
```

Source example: [E12 evidence cards](../results/approaches/priority_list/e12_variant_priority/evidence_cards.csv). These are full-archive carrier observations and are subject to cohort selection. Use the same evidence presentation for all variants, including zero carriers.

**Outcome and next action.** Put the actual R/S/U call, its research scope, and the reason in the first visual block. Use `tier_a.reason_codes`, the actual modifier state, and VCF status for live data. Preserve the saved replay call and laboratory finding. When the replay reason is unavailable, say so explicitly. Example wording:

| Actual outcome/state | Primary copy |
| --- | --- |
| R | “Resistant — catalogue flag. The reported changes include a catalogue resistance finding. Laboratory confirmation is required.” Show low evidence prominently where applicable. |
| S | “Susceptible — catalogue call. No resistance flag was assigned under the applied rules. Resistance may still be present.” Show relevant coverage and invisible-resistance limitations in the visible result. |
| U (catalogue finding) | “Send for lab test. The catalogue leaves one or more reported findings unresolved.” |
| U (modifier rule) | “Send for lab test. The reviewed combination of gene changes triggered the catalogue referral safeguard.” Explain which findings were affected using recorded reason codes. |
| U (incomplete VCF) | “Send for lab test. Some changes in the target genes could not be interpreted from the file.” Show the flagged records, reason, and review action. |
| U (catalogue failure) | “Send for lab test. The catalogue could not evaluate this profile.” |

**Probability and prevalence.** Replace the coloured threshold gauge with a clearly titled percentage and a neutral, linear 0–100% scale. Display the assumed local resistance rate alongside it. Explain that this score supports prioritisation. Keep an unresolved case unresolved when the score changes. The prevalence control is visible on the first screen, with a slider and numeric input, matching server-side validation. Display a source label for manual, usable estimated batch rate, configured placeholder or saved fold. For replay, preserve the OOF score and its original fold context when the assumed rate changes. Show population-level PPV and NPV estimates in a compact block beside the control and label their policy and cohort. An example presentation is “Among 100 resistant calls at this assumed rate, about [computed count] would be expected to agree with the lab test.” Include the complementary count and an approximation label for the visual conversion. Draw the bar from the actual estimate. The score and predictive values answer different questions and have their own labels.

**Evidence.** Order contributing or referred findings first, followed by other reported observations. Keep exact mutation names copyable. On each card, show plain change type, read support, catalogue role, and evidence availability. Restore a compact per-source breakdown with counts and an accessible chart/table, rather than adding large repeated cohort tiles. Preserve the pooled carrier counts and Wilson interval under an expansion. Explain that the full archive may include the displayed replay isolate. Where the card represents a rare variant, make the count as prominent as its percentage. Zero studied carriers means missing evidence. Use the actual source counts to distinguish a studied variant with zero resistant carriers from a variant with zero carriers.

**Biology.** Use one small gene/protein position diagram within an expanded card. Label “Where the change occurs” and explain the possible effect in a short sentence. Use a highlighted upstream switch for promoter variants, a protein-position marker for substitutions, and supported truncation annotations where available. Show reference-derived vs archived annotation provenance. Do not imply that a domain position or newly derived structural annotation establishes resistance. Link the negative novel-variant experiment and correct numbering convention in advanced details. Show canonical and submitted mutation names where the live API has them.

**Warnings.** Convert technical codes into a plain heading plus reason and action. Put input incompleteness, uncallable genes, relevant assay blind spots, novel findings, thin evidence and catalogue/model disagreement where the user encounters the result. Keep the machine-readable codes and fuller notes in details. The severity and text should follow actual backend observations. A single warning section can group related issues to limit repetition. Show uncertainty about pump effects, variant co-occurrence and read fractions. Keep experimental Pillar 1 notes descriptive and available only when the feature is enabled.

Example wording for the warning component, keyed to the actual returned code:

| Code | Visible heading | Short explanation |
| --- | --- | --- |
| `NOVEL_VARIANT` | No archived evidence for a change | This DNA change has no recorded carriers in the evidence collection. Review the finding. |
| `LOW_EVIDENCE` | Few previous samples | Carrier evidence is limited. Review the counts and uncertainty before interpreting the call. |
| `NULL_CALL` | A position could not be read | The file reports an uncallable position. Check the original sequencing data. |
| `NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE` | Resistance could be missed | Some resistant samples carry no retained known core variant. Review coverage and lab evidence. |
| `MODEL_DISAGREES` | Model and catalogue differ | The statistical estimate strongly disagrees with the catalogue result. Review the evidence and final call together. |
| `MINOR_ALLELE_ONLY`, `HETERORESISTANCE_SUBCLONAL` | Changes supported by a fraction of reads | Lower read support may require biological or technical review. Show the reported fraction and exact applicable cutoff in details. |
| `PUMP_DAMAGE_MODIFIER`, `INVESTIGATIONAL_MODIFIER` | Pump-related change reported | Interpret co-occurring findings with the available phase and functional evidence. |
| `EPISTATIC_PUMP_INACTIVATION` | Catalogue referral safeguard applied | A supported combination triggered referral of a resistance finding. Show affected and independent catalogue findings. |
| `UNSEQUENCED_CORE_LOCI`, `EPISTATIC_VETO_BLIND` | Some relevant genes are outside this test | The selected assay profile has limited targets. Show the omitted genes and related interpretation limits. |
| `BELOW_PANEL_LOD`, `PANEL_FINDING_BELOW_SCORING_FLOOR` | Reported change below a threshold | Explain the relevant assay reporting or scoring threshold, and whether the change contributed to the call. |
| `HOMOPOLYMER_ARTIFACT_RISK` | Possible sequencing error at a repeat | Repeated DNA letters can complicate detection. Review the finding with the original sequencing information. |
| `UNKNOWN_ASSAY_FALLBACK_WGS` | Assumed sequencing profile | The method was unavailable or unrecognised. Discern used the configured whole-genome profile. |
| `AMBIGUOUS_VARIANT_REPRESENTATION` | Variant name needs review | Equivalent ways of describing this change have conflicting catalogue grades. Review the original finding. |
| `VCF_VARIANT_NEEDS_REVIEW` | Some target-gene findings could not be named | Show the original VCF positions, changes and review reasons. |
| `CATALOGUE_EVALUATION_FAILED` | Catalogue could not evaluate a finding | The tool referred the profile for review after an evaluation failure. |

**Coverage and provenance.** Show five gene statuses with text, including outside panel, reported below scoring floor, below reporting threshold, variant reported, and no variant reported. Label configured assay coverage and actual callability independently. Show reported lineage where available. File completeness belongs to input validation. Add version, catalogue policy, evidence source, fold/production provenance, and a print-friendly research report with research-use banner. Individual score intervals and missing replay trace must be marked unavailable where the archive lacks them.

**Acceptance:** Users can identify the call, explain the reason and relevant limitations, and correctly distinguish the model estimate, observed carrier fraction, PPV/NPV and read fraction. `c-11a` demonstrates why a low model score can accompany referral. `atpE@A63P` demonstrates why a catalogue R can have thin evidence. Source counts are visible to sighted and screen-reader users. All scientific values and actual call states match the underlying response.

### 4.3 Lab-test queue — `/queue` (P0)

**User question:** Which samples in my upload need review first, and what should I inspect before testing?

```text
Lab-test queue · [uploaded filename / study collection]      [New upload] [Export]
[Live upload | Recorded study cases]       Assumed resistance rate [source]

[Total samples]  [Need lab test]  [Resistant flags]  [Susceptible calls]
Input check · [rows / warnings] · [Review file issues]

[Needs lab test] [All samples] [Resistant flags] [Susceptible calls]   Search
Priority   Sample       Final call          Model estimate    Key reason / review
01         ...          Send for lab test   [neutral bar]     Unresolved evidence
02         ...          Send for lab test   [neutral bar]     ...
                                                                [Open result]
```

- Give the actual batch context and source a permanent header. Default to the unresolved list when a live batch is open, with a summary of other calls and filters for each call and warning. Recorded samples are explicitly labelled replay. Retain scope when returning from a sample and offer a visible link to the most recent accessible batch.
- Show rank only for U samples. Explain “Ordered by estimated probability of resistance, highest first.” Use a neutral score display. Add a short main reason or review indicator from the actual record, and link directly to the result. Sort/search controls need proper keyboard interaction and discernible names; preserve canonical rank during other sorts.
- Make the queue's model probability and result assumption coherent. Currently `score_upload` produces default-rate scores and the result may use a batch estimate. A shared display context should carry the selected prevalence, its source and the live adjusted values consistently into queue, result and export. Offer a batch-wide assumption and a clearly identified sample-only exploration of prevalence. Preserve existing rank semantics, archived fold scores and manual precedence. Any export enhancement should preserve machine-readable existing columns and provide provenance through compatible additional fields or an explicitly labelled richer export.
- Surface the important upload checks above the table and move detailed row accounting to a disclosure. Present repeated-variant alerts as review findings, possible sequencing artefact or a reason to investigate. They do not establish transmission. Distinguish samples, reported patient IDs and distinct-patient counts.
- Put the existing batch estimate into an expandable “Resistance rate in this batch” panel. Show interval, number of distinct patients, estimation status and assumptions. When the batch is too small, the estimator collapses or becomes unusable, explain the fallback and allow manual input. Label estimated prevalence as a model-based estimate under its assumptions. Keep the PPV curve and data available below the summary.
- Include accessible empty states (no U, no matching filter, expired upload), pagination for large queues if necessary, and export that clearly indicates active scope. Make timeline links visible for patients with comparable dates.

**Acceptance:** An analyst identifies the highest-priority unresolved case immediately, opens it, returns to the same upload, and exports the intended scope. A novel or VCF review-required sample is recognisable in the table. Ranking, calls, assumptions and exported values remain internally consistent.

### 4.4 Patient timeline — `/patient/{patient_id}` (P1)

**User question:** What changed between recorded sample dates?

- Lead with patient ID, date range, number of dated samples, and a visible label for the synthetic example. Show a horizontal series of actual visit dates with status labels.
- Make individual variant read fractions the main chart. Use independent dots/lines on a percentage scale with actual temporal spacing, or clearly marked categorical spacing where visits are the only comparable unit. Mark “not reported” using the visit records where observation is absent. Keep the data table accessible and retain reported fractions. The existing stacked composition graphic should give way to independent trajectories because overlapping read fractions and absent phasing do not establish clone proportions.
- On selection of a visit, update the highlighted date and a single detail panel containing the call, probability at a labelled assumption, variant list, relevant change patterns and a link to that sample. Show accessible previous/next navigation and optional playback across collected visits. Each visit remains a discrete observation.
- Translate alerts to “Newly reported change”, “Read support increased”, “Several Rv0678 changes reported”, or “One reported change fell while another rose”. Retain exact technical alert details. Clarify that the sequencing observations alone cannot establish the biological mechanism or treatment outcome. Explain when comparable dates are unavailable and keep the underlying samples accessible.

**Acceptance:** A user can identify the recorded visit where a variant first appears and describe the change in read support. They understand that the chart depicts observations with no confirmed clone assignments. Dates, values and sample links stay attached to the original visit during selection and playback.

### 4.5 Study results — `/performance` (P0)

**User question:** How well does Discern work, and what evidence supports the claims?

Create a default evidence overview followed by searchable experiment sections. Keep the current `report`, `table` and `page` deep links and registry-backed report explorer.

- Lead with “How Discern was tested” and an explicit study design label. Use a small train/held-out diagram showing patient-level separation and the non-overlapping external cohort. Present the golden catalogue's cross-validation, live-policy audit and ranking model in appropriately labelled views.
- For the golden catalogue, plot the R/S/U distribution against true lab outcomes within the resistant and susceptible cohorts. Derive exact counts from archived evaluation data. Show coverage, sensitivity among firm calls, specificity among firm calls and referrals with clear denominators and supported confidence intervals. The held-out catalogue referred 661 samples, including 206 that were resistant in the lab. Show the number referred in the same visual context as the firm-call metrics. [E03 observed results](../results/approaches/catalogue/e03_s1_catalogue_cv/results.json)
- Keep the unresolved-case denominator comparison as accessible radio controls with plain descriptions. The coverage count is a share of samples receiving a firm R or S call. Present the sensitivity and specificity under the chosen treatment of referrals. Read labels and values dynamically from the same report.
- Show the ranking model's ROC AUC and precision-recall AUC with short explanations and available intervals. AUC evaluates ordering across thresholds. Label binary-cutoff metrics as evaluation-only. Show the sensitivity/false-alarm trade-off with the actual operating-point data.
- Present cross-source and site performance and the external KM cohort, with cohort size, resistant count, uncertainty and assay limitations. Suppress pooled LOSO AUC, small-site sensitivity and unverified country-specific sensitivity in accordance with the specification. Describe the external cohort as a sensitivity analysis with undocumented assay/critical concentration.
- Make the most important limits prominent, including variants not seen in the archive, invisible resistance, performance variation across data sources, and susceptible-zone certification failure. The novel-variant structure experiment is a negative result. Show it under “Why some findings need a lab test.”
- Group the full registered archive by questions: catalogue and WHO baseline, model and ablations, transfer across sources, prevalence and calibration, referral and variant priorities, biological studies and experimental approaches. For each selected report show the question, observed outcome, interpretation, limitations, source file, intervals where saved, and reproduction command. Preserve every permitted supporting table and the existing privacy exclusions. Distinguish a tolerance check, descriptive finding, missed experimental target and a promoted deployment policy using full labels.

**Acceptance:** A first-time reader can explain what “held-out” means, find the referral count and correctly interpret sensitivity among firm calls. Researchers can reach every registered report and reproduce its provenance. The page cannot imply that successful reproduction proves laboratory validation.

### 4.6 Validation — `/validation` (P0)

**User question:** What comparisons have been made, and what has actually met the agreed criteria?

Organise this page around the question each reference standard answers.

1. **Comparison with laboratory results.** Show the recorded lab outcome as reference, the catalogue's firm/all-case views and the model's evaluated flag. Include patient-grouped evaluation, external results and uncertainty.
2. **Agreement with the WHO v2 mutation catalogue (hackathon R2).** Show the actual final-call agreement and the binary risk-model agreement as separate rows with sensitivity/specificity, Wilson intervals, denominators and pre-registered pass marks. E33's primary final catalogue call misses the required sensitivity mark. Its binary risk-model flag meets the primary held-out target. Present both outcomes directly with the WHO-U exclusions, Discern-U disagreement convention, and primary allele fraction cut. Keep the alternate cut and by-source breakdown available. WHO agreement uses the comparator catalogue and can share public data sources. [E33 results](../results/approaches/who_agreement/e33_who_agreement/results.json)
3. **Are estimated probabilities well calibrated?** Redesign the existing reliability chart with direct axis labels “Model's estimated chance” and “Observed resistant share”. Use a clear diagonal reference, dots, intervals, and full-range/low-range views. Make the pooled and per-source calibration errors readily comparable. Explain the important difference between source populations, the training-prevalence condition and limitations of transferring calibration. Include a plain-language description and accessible data table. [E34 results](../results/approaches/calibration/e34_calibration/results.json)

Use consistent reference labels, row names and colours throughout. Give the unmet R2 catalogue criterion the same visibility as the met risk-model criterion. Link out to the relevant experiment on Study results for reproducibility.

**Acceptance:** A pitch viewer can distinguish WHO agreement from accuracy against lab outcomes, say which output met the WHO-agreement mark, and interpret the reliability diagonal. Preserve all saved results and registered thresholds.

### 4.7 Variant priorities — `/priority` (P1)

**User question:** Which unresolved genetic findings recur most often in the study archive?

- Explain this is a retrospective research priority list of *variant sets*, based on frequency among referred samples in cross-validation. The live testing queue ranks individual samples by probability. 
- Lead with an overview of unresolved samples, distinct variant sets and an ordered horizontal bar chart of the most frequent sets. Provide the cumulative coverage of the top sets using E12's saved coverage values. Make the table searchable by gene or change and allow sorting by count, resistant count and resistant share. Preserve the frequency-based default.
- On selection of a set, expand its constituent variants, the referred-set counts, and the existing evidence cards for individual variants. Show denominators and source selection, including when those data are only available at variant level. Provide a reference to the experiment and its retrospective research purpose. For `c-11a`, explicitly distinguish the unresolved set count (102) from all recorded carriers (147). [E12](../results/approaches/priority_list/e12_variant_priority/results.json) · [Carrier evidence](../results/approaches/priority_list/e12_variant_priority/evidence_cards.csv)
- Keep results descriptive. If discussing equal-budget research comparisons, link to the dedicated retrospective audit with its proxy definition and baseline, and preserve the live probability ranking.

**Acceptance:** The user understands the most frequently referred pattern and can open evidence for it. They can explain the difference between historical research priorities and the individual sample queue.

### 4.8 Sequencing coverage — `/panels` (P1)

**User question:** What does my laboratory's sequencing method examine, and where are its blind spots?

- Use an introductory visual showing the drug-related roles of the five genes. Keep `Rv0678`, `atpE`, `pepQ`, `mmpL5` and `mmpS5` exactly as written. In the first view, show a compact matrix with assay rows and target-gene columns, covered/not covered text and distinct visual markers. Expand method notes on selection.
- Explain the minimum read fraction the assay profile reports and the separate scoring floor used by Discern. Present both in the same units with clear labels. Display the number of recorded resistant isolates with eligible findings in covered loci using the corrected distinct-isolate E24 report. A bar chart can visualise this count relative to the reference cohort. Label it nominal target coverage of archived findings. It gives context for possible blind spots and is not a measured accuracy estimate for a sequencing platform.
- Show the reference cohort and the count with no retained core variant alongside the matrix. Explain the difference between configured targets, observed variants and measured callability. Keep profile provenance and the research-only scope visible. Use the result's assay link to open or highlight the active profile.

**Acceptance:** Users can identify which genes their selected configured method examines, understand why absence of a reported change is limited evidence, and distinguish a reporting threshold from the scoring threshold. Use [E24 corrected coverage](../results/approaches/panel_audit/e24_distinct_isolate_coverage/results.json).

### 4.9 How Discern works — `/about` (P1)

**User question:** Can I understand what the tool does without knowing genomics or statistics?

Make this a concise educational page with links from relevant terms throughout the app.

- “From DNA to a triage call” — a visual showing reported variants, the catalogue, applicable safeguards, the final call, and the probability/ranking path that also uses the variants. Use a small diagram with explanatory labels and text equivalent.
- “Why these genes?” — a simple schematic following the drug's target and the Rv0678–pump system. `atpE` relates to the drug's target, `Rv0678` regulates the pump, `mmpL5`/`mmpS5` relate to the pump, and `pepQ` is another investigated resistance-related gene. The schematic explains gene roles and the rationale for the review safeguard. Mark general mechanisms as context and uncertainty about the reported mutation's effect.
- “Read a result” — one annotated real example card explaining catalogue result, read support, evidence counts, probability, rate assumption and warnings. Reuse actual components and available example data.
- Add a searchable glossary or anchored definitions. Include a practical input-format guide with the existing demo downloads, offline startup link, data provenance and how private uploads are treated in memory, including cache/restart expiry.
- Explain scope briefly and link to the Model card and Study results. Keep the research banner and local processing details.

**Acceptance:** Someone unfamiliar with the project can explain the input, output, role of the catalogue and reason for referring uncertain cases after reading this page.

### 4.10 Model card — `/model-card` (P1)

**User question:** What decisions, data and limitations are documented for the deployed tool?

- Start with a compact summary of intended use, deployed policy/model, and essential limitations. Use a table of contents with anchors for training sources, methods, evaluation, assumptions, ethics/data handling, versions and experiments.
- Keep `documentation.py`, `Reports` and the generated `docs/MODEL_CARD.md` as the authoritative content flow. Improve typography, reading width, semantic headings, tables, references, and print styling. Make the full report easily readable or downloadable with the research banner where feasible.
- Show source enrichment and limitations, external KM context, absence of prospective clinical validation, and invisible resistance. Clarify optional or rejected research methods, including Pillar 1 and other experimental models. Add links to E33/E34, live-policy metrics and relevant source reports. All numerical claims come from the registered results.

**Acceptance:** A researcher can find the currently deployed approach, its limitations, exact artifact details and underlying studies without digging through the repository.

### 4.11 Shared states, errors and reports (P0)

- Standardise loading, empty, unavailable, invalid input, partial interpretation and completed states. For file errors identify the affected row/field, the problem and a correction. For expired uploads, return to a practical re-upload or study-example path. Preserve the original status semantics and privacy guards.
- Make the common research-use banner prominent and legible across every route, error, printable report and response. Use the existing banner source and retain API research-use fields/headers.
- Keep visible labels on essential controls. Use the same reusable outcome badge, warning, explanation, metric card, evidence row, probability value and table components across all pages. Distinguish missing values with explicit wording.
- Ensure no patient data is placed in global persistent browser storage or sent remotely. Maintain upload ownership, no-store behaviour, existing input limits and restrictive CSP. Use local assets only.

## 5. Content and visualisation rules

### Plain-language vocabulary

Use the primary term in the sentence or control and give the specialist term nearby on first use, often in parentheses or a short expandable definition. Keep canonical identifiers for expert users.

| Existing jargon | Primary UI wording | Definition/context |
| --- | --- | --- |
| Isolate | TB sample (isolate) | A sample of the bacterium examined in the study or uploaded profile. |
| Mutation / variant | DNA change (variant) | A change compared with a reference sequence. |
| FRS / VAF / allele fraction | Reads with this change | The reported fraction of sequencing reads supporting the change. |
| Heteroresistance / subclone | Lower read support for a variant | A finding reported in a fraction of reads can suggest a mixture. Explain potential technical or biological uncertainty. |
| Missense | One protein building block changed | A substitution that changes an amino acid. |
| Indel / frameshift | DNA inserted or removed | An insertion or deletion. Describe a shifted reading frame only where supported. |
| Stop / loss of function (LoF) | Protein may be shortened or disrupted | An early stop or supported disruptive change. |
| Promoter | DNA controlling gene activity | A regulatory region before a gene. |
| Epistatic pump modifier | Interacting gene changes | The specific combination may affect the interpretation. Use the recorded rule outcome. |
| MIC | Drug level needed to stop growth | Minimum inhibitory concentration from the laboratory assay. |
| pDST / phenotype | Recorded laboratory resistance result | The observed drug susceptibility finding. |
| Prevalence | Local resistance rate | The expected share of the relevant lab's TB samples resistant to bedaquiline. |
| PPV | Expected correct resistant calls | Among R calls under the stated policy and prevalence, expected share matching the lab result. |
| NPV | Expected correct susceptible calls | Corresponding share among S calls. |
| Sensitivity | Resistant samples detected | State whether it is among firm calls or over the full resistant cohort and how U is counted. |
| Specificity | Susceptible samples identified | State the same denominator and handling convention. |
| Firm calls / coverage | Samples assigned R or S | Coverage describes how many cases received either of those catalogue outcomes. |
| ROC AUC | Ability to rank resistant samples above susceptible ones | Summary of discrimination across thresholds. |
| PR AUC / average precision | How well the model concentrates resistant samples among higher-ranked findings | Summary of precision and recall, especially useful when resistant samples are uncommon. Preserve the exact metric definition used in the saved report. |
| Calibration | Do predicted chances match observed resistance? | Compare predicted probabilities against observed frequencies. |
| Confidence interval | Range of statistical uncertainty | Qualify the estimate with the relevant sample, method and interval level. |
| Out-of-fold | Held-out during cross-validation | The sample's patient was excluded from that fold's model/catalogue training. |
| Novel variant | Change absent from the evidence archive | Show missing carrier evidence and the applicable call/warning. |

Translate the syntax too. `Rv0678@c-11a` is a C-to-A change upstream of Rv0678. `Rv0678@141_ins_c` inserts a C at the indicated DNA coordinate. `S68Z` represents an unreadable call at the position. Use parser-supported descriptions that preserve coordinate and notation conventions. Provide raw notation, technical fields and warnings within reach of the short explanation.

### Every number needs its question and denominator

| Display | Question answered | Visual form |
| --- | --- | --- |
| Sample probability | What does the model estimate at this rate assumption? | Neutral value and scale, assumption/source next to it |
| Read fraction | What share of reported reads supports the change? | Neutral fraction/percentage with clear label |
| Carrier results | How often was resistance observed in samples carrying this variant? | Per-source counts, paired bars, pooled interval and note |
| PPV and NPV | What does an R or S call mean for a population at this assumed rate? | Labelled expected frequencies, complementary outcomes, exact underlying estimate |
| Coverage and calls | How many samples received each catalogue call? | Counted bars or a lab-outcome-by-call matrix |
| Calibration | How do predicted and observed rates compare? | Reliability plot with uncertainty and table |
| Variant frequency over visits | What read support was reported on recorded dates? | Dots/lines per variant, with missing observations marked |

Use common axes for comparisons, direct chart labels, and visible data values. Decorative gauges and dense gradients add ambiguity to statistical displays. Avoid conflating the research cohort's carrier fraction with the sample-specific model probability. Preserve decimals/intervals from the source and use one documented display formatter that avoids inflating performance claims. Distinguish archived, computed-live, assumed, and unavailable values everywhere they appear.

## 6. Scientific source and engineering plan

### Source map for the redesign

| UI area | Existing source |
| --- | --- |
| Live call, model, warnings, contributing variants | `decision.Predictor`, `api/app.py`, `mechanism.py`, `model.py`, `models/lr_model/`, live-policy audit under `results/approaches/verify_v3_fixes/veto_policy/` |
| Saved study cases | `research.Archive`, `demo/held_out_samples.csv`, `results/oof_predictions.parquet` |
| Evidence, mutation type and gene position | `evidence.py`, `grammar.py`, `indel_canon.py`, `domains.py`, `structure.py`, E12 `evidence_cards.csv`, current evidence store |
| File interpretation and coverage | `importers.py`, `vcf.py`, `quality.py`, `panels.py`, `api/app.py`, E24 corrected report |
| Individual and batch prevalence | `prevalence.py`, `label_shift.py`, `score_upload`, audited catalogue rates, E10/E13 and statistics audit |
| Studies and intervals | `research.Reports`, `results/index.json`, E01–E34 and additional registered reports, G8 evaluation context |
| WHO agreement and calibration | `validation.py`, E33 and E34 JSON and CSV tables |
| Longitudinal and recurrence findings | `longitudinal.py`, `surveillance.py`, uploaded records and the illustrative longitudinal file |
| Scientific documentation | `documentation.py`, `eval/generate_docs.py`, Model card, Decisions and Results compendium |

Keep the existing FastAPI/Jinja architecture, local styles/scripts, and existing API/CLI contracts. The redesign mostly needs presentation-layer changes. Use small typed view-context builders only where existing routes lack display fields. Reuse `Predictor`, the `Archive`, `Reports`, the prevalence functions and actual warning codes. Data transformations for presentation must be transparent. Avoid implementing independent prediction logic in JavaScript.

1. **Lock scientific context first.** Record baseline replay responses, live fixture outputs, evaluation artifact hashes and current policy selection. Identify any inconsistencies in the interface's existing copies of numbers and explanations. Make the existing report registry the single source for performance summaries, thresholds and intervals. Keep standards and UI targets separate from measured results.
2. **Shared presentation layer.** Consolidate CSS tokens and common Jinja components in place. Centralise terminology and human-readable warning/role presentation, including safe missing values. Small changes to web view data should retain API fields and validate new form/query fields using the current input limits and ownership rules.
3. **Context integrity.** Carry input mode, batch ID, assay source, chosen/assumed prevalence, score context and policy source through the relevant views. Align preview and server computations, with server rendering as the authoritative fallback. Keep live and archive paths clearly identifiable even when recorded files are uploaded using the existing automatic replay matching.
4. **Reconcile documentation.** The original specification and older guides contain historical descriptions of the backbone and modifier features. The implemented policy, the newer audit records and deployed configuration determine the displayed context. Keep historic evaluations labelled. For example, E13's archived rounded-input scenario table and the current policy's exact ternary predictive values answer differently parameterised questions. Link each to its actual calculation. Research candidates and optional annotations keep their recorded status.

UI changes must retain current scientific artefacts, training and thresholds. Preserve the frozen catalogue/model hashes and saved OOF values. The current deployed policy, including the promoted modifier behaviour and VCF review safeguard, remains authoritative. New UI calculations must use saved observations or current input data. Do not invent missing replay reasons, simulated clinical truth, individual probability intervals, or new biological effects.

## 7. Implementation order and design gates

| Phase | Work | Gate |
| --- | --- | --- |
| A. Foundation | Review this plan, capture actual browser baseline in a working environment, pin scientific artefacts, agree reusable design tokens and wording. Create wireframes for Home, Result and Queue first. | Clear outcome hierarchy, modes, term definitions and exact source mapping reviewed. |
| B. Core analysis (P0) | Main shell, intake, examples, result, evidence cards, warnings, prevalence controls, coverage summary and error states. | R, S, U, low-evidence, VCF-review and replay cases all correctly rendered. Run `make verify` and record results. |
| C. Lab workflow (P0) | Queue summary, unresolved default, mode and batch continuity, reasons, filters, consistent scores/exports. | Upload-to-result-to-queue flow, privacy and export regression checks pass. |
| D. Evidence for the pitch (P0) | Study overview and archive navigation, validation comparison and calibration chart. | Every numerical value traced to a registered result. WHO target outcomes and laboratory performance are clearly distinguished. |
| E. Deeper workflow (P1) | Timeline, variant priorities, panel matrix, About glossary and model-card presentation, print styling. | Scientific interpretation reviewed and all existing functionality accessible. |
| F. Polish and readiness | Accessibility checks, responsive/layout review, usability sessions, offline rehearsal, update design documentation and demo instructions. | Full `make verify`, UI checks, accessibility and offline demonstration complete. |

Commit in small increments, follow the repository's CHANGELOG and PROGRESS convention, and stop at a scientific acceptance failure as required by `AGENTS.md`. If the planned work needs a change to the actual call policy or model, treat that as scientific work subject to the project's existing decision gates.

## 8. Verification and user testing

### Technical regression matrix

Use the existing tests, fixtures and current result files. Where assertions encode old layout details, update them to test semantic content and accessibility after confirming the data. Add focused UI regressions for issues the existing tests cannot detect.

- Known R (`Rv0678@141_ins_c`), unresolved `Rv0678@c-11a` and `pepQ@G197R`, low-evidence R, S with no retained core findings, mixed read support, distinct or absent carrier evidence, equivalent/ambiguous mutation spelling, modifier observations vs audited referral, catalogue evaluation error, unnameable VCF and assay-blind-spot cases.
- All upload formats, header-only/empty-profile handling as supported, file/row errors, duplicate accounting, ignored/outside-target rows, input limits, assay precedence and date parsing. Use the existing VCF and longitudinal demo fixtures.
- Live versus replay, no fabricated trace, immutable held-out calls and scores, prevalence identity and manual precedence, batch estimate validity, displayed values vs API/form responses, stable U ranking, all queue filters and export scope. Check a private upload cannot be reached from another browser session.
- E33 pass marks from the saved data, E34 calibration, E03 coverage and its three denominators, G8 intervals, E24 coverage and E12 frequency, and every report's availability. Check any unavailable value renders correctly. Verify claims, banner, headers, local assets and restrictive CSP. Compare model/catalogue/OOF hashes before and after.
- Desktop, laptop-sized viewport and mobile layouts, keyboard-only operation, focus visibility, screen-reader labels, zoom/reflow, colour contrast, chart data equivalents, reduced motion and no-network operation. Check important warnings are visible and readable.

### Comprehension goals (proposed, untested)

Run short think-aloud sessions with lab-facing users and people with no genomics background. Ask participants to perform the task first and explain what they saw in their own words. Record task completion, first action, confusion, time, and corrections.

| Task | Target for the redesigned interface |
| --- | --- |
| Reach a useful example from Home | First action is obvious and reachable within a few interactions. |
| Read the result | Identify the call and the reason within about ten seconds of opening the result. |
| Interpret the probability | Explain what changing the assumed resistance rate affects and correctly preserve the catalogue call in their explanation. |
| Interpret a variant card | Identify what the read fraction and carrier counts measure, why few carriers matter and how source enrichment affects interpretation. |
| Use the queue | Find the highest-ranked unresolved sample and return from its result to the same upload. |
| Explain validation | Distinguish the WHO catalogue reference from the lab reference and identify the missed criterion. |
| Handle missing evidence | Understand that absence of a variant, unknown coverage or a new DNA change can leave resistance uncertainty. |

Any misunderstanding that equates model probability with the final call, treats S as clearance, or promotes a retrospective metric into a clinical claim should trigger revision of the wording and visual hierarchy before the pitch.

## 9. Proposed pitch walkthrough

Use the actual app and included files, with clear live/replay labels. The narrative is an approximately five-minute demonstration, with full scientific detail available during questions.

1. **Problem and workflow.** Open Analyze samples. “Labs have DNA findings. Discern turns them into an interpretable catalogue flag or a request for laboratory confirmation, with the supporting evidence.” Point to the compact workflow diagram.
2. **A resistance finding.** Run the `141_ins_c` live example. Read the call, explain the insertion, show the contributing evidence and laboratory confirmation message.
3. **A useful abstention.** Run `c-11a`. Show the unresolved call and the two source cohorts' carrier counts. Explain why the model supplies an estimate while the catalogue leaves this finding unresolved. Move the lab resistance assumption and show the estimated probability and predictive values respond.
4. **Lab workflow.** Open `demo/jury_demo.csv`. Show the unresolved priorities, the explanation on a selected sample and the export. If time permits, use the visibly illustrative timeline to show how sequencing findings can be inspected across recorded visits.
5. **Scientific credibility.** Open Study results, point to the actual call/referral distribution and model ranking evidence. Open Validation for WHO agreement and the reliability plot, including the missed catalogue criterion. End with the research-use scope, evidence limitations, and local offline operation.

For a question about novelty, show the failed new-variant structure experiment. For a question about transfer across labs, use the cross-source and external cohort reports. For a question about reproduction, open the registered result, its supporting table and reproduction command. Do not substitute the illustrative sample walkthrough for the formal evaluation.

## 10. Definition of a successful redesign

- The first view conveys what Discern accepts, what it produces and how to begin.
- Every result has a readable actual call, explanation, relevant caveats, correctly labelled score and evidence at the point of interpretation.
- Laboratory and research tasks follow their own intuitive navigation paths with access to the complete technical detail.
- Useful visualisations answer concrete scientific questions and retain their true denominators and uncertainty.
- The offline app, existing functional paths and scientific acceptance checks pass, and new presentation tests and usability goals are checked before calling the design pitch-ready.

The next deliverable after this plan is the shared layout and wireframes for the three core workflow screens, followed by a tested implementation of those screens. This plan is the design specification for that work.
