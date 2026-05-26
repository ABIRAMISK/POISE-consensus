#!/usr/bin/env python
"""Run exp7 directly by calling its main function."""
import json
import os
import sys
import math
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

os.chdir(r'C:\Users\Welcome\Desktop\POISE_Framework.worktrees\copilot-worktree-2026-05-26T06-51-27')

def _load_json(input_json):
    with open(input_json, "r", encoding="utf-8") as f:
        return json.load(f)


def _rows_to_xy_dqn_state(input_json):
    data = _load_json(input_json)
    if not isinstance(data, dict) or "dqn_policy_records" not in data:
        raise ValueError("Expected exp8 JSON with key 'dqn_policy_records'.")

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

    if not X:
        raise ValueError("No valid exploitation-phase DQN state rows found in input JSON.")

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    return X, y


def _feature_names_dqn_state():
    return ["tau", "phi", "psi", "rho", "C", "M", "delta"]


def main():
    input_json = 'results/exp8_dqn_large_scale_adaptive.json'
    output_json = 'results/exp7_adversarial_shap_section33.json'
    seed = 42
    
    print("Loading data from:", input_json)
    X, y = _rows_to_xy_dqn_state(input_json)
    names = _feature_names_dqn_state()
    positive_name = "greedy_byzantine"
    negative_name = "greedy_honest"

    print(f"Loaded {len(X)} records with {len(names)} features")
    print(f"Positive class: {np.sum(y == 1)}, Negative class: {np.sum(y == 0)}")

    if len(np.unique(y)) < 2:
        raise ValueError(
            "Need both PASS and FAIL rows for adversarial importance analysis. "
            "Run evaluator with attack mode that produces both outcomes."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=seed, stratify=y
    )

    print("Training RandomForestClassifier...")
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=6,
        random_state=seed,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)

    y_prob = model.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)
    acc = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_prob)

    # Prefer SHAP if available; otherwise fallback to permutation importance.
    shap_mode = "permutation"
    ranking = []
    try:
        import shap  # type: ignore

        print("Using SHAP TreeExplainer...")
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X_test)
        if isinstance(shap_values, list):
            # For binary classification sklearn trees often return [class0, class1]
            sv = np.asarray(shap_values[-1], dtype=float)
        else:
            sv = np.asarray(shap_values, dtype=float)
        importance = np.mean(np.abs(sv), axis=0)
        shap_mode = "shap_tree"
        for n, imp in sorted(zip(names, importance), key=lambda t: t[1], reverse=True):
            ranking.append({"feature": n, "importance": float(imp)})
    except Exception as e:
        print(f"SHAP not available ({e}), falling back to permutation importance...")
        perm = permutation_importance(
            model,
            X_test,
            y_test,
            n_repeats=20,
            random_state=seed,
            scoring="roc_auc",
        )
        for n, imp in sorted(zip(names, perm.importances_mean), key=lambda t: t[1], reverse=True):
            ranking.append({"feature": n, "importance": float(imp)})

    os.makedirs(os.path.dirname(output_json), exist_ok=True)
    out = {
        "experiment": "exp7_adversarial_shap_analysis",
        "analysis_scope": {
            "target": "DQN policy state vectors",
            "feature_sources": names,
            "labels": {"positive": positive_name, "negative": negative_name},
        },
        "analysis_target": "dqn_state",
        "input_json": input_json,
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
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Saved adversarial importance report: {output_json}")
    print(f"Runs={len(X)}, positive={int(np.sum(y==1))}, negative={int(np.sum(y==0))}, AUC={auc:.4f}")
    print("Top 8 features:")
    for item in ranking[:8]:
        print(f"  {item['feature']}: {item['importance']:.6f}")

if __name__ == "__main__":
    main()
