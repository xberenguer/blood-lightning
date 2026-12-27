"""The paired internal-field test registered in INTERNAL.md."""
import numpy as np
from persistence_study import geometry,OUT,save,trail
from segments import orientations,grow
from tilt_check import measure

def simulate(case,h,seed,g):
    n=126 if h==200 else 256
    return grow(spheres=geometry(case),n=n,h=h,seed=seed,frames=orientations(n,seed),
                rotate=True,spacing=1000.,persistence=250.,gradient=g)

def divergence(t,ref):
    n=min(len(t.xyz),len(ref.xyz))
    diff=(t.parent[:n]!=ref.parent[:n])|(np.linalg.norm(t.xyz[:n]-ref.xyz[:n],axis=1)>1.e-6)
    indexes=np.flatnonzero(diff)
    return int(indexes[0]) if len(indexes) else (n if len(t.xyz)!=len(ref.xyz) else None)

def metrics(t,k):
    p=t.parent[:k]
    x=t.xyz[:k]
    q=t.charges(k)
    length=np.linalg.norm(x[1:]-x[p[1:]],axis=1).sum()
    deg=np.bincount(p[1:],minlength=k)+(np.arange(k)>0)
    hist=[[0]]
    seen=set()
    distances=[]
    for j,prev in enumerate(p[1:],1):
        hist.append(hist[prev]+[j])
        if prev and prev not in seen:
            d=trail(x,hist[-1])
            if d is not None:distances.append(d)
        seen.add(prev)
    return dict(nodes=k,length_m=length,charge_C=np.maximum(q,0).sum(),span_m=np.ptp(x[:,2]),
                forks_km=1000*(deg>=3).sum()/length if length else None,
                advance_m=np.mean(distances) if distances else None,local_deg=measure(t,k)['mean_265'],
                offset_V=abs(t.offsets[:k]).max())

def main():
    output=[]
    for h in (100,50,200):
        for case in (1,2,3):
            for seed in range(14610+case*100,14622+case*100):
                for g in (0,500,1000):
                    t=simulate(case,h,seed,g)
                    if g==0:ref=t
                    ds=np.linalg.norm(t.xyz[1:]-t.xyz[t.parent[1:]],axis=1).cumsum()
                    assert t.capped or t.nodes[-1,7]==0
                    base=dict(case=case,h=h,seed=seed,g=g,stopped=int(not t.capped),end=len(t.xyz),
                              max_V=max(abs(t.offsets)),difference=divergence(t,ref))
                    for total in ([10000,20000] if h==100 else [10000]):
                        j=ds.searchsorted(total)
                        hit=j<len(ds)
                        values=metrics(t,j+2) if hit else {k:None for k in (
                            'nodes','length_m','charge_C','span_m','forks_km','advance_m','local_deg','offset_V')}
                        output.append(dict(**base,target_m=total,hit=int(hit),**values))
            print('grid, case, total runs',h,case,sum(r['target_m']==10000 for r in output),flush=True)
    assert len(output)==432
    save(output,'internal-runs.csv')

if __name__=='__main__':main()
