# Discern model card

Research use only. For evaluation and education. Clinical decisions require laboratory confirmation.

## Intended use

Discern presents archived research on bedaquiline resistance in tuberculosis. It supports reviewing published evidence, patient-grouped evaluation, and example records. Clinical decisions require independent laboratory confirmation.

## Training data

The reference cohort has 11,868 isolates, including 866 resistant. CRyPTIC contributes 10,704 high-quality isolates (83 resistant). NICD contributes 1,164 isolates (783 resistant) and is enriched for resistance.

Cohort composition and susceptibility-testing methods affect how estimates transfer.

## Evaluation

Patient-grouped cross-validation gave the golden catalogue 79.24% sensitivity and 98.35% specificity among firm calls (E03). The calibrated F2 logistic regression had ROC AUC 0.9085 and average precision 0.6836 (E04).

The audited catalogue downgrade changed 41 S1 calls to lab referral, including 2 phenotypically resistant isolates (E16).

E16 evaluated the archived cohort. It provides no panel-specific false-resistant counts. Similar read fractions do not establish that two variants occur on the same genome.

The current live catalogue policy has 79.24% firm sensitivity and 98.35% firm specificity on the S1 audit. The candidate changed 0 KM calls. The live policy audit and the historical E16 evaluation have separate report records.

Unverified modifier indels are ineligible for a catalogue downgrade. Review laboratory evidence when sequence or phase information is missing.

Snobre et al. (AAC, 2024) reported susceptible phenotypes for some Rv0678 frameshifts. Schön et al. (AAC, 2025) highlighted systematic differences in MIC measurements across laboratories. Published work describes the c-11a promoter variant in the context of bedaquiline hypersusceptibility (Köser et al., ERJ, 2024). Discern's unresolved calls require laboratory confirmation.

KM includes 792 non-overlapping isolates with 35 resistant. The archived model AUC was 0.8682. The cohort is a sensitivity analysis with medium-quality labels and undocumented assay and critical concentration.

The performance archive presents the uncertainty intervals that accompany the saved reports. Evidence cards give Wilson intervals for the observed carrier proportions.

## Limits and interpretation

In S1, 15.8% of resistant isolates lacked a retained core-gene variant. An archived susceptible call can therefore coexist with a resistant laboratory phenotype.

In the shipped model the binary threshold (0.0230) is below the low-risk threshold (0.0549). 157 pooled out-of-fold isolates fall between them and 24 were resistant, a negative predictive value of 0.847 in that band. Isolates at or below the low-risk threshold have a negative predictive value of 0.9849 overall, so a low probability does not make a sample safe to clear.

The available external cohort does not establish sensitivity in India. Results can vary by laboratory, lineage mix, and local prevalence.

The conformal S-zone missed its target. Its best achievable bound was 1.5516% at delta 0.05. Certificate bounds failed to transfer across labs in the archived experiments.

## Pillar 1 findings

Genotype-invisible resistance. 26 CRyPTIC and 29 NICD resistant isolates with no retained core variant carry an MIC. 35% and 48% sit one dilution above the cutoff. The registered label-noise explanation is not supported, so allele-fraction and structural-variant work take priority.

Lineage baseline. Wild-type lineage 1 isolates have an MIC baseline 0.83 dilutions lower than lineage 4 (95% interval -1.01 to -0.67). A lineage term is kept for lineage 1 and dropped for lineage 3.

Held-out site coverage. Class-level resistant counts fell inside the 90% predictive interval in 45% of 11 cells, against the registered 80% line, so class predictions by site are descriptive context only. Adding the held-out site's own prevalence as an offset gave 91%. That prevalence is not available at deployment, so it bounds the benefit and is not an estimate of it.

Held-out demotions. pepQ missense findings were resistant in 1 of 178 held-out patients (upper 95% bound 2.6%). atpE non-missense findings are inconclusive: too few isolates carry them alone.

c-11a. Isolates whose only core variant is c-11a have an MIC 2.48 dilutions lower than lineage-matched wild-type (95% interval -2.69 to -2.27). Its likelihood ratio is 0.53 within sources and 4.43 when sources are pooled.

Candidate features. On S1 the best log-loss came from AG1 in the floor and aggregation sweep and H10 in the epistasis, Hill and class-split sweep. The class split changed AUC by +0.0020. 0 candidates met the S1 half of the promotion gate and 6 met the KM half, which has only 35 resistant isolates, so small differences there carry little information. 0 met both, so the golden features stay the default.

## Uncertainty intervals

S1 catalogue sensitivity 0.7924 (95% interval 0.7596–0.8243).

S1 catalogue specificity 0.9835 (95% interval 0.9810–0.9858).

S1 model AUC 0.9085 (95% interval 0.8944–0.9230).

S1 model AUPRC 0.6836 (95% interval 0.6471–0.7194).

KM catalogue sensitivity 0.7917 (95% interval 0.5953–0.9076).

KM catalogue specificity 0.9881 (95% interval 0.9757–0.9942).

## Replay provenance

Replay retrieves an immutable prediction from the fold that held out the displayed isolate. The recorded catalogue call and the model probability describe different parts of the study. The evidence cards summarize training-cohort carriers, with source counts shown separately.
