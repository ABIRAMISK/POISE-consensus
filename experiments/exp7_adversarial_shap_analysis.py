import argparse
import json
import os

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score


def _load_json(input_json):
    with open(input_json, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_runs(input_json):
    data = _load_json(input_json)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "runs" in data:
        return data["runs"]
    raise ValueError("Unsupported JSON format. Expected list or {'runs': [...]}.")


def _rows_to_xy_evaluator(runs):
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
                    float(np.sum(mask_v)),
                    float(np.sum(np.abs(diff_v))),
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


def _feature_names_evaluator(vector_dim):
    names = []
    for i in range(vector_dim):
        names.append(f"eval_v{i}")
    for i in range(vector_dim):
        names.append(f"delta_v{i}")
    names.extend(["sum_mask", "sum_abs_delta"])
    return names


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


def _rows_to_xy_dqn_isolation(input_json):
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
        features = np.concatenate(
            [
                np.asarray(state_v, dtype=float),
                np.array(
                    [
                        float(row.get("episode_progress", 0.0)),
                        float(row.get("epsilon", 0.0)),
                        float(row.get("q_byzantine", 0.0)),
                        float(row.get("q_margin", 0.0)),
                        float(row.get("rolling_byzantine_rate", 0.0)),
                        float(row.get("reward", 0.0)),
                    ],
                    dtype=float,
                ),
            ]
        )
        X.append(features)
        y.append(int(row.get("in_convergence_window", 0)))

    if not X:
        raise ValueError("No valid exploitation-phase DQN isolation rows found in input JSON.")

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    return X, y


def _feature_names_dqn_isolation():
    return [
        "tau",
        "phi",
        "psi",
        "rho",
        "C",
        "M",
        "delta",
        "episode_progress",
        "epsilon",
        "q_byzantine",
        "q_margin",
        "rolling_byzantine_rate",
        "reward",
    ]


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Adversarial SHAP/permutation analysis. "
            "Default target is DQN state vectors from exp8 policy traces."
        )
    )
    parser.add_argument("--input-json", required=True, help="Path to input artifact JSON.")
    parser.add_argument(
        "--analysis-target",
        choices=["dqn_state", "dqn_isolation", "evaluator"],
        default="dqn_isolation",
        help="Use dqn_isolation for isolation-risk SHAP, dqn_state for greedy-action SHAP, evaluator for legacy vector analysis.",
    )
    parser.add_argument("--output-json", default="results/exp7_adversarial_shap_section33.json", help="Output JSON path.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    args = parser.parse_args()

    if args.analysis_target == "dqn_isolation":
        X, y = _rows_to_xy_dqn_isolation(args.input_json)
        names = _feature_names_dqn_isolation()
        positive_name = "pre_isolation_exploitation"
        negative_name = "post_isolation_or_stable_exploitation"
    elif args.analysis_target == "dqn_state":
        X, y = _rows_to_xy_dqn_state(args.input_json)
        names = _feature_names_dqn_state()
        positive_name = "greedy_byzantine"
        negative_name = "greedy_honest"
    else:
        runs = _load_runs(args.input_json)
        X, y = _rows_to_xy_evaluator(runs)
        names = _feature_names_evaluator(vector_dim=(X.shape[1] - 2) // 2)
        positive_name = "zkp_fail"
        negative_name = "zkp_pass"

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
            "target": "DQN policy state vectors" if args.analysis_target in {"dqn_state", "dqn_isolation"} else "Evaluator feature vectors",
            "feature_sources": names,
            "labels": {"positive": positive_name, "negative": negative_name},
        },
        "analysis_target": args.analysis_target,
        "input_json": args.input_json,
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
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Saved adversarial importance report: {args.output_json}")
    print(f"Runs={len(X)}, positive={int(np.sum(y==1))}, negative={int(np.sum(y==0))}, AUC={auc:.4f}")
    print("Top 8 features:")
    for item in ranking[:8]:
        print(f"  {item['feature']}: {item['importance']:.6f}")


if __name__ == "__main__":
    main()
