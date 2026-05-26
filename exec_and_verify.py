#!/usr/bin/env python
"""
Standalone script to execute full_workflow.py and report results.
This script can be run independently.
"""
import subprocess
import sys
import os
import json

def main():
    # Change to working directory
    work_dir = r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27'
    os.chdir(work_dir)
    
    print("="*80)
    print("WORKFLOW EXECUTION REPORT")
    print("="*80)
    
    # Run full_workflow.py
    print("\nExecuting full_workflow.py...")
    result = subprocess.run(
        [sys.executable, 'full_workflow.py'],
        capture_output=True,
        text=True,
        timeout=300  # 5 minute timeout
    )
    
    exit_code = result.returncode
    stdout_output = result.stdout
    stderr_output = result.stderr
    
    print(f"\nExit Code: {exit_code}")
    
    if stdout_output:
        print("\n--- STDOUT ---")
        print(stdout_output)
    
    if stderr_output:
        print("\n--- STDERR ---")
        print(stderr_output)
    
    # Check for output files
    print("\n" + "="*80)
    print("OUTPUT FILE VERIFICATION")
    print("="*80)
    
    exp8_path = "results/exp8_dqn_large_scale_adaptive.json"
    exp7_path = "results/exp7_adversarial_shap_section33.json"
    
    exp8_exists = os.path.exists(exp8_path)
    exp7_exists = os.path.exists(exp7_path)
    
    print(f"\n✓ exp8_dqn_large_scale_adaptive.json exists: {exp8_exists}")
    if exp8_exists:
        exp8_size = os.path.getsize(exp8_path)
        print(f"  File size: {exp8_size:,} bytes")
        try:
            with open(exp8_path, 'r') as f:
                exp8_data = json.load(f)
            print(f"  Keys: {', '.join(exp8_data.keys())}")
            if 'summary' in exp8_data:
                print(f"  Summary keys: {len(exp8_data['summary'])} entries")
            if 'byzantine_sweep' in exp8_data:
                print(f"  Byzantine sweep entries: {len(exp8_data['byzantine_sweep'])} (f values: {[e.get('f') for e in exp8_data['byzantine_sweep']]})")
            if 'dqn_policy_records' in exp8_data:
                print(f"  DQN policy records: {len(exp8_data['dqn_policy_records'])} records")
        except Exception as e:
            print(f"  Error reading file: {e}")
    
    print(f"\n✓ exp7_adversarial_shap_section33.json exists: {exp7_exists}")
    if exp7_exists:
        exp7_size = os.path.getsize(exp7_path)
        print(f"  File size: {exp7_size:,} bytes")
        try:
            with open(exp7_path, 'r') as f:
                exp7_data = json.load(f)
            print(f"  Keys: {', '.join(exp7_data.keys())}")
            if 'feature_importance_ranked' in exp7_data:
                print(f"  Feature importance entries: {len(exp7_data['feature_importance_ranked'])}")
                for i, feat in enumerate(exp7_data['feature_importance_ranked'][:5], 1):
                    print(f"    {i}. {feat['feature']}: {feat['importance']:.6f}")
        except Exception as e:
            print(f"  Error reading file: {e}")
    
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Exit code: {exit_code} {'✓ SUCCESS' if exit_code == 0 else '✗ FAILURE'}")
    print(f"exp8 output created: {'✓ YES' if exp8_exists else '✗ NO'}")
    print(f"exp7 output created: {'✓ YES' if exp7_exists else '✗ NO'}")
    print(f"Both files created: {'✓ YES' if (exp8_exists and exp7_exists) else '✗ NO'}")
    
    if exp8_exists:
        print(f"\nexp8_dqn_large_scale_adaptive.json: {os.path.getsize(exp8_path):,} bytes")
    if exp7_exists:
        print(f"exp7_adversarial_shap_section33.json: {os.path.getsize(exp7_path):,} bytes")
    
    return exit_code

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
