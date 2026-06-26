# POISE — Experiment Code

## Requirements
See requirements.txt. Python 3.9+.

## Experiments
| Script | Description | Output |
|--------|-------------|--------|
| exp3_machine_unlearning.py | SISA unlearning + MIA evaluation | results/ |
| exp3_loo_validation.py | Leave-one-out influence validation | results/loo_diffs.csv |
| exp8_dqn_large_scale_adaptive.py | Adaptive adversary ablation (p_help ∈ {0.0,0.2,0.5}) | results/adaptive_adversary_raw.csv |
| adaptive_adversary_experiment.py | Adaptive adversary (p_help ∈ {0.0,0.2,0.5}) | results/adaptive_adversary_raw.csv |

## Data
CheXmask dataset required for exp3 scripts.
Set CHEXMASK_DATASET_DIR environment variable to dataset path.

## Results
Pre-computed results are in results/ for reproducibility 
verification without re-running full experiments.
