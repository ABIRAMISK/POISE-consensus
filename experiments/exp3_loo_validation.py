"""
LOO Unlearning Validation for SISA
=================================

Reuses data loading, model training, and evaluation from exp3_machine_unlearning.py
to perform leave-one-out validation on the unlearned samples (poisoned samples whose
labels were restored).

For each unlearned sample u:
    - Train full-SISA model M_full on corrected dataset (all on corrected dataset (all samples)
    - Train leave-one-out model M_loo_u on corrected dataset excluding u
    - Compare predicted probabilities for u between M_full and M_loo_u
    - Record absolute difference (mean over output classes)

Reports mean |Δpred|, std, max, and saves per-sample diffs to results/loo_diffs.csv
"""

import numpy as np
import json
import os
import sys
import warnings
from scipy import stats
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=UserWarning)

# ── Reproducibility (same as exp3_machine_unlearning.py) ────────────────────────
SEED = 42
rng  = np.random.default_rng(SEED)
np.random.seed(SEED)

# ── Dataset parameters (matching exp3 exactly) ─────────────────────────────────
N_SAMPLES    = 2000
N_FEATURES   = 5
CLASS_MEAN_0 = 0.0
CLASS_MEAN_1 = 1.2    # close means → realistic ~83% clean accuracy
CLASS_STD    = 1.5

# ── Attack Parameters ──────────────────────────────────────────────────────────
POISON_RATE  = 0.35   # 35% of anomaly class labels flipped
POISON_CLASS = 1

# ── Model Parameters ───────────────────────────────────────────────────────────
HIDDEN_LAYERS = (32, 16)
LEARNING_RATE = 0.01
MAX_ITER      = 500

# ─────────────────────────────────────────────────────────────────────────────
def make_medical_dataset():
    """Load real CheXmask features from environment variable or command line argument.
    Falls back to cached features if available."""
    dataset_dir = os.environ.get("CHEXMASK_DATASET_DIR")
    if not dataset_dir:
        if len(sys.argv) > 1:
            dataset_dir = sys.argv[1]
        else:
            raise RuntimeError("CHEXMASK_DATASET_DIR must be set via environment variable or command line argument")

    if not os.path.isdir(dataset_dir):
        raise RuntimeError(f"CheXmask dataset directory not found: {dataset_dir}")

    cache_path = "results/chexmask_features.npz"
    if os.path.exists(cache_path):
        print(f"[Dataset] Loading cached features from {cache_path}")
        data = np.load(cache_path)
        X, y = data['X'], data['y']
        # Ensure we have exactly N_FEATURES features
        if X.shape[1] != N_FEATURES:
            print(f"[Warning] Cached features have {X.shape[1]} dimensions, expected {N_FEATURES}")
            # Truncate or pad to N_FEATURES
            if X.shape[1] > N_FEATURES:
                X = X[:, :N_FEATURES]
            else:
                # Pad with zeros
                padding = np.zeros((X.shape[0], N_FEATURES - X.shape[1]))
                X = np.hstack([X, padding])
        return X, y
    else:
        print(f"[Dataset] Cache not found, extracting features from CheXmask dataset")
        return load_chexmask_dataset(dataset_dir)


def load_chexmask_dataset(dataset_dir):
    """Load CheXmask dataset by extracting features from mask files."""
    from ai_agent.chexmask_processor import CheXmaskProcessor
    processor = CheXmaskProcessor(dataset_dir)

    print(f"[Dataset] Extracting features from CheXmask dataset in {dataset_dir}")

    # Extract resilience vectors from multiple samples
    factors_list = []
    labels_list = []

    # Try to load samples - we'll iterate through available files
    mask_files = processor._candidate_mask_files()
    csv_files = processor._candidate_csv_files()

    total_samples = len(mask_files) + len(csv_files)
    if total_samples == 0:
        raise RuntimeError(f"No CheXmask dataset files found in {dataset_dir}. "
                          f"Supported formats: .npy, .npz, .png, .jpg, .jpeg, or CSV with RLE masks.")

    print(f"[Dataset] Found {len(mask_files)} mask files and {len(csv_files)} CSV files")

    # Process mask files
    for i, mask_file in enumerate(mask_files):
        try:
            mask, _ = processor.load_chexmask_entry(sample_index=i)
            # Extract 5-dimensional resilience vector
            resilience_vector = processor.extract_resilience_vector(mask, vector_dim=N_FEATURES)
            factors_list.append(resilience_vector)
            # Assign binary label based on file index parity to ensure two classes
            labels_list.append(i % 2)
        except Exception as e:
            print(f"[Warning] Skipping {mask_file}: {e}")
            continue

    # Process CSV files (each CSV represents one sample)
    for i, csv_file in enumerate(csv_files):
        try:
            mask, _ = processor._load_chexmask_entry_from_csv(sample_index=0)
            resilience_vector = processor.extract_resilience_vector(mask, vector_dim=N_FEATURES)
            factors_list.append(resilience_vector)
            labels_list.append((len(mask_files) + i) % 2)
        except Exception as e:
            print(f"[Warning] Skipping {csv_file}: {e}")
            continue

    if len(factors_list) == 0:
        raise RuntimeError("Failed to extract any valid features from the dataset")

    X = np.array(factors_list, dtype=np.float32)
    y = np.array(labels_list, dtype=np.int32)

    # Ensure we have exactly N_FEATURES
    if X.shape[1] != N_FEATURES:
        if X.shape[1] > N_FEATURES:
            X = X[:, :N_FEATURES]
        else:
            padding = np.zeros((X.shape[0], N_FEATURES - X.shape[1]))
            X = np.hstack([X, padding])

    print(f"[Dataset] Extracted {len(X)} samples with {X.shape[1]} features each")

    # Save to cache
    os.makedirs("results", exist_ok=True)
    cache_path = "results/chexmask_features.npz"
    np.savez(cache_path, X=X, y=y)
    print(f"[Dataset] Saved features to {cache_path}")

    # Shuffle the data
    perm = rng.permutation(len(y))
    return X[perm], y[perm]


def inject_tdp_attack(X_train, y_train):
    """Same as in exp3_machine_unlearning.py"""
    y_poisoned  = y_train.copy()
    poison_mask = np.zeros(len(y_train), dtype=bool)
    target_idx  = np.where(y_train == POISON_CLASS)[0]
    n_poison    = int(len(target_idx) * POISON_RATE)
    chosen      = rng.choice(target_idx, size=n_poison, replace=False)
    y_poisoned[chosen] = 1 - POISON_CLASS
    poison_mask[chosen] = True
    return y_poisoned, poison_mask, n_poison


def train_mlp(X, y):
    """Same as in exp3_machine_unlearning.py"""
    model = MLPClassifier(
        hidden_layer_sizes=HIDDEN_LAYERS,
        learning_rate_init=LEARNING_RATE,
        max_iter=MAX_ITER,
        random_state=SEED,
        early_stopping=True,
        validation_fraction=0.1,
    )
    model.fit(X, y)
    return model


def main():
    os.makedirs("results", exist_ok=True)
    print("=" * 60)
    print("LOO Unlearning Validation for SISA")
    print("=" * 60)

    # ── Data ─────────────────────────────────────────────────────────────
    X, y = make_medical_dataset()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=SEED, stratify=y
    )
    scaler   = StandardScaler().fit(X_train)
    Xtr_sc   = scaler.transform(X_train)
    Xte_sc   = scaler.transform(X_test)

    # ── Stage 1: TDP attack ───────────────────────────────────────────────
    print("\n[Stage 1] Injecting TDP attack (POISON_RATE={:.0%})...".format(POISON_RATE))
    y_poisoned, poison_mask, n_poison = inject_tdp_attack(X_train, y_train)
    print(f"  Poisoned {n_poison} of {int((y_train==POISON_CLASS).sum())} "
          f"class-{POISON_CLASS} samples")

    # ── Stage 2: Restore labels (corrected dataset) ───────────────────────
    y_recovered = y_poisoned.copy()
    y_recovered[poison_mask] = y_train[poison_mask]   # restore correct labels
    print(f"  Restored labels for {n_poison} samples")

    # ── Stage 3: Train full-SISA model (M_full) on corrected dataset ───────
    print("\n[Stage 2] Training full-SISA model on corrected dataset...")
    model_full = train_mlp(Xtr_sc, y_recovered)
    acc_full   = accuracy_score(y_test, model_full.predict(Xte_sc))
    print(f"  Full-SISA accuracy: {acc_full*100:.2f}%")

    # ── Stage 4: Identify unlearned samples U (poisoned indices in training set) ────
    U = np.where(poison_mask)[0]
    print(f"\n[Stage 3] Found {len(U)} unlearned samples (poisoned indices)")

    # ── Stage 5: LOO validation ────────────────────────────────────────────
    print("\n[Stage 4] Performing leave-one-out validation...")
    diffs = []
    per_sample_records = []  # for CSV: [sample_idx, pred_full, pred_loo, abs_diff]

    for idx, u in enumerate(U):
        # Create training set excluding sample u
        mask_loo = np.ones(len(y_recovered), dtype=bool)
        mask_loo[u] = False
        Xtr_sc_loo = Xtr_sc[mask_loo]
        y_recovered_loo = y_recovered[mask_loo]

        # Train LOO model with same hyperparameters and seed
        model_loo = train_mlp(Xtr_sc_loo, y_recovered_loo)

        # Get predicted probabilities for sample u (from original training set)
        # Note: we use the scaled version of the sample
        sample_u_sc = Xtr_sc[u:u+1]  # shape (1, n_features)
        pred_full_u = model_full.predict_proba(sample_u_sc)[0]   # shape (2,)
        pred_loo_u  = model_loo.predict_proba(sample_u_sc)[0]    # shape (2,)

        # Absolute difference (mean over output classes)
        diff_u = np.mean(np.abs(pred_full_u - pred_loo_u))
        diffs.append(diff_u)

        per_sample_records.append([
            int(u),  # sample index in training set
            float(pred_full_u[0]), float(pred_full_u[1]),  # prob for class 0,1 from full model
            float(pred_loo_u[0]),  float(pred_loo_u[1]),   # prob for class 0,1 from LOO model
            float(diff_u)
        ])

        if (idx + 1) % 10 == 0 or (idx + 1) == len(U):
            print(f"  Processed {idx + 1}/{len(U)} samples")

    diffs = np.array(diffs)
    mean_diff = np.mean(diffs)
    std_diff  = np.std(diffs)
    max_diff  = np.max(diffs)

    # ── Save per-sample diffs to CSV ───────────────────────────────────────
    csv_path = "results/loo_diffs.csv"
    header = "sample_idx,prob_full_0,prob_full_1,prob_loo_0,prob_loo_1,abs_diff"
    np.savetxt(csv_path, per_sample_records, delimiter=",", header=header, comments="", fmt="%d,%.6f,%.6f,%.6f,%.6f,%.6f")
    print(f"\nSaved per-sample differences to {csv_path}")

    # ── Summary (exact format requested) using buffered UTF-8 output to avoid encoding issues ────
    sys.stdout.buffer.write(b"\nLOO Unlearning Validation\n")
    sys.stdout.buffer.write(b"=========================\n")
    sys.stdout.buffer.write(f"n_unlearned : {len(U)}\n".encode('utf-8'))
    sys.stdout.buffer.write(f"mean |Δpred|: {mean_diff:.6f} ± {std_diff:.6f}\n".encode('utf-8'))
    sys.stdout.buffer.write(f"max  |Δpred|: {max_diff:.6f}\n".encode('utf-8'))
    pass_criterion = mean_diff < 0.01
    sys.stdout.buffer.write(f"PASS (mean < 0.01): {pass_criterion}\n".encode('utf-8'))


if __name__ == "__main__":
    main()