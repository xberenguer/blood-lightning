"""Independent link selection from the dense wire calculation."""
import numpy as np
from leader import PAIR,SEED
from segments import pack,grow,execute
from segments_check import verify

def recalculate(t,i,weights,lengths):
    degrees=np.bincount(t.parent[1:i+1],minlength=i+1)+(np.arange(i+1)>0)
    sides=np.repeat(degrees>=2,26)
    ends=~sides
    endsums=weights[ends].sum()
    sidesums=weights[sides].sum()
    active=np.count_nonzero((weights.reshape(-1,26).sum(axis=1)>0)&(degrees<2))
    e=np.average(lengths[ends],weights=weights[ends]) if endsums else 0.
    s=np.average(lengths[sides],weights=weights[sides]) if sidesums else 0.
    if not sidesums:p=0.
    elif not endsums:p=1.
    elif t.spacing<0:p=.25
    elif t.spacing==0:p=sidesums/(sidesums+endsums)
    else:
        # Determine class mixture independently through a 2x2 system.
        p=np.linalg.solve([[1.,1.],[e,s-t.spacing]],[1.,0.])[1]
        assert 0<p<1
        np.testing.assert_allclose(p*t.spacing,(1-p)*e+p*s,rtol=1e-12)
    np.testing.assert_allclose(t.stats[i],[endsums,sidesums,e,s,p,active],rtol=1e-9,atol=1e-8)
    if t.spacing and endsums and sidesums:
        weights[sides]*=p/sidesums
        weights[ends]*=(1-p)/endsums
    return weights

def main():
    tape=np.random.default_rng(13209).random(63)
    shift=PAIR.copy();shift[1,:2]=[900.,400.]
    for spacing,src in [(0,PAIR),(-1,shift),(500,PAIR),(1000,shift),(2000,PAIR)]:
        opts=dict(n=64,tape=tape,spacing=spacing)
        t=grow(**opts,spheres=src)
        err=verify(t,src,tape,transform=recalculate)
        print('spacing',spacing,'nodes',len(t.xyz),'max charge error and imbalance',*err)
        assert t.capped and t.stats[0,4]==0 and t.stats[1,4]==0
        assert np.any((t.stats[:,4]>0)&(t.stats[:,4]<1))
        other=grow(**opts,spheres=src)
        np.testing.assert_array_equal(t.stats,other.stats)
        np.testing.assert_array_equal(t.history,other.history)
        if spacing==0:
            control=grow(n=64,tape=tape)
            np.testing.assert_array_equal(t.nodes,control.nodes)
            np.testing.assert_array_equal(t.history,control.history)
        for k in [-1.,2.]:
            scaled=src.copy();scaled[:,4]*=k
            alt=grow(**opts,spheres=scaled,threshold=abs(k)*80000.)
            np.testing.assert_array_equal(t.xyz,alt.xyz)
            np.testing.assert_array_equal(t.parent,alt.parent)
            np.testing.assert_allclose(t.history*k,alt.history,rtol=1e-9,atol=1e-11)
            np.testing.assert_allclose(t.field*k,alt.field,rtol=1e-9,atol=1e-8)
        delta=np.array([200.,-500.,0.])
        moved=src.copy();moved[:,:3]+=delta
        alt=grow(**opts,spheres=moved,start=SEED+delta)
        np.testing.assert_array_equal(t.xyz+delta,alt.xyz)
        np.testing.assert_array_equal(t.history,alt.history)
    blocked=grow(spacing=1000.,threshold=160000.,n=64,tape=tape)
    assert not blocked.capped and len(blocked.xyz)==1
    verify(blocked,PAIR,tape,threshold=160000.,transform=recalculate)
    bad=[pack(spacing=x) for x in (-2.,-.5,1.,173.,np.nan,np.inf,1e9)]
    buf=pack(spacing=1000.)
    bad.extend([buf[:72],buf[:79],buf[:-1],pack(spacing=500.,parts=3)])
    for body in bad:
        try:execute(body)
        except ValueError:pass
        else:raise AssertionError('Invalid spacing accepted')
    print('PASS 315 choices, rate identity, seed, fallback, translation, polarity, scaling, unchanged control and 11 rejections')

if __name__=='__main__':main()
