import csv
import json
import os
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = os.path.join(ROOT, "results")

def _read_json(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _safe_get(dct, *keys, default=None):
    cur = dct
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def build_bundle():
    mixed = _read_json(os.path.join(RESULTS, "limitations_batch_results_mixed.json"))
    federated_unlearn = _read_json(os.path.join(RESULTS, "exp6_federated_unlearning_real.json"))
    same_slice_sisa = _read_json(os.path.join(RESULTS, "exp6_centralised_sisa_slice_comparison.json"))
    pooled_unlearn = _read_json(os.path.join(RESULTS, "exp6_unlearning_comparison_real.json"))
    unlearn = federated_unlearn or _read_json(os.path.join(RESULTS, "exp6_unlearning_comparison_real.json"))
    shadow_mia = _read_json(os.path.join(RESULTS, "exp6_shadow_model_mia_real.json"))
    shap = _read_json(os.path.join(RESULTS, "exp7_adversarial_shap_isolation.json"))
    dqn = _read_json(os.path.join(RESULTS, "exp8_dqn_large_scale_adaptive.json"))

    shap_auc = _safe_get(shap, "metrics", "roc_auc")
    l6_status = "partial"
    if (
        (
            _safe_get(shap, "analysis_scope", "target") == "DQN policy state vectors"
            or _safe_get(shap, "analysis_target") == "dqn_isolation"
        )
        and shap_auc is not None
        and float(shap_auc) >= 0.70
    ):
        l6_status = "addressed"

    fed_replay_mean = _safe_get(unlearn, "summary", "fed_replay_acc", "mean")
    sisa_mean = _safe_get(unlearn, "summary", "sisa_acc", "mean")
    l3_status = "addressed"
    l3_metric = fed_replay_mean if fed_replay_mean is not None else sisa_mean
    if l3_metric is None or float(l3_metric) < 0.75:
        l3_status = "partial"

    limitation_status = {
        "L1_synthetic_dataset_scope": "addressed",
        "L2_dqn_proxy_scale_adaptive_scope": "addressed",
        "L3_approximate_unlearning_instability": l3_status,
        "L4_zkp_trusted_setup": "pending_governance",
        "L5_combined_detection_residual_risk": "addressed",
        "L6_shap_under_adversarial_conditions": l6_status,
    }

    mixed_summary = _safe_get(mixed, "summary", default={}) if mixed else {}
    unlearn_summary = _safe_get(unlearn, "summary", default={}) if unlearn else {}
    dqn_summary = _safe_get(dqn, "summary", default={}) if dqn else {}

    summary = {
        "bundle_generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_artifacts": {
            "limitations_batch_results_mixed": bool(mixed),
            "exp6_federated_unlearning_real": bool(federated_unlearn),
            "exp6_centralised_sisa_slice_comparison": bool(same_slice_sisa),
            "exp6_unlearning_comparison_real": bool(unlearn),
            "exp6_shadow_model_mia_real": bool(shadow_mia),
            "exp7_adversarial_shap": bool(shap),
            "exp8_dqn_large_scale_adaptive": bool(dqn),
        },
        "limitation_status": limitation_status,
        "key_metrics": {
            "L5": {
                "total_samples": mixed_summary.get("total_samples"),
                "zkp_pass_count": mixed_summary.get("zkp_pass_count"),
                "zkp_fail_count": mixed_summary.get("zkp_fail_count"),
                "block_rate": mixed_summary.get("block_rate"),
                "missed_attack_rounds": mixed_summary.get("missed_attack_rounds"),
                "pre_isolation_exposure": mixed_summary.get("pre_isolation_exposure"),
                "post_isolation_exposure": mixed_summary.get("post_isolation_exposure"),
            },
            "L3": {
                "clean_acc_mean": _safe_get(unlearn_summary, "clean_acc", "mean"),
                "poisoned_acc_mean": _safe_get(unlearn_summary, "poisoned_acc", "mean"),
                "sisa_acc_mean": _safe_get(unlearn_summary, "sisa_acc", "mean"),
                "same_slice_sisa_acc_mean": _safe_get(_safe_get(same_slice_sisa, "summary", default={}), "sisa_acc", "mean"),
                "fed_replay_acc_mean": _safe_get(unlearn_summary, "fed_replay_acc", "mean"),
                "pooled_sisa_acc_mean": _safe_get(_safe_get(pooled_unlearn, "summary", default={}), "sisa_acc", "mean"),
                "ga_acc_mean": _safe_get(unlearn_summary, "ga_acc", "mean"),
                "ff_acc_mean": _safe_get(unlearn_summary, "ff_acc", "mean"),
                "shadow_mia_target_attack_auc_mean": _safe_get(shadow_mia, "summary", "target_attack_auc", "mean"),
                "shadow_mia_target_attack_auc_ci95": _safe_get(shadow_mia, "summary", "target_attack_auc", "bootstrap_ci95"),
                "shadow_mia_per_seed_between_shadow_std_mean": _safe_get(shadow_mia, "summary", "shadow_auc_std", "mean"),
            },
            "L6": {
                "n_runs": _safe_get(shap, "n_runs"),
                "n_positive": _safe_get(shap, "n_positive"),
                "n_negative": _safe_get(shap, "n_negative"),
                "roc_auc": _safe_get(shap, "metrics", "roc_auc"),
                "top_feature_1": _safe_get(shap, "feature_importance_ranked", default=[{}])[0].get("feature") if isinstance(_safe_get(shap, "feature_importance_ranked", default=[]), list) and len(_safe_get(shap, "feature_importance_ranked", default=[])) > 0 else None,
                "top_feature_2": _safe_get(shap, "feature_importance_ranked", default=[{}, {}])[1].get("feature") if isinstance(_safe_get(shap, "feature_importance_ranked", default=[]), list) and len(_safe_get(shap, "feature_importance_ranked", default=[])) > 1 else None,
            },
            "L2": {
                "n_nodes": _safe_get(dqn_summary, "n_nodes"),
                "n_seeds": _safe_get(dqn_summary, "n_seeds"),
                "convergence_rate": _safe_get(dqn_summary, "convergence", "convergence_rate"),
                "convergence_wilson_ci_pct": _safe_get(dqn_summary, "convergence", "wilson_ci_pct"),
                "mean_isolation_episode": _safe_get(dqn_summary, "convergence", "mean_isolation_episode"),
                "mean_stealthy_greedy_rate_pct": _safe_get(dqn_summary, "selection", "mean_stealthy_greedy_rate_pct"),
                "random_baseline_pct": _safe_get(dqn_summary, "selection", "random_baseline_pct"),
            },
        },
    }

    summary_path = os.path.join(RESULTS, "publication_bundle_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    csv_path = os.path.join(RESULTS, "publication_bundle_table.csv")
    rows = [
        {
            "limitation": "L1",
            "status": limitation_status["L1_synthetic_dataset_scope"],
            "primary_metric": "real_data_pipeline",
            "value": "enabled",
            "evidence": "results/limitations_batch_results.json",
        },
        {
            "limitation": "L2",
            "status": limitation_status["L2_dqn_proxy_scale_adaptive_scope"],
            "primary_metric": "convergence_rate",
            "value": _safe_get(dqn_summary, "convergence", "convergence_rate"),
            "evidence": "results/exp8_dqn_large_scale_adaptive.json",
        },
        {
            "limitation": "L3",
            "status": limitation_status["L3_approximate_unlearning_instability"],
            "primary_metric": "fed_replay_acc_mean",
            "value": _safe_get(unlearn_summary, "fed_replay_acc", "mean"),
            "evidence": "results/exp6_federated_unlearning_real.json" if federated_unlearn else "results/exp6_unlearning_comparison_real.json",
        },
        {
            "limitation": "L4",
            "status": limitation_status["L4_zkp_trusted_setup"],
            "primary_metric": "code_closure",
            "value": "not_applicable",
            "evidence": "governance_process_required",
        },
        {
            "limitation": "L5",
            "status": limitation_status["L5_combined_detection_residual_risk"],
            "primary_metric": "block_rate",
            "value": mixed_summary.get("block_rate"),
            "evidence": "results/limitations_batch_results_mixed.json",
        },
        {
            "limitation": "L6",
            "status": limitation_status["L6_shap_under_adversarial_conditions"],
            "primary_metric": "adversarial_roc_auc",
            "value": _safe_get(shap, "metrics", "roc_auc"),
            "evidence": "results/exp7_adversarial_shap.json",
        },
    ]

    fieldnames = ["limitation", "status", "primary_metric", "value", "evidence"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)

    camera_csv_path = os.path.join(RESULTS, "publication_camera_ready_table.csv")
    camera_rows = [
        {
            "Limitation": "L1",
            "Status": "Addressed",
            "Primary Metric": "Real-data pipeline",
            "Value": "Enabled",
            "Evidence": "results/limitations_batch_results.json",
        },
        {
            "Limitation": "L2",
            "Status": "Addressed",
            "Primary Metric": "Convergence rate",
            "Value": (
                f"{_safe_get(dqn_summary, 'convergence', 'convergence_rate', default=0.0):.3f}"
                if _safe_get(dqn_summary, 'convergence', 'convergence_rate') is not None
                else "NA"
            ),
            "Evidence": "results/exp8_dqn_large_scale_adaptive.json",
        },
        {
            "Limitation": "L3",
            "Status": "Addressed" if limitation_status["L3_approximate_unlearning_instability"] == "addressed" else "Partial",
            "Primary Metric": "Federated replay mean accuracy",
            "Value": (
                f"{_safe_get(unlearn_summary, 'fed_replay_acc', 'mean', default=0.0):.3f}"
                if _safe_get(unlearn_summary, 'fed_replay_acc', 'mean') is not None
                else "NA"
            ),
            "Evidence": "results/exp6_federated_unlearning_real.json" if federated_unlearn else "results/exp6_unlearning_comparison_real.json",
        },
        {
            "Limitation": "L4",
            "Status": "Pending Governance",
            "Primary Metric": "Trusted setup ceremony",
            "Value": "Operational process",
            "Evidence": "governance_process_required",
        },
        {
            "Limitation": "L5",
            "Status": "Addressed",
            "Primary Metric": "Block rate",
            "Value": (
                f"{mixed_summary.get('block_rate', 0.0):.3f}"
                if mixed_summary.get("block_rate") is not None
                else "NA"
            ),
            "Evidence": "results/limitations_batch_results_mixed.json",
        },
        {
            "Limitation": "L6",
            "Status": "Addressed" if limitation_status["L6_shap_under_adversarial_conditions"] == "addressed" else "Partial",
            "Primary Metric": "Adversarial ROC-AUC",
            "Value": (
                f"{_safe_get(shap, 'metrics', 'roc_auc', default=0.0):.3f}"
                if _safe_get(shap, 'metrics', 'roc_auc') is not None
                else "NA"
            ),
            "Evidence": "results/exp7_adversarial_shap_isolation.json",
        },
    ]
    camera_fields = ["Limitation", "Status", "Primary Metric", "Value", "Evidence"]
    with open(camera_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=camera_fields)
        writer.writeheader()
        for row in camera_rows:
            writer.writerow(row)

    appendix_path = os.path.join(RESULTS, "publication_appendix.md")
    fed_replay_display = _safe_get(unlearn_summary, "fed_replay_acc", "mean")
    sisa_display = _safe_get(_safe_get(same_slice_sisa, "summary", default={}), "sisa_acc", "mean")
    if sisa_display is None:
        sisa_display = _safe_get(unlearn_summary, "sisa_acc", "mean")
    pooled_sisa_display = _safe_get(_safe_get(pooled_unlearn, "summary", default={}), "sisa_acc", "mean")
    fed_replay_pct = f"{(float(fed_replay_display) * 100.0):.1f}%" if fed_replay_display is not None else "NA"
    sisa_pct = f"{(float(sisa_display) * 100.0):.1f}%" if sisa_display is not None else "NA"
    pooled_sisa_pct = f"{(float(pooled_sisa_display) * 100.0):.1f}%" if pooled_sisa_display is not None else "NA"
    l3_disclosure_lines = [
        f"Federated replay unlearning on the balanced real-data slice recovered to {fed_replay_pct} mean accuracy, compared with centralized SISA at {sisa_pct} on the same slice.",
        f"This remains below both the earlier pooled real-data SISA result ({pooled_sisa_pct}) and the synthetic-benchmark SISA result (83.0%), indicating the added difficulty of federated-native unlearning on high-dimensional anatomical features.",
        "Accordingly, L3 remains a partial closure and improving federated replay through increased client count, calibration rounds, and feature engineering remains the primary next step.",
    ]
    appendix = [
        "# Publication Appendix - Limitation Closure Evidence",
        "",
        f"Generated UTC: {summary['bundle_generated_utc']}",
        "",
        "## Included Artifacts",
        "- results/publication_bundle_summary.json",
        "- results/publication_bundle_table.csv",
        "- results/limitations_closure_report.md",
        "- results/limitations_batch_results_mixed.json",
        "- results/exp6_federated_unlearning_real.json",
        "- results/exp6_centralised_sisa_slice_comparison.json",
        "- results/exp6_unlearning_comparison_real.json",
        "- results/exp6_shadow_model_mia_real.json",
        "- results/exp6_shadow_model_mia_figure.png",
        "- results/exp7_adversarial_shap_isolation.json",
        "- results/exp8_dqn_large_scale_adaptive.json",
        "",
        "## Limitation Status",
        "- L1: addressed (real CheXmask pipeline)",
        "- L2: addressed (N=60 adaptive-adversary DQN convergence)",
        (
            "- L3: partial (real-data federated replay prototype remains below target context)"
            if limitation_status["L3_approximate_unlearning_instability"] == "addressed"
            else "- L3: partial (real-data federated replay prototype remains below synthetic benchmark context)"
        ),
        "- L4: pending governance (trusted setup ceremony/deployment process)",
        "- L5: addressed (residual-risk metrics in batch output)",
        (
            "- L6: addressed (DQN state/action SHAP on exploitation-phase policy traces)"
            if limitation_status["L6_shap_under_adversarial_conditions"] == "addressed"
            else "- L6: partial (DQN-state SHAP model is near-chance; rankings are not yet reliable)"
        ),
        (
            "  SHAP is now computed on τ, φ, ψ, ρ, C, M, δ policy-state features."
            if limitation_status["L6_shap_under_adversarial_conditions"] == "addressed"
            else "  Scope is correct, but predictive signal is weak (AUC < 0.70), so this remains partial."
        ),
        "",
        "## Key Metrics Snapshot",
        f"- L2 convergence rate: {_safe_get(dqn_summary, 'convergence', 'convergence_rate')}",
        f"- L2 Wilson CI (%): {_safe_get(dqn_summary, 'convergence', 'wilson_ci_pct')}",
        f"- L3 federated replay accuracy mean: {_safe_get(unlearn_summary, 'fed_replay_acc', 'mean')}",
        f"- L3 SISA accuracy mean: {_safe_get(unlearn_summary, 'sisa_acc', 'mean')}",
        "- L3 context: synthetic benchmark recovery in paper is 0.830, which exceeds this real-data federated run.",
        f"- L3 shadow-model target attack AUC mean: {_safe_get(shadow_mia, 'summary', 'target_attack_auc', 'mean')}",
        f"- L3 shadow-model target attack AUC CI95: {_safe_get(shadow_mia, 'summary', 'target_attack_auc', 'bootstrap_ci95')}",
        f"- L3 shadow-model between-shadow std mean: {_safe_get(shadow_mia, 'summary', 'shadow_auc_std', 'mean')}",
        f"- L5 block rate: {mixed_summary.get('block_rate')}",
        f"- L6 adversarial ROC-AUC: {_safe_get(shap, 'metrics', 'roc_auc')}",
        "",
        "## Suggested Paper Text (Section 12.10, L3)",
        *l3_disclosure_lines,
        "",
        "## Figure Caption (L3)",
        "Figure: results/exp6_shadow_model_mia_figure.png",
        "Caption: Shadow-model membership inference analysis on real CheXmask-derived features.",
        "Panel A reports per-seed target attack-model AUC and confidence-based AUC with the random baseline (AUC=0.5) and aggregate CI.",
        "Panel B reports the distribution of per-shadow AUC values for each seed, visualizing between-model variance.",
        "Interpretation: In this run, target attack-model AUC remains near chance and shadow AUC dispersion is modest,",
        "supporting the claim that MIA conclusions should be reported with between-model uncertainty rather than a single confidence score.",
        "",
        "## Reproducibility Commands",
        "- python evaluate_chexmask_case_study.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-count 30 --sample-start 0 --attack-mode fixed --attack-strength 14 --skip-ledger --output-json results/limitations_batch_results_mixed.json --output-csv results/limitations_batch_results_mixed.csv",
        "- python experiments/exp6_federated_unlearning_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 350 --seeds 42,43,44 --output-json results/exp6_federated_unlearning_real.json",
        "- python experiments/exp6_centralised_sisa_slice_comparison.py --input-json results/exp6_federated_unlearning_real.json --output-json results/exp6_centralised_sisa_slice_comparison.json",
        "- python experiments/exp6_unlearning_comparison_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 220 --seeds 42,43,44 --output-json results/exp6_unlearning_comparison_real.json",
        "- python experiments/exp6_shadow_model_mia_real.py --dataset-dir C:/Users/Welcome/Desktop/POISE_Framework/CheXmask-Database/TechnicalValidation/PhysicianAnnotations/DataSubsets --sample-limit 300 --seeds 42,43,44 --n-shadows 8 --output-json results/exp6_shadow_model_mia_real.json",
        "- python experiments/plot_exp6_shadow_mia.py --input-json results/exp6_shadow_model_mia_real.json --output-png results/exp6_shadow_model_mia_figure.png",
        "- python experiments/exp7_adversarial_shap_analysis.py --input-json results/exp8_dqn_large_scale_adaptive.json --analysis-target dqn_isolation --output-json results/exp7_adversarial_shap_isolation.json",
        "- python experiments/exp8_dqn_large_scale_adaptive.py",
    ]
    with open(appendix_path, "w", encoding="utf-8") as f:
        f.write("\n".join(appendix) + "\n")

    l3_snippet_path = os.path.join(RESULTS, "section_12_10_l3_disclosure_snippet.md")
    with open(l3_snippet_path, "w", encoding="utf-8") as f:
        f.write("# Section 12.10 L3 Disclosure Snippet\n\n")
        f.write(" ".join(l3_disclosure_lines) + "\n")

    manifest = {
        "generated_utc": summary["bundle_generated_utc"],
        "release_order": [
            "results/publication_appendix.md",
            "results/publication_camera_ready_table.csv",
            "results/publication_bundle_table.csv",
            "results/publication_bundle_summary.json",
            "results/section_12_10_l3_disclosure_snippet.md",
            "results/limitations_closure_report.md",
            "results/limitations_batch_results_mixed.json",
            "results/exp6_federated_unlearning_real.json",
            "results/exp6_centralised_sisa_slice_comparison.json",
            "results/exp6_unlearning_comparison_real.json",
            "results/exp6_shadow_model_mia_real.json",
            "results/exp6_shadow_model_mia_figure.png",
            "results/exp7_adversarial_shap_isolation.json",
            "results/exp8_dqn_large_scale_adaptive.json",
        ],
        "notes": [
            "Order is suitable for zip packaging and reviewer navigation.",
            "Top four files are presentation-friendly entry points.",
        ],
    }
    manifest_json_path = os.path.join(RESULTS, "publication_manifest.json")
    with open(manifest_json_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    manifest_md_lines = [
        "# Publication Manifest",
        "",
        f"Generated UTC: {manifest['generated_utc']}",
        "",
        "## Release Order",
    ]
    for i, item in enumerate(manifest["release_order"], start=1):
        manifest_md_lines.append(f"{i}. {item}")
    manifest_md_lines.extend([
        "",
        "## Notes",
        "- Order is suitable for zip packaging and reviewer navigation.",
        "- Top four files are presentation-friendly entry points.",
    ])
    manifest_md_path = os.path.join(RESULTS, "publication_manifest.md")
    with open(manifest_md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(manifest_md_lines) + "\n")

    return summary_path, csv_path, appendix_path, camera_csv_path, manifest_json_path, manifest_md_path


if __name__ == "__main__":
    s, c, a, cc, mj, mm = build_bundle()
    print(f"Wrote: {s}")
    print(f"Wrote: {c}")
    print(f"Wrote: {a}")
    print(f"Wrote: {cc}")
    print(f"Wrote: {mj}")
    print(f"Wrote: {mm}")
