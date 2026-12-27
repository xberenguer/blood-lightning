"""Matched changes to orientation and length in three charge configurations."""
import numpy as np
from persistence_study import GRIDS,OUT,summarize,geometry,BUDGET,save
from segments import orientations,grow

RULES=('fixed','rotate','length','both')

def seeds(case):
    start=13710+100*case
    return range(start,start+16)

def bends(xyz,parent):
    u=xyz[1:]-xyz[parent[1:]]
    lengths=np.linalg.norm(u,axis=1)
    unit=u/lengths[:,None]
    runs=np.zeros(len(xyz))
    selected=set()
    tip=[]
    for i,a in enumerate(parent[1:],1):
        runs[i]=lengths[i-1]
        if a:
            angle=np.degrees(np.arctan2(np.linalg.norm(np.cross(unit[i-1],unit[a-1])),unit[i-1]@unit[a-1]))
            if angle<5:runs[i]+=runs[a]
            if a not in selected:tip.append(angle)
        selected.add(a)
    return np.asarray(tip),runs.max()

def sample(case,seed,h,rule):
    n=BUDGET//h+2
    assert rule in RULES
    opts=dict(spheres=geometry(case),seed=seed,h=h,spacing=1000.,rotate=True,persistence=250.,n=n)
    frames=orientations(n,seed if rule in ('rotate','both') else None)
    ratio=1.35 if rule in ('length','both') else 0.
    t=grow(**opts,frames=frames,ratio=ratio)
    if rule=='fixed' and seed==seeds(case)[0]:
        ref=grow(**opts)
        for f in ('nodes','stats','history','counts'):np.testing.assert_array_equal(getattr(t,f),getattr(ref,f))
    row,x,p=summarize(t,case,seed,h,rule)
    angles,longest=bends(x,p)
    assert len(angles)==row['tips']
    if len(angles):
        np.testing.assert_allclose(np.mean(angles),row['turn_deg'],rtol=0.,atol=2.e-6)
        assert (angles<.1).mean()==row['straight']
    row.update(under5=(angles<5).mean() if len(angles) else np.nan,
               gentle=((angles>=5)&(angles<30)).mean() if len(angles) else np.nan,
               longest_m=longest)
    if ratio:
        d=np.linalg.norm(x[1:]-x[p[1:]],axis=1)
        np.testing.assert_allclose(d[p[1:]!=0],h*ratio,atol=1.e-8,rtol=0.)
    return row,x,p

def main():
    rows=[]
    for case in (1,2,3):
        for h in GRIDS:
            for rule in RULES:
                tests=[sample(case,s,h,rule)[0]for s in seeds(case)]
                rows.extend(tests)
                metrics='under5 gentle longest_m advance_m span_z_m positive_C'.split()
                print(case,h,rule,sum(r['hit']for r in tests),'reached, median under5, gentle, longest, advance, height, charge',
                      np.nanmedian([[r[k]for k in metrics]for r in tests],axis=0).round(4),flush=True)
    assert len(rows)==576
    save(rows,'directions-runs.csv')

if __name__=='__main__':main()
