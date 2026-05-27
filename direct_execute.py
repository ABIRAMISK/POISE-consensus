#!/usr/bin/env python3
"""
Direct execution of the full_workflow.py script with comprehensive reporting.
This script runs independently without requiring PowerShell.
"""
import sys
import os
import json
import traceback

# Set up paths
work_dir = r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27'
os.chdir(work_dir)
sys.path.insert(0, work_dir)

def execute_workflow():
    """Execute the full workflow and return results"""
    results = {
        "workflow_executed": False,
        "exit_code": None,
        "error": None,
        "files_created": {},
        "file_sizes": {},
        "workflow_output": "",
        "exception": None
    }
    
    try:
        # Check if full_workflow.py exists
        if not os.path.exists('full_workflow.py'):
            results["error"] = "full_workflow.py not found in working directory"
            return results
        
        # Execute by importing and running (bypasses subprocess issues)
        print("Importing full_workflow module...")
        
        # Read and execute the script
        with open('full_workflow.py', 'r') as f:
            script_content = f.read()
        
        # Capture output by redirecting stdout/stderr
        from io import StringIO
        import sys
        
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        
        sys.stdout = StringIO()
        sys.stderr = StringIO()
        
        try:
            # Execute the script
            exec_globals = {'__name__': '__main__', '__file__': 'full_workflow.py'}
            exec(script_content, exec_globals)
            
            workflow_stdout = sys.stdout.getvalue()
            workflow_stderr = sys.stderr.getvalue()
            
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            
            results["workflow_executed"] = True
            results["exit_code"] = 0
            results["workflow_output"] = workflow_stdout
            if workflow_stderr:
                results["stderr"] = workflow_stderr
            
        except Exception as e:
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            
            results["exit_code"] = 1
            results["error"] = str(e)
            results["exception"] = traceback.format_exc()
            results["workflow_output"] = sys.stdout.getvalue() if hasattr(sys.stdout, 'getvalue') else ""
            raise
            
    except Exception as e:
        results["exit_code"] = 1
        results["error"] = str(e)
        results["exception"] = traceback.format_exc()
    
    # Check for output files
    exp8_path = "results/exp8_dqn_large_scale_adaptive.json"
    exp7_path = "results/exp7_adversarial_shap_section33.json"
    
    if os.path.exists(exp8_path):
        size = os.path.getsize(exp8_path)
        results["files_created"]["exp8"] = True
        results["file_sizes"]["exp8_bytes"] = size
    else:
        results["files_created"]["exp8"] = False
    
    if os.path.exists(exp7_path):
        size = os.path.getsize(exp7_path)
        results["files_created"]["exp7"] = True
        results["file_sizes"]["exp7_bytes"] = size
    else:
        results["files_created"]["exp7"] = False
    
    return results

def main():
    print("="*80)
    print("FULL WORKFLOW EXECUTION")
    print("="*80)
    
    results = execute_workflow()
    
    # Print results
    print(f"\nExit Code: {results.get('exit_code', 'N/A')}")
    print(f"Workflow Executed: {results.get('workflow_executed', False)}")
    
    # Files
    print("\nOutput Files:")
    print(f"  exp8_dqn_large_scale_adaptive.json exists: {results['files_created'].get('exp8', False)}")
    if results['file_sizes'].get('exp8_bytes'):
        print(f"    Size: {results['file_sizes']['exp8_bytes']:,} bytes")
    
    print(f"  exp7_adversarial_shap_section33.json exists: {results['files_created'].get('exp7', False)}")
    if results['file_sizes'].get('exp7_bytes'):
        print(f"    Size: {results['file_sizes']['exp7_bytes']:,} bytes")
    
    # Workflow output
    if results.get('workflow_output'):
        print("\nWorkflow Output:")
        print(results['workflow_output'][:1000])
        if len(results.get('workflow_output', '')) > 1000:
            print(f"... (truncated, total {len(results['workflow_output'])} chars)")
    
    # Errors
    if results.get('error'):
        print(f"\nError: {results['error']}")
    if results.get('exception'):
        print(f"\nException Details:\n{results['exception']}")
    
    # Save detailed report
    report_path = "workflow_execution_report.json"
    with open(report_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nDetailed report saved to: {report_path}")
    
    return results.get('exit_code', 1)

if __name__ == '__main__':
    sys.exit(main())
