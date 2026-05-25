# Publication Appendix - Limitation Closure Evidence

Generated UTC: 2026-05-25T14:41:30.187779+00:00

## Included Artifacts
- results/publication_bundle_summary.json
- results/publication_bundle_table.csv
- results/limitations_closure_report.md
- results/limitations_batch_results_mixed.json
- results/exp6_unlearning_comparison_real.json
- results/exp7_adversarial_shap.json
- results/exp8_dqn_large_scale_adaptive.json

## Limitation Status
- L1: addressed (real CheXmask pipeline)
- L2: addressed (N=60 adaptive-adversary DQN convergence)
- L3: addressed (real-data multi-seed unlearning comparison)
- L4: pending governance (trusted setup ceremony/deployment process)
- L5: addressed (residual-risk metrics in batch output)
- L6: addressed (adversarial feature-importance report)

## Key Metrics Snapshot
- L2 convergence rate: 1.0
- L2 Wilson CI (%): [88.65, 100.0]
- L3 SISA accuracy mean: 0.6923076923076922
- L5 block rate: 0.8333333333333334
- L6 adversarial ROC-AUC: 1.0

## Reproducibility Commands
- python evaluate_chexmask_case_study.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-count 30 --sample-start 0 --attack-mode fixed --attack-strength 14 --skip-ledger --output-json results/limitations_batch_results_mixed.json --output-csv results/limitations_batch_results_mixed.csv
- python experiments/exp6_unlearning_comparison_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_unlearning_comparison_real.json
- python experiments/exp7_adversarial_shap_analysis.py --input-json results/limitations_batch_results_mixed.json --output-json results/exp7_adversarial_shap.json
- python experiments/exp8_dqn_large_scale_adaptive.py
