"""Recompute Blood's conditional tip laws from dense segment potentials."""
import numpy as np
from frame_check import sources,basis,rot
from leader import PAIR,SEED
from leader_check import DIR
from segments import grow,pack,execute
from segments_check import verify
from forks_check import recalculate

def geometry(case):
    if case in (1,2):return sources(case)
    if case!=3:raise ValueError('Unknown test storm')
    s=PAIR.copy()
    s[:,:2]=[[410.,-680.],[-370.,980.]]
    return s

def tilt(weights,scores):
    # Newton solve on the normalized mean using its variance as derivative.
    # Safeguard with a bracket for nearly deterministic cases.
    w=weights/weights.sum()
    def law(x):
        u=w*np.exp(x*(scores-scores.max()))
        return u/u.sum()
    if w@scores>=0:return weights,0
    if law(12.)@scores<0:return weights.sum()*law(12.),2
    low,x,high=0.,1.,12.
    for _ in range(75):
        p=law(x)
        mean=p@scores
        if abs(mean)<2.e-14:break
        if mean>0:high=x
        else:low=x
        variance=p@((scores-mean)**2)
        step=x-mean/variance if variance>1.e-18 else low
        x=step if low<step<high else .5*(low+high)
    assert abs(p@scores)<1.e-11
    return p*weights.sum(),1

def transform(frame,local=None):
    direction=DIR@frame if local is None else local
    unit=direction/np.linalg.norm(direction,axis=-1,keepdims=True)
    def apply(t,i,w,lengths):
        used=set(t.parent[1:i+1])
        counts=np.zeros(3,int)
        if t.persistence:
            for m in range(1,i+1):
                if m in used:continue
                here=slice(m*26,(m+1)*26)
                block=w[here]
                allowed=block>0
                if not allowed.any():continue
                delta=t.xyz[m]-t.xyz[t.parent[m]]
                d=np.linalg.norm(delta)
                lag=.5*(d+lengths[here][allowed])
                vectors=unit if local is None else unit[m]
                scores=vectors[allowed]@(delta/d)-np.exp(-lag/t.persistence)
                total=block.sum()
                block[allowed],state=tilt(block[allowed],scores)
                np.testing.assert_allclose(block.sum(),total,rtol=1.e-12)
                counts[state]+=1
        np.testing.assert_array_equal(counts,t.counts[i])
        return recalculate(t,i,w,lengths)
    return apply

def main():
    paths=0
    counts=np.zeros(3)
    errors=[]
    for case,h,scale in [(1,50,250.),(2,100,250.),(3,200,500.),(2,50,1.e8),(1,200,0.)]:
        src=geometry(case)
        tape=np.random.default_rng(13600+case).random(63)
        opt=dict(n=64,h=h,tape=tape,spacing=1000.,rotate=True)
        t=grow(**opt,persistence=scale,spheres=src)
        axes=basis(src)
        err=verify(t,src,tape,h=h,transform=transform(axes),basis=axes)
        assert t.capped
        counts+=t.counts.sum(axis=0)
        errors.append(err)
        paths+=len(t.xyz)-1
        baseline=grow(**opt,spheres=src)
        disabled=grow(**opt,spheres=src,persistence=0.)
        for k in ('nodes','stats','history'):np.testing.assert_array_equal(getattr(disabled,k),getattr(baseline,k))
        np.testing.assert_array_equal(t.xyz[:2],baseline.xyz[:2])
        for angle,mult,offset in [(37.,1.,[0,0,0]),(121.7,-1.,[0,0,0]),(0.,2.,[0,0,0]),(0.,1.,[151.,-393.,0.])]:
            s=src.copy();s[:,:3]=s[:,:3]@rot(angle)+offset;s[:,4]*=mult
            alt=grow(**opt,persistence=scale,spheres=s,start=SEED+offset,threshold=abs(mult)*80000.)
            np.testing.assert_array_equal(alt.parent,t.parent)
            np.testing.assert_array_equal(alt.counts,t.counts)
            np.testing.assert_allclose((alt.xyz-offset)@rot(-angle),t.xyz,rtol=0.,atol=1.e-7)
            np.testing.assert_allclose(alt.history,t.history*mult,rtol=1.e-8,atol=1.e-11)
            np.testing.assert_allclose(alt.field,t.field*mult,rtol=1.e-8,atol=1.e-5)
    assert np.all(counts>0)
    print('Dense solves checked',paths,'choices, states',counts.astype(int),'maximum relative charge error and imbalance',np.max(errors,axis=0))
    args=dict(spacing=1000.,rotate=True,n=8)
    dead=grow(**args,persistence=250.,threshold=250000.)
    assert len(dead.xyz)==1 and not dead.capped and not dead.counts.any()
    buf=pack(**args,persistence=250.)
    for body in [pack(**args,persistence=p)for p in [-1.,np.nan,np.inf,1.e9]]+[buf[:80],buf[:87],buf[:-1]]:
        try:execute(body)
        except ValueError:pass
        else:raise AssertionError('Invalid request')
    print('PASS control identity, eligibility, rotations, polarity, scaling, translation, blocked seed, seven rejections')

if __name__=='__main__':main()
