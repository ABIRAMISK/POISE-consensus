@echo off
cd /d C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27

echo Installing numpy and scikit-learn...
"C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" -m pip install numpy scikit-learn --quiet
if errorlevel 1 (
    echo Installation failed with error code %errorlevel%
) else (
    echo Installation succeeded
)

echo.
echo === Running Experiment 8 ===
"C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp8_dqn_large_scale_adaptive.py
set EXP8_EXIT=%errorlevel%
echo Experiment 8 exit code: %EXP8_EXIT%

if exist "results/exp8_dqn_large_scale_adaptive.json" (
    echo Output file exists: results/exp8_dqn_large_scale_adaptive.json
    for %%A in (results/exp8_dqn_large_scale_adaptive.json) do (
        echo File size: %%~zA bytes
    )
) else (
    echo Output file NOT found: results/exp8_dqn_large_scale_adaptive.json
)

echo.
echo === Running Experiment 7 ===
"C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_state --output-json results/exp7_adversarial_shap_section33.json
set EXP7_EXIT=%errorlevel%
echo Experiment 7 exit code: %EXP7_EXIT%

if exist "results/exp7_adversarial_shap_section33.json" (
    echo Output file exists: results/exp7_adversarial_shap_section33.json
    for %%A in (results/exp7_adversarial_shap_section33.json) do (
        echo File size: %%~zA bytes
    )
) else (
    echo Output file NOT found: results/exp7_adversarial_shap_section33.json
)

pause
