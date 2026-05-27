import json
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance  
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

# Load exp8 data
with open(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27\results\exp8_dqn_large_scale_adaptive.json') as f:
    exp8 = json.load(f)

# Extract X and y
records = exp8.get('dqn_policy_records', [])
X, y = [], []
names = ["tau", "phi", "psi", "rho", "C", "M", "delta"]

for r in records:
    if r.get('in_exploitation', False) and len(r.get('state_vector', [])) == 7:
        X.append(r['state_vector'])
        y.append(r.get('label_greedy_byzantine', 0))

X = np.array(X, dtype=float)
y = np.array(y, dtype=int)

# Split and train
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
clf = RandomForestClassifier(n_estimators=300, max_depth=6, random_state=42, class_weight='balanced')
clf.fit(X_train, y_train)

# Metrics
y_prob = clf.predict_proba(X_test)[:, 1]
y_pred = (y_prob >= 0.5).astype(int)
acc = float(accuracy_score(y_test, y_pred))
auc = float(roc_auc_score(y_test, y_prob))

# Feature importance
shap_mode = 'permutation'
ranking = []
try:
    import shap
    explainer = shap.TreeExplainer(clf)
    sv = explainer.shap_values(X_test)
    if isinstance(sv, list): sv = sv[-1]
    importance = np.mean(np.abs(sv), axis=0)
    shap_mode = 'shap_tree'
    for n, i in sorted(zip(names, importance), key=lambda t: t[1], reverse=True):
        ranking.append({'feature': n, 'importance': float(i)})
except:
    perm = permutation_importance(clf, X_test, y_test, n_repeats=20, random_state=42, scoring='roc_auc')
    for n, i in sorted(zip(names, perm.importances_mean), key=lambda t: t[1], reverse=True):
        ranking.append({'feature': n, 'importance': float(i)})

# Save
exp7_output = {
    'experiment': 'exp7_adversarial_shap_analysis',
    'analysis_scope': {'target': 'DQN policy state vectors', 'feature_sources': names, 'labels': {'positive': 'greedy_byzantine', 'negative': 'greedy_honest'}},
    'analysis_target': 'dqn_state',
    'input_json': 'results/exp8_dqn_large_scale_adaptive.json',
    'n_runs': int(len(X)),
    'n_positive': int(np.sum(y == 1)),
    'n_negative': int(np.sum(y == 0)),
    'model': 'RandomForestClassifier',
    'shap_mode': shap_mode,
    'metrics': {'accuracy': acc, 'roc_auc': auc},
    'feature_importance_ranked': ranking,
}

with open(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27\results\exp7_adversarial_shap_section33.json', 'w') as f:
    json.dump(exp7_output, f, indent=2)

print('SUCCESS: exp7 output created')
