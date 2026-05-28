import json
import matplotlib.pyplot as plt
import numpy as np
import os
from matplotlib.patches import Rectangle
import seaborn as sns

# Set academic style
plt.style.use('seaborn-v0_8-white')
sns.set_palette("husl")

# Create figures directory
os.makedirs('results/figures', exist_ok=True)

def fig_poise_justification_venn():
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.axis('off')

    requirements = ['Gradient poisoning', 'Stealthy behavioural attacks',
                    'Membership inference', 'Right to erasure (GDPR Art.17)']
    systems = ['PBFT', 'BFT-FL', 'SecAgg', 'Standalone\nSISA', 'POISE']
    coverage = [
        [True,  True,  True,  False, True],
        [False, True,  False, False, True],
        [False, False, False, False, True],
        [False, False, False, True,  True],
    ]

    col_widths = [0.32, 0.12, 0.12, 0.12, 0.14, 0.12]
    headers = ['Security / compliance requirement'] + systems
    table_data = []
    for i, req in enumerate(requirements):
        row = [req]
        for j in range(len(systems)):
            row.append('✓' if coverage[i][j] else '✗')
        table_data.append(row)

    the_table = ax.table(
        cellText=table_data,
        colLabels=headers,
        cellLoc='center',
        loc='center',
        colWidths=col_widths
    )
    the_table.auto_set_font_size(False)
    the_table.set_fontsize(11)
    the_table.scale(1, 2.2)

    for (row, col), cell in the_table.get_celld().items():
        cell.set_edgecolor('#cccccc')
        cell.set_linewidth(0.5)
        if row == 0:
            cell.set_facecolor('#f0f0f0')
            cell.set_text_props(fontweight='bold', color='black')
            if col == 5:
                cell.set_text_props(fontweight='bold', color='#185FA5')
        else:
            txt = cell.get_text().get_text()
            if col == 0:
                cell.set_facecolor('white')
                cell.set_text_props(ha='left', color='black')
            elif txt == '✓':
                cell.set_facecolor('#f0fff4')
                cell.set_text_props(color='#1D9E75', fontsize=14)
            else:
                cell.set_facecolor('#fff5f5')
                cell.set_text_props(color='#E24B4A', fontsize=14)
            if col == 5:
                cell.set_facecolor('#eef4ff' if txt == '✓' else '#fff5f5')

    ax.set_title('Security and compliance coverage across systems',
                 fontsize=13, fontweight='bold', pad=12)
    plt.tight_layout()
    os.makedirs('results/figures', exist_ok=True)
    plt.savefig('results/figures/fig_poise_justification_venn.png',
                dpi=300, bbox_inches='tight')
    plt.close()

def fig_unlearning_comparison():
    """grouped bar chart from exp9_unlearning_comparison_2x2.json. X-axis: 4 method+data combinations.
    Two bar groups: post_acc and mia_auc. Add error bars from std fields."""

    # Load the exp9 results
    with open('results/exp9_unlearning_comparison_2x2.json', 'r') as f:
        data = json.load(f)

    # Extract data for plotting
    combinations = ['sisa_synthetic', 'sisa_chexmask', 'federaser_synthetic', 'federaser_chexmask']
    labels = ['SISA-Synth', 'SISA-Real', 'FedEra-Synth', 'FedEra-Real']

    post_acc_means = []
    post_acc_stds = []
    mia_auc_means = []
    mia_auc_stds = []

    for combo in combinations:
        summary = data['results'][combo]['summary']
        post_acc_means.append(summary['post_acc_mean'])
        post_acc_stds.append(summary['post_acc_std'])
        mia_auc_means.append(summary['mia_auc_mean'])
        mia_auc_stds.append(summary['mia_auc_std'])

    # Set up the plot
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))

    x = np.arange(len(labels))
    width = 0.35

    # Create bars
    bars1 = ax.bar(x - width/2, post_acc_means, width, label='Post-Unlearning Accuracy',
                   yerr=post_acc_stds, capsize=5, color='skyblue', edgecolor='navy')
    bars2 = ax.bar(x + width/2, mia_auc_means, width, label='MIA AUC',
                   yerr=mia_auc_stds, capsize=5, color='lightcoral', edgecolor='darkred')

    # Customize
    ax.set_xlabel('Method + Data Combination', fontsize=12)
    ax.set_ylabel('Score', fontsize=12)
    ax.set_title('Unlearning Comparison: Post-Accuracy vs MIA AUC', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend()

    # Add value labels on bars
    def autolabel(bars):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.3f}',
                       xy=(bar.get_x() + bar.get_width() / 2, height),
                       xytext=(0, 3),  # 3 points vertical offset
                       textcoords="offset points",
                       ha='center', va='bottom', fontsize=9)

    autolabel(bars1)
    autolabel(bars2)

    plt.tight_layout()
    plt.savefig('results/figures/fig_unlearning_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()

def fig_byzantine_convergence():
    """dual-axis line plot from exp8_dqn_large_scale_adaptive.json. X: f=1,2,3.
    Left Y: convergence_rate. Right Y: mean_isolation_episode.
    Wilson CI as shaded region on convergence_rate line."""

    # Load the exp8 results
    with open('results/exp8_dqn_large_scale_adaptive.json', 'r') as f:
        data = json.load(f)

    # Extract data
    f_values = [1, 2, 3]
    convergence_rates = []
    convergence_cis_lower = []
    convergence_cis_upper = []
    mean_isolation = []

    for f_str in ['1', '2', '3']:
        f_data = data['byzantine_sweep']['results_by_f'][f_str]
        convergence_rates.append(f_data['convergence_rate'])
        convergence_cis_lower.append(f_data['wilson_ci_pct'][0] / 100.0)  # Convert percentage to proportion
        convergence_cis_upper.append(f_data['wilson_ci_pct'][1] / 100.0)
        mean_isolation.append(f_data['mean_isolation_episode'])

    # Create the plot
    fig, ax1 = plt.subplots(1, 1, figsize=(10, 6))

    # Left axis: convergence rate
    color1 = 'tab:blue'
    ax1.set_xlabel('Number of Byzantine Faults (f)', fontsize=12)
    ax1.set_ylabel('Convergence Rate', color=color1, fontsize=12)
    line1 = ax1.plot(f_values, convergence_rates, color=color1, marker='o', linewidth=2, markersize=8, label='Convergence Rate')
    ax1.fill_between(f_values, convergence_cis_lower, convergence_cis_upper,
                     color=color1, alpha=0.2, label='Wilson 95% CI')
    ax1.tick_params(axis='y', labelcolor=color1)
    ax1.set_ylim(0, 1)

    # Right axis: mean isolation episode
    ax2 = ax1.twinx()
    color2 = 'tab:red'
    ax2.set_ylabel('Mean Isolation Episode', color=color2, fontsize=12)
    line2 = ax2.plot(f_values, mean_isolation, color=color2, marker='s', linewidth=2, markersize=8, label='Mean Isolation Episode')
    ax2.tick_params(axis='y', labelcolor=color2)

    # Combine legends
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='center right')

    ax1.set_title('Byzantine Convergence Analysis', fontsize=14, fontweight='bold')

    plt.tight_layout()
    plt.savefig('results/figures/fig_byzantine_convergence.png', dpi=300, bbox_inches='tight')
    plt.close()

def fig_mia_bootstrap():
    """from exp6_shadow_model_mia_real.json. Histogram of bootstrap AUC samples.
    Vertical line at 0.5. Shade CI [0.4358, 0.5561]. Annotate observed AUC=0.5093."""

    # Load the exp6 results
    with open('results/exp6_shadow_model_mia_real.json', 'r') as f:
        data = json.load(f)

    # Extract bootstrap CI and observed AUC from summary
    target_auc_mean = data['summary']['target_confidence_auc']['mean']
    target_auc_std = data['summary']['target_confidence_auc']['std']
    ci_lower = data['summary']['target_confidence_auc']['bootstrap_ci95'][0]
    ci_upper = data['summary']['target_confidence_auc']['bootstrap_ci95'][1]

    # Extract real per_seed target_attack_auc values
    target_attack_auc_values = [row["target_attack_auc"] for row in data["per_seed"]]

    # Create the plot
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))

    # Histogram of real target_attack_auc values
    n, bins, patches = ax.hist(target_attack_auc_values, bins=10, alpha=0.7, color='skyblue', edgecolor='navy', density=True)

    # Vertical line at observed AUC (mean of target_confidence_auc)
    ax.axvline(target_auc_mean, color='red', linestyle='-', linewidth=2, label=f'Observed AUC = {target_auc_mean:.4f}')

    # Shaded CI region (from target_confidence_auc bootstrap CI)
    ax.axvspan(ci_lower, ci_upper, alpha=0.3, color='yellow', label=f'95% CI: [{ci_lower:.4f}, {ci_upper:.4f}]')

    # Vertical line at 0.5 (random guessing)
    ax.axvline(0.5, color='green', linestyle='--', linewidth=2, label='Random Guessing (AUC = 0.5)')

    # Customize
    ax.set_xlabel('MIA AUC', fontsize=12)
    ax.set_ylabel('Density', fontsize=12)
    ax.set_title('Bootstrap Distribution of MIA AUC with Confidence Interval', fontsize=14, fontweight='bold')
    ax.legend()

    plt.tight_layout()
    plt.savefig('results/figures/fig_mia_bootstrap.png', dpi=300, bbox_inches='tight')
    plt.close()

def fig_shap_two_phase():
    """from exp7_adversarial_shap_section33.json. Horizontal bar chart of features by SHAP importance.
    Colour tau differently. Annotate: phi dominant post-isolation, tau dominant pre-isolation."""

    # Load the exp7 results
    with open('results/exp7_adversarial_shap_section33.json', 'r') as f:
        data = json.load(f)

    # Extract feature importance
    features = [item['feature'] for item in data['feature_importance_ranked']]
    importance = [item['importance'] for item in data['feature_importance_ranked']]

    # Create color list - highlight tau
    colors = ['orange' if f == 'tau' else 'steelblue' for f in features]

    # Create the plot
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))

    # Horizontal bar chart
    y_pos = np.arange(len(features))
    bars = ax.barh(y_pos, importance, color=colors, edgecolor='black', alpha=0.8)

    # Customize
    ax.set_yticks(y_pos)
    ax.set_yticklabels(features)
    ax.set_xlabel('SHAP Importance Value', fontsize=12)
    ax.set_title('Feature Importance from SHAP Analysis\n(phi dominant post-isolation, tau dominant pre-isolation)',
                 fontsize=14, fontweight='bold')

    # Add value labels on bars
    for i, (bar, imp) in enumerate(zip(bars, importance)):
        width = bar.get_width()
        ax.annotate(f'{imp:.4f}',
                   xy=(width, bar.get_y() + bar.get_height() / 2),
                   xytext=(5, 0),  # 5 points horizontal offset
                   textcoords="offset points",
                   ha='left', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig('results/figures/fig_shap_two_phase.png', dpi=300, bbox_inches='tight')
    plt.close()

# Generate all figures
if __name__ == "__main__":
    print("Generating figure 1: Security and Compliance Coverage...")
    fig_poise_justification_venn()

    print("Generating figure 2: Unlearning Comparison...")
    fig_unlearning_comparison()

    print("Generating figure 3: Byzantine Convergence...")
    fig_byzantine_convergence()

    print("Generating figure 4: MIA Bootstrap...")
    fig_mia_bootstrap()

    print("Generating figure 5: SHAP Two-Phase...")
    fig_shap_two_phase()

    print("All figures generated successfully!")