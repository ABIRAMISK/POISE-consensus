@echo off
cd /d "C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27"

echo ===== Installing Dependencies =====
python -m pip install numpy scikit-learn -q
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    exit /b 1
)

echo.
echo ===== Running exp8_dqn_byzantine_sweep.py =====
python experiments/exp8_dqn_byzantine_sweep.py
if errorlevel 1 (
    echo ERROR: exp8 script failed
    exit /b 1
)

echo.
echo ===== Checking for exp8 output file =====
if exist results\exp8_dqn_large_scale_adaptive.json (
    echo SUCCESS: exp8 output file found
    for %%A in (results\exp8_dqn_large_scale_adaptive.json) do echo File size: %%~zA bytes
) else (
    echo ERROR: exp8 output file not found
)

echo.
echo ===== Running exp7_adversarial_shap_analysis.py =====
python experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_state --output-json results/exp7_adversarial_shap_section33.json
if errorlevel 1 (
    echo ERROR: exp7 script failed
    exit /b 1
)

echo.
echo ===== Checking for exp7 output file =====
if exist results\exp7_adversarial_shap_section33.json (
    echo SUCCESS: exp7 output file found
    for %%A in (results\exp7_adversarial_shap_section33.json) do echo File size: %%~zA bytes
) else (
    echo ERROR: exp7 output file not found
)

echo.
echo ===== ALL SCRIPTS COMPLETED SUCCESSFULLY =====
