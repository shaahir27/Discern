# Evaluation results

Research use only. For evaluation and education. Clinical decisions require laboratory confirmation.

Metrics are reproduced from the indexed result JSON.

## hgb_model/e05b_model_cv

Descriptive · [Source JSON](../results/models/hgb_model/e05b_model_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9052400403369869 | — | — |
| `auprc` | 0.678652962897792 | — | — |
| `binary_sens` | 0.8371824480369515 | — | — |
| `binary_spec` | 0.9528267587711325 | — | — |
| `ternary_firm` | 0.9549207954162454 | — | — |
| `sens_at_spec_0.95` | 0.8394919168591224 | — | — |
| `sens_at_spec_0.97` | 0.8140877598152425 | — | — |
| `sens_at_spec_0.98` | 0.7193995381062356 | — | — |
| `sens_at_spec_0.985` | 0.625866050808314 | — | — |

[metrics.csv](../results/models/hgb_model/e05b_model_cv/metrics.csv) · [thresholds_per_fold.csv](../results/models/hgb_model/e05b_model_cv/thresholds_per_fold.csv)

## hgb_tuned/e21_km_external

Descriptive · [Source JSON](../results/models/hgb_tuned/e21_km_external/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.8892243819588602 | — | — |
| `binary_sens` | 0.8571428571428571 | — | — |
| `binary_spec` | 0.7793923381770145 | — | — |
| `sens_at_spec_0.95` | 0.7714285714285715 | — | — |
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |

[metrics.csv](../results/models/hgb_tuned/e21_km_external/metrics.csv) · [best_params.csv](../results/models/hgb_tuned/e21_km_external/best_params.csv)

## hgb_tuned/e21_tuned_cv

Descriptive · [Source JSON](../results/models/hgb_tuned/e21_tuned_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9057513897326247 | — | — |
| `binary_sens` | 0.8325635103926097 | — | — |
| `binary_spec` | 0.9536447918560261 | — | — |
| `sens_at_spec_0.95` | 0.8383371824480369 | — | — |
| `sens_at_spec_0.97` | 0.8140877598152425 | — | — |
| `sens_at_spec_0.985` | 0.628175519630485 | — | — |
| `auprc` | 0.6753630222453036 | — | — |
| `ternary_firm` | 0.9590495449949444 | — | — |

[metrics.csv](../results/models/hgb_tuned/e21_tuned_cv/metrics.csv) · [best_params_per_fold.csv](../results/models/hgb_tuned/e21_tuned_cv/best_params_per_fold.csv)

## lr_expanded/e18_cross_source

Descriptive · [Source JSON](../results/models/lr_expanded/e18_cross_source/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `CRyPTIC_to_NICD_auc` | 0.9020478034216548 | — | — |
| `CRyPTIC_to_NICD_sens` | 0.855683269476373 | — | — |
| `CRyPTIC_to_NICD_spec` | 0.8707124010554089 | — | — |
| `CRyPTIC_to_NICD_golden_auc` | 0.9104980172497594 | — | — |
| `NICD_to_CRyPTIC_auc` | 0.6532820593313453 | — | — |
| `NICD_to_CRyPTIC_sens` | 0.332 | — | — |
| `NICD_to_CRyPTIC_spec` | 0.9666718987076859 | — | — |
| `NICD_to_CRyPTIC_golden_auc` | 0.8277106164985712 | — | — |

[cross_source.csv](../results/models/lr_expanded/e18_cross_source/cross_source.csv)

## lr_expanded/e18_expanded_cv

Descriptive · [Source JSON](../results/models/lr_expanded/e18_expanded_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_samples` | 23441 | — | — |
| `n_resistant` | 1046 | — | — |
| `auc` | 0.838130054125541 | — | — |
| `auprc` | 0.5664602456715522 | — | — |
| `binary_sens` | 0.7246653919694073 | — | — |
| `binary_spec` | 0.9650368385800402 | — | — |
| `sens_at_spec_0.95` | 0.7265774378585086 | — | — |
| `sens_at_spec_0.97` | 0.7131931166347992 | — | — |
| `sens_at_spec_0.985` | 0.6195028680688337 | — | — |
| `n_features` | 137 | — | — |
| `golden_auc` | 0.9085389366535497 | — | — |
| `delta_auc_vs_golden` | -0.0704088825280087 | — | — |

[metrics.csv](../results/models/lr_expanded/e18_expanded_cv/metrics.csv) · [thresholds_per_fold.csv](../results/models/lr_expanded/e18_expanded_cv/thresholds_per_fold.csv)

## lr_expanded/e18_km_external

Descriptive · [Source JSON](../results/models/lr_expanded/e18_km_external/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `expanded_model_auc` | 0.8636157765616155 | — | — |
| `expanded_model_sens` | 0.8571428571428571 | — | — |
| `expanded_model_spec` | 0.7727873183619551 | — | — |
| `expanded_sens_at_spec_0.95` | 0.6571428571428571 | — | — |
| `golden_production_km_auc` | 0.8681826759765995 | — | — |
| `delta_auc_vs_golden_production` | -0.004566899414984005 | — | — |

[metrics.csv](../results/models/lr_expanded/e18_km_external/metrics.csv)

## lr_expanded/e18b_high_only

Descriptive · [Source JSON](../results/models/lr_expanded/e18b_high_only/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_samples` | 16923 | — | — |
| `n_resistant` | 201 | — | — |
| `auc` | 0.6668331289373013 | — | — |
| `binary_sens` | 0.40298507462686567 | — | — |
| `binary_spec` | 0.9637005142925488 | — | — |
| `sens_at_spec_0.95` | 0.4079601990049751 | — | — |
| `sens_at_spec_0.985` | 0.26865671641791045 | — | — |
| `golden_auc` | 0.908539 | — | — |
| `high_medium_auc` | 0.8381 | — | — |
| `cross_source_note` | NICD is MEDIUM quality; absent from HIGH-only arm -> cross-source N/A | — | — |
| `km_external_auc` | 0.8633327042838272 | — | — |
| `golden_production_km_auc` | 0.8681826759765995 | — | — |

[metrics.csv](../results/models/lr_expanded/e18b_high_only/metrics.csv)

## lr_l1/e05b_model_cv

Descriptive · [Source JSON](../results/models/lr_l1/e05b_model_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9053351836512614 | — | — |
| `auprc` | 0.6752893399877362 | — | — |
| `binary_sens` | 0.8394919168591224 | — | — |
| `binary_spec` | 0.9454644610070896 | — | — |
| `ternary_firm` | 0.9413549039433772 | — | — |
| `sens_at_spec_0.95` | 0.8267898383371824 | — | — |
| `sens_at_spec_0.97` | 0.789838337182448 | — | — |
| `sens_at_spec_0.98` | 0.6651270207852193 | — | — |
| `sens_at_spec_0.985` | 0.5993071593533488 | — | — |

[metrics.csv](../results/models/lr_l1/e05b_model_cv/metrics.csv) · [thresholds_per_fold.csv](../results/models/lr_l1/e05b_model_cv/thresholds_per_fold.csv)

## lr_l1_tuned/e21_km_external

Descriptive · [Source JSON](../results/models/lr_l1_tuned/e21_km_external/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.8690130213247783 | — | — |
| `binary_sens` | 0.8285714285714286 | — | — |
| `binary_spec` | 0.7807133421400264 | — | — |
| `sens_at_spec_0.95` | 0.6571428571428571 | — | — |
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |

[metrics.csv](../results/models/lr_l1_tuned/e21_km_external/metrics.csv) · [best_params.csv](../results/models/lr_l1_tuned/e21_km_external/best_params.csv)

## lr_l1_tuned/e21_tuned_cv

Descriptive · [Source JSON](../results/models/lr_l1_tuned/e21_tuned_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9085739397371798 | — | — |
| `binary_sens` | 0.8394919168591224 | — | — |
| `binary_spec` | 0.9475549900018179 | — | — |
| `sens_at_spec_0.95` | 0.836027713625866 | — | — |
| `sens_at_spec_0.97` | 0.7863741339491916 | — | — |
| `sens_at_spec_0.985` | 0.6293302540415704 | — | — |
| `auprc` | 0.6959023331605724 | — | — |
| `ternary_firm` | 0.9486012807549713 | — | — |

[metrics.csv](../results/models/lr_l1_tuned/e21_tuned_cv/metrics.csv) · [best_params_per_fold.csv](../results/models/lr_l1_tuned/e21_tuned_cv/best_params_per_fold.csv)

## lr_l2_tuned/e21_km_external

Descriptive · [Source JSON](../results/models/lr_l2_tuned/e21_km_external/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.8680694470654842 | — | — |
| `binary_sens` | 0.8571428571428571 | — | — |
| `binary_spec` | 0.7727873183619551 | — | — |
| `sens_at_spec_0.95` | 0.6571428571428571 | — | — |
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |

[metrics.csv](../results/models/lr_l2_tuned/e21_km_external/metrics.csv) · [best_params.csv](../results/models/lr_l2_tuned/e21_km_external/best_params.csv)

## lr_l2_tuned/e21_tuned_cv

Descriptive · [Source JSON](../results/models/lr_l2_tuned/e21_tuned_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9058801716924867 | — | — |
| `binary_sens` | 0.8383371824480369 | — | — |
| `binary_spec` | 0.9503726595164516 | — | — |
| `sens_at_spec_0.95` | 0.8383371824480369 | — | — |
| `sens_at_spec_0.97` | 0.7886836027713626 | — | — |
| `sens_at_spec_0.985` | 0.6304849884526559 | — | — |
| `auprc` | 0.6971430019924434 | — | — |
| `ternary_firm` | 0.9512133468149646 | — | — |

[metrics.csv](../results/models/lr_l2_tuned/e21_tuned_cv/metrics.csv) · [best_params_per_fold.csv](../results/models/lr_l2_tuned/e21_tuned_cv/best_params_per_fold.csv)

## lr_mechanism/e16_lof_ablation

Descriptive · [Source JSON](../results/models/lr_mechanism/e16_lof_ablation/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `lr_f2_auc` | 0.9085389366535497 | — | — |
| `lr_f2mech_auc` | 0.9087876842043836 | — | — |
| `lr_delta_auc` | 0.00024874755083392763 | — | — |
| `lr_f2_sens_at_spec_0.985` | 0.6039260969976905 | — | — |
| `lr_f2mech_sens_at_spec_0.985` | 0.6166281755196305 | — | — |
| `cat_s1_sens_firm_off` | 0.7924242424242425 | — | — |
| `cat_s1_sens_firm_on` | 0.7917933130699089 | — | — |
| `cat_s1_spec_firm_off` | 0.983502417749123 | — | — |
| `cat_s1_spec_firm_on` | 0.9871526456033498 | — | — |
| `cat_s1_n_U_off` | 661 | — | — |
| `cat_s1_n_U_on` | 702 | — | — |
| `s1_n_flips` | 41 | — | — |
| `s1_n_flips_resistant` | 2 | — | — |
| `s1_n_flips_susceptible` | 39 | — | — |
| `cs_CRyPTIC_to_NICD_sens_firm_off` | 0.6078431372549019 | — | — |
| `cs_CRyPTIC_to_NICD_sens_firm_on` | 0.6078431372549019 | — | — |
| `cs_CRyPTIC_to_NICD_spec_firm_off` | 0.991869918699187 | — | — |
| `cs_CRyPTIC_to_NICD_spec_firm_on` | 0.991869918699187 | — | — |
| `cs_CRyPTIC_to_NICD_n_flips` | 0 | — | — |
| `cs_CRyPTIC_to_NICD_n_flips_resistant` | 0 | — | — |
| `cs_NICD_to_CRyPTIC_sens_firm_off` | 0.5517241379310345 | — | — |
| `cs_NICD_to_CRyPTIC_sens_firm_on` | 0.5517241379310345 | — | — |
| `cs_NICD_to_CRyPTIC_spec_firm_off` | 0.9780872613946241 | — | — |
| `cs_NICD_to_CRyPTIC_spec_firm_on` | 0.9818164043406002 | — | — |
| `cs_NICD_to_CRyPTIC_n_flips` | 39 | — | — |
| `cs_NICD_to_CRyPTIC_n_flips_resistant` | 0 | — | — |

[lr_compare.csv](../results/models/lr_mechanism/e16_lof_ablation/lr_compare.csv) · [s1_veto_metrics.csv](../results/models/lr_mechanism/e16_lof_ablation/s1_veto_metrics.csv) · [cross_source_veto.csv](../results/models/lr_mechanism/e16_lof_ablation/cross_source_veto.csv)

## lr_mechanism/e16_lof_descriptive

Descriptive · [Source JSON](../results/models/lr_mechanism/e16_lof_descriptive/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `snobre_frac_susceptible_frameshift` | 0.250386398763524 | — | — |
| `snobre_reported` | 0.248 | — | — |
| `n_frameshift_carriers` | 647 | — | — |
| `n_frameshift_susceptible` | 162 | — | — |
| `n_truncating_variants` | 142 | — | — |
| `n_veto_fire_samples` | 43 | — | — |
| `n_variants_DBD` | 65 | — | — |
| `n_variants_mid` | 32 | — | — |
| `n_variants_late` | 43 | — | — |
| `n_variants_full_del` | 2 | — | — |

[lof_effects.csv](../results/models/lr_mechanism/e16_lof_descriptive/lof_effects.csv) · [region_summary.csv](../results/models/lr_mechanism/e16_lof_descriptive/region_summary.csv)

## lr_model/e04_s1_patient_cv

Passed · [Source JSON](../results/models/lr_model/e04_s1_patient_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9085389366535497 | 0.909 | 0.01 |
| `auprc` | 0.6836352010125266 | 0.684 | 0.02 |
| `binary_sens` | 0.8348729792147807 | 0.835 | 0.02 |
| `binary_spec` | 0.9481003453917469 | 0.948 | 0.01 |
| `ternary_firm` | 0.9469160768452983 | 0.947 | 0.01 |
| `ternary_sens_among_firm` | 0.7346938775510204 | — | — |
| `ternary_spec_among_firm` | 0.9889201877934273 | — | — |
| `sens_at_spec_0.95` | 0.8302540415704388 | 0.83 | 0.03 |
| `sens_at_spec_0.97` | 0.7817551963048499 | 0.782 | 0.03 |
| `sens_at_spec_0.98` | 0.6524249422632794 | 0.652 | 0.03 |
| `sens_at_spec_0.985` | 0.6039260969976905 | 0.604 | 0.03 |
| `n_features_all_data` | 120 | — | — |

[metrics.csv](../results/models/lr_model/e04_s1_patient_cv/metrics.csv) · [thresholds_per_fold.csv](../results/models/lr_model/e04_s1_patient_cv/thresholds_per_fold.csv)

## lr_model/e05_ablation

Passed · [Source JSON](../results/models/lr_model/e05_ablation/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `F0_frs0.1_auc` | 0.7910392525734351 | 0.791 | 0.015 |
| `F1_frs0.1_auc` | 0.9045152613444627 | 0.905 | 0.015 |
| `F2_frs0.1_auc` | 0.9085389366535497 | 0.909 | 0.015 |
| `F2_frs0.75_auc` | 0.7986128283205279 | 0.799 | 0.015 |
| `F0_frs0.1_auprc` | 0.5025603185843016 | 0.503 | 0.015 |
| `F1_frs0.1_auprc` | 0.672147644479894 | 0.672 | 0.015 |
| `F2_frs0.1_auprc` | 0.6836352010125266 | 0.684 | 0.015 |
| `F2_frs0.75_auprc` | 0.5478810303005124 | 0.548 | 0.015 |

[ablation.csv](../results/models/lr_model/e05_ablation/ablation.csv)

## lr_model/e06_cross_source

Passed · [Source JSON](../results/models/lr_model/e06_cross_source/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `CRyPTIC_to_NICD_auc` | 0.9104980172497594 | 0.91 | 0.03 |
| `CRyPTIC_to_NICD_sens` | 0.8441890166028098 | 0.844 | 0.03 |
| `CRyPTIC_to_NICD_spec` | 0.963254593175853 | 0.963 | 0.03 |
| `NICD_to_CRyPTIC_auc` | 0.8277106164985712 | 0.83 | 0.03 |
| `NICD_to_CRyPTIC_sens` | 0.6746987951807228 | 0.675 | 0.03 |
| `NICD_to_CRyPTIC_spec` | 0.953205912814236 | 0.953 | 0.03 |

[cross_source.csv](../results/models/lr_model/e06_cross_source/cross_source.csv)

## lr_model/e07_loso

Passed · [Source JSON](../results/models/lr_model/e07_loso/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `pooled_sens` | 0.7875288683602771 | 0.788 | 0.02 |
| `pooled_spec` | 0.9537356844210143 | 0.954 | 0.01 |
| `per_site_spec_min_n300` | 0.9440993788819876 | — | — |
| `per_site_spec_max_n300` | 0.9785217940619078 | — | — |

[per_site.csv](../results/models/lr_model/e07_loso/per_site.csv)

## lr_model/e11_imbalance_learning_curve

Passed · [Source JSON](../results/models/lr_model/e11_imbalance_learning_curve/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `lc_auc_0.1` | 0.8963497818788353 | 0.898 | 0.01 |
| `lc_auc_0.25` | 0.9049963831896195 | 0.905 | 0.01 |
| `lc_auc_0.5` | 0.9050051995585098 | 0.908 | 0.01 |
| `lc_auc_0.75` | 0.9074998646057635 | 0.906 | 0.01 |
| `lc_auc_1.0` | 0.9085389366535497 | 0.909 | 0.01 |
| `balanced_auc` | 0.9050684884923296 | 0.904 | 0.01 |
| `balanced_auprc` | 0.6586597345941371 | 0.653 | 0.02 |
| `balanced_sens_at_spec98` | 0.6062355658198614 | 0.592 | 0.03 |

[learning_curve.csv](../results/models/lr_model/e11_imbalance_learning_curve/learning_curve.csv)

## lr_shrinkage/e14_shrinkage

Descriptive · [Source JSON](../results/models/lr_shrinkage/e14_shrinkage/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_variants` | 1042 | — | — |
| `mean_abs_shrinkage` | 0.14319372374084754 | — | — |
| `max_abs_shrinkage` | 0.9294249132357397 | — | — |
| `n_grade_flips_0.5` | 48 | — | — |
| `n_mech_classes` | 9 | — | — |

[variant_shrinkage.csv](../results/models/lr_shrinkage/e14_shrinkage/variant_shrinkage.csv) · [class_priors.csv](../results/models/lr_shrinkage/e14_shrinkage/class_priors.csv)

## rf_model/e05b_model_cv

Descriptive · [Source JSON](../results/models/rf_model/e05b_model_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9093575470006923 | — | — |
| `auprc` | 0.6818038144317877 | — | — |
| `binary_sens` | 0.8337182448036952 | — | — |
| `binary_spec` | 0.9548263952008725 | — | — |
| `ternary_firm` | 0.964273677114931 | — | — |
| `sens_at_spec_0.95` | 0.8337182448036952 | — | — |
| `sens_at_spec_0.97` | 0.8048498845265589 | — | — |
| `sens_at_spec_0.98` | 0.7424942263279446 | — | — |
| `sens_at_spec_0.985` | 0.6593533487297921 | — | — |

[metrics.csv](../results/models/rf_model/e05b_model_cv/metrics.csv) · [thresholds_per_fold.csv](../results/models/rf_model/e05b_model_cv/thresholds_per_fold.csv)

## rf_tuned/e21_km_external

Descriptive · [Source JSON](../results/models/rf_tuned/e21_km_external/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.8674655595395359 | — | — |
| `binary_sens` | 0.8285714285714286 | — | — |
| `binary_spec` | 0.7859973579920739 | — | — |
| `sens_at_spec_0.95` | 0.7714285714285715 | — | — |
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |

[metrics.csv](../results/models/rf_tuned/e21_km_external/metrics.csv) · [best_params.csv](../results/models/rf_tuned/e21_km_external/best_params.csv)

## rf_tuned/e21_tuned_cv

Descriptive · [Source JSON](../results/models/rf_tuned/e21_tuned_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.9103450327947932 | — | — |
| `binary_sens` | 0.8314087759815243 | — | — |
| `binary_spec` | 0.958007634975459 | — | — |
| `sens_at_spec_0.95` | 0.8406466512702079 | — | — |
| `sens_at_spec_0.97` | 0.815242494226328 | — | — |
| `sens_at_spec_0.985` | 0.6939953810623557 | — | — |
| `auprc` | 0.7010731255343863 | — | — |
| `ternary_firm` | 0.9736265588136165 | — | — |

[metrics.csv](../results/models/rf_tuned/e21_tuned_cv/metrics.csv) · [best_params_per_fold.csv](../results/models/rf_tuned/e21_tuned_cv/best_params_per_fold.csv)

## structure_test/e08_novel_variant

Passed · [Source JSON](../results/models/structure_test/e08_novel_variant/results.json)

DNA chains are a modeled complex. Grantham matrix captures radical vs conservative substitutions. Exploratory subset only; balanced class weighting deviates from production calibration. The recognition-helix range (62 to 68) has an unverified source (D027).

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_samples` | 312 | — | — |
| `n_distinct_sets` | 143 | — | — |
| `n_resistant` | 169 | — | — |
| `auc_region_count` | 0.5451442049075186 | — | — |
| `auc_plus_structure` | 0.5467372863822568 | 0.57 | 0.08 |
| `auc_plus_biophysics` | 0.6876318947324864 | — | — |
| `auc_full_novel` | 0.6693631811975007 | — | — |

## structure_test/e22_biophysics_full_cohort

Descriptive · [Source JSON](../results/models/structure_test/e22_biophysics_full_cohort/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_samples` | 11868 | — | — |
| `n_resistant` | 866 | — | — |
| `auc_baseline` | 0.9085389366535497 | — | — |
| `auc_biophysics` | 0.9062825759582658 | — | — |
| `auprc_baseline` | 0.6836352010125266 | — | — |
| `auprc_biophysics` | 0.6852586123850224 | — | — |
| `sens_at_spec_0.985_baseline` | 0.6039260969976905 | — | — |
| `sens_at_spec_0.985_biophysics` | 0.628175519630485 | — | — |
| `km_evaluated` | True | — | — |
| `km_n_isolates` | 792 | — | — |
| `km_n_resistant` | 35 | — | — |
| `km_auc_baseline` | 0.8681826759765995 | — | — |
| `km_auc_biophysics` | 0.8721456878656352 | — | — |

[metrics.csv](../results/models/structure_test/e22_biophysics_full_cohort/metrics.csv)

## svm_model/e05b_model_cv

Descriptive · [Source JSON](../results/models/svm_model/e05b_model_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.8953331181019786 | — | — |
| `auprc` | 0.6828598661710699 | — | — |
| `binary_sens` | 0.7979214780600462 | — | — |
| `binary_spec` | 0.9765497182330486 | — | — |
| `ternary_firm` | 0.07086282440175261 | — | — |
| `sens_at_spec_0.95` | 0.8013856812933026 | — | — |
| `sens_at_spec_0.97` | 0.8013856812933026 | — | — |
| `sens_at_spec_0.98` | 0.7551963048498845 | — | — |
| `sens_at_spec_0.985` | 0.6732101616628176 | — | — |

[metrics.csv](../results/models/svm_model/e05b_model_cv/metrics.csv) · [thresholds_per_fold.csv](../results/models/svm_model/e05b_model_cv/thresholds_per_fold.csv)

## svm_tuned/e21_km_external

Descriptive · [Source JSON](../results/models/svm_tuned/e21_km_external/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.871994715984148 | — | — |
| `binary_sens` | 0.8 | — | — |
| `binary_spec` | 0.9326287978863936 | — | — |
| `sens_at_spec_0.95` | 0.7714285714285715 | — | — |
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |

[metrics.csv](../results/models/svm_tuned/e21_km_external/metrics.csv) · [best_params.csv](../results/models/svm_tuned/e21_km_external/best_params.csv)

## svm_tuned/e21_tuned_cv

Descriptive · [Source JSON](../results/models/svm_tuned/e21_tuned_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `auc` | 0.8984782002684374 | — | — |
| `binary_sens` | 0.815242494226328 | — | — |
| `binary_spec` | 0.9670059989092892 | — | — |
| `sens_at_spec_0.95` | 0.8210161662817552 | — | — |
| `sens_at_spec_0.97` | 0.8013856812933026 | — | — |
| `sens_at_spec_0.985` | 0.6859122401847575 | — | — |
| `auprc` | 0.6652478869507001 | — | — |
| `ternary_firm` | 0.7944893832153691 | — | — |

[metrics.csv](../results/models/svm_tuned/e21_tuned_cv/metrics.csv) · [best_params_per_fold.csv](../results/models/svm_tuned/e21_tuned_cv/best_params_per_fold.csv)

## calibration/e34_calibration

Descriptive · [Source JSON](../results/approaches/calibration/e34_calibration/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_isolates` | 11868 | — | — |
| `bins` | 10 | — | — |
| `pooled_ece` | 0.007513965690329177 | — | — |
| `pooled_brier` | 0.03376671951684148 | — | — |
| `pooled_mean_predicted` | 0.07281619268694879 | — | — |
| `pooled_observed_rate` | 0.07296932928884395 | — | — |
| `cryptic_ece` | 0.0295481941761548 | — | — |
| `cryptic_brier` | 0.014857681920097987 | — | — |
| `cryptic_mean_predicted` | 0.03730230478900981 | — | — |
| `cryptic_observed_rate` | 0.007754110612855008 | — | — |
| `nicd_ece` | 0.2732829000454061 | — | — |
| `nicd_brier` | 0.20765188999411144 | — | — |
| `nicd_mean_predicted` | 0.3993975123257279 | — | — |
| `nicd_observed_rate` | 0.6726804123711341 | — | — |
| `pooled_ece_below_0.03` | True | — | — |

[reliability.csv](../results/approaches/calibration/e34_calibration/reliability.csv)

## catalogue/e03_s1_catalogue_cv

Passed · [Source JSON](../results/approaches/catalogue/e03_s1_catalogue_cv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `firm` | 0.944304010785305 | 0.944 | 0.01 |
| `sens_firm` | 0.7924242424242425 | 0.792 | 0.015 |
| `spec_firm` | 0.983502417749123 | 0.984 | 0.004 |
| `sens_U_as_S` | 0.6039260969976905 | 0.604 | 0.015 |
| `spec_U_as_S` | 0.984184693692056 | 0.984 | 0.004 |
| `sens_U_as_R` | 0.8418013856812933 | 0.842 | 0.015 |
| `spec_U_as_R` | 0.9428285766224322 | 0.943 | 0.01 |
| `n_U` | 661 | 661 | 15 |
| `n_U_resistant` | 206 | 206 | 15 |

[metrics.csv](../results/approaches/catalogue/e03_s1_catalogue_cv/metrics.csv)

## conformal/e14_certificate_audit

Descriptive · [Source JSON](../results/approaches/conformal/e14_certificate_audit/results.json)

Patient grouping => effective n ~ patients; marginal split-conformal validity only, not i.i.d. R-zone bound is wide (~170 positives/fold). Prevalence-weighted certificate is approximate at an estimated user prevalence (Barber 2022 coverage-gap). Exchangeability breaks across labs — violations are a RESULT, motivating the per-lab prevalence slider.

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `alpha` | 0.015 | — | — |
| `beta` | 0.2 | — | — |
| `delta` | 0.05 | — | — |
| `pi_train` | 0.07296932928884395 | — | — |
| `baseline_emp_s_error` | 0.014595808383233533 | — | — |
| `baseline_emp_r_error` | 0.21454545454545454 | — | — |
| `baseline_n_S` | 10688 | — | — |
| `baseline_n_R` | 550 | — | — |
| `baseline_n_U` | 630 | — | — |
| `baseline_n_U_resistant` | 278 | — | — |
| `certified_t_R` | 0.8766 | — | — |
| `certified_bound_s` | 1.0 | — | — |
| `certified_bound_r` | 0.19630691917422763 | — | — |
| `certified_s_certified` | False | — | — |
| `certified_r_certified` | True | — | — |
| `certified_emp_r_error` | 0.14342629482071714 | — | — |
| `certified_n_S` | 0 | — | — |
| `certified_n_R` | 251 | — | — |
| `certified_n_U` | 11617 | — | — |
| `certified_n_U_resistant` | 651 | — | — |
| `fold_n_tS_certified` | 0 | — | — |
| `fold_emp_r_min` | 0.16363636363636364 | — | — |
| `fold_emp_r_max` | 0.21311475409836064 | — | — |
| `s_best_achievable_bound` | 0.01551592944072069 | — | — |
| `s_best_achievable_t` | 0.022 | — | — |
| `out_of_site_n_sites` | 11 | — | — |
| `out_of_site_violations_s` | 0 | — | — |
| `out_of_site_violations_r` | 5 | — | — |
| `cs_CRyPTIC_to_NICD_bound_s` | 0.00972879828658099 | — | — |
| `cs_CRyPTIC_to_NICD_bound_r` | 1.0 | — | — |
| `cs_CRyPTIC_to_NICD_emp_s_error` | 0.671280276816609 | — | — |
| `cs_CRyPTIC_to_NICD_violates_s` | True | — | — |
| `cs_CRyPTIC_to_NICD_violates_r` | False | — | — |
| `cs_NICD_to_CRyPTIC_bound_s` | 1.0 | — | — |
| `cs_NICD_to_CRyPTIC_bound_r` | 0.17913304251203174 | — | — |
| `cs_NICD_to_CRyPTIC_emp_r_error` | 0.9772288691624855 | — | — |
| `cs_NICD_to_CRyPTIC_violates_s` | False | — | — |
| `cs_NICD_to_CRyPTIC_violates_r` | True | — | — |
| `weighted_emp_r_error_pi002` | 0.39239733124688225 | — | — |
| `weighted_emp_r_error_pi005` | 0.20026682227918696 | — | — |

[policy_compare.csv](../results/approaches/conformal/e14_certificate_audit/policy_compare.csv) · [per_fold.csv](../results/approaches/conformal/e14_certificate_audit/per_fold.csv) · [out_of_site.csv](../results/approaches/conformal/e14_certificate_audit/out_of_site.csv) · [cross_source.csv](../results/approaches/conformal/e14_certificate_audit/cross_source.csv)

## data_prep/e01_prep

Passed · [Source JSON](../results/approaches/data_prep/e01_prep/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_samples` | 11868 | 11868 | 0 |
| `n_resistant` | 866 | 866 | 0 |
| `cryptic_n` | 10704 | 10704 | 0 |
| `cryptic_R` | 83 | 83 | 0 |
| `nicd_n` | 1164 | 1164 | 0 |
| `nicd_R` | 783 | 783 | 0 |
| `unique_subjid` | 11611 | 11611 | 0 |
| `mutation_rows` | 25554 | 25554 | 0 |
| `minor_allele_rows` | 1115 | 1115 | 0 |
| `median_FRSf_minor` | 0.375 | — | — |
| `null_rows` | 11 | 11 | 0 |
| `null_rows_samples` | 4 | 4 | 0 |

[counts.csv](../results/approaches/data_prep/e01_prep/counts.csv)

## external_choi/e_choi_inventory

Descriptive · [Source JSON](../results/approaches/external_choi/e_choi_inventory/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_accessions` | 49 | — | — |
| `country` | South Korea | — | — |
| `breakpoint_caveat` | paper breakpoint >=0.5 != WHO CC; reclassify at 1.0 / 0.25 first | — | — |
| `genotype_pipeline_blocked` | True | — | — |

## external_km/e_km_cohort

Descriptive · [Source JSON](../results/approaches/external_km/e_km_cohort/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `n_susceptible` | 757 | — | — |
| `prevalence` | 0.04419191919191919 | — | — |
| `quality` | MEDIUM | — | — |
| `assay_cc_undocumented` | True | — | — |
| `zero_training_overlap` | True | — | — |
| `n_overlap` | 0 | — | — |
| `genotype_pipeline_blocked` | True | — | — |
| `n_lineage2` | 559 | — | — |
| `n_lineage4` | 198 | — | — |
| `n_mixed` | 20 | — | — |
| `n_lineage1` | 9 | — | — |
| `n_lineage3` | 6 | — | — |
| `nR_lineage2` | 22 | — | — |
| `nR_lineage4` | 9 | — | — |
| `nR_lineage1` | 4 | — | — |

[lineage_stratification.csv](../results/approaches/external_km/e_km_cohort/lineage_stratification.csv)

## external_km/e_km_validation

Descriptive · [Source JSON](../results/approaches/external_km/e_km_validation/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |
| `n_with_variants` | 790 | — | — |
| `cat_firm` | 0.7752525252525253 | — | — |
| `cat_sens_firm` | 0.7916666666666666 | — | — |
| `cat_spec_firm` | 0.988135593220339 | — | — |
| `cat_sens_U_as_S` | 0.5428571428571428 | — | — |
| `cat_spec_U_as_S` | 0.9907529722589168 | — | — |
| `cat_sens_U_as_R` | 0.8571428571428571 | — | — |
| `cat_spec_U_as_R` | 0.7701453104359313 | — | — |
| `cat_n_U` | 178 | — | — |
| `cat_n_U_resistant` | 11 | — | — |
| `model_auc` | 0.8681826759765995 | — | — |
| `model_binary_sens` | 0.8571428571428571 | — | — |
| `model_binary_spec` | 0.7727873183619551 | — | — |
| `model_sens_at_spec_0.95` | 0.6857142857142857 | — | — |
| `model_sens_at_spec_0.97` | 0.45714285714285713 | — | — |
| `lin_lineage1_sens_firm` | 1.0 | — | — |
| `lin_lineage1_spec_firm` | 1.0 | — | — |
| `lin_lineage2_sens_firm` | 0.6428571428571429 | — | — |
| `lin_lineage2_spec_firm` | 0.9896907216494846 | — | — |
| `lin_lineage4_sens_firm` | 1.0 | — | — |
| `lin_lineage4_spec_firm` | 0.9887005649717514 | — | — |

[metrics.csv](../results/approaches/external_km/e_km_validation/metrics.csv) · [lineage_stratification.csv](../results/approaches/external_km/e_km_validation/lineage_stratification.csv)

## external_sobol/e_sobol_inventory

Descriptive · [Source JSON](../results/approaches/external_sobol/e_sobol_inventory/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_accessions` | 744 | — | — |
| `country` | South Africa | — | — |
| `claimed_bdst_pdst_n` | 423 | — | — |
| `claimed_pdst_n_verified` | False | — | — |
| `assay` | MGIT 1.0 (per paper; assay-matched to NICD) | — | — |
| `paper_89_is_genotypic` | True | — | — |
| `genotype_pipeline_blocked` | True | — | — |

## head_to_head/e05b_comparison

Descriptive · [Source JSON](../results/approaches/head_to_head/e05b_comparison/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `lr_model_auc` | 0.9085389366535497 | — | — |
| `lr_model_auprc` | 0.6836352010125266 | — | — |
| `lr_model_binary_sens` | 0.8348729792147807 | — | — |
| `lr_model_binary_spec` | 0.9481003453917469 | — | — |
| `lr_model_sens_at_spec_0.97` | 0.7817551963048499 | — | — |
| `lr_model_sens_at_spec_0.985` | 0.6039260969976905 | — | — |
| `lr_l1_auc` | 0.9053351836512614 | — | — |
| `lr_l1_auprc` | 0.6752893399877362 | — | — |
| `lr_l1_binary_sens` | 0.8394919168591224 | — | — |
| `lr_l1_binary_spec` | 0.9454644610070896 | — | — |
| `lr_l1_sens_at_spec_0.97` | 0.789838337182448 | — | — |
| `lr_l1_sens_at_spec_0.985` | 0.5993071593533488 | — | — |
| `rf_model_auc` | 0.9093575470006923 | — | — |
| `rf_model_auprc` | 0.6818038144317877 | — | — |
| `rf_model_binary_sens` | 0.8337182448036952 | — | — |
| `rf_model_binary_spec` | 0.9548263952008725 | — | — |
| `rf_model_sens_at_spec_0.97` | 0.8048498845265589 | — | — |
| `rf_model_sens_at_spec_0.985` | 0.6593533487297921 | — | — |
| `hgb_model_auc` | 0.9052400403369869 | — | — |
| `hgb_model_auprc` | 0.678652962897792 | — | — |
| `hgb_model_binary_sens` | 0.8371824480369515 | — | — |
| `hgb_model_binary_spec` | 0.9528267587711325 | — | — |
| `hgb_model_sens_at_spec_0.97` | 0.8140877598152425 | — | — |
| `hgb_model_sens_at_spec_0.985` | 0.625866050808314 | — | — |
| `svm_model_auc` | 0.8953331181019786 | — | — |
| `svm_model_auprc` | 0.6828598661710699 | — | — |
| `svm_model_binary_sens` | 0.7979214780600462 | — | — |
| `svm_model_binary_spec` | 0.9765497182330486 | — | — |
| `svm_model_sens_at_spec_0.97` | 0.8013856812933026 | — | — |
| `svm_model_sens_at_spec_0.985` | 0.6732101616628176 | — | — |

[comparison.csv](../results/approaches/head_to_head/e05b_comparison/comparison.csv)

## head_to_head/e21_comparison

Descriptive · [Source JSON](../results/approaches/head_to_head/e21_comparison/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `S1_leader` | rf_tuned | — | — |

[comparison.csv](../results/approaches/head_to_head/e21_comparison/comparison.csv)

## head_to_head/g7_adlard

Descriptive · [Source JSON](../results/approaches/head_to_head/g7_adlard/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `shuffled_firm` | 0.9448938321536906 | — | — |
| `shuffled_sens_firm` | 0.7955223880597015 | — | — |
| `shuffled_spec_firm` | 0.9837822458270106 | — | — |
| `shuffled_n_U` | 654 | — | — |
| `grouped_firm` | 0.944304010785305 | — | — |
| `grouped_sens_firm` | 0.7924242424242425 | — | — |
| `grouped_spec_firm` | 0.983502417749123 | — | — |
| `grouped_n_U` | 661 | — | — |
| `sens_firm_shuffled_minus_grouped` | 0.003098145635459071 | — | — |
| `ghosh_reconstructable` | False | — | — |

[shuffled_vs_grouped.csv](../results/approaches/head_to_head/g7_adlard/shuffled_vs_grouped.csv)

## head_to_head/g7_who_v2

Descriptive · [Source JSON](../results/approaches/head_to_head/g7_who_v2/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `who_frs0.1_firm` | 0.9607347489046174 | — | — |
| `who_frs0.1_sens_firm` | 0.8010899182561307 | — | — |
| `who_frs0.1_spec_firm` | 0.9811586051743532 | — | — |
| `who_frs0.1_sens_U_as_S` | 0.6789838337182448 | — | — |
| `who_frs0.1_sens_U_as_R` | 0.8314087759815243 | — | — |
| `who_frs0.25_firm` | 0.961071789686552 | — | — |
| `who_frs0.25_sens_firm` | 0.7679558011049724 | — | — |
| `who_frs0.25_spec_firm` | 0.9827747612806591 | — | — |
| `who_frs0.25_sens_U_as_S` | 0.6420323325635104 | — | — |
| `who_frs0.25_sens_U_as_R` | 0.8060046189376443 | — | — |
| `who_frs0.75_firm` | 0.9679811257162116 | — | — |
| `who_frs0.75_sens_firm` | 0.560625814863103 | — | — |
| `who_frs0.75_spec_firm` | 0.9868482417684917 | — | — |
| `who_frs0.75_sens_U_as_S` | 0.49653579676674364 | — | — |
| `who_frs0.75_sens_U_as_R` | 0.6108545034642032 | — | — |
| `our_catalogue_grouped_sens_firm` | 0.7924242424242425 | — | — |
| `our_catalogue_grouped_spec_firm` | 0.983502417749123 | — | — |
| `our_model_ternary_sens_among_firm` | 0.7346938775510204 | — | — |
| `our_model_ternary_spec_among_firm` | 0.9889201877934273 | — | — |

[who_vs_ours.csv](../results/approaches/head_to_head/g7_who_v2/who_vs_ours.csv)

## hybrid/e09_hybrid

Passed · [Source JSON](../results/approaches/hybrid/e09_hybrid/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_U` | 661 | — | — |
| `n_U_resistant` | 206 | — | — |
| `auc_ml_within_U` | 0.7442227675237384 | 0.744 | 0.03 |
| `resolved_S` | 173 | 173 | 15 |
| `resolved_S_resistant` | 17 | 17 | 15 |
| `resolved_R` | 126 | 126 | 15 |
| `resolved_R_susceptible` | 51 | 51 | 15 |
| `remain_U` | 362 | 362 | 15 |
| `remain_U_resistant` | 114 | 114 | 15 |

## mic_audit/e17_borderline_mic

Descriptive · [Source JSON](../results/approaches/mic_audit/e17_borderline_mic/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_borderline` | 454 | — | — |
| `n_borderline_resistant` | 191 | — | — |
| `borderline_share_of_positives` | 0.22055427251732102 | — | — |
| `n_cry_borderline` | 236 | — | — |
| `n_nicd_borderline` | 218 | — | — |
| `n_nicd_mic_available` | 612 | — | — |
| `full_auc` | 0.9085389366535497 | — | — |
| `full_binary_sens` | 0.8348729792147807 | — | — |
| `full_binary_spec` | 0.9481003453917469 | — | — |
| `full_sens_at_spec_0.985` | 0.6039260969976905 | — | — |
| `full_n` | 11868 | — | — |
| `full_n_resistant` | 866 | — | — |
| `excl_borderline_auc` | 0.9044757598645298 | — | — |
| `excl_borderline_binary_sens` | 0.8237037037037037 | — | — |
| `excl_borderline_binary_spec` | 0.9555824564670826 | — | — |
| `excl_borderline_sens_at_spec_0.985` | 0.6577777777777778 | — | — |
| `excl_borderline_n` | 11414 | — | — |
| `excl_borderline_n_resistant` | 675 | — | — |
| `delta_auc_excl_minus_full` | -0.004063176789019907 | — | — |

[borderline_by_mic.csv](../results/approaches/mic_audit/e17_borderline_mic/borderline_by_mic.csv) · [full_vs_excluded.csv](../results/approaches/mic_audit/e17_borderline_mic/full_vs_excluded.csv)

## panel_audit/e24_distinct_isolate_coverage

Descriptive · [Source JSON](../results/approaches/panel_audit/e24_distinct_isolate_coverage/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `total_resistant` | 866 | — | — |
| `known_locus_resistant` | 729 | — | — |
| `invisible_resistant_no_core_variant` | 137 | — | — |

[panel_summary.csv](../results/approaches/panel_audit/e24_distinct_isolate_coverage/panel_summary.csv)

## pillar1_posterior/e25_invisible_mic

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e25_invisible_mic/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `CRyPTIC_invisible_resistant_with_mic` | 26 | — | — |
| `CRyPTIC_invisible_borderline_share` | 0.34615384615384615 | — | — |
| `NICD_invisible_resistant_with_mic` | 29 | — | — |
| `NICD_invisible_borderline_share` | 0.4827586206896552 | — | — |
| `noise_explanation_supported` | False | — | — |

[band_counts.csv](../results/approaches/pillar1_posterior/e25_invisible_mic/band_counts.csv) · [readings.csv](../results/approaches/pillar1_posterior/e25_invisible_mic/readings.csv)

## pillar1_posterior/e26_lineage_baseline

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e26_lineage_baseline/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_lineage1` | 517 | — | — |
| `n_lineage2` | 3615 | — | — |
| `n_lineage3` | 682 | — | — |
| `n_lineage4` | 4834 | — | — |
| `include_term_lineage1` | True | — | — |
| `include_term_lineage3` | False | — | — |

[lineage_shifts.csv](../results/approaches/pillar1_posterior/e26_lineage_baseline/lineage_shifts.csv)

## pillar1_posterior/e27_class_site_coverage

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e27_class_site_coverage/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `qualifying_cells` | 11 | — | — |
| `coverage_primary_tau` | 0.45454545454545453 | — | — |
| `verdict` | demote_to_descriptive | — | — |
| `coverage_pooled_tau_0.5` | 0.36363636363636365 | — | — |
| `coverage_pooled_tau_0.85` | 0.45454545454545453 | — | — |
| `coverage_pooled_tau_1.2` | 0.45454545454545453 | — | — |

[coverage_summary.csv](../results/approaches/pillar1_posterior/e27_class_site_coverage/coverage_summary.csv) · [cells.csv](../results/approaches/pillar1_posterior/e27_class_site_coverage/cells.csv)

## pillar1_posterior/e28_demotion_holdout

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e28_demotion_holdout/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `pepQ_missense_heldout_patients` | 178 | — | — |
| `pepQ_missense_heldout_resistant_patients` | 1 | — | — |
| `pepQ_missense_upper95` | 0.026372284802073202 | — | — |
| `pepQ_missense_verdict` | pass | — | — |
| `pepQ_missense_heldout_CRyPTIC_resistant` | 0/176 | — | — |
| `pepQ_missense_heldout_NICD_resistant` | 1/7 | — | — |
| `atpE_other_heldout_patients` | 0 | — | — |
| `atpE_other_heldout_resistant_patients` | 0 | — | — |
| `atpE_other_verdict` | inconclusive | — | — |
| `atpE_other_heldout_CRyPTIC_resistant` | 0/2 | — | — |

[holdout_cells.csv](../results/approaches/pillar1_posterior/e28_demotion_holdout/holdout_cells.csv)

## pillar1_posterior/e29_c11a_modifier

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e29_c11a_modifier/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `primary_shift_log2` | -2.476441353012195 | — | — |
| `primary_ci_low` | -2.6875893868311227 | — | — |
| `primary_ci_high` | -2.2664201920028773 | — | — |
| `primary_n_solo` | 57 | — | — |
| `primary_n_comparator` | 188 | — | — |
| `c11a_is_modifier` | True | — | — |

[shifts.csv](../results/approaches/pillar1_posterior/e29_c11a_modifier/shifts.csv)

## pillar1_posterior/e30_stratified_vs_pooled

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e30_stratified_vs_pooled/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `coverage_pooled` | 0.45454545454545453 | — | — |
| `coverage_oracle_prevalence` | 0.9090909090909091 | — | — |
| `oracle_gain` | 0.45454545454545453 | — | — |
| `improves` | True | — | — |
| `classes_with_pooled_vs_stratified_gap` | 2 | — | — |
| `variants_flagged_lowers_resistance` | 1 | — | — |
| `variants_with_source_conflict` | 1 | — | — |

[class_ratios.csv](../results/approaches/pillar1_posterior/e30_stratified_vs_pooled/class_ratios.csv) · [variant_ratios.csv](../results/approaches/pillar1_posterior/e30_stratified_vs_pooled/variant_ratios.csv) · [coverage_by_model.csv](../results/approaches/pillar1_posterior/e30_stratified_vs_pooled/coverage_by_model.csv)

## pillar1_posterior/e31_floor_aggregation_sweep

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e31_floor_aggregation_sweep/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `control_auc` | 0.9085389366535497 | — | — |
| `control_logloss` | 0.13046446012603566 | — | — |
| `best_candidate_by_logloss` | AG1 | — | — |
| `best_logloss` | 0.12546926312284404 | — | — |
| `best_logloss_gain_over_control` | 0.00499519700319162 | — | — |
| `control_km_auc` | 0.8681826759765995 | — | — |
| `km_gate_evaluated` | True | — | — |
| `any_candidate_promotable` | False | — | — |

[candidates.csv](../results/approaches/pillar1_posterior/e31_floor_aggregation_sweep/candidates.csv)

## pillar1_posterior/e32_epistasis_hill_split

Descriptive · [Source JSON](../results/approaches/pillar1_posterior/e32_epistasis_hill_split/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `control_auc` | 0.9085389366535497 | — | — |
| `control_logloss` | 0.13046446012603566 | — | — |
| `best_candidate_by_logloss` | H10 | — | — |
| `best_logloss` | 0.12367523467067684 | — | — |
| `best_logloss_gain_over_control` | 0.006789225455358816 | — | — |
| `control_km_auc` | 0.8681826759765995 | — | — |
| `km_gate_evaluated` | True | — | — |
| `any_candidate_promotable` | False | — | — |

[candidates.csv](../results/approaches/pillar1_posterior/e32_epistasis_hill_split/candidates.csv)

## predictive_values/e13_ppv_npv

Passed · [Source JSON](../results/approaches/predictive_values/e13_ppv_npv/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `model_ppv_0.01` | 0.1435986159169549 | 0.14 | 0.02 |
| `model_npv_0.01` | 0.9981957121630227 | 0.998 | 0.003 |
| `cat_ppv_0.01` | 0.33277169334456597 | 0.33 | 0.02 |
| `cat_npv_0.01` | 0.9978489336856985 | 0.998 | 0.003 |
| `model_ppv_0.02` | 0.2530487804878047 | 0.25 | 0.02 |
| `model_npv_0.02` | 0.996361301369863 | 0.996 | 0.003 |
| `cat_ppv_0.02` | 0.5019059720457432 | 0.5 | 0.02 |
| `cat_npv_0.02` | 0.9956634865568084 | 0.996 | 0.003 |
| `model_ppv_0.05` | 0.4662921348314604 | 0.47 | 0.02 |
| `model_npv_0.05` | 0.990669593852909 | 0.991 | 0.003 |
| `cat_ppv_0.05` | 0.7221206581352833 | 0.72 | 0.02 |
| `cat_npv_0.05` | 0.9888924151063155 | 0.989 | 0.003 |
| `model_ppv_0.1` | 0.6484374999999998 | 0.65 | 0.02 |
| `model_npv_0.1` | 0.9805045871559633 | 0.981 | 0.003 |
| `cat_ppv_0.1` | 0.8458244111349036 | 0.85 | 0.02 |
| `cat_npv_0.1` | 0.9768365320979484 | 0.977 | 0.003 |

[ppv_npv.csv](../results/approaches/predictive_values/e13_ppv_npv/ppv_npv.csv)

## prevalence_correction/e10_prevalence_shift

Passed · [Source JSON](../results/approaches/prevalence_correction/e10_prevalence_shift/results.json)

This comparison used known target prevalence. It does not validate estimating prevalence from an unlabeled batch or transferring calibration to a new lab.

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `CRyPTIC_to_NICD_ece_raw` | 0.5684131836680266 | 0.568 | 0.03 |
| `CRyPTIC_to_NICD_ece_adj` | 0.10120066429985355 | 0.101 | 0.03 |
| `CRyPTIC_to_NICD_brier_raw` | 0.5009009962128409 | 0.501 | 0.02 |
| `CRyPTIC_to_NICD_brier_adj` | 0.12376224807239711 | 0.124 | 0.02 |
| `NICD_to_CRyPTIC_ece_raw` | 0.28816773432562826 | 0.288 | 0.01 |
| `NICD_to_CRyPTIC_ece_adj` | 0.012789839603910978 | 0.013 | 0.01 |
| `NICD_to_CRyPTIC_brier_raw` | 0.10203671807064739 | 0.102 | 0.005 |
| `NICD_to_CRyPTIC_brier_adj` | 0.016917730721914482 | 0.017 | 0.005 |

[prevalence_shift.csv](../results/approaches/prevalence_correction/e10_prevalence_shift/prevalence_shift.csv)

## priority_list/e12_variant_priority

Passed · [Source JSON](../results/approaches/priority_list/e12_variant_priority/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_U` | 661 | — | — |
| `n_distinct_sets` | 332 | 332 | 15 |
| `top5_coverage` | 0.27685325264750377 | 0.28 | 0.03 |
| `top10_coverage` | 0.3434190620272315 | 0.34 | 0.03 |
| `top20_coverage` | 0.3978819969742814 | 0.4 | 0.03 |
| `top50_coverage` | 0.4962178517397882 | 0.5 | 0.03 |
| `largest_set` | Rv0678@c-11a | — | — |
| `largest_set_n` | 102 | — | — |
| `largest_set_pctR` | 0.08823529411764706 | — | — |

[top_sets.csv](../results/approaches/priority_list/e12_variant_priority/top_sets.csv) · [evidence_cards.csv](../results/approaches/priority_list/e12_variant_priority/evidence_cards.csv)

## research_archive/g8_evaluation_context

Descriptive · [Source JSON](../results/approaches/research_archive/g8_evaluation_context/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `interval_level` | 0.95 | — | — |
| `bootstrap_replicates` | 500 | — | — |
| `n_resistant` | 866 | — | — |
| `n_resistant_without_retained_core_variant` | 137 | — | — |
| `fraction_without_retained_core_variant` | 0.1581986143187067 | — | — |

[intervals.csv](../results/approaches/research_archive/g8_evaluation_context/intervals.csv)

## ship_decision/e19_km_veto

Descriptive · [Source JSON](../results/approaches/ship_decision/e19_km_veto/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `cat_sens_firm_off` | 0.7916666666666666 | — | — |
| `cat_spec_firm_off` | 0.988135593220339 | — | — |
| `cat_n_U_off` | 178 | — | — |
| `cat_sens_firm_on` | 0.7916666666666666 | — | — |
| `cat_spec_firm_on` | 0.988135593220339 | — | — |
| `cat_n_U_on` | 178 | — | — |
| `n_flips` | 0 | — | — |
| `n_flips_resistant` | 0 | — | — |
| `n_flips_susceptible` | 0 | — | — |
| `n_true_R_to_S` | 0 | — | — |
| `all_flips_R_to_U` | True | — | — |
| `n_isolates` | 792 | — | — |
| `n_resistant` | 35 | — | — |
| `zero_training_overlap` | True | — | — |
| `model_auc` | 0.8681826759765995 | — | — |

[lineage_stratification.csv](../results/approaches/ship_decision/e19_km_veto/lineage_stratification.csv)

## ship_decision/e19_ladder_summary

Descriptive · [Source JSON](../results/approaches/ship_decision/e19_ladder_summary/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `model` | models/lr_model | — | — |
| `epistatic_veto` | True | — | — |

[ladder.csv](../results/approaches/ship_decision/e19_ladder_summary/ladder.csv)

## source_confounding/e38_error_anatomy

Descriptive · [Source JSON](../results/approaches/source_confounding/e38_error_anatomy/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `s1_pooled_n` | 11868 | — | — |
| `s1_pooled_n_resistant` | 866 | — | — |
| `s1_pooled_auc` | 0.9085389366535497 | — | — |
| `s1_pooled_flag_sens` | 0.8348729792147807 | — | — |
| `s1_pooled_flag_spec` | 0.9481003453917469 | — | — |
| `s1_cryptic_n` | 10704 | — | — |
| `s1_cryptic_n_resistant` | 83 | — | — |
| `s1_cryptic_auc` | 0.808243613754519 | — | — |
| `s1_cryptic_flag_sens` | 0.6746987951807228 | — | — |
| `s1_cryptic_flag_spec` | 0.9507579323980793 | — | — |
| `s1_nicd_n` | 1164 | — | — |
| `s1_nicd_n_resistant` | 783 | — | — |
| `s1_nicd_auc` | 0.9072984650865002 | — | — |
| `s1_nicd_flag_sens` | 0.8518518518518519 | — | — |
| `s1_nicd_flag_spec` | 0.8740157480314961 | — | — |
| `km_n` | 792 | — | — |
| `km_n_resistant` | 35 | — | — |
| `km_auc` | 0.8681826759765995 | — | — |
| `km_flag_sens` | 0.8571428571428571 | — | — |
| `km_flag_spec` | 0.7727873183619551 | — | — |
| `share_of_resistant_from_NICD` | 0.9041570438799076 | — | — |
| `share_of_susceptible_from_CRyPTIC` | 0.9653699327395019 | — | — |
| `s1_false_negatives` | 143 | — | — |
| `s1_false_positives` | 571 | — | — |
| `s1_fn_only_pump_or_no_variant` | 137 | — | — |
| `c11a_alone_pooled_n` | 102 | — | — |
| `c11a_alone_pooled_resistant` | 9 | — | — |
| `pooled_baseline` | 0.07296932928884395 | — | — |
| `c11a_alone_CRyPTIC_n` | 57 | — | — |
| `c11a_alone_CRyPTIC_resistant` | 0 | — | — |
| `c11a_alone_CRyPTIC_odds_ratio` | 1.1001822442072375 | — | — |
| `c11a_alone_CRyPTIC_source_baseline` | 0.007754110612855008 | — | — |
| `c11a_alone_NICD_n` | 45 | — | — |
| `c11a_alone_NICD_resistant` | 9 | — | — |
| `c11a_alone_NICD_odds_ratio` | 0.11610672373692263 | — | — |
| `c11a_alone_NICD_source_baseline` | 0.6726804123711341 | — | — |
| `c11a_alone_KM_n` | 130 | — | — |
| `c11a_alone_KM_resistant` | 2 | — | — |
| `c11a_alone_KM_odds_ratio` | 0.36558452871827635 | — | — |
| `c11a_alone_KM_source_baseline` | 0.04419191919191919 | — | — |
| `km_false_positives` | 172 | — | — |
| `km_false_positives_c11a_alone` | 127 | — | — |
| `km_c11a_alone_mean_p` | 0.05929553340388283 | — | — |
| `km_t_bin` | 0.023 | — | — |
| `resistant_without_core_variant` | 137 | — | — |
| `resistant_total` | 866 | — | — |
| `sensitivity_ceiling_core_genes` | 0.8418013856812934 | — | — |
| `auc_model_oof` | 0.9085389366535497 | — | — |
| `auc_in_sample_oracle_exact_variant_set` | 0.9531902240743129 | — | — |
| `n_distinct_variant_sets` | 871 | — | — |

[within_source.csv](../results/approaches/source_confounding/e38_error_anatomy/within_source.csv) · [s1_false_negatives.csv](../results/approaches/source_confounding/e38_error_anatomy/s1_false_negatives.csv) · [s1_false_positives.csv](../results/approaches/source_confounding/e38_error_anatomy/s1_false_positives.csv) · [class_by_source.csv](../results/approaches/source_confounding/e38_error_anatomy/class_by_source.csv) · [c11a_by_source.csv](../results/approaches/source_confounding/e38_error_anatomy/c11a_by_source.csv) · [km_false_positives_by_set.csv](../results/approaches/source_confounding/e38_error_anatomy/km_false_positives_by_set.csv)

## source_confounding/e39_synthetic_pipeline

Descriptive · [Source JSON](../results/approaches/source_confounding/e39_synthetic_pipeline/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `replicates` | 20 | — | — |
| `bayes_auc_unselected` | 0.8357024592549404 | — | — |
| `bayes_J_unselected` | 0.66463263109689 | — | — |
| `s1_auc_mean` | 0.805173789202823 | — | — |
| `s1_auc_gap_to_bayes` | 0.030528670052117346 | — | — |
| `s1_ece_mean` | 0.0011704954687897285 | — | — |
| `s1_J_mean` | 0.6495054892020155 | — | — |
| `s1_check_auc_within_0.01` | False | — | — |
| `s1_check_ece_below_0.02` | True | — | — |
| `s2_neutral_true_p_unselected` | 0.004 | — | — |
| `s2_neutral_mean_p_base` | 0.09968627906639889 | — | — |
| `s2_neutral_mean_p_m1` | 0.003382197102561097 | — | — |
| `s2_neutral_flag_rate_B0` | 1.0 | — | — |
| `s2_neutral_flag_rate_B1` | 0.27845521570049325 | — | — |
| `s2_neutral_flag_rate_M1T0` | 0.6378275037639624 | — | — |
| `s2_neutral_flag_rate_M1T1` | 0.0 | — | — |
| `s2_source_coef_mean` | 4.385394933867711 | — | — |
| `s3_auc_unselected_base` | 0.8163726432962246 | — | — |
| `s3_auc_unselected_m1` | 0.8033961773405377 | — | — |
| `s2_unselected_auc_B0` | 0.8195350950894355 | — | — |
| `s2_unselected_spec_B0` | 0.9591248705978366 | — | — |
| `s2_unselected_sens_B0` | 0.6958704334730322 | — | — |
| `s2_unselected_J_B0` | 0.6549953040708688 | — | — |
| `s2_unselected_auc_B1` | 0.8195350950894355 | — | — |
| `s2_unselected_spec_B1` | 0.9663731479185552 | — | — |
| `s2_unselected_sens_B1` | 0.6896416390108093 | — | — |
| `s2_unselected_J_B1` | 0.6560147869293644 | — | — |
| `s2_unselected_auc_M1T0` | 0.8103115838803845 | — | — |
| `s2_unselected_spec_M1T0` | 0.962522446278296 | — | — |
| `s2_unselected_sens_M1T0` | 0.6925667058119177 | — | — |
| `s2_unselected_J_M1T0` | 0.6550891520902138 | — | — |
| `s2_unselected_auc_M1T1` | 0.8103115838803845 | — | — |
| `s2_unselected_spec_M1T1` | 0.9677193490527299 | — | — |
| `s2_unselected_sens_M1T1` | 0.6906379168112109 | — | — |
| `s2_unselected_J_M1T1` | 0.6583572658639409 | — | — |
| `s3_check_m1_auc_within_0.01` | False | — | — |
| `s2_bayes_flagged_neutral` | False | — | — |
| `diag_s1_gap_to_bayes_x1` | 0.043144918121279296 | — | — |
| `diag_s1_n_resistant_x1` | 83.66666666666667 | — | — |
| `diag_s1_gap_to_bayes_x4` | 0.01103576388743932 | — | — |
| `diag_s1_n_resistant_x4` | 364.6666666666667 | — | — |
| `diag_s1_gap_to_bayes_x16` | 0.0026360854764084416 | — | — |
| `diag_s1_n_resistant_x16` | 1449.6666666666667 | — | — |
| `diag_s1_gap_to_bayes_x64` | 0.0028092902206457624 | — | — |
| `diag_s1_n_resistant_x64` | 5734.666666666667 | — | — |
| `diag_s3_gap_to_bayes_B0_x64` | 0.0004577007260616976 | — | — |
| `diag_s3_gap_to_bayes_M1T0_x64` | 0.003548535634208464 | — | — |
| `s2_paired_auc_M1T0_minus_B0_mean` | -0.009223511209050867 | — | — |
| `s2_paired_auc_M1T0_minus_B0_se` | 0.003643839167350204 | — | — |
| `s3_paired_auc_M1T0_minus_B0_mean` | -0.012976465955686972 | — | — |
| `s3_paired_auc_M1T0_minus_B0_se` | 0.0036156387935958392 | — | — |

[summary_by_cell.csv](../results/approaches/source_confounding/e39_synthetic_pipeline/summary_by_cell.csv) · [per_replicate.csv](../results/approaches/source_confounding/e39_synthetic_pipeline/per_replicate.csv) · [neutral_class.csv](../results/approaches/source_confounding/e39_synthetic_pipeline/neutral_class.csv) · [truth.csv](../results/approaches/source_confounding/e39_synthetic_pipeline/truth.csv) · [posthoc_diagnostic.csv](../results/approaches/source_confounding/e39_synthetic_pipeline/posthoc_diagnostic.csv)

## source_confounding/e40_source_adjusted

Descriptive · [Source JSON](../results/approaches/source_confounding/e40_source_adjusted/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `replicates_bootstrap` | 500 | — | — |
| `source_coefficient_mean_over_folds` | 4.563150639206978 | — | — |
| `control_KM_auc_B0` | 0.8681826759765995 | — | — |
| `control_E04_scores_reproduced` | True | — | — |
| `s1_balanced_J_B0` | 0.675662163731075 | — | — |
| `s1_J_unselected_B0` | 0.6254567275788021 | — | — |
| `s1_J_enriched_B0` | 0.7258675998833479 | — | — |
| `s1_unselected_auc_B0` | 0.808243613754519 | — | — |
| `s1_unselected_sens_B0` | 0.6746987951807228 | — | — |
| `s1_unselected_spec_B0` | 0.9507579323980793 | — | — |
| `s1_enriched_auc_B0` | 0.9072984650865002 | — | — |
| `s1_enriched_sens_B0` | 0.8518518518518519 | — | — |
| `s1_enriched_spec_B0` | 0.8740157480314961 | — | — |
| `km_J_B0` | 0.6299301755048123 | — | — |
| `km_auc_B0` | 0.8681826759765995 | — | — |
| `km_sens_B0` | 0.8571428571428571 | — | — |
| `km_spec_B0` | 0.7727873183619551 | — | — |
| `km_false_alarms_B0` | 172 | — | — |
| `km_threshold_B0` | 0.023 | — | — |
| `s1_balanced_J_B1` | 0.6794798461438996 | — | — |
| `s1_J_unselected_B1` | 0.6006105204170415 | — | — |
| `s1_J_enriched_B1` | 0.7583491718707576 | — | — |
| `s1_unselected_auc_B1` | 0.808243613754519 | — | — |
| `s1_unselected_sens_B1` | 0.6385542168674698 | — | — |
| `s1_unselected_spec_B1` | 0.9620563035495716 | — | — |
| `s1_enriched_auc_B1` | 0.9072984650865002 | — | — |
| `s1_enriched_sens_B1` | 0.8160919540229885 | — | — |
| `s1_enriched_spec_B1` | 0.9422572178477691 | — | — |
| `km_J_B1` | 0.6394791470088697 | — | — |
| `km_auc_B1` | 0.8681826759765995 | — | — |
| `km_sens_B1` | 0.6857142857142857 | — | — |
| `km_spec_B1` | 0.9537648612945839 | — | — |
| `km_false_alarms_B1` | 35 | — | — |
| `km_threshold_B1` | 0.0638 | — | — |
| `s1_balanced_J_M1T0` | 0.717359052654345 | — | — |
| `s1_J_unselected_M1T0` | 0.6311059131545482 | — | — |
| `s1_J_enriched_M1T0` | 0.8036121921541417 | — | — |
| `s1_unselected_auc_M1T0` | 0.7990858074988969 | — | — |
| `s1_unselected_sens_M1T0` | 0.6746987951807228 | — | — |
| `s1_unselected_spec_M1T0` | 0.9564071179738255 | — | — |
| `s1_enriched_auc_M1T0` | 0.9137713149840945 | — | — |
| `s1_enriched_sens_M1T0` | 0.8403575989782887 | — | — |
| `s1_enriched_spec_M1T0` | 0.963254593175853 | — | — |
| `km_J_M1T0` | 0.7185884129080959 | — | — |
| `km_auc_M1T0` | 0.8656538969616908 | — | — |
| `km_sens_M1T0` | 0.7714285714285715 | — | — |
| `km_spec_M1T0` | 0.9471598414795245 | — | — |
| `km_false_alarms_M1T0` | 40 | — | — |
| `km_threshold_M1T0` | 0.0033 | — | — |
| `s1_balanced_J_M1T1` | 0.7181183498514085 | — | — |
| `s1_J_unselected_M1T1` | 0.6300702291323281 | — | — |
| `s1_J_enriched_M1T1` | 0.806166470570489 | — | — |
| `s1_unselected_auc_M1T1` | 0.7990858074988969 | — | — |
| `s1_unselected_sens_M1T1` | 0.6746987951807228 | — | — |
| `s1_unselected_spec_M1T1` | 0.9553714339516053 | — | — |
| `s1_enriched_auc_M1T1` | 0.9137713149840945 | — | — |
| `s1_enriched_sens_M1T1` | 0.842911877394636 | — | — |
| `s1_enriched_spec_M1T1` | 0.963254593175853 | — | — |
| `km_J_M1T1` | 0.7185884129080959 | — | — |
| `km_auc_M1T1` | 0.8656538969616908 | — | — |
| `km_sens_M1T1` | 0.7714285714285715 | — | — |
| `km_spec_M1T1` | 0.9471598414795245 | — | — |
| `km_false_alarms_M1T1` | 40 | — | — |
| `km_threshold_M1T1` | 0.0033 | — | — |
| `B1_delta_balanced_J` | 0.0038176824128245412 | — | — |
| `B1_delta_balanced_J_ci_low` | -0.02401263693292948 | — | — |
| `B1_delta_balanced_J_ci_high` | 0.026756920885774544 | — | — |
| `B1_delta_J_unselected` | -0.02484620716176056 | — | — |
| `B1_delta_J_unselected_ci_low` | -0.07059883212240572 | — | — |
| `B1_delta_J_unselected_ci_high` | 0.01154944098731536 | — | — |
| `B1_delta_J_enriched` | 0.03248157198740964 | — | — |
| `B1_delta_J_enriched_ci_low` | 0.002001817147956392 | — | — |
| `B1_delta_J_enriched_ci_high` | 0.06012787182692756 | — | — |
| `B1_delta_auc_unselected` | 0.0 | — | — |
| `B1_delta_auc_unselected_ci_low` | 0.0 | — | — |
| `B1_delta_auc_unselected_ci_high` | 0.0 | — | — |
| `B1_delta_auc_enriched` | 0.0 | — | — |
| `B1_delta_auc_enriched_ci_low` | 0.0 | — | — |
| `B1_delta_auc_enriched_ci_high` | 0.0 | — | — |
| `B1_rule_i_balanced_J_rise` | False | — | — |
| `B1_rule_ii_no_auc_loss` | True | — | — |
| `B1_rule_iii_km_J_not_lower` | True | — | — |
| `B1_supported` | False | — | — |
| `M1T0_delta_balanced_J` | 0.04169688892326995 | — | — |
| `M1T0_delta_balanced_J_ci_low` | 0.027208839443345387 | — | — |
| `M1T0_delta_balanced_J_ci_high` | 0.057174102608368284 | — | — |
| `M1T0_delta_J_unselected` | 0.0056491855757461185 | — | — |
| `M1T0_delta_J_unselected_ci_low` | 0.004235633305181713 | — | — |
| `M1T0_delta_J_unselected_ci_high` | 0.007152365908015345 | — | — |
| `M1T0_delta_J_enriched` | 0.07774459227079378 | — | — |
| `M1T0_delta_J_enriched_ci_low` | 0.04988782542801516 | — | — |
| `M1T0_delta_J_enriched_ci_high` | 0.10887537269290483 | — | — |
| `M1T0_delta_auc_unselected` | -0.009157806255622125 | — | — |
| `M1T0_delta_auc_unselected_ci_low` | -0.025952122135799057 | — | — |
| `M1T0_delta_auc_unselected_ci_high` | 0.007742294018397753 | — | — |
| `M1T0_delta_auc_enriched` | 0.006472849897594224 | — | — |
| `M1T0_delta_auc_enriched_ci_low` | -0.0027260492591627437 | — | — |
| `M1T0_delta_auc_enriched_ci_high` | 0.014596317455712958 | — | — |
| `M1T0_rule_i_balanced_J_rise` | True | — | — |
| `M1T0_rule_ii_no_auc_loss` | True | — | — |
| `M1T0_rule_iii_km_J_not_lower` | True | — | — |
| `M1T0_supported` | True | — | — |
| `M1T1_delta_balanced_J` | 0.04245618612033353 | — | — |
| `M1T1_delta_balanced_J_ci_low` | 0.02711347717294755 | — | — |
| `M1T1_delta_balanced_J_ci_high` | 0.05780930546541422 | — | — |
| `M1T1_delta_J_unselected` | 0.004613501553526023 | — | — |
| `M1T1_delta_J_unselected_ci_low` | 0.0028243491794000984 | — | — |
| `M1T1_delta_J_unselected_ci_high` | 0.006209792526368729 | — | — |
| `M1T1_delta_J_enriched` | 0.08029887068714103 | — | — |
| `M1T1_delta_J_enriched_ci_low` | 0.04971918569873801 | — | — |
| `M1T1_delta_J_enriched_ci_high` | 0.11125622035894385 | — | — |
| `M1T1_delta_auc_unselected` | -0.009157806255622125 | — | — |
| `M1T1_delta_auc_unselected_ci_low` | -0.025952122135799057 | — | — |
| `M1T1_delta_auc_unselected_ci_high` | 0.007742294018397753 | — | — |
| `M1T1_delta_auc_enriched` | 0.006472849897594224 | — | — |
| `M1T1_delta_auc_enriched_ci_low` | -0.0027260492591627437 | — | — |
| `M1T1_delta_auc_enriched_ci_high` | 0.014596317455712958 | — | — |
| `M1T1_rule_i_balanced_J_rise` | True | — | — |
| `M1T1_rule_ii_no_auc_loss` | True | — | — |
| `M1T1_rule_iii_km_J_not_lower` | True | — | — |
| `M1T1_supported` | True | — | — |
| `any_cell_supported` | True | — | — |
| `c11a_unselected_n` | 57 | — | — |
| `c11a_unselected_mean_p_current` | 0.06494311368368616 | — | — |
| `c11a_unselected_mean_p_M1` | 0.0019117518875480647 | — | — |
| `c11a_unselected_flag_rate_B0` | 0.9824561403508771 | — | — |
| `c11a_unselected_flag_rate_B1` | 0.45614035087719296 | — | — |
| `c11a_unselected_flag_rate_M1T0` | 0.0 | — | — |
| `c11a_unselected_flag_rate_M1T1` | 0.0 | — | — |
| `c11a_enriched_n` | 45 | — | — |
| `c11a_enriched_mean_p_current` | 0.06210105044133382 | — | — |
| `c11a_enriched_mean_p_M1` | 0.0019423175543782797 | — | — |
| `c11a_enriched_flag_rate_B0` | 0.9555555555555556 | — | — |
| `c11a_enriched_flag_rate_B1` | 0.4222222222222222 | — | — |
| `c11a_enriched_flag_rate_M1T0` | 0.0 | — | — |
| `c11a_enriched_flag_rate_M1T1` | 0.0 | — | — |
| `ece_unselected_current` | 0.02954819417615477 | — | — |
| `ece_unselected_M1` | 0.0019030954101113891 | — | — |
| `ece_enriched_current` | 0.2732829000454059 | — | — |
| `ece_enriched_M1` | 0.061901326719057924 | — | — |
| `who0.75_s1_sens_B0` | 0.9982486865148862 | — | — |
| `who0.75_s1_spec_B0` | 0.9665659063845379 | — | — |
| `who0.75_km_sens_B0` | 1.0 | — | — |
| `who0.75_km_spec_B0` | 0.787716955941255 | — | — |
| `who0.75_s1_sens_B1` | 0.9807355516637478 | — | — |
| `who0.75_s1_spec_B1` | 0.9748099294678025 | — | — |
| `who0.75_km_sens_B1` | 1.0 | — | — |
| `who0.75_km_spec_B1` | 0.9692923898531375 | — | — |
| `who0.75_s1_sens_M1T0` | 0.9982486865148862 | — | — |
| `who0.75_s1_spec_M1T0` | 0.975634331776129 | — | — |
| `who0.75_km_sens_M1T0` | 1.0 | — | — |
| `who0.75_km_spec_M1T0` | 0.9666221628838452 | — | — |
| `who0.75_s1_sens_M1T1` | 1.0 | — | — |
| `who0.75_s1_spec_M1T1` | 0.9753595310066868 | — | — |
| `who0.75_km_sens_M1T1` | 1.0 | — | — |
| `who0.75_km_spec_M1T1` | 0.9666221628838452 | — | — |
| `who0.1_s1_sens_B0` | 0.9936628643852978 | — | — |
| `who0.1_s1_spec_B0` | 0.9905775935173844 | — | — |
| `who0.1_km_sens_B0` | 1.0 | — | — |
| `who0.1_km_spec_B0` | 0.8203342618384402 | — | — |
| `who0.1_s1_sens_B1` | 0.9607097591888466 | — | — |
| `who0.1_s1_spec_B1` | 0.995759917082823 | — | — |
| `who0.1_km_sens_B1` | 0.8709677419354839 | — | — |
| `who0.1_km_spec_B1` | 1.0 | — | — |
| `who0.1_s1_sens_M1T0` | 0.9936628643852978 | — | — |
| `who0.1_s1_spec_M1T0` | 0.9999057759351738 | — | — |
| `who0.1_km_sens_M1T0` | 0.967741935483871 | — | — |
| `who0.1_km_spec_M1T0` | 1.0 | — | — |
| `who0.1_s1_sens_M1T1` | 0.9949302915082383 | — | — |
| `who0.1_s1_spec_M1T1` | 0.9999057759351738 | — | — |
| `who0.1_km_sens_M1T1` | 0.967741935483871 | — | — |
| `who0.1_km_spec_M1T1` | 1.0 | — | — |

[within_source.csv](../results/approaches/source_confounding/e40_source_adjusted/within_source.csv) · [differences_vs_B0.csv](../results/approaches/source_confounding/e40_source_adjusted/differences_vs_B0.csv) · [km_confirmation.csv](../results/approaches/source_confounding/e40_source_adjusted/km_confirmation.csv) · [calibration.csv](../results/approaches/source_confounding/e40_source_adjusted/calibration.csv) · [c11a_alone_case.csv](../results/approaches/source_confounding/e40_source_adjusted/c11a_alone_case.csv) · [who_agreement.csv](../results/approaches/source_confounding/e40_source_adjusted/who_agreement.csv) · [bootstrap_balanced_J.csv](../results/approaches/source_confounding/e40_source_adjusted/bootstrap_balanced_J.csv)

## source_confounding/e41_source_adjusted_live

Descriptive · [Source JSON](../results/approaches/source_confounding/e41_source_adjusted_live/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `pi_ref` | 0.007754110612855008 | — | — |
| `pi_pooled` | 0.07296932928884395 | — | — |
| `control_golden_E04_reproduced` | True | — | — |
| `control_golden_KM_auc` | 0.8681826759765995 | — | — |
| `d013_s1_auc_threshold` | 0.91354 | — | — |
| `d013_km_auc_threshold` | 0.868183 | — | — |
| `d013_s1_auc_golden` | 0.9085389366535497 | — | — |
| `d013_s1_auc_m1` | 0.9021253431561678 | — | — |
| `d013_km_auc_golden` | 0.8681826759765995 | — | — |
| `d013_km_auc_m1` | 0.8656538969616908 | — | — |
| `d013_s1_half_met` | False | — | — |
| `d013_km_half_met` | False | — | — |
| `d013_met` | False | — | — |
| `d013_expected_verdict_was_not_met` | True | — | — |
| `m1_production_lo` | 0.005 | — | — |
| `m1_production_hi` | 0.1716 | — | — |
| `m1_production_t_bin` | 0.0033 | — | — |
| `golden_production_lo` | 0.0549 | — | — |
| `golden_production_hi` | 0.7273 | — | — |
| `m1_reweighted_rule_lo_descriptive` | 0.9532 | — | — |
| `m1_reweighted_rule_hi_descriptive` | 2.0 | — | — |
| `s1_pooled_golden_S_hi_n` | 0 | — | — |
| `s1_pooled_golden_S_hi_lab_resistant` | 0 | — | — |
| `s1_pooled_golden_R_lo_n` | 5 | — | — |
| `s1_pooled_golden_R_lo_lab_resistant` | 2 | — | — |
| `s1_cryptic_golden_S_hi_n` | 0 | — | — |
| `s1_cryptic_golden_S_hi_lab_resistant` | 0 | — | — |
| `s1_cryptic_golden_R_lo_n` | 3 | — | — |
| `s1_cryptic_golden_R_lo_lab_resistant` | 0 | — | — |
| `s1_nicd_golden_S_hi_n` | 0 | — | — |
| `s1_nicd_golden_S_hi_lab_resistant` | 0 | — | — |
| `s1_nicd_golden_R_lo_n` | 2 | — | — |
| `s1_nicd_golden_R_lo_lab_resistant` | 2 | — | — |
| `s1_pooled_source_S_hi_n` | 0 | — | — |
| `s1_pooled_source_S_hi_lab_resistant` | 0 | — | — |
| `s1_pooled_source_R_lo_n` | 7 | — | — |
| `s1_pooled_source_R_lo_lab_resistant` | 3 | — | — |
| `s1_cryptic_source_S_hi_n` | 0 | — | — |
| `s1_cryptic_source_S_hi_lab_resistant` | 0 | — | — |
| `s1_cryptic_source_R_lo_n` | 4 | — | — |
| `s1_cryptic_source_R_lo_lab_resistant` | 0 | — | — |
| `s1_nicd_source_S_hi_n` | 0 | — | — |
| `s1_nicd_source_S_hi_lab_resistant` | 0 | — | — |
| `s1_nicd_source_R_lo_n` | 3 | — | — |
| `s1_nicd_source_R_lo_lab_resistant` | 3 | — | — |
| `external_pooled_golden_S_hi_n` | 0 | — | — |
| `external_pooled_golden_S_hi_lab_resistant` | 0 | — | — |
| `external_pooled_golden_R_lo_n` | 1 | — | — |
| `external_pooled_golden_R_lo_lab_resistant` | 1 | — | — |
| `external_pooled_source_S_hi_n` | 0 | — | — |
| `external_pooled_source_S_hi_lab_resistant` | 0 | — | — |
| `external_pooled_source_R_lo_n` | 1 | — | — |
| `external_pooled_source_R_lo_lab_resistant` | 1 | — | — |
| `c11a_cryptic_n` | 57 | — | — |
| `c11a_cryptic_mean_p_golden_at_5pct` | 0.04442763697215098 | — | — |
| `c11a_cryptic_mean_p_m1_at_5pct` | 0.012731411086023459 | — | — |
| `c11a_nicd_n` | 45 | — | — |
| `c11a_nicd_mean_p_golden_at_5pct` | 0.04243690636862458 | — | — |
| `c11a_nicd_mean_p_m1_at_5pct` | 0.012932912675849388 | — | — |

[effect_of_switch.csv](../results/approaches/source_confounding/e41_source_adjusted_live/effect_of_switch.csv) · [c11a_alone.csv](../results/approaches/source_confounding/e41_source_adjusted_live/c11a_alone.csv) · [d013_check.csv](../results/approaches/source_confounding/e41_source_adjusted_live/d013_check.csv)

## verify_v3_fixes/intake

Descriptive · [Source JSON](../results/approaches/verify_v3_fixes/intake/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `raw_rows` | 95076 | — | — |
| `in_cohort` | 25554 | — | — |
| `numeric_indels` | 0 | — | — |
| `exclusion_changed` | 0 | — | — |

[row_accounting.csv](../results/approaches/verify_v3_fixes/intake/row_accounting.csv)

## verify_v3_fixes/queue

Descriptive · [Source JSON](../results/approaches/verify_v3_fixes/queue/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `referred` | 661 | — | — |
| `zero_budget_proxy_resolution` | 127 | — | — |

[equal_test_budget.csv](../results/approaches/verify_v3_fixes/queue/equal_test_budget.csv)

## verify_v3_fixes/statistics

Descriptive · [Source JSON](../results/approaches/verify_v3_fixes/statistics/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `band_n` | 114 | — | — |
| `band_resistant` | 13 | — | — |
| `band_npv` | 0.8859649122807017 | — | — |
| `production_t_bin` | 0.023 | — | — |
| `production_lo` | 0.0549 | — | — |
| `production_band_n` | 157 | — | — |
| `production_band_resistant` | 24 | — | — |
| `production_band_npv` | 0.8471337579617835 | — | — |
| `production_npv_at_or_below_lo` | 0.9848513184963531 | — | — |
| `raw_mae` | 0.00675429523088902 | — | — |
| `anchored_mae` | 0.006105797941164434 | — | — |
| `raw_rmse` | 0.013360496489432841 | — | — |
| `anchored_rmse` | 0.01150125939602039 | — | — |

[site_prevalence.csv](../results/approaches/verify_v3_fixes/statistics/site_prevalence.csv)

## verify_v3_fixes/veto_policy

Descriptive · [Source JSON](../results/approaches/verify_v3_fixes/veto_policy/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `promoted` | True | — | — |
| `s1_sens_firm_reduction` | 0.0 | — | — |
| `km_call_changes` | 0 | — | — |
| `annotation_eligibility_changes` | 14 | — | — |

[cohort_metrics.csv](../results/approaches/verify_v3_fixes/veto_policy/cohort_metrics.csv) · [transitions.csv](../results/approaches/verify_v3_fixes/veto_policy/transitions.csv)

## voi_queue/e15_label_reveal_sim

Descriptive · [Source JSON](../results/approaches/voi_queue/e15_label_reveal_sim/results.json)

The comparison uses unequal numbers of sample labels at the same K. Unrevealed samples counted as resolved include cases the proxy can already count using firm-case evidence alone. These totals cannot establish gains at an equal lab testing budget or production catalogue performance.

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `info_gain_pct_K1` | 0.2405446293494705 | — | — |
| `info_gain_pct_K2` | 0.2405446293494705 | — | — |
| `info_gain_pct_K5` | 0.3146747352496218 | — | — |
| `info_gain_pct_K10` | 0.3812405446293495 | — | — |
| `info_gain_pct_K20` | 0.4372163388804841 | — | — |
| `info_gain_pct_K50` | 0.5370650529500757 | — | — |
| `count_pct_K1` | 0.19213313161875945 | — | — |
| `count_pct_K2` | 0.2405446293494705 | — | — |
| `count_pct_K5` | 0.3146747352496218 | — | — |
| `count_pct_K10` | 0.3812405446293495 | — | — |
| `count_pct_K20` | 0.4372163388804841 | — | — |
| `count_pct_K50` | 0.5264750378214826 | — | — |
| `random_pct_K1` | 0.19364599092284418 | — | — |
| `random_pct_K2` | 0.21482602118003025 | — | — |
| `random_pct_K5` | 0.22087745839636913 | — | — |
| `random_pct_K10` | 0.2314674735249622 | — | — |
| `random_pct_K20` | 0.24659606656580937 | — | — |
| `random_pct_K50` | 0.29954614220877457 | — | — |
| `total_U` | 661 | — | — |
| `n_distinct_sets` | 332 | — | — |
| `info_gain_minus_count_K10` | 0.0 | — | — |
| `info_gain_minus_count_K50` | 0.010590015128593033 | — | — |

[resolution_curves.csv](../results/approaches/voi_queue/e15_label_reveal_sim/resolution_curves.csv) · [info_gain_ranking.csv](../results/approaches/voi_queue/e15_label_reveal_sim/info_gain_ranking.csv)

## who_agreement/e33_who_agreement

Descriptive · [Source JSON](../results/approaches/who_agreement/e33_who_agreement/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `who_cut_primary` | 0.75 | — | — |
| `pass_mark` | 0.9 | — | — |
| `s1_A_sens_vs_who` | 0.830122591943958 | — | — |
| `s1_A_spec_vs_who` | 0.9627186956123477 | — | — |
| `s1_A_both_at_least_0.90` | False | — | — |
| `km_A_sens_vs_who` | 0.7857142857142857 | — | — |
| `km_A_spec_vs_who` | 0.7850467289719626 | — | — |
| `s1_B_sens_vs_who` | 0.9982486865148862 | — | — |
| `s1_B_spec_vs_who` | 0.9665659063845379 | — | — |
| `s1_B_both_at_least_0.90` | True | — | — |
| `km_B_sens_vs_who` | 1.0 | — | — |
| `km_B_spec_vs_who` | 0.787716955941255 | — | — |
| `s1_n_who_R` | 571 | — | — |
| `s1_n_who_S` | 10917 | — | — |
| `s1_n_who_U_excluded` | 380 | — | — |
| `s1_A_sens_vs_who_cut0.1` | 0.8339670468948035 | — | — |
| `s1_A_spec_vs_who_cut0.1` | 0.9902949213229059 | — | — |
| `s1_B_sens_vs_who_cut0.1` | 0.9936628643852978 | — | — |
| `s1_B_spec_vs_who_cut0.1` | 0.9905775935173844 | — | — |

[agreement.csv](../results/approaches/who_agreement/e33_who_agreement/agreement.csv)

## who_agreement/e35_deferral_candidates

Descriptive · [Source JSON](../results/approaches/who_agreement/e35_deferral_candidates/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `C1_S1_pooled_G1_spec_drop_ok` | True | — | — |
| `C1_S1_pooled_G2_sens_not_lower` | True | — | — |
| `C1_S1_pooled_G3_fewer_U` | True | — | — |
| `C1_S1_CRyPTIC_G1_spec_drop_ok` | True | — | — |
| `C1_S1_CRyPTIC_G2_sens_not_lower` | True | — | — |
| `C1_S1_CRyPTIC_G3_fewer_U` | True | — | — |
| `C1_all_gates_pass` | True | — | — |
| `C2_S1_pooled_G1_spec_drop_ok` | True | — | — |
| `C2_S1_pooled_G2_sens_not_lower` | True | — | — |
| `C2_S1_pooled_G3_fewer_U` | True | — | — |
| `C2_S1_CRyPTIC_G1_spec_drop_ok` | True | — | — |
| `C2_S1_CRyPTIC_G2_sens_not_lower` | True | — | — |
| `C2_S1_CRyPTIC_G3_fewer_U` | True | — | — |
| `C2_all_gates_pass` | True | — | — |

[candidates.csv](../results/approaches/who_agreement/e35_deferral_candidates/candidates.csv)

## who_agreement/e36_deferral_diagnosis

Descriptive · [Source JSON](../results/approaches/who_agreement/e36_deferral_diagnosis/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `n_who_R` | 571 | — | — |
| `n_who_R_discern_U` | 97 | — | — |
| `n_who_R_discern_U_lab_resistant` | 73 | — | — |
| `who_R_discern_U_median_probability` | 0.8111397120706401 | — | — |
| `n_who_S_discern_U` | 220 | — | — |
| `n_who_S_discern_U_lab_resistant` | 63 | — | — |
| `n_resistant` | 866 | — | — |
| `n_resistant_no_core_variant` | 137 | — | — |
| `max_sensitivity_core_genes` | 0.8418013856812934 | — | — |
| `rare_truncating_CRyPTIC_raw_rate` | 0.16666666666666666 | — | — |
| `rare_truncating_CRyPTIC_likelihood_ratio` | 28.553763440860212 | — | — |
| `rare_truncating_NICD_raw_rate` | 0.9787234042553191 | — | — |
| `rare_truncating_NICD_likelihood_ratio` | 15.104591836734695 | — | — |
| `rare_truncating_geometric_mean_likelihood_ratio` | 20.767593557677085 | — | — |
| `rare_truncating_probability_at_5pct` | 0.5222240447503248 | — | — |
| `rare_truncating_prevalence_needed_for_0.80` | 0.1615013582439922 | — | — |
| `cryptic_truncating_isolates` | 129 | — | — |
| `cryptic_truncating_resistant` | 18 | — | — |
| `cryptic_truncating_mic_exactly_0.25` | 32 | — | — |
| `cryptic_truncating_mic_at_or_below_0.015` | 41 | — | — |
| `cryptic_resistant_means_mic_above` | 0.25 | — | — |
| `cryptic_192_ins_g_isolates` | 48 | — | — |
| `cryptic_192_ins_g_from_site_5` | 39 | — | — |
| `cryptic_192_ins_g_resistant` | 3 | — | — |

[who_R_discern_U_by_class.csv](../results/approaches/who_agreement/e36_deferral_diagnosis/who_R_discern_U_by_class.csv) · [who_S_discern_U_by_variant.csv](../results/approaches/who_agreement/e36_deferral_diagnosis/who_S_discern_U_by_variant.csv) · [rv0678_truncating_rate_vs_ratio.csv](../results/approaches/who_agreement/e36_deferral_diagnosis/rv0678_truncating_rate_vs_ratio.csv) · [cryptic_mic_of_truncating_carriers.csv](../results/approaches/who_agreement/e36_deferral_diagnosis/cryptic_mic_of_truncating_carriers.csv)

## who_agreement/e37_lof_rule

Descriptive · [Source JSON](../results/approaches/who_agreement/e37_lof_rule/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `C3_S1_pooled_G1_spec_drop_ok` | True | — | — |
| `C3_S1_pooled_G2_sens_not_lower` | True | — | — |
| `C3_S1_pooled_G3_fewer_U` | True | — | — |
| `C3_S1_CRyPTIC_G1_spec_drop_ok` | True | — | — |
| `C3_S1_CRyPTIC_G2_sens_not_lower` | True | — | — |
| `C3_S1_CRyPTIC_G3_fewer_U` | True | — | — |
| `C3_CRyPTIC_added_R_calls` | 36 | — | — |
| `C3_CRyPTIC_added_R_lab_resistant` | 8 | — | — |
| `C3_CRyPTIC_added_R_resistant_share` | 0.2222222222222222 | — | — |
| `C3_G4_added_R_share_at_least_0.80` | False | — | — |
| `C3_lab_gates_G1_G3_pass` | True | — | — |
| `C3_all_gates_pass` | False | — | — |

[candidates.csv](../results/approaches/who_agreement/e37_lof_rule/candidates.csv)

## who_baseline/e02_who_as_is_frs0.1

Passed · [Source JSON](../results/approaches/who_baseline/e02_who_as_is_frs0.1/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `firm` | 0.9607347489046174 | 0.961 | 0.005 |
| `sens_firm` | 0.8010899182561307 | 0.801 | 0.005 |
| `spec_firm` | 0.9811586051743532 | 0.981 | 0.005 |
| `sens_U_as_S` | 0.6789838337182448 | 0.679 | 0.005 |
| `spec_U_as_S` | 0.981730594437375 | — | — |
| `sens_U_as_R` | 0.8314087759815243 | — | — |
| `spec_U_as_R` | 0.9513724777313216 | — | — |
| `n_U` | 466 | — | — |
| `n_U_resistant` | 132 | — | — |

[metrics.csv](../results/approaches/who_baseline/e02_who_as_is_frs0.1/metrics.csv)

## who_baseline/e02_who_as_is_frs0.75

Passed · [Source JSON](../results/approaches/who_baseline/e02_who_as_is_frs0.75/results.json)

| Metric | Observed | Expected | Tolerance |
|---|---|---|---|
| `firm` | 0.9679811257162116 | 0.968 | 0.005 |
| `sens_firm` | 0.560625814863103 | 0.561 | 0.005 |
| `spec_firm` | 0.9868482417684917 | 0.987 | 0.005 |
| `sens_U_as_S` | 0.49653579676674364 | 0.497 | 0.005 |
| `spec_U_as_S` | 0.987184148336666 | — | — |
| `sens_U_as_R` | 0.6108545034642032 | — | — |
| `spec_U_as_R` | 0.9616433375749863 | — | — |
| `n_U` | 380 | — | — |
| `n_U_resistant` | 99 | — | — |

[metrics.csv](../results/approaches/who_baseline/e02_who_as_is_frs0.75/metrics.csv)
