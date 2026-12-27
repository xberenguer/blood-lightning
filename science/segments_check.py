"""Replay candidate weights in SI with log-distance integrals and dense solves."""
import numpy as np
from leader import PAIR,SEED
from leader_check import DIR
from clouds import analytic
from segments import grow,pack,execute
from wire_check import dense,mean_kernel,K4

def elements(t,sources,radius=1.,ambient=0.):
    before=t.xyz[t.parent[1:]]
    step=(t.xyz[1:]-before)/t.parts
    start=(before[:,None,:]+step[:,None,:]*np.arange(t.parts)[None,:,None]).reshape(-1,3)
    end=start+np.repeat(step,t.parts,axis=0)
    phi=analytic((.5*(start+end)).T,sources,ambient)[0]
    return np.c_[start,end,np.full(len(start),radius),phi]

def verify(t,sources,tape,h=100.,threshold=80000.,radius=1.,transform=None,basis=None,local=None,permission=None,gradient=None):
    xyz=t.xyz
    assert len(np.unique(xyz,axis=0))==len(xyz)
    directions=DIR if basis is None else DIR@basis
    if local is None:
        ends=(xyz[:,None,:]+directions[None,:,:]*h).reshape(-1,3)
        lengths=np.tile(np.linalg.norm(DIR,axis=1)*h,len(xyz))
    else:
        assert local.shape==(len(xyz),26,3) and permission is not None
        ends=(xyz[:,None,:]+local*h).reshape(-1,3)
        lengths=np.linalg.norm(local.reshape(-1,3),axis=1)*h
    centers=np.repeat(xyz,26,axis=0)+ends
    bg=analytic(ends.T,sources,0.)[0]
    np.testing.assert_allclose(t.nodes[:,3],analytic(xyz.T,sources,0.)[0],atol=1e-5,rtol=1e-10)
    panels=elements(t,sources,radius)
    if gradient is not None:
        # Independently accumulate voltage increments by summing every
        # ancestor, then interpolate the offsets between endpoints.
        delta=-np.sign(t.field[1:])*gradient*np.linalg.norm(xyz[1:]-xyz[t.parent[1:]],axis=1)
        phi=np.zeros(len(xyz))
        for k in range(1,len(xyz)):
            j=k
            while j:
                phi[k]+=delta[j-1]
                j=t.parent[j]
        np.testing.assert_allclose(t.offsets,phi,rtol=1.e-12,atol=1.e-7)
        u=(np.arange(t.parts)+.5)/t.parts
        offsets=(phi[1:,None]*u+phi[t.parent[1:],None]*(1-u)).ravel()
        panels[:,7]-=offsets
    response=mean_kernel(ends,panels,np.full(len(ends),radius),True)
    possible=ends[:,2]>=h
    err=[]
    for i in range(len(xyz)):
        prev=i*t.parts
        if i:
            v,q=dense(panels[:prev],True)
            charges=t.charges(i+1)
            scale=max(np.linalg.norm(q),1e-11)
            rel=np.linalg.norm(q-charges)/scale
            neutral=abs(charges.sum())/max(abs(charges).sum(),1e-11)
            assert rel<1.e-9 and neutral<1.e-10,(i,rel,neutral)
            err.append((rel,neutral))
            if permission is None:
                possible&=np.linalg.norm(centers-xyz[i]-xyz[t.parent[i]],axis=1)>.5*h
            else:
                possible&=permission(t,ends,i,h)
        else:
            v=t.nodes[0,3];q=np.array([])
            assert t.parent[0]==-1 and t.charges(1).size==0
        np.testing.assert_allclose(v,t.nodes[i,6],atol=1.e-5,rtol=1.e-10)
        if i+1==len(xyz) and t.capped:
            assert t.nodes[i,7]==-1
            break
        possible&=np.linalg.norm(ends-xyz[i],axis=1)>.5*h
        n=26*(i+1)
        origin=v if gradient is None else v+np.repeat(phi[:i+1],26)
        field=(origin-bg[:n]-response[:n,:prev]@(q/K4))/lengths[:n]
        weights=possible[:n]*np.maximum(0,abs(field)-threshold)
        assert t.nodes[i,7]==np.count_nonzero(weights),(t.nodes[i,7],np.count_nonzero(weights))
        if transform is not None:weights=transform(t,i,weights,lengths[:n])
        np.testing.assert_allclose(t.nodes[i,8],weights.sum(),atol=1e-8,rtol=1e-10)
        if i+1==len(xyz):
            assert not weights.any()
            break
        j=np.searchsorted(weights.cumsum(),weights.sum()*tape[i],side='right')
        assert j//26==t.parent[i+1] and np.linalg.norm(ends[j]-xyz[i+1])<1.e-7
        np.testing.assert_allclose(field[j],t.field[i+1],rtol=1e-9,atol=1e-8)
    return np.max(err,axis=0) if err else [0.,0.]

def main():
    tape=np.random.default_rng(13370).random(63)
    shift=PAIR.copy();shift[1,0]=1000.
    for part,src in [(1,PAIR),(2,PAIR),(4,shift)]:
        t=grow(parts=part,n=64,spheres=src,tape=tape)
        assert t.capped and t.summary()['forks']>0
        err=verify(t,src,tape)
        print('SGM1 elements/link',part,'nodes',len(t.xyz),'max relative charge, imbalance',*err)
        opts=dict(parts=part,n=64,tape=tape)
        other=grow(**opts,spheres=src)
        np.testing.assert_array_equal(t.nodes,other.nodes)
        np.testing.assert_array_equal(t.history,other.history)
        for factor in (-1.,2.):
            change=src.copy();change[:,4]*=factor
            other=grow(**opts,spheres=change,threshold=80000.*abs(factor))
            np.testing.assert_array_equal(t.xyz,other.xyz)
            np.testing.assert_array_equal(t.parent,other.parent)
            np.testing.assert_allclose(t.history*factor,other.history,atol=1e-11,rtol=1e-10)
            np.testing.assert_allclose(t.field*factor,other.field,atol=1e-8,rtol=1e-9)
        delta=np.array([-400.,950.,0.])
        moved=src.copy();moved[:,:3]+=delta
        other=grow(**opts,spheres=moved,start=SEED+delta)
        np.testing.assert_array_equal(t.xyz+delta,other.xyz)
        np.testing.assert_array_equal(t.history,other.history)
    t=grow(threshold=160000.,n=64,tape=tape)
    assert not t.capped and len(t.xyz)==1
    verify(t,PAIR,tape,threshold=160000.)
    a=pack()
    for payload in [a[:63],a[:66],a[:-1],pack(parts=3),pack(parts=0),pack(parts=4,n=130),
                    pack(radius=0.),pack(radius=13.),pack(radius=np.nan),pack(ambient=np.inf),
                    pack(start=[0.,0.,10.]),pack(tape=np.ones(95)),pack(h=0.)]:
        try:execute(payload)
        except ValueError:pass
        else:raise AssertionError('Accepted bad request')
    print('PASS 189 choices, reversal, scaling, translation, blocked seed and 13 invalid requests')
if __name__=='__main__':main()
