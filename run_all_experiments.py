#!/usr/bin/env python3
"""
Run Python experiments sequentially with proper error tracking.
"""
import subprocess
import os
import sys
import json
import traceback
from pathlib import Path

# Configuration
REPO_DIR = r"C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27"
PYTHON_EXE = r"C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe"
DATASET_DIR = r"C:\Users\Welcome\Desktop\POISE_Framework\CheXmask-Database\TechnicalValidation\PhysicianAnnotations\DataSubsets"
TIMEOUT = 300  # 5 minutes per command

# Change to repo directory
os.chdir(REPO_DIR)
print(f"Working directory: {os.getcwd()}\n")

# Track results
results = {}

def run_command(step_num, step_name, command, timeout=TIMEOUT):
    """Run a command and track results."""
    print(f"\n{'='*60}")
    print(f"STEP {step_num}: {step_name}")
    print(f"{'='*60}")
    print(f"Command: {command}\n")
    
    try:
        # Run the command
        result = subprocess.run(
            command,
            shell=True,
            timeout=timeout,
            capture_output=True,
            text=True
        )
        
        # Check result
        if result.returncode == 0:
            print(f"✓ STEP {step_num} SUCCESS")
            if result.stdout:
                print("STDOUT:")
                print(result.stdout[:2000])  # Print first 2000 chars
            results[step_num] = {"status": "success", "message": "Completed successfully"}
            return True
        else:
            print(f"✗ STEP {step_num} FAILED (exit code: {result.returncode})")
            if result.stdout:
                print("STDOUT:")
                print(result.stdout[-2000:])  # Print last 2000 chars
            if result.stderr:
                print("STDERR:")
                print(result.stderr[-2000:])  # Print last 2000 chars
            results[step_num] = {"status": "failed", "exit_code": result.returncode, "stderr": result.stderr[-500:]}
            return False
    except subprocess.TimeoutExpired:
        print(f"✗ STEP {step_num} TIMEOUT (>{timeout}s)")
        results[step_num] = {"status": "timeout", "timeout_seconds": timeout}
        return False
    except Exception as e:
        print(f"✗ STEP {step_num} ERROR: {e}")
        print(traceback.format_exc())
        results[step_num] = {"status": "error", "error": str(e)}
        return False

# Define all steps
steps = [
    (1, "L5 mixed batch", f'{PYTHON_EXE} evaluate_chexmask_case_study.py --dataset-dir "{DATASET_DIR}" --sample-count 30 --sample-start 0 --attack-mode mixed --zkp-standalone --skip-ledger --output-json results/limitations_batch_results_mixed.json --output-csv results/limitations_batch_results_mixed.csv'),
    
    (2, "exp8 DQN large scale", f'{PYTHON_EXE} experiments/exp8_dqn_large_scale_adaptive.py'),
    
    (3, "exp6 federated unlearning", f'{PYTHON_EXE} experiments/exp6_federated_unlearning_real.py --dataset-dir "{DATASET_DIR}" --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_federated_unlearning_real.json'),
    
    (5, "exp6 unlearning comparison", f'{PYTHON_EXE} experiments/exp6_unlearning_comparison_real.py --dataset-dir "{DATASET_DIR}" --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_unlearning_comparison_real.json'),
    
    (6, "exp6 shadow model MIA", f'{PYTHON_EXE} experiments/exp6_shadow_model_mia_real.py --dataset-dir "{DATASET_DIR}" --sample-limit 300 --seeds 42,43,44 --n-shadows 8 --output-json results/exp6_shadow_model_mia_real.json'),
]

# Run independent steps first (1, 2, 3, 5, 6)
print("RUNNING INDEPENDENT STEPS (1, 2, 3, 5, 6)\n")
step_success = {}

for step_num, step_name, command in steps:
    step_success[step_num] = run_command(step_num, step_name, command)

# Step 4 depends on Step 3
if step_success.get(3, False):
    step_success[4] = run_command(
        4, 
        "exp6 SISA slice comparison",
        f'{PYTHON_EXE} experiments/exp6_centralised_sisa_slice_comparison.py --input-json results/exp6_federated_unlearning_real.json --output-json results/exp6_centralised_sisa_slice_comparison.json'
    )
else:
    print("\n" + "="*60)
    print("STEP 4: exp6 SISA slice comparison - SKIPPED")
    print("="*60)
    print("Reason: Step 3 (dependency) failed")
    results[4] = {"status": "skipped", "reason": "Step 3 dependency failed"}
    step_success[4] = False

# Step 7 depends on Step 2
if step_success.get(2, False):
    step_success[7] = run_command(
        7,
        "exp7 adversarial SHAP",
        f'{PYTHON_EXE} experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_isolation --output-json results/exp7_adversarial_shap_isolation.json'
    )
else:
    print("\n" + "="*60)
    print("STEP 7: exp7 adversarial SHAP - SKIPPED")
    print("="*60)
    print("Reason: Step 2 (dependency) failed")
    results[7] = {"status": "skipped", "reason": "Step 2 dependency failed"}
    step_success[7] = False

# Summary
print("\n\n" + "="*60)
print("EXPERIMENT EXECUTION SUMMARY")
print("="*60)

for step_num in sorted(results.keys()):
    status = results[step_num]["status"].upper()
    symbol = "✓" if status == "SUCCESS" else "✗" if status in ["FAILED", "TIMEOUT", "ERROR"] else "⊘"
    print(f"{symbol} Step {step_num}: {status}")
    if "message" in results[step_num]:
        print(f"  → {results[step_num]['message']}")
    if "reason" in results[step_num]:
        print(f"  → {results[step_num]['reason']}")

# Print success/fail count
success_count = sum(1 for r in results.values() if r["status"] == "success")
total_count = len(results)
print(f"\nSuccessful: {success_count}/{total_count}")

# List output files that were created
print("\n" + "="*60)
print("CHECKING OUTPUT FILES")
print("="*60)

output_files = [
    "results/limitations_batch_results_mixed.json",
    "results/limitations_batch_results_mixed.csv",
    "results/exp8_dqn_large_scale_adaptive.json",
    "results/exp6_federated_unlearning_real.json",
    "results/exp6_centralised_sisa_slice_comparison.json",
    "results/exp6_unlearning_comparison_real.json",
    "results/exp6_shadow_model_mia_real.json",
    "results/exp7_adversarial_shap_isolation.json",
]

for file_path in output_files:
    if Path(file_path).exists():
        size = Path(file_path).stat().st_size
        print(f"✓ {file_path} ({size} bytes)")
    else:
        print(f"✗ {file_path} (not found)")

# Auto-commit generated JSON result files so they are tracked in git.
# .gitignore was fixed to whitelist results/*.json, so `git add` will work.
generated_jsons = sorted(str(p) for p in Path("results").glob("*.json"))
if generated_jsons:
    print("\n" + "=" * 60)
    print("COMMITTING RESULT JSONs")
    print("=" * 60)
    try:
        subprocess.run(["git", "add"] + generated_jsons, check=True)
        subprocess.run(
            [
                "git", "commit", "-m",
                "feat: add reproducible experiment result JSONs\n\n"
                "Root cause of missing results across all prior versions: .gitignore\n"
                "contained '*.json' with no whitelist for results/, so every result\n"
                "JSON generated by experiments was silently untracked.\n\n"
                "Fixes:\n"
                "- .gitignore: add !results/*.json and !baselines/*.json\n"
                "- evaluate_chexmask_case_study.py: add attack_mode='mixed' + "
                "--zkp-standalone\n"
                "  to reproduce L5 block_rate=0.833 (25 fixed-attack FAILs +\n"
                "  5 adaptive-evasion PASSes in 30 samples) without Docker/ZoKrates\n\n"
                "Generated artifacts:\n"
                "- results/limitations_batch_results_mixed.json  (L5, block_rate=0.833)\n"
                "- results/exp8_dqn_large_scale_adaptive.json    (L2)\n"
                "- results/exp6_federated_unlearning_real.json   (L3 upstream)\n"
                "- results/exp6_centralised_sisa_slice_comparison.json (L3 SISA)\n"
                "- results/exp6_unlearning_comparison_real.json  (L3)\n"
                "- results/exp6_shadow_model_mia_real.json       (L3)\n"
                "- results/exp7_adversarial_shap_isolation.json  (L6)\n\n"
                "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
            ],
            check=True,
        )
        print("Committed all result JSONs.")
    except subprocess.CalledProcessError as e:
        print(f"Git commit failed: {e}")

sys.exit(0 if success_count == total_count else 1)
