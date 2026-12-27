"""Use whole-link first crossings to control summed length. See RADIUS.md."""
import csv
import numpy as np
from leader import EXE, grow, Tree

BUDGET=10000

def measure(seed,h,mode):
    radius=20.0 if mode=='fixed' else h*.35
    t=grow(seed=seed,h=h,n=BUDGET//h+2,scale=radius/h)
    lengths=np.linalg.norm(t.xyz[1:]-t.xyz[t.parent[1:]],axis=1)
    distance=lengths.cumsum()
    j=distance.searchsorted(BUDGET)
    hit=j<len(distance)
    n=int(j+2) if hit else len(t.nodes)
    assert not t.capped or n<len(t.nodes)
    prefix=Tree(t.nodes[:n],t.history[:n*(n+1)//2],False)
    s=prefix.summary()
    del s['capped']
    assert s['length_m']<BUDGET+np.sqrt(3)*h+1e-6
    assert abs(s['positive_C']+s['negative_C'])<1e-10
    return dict(mode=mode,seed=seed,step_m=h,radius_m=radius,hit=int(hit),
                choices=int(t.nodes[n-1,7]),**s)

def main():
    rows=[]
    for mode in ('scaled','fixed'):
        results={}
        for h in [50,100,200]:
            part=[measure(seed,h,mode) for seed in range(12810,12826)]
            rows.extend(part)
            results[h]=np.array([[r[k] for k in ('length_m','span_z_m','forks','positive_C')] for r in part])
            print(mode,h,'crossings',sum(q['hit'] for q in part),'still growing',sum(q['choices']>0 for q in part),
                  'median length, span, forks, positive C',np.median(results[h],axis=0).round(3),flush=True)
        delta=results[200]-results[50]
        print(mode,'coarse taller',sum(delta[:,1]>0),'of 16. 200 m minus 50 m min/median/max')
        print(np.percentile(delta,[0,50,100],axis=0).round(3))
    with (EXE.parent/'leader-radius.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':main()
