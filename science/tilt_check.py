"""Compare sampled path shapes. This cannot reproduce the radio observations."""
import csv
import numpy as np
from leader import grow, EXE
from leader_study import setup

def angle(d):
    d=np.asarray(d,dtype=float)
    assert d.shape==(3,)
    if np.linalg.norm(d)<1e-8:return None
    return float(np.degrees(np.arctan2(np.hypot(*d[:2]),d[2])))

def clip(p):
    floor=p[0,2]+500
    ge=np.flatnonzero(p[:,2]>=floor)
    if not len(ge):return None
    j=ge[0]
    if p[j,2]==floor:return p[j:]
    start=p[j-1]+(p[j]-p[j-1])*((floor-p[j-1,2])/(p[j,2]-p[j-1,2]))
    return np.vstack((start,p[j:]))

def sample(p,gap):
    arc=np.r_[0.,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    count=min(14,int(arc[-1]/gap))
    if count<5:return count,None,None,0
    q=np.array([np.interp(gap*np.arange(count+1),arc,c) for c in p.T]).T
    local=[angle(x) for x in np.diff(q,axis=0)]
    end=angle(q[-1]-q[0])
    invalid=local.count(None)
    return count,end,None if invalid else float(np.mean(local)),invalid+int(end is None)

def measure(t,n):
    k=int(np.argmax(t.xyz[:n,2]))
    ids=[k]
    parent=t.parent
    while ids[-1]>0:ids.append(parent[ids[-1]])
    p=t.xyz[ids[::-1]]
    result=dict(top_m=p[-1,2],negative=int(t.field[k]<0),reached_500=int(p[-1,2]>=p[0,2]+500),
                upper_angle=None)
    path=clip(p) if result['negative'] else None
    if path is not None and path[-1,2]>path[0,2]:
        result['upper_angle']=angle(path[-1]-path[0])
    for gap in [200,265,350]:
        vals=(0,None,None,0) if path is None else sample(path,gap)
        for name,value in zip(['segments','end','mean','degenerate'],vals):
            result[f'{name}_{gap}']=value
    return result

def tests():
    p=np.array([[0.,0.,0.],[0.,0.,1000.],[0.,0.,5000.]])
    assert sample(clip(p),265)==(14,0.,0.,0)
    assert sample(clip(p[:2]),265)==(1,None,None,0)
    assert clip(p[:1]) is None
    p[:,1]=p[:,2]
    a=sample(clip(p),350)
    np.testing.assert_allclose(a,(14,45.,45.,0))
    assert angle([0,0,-1])==180.
    p=np.array([[0.,0.,z] for z in [0,100,0,800,1000]])
    assert sample(p,200)==(6,0.,None,1)
    print('PASS vertical, inclined, reversing, repeated and short cases')

def study():
    rows=[]
    for tag in ['pair','shift']:
        args=setup(tag)
        args['n']=256
        for seed in range(12910,12926):
            t=grow(**args,seed=seed)
            for cap in [96,256]:
                n=min(cap,len(t.xyz))
                rows.append(dict(case=tag,seed=seed,cap=cap,n=n,**measure(t,n)))
        for cap in [96,256]:
            r=[d for d in rows if d['case']==tag and d['cap']==cap]
            print(tag,cap,'top at least 500 m',sum(x['reached_500'] for x in r),'negative',sum(x['negative'] for x in r))
            for column in ['upper_angle','mean_200','mean_265','mean_350','end_265']:
                values=[x[column] for x in r if x[column] is not None]
                print(column,len(values),'of 16 min/median/max',np.percentile(values,[0,50,100]).round(2) if values else 'none',flush=True)
    with (EXE.parent/'leader-tilt.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

if __name__=='__main__':
    tests()
    study()
