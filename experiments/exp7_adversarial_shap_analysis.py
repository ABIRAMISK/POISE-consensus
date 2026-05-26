import argparse
import json
import os

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score


def _load_runs(input_json):
    with open(input_json, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "runs" in data:
        return data["runs"]
    raise ValueError("Unsupported JSON format. Expected list or {'runs': [...]}.")


def _rows_to_xy(runs):
    X = []
    y = []
    for row in runs:
        mask_v = row.get("mask_vector", [])
        eval_v = row.get("evaluated_vector", [])
        if not mask_v or not eval_v:
            continue
        mask_v = np.asarray(mask_v, dtype=float)
        eval_v = np.asarray(eval_v, dtype=float)
        diff_v = eval_v - mask_v
        features = np.concatenate(
            [
                eval_v,
                diff_v,
                np.array([
                    float(np.sum(eval_v)),
                    float(np.sum(mask_v)),
                    float(np.sum(np.abs(diff_v))),
                    float(row.get("perturbation_magnitude", np.sum(np.abs(diff_v)))),
                ]),
            ]
        )
        X.append(features)
        y.append(1 if row.get("zkp_status") == "FAIL" else 0)
    if not X:
        raise ValueError("No valid runs with vectors found in input JSON.")
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    return X, y


def _feature_names(vector_dim):
    names = []
    for i in range(vector_dim):
        names.append(f"eval_v{i}")
    for i in range(vector_dim):
        names.append(f"delta_v{i}")
    names.extend(["sum_eval", "sum_mask", "sum_abs_delta", "perturbation_magnitude"])
    return names


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Adversarial SHAP/permutation analysis on evaluator vectors "
            "(mask_vector/evaluated_vector) from POISE batch artifacts."
        )
    )
    parser.add_argument("--input-json", required=True, help="Path to evaluator JSON artifact.")
    parser.add_argument("--output-json", default="results/exp7_adversarial_shap.json", help="Output JSON path.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    args = parser.parse_args()

    runs = _load_runs(args.input_json)
    X, y = _rows_to_xy(runs)
    names = _feature_names(vector_dim=(X.shape[1] - 4) // 2)

    if len(np.unique(y)) < 2:
        raise ValueError(
            "Need both PASS and FAIL rows for adversarial importance analysis. "
            "Run evaluator with attack mode that produces both outcomes."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=args.seed, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=6,
        random_state=args.seed,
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
    except Exception:
        perm = permutation_importance(
            model,
            X_test,
            y_test,
            n_repeats=20,
            random_state=args.seed,
            scoring="roc_auc",
        )
        for n, imp in sorted(zip(names, perm.importances_mean), key=lambda t: t[1], reverse=True):
            ranking.append({"feature": n, "importance": float(imp)})

    os.makedirs(os.path.dirname(args.output_json), exist_ok=True)
    out = {
        "experiment": "exp7_adversarial_shap_analysis",
        "analysis_scope": {
            "target": "Evaluator feature vectors",
            "feature_sources": ["mask_vector", "evaluated_vector", "delta", "aggregate sums"],
            "excludes": [
                "DQN state-action trajectory SHAP",
                "Per-step DQN policy explanation during isolation convergence",
            ],
        },
        "input_json": args.input_json,
        "n_runs": int(len(X)),
        "n_fail": int(np.sum(y == 1)),
        "n_pass": int(np.sum(y == 0)),
        "model": "RandomForestClassifier",
        "shap_mode": shap_mode,
        "metrics": {
            "accuracy": float(acc),
            "roc_auc": float(auc),
        },
        "feature_importance_ranked": ranking,
    }
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Saved adversarial importance report: {args.output_json}")
    print(f"Runs={len(X)}, FAIL={int(np.sum(y==1))}, PASS={int(np.sum(y==0))}, AUC={auc:.4f}")
    print("Top 8 features:")
    for item in ranking[:8]:
        print(f"  {item['feature']}: {item['importance']:.6f}")


if __name__ == "__main__":
    main()
