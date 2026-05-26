#!/usr/bin/env python3
"""
This script runs full_workflow.py and captures all relevant output and file verification data.
"""
import subprocess
import sys
import os
import json
from pathlib import Path

def get_file_size(path):
    """Get file size in bytes"""
    try:
        return os.path.getsize(path)
    except:
        return None

def read_json_safely(path):
    """Read JSON file safely"""
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except:
        return None

def main():
    work_dir = r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27'
    os.chdir(work_dir)
    
    # Verify full_workflow.py exists
    if not os.path.exists('full_workflow.py'):
        print("ERROR: full_workflow.py not found")
        return 1
    
    # Run the workflow
    print("Starting full_workflow.py execution...")
    try:
        result = subprocess.run(
            [sys.executable, 'full_workflow.py'],
            capture_output=True,
            text=True,
            cwd=work_dir,
            timeout=600  # 10 minute timeout
        )
    except subprocess.TimeoutExpired:
        print("ERROR: Workflow execution timed out after 10 minutes")
        return 1
    except Exception as e:
        print(f"ERROR: Failed to execute workflow: {e}")
        return 1
    
    exit_code = result.returncode
    
    # Build results report
    report = {
        "execution": {
            "exit_code": exit_code,
            "success": exit_code == 0,
        },
        "output": {
            "stdout_preview": result.stdout[:2000] if result.stdout else "",
            "stderr_preview": result.stderr[:2000] if result.stderr else "",
            "has_stdout": bool(result.stdout),
            "has_stderr": bool(result.stderr),
        },
        "files": {}
    }
    
    # Check exp8 file
    exp8_path = "results/exp8_dqn_large_scale_adaptive.json"
    exp8_exists = os.path.exists(exp8_path)
    exp8_size = get_file_size(exp8_path)
    
    report["files"]["exp8"] = {
        "path": exp8_path,
        "exists": exp8_exists,
        "size_bytes": exp8_size,
    }
    
    if exp8_exists and exp8_size:
        exp8_data = read_json_safely(exp8_path)
        if exp8_data:
            report["files"]["exp8"]["structure"] = {
                "has_byzantine_sweep": "byzantine_sweep" in exp8_data,
                "byzantine_sweep_count": len(exp8_data.get("byzantine_sweep", [])),
                "f_values": [e.get("f") for e in exp8_data.get("byzantine_sweep", [])],
                "has_dqn_policy_records": "dqn_policy_records" in exp8_data,
                "dqn_records_count": len(exp8_data.get("dqn_policy_records", [])),
                "has_summary": "summary" in exp8_data,
                "has_per_seed": "per_seed" in exp8_data,
            }
    
    # Check exp7 file
    exp7_path = "results/exp7_adversarial_shap_section33.json"
    exp7_exists = os.path.exists(exp7_path)
    exp7_size = get_file_size(exp7_path)
    
    report["files"]["exp7"] = {
        "path": exp7_path,
        "exists": exp7_exists,
        "size_bytes": exp7_size,
    }
    
    if exp7_exists and exp7_size:
        exp7_data = read_json_safely(exp7_path)
        if exp7_data:
            report["files"]["exp7"]["structure"] = {
                "has_feature_importance": "feature_importance_ranked" in exp7_data,
                "feature_count": len(exp7_data.get("feature_importance_ranked", [])),
                "model": exp7_data.get("model"),
                "shap_mode": exp7_data.get("shap_mode"),
                "has_metrics": "metrics" in exp7_data,
                "accuracy": exp7_data.get("metrics", {}).get("accuracy"),
                "roc_auc": exp7_data.get("metrics", {}).get("roc_auc"),
            }
    
    # Summary
    report["summary"] = {
        "both_files_created": exp8_exists and exp7_exists,
        "total_bytes": (exp8_size or 0) + (exp7_size or 0),
        "workflow_success": exit_code == 0 and exp8_exists and exp7_exists,
    }
    
    # Write report to file
    report_path = "workflow_execution_report.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    # Also print a summary
    print("\n" + "="*80)
    print("WORKFLOW EXECUTION SUMMARY")
    print("="*80)
    print(f"Exit Code: {exit_code} {'✓' if exit_code == 0 else '✗'}")
    print(f"exp8 file exists: {exp8_exists} {'✓' if exp8_exists else '✗'}")
    if exp8_exists:
        print(f"  Size: {exp8_size:,} bytes")
    print(f"exp7 file exists: {exp7_exists} {'✓' if exp7_exists else '✗'}")
    if exp7_exists:
        print(f"  Size: {exp7_size:,} bytes")
    print(f"Both files created: {exp8_exists and exp7_exists} {'✓' if (exp8_exists and exp7_exists) else '✗'}")
    print(f"\nReport saved to: {report_path}")
    print("="*80)
    
    return 0 if (exit_code == 0 and exp8_exists and exp7_exists) else 1

if __name__ == '__main__':
    sys.exit(main())
