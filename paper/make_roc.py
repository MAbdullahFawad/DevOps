"""Generate ROC figures from the deployed LightGBM bundle.

Reproduces the notebook preprocessing exactly (same code path as
make_bundle.py), reloads backend/models/ton_iot_best_model.pkl, scores the
held-out 20% stratified test split, and writes:

  figures/fig_roc_binary.png      - attack-vs-benign ROC (macro over classes)
  figures/fig_roc_multiclass.png  - one-vs-rest ROC per class + macro average

Run: ../.venv-research/Scripts/python.exe make_roc.py
"""
import sys
from pathlib import Path

import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from datasets import load_dataset
from sklearn.metrics import auc, roc_curve, roc_auc_score
from sklearn.model_selection import train_test_split

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
TARGET = 'type'
OUT = Path(__file__).resolve().parent / 'figures'
OUT.mkdir(exist_ok=True)

# ---------------- data prep (mirrors make_bundle.py / notebook cells 8-17) --
ds = load_dataset('codymlewis/TON_IoT_network')
split_name = 'train' if 'train' in ds else list(ds.keys())[0]
df = ds[split_name].to_pandas()
y = df[TARGET].astype(str)
df = df.drop_duplicates().reset_index(drop=True)
y = y.loc[df.index] if len(y) != len(df) else y.reset_index(drop=True)

removed = [c for c in df if c != TARGET and any(
    t in c.lower() for t in ['src_ip', 'dst_ip', 'source_ip', 'destination_ip',
                             'session_id', 'flow_id', 'device_id', 'mac_address', 'uuid'])]
X = df.drop(columns=[TARGET, 'label'] + removed, errors='ignore').copy()


def div(a, b):
    return pd.to_numeric(a, errors='coerce') / pd.to_numeric(b, errors='coerce').replace(0, np.nan)


def engineer(z):
    z = z.copy(); cols = set(z)
    for a, b, name in [('src_bytes', 'dst_bytes', 'byte'), ('src_pkts', 'dst_pkts', 'packet')]:
        if a in cols and b in cols:
            z[name + '_ratio'] = div(z[a], z[b])
            z[name + '_imbalance'] = pd.to_numeric(z[a], errors='coerce') - pd.to_numeric(z[b], errors='coerce')
    duration = next((c for c in ['duration', 'flow_duration', 'dur'] if c in cols), None)
    byte_count = next((c for c in ['bytes', 'total_bytes', 'sbytes'] if c in cols), None)
    packet_count = next((c for c in ['packets', 'total_packets', 'spkts'] if c in cols), None)
    if byte_count is None and {'src_bytes', 'dst_bytes'} <= cols:
        byte_count = '__total_bytes'
        z[byte_count] = pd.to_numeric(z.src_bytes, errors='coerce') + pd.to_numeric(z.dst_bytes, errors='coerce')
    if packet_count is None and {'src_pkts', 'dst_pkts'} <= cols:
        packet_count = '__total_packets'
        z[packet_count] = pd.to_numeric(z.src_pkts, errors='coerce') + pd.to_numeric(z.dst_pkts, errors='coerce')
    if duration and byte_count:
        z['bytes_per_second'] = div(z[byte_count], z[duration])
    if duration and packet_count:
        z['packets_per_second'] = div(z[packet_count], z[duration])
    if byte_count and packet_count:
        z['bytes_per_packet'] = div(z[byte_count], z[packet_count])
    return z.replace([np.inf, -np.inf], np.nan)


X = engineer(X)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=.2, random_state=SEED, stratify=y)

bundle = joblib.load(ROOT / 'backend' / 'models' / 'ton_iot_best_model.pkl')
le = bundle['label_encoder']
yt = le.transform(y_train)
yv = le.transform(y_test)
classes = list(le.classes_)
K = len(classes)

print('scoring test split:', X_test.shape)
proba = bundle['model'].predict_proba(X_test)
assert proba.shape[1] == K, (proba.shape, K)

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.alpha': .3, 'figure.dpi': 200,
})

# ---------------- multiclass one-vs-rest -------------------------------
fig, ax = plt.subplots(figsize=(7.2, 5.2))
fprs, tprs, aucs = [], [], []
cmap = plt.get_cmap('tab10')
for k in range(K):
    ybin = (yv == k).astype(int)
    if ybin.sum() == 0:
        continue
    fpr, tpr, _ = roc_curve(ybin, proba[:, k])
    a = auc(fpr, tpr)
    aucs.append(a)
    ax.plot(fpr, tpr, color=cmap(k % 10), lw=1.1, alpha=.75,
            label=f'{classes[k]} ({a:.3f})')

# macro-average ROC
mean_fpr = np.linspace(0, 1, 200)
interp = []
for k in range(K):
    ybin = (yv == k).astype(int)
    if ybin.sum() == 0:
        continue
    fpr, tpr, _ = roc_curve(ybin, proba[:, k])
    interp.append(np.interp(mean_fpr, fpr, tpr))
mean_tpr = np.mean(interp, axis=0)
macro_auc = roc_auc_score(yv, proba, multi_class='ovr', average='macro', labels=np.arange(K))
ax.plot(mean_fpr, mean_tpr, color='#111111', lw=2.2,
        label=f'Macro-average (AUC = {macro_auc:.4f})')
ax.plot([0, 1], [0, 1], 'k--', lw=.8, alpha=.5)
ax.set_xlabel('False Positive Rate')
ax.set_ylabel('True Positive Rate')
ax.set_title('Multiclass ROC — LightGBM (one-vs-rest, TON-IoT test split)')
ax.legend(fontsize=7.5, loc='lower right', frameon=False)
fig.tight_layout()
fig.savefig(OUT / 'fig_roc_multiclass.png', bbox_inches='tight')
plt.close(fig)
print('macro OvR AUC:', round(macro_auc, 4))

# ---------------- binary attack-vs-benign --------------------------------
normal_idx = [i for i, c in enumerate(classes) if 'normal' in c.lower() or 'benign' in c.lower()]
if normal_idx:
    ni = normal_idx[0]
    ybin = (yv != ni).astype(int)          # 1 = attack, 0 = normal/benign
    p_attack = 1.0 - proba[:, ni]
    fpr, tpr, _ = roc_curve(ybin, p_attack)
    b_auc = auc(fpr, tpr)
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    ax.plot(fpr, tpr, color='#2563eb', lw=2.2, label=f'LightGBM (AUC = {b_auc:.4f})')
    ax.plot([0, 1], [0, 1], 'k--', lw=.8, alpha=.5)
    ax.set_xlabel('False Positive Rate')
    ax.set_ylabel('True Positive Rate')
    ax.set_title('Binary detection ROC — attack vs. normal')
    ax.legend(fontsize=9, loc='lower right', frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / 'fig_roc_binary.png', bbox_inches='tight')
    plt.close(fig)
    print('binary AUC (attack vs normal):', round(b_auc, 4), '| normal class:', classes[ni])
else:
    print('no normal/benign class found:', classes)
    sys.exit(1)

print('done ->', OUT)
