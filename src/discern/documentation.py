"""Model-card content rendered from the registered evaluation reports."""

from .research import REPORTS, Reports


def _direction(value: float, low: str = "lower", high: str = "higher") -> str:
    return low if value < 0 else high


def pillar1_findings(reports: Reports) -> list[str]:
    """Plain statements of the Pillar 1 results, every number read from the registered reports."""
    keys = ("p1_invisible", "p1_lineage", "p1_coverage", "p1_demotion", "p1_c11a", "p1_ratios", "p1_sweep", "p1_candidates")
    if any(REPORTS[k] not in reports.paths for k in keys):
        return []
    inv, cov, dem, mod = (reports.observed(k) for k in ("p1_invisible", "p1_coverage", "p1_demotion", "p1_c11a"))
    sweep, cand = reports.observed("p1_sweep"), reports.observed("p1_candidates")
    lineage = reports.frame("p1_lineage", "lineage_shifts.csv")
    l1 = lineage[(lineage.a == "lineage1") & (lineage.errors == "normal")].iloc[0]
    ratios = reports.frame("p1_ratios", "variant_ratios.csv").set_index("variant").loc["Rv0678@c-11a"]
    candidates = reports.frame("p1_candidates", "candidates.csv").set_index("id")
    split_gain = candidates.loc["SP", "auc"] - candidates.loc["C0", "auc"]
    lines = [
        (f"Genotype-invisible resistance. {inv['CRyPTIC_invisible_resistant_with_mic']} CRyPTIC and "
         f"{inv['NICD_invisible_resistant_with_mic']} NICD resistant isolates with no retained core variant carry an MIC. "
         f"{inv['CRyPTIC_invisible_borderline_share']:.0%} and {inv['NICD_invisible_borderline_share']:.0%} sit one dilution "
         "above the cutoff. The registered label-noise explanation is "
         f"{'supported' if inv['noise_explanation_supported'] else 'not supported'}, so allele-fraction and "
         "structural-variant work take priority."),
        (f"Lineage baseline. Wild-type lineage 1 isolates have an MIC baseline {abs(l1.shift_log2):.2f} dilutions "
         f"{_direction(l1.shift_log2)} than lineage 4 (95% interval {l1.ci_low:.2f} to {l1.ci_high:.2f}). A lineage term is "
         f"{'kept' if reports.observed('p1_lineage')['include_term_lineage1'] else 'dropped'} for lineage 1 and "
         f"{'kept' if reports.observed('p1_lineage')['include_term_lineage3'] else 'dropped'} for lineage 3."),
        (f"Held-out site coverage. Class-level resistant counts fell inside the 90% predictive interval in "
         f"{cov['coverage_primary_tau']:.0%} of {cov['qualifying_cells']} cells, against the registered 80% line, so "
         "class predictions by site are descriptive context only. Adding the held-out site's own prevalence as an offset "
         f"gave {reports.observed('p1_ratios')['coverage_oracle_prevalence']:.0%}. That prevalence is not available "
         "at deployment, so it bounds the benefit and is not an estimate of it."),
        (f"Held-out demotions. pepQ missense findings were resistant in {dem['pepQ_missense_heldout_resistant_patients']} of "
         f"{dem['pepQ_missense_heldout_patients']} held-out patients (upper 95% bound {dem['pepQ_missense_upper95']:.1%}). "
         f"atpE non-missense findings are {dem['atpE_other_verdict']}: too few isolates carry them alone."),
        (f"c-11a. Isolates whose only core variant is c-11a have an MIC {abs(mod['primary_shift_log2']):.2f} dilutions "
         f"{_direction(mod['primary_shift_log2'])} than lineage-matched wild-type (95% interval {mod['primary_ci_low']:.2f} to "
         f"{mod['primary_ci_high']:.2f}). Its likelihood ratio is {ratios.lr_stratified:.2f} within sources and "
         f"{ratios.lr_pooled:.2f} when sources are pooled."),
        (f"Candidate features. On S1 the best log-loss came from {sweep['best_candidate_by_logloss']} in the floor and "
         f"aggregation sweep and {cand['best_candidate_by_logloss']} in the epistasis, Hill and class-split sweep. The class "
         f"split changed AUC by {split_gain:+.4f}. "
         f"{len(sweep['candidates_meeting_s1_gate']) + len(cand['candidates_meeting_s1_gate'])} candidates met the S1 half "
         f"of the promotion gate and {len(sweep['candidates_meeting_km_gate']) + len(cand['candidates_meeting_km_gate'])} met "
         f"the KM half, which has only {reports.observed('km')['n_resistant']} resistant isolates, so small differences "
         f"there carry little information. {len(sweep['promotable_candidates']) + len(cand['promotable_candidates'])} met "
         "both, so the golden features stay the default."),
    ]
    return lines


def model_card(reports: Reports) -> list[tuple[str, list[str]]]:
    prep, cat, model, mechanism, km, conformal = (
        reports.observed(name) for name in ("prep", "catalogue", "model", "mechanism", "km", "conformal")
    )
    context = reports.get(REPORTS["intervals"])
    coverage = context["observed"]["interval_level"]
    invisible = context["observed"]["fraction_without_retained_core_variant"]
    intervals = [
        f"{row['metric']} {row['estimate']:.4f} ({coverage:.0%} interval "
        f"{row['lower']:.4f}–{row['upper']:.4f})."
        for row in context["extra"]["intervals"]
    ]
    live_policy = []
    if REPORTS["live_policy"] in reports.paths:
        live = reports.get(REPORTS["live_policy"])
        metrics = live["extra"]["s1_metrics"] if live["extra"]["promoted"] else cat
        live_policy.append(
            f"The current live catalogue policy has {metrics['sens_firm']:.2%} firm sensitivity "
            f"and {metrics['spec_firm']:.2%} firm specificity on the S1 audit. "
            f"The candidate changed {live['observed']['km_call_changes']} KM calls. "
            "The live policy audit and the historical E16 evaluation have separate report records."
        )
        live_policy.append(
            "Unverified modifier indels are ineligible for a catalogue downgrade. "
            "Review laboratory evidence when sequence or phase information is missing."
        )
    threshold_band = []
    if REPORTS["threshold_band"] in reports.paths:
        band = reports.observed("threshold_band")
        threshold_band.append(
            f"In the shipped model the binary threshold ({band['production_t_bin']:.4f}) is below the low-risk "
            f"threshold ({band['production_lo']:.4f}). {band['production_band_n']} pooled out-of-fold isolates fall "
            f"between them and {band['production_band_resistant']} were resistant, a negative predictive value of "
            f"{band['production_band_npv']:.3f} in that band. Isolates at or below the low-risk threshold have a "
            f"negative predictive value of {band['production_npv_at_or_below_lo']:.4f} overall, so a low probability "
            "does not make a sample safe to clear."
        )
    return [
        ("Intended use", [
            ("Discern presents archived research on bedaquiline resistance in tuberculosis. "
            "It supports reviewing published evidence, patient-grouped evaluation, and example records. "
            "Clinical decisions require independent laboratory confirmation."),
        ]),
        ("Training data", [
            (f"The reference cohort has {prep['n_samples']:,} isolates, including {prep['n_resistant']:,} resistant. "
            f"CRyPTIC contributes {prep['cryptic_n']:,} high-quality isolates "
            f"({prep['cryptic_R']:,} resistant). NICD contributes {prep['nicd_n']:,} isolates "
            f"({prep['nicd_R']:,} resistant) and is enriched for resistance."),
            "Cohort composition and susceptibility-testing methods affect how estimates transfer.",
        ]),
        ("Evaluation", [
            (f"Patient-grouped cross-validation gave the golden catalogue {cat['sens_firm']:.2%} sensitivity "
            f"and {cat['spec_firm']:.2%} specificity among firm calls (E03). "
            f"The calibrated F2 logistic regression had ROC AUC {model['auc']:.4f} "
            f"and average precision {model['auprc']:.4f} (E04)."),
            (f"The audited catalogue downgrade changed {mechanism['s1_n_flips']} S1 calls to lab referral, "
            f"including {mechanism['s1_n_flips_resistant']} phenotypically resistant isolates (E16)."),
            ("E16 evaluated the archived cohort. It provides no panel-specific false-resistant counts. "
             "Similar read fractions do not establish that two variants occur on the same genome."),
            *live_policy,
            ("Snobre et al. (AAC, 2024) reported susceptible phenotypes for some Rv0678 frameshifts. "
             "Schön et al. (AAC, 2025) highlighted systematic differences in MIC measurements across laboratories. "
             "Published work describes the c-11a promoter variant in the context of bedaquiline "
             "hypersusceptibility (Köser et al., ERJ, 2024). Discern's unresolved calls require laboratory confirmation."),
            (f"KM includes {km['n_isolates']} non-overlapping isolates with {km['n_resistant']} resistant. "
            f"The archived model AUC was {km['model_auc']:.4f}. The cohort is a sensitivity analysis with "
            "medium-quality labels and undocumented assay and critical concentration."),
            ("The performance archive presents the uncertainty intervals that accompany the saved reports. "
            "Evidence cards give Wilson intervals for the observed carrier proportions."),
        ]),
        ("Limits and interpretation", [
            (f"In S1, {invisible:.1%} of resistant isolates lacked a retained core-gene variant. "
             "An archived susceptible call can therefore coexist with a resistant laboratory phenotype."),
            *threshold_band,
            ("The available external cohort does not establish sensitivity in India. Results can vary by "
            "laboratory, lineage mix, and local prevalence."),
            (f"The conformal S-zone missed its target. Its best achievable bound was "
            f"{conformal['s_best_achievable_bound']:.4%} at delta {conformal['delta']:.2f}. "
            "Certificate bounds failed to transfer across labs in the archived experiments."),
        ]),
        ("Pillar 1 findings", pillar1_findings(reports)),
        ("Uncertainty intervals", intervals),
        ("Replay provenance", [
            ("Replay retrieves an immutable prediction from the fold that held out the displayed isolate. "
            "The recorded catalogue call and the model probability describe different parts of the study. "
            "The evidence cards summarize training-cohort carriers, with source counts shown separately."),
        ]),
    ]
