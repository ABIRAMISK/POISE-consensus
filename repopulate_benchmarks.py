import subprocess
import time
import json
import psutil
import os
import numpy as np

# Total runs per algorithm for  statistical significance
N_RUNS = 20

TEST_CASES = [
    {"Algorithm": "ECC", "Parameter": "BabyJubJub (POISE)", "File": "reliability_proof.zok"},
    {"Algorithm": "RSA", "Parameter": "2048 (Mirror)", "File": "rsa_complexity.zok"},
    {"Algorithm": "ECC", "Parameter": "secp256k1 (Industry)", "File": "ecdsa_complexity.zok"}
]

def profile_iteration(circuit_file):
    start_time = time.time()
    cmd = f'docker run --rm -v "{os.getcwd()}/zokrates-circuits/circuits:/home/zokrates/workspace" -w /home/zokrates/workspace zokrates/zokrates:latest zokrates compile -i {circuit_file}'
    process = subprocess.Popen(cmd, shell=True)
    
    cpu_list, mem_list = [], []
    while process.poll() is None:
        cpu_list.append(psutil.cpu_percent(interval=0.1))
        mem_list.append(psutil.virtual_memory().used / (1024 * 1024))
        
    return time.time() - start_time, np.mean(cpu_list), max(mem_list) - min(mem_list)

def main():
    final_results = []
    print(f"Starting  Statistical Benchmark (N={N_RUNS} runs per case)")
    
    for test in TEST_CASES:
        times, cpus, mems = [], [], []
        print(f"\nEvaluating: {test['Parameter']}...")
        
        for i in range(N_RUNS):
            duration, cpu, mem = profile_iteration(test["File"])
            times.append(duration)
            cpus.append(cpu)
            mems.append(mem)
            print(f"  Run {i+1}: {duration:.2f}s | CPU: {cpu:.1f}%")
        
        # Calculate Statistics for the Paper
        test.update({
            "Mean Proof Time (s)": round(np.mean(times), 4),
            "Std Dev Time": round(np.std(times), 4),
            "Avg CPU (%)": round(np.mean(cpus), 2),
            "Peak Mem (MiB)": round(np.mean(mems), 2),
            "Total Runs": N_RUNS
        })
        final_results.append(test)
    
    with open("baselines/benchmark_summary.json", "w") as f:
        json.dump(final_results, f, indent=2)
    print("\n benchmark_summary.json populated with STATISTICAL data.")

if __name__ == "__main__":
    main()