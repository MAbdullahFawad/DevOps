"""Run with Python 3.12 from the repository root."""
import os, json, joblib
from pathlib import Path
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.tree import DecisionTreeClassifier
root=Path.cwd()
# Reuse the exact split and feature code without retraining the exported model.
exec((root/'make_bundle.py').read_text().split('numcat = X_train')[0])
model=joblib.load(root/'backend/models/ton_iot_best_model.pkl')['model']
p=model.predict_proba(X_test)
pred=p.argmax(1)
base=DecisionTreeClassifier(max_depth=8,random_state=42).fit(model['prep'].transform(X_train),yt)
bp=base.predict(model['prep'].transform(X_test))
def macro(c):
    den=c.sum(0)+c.sum(1); return (2*c.diagonal()/den).mean() if den.min()>0 else None
def cm(x): return confusion_matrix(yv,x)
def score(m):
    c=np.bincount(10*yv[m]+pred[m],minlength=100).reshape(10,10)
    return [int(m.sum()),float((pred[m]==yv[m]).mean()),macro(c)]
h=lambda x:pd.util.hash_pandas_object(x,index=False)
seen=h(X_test).isin(h(X_train)).values
print('seen',score(seen),score(~seen))
rng=np.random.default_rng(42)
draws=[]
for _ in range(2000):
    i=rng.integers(len(yv),size=len(yv))
    draws.append([macro(np.bincount(10*yv[i]+z[i],minlength=100).reshape(10,10)) for z in (pred,bp)])
a,b=np.array(draws).T
conf=p.max(1)
bins=[]
for i in range(10):
    m=(conf>=i/10)&(conf<(i+1)/10 if i<9 else conf<=1)
    if m.any(): bins.append([i,int(m.sum()),float(conf[m].mean()),float((pred[m]==yv[m]).mean())])
risk=[]
for t in [0,.5,.7,.8,.9,.95,.99,.999]:
    m=conf>=t
    risk.append([t,int(m.sum()),int((m&(pred!=yv)).sum()),int((m&(yv==4)).sum()),int((m&(yv==4)&(pred==4)).sum())])
out=dict(classes=classes,cm=cm(pred).tolist(),base=cm(bp).tolist(),seen=score(seen),fresh=score(~seen),ci=np.percentile([a,b,a-b],[2.5,97.5],axis=1).tolist(),bins=bins,risk=risk,ece=sum(n*abs(c-r) for _,n,c,r in bins)/len(yv),train=y_train.value_counts().to_dict())
(root/'paper/audit.json').write_text(json.dumps(out,indent=2))
print(out['ci'],risk,out['ece'])

from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold
# Use the full predictor signature as a grouping key.
groups=h(X)
encoded=le.transform(y)
tr,te=next(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=42).split(X,encoded,groups))
assert not set(groups.iloc[tr]).intersection(groups.iloc[te])
def compare(x,tr,te):
    fit=Pipeline([('prep',prep(x.iloc[tr])),('model',clone(model['model']))])
    fit.fit(x.iloc[tr],encoded[tr])
    g=fit.predict_proba(x.iloc[te]).argmax(1)
    return confusion_matrix(encoded[te],g,labels=range(10)).tolist()
extra={'grouped':compare(X,tr,te)}
print(extra)
extra['raw']=compare(X[RAW_INPUT_FEATURES],X_train.index,X_test.index)
(root/'paper/sensitivity.json').write_text(json.dumps(extra,indent=2))

