import argparse
import csv
import json
import os
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

# Allow running this script from any working directory.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ai_agent.chexmask_processor import CheXmaskProcessor


def load_real_dataset(dataset_dir, sample_limit=360):
    processor = CheXmaskProcessor(dataset_dir=dataset_dir)
    csv_files = processor._candidate_csv_files()  # noqa: SLF001 - internal helper reuse
    if not csv_files:
        raise FileNotFoundError("No CSV files found in dataset-dir.")

    rows = []
    with open(csv_files[0], "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
            if len(rows) >= sample_limit:
                break

    dice_vals = []
    clean_rows = []
    for row in rows:
        try:
            d = float(row.get("Dice RCA (Mean)", "nan"))
            if np.isnan(d):
                continue
            clean_rows.append(row)
            dice_vals.append(d)
        except Exception:
            continue

    if len(clean_rows) < 40:
        raise ValueError("Need at least 40 valid rows for shadow-model MIA.")

    threshold = float(np.median(np.asarray(dice_vals, dtype=float)))

    X = []
    y = []
    for row in clean_rows:
        try:
            mask = processor._load_mask_from_csv_row(row)  # noqa: SLF001 - internal helper reuse
            feats = np.asarray(processor.build_witness_inputs(mask), dtype=float)
            feats = np.log1p(np.abs(feats))
            label = 1 if float(row.get("Dice RCA (Mean)")) >= threshold else 0
            X.append(feats)
            y.append(label)
        except Exception:
            continue

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    if len(X) < 40 or len(np.unique(y)) < 2:
        raise ValueError("Insufficient samples or class diversity after feature extraction.")
    return X, y


def train_mlp(X, y, seed):
    model = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        learning_rate_init=0.005,
        max_iter=350,
        random_state=seed,
        early_stopping=True,
        validation_fraction=0.1,
    )
    model.fit(X, y)
    return model


def confidence_scores(model, X):
    probs = model.predict_proba(X)
    return probs.max(axis=1)


def auc_from_member_nonmember(member_scores, nonmember_scores):
    if len(member_scores) < 10 or len(nonmember_scores) < 10:
        return 0.5
    labels = np.concatenate([
        np.ones(len(member_scores), dtype=int),
        np.zeros(len(nonmember_scores), dtype=int),
    ])
    scores = np.concatenate([member_scores, nonmember_scores])
    try:
        return float(roc_auc_score(labels, scores))
    except Exception:
        return 0.5


def bootstrap_ci(values, n_boot=200, seed=42):
    arr = np.asarray(values, dtype=float)
    if len(arr) == 0:
        return [0.0, 0.0]
    rng = np.random.default_rng(seed)
    stats = []
    for _ in range(n_boot):
        sample = rng.choice(arr, size=len(arr), replace=True)
        stats.append(float(np.mean(sample)))
    lo = float(np.percentile(stats, 2.5))
    hi = float(np.percentile(stats, 97.5))
    return [lo, hi]


def run_shadow_mia(X, y, seed, n_shadows=8):
    rng = np.random.default_rng(seed)

    # Split once to define target model data; remaining pool is reused by shadows.
    X_target_train, X_target_test, y_target_train, y_target_test = train_test_split(
        X, y, test_size=0.35, random_state=seed, stratify=y
    )

    scaler = StandardScaler().fit(X_target_train)
    Xt_tr = scaler.transform(X_target_train)
    Xt_te = scaler.transform(X_target_test)

    target_model = train_mlp(Xt_tr, y_target_train, seed)
    target_member_scores = confidence_scores(target_model, Xt_tr)
    target_nonmember_scores = confidence_scores(target_model, Xt_te)
    target_conf_auc = auc_from_member_nonmember(target_member_scores, target_nonmember_scores)

    # Shadow models simulate independent training worlds and expose between-model variance.
    shadow_rows = []
    attack_X = []
    attack_y = []
    per_shadow_auc = []

    for i in range(n_shadows):
        sh_seed = seed * 1000 + i
        split_seed = int(rng.integers(0, 2_000_000_000))
        Xs_tr, Xs_te, ys_tr, ys_te = train_test_split(
            X, y, test_size=0.5, random_state=split_seed, stratify=y
        )

        Xs_tr_s = scaler.transform(Xs_tr)
        Xs_te_s = scaler.transform(Xs_te)

        shadow_model = train_mlp(Xs_tr_s, ys_tr, sh_seed)
        sm = confidence_scores(shadow_model, Xs_tr_s)
        sn = confidence_scores(shadow_model, Xs_te_s)

        shadow_auc = auc_from_member_nonmember(sm, sn)
        per_shadow_auc.append(shadow_auc)

        attack_X.extend(sm.reshape(-1, 1).tolist())
        attack_y.extend([1] * len(sm))
        attack_X.extend(sn.reshape(-1, 1).tolist())
        attack_y.extend([0] * len(sn))

        shadow_rows.append(
            {
                "shadow_id": i,
                "seed": sh_seed,
                "n_member": int(len(sm)),
                "n_nonmember": int(len(sn)),
                "mia_auc": float(shadow_auc),
            }
        )

    attack_model = LogisticRegression(max_iter=1000, random_state=seed)
    attack_model.fit(np.asarray(attack_X, dtype=float), np.asarray(attack_y, dtype=int))

    target_scores = np.concatenate([target_member_scores, target_nonmember_scores]).reshape(-1, 1)
    target_labels = np.concatenate(
        [np.ones(len(target_member_scores), dtype=int), np.zeros(len(target_nonmember_scores), dtype=int)]
    )
    target_attack_probs = attack_model.predict_proba(target_scores)[:, 1]
    target_attack_auc = float(roc_auc_score(target_labels, target_attack_probs))

    return {
        "seed": seed,
        "n_shadows": int(n_shadows),
        "target_confidence_auc": float(target_conf_auc),
        "target_attack_auc": float(target_attack_auc),
        "shadow_auc_mean": float(np.mean(per_shadow_auc)),
        "shadow_auc_std": float(np.std(per_shadow_auc)),
        "shadow_auc_bootstrap_ci95": bootstrap_ci(per_shadow_auc, n_boot=200, seed=seed),
        "per_shadow": shadow_rows,
    }


def aggregate(per_seed):
    target_conf = np.asarray([r["target_confidence_auc"] for r in per_seed], dtype=float)
    target_attack = np.asarray([r["target_attack_auc"] for r in per_seed], dtype=float)
    shadow_mean = np.asarray([r["shadow_auc_mean"] for r in per_seed], dtype=float)
    shadow_std = np.asarray([r["shadow_auc_std"] for r in per_seed], dtype=float)

    return {
        "target_confidence_auc": {
            "mean": float(np.mean(target_conf)),
            "std": float(np.std(target_conf)),
            "min": float(np.min(target_conf)),
            "max": float(np.max(target_conf)),
            "bootstrap_ci95": bootstrap_ci(target_conf, n_boot=200, seed=123),
        },
        "target_attack_auc": {
            "mean": float(np.mean(target_attack)),
            "std": float(np.std(target_attack)),
            "min": float(np.min(target_attack)),
            "max": float(np.max(target_attack)),
            "bootstrap_ci95": bootstrap_ci(target_attack, n_boot=200, seed=321),
        },
        "shadow_auc_mean": {
            "mean": float(np.mean(shadow_mean)),
            "std": float(np.std(shadow_mean)),
            "min": float(np.min(shadow_mean)),
            "max": float(np.max(shadow_mean)),
        },
        "shadow_auc_std": {
            "mean": float(np.mean(shadow_std)),
            "std": float(np.std(shadow_std)),
            "min": float(np.min(shadow_std)),
            "max": float(np.max(shadow_std)),
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Exp6 extension: shadow-model MIA on real CheXmask-derived features.")
    parser.add_argument("--dataset-dir", required=True, help="CheXmask DataSubsets CSV directory.")
    parser.add_argument("--sample-limit", type=int, default=360, help="Max CSV rows to ingest.")
    parser.add_argument("--seeds", type=str, default="42,43,44,45,46", help="Comma-separated seeds.")
    parser.add_argument("--n-shadows", type=int, default=8, help="Number of independently trained shadow models per seed.")
    parser.add_argument(
        "--output-json",
        type=str,
        default="results/exp6_shadow_model_mia_real.json",
        help="Output artifact path.",
    )
    args = parser.parse_args()

    X, y = load_real_dataset(args.dataset_dir, sample_limit=args.sample_limit)
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    per_seed = []
    for seed in seeds:
        print(f"Running shadow-MIA seed {seed} with {args.n_shadows} shadows...")
        per_seed.append(run_shadow_mia(X, y, seed=seed, n_shadows=args.n_shadows))

    summary = aggregate(per_seed)
    out = {
        "experiment": "exp6_shadow_model_mia_real",
        "dataset_dir": args.dataset_dir,
        "n_samples_used": int(len(X)),
        "n_features": int(X.shape[1]),
        "seeds": seeds,
        "n_shadows_per_seed": int(args.n_shadows),
        "per_seed": per_seed,
        "summary": summary,
        "notes": [
            "Shadow models are independently trained per seed to estimate MIA variance.",
            "Reports both target confidence-based AUC and attack-model AUC trained on shadow outputs.",
            "Bootstrap CI uses B=200 resamples.",
        ],
    }

    os.makedirs(os.path.dirname(args.output_json), exist_ok=True)
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Saved: {args.output_json}")
    print(f"Target attack AUC mean: {summary['target_attack_auc']['mean']:.4f}")
    print(f"Target confidence AUC mean: {summary['target_confidence_auc']['mean']:.4f}")


if __name__ == "__main__":
    main()
