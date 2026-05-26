#!/usr/bin/env python
"""Run exp8 and exp7 sequentially with detailed reporting."""
import subprocess
import sys
import os

def run_experiments():
    workdir = r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27'
    os.chdir(workdir)
    
    print("=" * 60)
    print("EXPERIMENT RUNNER - Installing Dependencies")
    print("=" * 60)
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "numpy", "scikit-learn"],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print("ERROR during pip install:")
        print(result.stderr)
        return False
    print("✓ Dependencies installed successfully")
    
    print("\n" + "=" * 60)
    print("EXPERIMENT 8 - DQN Byzantine Sweep")
    print("=" * 60)
    result8 = subprocess.run(
        [sys.executable, "experiments/exp8_dqn_byzantine_sweep.py"],
        capture_output=True,
        text=True
    )
    print(result8.stdout)
    if result8.stderr:
        print("STDERR:", result8.stderr)
    print(f"Exit code: {result8.returncode}")
    
    exp8_output = "results/exp8_dqn_large_scale_adaptive.json"
    exp8_exists = os.path.exists(exp8_output)
    exp8_size = os.path.getsize(exp8_output) if exp8_exists else 0
    
    print(f"Output file check: {exp8_output}")
    if exp8_exists:
        print(f"  ✓ File EXISTS - Size: {exp8_size} bytes")
    else:
        print(f"  ✗ File NOT FOUND")
    
    if result8.returncode != 0 or not exp8_exists:
        print("\n❌ Experiment 8 FAILED - Stopping here")
        return False
    
    print("\n" + "=" * 60)
    print("EXPERIMENT 7 - Adversarial SHAP Analysis")
    print("=" * 60)
    result7 = subprocess.run(
        [
            sys.executable,
            "experiments/exp7_adversarial_shap_analysis.py",
            "--input-json", exp8_output,
            "--analysis-target", "dqn_state",
            "--output-json", "results/exp7_adversarial_shap_section33.json"
        ],
        capture_output=True,
        text=True
    )
    print(result7.stdout)
    if result7.stderr:
        print("STDERR:", result7.stderr)
    print(f"Exit code: {result7.returncode}")
    
    exp7_output = "results/exp7_adversarial_shap_section33.json"
    exp7_exists = os.path.exists(exp7_output)
    exp7_size = os.path.getsize(exp7_output) if exp7_exists else 0
    
    print(f"Output file check: {exp7_output}")
    if exp7_exists:
        print(f"  ✓ File EXISTS - Size: {exp7_size} bytes")
    else:
        print(f"  ✗ File NOT FOUND")
    
    print("\n" + "=" * 60)
    print("FINAL REPORT")
    print("=" * 60)
    print(f"Experiment 8 Status: {'✓ SUCCESS' if result8.returncode == 0 and exp8_exists else '✗ FAILED'}")
    print(f"  - Exit code: {result8.returncode}")
    print(f"  - Output file: {exp8_output}")
    print(f"  - File exists: {exp8_exists}")
    if exp8_exists:
        print(f"  - File size: {exp8_size} bytes")
    
    print(f"\nExperiment 7 Status: {'✓ SUCCESS' if result7.returncode == 0 and exp7_exists else '✗ FAILED'}")
    print(f"  - Exit code: {result7.returncode}")
    print(f"  - Output file: {exp7_output}")
    print(f"  - File exists: {exp7_exists}")
    if exp7_exists:
        print(f"  - File size: {exp7_size} bytes")
    
    success = (result8.returncode == 0 and exp8_exists and 
               result7.returncode == 0 and exp7_exists)
    
    print("\n" + "=" * 60)
    if success:
        print("✓✓✓ ALL EXPERIMENTS COMPLETED SUCCESSFULLY ✓✓✓")
    else:
        print("✗✗✗ SOME EXPERIMENTS FAILED ✗✗✗")
    print("=" * 60)
    
    return success

if __name__ == "__main__":
    success = run_experiments()
    sys.exit(0 if success else 1)
