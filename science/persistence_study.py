"""Measure a fixed physical length on paired trees. See PERSISTENCE.md."""
from pathlib import Path
import numpy as np
from persistence_check import geometry
from segments import grow
from forks_study import save
from radius_check import BUDGET

OUT=Path(__file__).resolve().parent/'out'
RULES=('field','steps','metres')
GRIDS=(50,100,200)

def seeds(case):
    start=13710 if case==3 else 13610
    return range(start,start+24)

def trail(xyz,path):
    # Interpolate at exactly 1 km from the growing endpoint.
    line=xyz[path[::-1]]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    if arc[-1]<1000.-1.e-8:return None
    tail=np.array([np.interp(1000.,arc,v) for v in line.T])
    return np.linalg.norm(line[0]-tail)

def sample(case,seed,h,rule):
    scale=dict(field=None,steps=2.5*h,metres=250.)[rule]
    t=grow(spheres=geometry(case),seed=seed,h=h,spacing=1000.,rotate=True,persistence=scale,n=BUDGET//h+2)
    return summarize(t,case,seed,h,rule)

def summarize(t,case,seed,h,rule):
    scale=getattr(t,"persistence",0.)
    p=t.parent
    xyz=t.xyz
    links=xyz[1:]-xyz[p[1:]]
    ds=np.linalg.norm(links,axis=1)
    j=ds.cumsum().searchsorted(BUDGET)
    hit=j<len(links)
    n=int(j+2) if hit else len(xyz)
    assert hit or not t.capped
    total=ds[:n-1].sum()
    assert total<BUDGET+np.sqrt(3.)*h+1.e-6
    paths={0:[0]}
    used=set()
    angles=[]
    advances=[]
    for i in range(1,n):
        a=p[i]
        paths[i]=paths[a]+[i]
        if a and a not in used:
            c=(links[i-1]@links[a-1])/(ds[i-1]*ds[a-1])
            angles.append(np.degrees(np.arccos(np.clip(c,-1.,1.))))
            d=trail(xyz,paths[i])
            if d is not None:advances.append(d)
        used.add(a)
    active=np.bincount(p[1:n],minlength=n)+(np.arange(n)>0)
    forks=int(np.sum(active>=3))
    q=t.charges(n)
    assert abs(q.sum())<1.e-9
    state=t.counts[:n-1].sum(axis=0).astype(int) if scale else np.zeros(3,int)
    if scale:
        assert np.all(t.counts[:n-1].sum(axis=1)<=t.stats[:n-1,5])
    row=dict(case=case,seed=seed,h=h,rule=rule,hit=int(hit),nodes=n,length_m=total,link_m=total/(n-1) if n>1 else 0.,
             span_z_m=np.ptp(xyz[:n,2]),positive_C=q[q>0].sum(),forks_km=1000*forks/total if total else 0.,
             tips=len(angles),eligible=len(advances),turn_deg=np.mean(angles) if angles else np.nan,
             straight=np.mean(np.array(angles)<.1) if angles else np.nan,
             advance_m=np.mean(advances) if advances else np.nan,
             aligned=state[0],solved=state[1],capped=state[2],cap_fraction=state[2]/state.sum() if state.sum() else '')
    return row,xyz[:n],p[:n]

def main():
    rows=[]
    for case in (1,2,3):
        for h in GRIDS:
            control={}
            for rule in RULES:
                group=[]
                for seed in seeds(case):
                    r,x,p=sample(case,seed,h,rule)
                    if h==100 and rule=='steps':control[seed]=(r,x,p)
                    if h==100 and rule=='metres':
                        a,y,q=control[seed]
                        assert dict(a,rule=rule)==r and np.array_equal(x,y) and np.array_equal(p,q)
                    group.append(r)
                rows.extend(group)
                fields='advance_m span_z_m positive_C forks_km turn_deg straight'.split()
                print(case,h,rule,'reached',sum(r['hit']for r in group),'missing',sum(not r['eligible']for r in group),
                      'median advance, height, charge, forks/km, turn, straight',
                      np.round([np.nanmedian([r[k]for r in group]) for k in fields],4),flush=True)
    assert len(rows)==648
    save(rows,'persistence-runs.csv')

if __name__=='__main__':main()
