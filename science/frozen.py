"""Fixed geometry, independent electrical refinement. See FROZEN.md."""
from dataclasses import replace
import csv
import numpy as np
from leader_check import DIR
from leader import PAIR,EXE
from segments import grow
from segments_check import elements
from wire_check import mean_kernel,K4
from wire import solve
from clouds import analytic

def targets(t):
    # Coordinates are exact integer multiples of 100 m in this experiment.
    xyz=t.xyz
    occupied={tuple(v) for v in xyz}
    mids={tuple(a+b) for a,b in zip(xyz[1:],xyz[t.parent[1:]])}
    candidates=[]
    for i,a in enumerate(xyz):
        for d in DIR:
            b=a+100*d
            if b[2]>=100 and tuple(b) not in occupied and tuple(a+b) not in mids:
                candidates.append((i,*b,np.linalg.norm(b-a)))
    a=np.array(candidates)
    return a,analytic(a[:,1:4].T,PAIR,0.)[0]

def law(t,parts,data,quantile):
    rows=elements(replace(t,parts=parts),PAIR)
    v,q=solve(rows,ground=True)
    if parts==2:
        np.testing.assert_allclose(q,t.charges(65),atol=1.e-12,rtol=1.e-9)
        np.testing.assert_allclose(v,t.nodes[64,6],atol=1.e-5,rtol=1.e-10)
    possible,background=data
    effects=[]
    for start in range(0,len(possible),64):
        block=possible[start:start+64,1:4]
        effects.append(mean_kernel(block,rows,np.ones(len(block)),True)@(q/K4))
    field=(v-background-np.concatenate(effects))/possible[:,4]
    w=np.maximum(0,abs(field)-80000)
    assert w.sum()>0,'No eligible link'
    if parts==2:
        assert np.count_nonzero(w)==t.nodes[64,7]
        np.testing.assert_allclose(w.sum(),t.nodes[64,8],rtol=1.e-10)
    j=np.searchsorted(w.cumsum(),quantile*w.sum(),side='right')
    return w/w.sum(),j,q[q>0].sum(),q.reshape(64,parts).sum(axis=1)

def evaluate(seed):
    tape=np.random.default_rng(seed).random(65)
    run=grow(n=66,parts=2,tape=tape)
    assert run.capped and len(run.xyz)==66
    t=replace(run,nodes=run.nodes[:65],history=run.history[:64*65],capped=False)
    data=targets(t)
    paths={p:law(t,p,data,tape[-1]) for p in (1,2,4,8)}
    p0,j0,q0,e0=paths[8]
    assert np.array_equal(data[0][paths[2][1],:4],np.r_[run.parent[65],run.xyz[65]])
    for parts,(prob,j,pos,edges) in paths.items():
        yield dict(seed=seed,parts=parts,positive_C=pos,positive_rel=abs(pos/q0-1),
                   edge_rel=np.linalg.norm(edges-e0)/np.linalg.norm(e0),
                   variation=.5*np.abs(prob-p0).sum(),same_candidate=int(j==j0),
                   candidate=j,choices=np.count_nonzero(prob))

def study():
    rows=[]
    for seed in range(13110,13126):rows.extend(evaluate(seed))
    with (EXE.parent/'wire-frozen.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for parts in [1,2,4]:
        group=[r for r in rows if r['parts']==parts]
        differences=np.array([[r[k] for k in ('positive_rel','edge_rel','variation')] for r in group])
        med=np.median(differences,axis=0)
        print('parts',parts,'median % (charge, edge, variation)',(100*med).round(5),
              'worst %',(100*differences.max(axis=0)).round(5),
              'same link',sum(r['same_candidate'] for r in group),'/ 16')
        if parts==4:print('Four-part numerical target', 'pass' if max(med[[0,2]])<.01 else 'fail')
if __name__=='__main__':study()
