from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np,json
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
root=Path(__file__).resolve().parent
out=root/'plots';out.mkdir(exist_ok=True)
a=json.loads((root/'audit.json').read_text())
c=np.array(a['cm']); b=np.array(a['base'])
labels=['Backdoor','DDoS','DoS','Injection','MITM','Normal','Password','Ransomware','Scanning','XSS']
red='#961E36';ink='#172E42';teal='#00796E';light='#D5E0E5';gray='#516779'
mpl.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':light,'xtick.color':gray,'ytick.color':ink,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
def plot(n=1,height=3.35):
 fig,ax=plt.subplots(1,n,figsize=(9.6,height),layout='constrained')
 for t in np.atleast_1d(ax):
  t.tick_params(length=0,pad=5);t.grid(axis='x',color='#e0e8ec',lw=.6);t.set_axisbelow(True)
 return ax
def save(name):
 plt.savefig(out/(name+'.pdf'),bbox_inches='tight',pad_inches=.05);plt.close()
def title(ax,s):
 ax.set_title(s,loc='left',fontweight='bold',fontsize=11,color=ink,pad=12)
def flow(name,rows):
 ax=plot(height=1.48*len(rows));ax.axis('off');ax.set(xlim=(0,10),ylim=(0,len(rows)))
 for j,row in enumerate(rows):
  y=len(rows)-j-.52
  for i,(k,v) in enumerate(row):
   x=10/len(row)*i; w=10/len(row)-.39
   ax.add_patch(FancyBboxPatch((x+.05,y-.33),w,.66,boxstyle='round,pad=.024,rounding_size=.04',facecolor=['#f6ecee','#eff4f7','#e6f3f0'][j%3],linewidth=0))
   ax.text(x+.19,y+.095,k,fontsize=11,weight='bold',color=[red,ink,teal][j%3])
   ax.text(x+.19,y-.135,v,fontsize=9)
   if i<len(row)-1:ax.text(x+w+.22,y,'→',ha='center',va='center',fontsize=14)
 save(name)
flow('pipeline',[[('01   Records','211,043 raw rows'),('02   Alignment','190,474 unique rows'),('03   Split','152,379 for training'),('04   Evaluation','38,095 held out')],[('Audit','Compare positional labels'),('Baseline','Depth-eight tree'),('Candidate','LightGBM · 200 rounds'),('Stress test','Grouped split + ablation')],[('Interface','Angular and Nginx'),('Validation','PHP request policy'),('Inference','Python and LightGBM'),('Release','Compose on EC2')]])
flow('alignment',[[('A   Normal','First occurrence'),('A   Normal','Duplicate removed'),('B   Scanning','Second unique row'),('C   DDoS','Third unique row')],[('A   Normal','Old position 0   •   correct'),('B   Normal','Old position 1   •   wrong'),('C   Scanning','Old position 2   •   wrong')],[('A   Normal','Retain the paired label'),('B   Scanning','Retain the paired label'),('C   DDoS','Retain the paired label')]])
flow('stack',[[('Client','Angular form'),('Public edge','Nginx  :80'),('Private API','Apache and PHP'),('Private engine','Gunicorn  :5000')],[('Input','One JSON record'),('Policy','Route and size checks'),('Transform','47 ordered predictors'),('Result','10 probabilities')],[('Commit','Path-filtered checks'),('Compose','Three Linux services'),('Acceptance','Browser and Ansible'),('EC2','Ubuntu 24.04 · Sydney')]])
def f(m):return 2*np.diag(m)/(m.sum(0)+m.sum(1))
def rec(m):return np.diag(m)/m.sum(1)
idx=np.arange(10)
ax=plot(height=3.55)
train=np.array([a['train'][k] for k in a['classes']]);test=c.sum(1);order=np.argsort(train)
ax.barh(idx,train[order],color=ink,label='Train');ax.barh(idx,test[order],left=train[order],color=teal,label='Test')
ax.set_yticks(idx,np.array(labels)[order]);ax.set_xlim(0,48000)
for i,k in enumerate(order):ax.text(train[k]+test[k]+480,i,f'{train[k]+test[k]:,}',va='center',fontsize=9)
ax.legend(loc='lower right',frameon=False);title(ax,'Distinct records by traffic class');save('counts')
ax=plot(height=3.7)
for i in idx:ax.plot([f(b)[i],f(c)[i]],[i,i],color=light,lw=3)
ax.scatter(f(b),idx,color=gray,s=52,label='Decision tree');ax.scatter(f(c),idx,color=red,s=52,label='LightGBM')
ax.set_yticks(idx,labels);ax.legend(loc='upper left',frameon=False);ax.set_xlim(.52,1.025);title(ax,'F1 by class  /  higher is better');save('compare')
for mat,name in [(c,'matrix'),(b,'baseline')]:
 ax=plot(height=4.9);ax.grid(False)
 z=mat.copy();np.fill_diagonal(z,0)
 ax.imshow(np.log1p(z),aspect='auto',cmap=LinearSegmentedColormap.from_list('cr',['#f5f7f8','#ecc6c7',red]))
 ax.set_xticks(idx,['Back.','DDoS','DoS','Inj.','MITM','Normal','Pass.','Rans.','Scan','XSS'])
 ax.set_yticks(idx,labels);ax.xaxis.tick_top()
 for i in idx:
  for j in idx:
   if i==j:ax.add_patch(plt.Rectangle((j-.49,i-.49),.98,.98,color=ink))
   if mat[i,j]:ax.text(j,i,f'{mat[i,j]:,}',ha='center',va='center',color='white' if i==j or z[i,j]>=19 else ink,fontsize=9)
 title(ax,'Observed class ↓     /     Predicted class →');save(name)
ax=plot()
pairs=sorted([(c[i,j],labels[i]+' → '+labels[j]) for i in idx for j in idx if i!=j],reverse=True)[:9][::-1]
ax.barh(range(9),[v for v,k in pairs],color=[teal]*7+[red]*2);ax.set_yticks(range(9),[k for v,k in pairs])
for i,(v,k) in enumerate(pairs):ax.text(v+.6,i,str(v),va='center')
ax.set_xlim(0,80);title(ax,'Largest directional errors  /  number of test flows');save('errors')
ax=plot(height=3.6)
tp=c[4,4];fn=c[4].copy();fp=c[:,4].copy();fn[4]=fp[4]=0
ax.barh(idx,-fn,color=red,label='MITM assigned elsewhere');ax.barh(idx,fp,color=teal,label='Other flows called MITM')
ax.axvline(0,color=ink,lw=.9);ax.set_yticks(idx,labels);ax.set_xticks(range(-20,26,5),[str(abs(i)) for i in range(-20,26,5)]);ax.legend(frameon=False,loc='upper right',fontsize=9)
title(ax,'MITM errors  /  48 missed and 49 false assignments');save('mitm')
x,y=plot(2);bins=np.array(a['bins'])
x.plot([.3,1],[.3,1],ls='--',color=gray);x.plot(bins[:,2],bins[:,3],'o-',color=red)
x.set(xlabel='Mean probability',ylabel='Observed accuracy',xlim=(.3,1.03),ylim=(.15,1.04))
title(x,'A   Reliability by confidence bin')
y.barh(range(7),bins[:,1],color=teal);y.set_xscale('log');y.set_yticks(range(7),[f'{i}0–{i+1}0%' for i in range(3,10)])
y.set_xlabel('Flows   /   logarithmic scale');title(y,'B   Number of observations');save('reliability')
x,y=plot(2);r=np.array(a['risk']);i=np.arange(8)
for ax in [x,y]:ax.set_xticks(i,['0','.50','.70','.80','.90','.95','.99','.999']);ax.set_xlabel('Acceptance threshold')
x.plot(i,100*r[:,2]/r[:,1],'o-',color=red);title(x,'A   Error among retained flows (%)')
y.plot(i,100*r[:,1]/38095,'o-',color=ink,label='All flows');y.plot(i,100*r[:,3]/208,'o-',color=teal,label='MITM');y.set_ylim(0,105);y.legend(frameon=False);title(y,'B   Share retained (%)');save('risk')
ax=plot()
for k,color,label in zip(json.loads((root/'latency.json').read_text()).values(),[ink,red],['Local Compose','Sydney EC2']):
 ax.plot(range(1,31),k,'o-',color=color,ms=4,label=label)
ax.set(xlabel='Request sequence after warm-up',ylabel='Elapsed time (ms)',ylim=(0,365));ax.legend(frameon=False,ncol=2);title(ax,'Client-observed POST /api/predict');save('latency')
s=json.loads((root/'sensitivity.json').read_text());g=np.array(s['grouped']);raw=np.array(s['raw'])
ax=plot(height=3.5)
for m,color,name,offset in [(raw,gray,'Raw fields',-.17),(g,red,'Grouped split',.17)]:
 ax.barh(idx+offset,100*(f(m)-f(c)),height=.31,color=color,label=name)
ax.axvline(0,color=ink);ax.set_yticks(idx,labels);ax.set_xlabel('F1 difference from primary run (percentage points)');ax.legend(frameon=False,loc='best')
save('sensitivity')
for m in [c,b,g,raw]:print(m.sum(),m.trace(),m.trace()/m.sum(),f(m).mean(),rec(m).mean(),f(m)[4],m[4].sum(),np.round(f(m),4))

