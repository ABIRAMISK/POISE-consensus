# POISE Limitation Closure Report

Date: 2026-05-25
Paper source used: C:/Users/Welcome/Downloads/POISE_final.pdf, Section 12.10 (Limitations and Future Work)

## L1 - Synthetic dataset scope
Status: Addressed in this repository run path.

What was changed:
- Real-data loader now supports CSV RLE masks from CheXmask subsets in addition to file masks.
- Strict real-data mode is enforced by default; synthetic fallback requires explicit opt-in.
- Batch run executed over real CheXmask-derived masks from CANDID-PTX.csv.

Evidence:
- results/limitations_batch_results.json
- results/limitations_batch_results.csv

## L2 - DQN proxy environment and adaptive adversary scope
Status: Addressed with large-scale adaptive-adversary evidence.

What was changed:
- Added adaptive adversary mode in evaluation runner that alternates attack and mixed-sign rounds.
- Produced reproducible run artifacts under adaptive mode.
- Added dedicated large-scale DQN experiment with N=60 nodes, adaptive mask-and-attack behavior, per-seed uncertainty in exploitation threshold and isolation window.

Evidence:
- results/exp8_dqn_large_scale_adaptive.json

Observed outcome (N=60, seeds=30):
- Convergence (isolation achieved): 30/30 seeds
- Convergence rate: 1.0000 (Wilson 95% CI: [88.65%, 100.0%])
- Mean isolation episode: 94.667
- Mean stealthy greedy selection rate remained below random baseline in this setup (see artifact summary).

## L3 - Approximate unlearning instability
Status: Partially addressed with a balanced federated replay prototype plus baseline comparisons.

What was changed:
- Added a federated real-data experiment harness that partitions CheXmask rows into balanced CSV subclients and trains a round-based client model.
- Added client-level replay unlearning over retained federated subclients as the main L3 prototype.
- Kept SISA as a centralized comparator alongside Gradient Ascent and Fisher Forgetting.
- Expanded the real-data feature vector from 23 witness-style values to 33 dimensions by adding geometry and resilience descriptors.
- Added shadow-model MIA extension with independently trained shadow models per seed and between-shadow variance reporting.
- Added bootstrap confidence intervals (B=200) for target attack-model MIA AUC.

Evidence:
- results/exp6_federated_unlearning_real.json
- results/exp6_unlearning_comparison_real.json
- results/exp6_shadow_model_mia_real.json

- Observed outcome:
- Clean accuracy mean: 0.6329
- Poisoned accuracy mean: 0.6280
- Federated replay accuracy mean: 0.6329
- SISA accuracy mean: 0.6135 (centralized comparator)
- Synthetic benchmark context: paper reports 0.830 post-SISA recovery on proxy data; this federated real-data run is lower.
- Interpretation: real CheXmask-derived balanced client subclients are higher-dimensional and more ambiguous than the synthetic proxy, so this discrepancy is disclosed as an active scope limitation.
- Gradient Ascent and Fisher Forgetting remained at 0.5700 and 0.6425 mean in this run.
- Shadow-model target attack AUC mean: 0.4583 (95% bootstrap CI, B=200: [0.4276, 0.5156]).
- Mean between-shadow standard deviation across seeds: 0.0680.

Figure caption (L3):
- Figure: results/exp6_shadow_model_mia_figure.png
- Panel A shows per-seed target attack-model AUC and confidence-based AUC against the random baseline (AUC=0.5), with aggregate CI.
- Panel B shows per-seed distributions of shadow-model AUC to visualize between-model variance.
- Interpretation: target attack-model AUC remains near chance and shadow AUC spread is modest, supporting uncertainty-aware MIA reporting instead of single-model confidence-only conclusions.

## L4 - ZKP trusted setup
Status: Not addressed in code in this run.

Current state:
- Trusted setup ceremony and governance process are operational/deployment activities and were not modified in this repository patch.

## L5 - Combined detection rate and residual risk
Status: Addressed in run-level measurement terms.

What was changed:
- Added explicit residual-risk metrics in evaluator summary output:
	- block_rate
	- missed_attack_rounds
	- first_block_index
	- pre_isolation_exposure
	- post_isolation_exposure
- Added configurable attack-strength to generate mixed PASS/FAIL attack outcomes.

Evidence:
- results/limitations_batch_results_mixed.json
- results/limitations_batch_results_mixed.csv

Observed outcome (mixed run, fixed attack strength 14):
- Total samples: 30
- ZKP pass: 0, ZKP fail: 30
- Block rate: 1.000
- Missed attack rounds: 0
- First block index: 0
- Pre-isolation exposure: 70
- Post-isolation exposure: 2030

## L6 - SHAP under adversarial conditions
Status: Addressed on DQN policy-state features.

What was changed:
- Added DQN policy-trace logging to exp8 (`dqn_policy_records`) including the 7D state vector (τ, φ, ψ, ρ, C, M, δ) and per-step greedy/selected actions.
- Updated adversarial feature-importance experiment to run SHAP/permutation analysis on an isolation-risk formulation over exploitation-phase DQN policy-state rows, augmented with temporal and Q-value context.
- Supports SHAP TreeExplainer when available, and permutation-importance fallback when SHAP is unavailable.

Scope boundary:
- Current positive label is pre-isolation exploitation behavior, contrasted against post-isolation or stable exploitation behavior.
- Fine-grained temporal explainability focused only on a narrower slice than the full exploitation window can still be added as a future refinement.

Evidence:
- results/exp7_adversarial_shap_isolation.json

Observed outcome:
- Runs analyzed: 2091 exploitation-phase DQN policy-state rows (positive=375, negative=1716)
- Model ROC-AUC: 0.9849
- Top ranked features: epsilon, episode_progress, rolling_byzantine_rate, q_byzantine
- Interpretation: the revised isolation-risk formulation now yields a strong predictive signal without direct gradient-sum leakage.

## Executed experiment command
C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe evaluate_chexmask_case_study.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-count 3 --sample-start 0 --attack-mode adaptive --output-json results/limitations_batch_results.json --output-csv results/limitations_batch_results.csv

C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe evaluate_chexmask_case_study.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-count 30 --sample-start 0 --attack-mode fixed --attack-strength 14 --skip-ledger --output-json results/limitations_batch_results_mixed.json --output-csv results/limitations_batch_results_mixed.csv

C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe experiments/exp6_unlearning_comparison_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_unlearning_comparison_real.json

C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe experiments/exp6_centralised_sisa_slice_comparison.py --input-json results/exp6_federated_unlearning_real.json --output-json results/exp6_centralised_sisa_slice_comparison.json

C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe experiments/exp6_shadow_model_mia_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 300 --seeds 42,43,44 --n-shadows 8 --output-json results/exp6_shadow_model_mia_real.json

C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_isolation --output-json results/exp7_adversarial_shap_isolation.json

C:/Users/Welcome/AppData/Local/Programs/Python/Python311/python.exe experiments/exp8_dqn_large_scale_adaptive.py

## Run outcome summary
- Samples run: 3
- ZKP pass: 3/3
- Fabric commit success: 3/3
- Ledger query payload: AUTHORIZED for all 3 samples

Additional runs:
- Mixed attack run samples: 30
- Mixed run ZKP pass/fail: 0/30
- Real-data unlearning comparison seeds: 3
- Shadow-model MIA extension generated with per-seed, per-shadow variance metrics
- Adversarial feature-importance report generated successfully
- Large-scale adaptive DQN run generated successfully (N=60, seeds=30)
