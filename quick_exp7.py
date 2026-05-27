import json
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
import os

os.chdir(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27')

# Load exp8 data
with open('results/exp8_dqn_large_scale_adaptive.json', 'r') as f:
    data = json.load(f)

records = data.get("dqn_policy_records", [])
X = []
y = []

for row in records:
    if not row.get("in_exploitation", False):
        continue
    state_v = row.get("state_vector", [])
    if not state_v or len(state_v) != 7:
        continue
    X.append(np.asarray(state_v, dtype=float))
    y.append(int(row.get("label_greedy_byzantine", 0)))

X = np.asarray(X, dtype=float)
y = np.asarray(y, dtype=int)

names = ["tau", "phi", "psi", "rho", "C", "M", "delta"]

# Train model
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)

model = RandomForestClassifier(n_estimators=300, max_depth=6, random_state=42, class_weight="balanced")
model.fit(X_train, y_train)

y_prob = model.predict_proba(X_test)[:, 1]
y_pred = (y_prob >= 0.5).astype(int)
acc = accuracy_score(y_test, y_pred)
auc = roc_auc_score(y_test, y_prob)

# Feature importance
shap_mode = "permutation"
ranking = []
try:
    import shap
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_test)
    if isinstance(shap_values, list):
        sv = np.asarray(shap_values[-1], dtype=float)
    else:
        sv = np.asarray(shap_values, dtype=float)
    importance = np.mean(np.abs(sv), axis=0)
    shap_mode = "shap_tree"
    for n, imp in sorted(zip(names, importance), key=lambda t: t[1], reverse=True):
        ranking.append({"feature": n, "importance": float(imp)})
except:
    perm = permutation_importance(model, X_test, y_test, n_repeats=20, random_state=42, scoring="roc_auc")
    for n, imp in sorted(zip(names, perm.importances_mean), key=lambda t: t[1], reverse=True):
        ranking.append({"feature": n, "importance": float(imp)})

out = {
    "experiment": "exp7_adversarial_shap_analysis",
    "analysis_scope": {"target": "DQN policy state vectors", "feature_sources": names, "labels": {"positive": "greedy_byzantine", "negative": "greedy_honest"}},
    "analysis_target": "dqn_state",
    "input_json": "results/exp8_dqn_large_scale_adaptive.json",
    "n_runs": int(len(X)),
    "n_positive": int(np.sum(y == 1)),
    "n_negative": int(np.sum(y == 0)),
    "model": "RandomForestClassifier",
    "shap_mode": shap_mode,
    "metrics": {"accuracy": float(acc), "roc_auc": float(auc)},
    "feature_importance_ranked": ranking,
}

with open('results/exp7_adversarial_shap_section33.json', 'w') as f:
    json.dump(out, f, indent=2)

print("SUCCESS")
