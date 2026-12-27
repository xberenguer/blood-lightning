"""Paired branching study. See FORKS.md. Keep complete records even for early stops."""
from dataclasses import replace
import csv
import numpy as np
from leader import PAIR,EXE
from segments import grow
from radius_check import BUDGET

GRIDS=(50,100,200)
BASE=range(13210,13242)
SHIFT=range(13310,13326)
RULES=(0,-1,500,1000,2000)
ANGLES=(0.,22.5,45.)
OUT=EXE.parent

def configuration(seed,h,rule,angle):
    a=np.radians(0 if angle is None else angle)
    axis=np.array([np.cos(a),np.sin(a)])
    src=PAIR.copy()
    if angle is not None:src[1,:2]+=1000*axis
    return axis,dict(h=h,spheres=src,n=BUDGET//h+2,spacing=rule,seed=seed)

def crossing(seed,h,rule,angle=None):
    axis,opts=configuration(seed,h,rule,angle)
    t=grow(**opts)
    lengths=np.linalg.norm(t.xyz[1:]-t.xyz[t.parent[1:]],axis=1)
    j=lengths.cumsum().searchsorted(BUDGET)
    hit=j<len(lengths)
    n=int(j+2) if hit else len(t.xyz)
    assert not t.capped or n<len(t.xyz)
    p=replace(t,nodes=t.nodes[:n],history=t.history[:t.parts*n*(n-1)//2],stats=t.stats[:n],capped=False)
    s=p.summary()
    del s['capped']
    assert s['length_m']<BUDGET+np.sqrt(3)*h+1e-6
    assert abs(s['positive_C']+s['negative_C'])<1.e-10
    degree=np.zeros(n,dtype=int)
    side=np.zeros(n-1,dtype=bool)
    turns=[]
    parent=p.parent
    for i in range(1,n):
        a=parent[i]
        side[i-1]=degree[a]>=2
        if a>0:
            u=p.xyz[a]-p.xyz[parent[a]]
            v=p.xyz[i]-p.xyz[a]
            turns.append(np.degrees(np.arccos(np.clip((u@v)/(np.linalg.norm(u)*np.linalg.norm(v)),-1.,1.))))
        degree[a]+=1;degree[i]+=1
    assert np.sum(degree>=3)==s['forks']
    assert n==1 or np.sum(degree==1)==2+int(side.sum())
    ends,sides,e,l,prob,active=p.stats[:-1].T
    forced_end=(sides==0)
    forced_side=(ends==0)
    assert not np.any(forced_end&forced_side)
    assert not np.any(side&forced_end) and not np.any(~side&forced_side)
    both=~(forced_end|forced_side)
    if rule>0:
        np.testing.assert_allclose((prob*rule)[both],((1-prob)*e+prob*l)[both],rtol=1.e-11)
    if rule==-1:assert np.all(prob[both]==.25)
    xy=p.xyz[:,:2]
    span=np.linalg.norm(xy[:,None,:]-xy[None,:,:],axis=2).max()
    top=xy[np.argmax(p.xyz[:,2])]-xy[0]
    def rate(k):return float(k)*1000/s['length_m'] if s['length_m'] else 0.
    row=dict(case='aligned' if angle is None else 'shifted',azimuth='' if angle is None else angle,
        seed=seed,step_m=h,rule_m=rule,hit=int(hit),choices_at_end=int(p.nodes[-1,7]),**s,
        end_steps=int((~side).sum()),end_forced=int(forced_end.sum()),side_forced=int(forced_side.sum()),
        lateral=int(side.sum()),lateral_positive=int(np.count_nonzero(side&(p.field[1:]>0))),
        lateral_negative=int(np.count_nonzero(side&(p.field[1:]<0))),
        repeat_site=side.sum()-s['forks'],expected_lateral=prob.sum(),active_ends=int(p.stats[-1,5]),
        total_ends=int(np.sum(degree==1)),forks_km=rate(s['forks']),lateral_km=rate(side.sum()),
        horizontal_m=span,top_along_m=top@axis,top_cross_m=top@np.array([-axis[1],axis[0]]),
        turn_deg=np.mean(turns) if turns else '')
    return row,p

def save(rows,filename):
    with (OUT/filename).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def study():
    rows=[]
    for angles,rules,seeds in [([None],RULES,BASE),(ANGLES,(0,1000),SHIFT)]:
        for angle in angles:
            for rule in rules:
                for h in GRIDS:
                    group=[crossing(seed,h,rule,angle)[0] for seed in seeds]
                    rows.extend(group)
                    values=np.array([[r[k] for k in ['span_z_m','positive_C','forks_km','lateral_km','turn_deg']] for r in group])
                    print('azimuth',angle,'rule',rule,'grid',h,sum(r['hit'] for r in group),'reached, median height, charge, forks/km, side/km, turn',np.median(values,axis=0).round(4),flush=True)
    assert len(rows)==768
    save(rows,'forks-runs.csv')
if __name__=='__main__':study()
