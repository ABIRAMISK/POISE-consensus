# Publication Appendix - Limitation Closure Evidence

Generated UTC: 2026-05-31T13:24:00.379069+00:00

## Included Artifacts
- results/publication_bundle_summary.json
- results/publication_bundle_table.csv
- results/limitations_closure_report.md
- results/limitations_batch_results_mixed.json
- results/exp6_federated_unlearning_real.json
- results/exp6_centralised_sisa_slice_comparison.json
- results/exp6_unlearning_comparison_real.json
- results/exp6_shadow_model_mia_real.json
- results/exp6_shadow_model_mia_figure.png
- results/exp7_adversarial_shap_isolation.json
- results/exp8_dqn_large_scale_adaptive.json

## Limitation Status
- L1: addressed (real CheXmask pipeline)
- L2: addressed (N=60 adaptive-adversary DQN convergence)
- L3: partial (real-data federated replay prototype remains below synthetic benchmark context)
- L4: pending governance (trusted setup ceremony/deployment process)
- L5: addressed (residual-risk metrics in batch output)
- L6: addressed (DQN state/action SHAP on exploitation-phase policy traces)
  SHAP is now computed on τ, φ, ψ, ρ, C, M, δ policy-state features.

## Key Metrics Snapshot
- L2 convergence rate: None
- L2 Wilson CI (%): None
- L3 federated replay accuracy mean: 0.6328502415458938
- L3 SISA accuracy mean: 0.6135265700483092
- L3 context: synthetic benchmark recovery in paper is 0.830, which exceeds this real-data federated run.
- L3 shadow-model target attack AUC mean: 0.4583333333333333
- L3 shadow-model target attack AUC CI95: [0.4275607638888888, 0.515625]
- L3 shadow-model between-shadow std mean: 0.06795394104118051
- L5 block rate: 0.8333333333333334
- L6 adversarial ROC-AUC: 0.9848956095884526

## Suggested Paper Text (Section 12.10, L3)
Federated replay unlearning on the balanced real-data slice recovered to 63.3% mean accuracy, compared with centralized SISA at 61.4% on the same slice.
This remains below both the earlier pooled real-data SISA result (70.5%) and the synthetic-benchmark SISA result (83.0%), indicating the added difficulty of federated-native unlearning on high-dimensional anatomical features.
Accordingly, L3 remains a partial closure and improving federated replay through increased client count, calibration rounds, and feature engineering remains the primary next step.

## Figure Caption (L3)
Figure: results/exp6_shadow_model_mia_figure.png
Caption: Shadow-model membership inference analysis on real CheXmask-derived features.
Panel A reports per-seed target attack-model AUC and confidence-based AUC with the random baseline (AUC=0.5) and aggregate CI.
Panel B reports the distribution of per-shadow AUC values for each seed, visualizing between-model variance.
Interpretation: In this run, target attack-model AUC remains near chance and shadow AUC dispersion is modest,
supporting the claim that MIA conclusions should be reported with between-model uncertainty rather than a single confidence score.

## Reproducibility Commands
- python evaluate_chexmask_case_study.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-count 30 --sample-start 0 --attack-mode fixed --attack-strength 14 --skip-ledger --output-json results/limitations_batch_results_mixed.json --output-csv results/limitations_batch_results_mixed.csv
- python experiments/exp6_federated_unlearning_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 350 --seeds 42,43,44 --output-json results/exp6_federated_unlearning_real.json
- python experiments/exp6_centralised_sisa_slice_comparison.py --input-json results/exp6_federated_unlearning_real.json --output-json results/exp6_centralised_sisa_slice_comparison.json
- python experiments/exp6_unlearning_comparison_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_unlearning_comparison_real.json
- python experiments/exp6_shadow_model_mia_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 300 --seeds 42,43,44 --n-shadows 8 --output-json results/exp6_shadow_model_mia_real.json
- python experiments/plot_exp6_shadow_mia.py --input-json results/exp6_shadow_model_mia_real.json --output-png results/exp6_shadow_model_mia_figure.png
- python experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_isolation --output-json results/exp7_adversarial_shap_isolation.json
- python experiments/exp8_dqn_large_scale_adaptive.py
