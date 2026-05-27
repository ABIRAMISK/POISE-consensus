#!/usr/bin/env python
"""Run exp8 and exp7 sequentially."""
import subprocess
import sys
import os
import json

def main():
    os.chdir(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27')
    
    # Ensure dependencies
    print("Installing dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "numpy", "scikit-learn", "--quiet"], check=False)
    
    # Run exp8
    print("\n=== Running Experiment 8 Byzantine Sweep ===")
    result8 = subprocess.run(
        [sys.executable, "experiments/exp8_dqn_byzantine_sweep.py"],
        capture_output=False
    )
    print(f"Experiment 8 exit code: {result8.returncode}")
    
    # Check exp8 output
    exp8_output = "results/exp8_dqn_large_scale_adaptive.json"
    if os.path.exists(exp8_output):
        file_size = os.path.getsize(exp8_output)
        print(f"Output file exists: {exp8_output} ({file_size} bytes)")
    else:
        print(f"ERROR: Output file NOT found: {exp8_output}")
        sys.exit(1)
    
    # Run exp7
    print("\n=== Running Experiment 7 SHAP Analysis ===")
    result7 = subprocess.run(
        [
            sys.executable, 
            "experiments/exp7_adversarial_shap_analysis.py",
            "--input-json", exp8_output,
            "--analysis-target", "dqn_state",
            "--output-json", "results/exp7_adversarial_shap_section33.json"
        ],
        capture_output=False
    )
    print(f"Experiment 7 exit code: {result7.returncode}")
    
    # Check exp7 output
    exp7_output = "results/exp7_adversarial_shap_section33.json"
    if os.path.exists(exp7_output):
        file_size = os.path.getsize(exp7_output)
        print(f"Output file exists: {exp7_output} ({file_size} bytes)")
    else:
        print(f"ERROR: Output file NOT found: {exp7_output}")
        sys.exit(1)
    
    print("\n=== Both experiments completed successfully ===")
    return result8.returncode or result7.returncode

if __name__ == "__main__":
    sys.exit(main())
