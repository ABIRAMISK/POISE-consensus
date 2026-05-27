@echo off
cd /d "C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27"

echo ===== Step 1: L5 mixed batch =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" evaluate_chexmask_case_study.py --dataset-dir "C:\Users\Welcome\Desktop\POISE_Framework\CheXmask-Database\TechnicalValidation\PhysicianAnnotations\DataSubsets" --sample-count 30 --sample-start 0 --attack-mode mixed --zkp-standalone --skip-ledger --output-json results/limitations_batch_results_mixed.json --output-csv results/limitations_batch_results_mixed.csv
if %ERRORLEVEL% EQU 0 (echo STEP 1 SUCCESS) else (echo STEP 1 FAILED with code %ERRORLEVEL%)

echo ===== Step 2: exp8 DQN large scale =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp8_dqn_large_scale_adaptive.py
if %ERRORLEVEL% EQU 0 (echo STEP 2 SUCCESS) else (echo STEP 2 FAILED with code %ERRORLEVEL%)

echo ===== Step 3: exp6 federated unlearning =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp6_federated_unlearning_real.py --dataset-dir "C:\Users\Welcome\Desktop\POISE_Framework\CheXmask-Database\TechnicalValidation\PhysicianAnnotations\DataSubsets" --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_federated_unlearning_real.json
if %ERRORLEVEL% EQU 0 (echo STEP 3 SUCCESS) else (echo STEP 3 FAILED with code %ERRORLEVEL%)

echo ===== Step 4: exp6 SISA slice comparison =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp6_centralised_sisa_slice_comparison.py --input-json results/exp6_federated_unlearning_real.json --output-json results/exp6_centralised_sisa_slice_comparison.json
if %ERRORLEVEL% EQU 0 (echo STEP 4 SUCCESS) else (echo STEP 4 FAILED with code %ERRORLEVEL%)

echo ===== Step 5: exp6 unlearning comparison =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp6_unlearning_comparison_real.py --dataset-dir "C:\Users\Welcome\Desktop\POISE_Framework\CheXmask-Database\TechnicalValidation\PhysicianAnnotations\DataSubsets" --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_unlearning_comparison_real.json
if %ERRORLEVEL% EQU 0 (echo STEP 5 SUCCESS) else (echo STEP 5 FAILED with code %ERRORLEVEL%)

echo ===== Step 6: exp6 shadow model MIA =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp6_shadow_model_mia_real.py --dataset-dir "C:\Users\Welcome\Desktop\POISE_Framework\CheXmask-Database\TechnicalValidation\PhysicianAnnotations\DataSubsets" --sample-limit 300 --seeds 42,43,44 --n-shadows 8 --output-json results/exp6_shadow_model_mia_real.json
if %ERRORLEVEL% EQU 0 (echo STEP 6 SUCCESS) else (echo STEP 6 FAILED with code %ERRORLEVEL%)

echo ===== Step 7: exp7 adversarial SHAP =====
call "C:\Users\Welcome\AppData\Local\Programs\Python\Python311\python.exe" experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_isolation --output-json results/exp7_adversarial_shap_isolation.json
if %ERRORLEVEL% EQU 0 (echo STEP 7 SUCCESS) else (echo STEP 7 FAILED with code %ERRORLEVEL%)

echo ===== All steps completed =====
