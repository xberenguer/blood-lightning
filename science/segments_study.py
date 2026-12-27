"""First whole-link crossings of 10 km branch length. See SEGMENTS.md."""
import csv
from dataclasses import replace
import numpy as np
from leader import grow as point,EXE
from segments import grow as line
from radius_check import BUDGET
SEEDS=range(13010,13026)
STEPS=(50,100,200)
MODES=('scaled','fixed','line1','line2','line4')
METRICS=('span_z_m','positive_C','forks')

def crossing(seed,h,mode):
    opts=dict(n=BUDGET//h+2,seed=seed,h=h)
    parts=0
    if mode.startswith('line'):
        parts=int(mode[-1])
        r=1.
        t=line(parts=parts,radius=r,**opts)
    else:
        r=.35*h if mode=='scaled' else 20.
        t=point(scale=r/h,**opts)
    lengths=np.linalg.norm(t.xyz[1:]-t.xyz[t.parent[1:]],axis=1)
    j=lengths.cumsum().searchsorted(BUDGET)
    hit=j<len(lengths)
    n=int(j+2) if hit else len(t.xyz)
    assert not t.capped or n<len(t.xyz)
    end=parts*n*(n-1)//2 if parts else n*(n+1)//2
    p=replace(t,nodes=t.nodes[:n],history=t.history[:end],capped=False)
    s=p.summary()
    del s['capped']
    assert s['length_m']<BUDGET+h*np.sqrt(3)+1.e-6
    assert abs(s['positive_C']+s['negative_C'])<1.e-10
    row=dict(mode=mode,seed=seed,step_m=h,parts=parts,radius_m=r,hit=int(hit),
             choices=int(t.nodes[n-1,7]),**s)
    return row,p

def study():
    rows=[];results={}
    for mode in MODES:
        for h in STEPS:
            if mode=='line4' and h<100:continue
            group=[crossing(seed,h,mode)[0] for seed in SEEDS]
            rows.extend(group)
            arr=np.array([[r[k] for k in METRICS] for r in group])
            results[mode,h]=arr
            print(mode,h,sum(r['hit']for r in group),'of 16, growing',sum(r['choices']>0 for r in group),
                  'length',round(np.median([r['length_m'] for r in group]),2),'span charge forks',np.median(arr,axis=0).round(4),flush=True)
    print('Paired median absolute difference 200 vs 50. Absolute relative median changes 50 vs 100 (% of 100)')
    for mode in ['scaled','fixed','line1','line2','mixed']:
        a,b,c=[results['line'+str(h//50) if mode=='mixed' else mode,h] for h in STEPS]
        diff=np.median(abs(c-a),axis=0)
        print(mode,diff.round(4),np.round(100*abs(np.median(a,axis=0)/np.median(b,axis=0)-1),2))
    with (EXE.parent/'segment-study.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
if __name__=='__main__':study()
