import argparse
import json
import os

import matplotlib.pyplot as plt
import numpy as np


def _load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _ci_half_width(ci):
    if not isinstance(ci, list) or len(ci) != 2:
        return None
    return (float(ci[1]) - float(ci[0])) / 2.0


def build_plot(data, output_png):
    per_seed = data.get("per_seed", [])
    summary = data.get("summary", {})
    if not per_seed:
        raise ValueError("Input JSON has no per_seed entries.")

    seeds = [int(row["seed"]) for row in per_seed]
    target_attack = [float(row["target_attack_auc"]) for row in per_seed]
    target_conf = [float(row.get("target_confidence_auc", 0.5)) for row in per_seed]

    shadow_groups = []
    for row in per_seed:
        vals = [float(s["mia_auc"]) for s in row.get("per_shadow", [])]
        shadow_groups.append(vals)

    attack_mean = float(summary.get("target_attack_auc", {}).get("mean", np.mean(target_attack)))
    attack_ci = summary.get("target_attack_auc", {}).get("bootstrap_ci95", None)
    attack_ci_hw = _ci_half_width(attack_ci)

    shadow_std_mean = float(summary.get("shadow_auc_std", {}).get("mean", 0.0))

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=180)

    # Panel A: target-level attack AUC per seed.
    x = np.arange(len(seeds))
    axes[0].plot(x, target_attack, marker="o", linewidth=1.8, color="#0b7285", label="Target attack AUC")
    axes[0].plot(x, target_conf, marker="s", linewidth=1.4, color="#f08c00", label="Target confidence AUC")
    axes[0].axhline(0.5, linestyle="--", linewidth=1.2, color="#6c757d", label="Random (0.5)")
    axes[0].axhline(attack_mean, linestyle=":", linewidth=1.5, color="#0b7285", label="Mean attack AUC")

    if attack_ci_hw is not None:
        axes[0].fill_between(
            x,
            attack_mean - attack_ci_hw,
            attack_mean + attack_ci_hw,
            color="#0b7285",
            alpha=0.12,
            label="Mean attack AUC CI95",
        )

    axes[0].set_title("A) Target MIA AUC Across Seeds")
    axes[0].set_xlabel("Seed")
    axes[0].set_ylabel("AUC")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([str(s) for s in seeds])
    axes[0].set_ylim(0.35, 0.65)
    axes[0].grid(alpha=0.2)
    axes[0].legend(loc="lower right", fontsize=8, frameon=False)

    # Panel B: per-seed distribution of shadow-model AUC values.
    axes[1].boxplot(shadow_groups, tick_labels=[str(s) for s in seeds], widths=0.55, patch_artist=True)
    for patch in axes[1].artists:
        patch.set_facecolor("#74c0fc")
        patch.set_alpha(0.55)
    axes[1].axhline(0.5, linestyle="--", linewidth=1.2, color="#6c757d", label="Random (0.5)")
    axes[1].set_title("B) Shadow-Model AUC Distribution")
    axes[1].set_xlabel("Seed")
    axes[1].set_ylabel("Shadow AUC")
    axes[1].set_ylim(0.35, 0.65)
    axes[1].grid(alpha=0.2)
    axes[1].legend(loc="lower right", fontsize=8, frameon=False)

    subtitle = (
        f"L3 shadow-MIA summary: attack AUC mean={attack_mean:.4f}; "
        f"between-shadow std mean={shadow_std_mean:.4f}"
    )
    fig.suptitle("POISE L3: Shadow-Model Membership Inference (Real Data)", fontsize=12, y=1.03)
    fig.text(0.5, -0.02, subtitle, ha="center", va="top", fontsize=9)

    os.makedirs(os.path.dirname(output_png), exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_png, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Plot reviewer-facing figure from exp6 shadow-model MIA artifact.")
    parser.add_argument(
        "--input-json",
        default="results/exp6_shadow_model_mia_real.json",
        help="Path to shadow-model MIA JSON artifact.",
    )
    parser.add_argument(
        "--output-png",
        default="results/exp6_shadow_model_mia_figure.png",
        help="Output figure path.",
    )
    args = parser.parse_args()

    data = _load(args.input_json)
    build_plot(data, args.output_png)
    print(f"Saved figure: {args.output_png}")


if __name__ == "__main__":
    main()
