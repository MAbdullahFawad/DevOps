"""Standalone artifact builder.

Replicates the notebook preprocessing exactly (identity audit, feature
engineering, stratified 80/20 split seed 42), trains ONLY LightGBM multiclass
(the benchmark winner on the completed Colab run), and writes the deployable
bundle + endpoint fixtures so the Flask/Docker demo works without re-running
the full notebook.

Run: .venv-research/Scripts/python.exe make_bundle.py
"""
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
from datasets import load_dataset
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

SEED = 42
ROOT = Path(__file__).resolve().parent
TARGET = 'type'

# ---------- cell 8-11: load + dedupe + target ----------
ds = load_dataset('codymlewis/TON_IoT_network', revision='b953d9388d2db3bc392ea7150476e4f219a2a1cb')
split_name = 'train' if 'train' in ds else list(ds.keys())[0]
df = ds[split_name].to_pandas()
before = df[TARGET].astype(str)
df = df.drop_duplicates().reset_index(drop=True)
y = df[TARGET].astype(str)
print('audit',len(before),len(y),int((before.iloc[:len(y)] != y).sum()),y.value_counts())

# ---------- cell 13: identifier audit / feature drop ----------
removed = [c for c in df if c != TARGET and any(
    t in c.lower() for t in ['src_ip', 'dst_ip', 'source_ip', 'destination_ip',
                             'session_id', 'flow_id', 'device_id', 'mac_address', 'uuid'])]
X = df.drop(columns=[TARGET, 'label'] + removed, errors='ignore').copy()
RAW_INPUT_FEATURES = X.columns.tolist()
RAW_INPUT_NUMERIC = X.select_dtypes(include=np.number).columns.tolist()
RAW_INPUT_CATEGORICAL = [c for c in RAW_INPUT_FEATURES if c not in RAW_INPUT_NUMERIC]

# ---------- cell 15: engineer() ----------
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

# ---------- cell 17: split + labels ----------
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=.2, random_state=SEED, stratify=y)
le = LabelEncoder().fit(y_train)
yt = le.transform(y_train)
yv = le.transform(y_test)
classes = le.classes_.tolist()
K = len(classes)
assert K == 10 and "xss" in classes and y.equals(df[TARGET].astype(str))
print('split:', X_train.shape, X_test.shape, 'classes:', K)

# ---------- cell 19: preprocessing ----------
def ohe(sparse=True):
    try:
        return OneHotEncoder(handle_unknown='ignore', sparse_output=sparse, dtype=np.float32)
    except TypeError:
        return OneHotEncoder(handle_unknown='ignore', sparse=sparse, dtype=np.float32)

def prep(frame, scale=False):
    n = frame.select_dtypes(include=np.number).columns.tolist()
    c = [x for x in frame if x not in n]
    ns = [('imp', SimpleImputer(strategy='median'))] + ([('scale', StandardScaler(with_mean=False))] if scale else [])
    return ColumnTransformer([('num', Pipeline(ns), n),
                              ('cat', Pipeline([('imp', SimpleImputer(strategy='most_frequent')), ('ohe', ohe())]), c)])

numcat = X_train.select_dtypes(include=np.number).columns.tolist()
catcols = [c for c in X_train if c not in numcat]

# catframe support fields (bundle always carries them)
med = X_train[numcat].median()
modes = {c: (X_train[c].mode().iloc[0] if X_train[c].notna().any() else '__MISSING__') for c in catcols}

# ---------- train LightGBM multiclass (winner) ----------
model = Pipeline([
    ('prep', prep(X_train)),
    ('model', lgb.LGBMClassifier(objective='multiclass', n_estimators=200, learning_rate=.05,
                                 num_leaves=64, random_state=SEED, n_jobs=4, verbosity=-1)),
])
t0 = time.perf_counter()
model.fit(X_train, yt)
train_s = time.perf_counter() - t0
p = model.predict_proba(X_test)
pred = p.argmax(1)
metrics = {
    'Model': 'LightGBM', 'Accuracy': accuracy_score(yv, pred),
    'Macro Precision': precision_score(yv, pred, average='macro', zero_division=0),
    'Macro Recall': recall_score(yv, pred, average='macro', zero_division=0),
    'Macro-F1': f1_score(yv, pred, average='macro', zero_division=0),
    'Weighted-F1': f1_score(yv, pred, average='weighted', zero_division=0),
    'ROC-AUC': roc_auc_score(yv, p, multi_class='ovr', average='macro', labels=np.arange(K)),
    'Train Time (s)': train_s,
}
print('LightGBM multiclass:', {k: round(v, 4) if isinstance(v, float) else v for k, v in metrics.items()})

# ---------- save artifacts (mirrors notebook cell 74) ----------
name = 'LightGBM'
bundle = {
    'model': model, 'model_name': name,
    'feature_columns': X_train.columns.tolist(),
    'raw_input_columns': RAW_INPUT_FEATURES,
    'raw_numeric_columns': RAW_INPUT_NUMERIC,
    'raw_categorical_columns': RAW_INPUT_CATEGORICAL,
    'numeric_columns': numcat, 'categorical_columns': catcols,
    'target_name': TARGET, 'class_names': classes, 'label_encoder': le,
    'preprocessing': model.named_steps['prep'],
    'feature_engineering_rules': 'engineer() creates safe rates, ratios and imbalances',
    'removed_columns': removed, 'selected_features': X_train.columns.tolist(),
    'split_protocol': '80/20 stratified, random_state 42', 'random_state': SEED,
    'training_metadata': {'dataset': 'codymlewis/TON_IoT_network', 'split': split_name,
                          'student': 'Muhammad Abdullah', 'registration_id': '232052',
                          'note': 'LightGBM-only bundle built by make_bundle.py with labels selected after deduplication'},
    'evaluation_metrics': metrics,
    'catboost_numeric': numcat, 'catboost_categorical': catcols,
    'catboost_medians': med, 'catboost_modes': modes,
}
from sklearn.metrics import classification_report
from sklearn.tree import DecisionTreeClassifier
base = DecisionTreeClassifier(max_depth=8, random_state=42).fit(model['prep'].transform(X_train),yt)
bp = base.predict(model['prep'].transform(X_test))
results = {name:classification_report(yv, guess, target_names=classes, output_dict=True, zero_division=0) for name,guess in [('LightGBM',pred),('Tree',bp)]}
(ROOT/'evaluation.json').write_text(json.dumps(results,indent=2))
print('baseline',results['Tree']['macro avg'])
(ROOT / 'backend' / 'models').mkdir(parents=True, exist_ok=True)
joblib.dump(bundle, ROOT / 'backend' / 'models' / 'ton_iot_best_model.pkl')
print('bundle saved -> backend/models/ton_iot_best_model.pkl')

# ---------- fixtures ----------
(ROOT / 'data').mkdir(parents=True, exist_ok=True)
(ROOT / 'backend').mkdir(parents=True, exist_ok=True)
sample_raw = X_test.loc[:, RAW_INPUT_FEATURES].head(1).copy()
sample_raw.to_csv(ROOT / 'data' / 'sample_inputs.csv', index=False)
record = {c: (None if pd.isna(v) else v.item() if hasattr(v, 'item') else v)
          for c, v in sample_raw.iloc[0].items()}
(ROOT / 'backend' / 'test_payload.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
assert TARGET not in record and 'label' not in record
print('fixtures saved -> backend/test_payload.json, data/sample_inputs.csv')

# quick reload sanity check
loaded = joblib.load(ROOT / 'backend' / 'models' / 'ton_iot_best_model.pkl')
chk = loaded['model'].predict_proba(X_test.head(5))
print('reload verified:', loaded['model_name'],
      loaded['label_encoder'].inverse_transform(chk.argmax(1)))
