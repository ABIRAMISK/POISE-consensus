# Install dependencies
Write-Host "Installing numpy and scikit-learn..."
& "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" -m pip install numpy scikit-learn --quiet
Write-Host "Dependencies installed"

# Change to working directory
cd "C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27"

# Run experiment 8
Write-Host "`n=== Running Experiment 8 ==="
$exp8_output = & "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp8_dqn_large_scale_adaptive.py 2>&1
Write-Host $exp8_output
Write-Host "Experiment 8 exit code: $LASTEXITCODE"

# Check if output file exists
if (Test-Path "results/exp8_dqn_large_scale_adaptive.json") {
    $size = (Get-Item "results/exp8_dqn_large_scale_adaptive.json").Length
    Write-Host "Output file exists: results/exp8_dqn_large_scale_adaptive.json (Size: $size bytes)"
    $content = Get-Content "results/exp8_dqn_large_scale_adaptive.json" -Raw
    $first200 = $content.Substring(0, [Math]::Min(200, $content.Length))
    Write-Host "First 200 chars: $first200"
} else {
    Write-Host "Output file NOT found: results/exp8_dqn_large_scale_adaptive.json"
}

# Run experiment 7
Write-Host "`n=== Running Experiment 7 ==="
$exp7_output = & "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_state --output-json results/exp7_adversarial_shap_section33.json 2>&1
Write-Host $exp7_output
Write-Host "Experiment 7 exit code: $LASTEXITCODE"

# Check if output file exists
if (Test-Path "results/exp7_adversarial_shap_section33.json") {
    $size = (Get-Item "results/exp7_adversarial_shap_section33.json").Length
    Write-Host "Output file exists: results/exp7_adversarial_shap_section33.json (Size: $size bytes)"
    $content = Get-Content "results/exp7_adversarial_shap_section33.json" -Raw
    $first200 = $content.Substring(0, [Math]::Min(200, $content.Length))
    Write-Host "First 200 chars: $first200"
} else {
    Write-Host "Output file NOT found: results/exp7_adversarial_shap_section33.json"
}
