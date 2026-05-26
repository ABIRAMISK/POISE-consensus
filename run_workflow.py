#!/usr/bin/env python
"""Launcher script for full_workflow.py that outputs results to a marker file."""
import subprocess
import sys
import os
import json

os.chdir(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27')

# Run the full workflow
result = subprocess.run(
    [sys.executable, 'full_workflow.py'],
    capture_output=True,
    text=True
)

# Store results
exit_code = result.returncode
stdout = result.stdout
stderr = result.stderr

# Check for output files
exp8_exists = os.path.exists('results/exp8_dqn_large_scale_adaptive.json')
exp7_exists = os.path.exists('results/exp7_adversarial_shap_section33.json')

exp8_size = 0
exp7_size = 0
if exp8_exists:
    exp8_size = os.path.getsize('results/exp8_dqn_large_scale_adaptive.json')
if exp7_exists:
    exp7_size = os.path.getsize('results/exp7_adversarial_shap_section33.json')

# Write summary
summary = {
    'exit_code': exit_code,
    'stdout': stdout,
    'stderr': stderr,
    'exp8_exists': exp8_exists,
    'exp7_exists': exp7_exists,
    'exp8_size': exp8_size,
    'exp7_size': exp7_size,
}

with open('workflow_result.json', 'w') as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
sys.exit(exit_code)
