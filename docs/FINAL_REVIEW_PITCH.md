# Discern — Final review presentation

**Research use only.** Five presenters, approximately 16 minutes 40 seconds in total. Each presenter has a target of 3 minutes 20 seconds, including the demonstration actions they narrate. Rehearse at a conversational pace and use the optional speaking points if a speaker finishes early. All demonstrations use bundled illustrative or archived samples.

## Presentation strategy

**Core message:** Discern connects TB sequencing findings to explainable bedaquiline resistance triage, prioritised laboratory testing, and accountable human review, entirely offline.

Tell one continuous story about a laboratory receiving two genetic findings: a catalogue resistance flag and an unresolved change. Carry those same examples through the result page, validation, saved laboratory queue and human review. This gives the audience a reason to stay interested in each successive feature.

| Presenter | Time | Focus | What the audience should remember |
| --- | --- | --- | --- |
| Member 1 | 0:00–3:20 | Problem, context, user and product positioning | Sequencing findings need interpretable, accountable decisions. |
| Member 2 | 3:20–6:40 | Biology, two-tier engine and live sample demonstration | Catalogue rules determine the system call. Model estimates help order unresolved samples. |
| Member 3 | 6:40–10:00 | Data, rigorous evaluation and scientific contributions | The tool's evidence is reproducible and its limitations are measured. |
| Member 4 | 10:00–13:20 | Laboratory workflow, security and audit demonstration | A sample can go from upload to accountable review and a signed-in user's report. |
| Member 5 | 13:20–16:40 | Accessibility, business model, future vision and closing | The research tool addresses a defined institutional user need and has a sustainable development pathway. |

### Final-review requirement coverage

The actual HackWith Aditya Phase-2 brief asks for a working end-to-end demo, including performance and automated test evidence. Distribute those requirements deliberately so the panel sees each one.

| Requirement | Presenter and demonstration | Evidence to have ready |
| --- | --- | --- |
| R1 — Offline variant input and prediction | Member 2: upload the demo profiles, show annotated variants and estimates. Show the separately timed 100-sample VCF run. | `demo/synthetic_100_samples.vcf`, `tests/test_vcf.py::test_100_sample_vcf_end_to_end_under_a_minute` |
| R2 — Validation and explainability | Members 2–3: contributing variants, review flags, measured WHO-v2 comparisons and the calibration plot. | `/validation`, E33, corrected E37, E34 |
| R3 — Review workflow and lab prioritisation | Member 4: ranked lab queue, reasoned human review, history, offline PDF. | `tests/test_lab_workflow.py`, encrypted storage test, report |
| R4 — Roles and genomic data protection | Member 4: technician versus reviewer/admin views, 403 refusal, audit event and isolated rate-limit test (429). | `tests/test_lab_security.py`, `tests/test_lab_storage.py`, admin audit log |
| R5 — Language, accessibility and onboarding | Member 5: switch to Telugu and Hindi, play the alert cue, phone-width layout, replay Guide. | `docs/I18N.md`, browser evidence, draft translation status |
| NFR — Performance, tests and startup | Members 2 and 5: timed VCF benchmark, end-to-end test, acceptance verifier and local start script. | `serve.ps1`, `make verify`, recorded software checks. Measure the benchmark on the demo laptop and disclose any unverified coverage or clean-machine setup. |

Source: [Official Phase-2 requirements](../HWA26-WFWG_Phase2_Requirements.pdf). The brief also requests the final tagged repository, run instructions/architecture diagram, test evidence and a short demo video. These are submission items distinct from the oral presentation.

### Suggested visual sequence

Use the landing page and live app as the primary visuals. If using slides, prepare only the following short supporting slides. Put the source in a small, readable footer.

| Visual | Contents |
| --- | --- |
| Title / problem | Discern logo, bedaquiline, the sequence interpretation bottleneck, WHO burden context. |
| System flow | Reported DNA variants → catalogue and explicit review rules → system R/S/U call. A parallel calibrated model → local prevalence estimate and unresolved-case ranking. Human reviewer → separate recorded decision. |
| Two sample results | Live `DEMO-R1` and `DEMO-U1` from the same example file. Show the system call, evidence and prevalence control. |
| Evaluation | One short table separating WHO-v2 agreement, lab-phenotype performance and model ranking. Show the full validation page for intervals. |
| Why uncertainty matters | Source-confounding example for `c-11a`, the invisible-resistance limit, and the rule trade-off. |
| Lab workflow | Uploaded sample → priority queue → reviewer decision → PDF → audit history. |
| Inclusive interface / business model / future | English, Telugu and Hindi, alert cues, phone layout, guide. A compact customer, value, revenue and adoption slide, followed by the validation and expansion pathway. |

Use this diagram for the technical speaker's slide if a slide is needed.

```mermaid
flowchart LR
    A[Reported TB variants] --> B[Validate and annotate findings]
    B --> C[Catalogue and applicable rules]
    B --> D[Calibrated ranking model]
    C --> E[System call R / S / U]
    D --> F[Probability at assumed local prevalence]
    E --> G[Variant evidence and warnings]
    F --> G
    G --> H[Lab-test priority queue]
    H --> I[Authorised human review]
    I --> J[Separate recorded decision and report]
    J --> K[Audit history]
```

## Member 1 — The problem and product vision (0:00–3:20)

**Visual:** landing page or a single introductory slide. Begin with the problem before naming technical features.

### Spoken script

Imagine a tuberculosis laboratory receiving two sequencing reports. Both contain changes in a gene associated with resistance to bedaquiline. One change has substantial supporting evidence. The other has uncertain evidence. The laboratory needs to know how to interpret these findings and which sample requires further investigation first. That is the problem our team set out to address with Discern.

Tuberculosis remains a significant global health challenge. According to the WHO Global Tuberculosis Report 2026, an estimated 10.6 million people developed TB in 2025. Around 370,000 people developed rifampicin-resistant TB that year. That second figure describes a broader category of drug-resistant tuberculosis. Bedaquiline is one of the important medicines used in modern drug-resistant TB regimens, so understanding resistance to it is a valuable and focused problem.

The challenge begins at the laboratory. Phenotypic drug-susceptibility testing measures whether the bacterium grows in the presence of a drug. It requires time, equipment and expertise. DNA sequencing provides genetic findings which can help interpret resistance, but the relationship between an individual DNA change and the laboratory outcome can be uncertain. Some mutations are well documented, some are rare, and different study populations may produce very different observations.

There are already strong tools in this area. The WHO mutation catalogue is an established reference for genetic resistance interpretation, while tools such as TB-Profiler process sequencing data. We build on these efforts, and our contribution is to connect bedaquiline-specific interpretation with uncertainty, understandable evidence, prioritisation and a review workflow.

Discern accepts a reported variant profile from a sequencing pipeline or supported laboratory export. It returns three possible system interpretations: Resistant, Susceptible, or Send for lab test. It also explains the genetic evidence, exposes relevant limitations and gives unresolved samples a priority for further review.

The user we have designed for is a laboratory team. A technician uploads samples, a reviewer evaluates the findings, and an administrator manages access and audit history. The workspace operates offline, which makes it practical to explore in a locally controlled environment. Laboratory confirmation remains essential and the product is clearly presented as a research-use tool.

Our design is built around the decision a user needs to make after receiving sequencing findings. The strongest result is a clear, traceable interpretation, and uncertain findings remain visible for investigation. Today we will follow a sample from upload through its scientific evidence, show how we tested our approach, then demonstrate the reviewed and audited laboratory workflow.

The final review has several parts, because a usable laboratory tool needs input handling, measured evaluation, a reliable workflow, and a clear interface together. Our team has organised this presentation in that same order.

**Handoff:** “To understand why Discern can explain a result, let's look at the biology behind its interpretation and see the system in action.”

**Sources:** [WHO Global TB Report 2026](https://www.who.int/publications/i/item/9789240126480), [WHO RR-TB burden](https://www.who.int/teams/global-programme-on-tuberculosis-and-lung-health/tb-reports/global-tuberculosis-report-2026/tb-disease-burden/1-3-drug-resistant-tb), [WHO phenotypic and genotypic testing](https://tbksp.who.int/en/node/3108), [WHO TB catalogue v2](https://www.who.int/publications/i/item/9789240082410), [TB-Profiler](https://tbdr.lshtm.ac.uk/), [Adlard et al., published catalogue approach](https://pmc.ncbi.nlm.nih.gov/articles/PMC12177157/pdf/). The global burden figures are external context, separate from Discern's study cohort.

**If time remains:** WHO's drug-resistance surveillance chapter notes that country-level data coverage for medicines including bedaquiline is much more limited than for rifampicin. That is another reason for our focus on bedaquiline and reproducible investigation of the available evidence.

## Member 2 — Scientific architecture and live prediction (3:20–6:40)

**Visual:** one simple schematic, then the live app. Use the same uploaded batch for the later workflow demonstration.

### Spoken script

Discern examines five bedaquiline-relevant genes. Three provide our core mutation evidence: Rv0678, atpE and pepQ. Bedaquiline targets the ATP synthase system used by the bacterium to produce energy, and atpE is associated with that target. Rv0678 regulates a pump involved in exporting compounds from the cell. Changes in the pump-related genes mmpL5 and mmpS5 can provide additional context. This is important because the effect of a genetic finding can depend on other findings and their evidence.

We implemented two different functions. The first applies our frozen, data-derived catalogue with explicit interpretation rules and a carefully bounded modifier safeguard. The second is a calibrated logistic regression model. It uses individual variants, categories of genetic changes, reported allele fractions and a gene interaction feature. An allele fraction is simply the proportion of reported DNA reads supporting a change.

The catalogue and applicable rules produce the system call. The statistical model estimates resistance probability, supplies a ranking for unresolved cases and can flag a strong disagreement. This separation means that a reviewer can trace a call to the reported genetic findings while using the model's estimate for prioritisation.

**[Show the completed 100-sample VCF timing check briefly.]** The application runs on a CPU laptop with a bundled reference and model. Our timed VCF integration test checks the requested batch size and time budget through the actual upload route. Point out the measured status from today's rehearsal.

**[Live: upload `demo/jury_demo.csv` or the prepared equivalent, open `DEMO-R1`.]**

Here is a reported Rv0678 insertion. It receives a Resistant catalogue flag. The page retains the exact mutation, shows how much read support it has, and provides evidence from previous samples, along with warnings. That gives the reviewer an interpretation linked to actual observations.

**[Live: return to the batch, open `DEMO-U1`.]**

Now this upstream change, called c-11a, receives Send for lab test. Previous evidence includes 147 carriers, but the sources differ considerably. A pooled count alone would miss that context. The statistical estimate is relatively low, and the system still retains the referral. This makes the uncertainty explicit. Unknown variants are flagged, and verified loss-of-function expert-rule calls have a separate notice when the rule applies.

**[Live: expand the resistance-rate estimates and move the slider from 7% to 2%.]**

The estimated resistance rate in a laboratory also matters. The slider adjusts the live model probability and calculated population predictive values using the assumed local prevalence. Notice that the system call stays the same. A resistance flag in a low-prevalence population requires particularly careful interpretation. The initial prevalence is a placeholder for the laboratory to replace.

The scientific method and the interface are connected here. We preserve the variant, explain the system interpretation and show an estimate that reflects the user's assumptions. Next, we will demonstrate what the archived evaluations actually tell us about the reliability of these different outputs.

**Handoff:** “We have shown what a sample result looks like. Now let us show how we evaluated the system against a catalogue and against actual laboratory findings.”

**Sources:** [E12 evidence cards](../results/approaches/priority_list/e12_variant_priority/evidence_cards.csv), [prediction engine](../src/discern/decision.py), [feature evaluation E05](../results/models/lr_model/e05_ablation/results.json), [prevalence evaluation E10](../results/approaches/prevalence_correction/e10_prevalence_shift/results.json), [resistance mechanism study](https://pubmed.ncbi.nlm.nih.gov/37003285/), [WHO catalogue v3 interpretation context](https://www.who.int/publications/i/item/9789240124653). The live prevalence display uses the archived catalogue rate inputs. E37 separately evaluates the currently enabled expert rule.

**If time remains:** In the archived feature ablation, ROC AUC was about 0.79 with the individual variant vocabulary alone, compared with about 0.91 for the full feature representation. Raising the read-support floor to 75% reduced it to about 0.80. This supports the value of the chosen features and lower-fraction findings in the evaluated cohort. Use the E05 chart or table.

## Member 3 — Validation and original scientific contributions (6:40–10:00)

**Visual:** Study results, Validation, and a compact comparison slide. This speaker owns all headline performance numbers. Others should avoid repeating them.

### Spoken script

Our evaluation uses 11,868 public TB isolates, including 866 with recorded bedaquiline resistance, from the CRyPTIC and NICD studies. We grouped repeated samples by patient during cross-validation. Catalogue construction, model training and probability calibration were performed within the training folds, so the held-out patients could provide a meaningful evaluation. Our replay mode also preserves the original held-out predictions.

**[Show Study results, E03 and E04.]**

The original data-derived catalogue assigned a firm R or S call to about 94% of the held-out isolates. Among those firm calls, sensitivity was about 79% and specificity about 98%. The study also recorded 661 referrals, including 206 isolates that were resistant in the laboratory. Sensitivity tells us the fraction of resistant cases detected, and specificity tells us the fraction of susceptible cases correctly identified. The referral count is important context for those firm-call figures.

The model's ROC AUC was about 0.91, measuring its ranking ability across thresholds. **[Show the reliability plot at `/validation#cal-heading`.]** Its pooled calibration error, the average gap between predicted and observed rates, was 0.0075 in the archived evaluation. Points near the diagonal show close agreement. We also found much larger calibration errors in individual sources, so local prevalence and laboratory differences remain important.

**[Show Validation at-a-glance table, E33 and E37.]**

During Phase 2 we investigated a gap in the catalogue's agreement with WHO v2. We traced it largely to rare gene-disrupting variants covered by WHO's expert rules. The current build includes an explicitly labelled rule for verified qualifying frameshifts and stops where our catalogue has an unresolved grade. On held-out patients, the corrected rule achieved about 97.5% sensitivity and 96.3% specificity in agreement with the WHO catalogue. Against actual laboratory results, sensitivity with referrals counted as missed increased from about 60% to 70%. Only eight of the 36 additional resistance flags in the unselected CRyPTIC source were laboratory-resistant, so the rule missed our stricter confirmation gate. We retain the warning and human review. External WHO-agreement specificity remained below the target at about 78.5%.

Our deeper experiments identified source confounding, where mixing very different patient populations can distort the apparent association of a variant. We investigated a source-adjusted model and tested structural and alternative machine-learning features. Experimental candidates that missed the registered model-promotion criteria were kept outside the default scoring model.

One important finding is that 137 of the 866 resistant isolates had no retained core-gene variant. This establishes a real limitation for this input scope. We also evaluated a separate, non-overlapping cohort of 792 isolates, with only 35 resistant, so its uncertainty is substantial. Reproduction and honest failure reporting are part of our scientific contribution.

**Handoff:** “The scientific evaluation gives us an interpretation and its limitations. The next step is ensuring the laboratory can act on that information in a controlled, accountable workflow.”

**Sources:** [E01](../results/approaches/data_prep/e01_prep/results.json), [E03](../results/approaches/catalogue/e03_s1_catalogue_cv/results.json), [E04](../results/models/lr_model/e04_s1_patient_cv/results.json), [E33](../results/approaches/who_agreement/e33_who_agreement/results.json), [E34](../results/approaches/calibration/e34_calibration/results.json), [E37 corrected comparison](../results/approaches/who_agreement/e37_lof_rule/candidates.csv), [E37 gates](../results/approaches/who_agreement/e37_lof_rule/results.json), [D032 current policy](DECISIONS.md), [E38](../results/approaches/source_confounding/e38_error_anatomy/results.json), [E41](../results/approaches/source_confounding/e41_source_adjusted_live/results.json), [external KM](../results/approaches/external_km/e_km_validation/results.json), [G8 intervals and invisible resistance](../results/approaches/research_archive/g8_evaluation_context/results.json).

**If time remains:** Show the historical novel-variant structure test. Its region-plus-structure ROC AUC was about 0.55. This supports our decision to avoid promising general prediction for previously unseen missense variants. Also mention that the external cohort has undocumented assay and critical concentration. The WHO comparator may share public data with our training source, so agreement is not proof of clinical accuracy. [E08](../results/models/structure_test/e08_novel_variant/results.json)

## Member 4 — Laboratory workflow and accountability (10:00–13:20)

**Visual:** same batch, Lab workspace, a sample review, PDF and admin audit log. The live demo must be performed using illustrative sample IDs only.

### Spoken script

The research algorithm becomes more useful when a laboratory can manage many samples and document what happens to them. We built the laboratory workspace around that practical workflow.

**[Show the Review queue for the uploaded jury demo.]**

The technician can upload a supported CSV, TSV, TB-Profiler JSON, VCF or compressed VCF file. Discern checks the submitted format, reports problematic rows, and converts recognised variants to a consistent representation. Where a target-gene VCF finding cannot be safely named, the profile is referred for review. We also support checking the configured sequencing panel so a reviewer can see which target genes are included and which are outside the test.

This batch contains several kinds of result. The unresolved samples appear first, ordered by their estimated resistance probabilities. The technician can open an individual result and review the evidence. The ranked list supports planning within available laboratory testing capacity.

**[Show the same sample in a pre-signed-in technician window, then switch to the reviewer window and open Lab workspace → `DEMO-R2` or the illustrative low-evidence case. The technician has no review form. Pre-run the endpoint's 403 test to verify the permission.]**

The samples from a signed-in upload are also saved in the local laboratory workspace. We separate the system interpretation from the human review decision. Here, a reviewer can accept the system's result or choose an override, with a mandatory reason. Let's demonstrate a cautious illustrative override of this low-evidence resistance flag to Send for lab test. The system's original call remains recorded. The human decision and reason become part of the review history.

**[Select Override → Send for lab test, enter “Illustrative review: request confirmation of the limited carrier evidence”, save. Show review history, then download the lab report PDF.]**

The report is generated offline and includes the system call, reviewer decision, contributing variants, warnings, probability context, versions and review history. This is useful for handing the research result to another authorised team member.

We also considered sensitive laboratory data. Access is organised into technician, reviewer and administrator roles, enforced by the server. Passwords are hashed, genomic and review fields are encrypted in local storage using authenticated encryption, and input validation and rate limits protect the endpoints. The access restrictions are enforced even when a user manually requests a restricted page. Our isolated security test also exercises a rate-limit refusal and the recovery afterwards.

**[Show the admin Audit log, filter to the review action and show the corresponding event.]**

The audit history records critical actions, including review decisions and report generation. The entries are cryptographically chained, and review and audit records are committed together. This supports accountability when a person changes a research interpretation. These controls form a tested local research security layer, with further security assurance required for subsequent deployment.

**Handoff:** “We have followed a sample from sequencing findings through a documented human review. Our final speaker will show how we make that workflow accessible and where Discern can go next.”

**Sources:** [Security and lab workspace](SECURITY.md), [D034–D037 decision records](DECISIONS.md), [Lab routes](../src/discern/lab/routes.py), [lab sample template](../src/discern/ui/templates/lab_sample.html), [latest software verification](PROGRESS.md), [corrected panel coverage](../results/approaches/panel_audit/e24_distinct_isolate_coverage/results.json). WHO implementation guidance identifies quality assurance, readable reporting, confidentiality and workforce training as practical needs for sequencing programmes. [WHO NGS implementation guidance](https://tbksp.who.int/en/node/3156)

**If time remains:** Show the Variant priorities page. The golden held-out catalogue's referrals included 332 distinct variant sets, and the top ten sets covered about 34% of those referred isolates. This is a retrospective research-priority view. The live specimen queue remains ordered by model probability. [E12](../results/approaches/priority_list/e12_variant_priority/results.json)

## Member 5 — Inclusive design, business model and future (13:20–16:40)

**Visual:** language switch, a result with alert cues, first-run Guide, small-screen view, business model slide and closing. Allow approximately one minute for accessibility, one minute for the business model and the remaining time for future development and the closing.

### Spoken script

A scientific interpretation needs to be understandable to the person using it. We designed Discern around a clear laboratory workflow, with support for users from different technical and language backgrounds.

**[Switch the working interface from English to Telugu, then Hindi if time permits.]**

Our main laboratory screens are available in English, Telugu and Hindi. Each call has a word, colour and icon, and technical identifiers remain standard across languages. Detailed study pages retain English content, and the draft translations require native-speaker review.

**[Open a sample result, press Play sound, then return to English.]**

The audible cue includes a local buzzer and speech using an available device voice. The first-run Guide explains the workflow and can be replayed. We also support narrow phone-width layouts, with documented automated accessibility and layout checks.

**[Show the saved verifier output briefly, then the business model slide.]** The interface, model files and evaluation archive operate locally. Our registered baseline acceptance checks passed, and we have end-to-end workflow tests.

Our proposed business model is institutional. Our initial customers would be TB reference laboratories, university research centres and sequencing facilities already generating variant data. Public-health programmes and laboratory networks could become implementation partners after independent evaluation. The daily users are technicians and reviewers, and the institution would be the buyer.

We would keep the research core openly accessible and develop sustainable revenue through optional on-premises installation, staff training, laboratory-system integration, maintenance and verified update support. Research grants and institutional partnerships could support the required validation. This is a proposed model, and our first pilot would measure adoption, workflow completion and willingness to pay for support. We would ask laboratory teams to evaluate how long it takes to interpret and review a submitted profile, how readily they understand the warnings and whether they return to the workspace for further samples. Their experience, along with independently evaluated scientific results, would inform the decision to expand.

Our first goal is to evaluate Discern with independent laboratory partners and collect verified outcomes for review. We would then compare and version the expanded WHO mutation catalogue, released in 2026. With individually evaluated evidence, we could extend Discern to additional TB drugs and conduct research on laboratory-test prioritisation and aggregate resistance patterns.

**[Close on landing page or the final slide.]**

The contribution of our team is a working offline research system that connects DNA findings to understandable evidence, a triage interpretation, a prioritised testing queue and accountable human review. Our aim is to help laboratories use genomic information effectively and investigate uncertainty responsibly, with a sustainable path towards independent evaluation and wider adoption. Thank you.

**Sources:** [Languages, alerts, guide and accessibility](I18N.md), [verification history](PROGRESS.md), [model card](MODEL_CARD.md), [WHO catalogue third edition](https://www.who.int/publications/i/item/9789240124653), [WHO implementation manual](https://www.who.int/publications/i/item/9789240078079), [WHO policies, budgeting and planning](https://tbksp.who.int/en/node/3134), [India NTEP laboratory network training material](https://tbcindia.mohfw.gov.in/wp-content/uploads/2023/05/NTEPTrainingModules1to4.pdf#page=80). Institutional adoption, pricing, revenue and prospective impact are hypotheses for future evaluation.

**If time remains:** Open the illustrative patient timeline, where observed fractions of reported variants can be examined over dated visits. Explain that the fraction describes sequencing reads and that tracking changes over time can support review. It cannot establish clone composition or treatment outcomes by itself. [Timeline example](../demo/longitudinal_example.csv)

## What makes Discern stand out

Build the novelty claim around the combination of features, independent evaluation and the team's scientific investigations. Catalogue methods, sequencing pipelines, loss-of-function interpretation and the underlying biological mechanisms have published prior art.

| Differentiator | What the team actually built or investigated | Evidence / qualification |
| --- | --- | --- |
| Evidence-based three-way triage and ranking | Data-derived catalogue, explicit applicable rules, calibrated model and separate U priority queue. | E03/E04 and E37. The ranking model never changes the system call. |
| Context-aware sequence interpretation | Variant normalisation, read fractions, gene-level features, modifier safeguard, variant role trace, configurable assay audit and unnameable-VCF referral. | E05 feature ablations, corrected E24 panel evaluation, Verify v3 audit; nominal panel coverage differs from measured callability. |
| Laboratory prevalence and uncertainty | Local-rate adjustment, PPV/NPV estimates, carrier counts, per-source evidence, warnings and batch prevalence estimation with fallbacks. | E10/E13/E34 and prevalence audit. E10 uses known target prevalence retrospectively. Batch estimates depend on label-shift assumptions. |
| Scientific investigation of failure modes | Rule-gap diagnosis, source confounding, novel-variant tests, mechanism features, calibration and alternative-model evaluations. | E08, E25–E32, E35–E41. Preserve negative results and promotion-gate decisions. |
| Human review and local security | Persistent local lab workspace, separate reviewer decision, PDF, role enforcement, encryption of sensitive fields and audit chain. | D034–D037 and [Security](SECURITY.md). This is a local research security layer. |
| Accessible product workflow | Main screens in three languages, icons and words, audibly distinct call cues, replayable guide, responsive interface. | [I18N](I18N.md) and recorded browser verification. Native-speaker and real-user accessibility review remain future work. |

## Business model analysis — one slide and mentor Q&A

**Proposed model:** institution-to-institution (B2B/B2G), open research software plus paid implementation and support services. The existing research core and its offline workflow provide the starting product. The business analysis is a hypothesis, with demand and willingness to pay to be tested through pilots.

| Business model element | Discern's proposed approach |
| --- | --- |
| Target users | TB reference-lab technicians, microbiologists, reviewers and bioinformatics researchers. |
| Initial customer | Sequencing-capable reference laboratories and academic TB research centres that already receive variant profiles and have access to phenotypic confirmation. |
| Buyer and decision-maker | Lab director, research institution or public-health programme. Clinical and laboratory experts assess evidence, while IT and procurement teams evaluate installation and support. |
| Value proposition | An offline, transparent bedaquiline review workflow with evidence, model estimates, referral prioritisation, reports and an auditable human decision trail. |
| Revenue hypothesis | Optional one-time installation and integration projects. Annual institution-level service contracts for maintenance, training, technical support and reviewed, versioned updates. Research grants and funded collaborations for independent evaluation. |
| Delivery | Local installation on the institution's computer or controlled server. Supply reviewed offline update packages. Partner with sequencing providers and laboratory-information-system integrators for compatible interfaces. |
| Key costs | Software maintenance and scientific validation, secure packaging, data quality assurance, language review, integrations, support and staff training. |
| Distribution and partnerships | Demonstrate with university/reference-lab collaborators, pursue supervised research pilots, gather independent evidence and institutional feedback, then explore wider laboratory-network procurement. |
| Differentiation | Complement the WHO mutation reference, upstream tools such as TB-Profiler, and existing lab information systems. Focus on the complete bedaquiline interpretation and review workflow. |

WHO implementation guidance explicitly identifies staff training, software support and maintenance, data management, reporting and quality assurance among sequencing programme needs. India's NTEP documentation also describes intermediate and national reference laboratories as part of the TB laboratory network. These are reasons to explore institutional partnerships, with actual demand for Discern to be evaluated. [WHO implementation guidance](https://tbksp.who.int/en/node/3156) · [WHO budgeting guidance](https://tbksp.who.int/en/node/3134) · [NTEP laboratory services training document](https://tbcindia.mohfw.gov.in/wp-content/uploads/2023/05/NTEPTrainingModules1to4.pdf#page=80)

### Market opportunity and validation plan

- **Total addressable market (TAM):** count eligible sequencing-capable TB research/reference labs across intended markets and multiply by an independently tested annual institutional support value. Obtain a real site inventory and customer interviews before estimating revenue.
- **Serviceable market (SAM):** identify institutions working with bedaquiline-relevant sequencing findings, laboratory confirmation and supported local installations.
- **Initial obtainable market (SOM):** reference-lab and university pilot partners within the team's practical support capacity, subject to validated demand, procurement and applicable requirements.
- **First pilot:** seek a supervised research collaboration, agree an evaluation protocol and measure time from submitted profile to reviewed report, review completion, quality flags, prioritisation usability, independent performance, repeat use and willingness to pay for implementation support.
- **Scale decision:** proceed only with demonstrated utility, scientific evaluation, institutional feedback, reliable packaging and appropriate data protection. Develop multi-drug plugins individually as evidence becomes available.

Market size, prices, contracts, customer adoption and economic impact are currently unmeasured. The plan deliberately avoids financial projections based on TB case counts. Research collaboration and funded development precede broader institutional service offerings.

### Suggested business model slide

Four blocks with a simple arrow from pilot to institutional rollout:

| **Customers** | **Value** | **Revenue (proposed)** | **Adoption path** |
| --- | --- | --- | --- |
| TB reference labs, research centres and sequencing facilities | Explainable triage, priority queue, local review and reports | Optional deployment, integration, training, maintenance and support | Research pilot → independent evaluation → institutional support agreement → individually validated drug expansion |

### Short answer if the mentor asks about monetisation

“Discern follows a proposed institutional model. The research core would remain openly accessible, and reference laboratories and research institutions could pay for local deployment, integration, training and annual maintenance support. We would begin with funded research partnerships and measured laboratory pilots, then expand based on independently validated results and demonstrated institutional demand.”

## Numbers to keep on the evidence slide and for questions

All Discern scientific figures below are drawn from the registered result files or their associated evaluation tables. The approximations are for spoken delivery. Show the exact figures and their denominators on the actual Validation and Study results pages.

| Metric or outcome | Value | Correct interpretation and source |
| --- | --- | --- |
| Development cohort | 11,868 isolates, 866 resistant, 11,611 distinct patients | [E01](../results/approaches/data_prep/e01_prep/results.json), mixed CRyPTIC and NICD |
| Original catalogue, patient-grouped held-out | 94.4% firm-call coverage, 79.24% sensitivity, 98.35% specificity | Sensitivity/specificity among **firm R/S calls**. 661 U, 206 lab-resistant. [E03](../results/approaches/catalogue/e03_s1_catalogue_cv/results.json) |
| Original catalogue intervals | Sensitivity 75.96–82.43%, specificity 98.10–98.58% | Patient bootstrap of saved predictions, 95% intervals. [G8](../results/approaches/research_archive/g8_evaluation_context/results.json) |
| Original catalogue, U as missed | 60.39% sensitivity | Across all lab-resistant isolates, treating referral as S for this metric. [E03](../results/approaches/catalogue/e03_s1_catalogue_cv/results.json) |
| Current expert-rule evaluation (C3) | 547 U, 70.09% lab sensitivity when U as S, 81.58% sensitivity and 98.07% specificity among firm calls | Corrected retrospective comparison of the enabled rule, separate from historical E03 and replay. [E37 CSV](../results/approaches/who_agreement/e37_lof_rule/candidates.csv) |
| R2 held-out WHO v2 agreement, catalogue only | 83.01% sensitivity, 96.27% specificity, primary target missed | WHO call is the reference, WHO U excluded, Discern U disagreement. Primary allele fraction cut 0.75. [E33](../results/approaches/who_agreement/e33_who_agreement/results.json) |
| R2 held-out WHO v2 agreement, catalogue plus rule | 97.54% sensitivity, 96.27% specificity, primary target met | Corrected E37: the rule is enabled in the current config by D032. External agreement about 92.9% and 78.5%, so external specificity missed the target. [E37 CSV](../results/approaches/who_agreement/e37_lof_rule/candidates.csv) |
| R2 held-out WHO v2 agreement, binary risk flag | 99.82% sensitivity, 96.65% specificity | Evaluation-only binary model output. [E33](../results/approaches/who_agreement/e33_who_agreement/results.json) |
| Expert rule added flags in CRyPTIC | 8 of 36 lab-resistant; stricter 80% added-R evidence gate failed | [E37](../results/approaches/who_agreement/e37_lof_rule/results.json), D032. Disclose if explaining rule adoption. |
| Model ROC AUC | 0.9085, average precision 0.6836 | Patient-grouped held-out ranking performance, not call accuracy. [E04](../results/models/lr_model/e04_s1_patient_cv/results.json) |
| Calibration | Pooled ECE 0.0075; CRyPTIC 0.0295; NICD 0.2733 | [E34](../results/approaches/calibration/e34_calibration/results.json). Pooled calibration at training prevalence, source behaviour differs. |
| External cohort | 792, 35 lab-resistant, model ROC AUC 0.8682 | Separate non-overlapping KM cohort, weak precision due to small resistant group and unrecorded assay/cutoff. [KM](../results/approaches/external_km/e_km_validation/results.json) |
| Invisible resistance | 137 of 866 resistant isolates | No retained core-gene variant. [G8](../results/approaches/research_archive/g8_evaluation_context/results.json) |
| Novel-variant structure test | ROC AUC 0.5467 with region + structure | Negative registered baseline result. Other biophysical analyses exploratory and unshipped. [E08](../results/models/structure_test/e08_novel_variant/results.json) |
| Variant-priority concentration | 332 distinct sets among 661 U; 34.34% covered by ten sets | [E12](../results/approaches/priority_list/e12_variant_priority/results.json). Historical frequency, no measured test savings. |
| Source-adjusted model candidate | S1 AUC 0.9021, KM AUC 0.8657; promotion gate missed | Kept off in current config. [E41](../results/approaches/source_confounding/e41_source_adjusted_live/results.json) |

### Important distinctions during the demo

- The current live system includes the loss-of-function expert rule (`lof_expert_rule: true`). Its qualifying R flags carry a rule warning. The historical replay and E03 evaluation preserve the original catalogue-only calls. E37 measures the rule separately. The expert rule missed the stricter G4 gate; D032 records the deliberate decision to enable it.
- Human reviewer decisions are stored separately. Machine-learning probabilities never change a system call. Reviewers can record an override in the lab workspace with a reason.
- A WHO-v2 agreement rate measures concordance with that reference catalogue. Lab-phenotype performance is the comparison with observed drug-susceptibility results. WHO v3 is future work.
- A model's AUC measures how it orders cases. PPV/NPV are population-level estimates under an assumed prevalence and policy. On the current result page the predictive values use archived catalogue rates, so do not quote them as measured E37 performance. The sample probability is a separate model estimate.
- A carrier count is a historical observation, with cohort selection and uncertainty. The c-11a evidence counts for all carriers (38 of 147) and the smaller historical referred set (9 of 102) refer to different populations. E38's c-11a-alone source analysis is a different subset again.
- The synthetic fixtures and jury demo test or illustrate software behaviour. Formal scientific performance comes from held-out and external evaluations. The verification command checks registered saved tolerances, rather than retraining the science on demand.
- Lab-assisted triage is our intended research use. Independent prospective clinical evaluation, real-world impact and country-specific performance require separate evidence.

## Likely panel questions and concise answers

| Question | Answer |
| --- | --- |
| What is your actual novelty? | We integrate a bedaquiline-specific catalogue and calibrated ranking model with explicit uncertainty, evidence per variant, local prevalence interpretation and a complete offline human-review workflow. We also systematically evaluate failure modes such as source confounding and unusual variants. The underlying catalogue methods and biology build on published work. |
| Why bedaquiline specifically? | It is an important component of drug-resistant TB regimens, and its genetic interpretation is challenging because resistance mechanisms are heterogeneous and many mutations have limited evidence. |
| How is this different from TB-Profiler and WHO? | WHO supplies a standard mutation reference, and tools such as TB-Profiler provide sequencing-based resistance profiling. Discern accepts reported variants, including supported TB-Profiler output, and focuses on evidence interpretation, calibrated probability, laboratory referral prioritisation and accountable review for bedaquiline. |
| Why use logistic regression? | It is suitable for a compact, interpretable feature set and supports calibrated probabilities. We evaluated alternatives including tree models, SVMs and tuned models under registered promotion criteria. Our deployed scoring model is the selected calibrated logistic regression. |
| Did you achieve the 90% requirement? | For held-out agreement with WHO v2 under the stated cut and exclusion rules, the enabled expert-rule output achieved approximately 97.5% sensitivity and 96.3% specificity. It was evaluated separately from the original catalogue. External specificity remained below the target, and these are WHO-concordance figures. |
| What is the actual laboratory accuracy? | The historical catalogue's firm-call sensitivity was about 79% and specificity about 98%, with 661 referrals. The current expert-rule evaluation has about 70% all-resistant sensitivity when referrals count as missed. The external and source-specific results show the limits. |
| Why does the rule add some false resistance flags? | The WHO-style loss-of-function rule captures qualifying gene-disrupting findings left unresolved by the catalogue. Only 8 of the 36 additional R flags in CRyPTIC were lab-resistant, so the rule missed our stricter evidence gate. The build labels rule-based calls and requires laboratory confirmation. |
| How do you handle an unknown mutation? | We flag absent carrier evidence and refer unresolved changes. Explicit verified expert-rule cases are separately labelled. Unverifiable names and difficult VCF findings are referred for review. Our novel-variant experiments did not establish a general predictive capability. |
| Can the model overrule a catalogue call? | The model supplies probability, priority and disagreement alerts. The catalogue and applicable rules determine the system call. A separate authorised human reviewer may document an override. |
| Why is prevalence adjustable? | Predictive values depend on resistance frequency in the population. We adjust the calibrated score by odds and display expected group-level values at the entered assumption, while retaining the system call. |
| Why are there false negatives? | Our archive contains 137 resistant isolates without a retained core variant. DNA profiles limited to these loci leave biological information unseen. |
| What did you discover about source confounding? | In E38, for isolates with c-11a alone, CRyPTIC had 0 resistant of 57, NICD had 9 of 45 and KM had 2 of 130. The source baseline frequencies differ greatly. Mixing sources can alter apparent mutation associations. We tested a source-adjusted model, but it did not meet the registered promotion criteria. |
| Does the tool work for Indian patients? | We have built multilingual access suitable for local evaluation, but India-specific sensitivity remains unestablished. Independent local lab evaluation is an important next step. |
| Can you claim clinical validation or savings? | Discern is a research-use triage system with retrospective and non-overlapping cohort evidence. A prospective laboratory study would need to measure workflow impact and clinical performance. |
| Is everything secure? | Sensitive genomic and review fields are encrypted at rest, passwords hashed, server roles enforced and critical actions audited. It is a tested local security design. Deployment needs further review of transport security, key management, backup and operating procedures. |
| What is your next upgrade? | We would prioritise independent lab evaluation, reviewed laboratory-confirmed evidence collection, then a versioned WHO v3 comparison and separately evaluated additional TB drugs. |
| Who pays for Discern? | The proposed buyers are reference-lab institutions, university research centres and public-health programmes. Support contracts would fund deployment, training, integration and maintenance while the research core stays openly accessible. Demand remains to be tested. |
| Why would a lab pay if the catalogue is public? | The proposed paid offering is the institutional implementation service, including workflow integration, deployment, staff support and maintained updates. The catalogue and scientific results remain transparent. |
| How will you enter the market? | Start with collaborative research pilots in sequencing-capable reference labs, collect independent performance and workflow evidence, validate willingness to pay, then pursue institutional partnerships and procurement. |
| How big is your market? | Our addressable users are labs equipped for genomic TB research and confirmatory testing. We would size the market bottom-up using a verified eligible-site inventory and tested institutional contract values. We have not yet established a defensible revenue estimate. |

## Rehearsal and live-demo runbook

**Before the review, assign one laptop operator and one timer.** Each presenter controls a specific part of the live app through a rehearsed handoff. Keep the scientific slides and example CSV in local folders.

1. Use the team's working Python environment with installed dependencies and existing security configuration. Start Discern with `serve.ps1` or `make app`; open `http://127.0.0.1:8000`. The public landing page appears first. Sign in using a reviewer or admin session for the complete workflow and study pages. Keep credentials and key files off the projected screen. Prepare a technician session in a separate browser context if demonstrating role restrictions.
2. Recheck the configuration and Validation page for the active expert-rule and source-adjusted-model modes. The checked-out config has the expert rule enabled and source-adjusted model disabled. Run `python eval/verify.py` in a separate terminal. It returned `14/14 acceptance tests passed` during preparation on 2026-12-20. The latest full-suite result recorded in PROGRESS is 675 passing tests from the intake/admin refinement. The local interpreter used to prepare this pitch lacks FastAPI and pytest, so the running UI and the latest full suite were not rerun here.
3. Prepare `demo/jury_demo.csv` (or an identical illustrative file with fresh sample IDs if the old ones have been reviewed). This matters because the workspace protects reviewed samples against silent rescoring. Keep the demo data as examples only. A rehearsal that saves a review must use different IDs from the next upload. If reusing a saved batch, open it directly from the workspace. The key cases are `Rv0678@141_ins_c`, `Rv0678@c-11a`, `pepQ@G197R`, `atpE@A63P`, and a pump-only profile.
4. Pre-open one tab each for the landing/workflow, Study results, Validation, Lab workspace and Audit log. Use the same browser session for the uploaded batch links. Keep a locally downloaded example PDF or screenshot as backup if the presentation machine fails to load a window. Confirm actual labels, numbers and warning visibility during the rehearsal.
5. Member 2 uploads the demo once, narrates the two results and prevalence slider. Member 3 opens the independently prepared evidence tabs. Member 4 returns to the same batch in Lab workspace, records the illustrative review, downloads the PDF and shows the audit event. Member 5 demonstrates language, audio and Guide, then presents the business model and future roadmap before closing.
6. Check screen sharing, zoom and the sound before starting. Disable interruptions. Practice the five handoffs and read the scripts aloud against the timer. Each speaker should finish between 3:10 and 3:25. If a speaker reaches the handoff before 3:00, use their optional speaking point instead of handing over early. If a click fails, use the prepared visual and keep speaking.

### Proof commands for the demo laptop

Run these in the working environment before the presentation and keep the finished console outputs open. The timed tests use synthetic data. They assert the under-one-minute requirement inside the actual test; the outer pytest duration includes setup and other overhead. Read the observed result after the run. Avoid triggering a rate-limit on the browser session used for the presentation.

```powershell
python -m pytest tests/test_vcf.py::test_100_sample_vcf_end_to_end_under_a_minute -v --durations=1
python -m pytest tests/test_synthetic_cohort.py::test_batch_upload_scores_every_sample_quickly_and_agrees_with_the_key -v --durations=1
python -m pytest tests/test_lab_workflow.py::test_whole_workflow_through_the_pages_with_two_roles tests/test_lab_security.py::test_login_is_rate_limited_with_retry_after_audit_and_recovery tests/test_lab_storage.py::test_the_database_file_holds_no_readable_sample_variant_call_or_reason -v
python eval/verify.py
```

The R4 rate-limit test sends requests to an isolated test instance and checks the 429 status, retry header, audit and recovery. Use that running example and a pre-signed-in technician window showing access denial. R1 also has a larger synthetic variant-cohort software test with a scenario answer key. Synthetic truth is defined by construction and must not be used to claim biological accuracy.

For NFR, the installed application starts with `./serve.ps1` on Windows. The README, Security document, `Dockerfile` and Makefile provide setup and verification paths. The current review record has no completed clean-machine Docker run or measured whole-backend coverage. Present the actual demonstrated checks. Confirm the final Git tag, architecture/run instructions, team commits, test evidence and demo video against the Phase-2 brief before submission.

### Code topics each presenter should be prepared to explain

| Member | Files to know | Key implementation idea |
| --- | --- | --- |
| 1 | `README.md`, `AGENTS.md`, `src/discern/ui/templates/landing.html` | Input, outputs, target lab workflow and scope |
| 2 | `src/discern/decision.py`, `catalogue.py`, `features.py`, `model.py`, `prevalence.py`, `vcf.py` | How one processed variant profile becomes a catalogue/rule result, estimate and evidence |
| 3 | `eval/e03_catalogue_cv.py`, `eval/e04_lr_f2.py`, `eval/e33_who_agreement.py`, `eval/e34_calibration.py`, `eval/e37_lof_rule.py`, `eval/e38_error_anatomy.py` | Patient grouping, nested calibration, reference comparison, error analysis and promotion criteria |
| 4 | `src/discern/lab/routes.py`, `service.py`, `store.py`, `auth.py`, `crypto.py`, `report_pdf.py` | Persistence, authorisation, append-only decisions and audit, PDF generation |
| 5 | `src/discern/i18n/`, `ui/static/assist.js`, `ui/static/alerts-core.js`, `ui/templates/tour.html`, `docs/I18N.md` | Translating interface text, accessible alert feedback, guide, responsive layout and future research |

The [existing jury script](JURY_SCRIPT.md) has the original demo fixture details. Its older accuracy and policy wording predates D032 and the persistent lab workflow, so this final-review plan uses the newer recorded results and configuration. Keep the original script as a reference for navigating the sample cases.

## Research references for the jury

These sources informed the problem framing and the distinction between published methods and our implementation:

- [WHO Global TB Report 2026](https://www.who.int/publications/i/item/9789240126480) and [drug-resistant TB burden chapter](https://www.who.int/teams/global-programme-on-tuberculosis-and-lung-health/tb-reports/global-tuberculosis-report-2026/tb-disease-burden/1-3-drug-resistant-tb). Global context, separate from our experimental cohort.
- [WHO susceptibility-testing methods](https://tbksp.who.int/en/node/3108) and [WHO NGS implementation guidance](https://tbksp.who.int/en/node/3156). Laboratory-test reference, sequencing opportunities and operational quality needs.
- [WHO mutation catalogue, second edition](https://www.who.int/publications/i/item/9789240082410) and [third edition](https://www.who.int/publications/i/item/9789240124653). Existing reference standard. Discern's comparison is with v2, and v3 integration is future work.
- [Adlard et al., Microbial Genomics 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12177157/pdf/) and [Fowler Lab's description of catomatic](https://fowlerlab.org/2025/01/31/new-preprint-automatically-building-a-better-bedaquiline-catalogue/). Published bedaquiline catalogue methodology on which our reproducible baseline builds.
- [Phelan et al., TB-Profiler](https://link.springer.com/article/10.1186/s13073-019-0650-x) and [TB-Profiler reference tool](https://tbdr.lshtm.ac.uk/). Existing sequencing and resistance-profiling methods.
- [Bedaquiline and clofazimine resistance mechanisms, 2023](https://pubmed.ncbi.nlm.nih.gov/37003285/). Biological context for Rv0678 and pump-related interpretation.
- [Snobre et al., 2024](https://pubmed.ncbi.nlm.nih.gov/39445816/) and [Schön et al., 2025](https://pubmed.ncbi.nlm.nih.gov/40810668/). Evidence and debate around loss-of-function findings, structure and laboratory MIC shifts, motivating transparent assumptions and further testing.

**Final closing sentence if a shorter ending is needed:** “Discern turns genomic findings into transparent resistance evidence, identifies uncertainty for laboratory confirmation, and preserves an accountable review trail in an accessible offline research workspace.”
