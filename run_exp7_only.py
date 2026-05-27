#!/usr/bin/env python3
"""
Standalone exp7 analysis runner that processes exp8 output.
This replicates the relevant parts of full_workflow.py.
"""
import json
import os
import sys
import numpy as np
from pathlib import Path

# Setup
work_dir = r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27'
os.chdir(work_dir)

print("="*80)
print("EXP7 ADVERSARIAL SHAP ANALYSIS")
print("="*80)

exp8_path = "results/exp8_dqn_large_scale_adaptive.json"
exp7_path = "results/exp7_adversarial_shap_section33.json"

# Check if exp8 exists
if not os.path.exists(exp8_path):
    print(f"ERROR: {exp8_path} not found")
    sys.exit(1)

print(f"Loading exp8 data from: {exp8_path}")

try:
    with open(exp8_path, 'r', encoding='utf-8') as f:
        exp8_data = json.load(f)
except Exception as e:
    print(f"ERROR: Failed to load exp8 data: {e}")
    sys.exit(1)

print("✓ Loaded exp8 data")
print(f"  Experiment: {exp8_data.get('experiment')}")
print(f"  DQN records available: {len(exp8_data.get('dqn_policy_records', []))}")

# Extract X, y from exp8 data
records = exp8_data.get("dqn_policy_records", [])
print(f"\nProcessing {len(records)} dqn_policy_records...")

X = []
y = []
names = ["tau", "phi", "psi", "rho", "C", "M", "delta"]

for row in records:
    if not row.get("in_exploitation", False):
        continue
    state_v = row.get("state_vector", [])
    if not state_v or len(state_v) != 7:
        continue
    X.append(np.asarray(state_v, dtype=float))
    y.append(int(row.get("label_greedy_byzantine", 0)))

if not X:
    print("ERROR: No valid exploitation-phase DQN state rows found")
    sys.exit(1)

X = np.asarray(X, dtype=float)
y = np.asarray(y, dtype=int)

print(f"✓ Extracted {len(X)} records")
print(f"  Features: {X.shape[1]} dimensions")
print(f"  Positive class (greedy_byzantine): {np.sum(y == 1)}")
print(f"  Negative class (greedy_honest): {np.sum(y == 0)}")

if len(np.unique(y)) < 2:
    print("ERROR: Need both positive and negative classes for analysis")
    sys.exit(1)

# Train model
print("\nTraining RandomForestClassifier...")
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

model = RandomForestClassifier(
    n_estimators=300,
    max_depth=6,
    random_state=42,
    class_weight="balanced",
)
model.fit(X_train, y_train)
print("✓ Model trained")

y_prob = model.predict_proba(X_test)[:, 1]
y_pred = (y_prob >= 0.5).astype(int)
acc = accuracy_score(y_test, y_pred)
auc = roc_auc_score(y_test, y_prob)

print(f"  Accuracy: {acc:.4f}")
print(f"  AUC: {auc:.4f}")

# Feature importance
print("\nAnalyzing feature importance...")
shap_mode = "permutation"
ranking = []

try:
    print("  Attempting to use SHAP TreeExplainer...")
    import shap
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_test)
    if isinstance(shap_values, list):
        sv = np.asarray(shap_values[-1], dtype=float)
    else:
        sv = np.asarray(shap_values, dtype=float)
    importance = np.mean(np.abs(sv), axis=0)
    shap_mode = "shap_tree"
    print("  ✓ Using SHAP mode")
    for n, imp in sorted(zip(names, importance), key=lambda t: t[1], reverse=True):
        ranking.append({"feature": n, "importance": float(imp)})
except Exception as e:
    print(f"  SHAP not available ({type(e).__name__}), using permutation importance...")
    perm = permutation_importance(
        model,
        X_test,
        y_test,
        n_repeats=20,
        random_state=42,
        scoring="roc_auc",
    )
    for n, imp in sorted(zip(names, perm.importances_mean), key=lambda t: t[1], reverse=True):
        ranking.append({"feature": n, "importance": float(imp)})

print("Top features by importance:")
for i, item in enumerate(ranking[:5], 1):
    print(f"  {i}. {item['feature']}: {item['importance']:.6f}")

# Save exp7 output
print(f"\nSaving exp7 output to: {exp7_path}")

exp7_output = {
    "experiment": "exp7_adversarial_shap_analysis",
    "analysis_scope": {
        "target": "DQN policy state vectors",
        "feature_sources": names,
        "labels": {"positive": "greedy_byzantine", "negative": "greedy_honest"},
    },
    "analysis_target": "dqn_state",
    "input_json": exp8_path,
    "n_runs": int(len(X)),
    "n_positive": int(np.sum(y == 1)),
    "n_negative": int(np.sum(y == 0)),
    "model": "RandomForestClassifier",
    "shap_mode": shap_mode,
    "metrics": {
        "accuracy": float(acc),
        "roc_auc": float(auc),
    },
    "feature_importance_ranked": ranking,
}

try:
    os.makedirs("results", exist_ok=True)
    with open(exp7_path, "w", encoding="utf-8") as f:
        json.dump(exp7_output, f, indent=2)
    
    file_size = os.path.getsize(exp7_path)
    print(f"✓ Saved exp7 output")
    print(f"  File size: {file_size:,} bytes")
except Exception as e:
    print(f"ERROR: Failed to save exp7 output: {e}")
    sys.exit(1)

print("\n" + "="*80)
print("SUCCESS")
print("="*80)
print(f"exp8: {os.path.getsize(exp8_path):,} bytes")
print(f"exp7: {os.path.getsize(exp7_path):,} bytes")
