import argparse
import json
import os

import numpy as np


def _agg(values):
    arr = np.asarray(values, dtype=float)
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Build explicit same-slice centralized SISA evidence from federated L3 per-seed outputs."
    )
    parser.add_argument(
        "--input-json",
        default="results/exp6_federated_unlearning_real.json",
        help="Federated L3 artifact containing per-seed sisa.acc values.",
    )
    parser.add_argument(
        "--output-json",
        default="results/exp6_centralised_sisa_slice_comparison.json",
        help="Output artifact path.",
    )
    args = parser.parse_args()

    with open(args.input_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    per_seed = data.get("per_seed", [])
    if not per_seed:
        raise ValueError("Input artifact has no per_seed entries.")

    seeds = []
    sisa_acc = []
    for row in per_seed:
        if "sisa" not in row or "acc" not in row["sisa"]:
            continue
        seeds.append(int(row.get("seed", -1)))
        sisa_acc.append(float(row["sisa"]["acc"]))

    if not sisa_acc:
        raise ValueError("No same-slice centralized SISA values found in input artifact.")

    out = {
        "experiment": "exp6_centralised_sisa_slice_comparison",
        "derived_from": args.input_json,
        "slice_context": "same train/test slice used by exp6_federated_unlearning_real per seed",
        "seeds": seeds,
        "summary": {
            "sisa_acc": _agg(sisa_acc),
        },
        "notes": [
            "This artifact exists to make the same-slice centralized SISA comparator explicitly traceable.",
            "Values are read directly from per_seed[*].sisa.acc in the federated L3 artifact.",
        ],
    }

    os.makedirs(os.path.dirname(args.output_json), exist_ok=True)
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Saved: {args.output_json}")
    print(f"Same-slice centralized SISA mean: {out['summary']['sisa_acc']['mean']:.4f}")


if __name__ == "__main__":
    main()