import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np,json
from pathlib import Path
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
root=Path(__file__).resolve().parent
a=json.loads((root/'audit.json').read_text())
c=np.array(a['cm']);b=np.array(a['base'])
out=root/'plots';out.mkdir(exist_ok=True)
names=['Backdoor','DDoS','DoS','Injection','MITM','Normal','Password','Ransomware','Scanning','XSS']
navy='#173957';blue='#2676B7';gold='#D86922';teal='#138174';grey='#526478'
mpl.rcParams.update({'font.family':'DejaVu Serif','font.size':8,'text.color':'#172430','axes.labelcolor':'#172430','axes.edgecolor':'#aab4bd','axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.55,'pdf.fonttype':42,'axes.axisbelow':True,'legend.fontsize':7,'axes.titlesize':8,'xtick.labelsize':7,'ytick.labelsize':7})
def plot(w=3.52,h=2.24,n=1):
 fig,ax=plt.subplots(1,n,figsize=(w,h),layout='constrained')
 for t in np.atleast_1d(ax):
  t.tick_params(length=2,width=.5,pad=2);t.grid(axis='y',lw=.4,color='#d9dee1')
 return ax
def save(k):
 plt.savefig(out/(k+'.pdf'),bbox_inches='tight',pad_inches=.02)
 plt.close()
def f(m):return 200*m.diagonal()/(m.sum(0)+m.sum(1))
def diagram(key,blocks):
 ax=plot(3.55,1.53);ax.axis('off');ax.set(xlim=(0,3),ylim=(0,2))
 for i,(u,v) in enumerate(blocks):
  x=i if i<3 else 5-i;y=int(i<3)
  color=[blue,teal,gold][x]
  ax.add_patch(FancyBboxPatch((x+.08,y+.18),.84,.64,boxstyle='round,pad=.018,rounding_size=.05',lw=.7,ec=color,fc=color+'0e'))
  ax.text(x+.5,y+.59,u,ha='center',va='center',weight='bold',size=6.5)
  ax.text(x+.5,y+.36,v,ha='center',va='center',size=6.2)
  if i==5:break
  start,end=(((x+.94,y+.5),(x+1.06,y+.5)) if i<2 else (((2.5,1.17),(2.5,.83)) if i==2 else ((x+.06,.5),(x-.06,.5))))
  ax.annotate('',end,start,arrowprops=dict(arrowstyle='-|>',color=navy,shrinkA=0,shrinkB=0,lw=.7,mutation_scale=6))
 save(key)
diagram('pipeline',[('Raw flows','211,043 rows'),('Unique rows','190,474 pairs'),('Split','80 : 20'),('Fit','152,379 rows'),('Evaluate','38,095 rows'),('Export','10 classes')])
diagram('stack',[('Browser','Angular'),('Web','Nginx :80'),('Policy','PHP 8.3'),('Inference','Gunicorn'),('Features','47 columns'),('Class scores','LightGBM')])
ax=plot(3.55,1.72);ax.axis('off')
for i,row in enumerate([['Input','A / N','A / N','B / S','C / D'],['Retained','A / N','—','B / S','C / D'],['Old output','A / N','B / N','C / S',''],['Corrected','A / N','B / S','C / D','']]):
 for j,t in enumerate(row):
  ax.text([.01,.34,.54,.74,.93][j],.86-.24*i,t,transform=ax.transAxes,ha='center' if j else 'left',weight='bold' if not j else 'normal',color=gold if i==2 and j in [2,3] else teal if i==3 else navy)
 ax.axhline(.97-.24*i,lw=.5,color='#98a7b4')
ax.set_ylim(0,1);save('alignment')
idx=np.arange(10);test=c.sum(1);train=np.array([a['train'][k] for k in a['classes']])
ax=plot(3.55,2.58);order=np.argsort(test)
ax.grid(False);ax.grid(axis='x',lw=.4)
ax.barh(idx,train[order]/1000,color=blue,label='Training');ax.barh(idx,test[order]/1000,left=train[order]/1000,color=gold,label='Test')
ax.set_yticks(idx,np.array(names)[order]);ax.legend(loc='lower right',frameon=False);ax.set_xlabel('Records (thousands)');save('counts')
ax=plot(3.55,2.42)
for i in idx:ax.plot([f(b)[i],f(c)[i]],[i,i],color='#a4afba',lw=1.4)
ax.scatter(f(b),idx,marker='s',s=16,color=gold,label='Tree');ax.scatter(f(c),idx,s=17,color=blue,label='LightGBM');ax.set_yticks(idx,names);ax.set_xlabel('Class F1 (%)');ax.legend(loc='upper left',frameon=False);save('compare')
for mat,name in [(c,'matrix'),(b,'baseline')]:
 ax=plot(5.9,3.05);ax.grid(False)
 z=mat.copy();np.fill_diagonal(z,0)
 ax.imshow(np.log1p(z),aspect='auto',vmin=0,vmax=np.log(142),cmap=LinearSegmentedColormap.from_list('err',['#f6f8fa','#ffddab','#be420f']))
 ax.set_xticks(idx,['Back.','DDoS','DoS','Inj.','MITM','Normal','Pass.','Rans.','Scan','XSS'])
 ax.set_yticks(idx,names);ax.xaxis.tick_top()
 for i in idx:
  for j in idx:
   if i==j:ax.add_patch(plt.Rectangle((j-.5,i-.5),1,1,color=navy))
   if mat[i,j]:ax.text(j,i,f'{mat[i,j]:,}',ha='center',va='center',color='white' if i==j or z[i,j]>=66 else '#152231',size=7)
 save(name)
ax=plot()
pairs=sorted([(c[i,j],names[i]+' → '+names[j]) for i in idx for j in idx if i!=j],reverse=True)[:8][::-1]
ax.grid(False);ax.barh(range(8),[v for v,k in pairs],color=[blue]*6+[gold]*2);ax.set_yticks(range(8),[k for v,k in pairs])
for i,(v,k) in enumerate(pairs):ax.text(v+1,i,str(v),va='center',size=7)
ax.set_xlim(0,85);ax.set_xlabel('Misclassified records');save('errors')
ax=plot(3.55,2.65)
fn=c[4].copy();fp=c[:,4].copy();fn[4]=fp[4]=0
ax.barh(idx,-fn,color=gold,label='Missed MITM');ax.barh(idx,fp,color=teal,label='False MITM')
ax.axvline(0,color=navy,lw=.7);ax.set_yticks(idx,names);ax.set_xticks(range(-20,26,5),[str(abs(i)) for i in range(-20,26,5)]);ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,1.15),ncol=2)
ax.set_xlabel('Number of records');save('mitm')
bins=np.array(a['bins'])
x,y=plot(7,2.35,2)
x.plot([.3,1],[.3,1],ls='--',color=grey,lw=1);x.plot(bins[:,2],bins[:,3],'o-',color=blue,ms=4)
x.set(xlabel='(a) Mean predicted probability',ylabel='Observed accuracy',xlim=(.3,1.03),ylim=(.15,1.04))
y.bar(range(7),bins[:,1],color=teal);y.set_yscale('log');y.set_xticks(range(7),['.3','.4','.5','.6','.7','.8','.9'])
for i,n in enumerate(bins[:,1]):y.text(i,n*1.18,f'{n:,.0f}',size=6.5,ha='center')
y.set_ylim(1,190000);y.set_ylabel('Records (log scale)');y.set_xlabel('(b) Lower bound of confidence bin');save('reliability')
x,y=plot(7,2.25,2);r=np.array(a['risk']);i=np.arange(8)
for ax in [x,y]:ax.set_xticks(i,['0','.50','.70','.80','.90','.95','.99','.999']);ax.set_xlabel('Minimum confidence')
x.plot(i,100*r[:,2]/r[:,1],'o-',color=blue,ms=4);x.set_ylabel('Accepted error rate (%)')
y.plot(i,100*r[:,1]/38095,'o-',color=blue,label='All flows',ms=4);y.plot(i,100*r[:,3]/208,'s--',color=gold,label='MITM',ms=4);y.set_ylim(0,105);y.legend(frameon=False);y.set_ylabel('Coverage (%)');save('risk')
ax=plot()
for k,color,label,marker in zip(json.loads((root/'latency.json').read_text()).values(),[blue,gold],['Local','Sydney'],['o-','s-']):
 ax.plot(range(1,31),k,marker,color=color,ms=2.3,lw=.9,label=label)
ax.set(xlabel='Request number after warm-up',ylabel='Elapsed time (ms)',ylim=(0,375));ax.legend(frameon=False,ncol=2,loc='center');save('latency')
s=json.loads((root/'sensitivity.json').read_text());g=np.array(s['grouped']);raw=np.array(s['raw'])
ax=plot(3.55,2.8)
for m,color,name,offset in [(raw,blue,'Raw fields',-.17),(g,gold,'Grouped',.17)]:
 ax.barh(idx+offset,f(m)-f(c),height=.31,color=color,label=name)
ax.axvline(0,color=navy,lw=.6);ax.set_yticks(idx,names);ax.set_xlabel('Change in F1 (percentage points)');ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,1.14),ncol=2)
save('sensitivity')
ax=plot(3.55,1.8)
for i,(v,k) in enumerate([(f(b).mean(),'Tree'),(f(c).mean(),'LightGBM')]):
 lo,hi=np.array(a['ci'])[:,1-i]*100
 ax.errorbar(v,i,xerr=[[v-lo],[hi-v]],fmt='o',color=[gold,blue][i],capsize=4)
 ax.text(v,i+.22,f'{v:.2f}%',ha='center',size=7)
ax.set_yticks([0,1],['Tree','LightGBM']);ax.set(xlim=(90.8,98),ylim=(-.5,1.6),xlabel='Macro-F1 (%)');save('intervals')

