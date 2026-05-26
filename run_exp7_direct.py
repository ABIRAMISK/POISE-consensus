#!/usr/bin/env python
"""Direct execution of exp7 analysis without subprocess."""
import sys
import os

# Add experiments directory to path
sys.path.insert(0, r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27')

# Change to correct directory
os.chdir(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27')

# Simulate command line arguments
sys.argv = [
    'exp7_adversarial_shap_analysis.py',
    '--input-json', 'results/exp8_dqn_large_scale_adaptive.json',
    '--analysis-target', 'dqn_state',
    '--output-json', 'results/exp7_adversarial_shap_section33.json'
]

# Import and run
from experiments import exp7_adversarial_shap_analysis

exp7_adversarial_shap_analysis.main()
