import argparse
import csv
import copy
import json
import os
import sys
import time
import warnings
from collections import defaultdict

import numpy as np
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning

warnings.filterwarnings("ignore", category=ConvergenceWarning)

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ai_agent.chexmask_processor import CheXmaskProcessor


def _mask_geometry_features(mask):
    mask = np.asarray(mask, dtype=np.uint8)
    h, w = mask.shape
    total = float(max(h * w, 1))

    occupancy = float(mask.sum()) / total
    row_profile = mask.mean(axis=1)
    col_profile = mask.mean(axis=0)
    anisotropy = abs(float(row_profile.std()) - float(col_profile.std()))
    vert_edges = float(np.abs(np.diff(mask, axis=0)).sum())
    hor_edges = float(np.abs(np.diff(mask, axis=1)).sum())
    edge_density = (vert_edges + hor_edges) / total

    half = w // 2
    if half > 0:
        asymmetry = abs(float(mask[:, :half].mean()) - float(mask[:, w - half:].mean()))
    else:
        asymmetry = 0.0

    coords = np.argwhere(mask > 0)
    if len(coords) > 0:
        ymin, xmin = coords.min(axis=0)
        ymax, xmax = coords.max(axis=0)
        bbox_area = float(max((ymax - ymin + 1) * (xmax - xmin + 1), 1))
        bbox_fill = float(mask.sum()) / bbox_area
    else:
        bbox_fill = 0.0

    return np.array([occupancy, anisotropy, edge_density, asymmetry, bbox_fill], dtype=float)


def _build_real_features(processor, row):
    mask = processor._load_mask_from_csv_row(row)  # noqa: SLF001 - internal helper reuse
    witness_feats = np.log1p(np.abs(np.asarray(processor.build_witness_inputs(mask), dtype=float)))
    geom_feats = _mask_geometry_features(mask)
    resilience_feats = np.asarray(processor.extract_resilience_vector(mask, vector_dim=5), dtype=float)
    return np.concatenate([witness_feats, geom_feats, resilience_feats])


def load_real_dataset(dataset_dir, sample_limit=300):
    processor = CheXmaskProcessor(dataset_dir=dataset_dir)
    candidate_csv_files = processor._candidate_csv_files()  # noqa: SLF001 - internal helper reuse
    csv_files = []
    for path in candidate_csv_files:
        with open(path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            first_row = next(reader, None)
        if first_row and "Dice RCA (Mean)" in first_row:
            csv_files.append(path)
    if not csv_files:
        raise FileNotFoundError("No CSV files with Dice RCA (Mean) found in dataset-dir.")

    rows = []
    for selected_csv in csv_files:
        with open(selected_csv, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                row["__source_csv"] = os.path.basename(selected_csv)
                rows.append(row)
                if len(rows) >= sample_limit:
                    break
        if len(rows) >= sample_limit:
            break

    if len(rows) < 40:
        raise ValueError("Need at least 40 rows for train/test and federated unlearning.")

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
        raise ValueError("Not enough valid rows with Dice RCA (Mean).")

    threshold = float(np.median(np.asarray(dice_vals, dtype=float)))

    X = []
    y = []
    clients = []
    sources = []
    for row in clean_rows:
        try:
            feats = _build_real_features(processor, row)
            label = 1 if float(row.get("Dice RCA (Mean)")) >= threshold else 0
            X.append(feats)
            y.append(label)
            client_id = str(row.get("__source_csv", "unknown"))
            clients.append(client_id)
            sources.append(f"{client_id}::{row.get('Path', 'unknown')}")
        except Exception:
            continue

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    clients = np.asarray(clients, dtype=object)
    if len(X) < 40 or len(np.unique(y)) < 2:
        raise ValueError("Real dataset extraction produced insufficient balanced samples.")
    return X, y, clients, sources


def _make_mlp(seed):
    return MLPClassifier(
        hidden_layer_sizes=(64, 32),
        learning_rate_init=0.005,
        max_iter=1,
        random_state=seed,
        warm_start=False,
        early_stopping=False,
        solver="adam",
    )


def _seed_model(model, X, y):
    classes = np.array([0, 1], dtype=int)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    if len(pos_idx) > 0 and len(neg_idx) > 0:
        seed_idx = np.array([neg_idx[0], pos_idx[0]], dtype=int)
        seed_y = np.array([0, 1], dtype=int)
        seed_X = X[seed_idx]
    else:
        seed_X = np.repeat(X[:1], 2, axis=0)
        seed_y = np.array([0, 1], dtype=int)
    model.partial_fit(seed_X, seed_y, classes=classes)


def _client_partitions(X, y, clients, n_subclients_per_source=2):
    partitions = {}
    grouped_indices = defaultdict(list)
    for idx, client_id in enumerate(clients.tolist()):
        grouped_indices[client_id].append(idx)

    for source_id in sorted(grouped_indices):
        indices = np.asarray(grouped_indices[source_id], dtype=int)
        if len(indices) == 0:
            continue
        order = np.argsort(indices)
        indices = indices[order]
        split_indices = np.array_split(indices, max(1, n_subclients_per_source))
        for sub_idx, shard_indices in enumerate(split_indices):
            if len(shard_indices) == 0:
                continue
            shard = f"{source_id}::sub{sub_idx}"
            partitions[shard] = (X[shard_indices], y[shard_indices])
    return partitions


def _clone_with_weights(model):
    return copy.deepcopy(model)


def _train_local_model(global_model, X_client, y_client, local_epochs):
    local_model = _clone_with_weights(global_model)
    for _ in range(local_epochs):
        local_model.partial_fit(X_client, y_client)
    return local_model


def _average_models(local_models, weights):
    total = float(sum(weights))
    template = _clone_with_weights(local_models[0])
    averaged_coefs = []
    averaged_intercepts = []
    for layer_idx in range(len(template.coefs_)):
        coef = sum(weight * model.coefs_[layer_idx] for model, weight in zip(local_models, weights)) / total
        intercept = sum(weight * model.intercepts_[layer_idx] for model, weight in zip(local_models, weights)) / total
        averaged_coefs.append(coef)
        averaged_intercepts.append(intercept)
    template.coefs_ = averaged_coefs
    template.intercepts_ = averaged_intercepts
    return template


def train_federated_model(client_partitions, seed, rounds=8, local_epochs=4):
    rng = np.random.default_rng(seed)
    all_X = np.vstack([part[0] for part in client_partitions.values()])
    all_y = np.concatenate([part[1] for part in client_partitions.values()])
    model = _make_mlp(seed)
    _seed_model(model, all_X, all_y)

    trace = []
    for round_idx in range(1, rounds + 1):
        local_models = []
        local_weights = []
        client_updates = []
        for client_id in sorted(client_partitions):
            X_client, y_client = client_partitions[client_id]
            if len(X_client) == 0:
                continue
            local_model = _train_local_model(model, X_client, y_client, local_epochs)
            local_models.append(local_model)
            local_weights.append(len(X_client))
            client_updates.append(
                {
                    "client_id": client_id,
                    "n_samples": int(len(X_client)),
                    "local_acc": float(accuracy_score(y_client, local_model.predict(X_client))),
                    "update_norm": float(
                        sum(np.linalg.norm(local_model.coefs_[i] - model.coefs_[i]) for i in range(len(model.coefs_)))
                    ),
                }
            )
        model = _average_models(local_models, local_weights)
        trace.append(
            {
                "round": round_idx,
                "selected_clients": [entry["client_id"] for entry in client_updates],
                "client_updates": client_updates,
                "round_seed": int(rng.integers(0, 2**31 - 1)),
            }
        )
    return model, trace


def federated_replay_unlearn(client_partitions, forget_client, seed, rounds=8, local_epochs=4):
    retained = {cid: part for cid, part in client_partitions.items() if cid != forget_client}
    if not retained:
        raise ValueError("Cannot unlearn the only client in the federated partition.")
    start = time.time()
    model, trace = train_federated_model(retained, seed, rounds=rounds, local_epochs=local_epochs)
    elapsed = time.time() - start
    return model, trace, elapsed


def train_central_mlp(X, y, seed):
    model = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        learning_rate_init=0.005,
        max_iter=400,
        random_state=seed,
        early_stopping=True,
        validation_fraction=0.1,
    )
    model.fit(X, y)
    return model


def inject_poison(y_train, poison_rate, poison_class, rng):
    y_poisoned = y_train.copy()
    idx = np.where(y_train == poison_class)[0]
    n = int(len(idx) * poison_rate)
    if n <= 0:
        return y_poisoned, np.zeros_like(y_train, dtype=bool), 0
    chosen = rng.choice(idx, size=n, replace=False)
    mask = np.zeros_like(y_train, dtype=bool)
    mask[chosen] = True
    y_poisoned[chosen] = 1 - poison_class
    return y_poisoned, mask, n


def mia_auc(model, X_member, X_nonmember):
    n_m = min(200, len(X_member))
    n_nm = min(200, len(X_nonmember))
    if n_m < 10 or n_nm < 10:
        return 0.5
    p_m = model.predict_proba(X_member[:n_m]).max(axis=1)
    p_nm = model.predict_proba(X_nonmember[:n_nm]).max(axis=1)
    scores = np.concatenate([p_m, p_nm])
    labels = np.array([1] * n_m + [0] * n_nm)
    try:
        return float(roc_auc_score(labels, scores))
    except Exception:
        return 0.5


def gradient_ascent_unlearn(model_poisoned, X_poison, y_poison_true, seed):
    model_ga = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        learning_rate_init=0.03,
        max_iter=1,
        random_state=seed,
        warm_start=False,
        early_stopping=False,
        solver="sgd",
    )
    seed_x = np.repeat(X_poison[:1], 2, axis=0)
    seed_y = np.array([0, 1])
    model_ga.partial_fit(seed_x, seed_y, classes=np.array([0, 1]))
    model_ga.coefs_ = [c.copy() for c in model_poisoned.coefs_]
    model_ga.intercepts_ = [b.copy() for b in model_poisoned.intercepts_]

    y_flip = 1 - y_poison_true
    for _ in range(40):
        if np.unique(y_flip).size == 1:
            opposite = 1 - int(y_flip[0])
            X_step = np.vstack([X_poison, X_poison[:1]])
            y_step = np.concatenate([y_flip, np.array([opposite])])
        else:
            X_step = X_poison
            y_step = y_flip
        model_ga.partial_fit(X_step, y_step)
    return model_ga


def fisher_forget_unlearn(model_poisoned, X_poison, X_train, y_train, seed):
    rng = np.random.default_rng(seed)
    model_ff = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        learning_rate_init=0.001,
        max_iter=1,
        random_state=seed,
        warm_start=True,
        early_stopping=False,
    )
    model_ff.fit(X_train, y_train)
    model_ff.coefs_ = [c.copy() for c in model_poisoned.coefs_]
    model_ff.intercepts_ = [b.copy() for b in model_poisoned.intercepts_]

    total_params = sum(c.size for c in model_ff.coefs_)
    for i in range(len(model_ff.coefs_)):
        noise_scale = 0.1 / np.sqrt(total_params)
        model_ff.coefs_[i] += rng.normal(0, noise_scale, model_ff.coefs_[i].shape)

    if len(X_train) > len(X_poison):
        clean_mask = np.ones(len(X_train), dtype=bool)
        clean_mask[: len(X_poison)] = False
        model_ff.fit(X_train[clean_mask], y_train[clean_mask])

    return model_ff


def run_one_seed(X, y, client_ids, seed, poison_rate=0.35):
    rng = np.random.default_rng(seed)
    X_train, X_test, y_train, y_test, clients_train, clients_test = train_test_split(
        X, y, client_ids, test_size=0.25, random_state=seed, stratify=y
    )
    scaler = StandardScaler().fit(X_train)
    Xtr = scaler.transform(X_train)
    Xte = scaler.transform(X_test)

    client_partitions = _client_partitions(Xtr, y_train, clients_train, n_subclients_per_source=3)
    eligible_clients = [cid for cid, (Xc, _) in client_partitions.items() if len(Xc) >= 4]
    if not eligible_clients:
        raise ValueError("Need at least one client shard with 4+ samples.")
    forget_client = rng.choice(eligible_clients)

    clean_fed_model, clean_trace = train_federated_model(client_partitions, seed=seed)
    acc_clean = accuracy_score(y_test, clean_fed_model.predict(Xte))

    poisoned_partitions = {}
    poisoned_mask = None
    n_poison = 0
    for client_id, (X_client, y_client) in client_partitions.items():
        if client_id == forget_client:
            y_poisoned, poisoned_mask, n_poison = inject_poison(y_client, poison_rate, 1, rng)
            poisoned_partitions[client_id] = (X_client, y_poisoned)
        else:
            poisoned_partitions[client_id] = (X_client, y_client)

    poisoned_fed_model, poisoned_trace = train_federated_model(poisoned_partitions, seed=seed)
    acc_poisoned = accuracy_score(y_test, poisoned_fed_model.predict(Xte))

    X_forget = client_partitions[forget_client][0]
    y_forget_true = client_partitions[forget_client][1]
    if poisoned_mask is None:
        poisoned_mask = np.zeros(len(y_forget_true), dtype=bool)
    X_poison = X_forget[poisoned_mask]
    y_poison_true = y_forget_true[poisoned_mask]
    if len(X_poison) == 0:
        X_poison = X_forget[: min(8, len(X_forget))]
        y_poison_true = y_forget_true[: len(X_poison)]

    fed_replay_model, fed_replay_trace, fed_replay_time = federated_replay_unlearn(
        poisoned_partitions,
        forget_client,
        seed=seed,
    )
    fed_replay_acc = accuracy_score(y_test, fed_replay_model.predict(Xte))

    clean_pooled_X = np.vstack([Xc for Xc, _ in client_partitions.values()])
    clean_pooled_y = np.concatenate([yc for _, yc in client_partitions.values()])
    sisa_start = time.time()
    model_sisa = train_central_mlp(clean_pooled_X, clean_pooled_y, seed)
    t_sisa = time.time() - sisa_start
    acc_sisa = accuracy_score(y_test, model_sisa.predict(Xte))

    model_ga = gradient_ascent_unlearn(poisoned_fed_model, X_poison, y_poison_true, seed)
    model_ff = fisher_forget_unlearn(poisoned_fed_model, X_poison, Xtr, y_train, seed)

    out = {
        "seed": seed,
        "forget_client": forget_client,
        "n_clients": int(len(client_partitions)),
        "n_poison": int(n_poison),
        "clean_acc": float(acc_clean),
        "poisoned_acc": float(acc_poisoned),
        "fed_replay_acc": float(fed_replay_acc),
        "fed_replay_time_s": float(fed_replay_time),
        "fed_replay_trace_len": int(len(fed_replay_trace)),
        "sisa": {
            "acc": float(acc_sisa),
            "mia": float(mia_auc(model_sisa, Xtr, Xte)),
            "time_s": float(t_sisa),
        },
        "gradient_ascent": {
            "acc": float(accuracy_score(y_test, model_ga.predict(Xte))),
            "mia": float(mia_auc(model_ga, X_poison, Xte)),
        },
        "fisher_forgetting": {
            "acc": float(accuracy_score(y_test, model_ff.predict(Xte))),
            "mia": float(mia_auc(model_ff, X_poison, Xte)),
        },
        "trace": {
            "clean_rounds": len(clean_trace),
            "poisoned_rounds": len(poisoned_trace),
        },
    }
    return out


def _agg(values):
    arr = np.asarray(values, dtype=float)
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
    }


def aggregate_results(per_seed):
    return {
        "clean_acc": _agg([r["clean_acc"] for r in per_seed]),
        "poisoned_acc": _agg([r["poisoned_acc"] for r in per_seed]),
        "fed_replay_acc": _agg([r["fed_replay_acc"] for r in per_seed]),
        "fed_replay_time_s": _agg([r["fed_replay_time_s"] for r in per_seed]),
        "sisa_acc": _agg([r["sisa"]["acc"] for r in per_seed]),
        "sisa_mia": _agg([r["sisa"]["mia"] for r in per_seed]),
        "sisa_time_s": _agg([r["sisa"]["time_s"] for r in per_seed]),
        "ga_acc": _agg([r["gradient_ascent"]["acc"] for r in per_seed]),
        "ga_mia": _agg([r["gradient_ascent"]["mia"] for r in per_seed]),
        "ff_acc": _agg([r["fisher_forgetting"]["acc"] for r in per_seed]),
        "ff_mia": _agg([r["fisher_forgetting"]["mia"] for r in per_seed]),
    }


def main():
    parser = argparse.ArgumentParser(description="Exp6 federated unlearning comparison on real CheXmask features.")
    parser.add_argument("--dataset-dir", required=True, help="CheXmask DataSubsets CSV directory.")
    parser.add_argument("--sample-limit", type=int, default=350, help="Max CSV rows to ingest.")
    parser.add_argument("--seeds", type=str, default="42,43,44,45,46", help="Comma-separated seeds.")
    parser.add_argument("--output-json", type=str, default="results/exp6_federated_unlearning_real.json", help="Output file.")
    args = parser.parse_args()

    X, y, client_ids, _ = load_real_dataset(args.dataset_dir, sample_limit=args.sample_limit)
    seed_list = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    per_seed = []
    for seed in seed_list:
        print(f"Running seed {seed}...")
        per_seed.append(run_one_seed(X, y, client_ids, seed=seed))

    summary = aggregate_results(per_seed)
    out = {
        "experiment": "exp6_federated_unlearning_real",
        "dataset_dir": args.dataset_dir,
        "n_samples_used": int(len(X)),
        "n_features": int(X.shape[1]),
        "n_clients": int(len(set(client_ids.tolist()))),
        "seeds": seed_list,
        "per_seed": per_seed,
        "summary": summary,
        "notes": [
            "Real CheXmask-derived masks loaded from Dice-labeled CSV RLE files across DataSubsets.",
            "Feature vector uses 33 dimensions: witness-style statistics plus geometry and resilience descriptors.",
            "Client shards are formed from source CSVs, giving a true federated partition rather than a pooled retrain benchmark.",
            "Fed replay is exact client removal in the federated partition; SISA remains the centralized baseline comparator.",
        ],
    }

    os.makedirs(os.path.dirname(args.output_json), exist_ok=True)
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Saved: {args.output_json}")
    print("Summary:")
    print(f"  Clean acc mean: {summary['clean_acc']['mean']:.4f}")
    print(f"  Poisoned acc mean: {summary['poisoned_acc']['mean']:.4f}")
    print(f"  Fed replay acc mean: {summary['fed_replay_acc']['mean']:.4f}")
    print(f"  SISA acc mean: {summary['sisa_acc']['mean']:.4f}")
    print(f"  GA acc mean: {summary['ga_acc']['mean']:.4f}")
    print(f"  FF acc mean: {summary['ff_acc']['mean']:.4f}")


if __name__ == "__main__":
    main()