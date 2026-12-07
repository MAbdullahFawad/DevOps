"""Regenerate publication figures (300 dpi) from the extracted Colab CSVs."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(r'D:/devops/DevOps')
FIG = ROOT / 'paper' / 'figures'
FIG.mkdir(parents=True, exist_ok=True)
sns.set_theme(style='whitegrid', palette='colorblind')

final = pd.read_csv(ROOT / 'final_results_table.csv')
perclass = pd.read_csv(ROOT / 'per_class_results.csv')
perclass = perclass[perclass['Model'] != '...'].copy()
for col in ['Precision', 'Recall', 'F1', 'Support']:
    perclass[col] = pd.to_numeric(perclass[col], errors='coerce')
perclass = perclass.dropna(subset=['F1'])
counts = pd.read_csv(ROOT / 'per_class_results.csv')  # fallback
# class distribution from seed_robustness? use per_class Support instead
sup = perclass.drop_duplicates('Class').set_index('Class')['Support']

# 1 - class distribution (support = test counts; scale note in caption)
vc = sup.sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(7.2, 4.2))
sns.barplot(x=vc.index, y=vc.values, ax=ax, color='#0072B2')
ax.set(xlabel='Traffic class', ylabel='Held-out test flows',
       title='TON-IoT network class distribution (test split)')
plt.xticks(rotation=30, ha='right')
fig.tight_layout(); fig.savefig(FIG / 'fig_class_distribution.png', dpi=300); plt.close(fig)

# 2 - multiclass comparison
table = pd.read_csv(ROOT / 'model_comparison.csv')
comp = table[['Model', 'Accuracy', 'Macro-F1']].melt(id_vars='Model', var_name='Metric', value_name='Score')
fig, ax = plt.subplots(figsize=(9, 4.8))
sns.barplot(data=comp, x='Model', y='Score', hue='Metric', ax=ax)
ax.set(ylim=(0, 1.02), xlabel='Model', ylabel='Score',
       title='Multiclass intrusion detection performance')
ax.tick_params(axis='x', rotation=30); ax.legend(title='')
fig.tight_layout(); fig.savefig(FIG / 'fig_model_comparison.png', dpi=300); plt.close(fig)

# 3 - per-class F1 heatmap for models present in per_class_results
piv = perclass.pivot_table(index='Model', columns='Class', values='F1', aggfunc='mean')
fig, ax = plt.subplots(figsize=(9.5, max(3.4, 0.55 * len(piv))))
sns.heatmap(piv, ax=ax, annot=True, fmt='.2f', cmap='viridis', vmin=0, vmax=1,
            cbar_kws={'label': 'F1'})
ax.set_title('Per-class F1 score')
ax.set_ylabel('')
plt.xticks(rotation=45, ha='right')
fig.tight_layout(); fig.savefig(FIG / 'fig_per_class_f1.png', dpi=300); plt.close(fig)

# 4 - efficiency trade-off
eff = pd.read_csv(ROOT / 'efficiency_results.csv')
em = table[['Model', 'Macro-F1']].merge(eff, on='Model', how='left') \
    if 'Model' in eff.columns else table[['Model', 'Macro-F1']].merge(
        eff.rename(columns={eff.columns[0]: 'Model'}), on='Model', how='left')
mscol = 'ms/sample' if 'ms/sample' in em.columns else em.columns[-1]
fig, ax = plt.subplots(figsize=(7.4, 4.8))
sns.scatterplot(data=em, x=mscol, y='Macro-F1', s=140, ax=ax, color='#0072B2')
for _, r in em.iterrows():
    ax.annotate(r['Model'], (r[mscol], r['Macro-F1']), fontsize=8,
                xytext=(5, 4), textcoords='offset points')
ax.set_xscale('log')
ax.set(xlabel='Inference latency (ms per sample, log scale)', ylabel='Macro-F1',
       title='Accuracy-efficiency trade-off')
fig.tight_layout(); fig.savefig(FIG / 'fig_efficiency.png', dpi=300); plt.close(fig)

# 5 - feature importance (permutation importance, top 20)
fi = pd.read_csv(ROOT / 'permutation_importance.csv', header=None, names=['feature', 'importance'])
fi = fi.sort_values('importance', ascending=False).head(20)
fig, ax = plt.subplots(figsize=(7.6, 5.2))
sns.barplot(x=fi['importance'].values, y=fi['feature'].values, ax=ax, color='#0072B2')
ax.set(xlabel='Permutation importance (F1 drop)', ylabel='Feature',
       title='Top-20 features (Random Forest permutation importance)')
fig.tight_layout(); fig.savefig(FIG / 'fig_feature_importance.png', dpi=300); plt.close(fig)

print('figures regenerated')
