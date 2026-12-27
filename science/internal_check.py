"""Check signed potential histories, midpoint equations and selected fields."""
import numpy as np
from direction_check import geometry,rot,basis,offsets,permission,transform,verify
from segments import grow,orientations,pack,execute
from segments_check import elements
from wire_check import mean_kernel,K4

def check():
    errors=[]
    decisions=0
    worst=0.
    for case,h,parts in [(1,50.,1),(2,100.,2),(3,200.,4)]:
        n=33
        seed=14700+case
        src=geometry(case)
        tape=np.random.default_rng(seed).random(n-1)
        opts=dict(tape=tape,n=n,h=h,parts=parts,rotate=True,persistence=250.,spacing=1000.,frames=orientations(n,seed))
        ref=grow(**opts,spheres=src)
        axes=basis(src)
        local=offsets(opts['frames'],axes)
        for gradient in (0.,500.,1000.):
            t=grow(**opts,spheres=src,gradient=gradient)
            assert t.capped and t.gradient==gradient
            if gradient==0.:
                assert np.all(t.offsets==0.)
                for name in ('nodes','history','stats','counts'):
                    np.testing.assert_array_equal(getattr(t,name),getattr(ref,name))
            else:assert np.max(abs(t.offsets))>0
            errors.append(verify(t,src,tape,h=h,transform=transform(axes,local),local=local,permission=permission,gradient=gradient))
            decisions+=len(t.xyz)-1
            rows=elements(t,src)
            mid=(rows[:,:3]+rows[:,3:6])/2
            mat=mean_kernel(mid,rows,rows[:,6],True)
            for k in range(2,n+1):
                length=parts*(k-1)
                actual=rows[:length,7]+mat[:length,:length]@(t.charges(k)/K4)
                nodes=t.potentials(k)
                u=(np.arange(parts)+.5)/parts
                expected=(nodes[1:,None]*u+nodes[t.parent[1:k],None]*(1-u)).ravel()
                worst=max(worst,float(np.max(abs(actual-expected))))
                np.testing.assert_allclose(actual,expected,atol=2.e-5,rtol=1.e-11)
            for theta,factor in ((0.,-1.),(0.,2.),(47.,1.)):
                s=src.copy();s[:,:3]=s[:,:3]@rot(theta);s[:,4]*=factor
                z=grow(**opts,spheres=s,gradient=gradient*abs(factor),threshold=80000.*abs(factor))
                np.testing.assert_array_equal(z.parent,t.parent)
                np.testing.assert_allclose(z.xyz@rot(-theta),t.xyz,atol=1.e-7,rtol=0.)
                np.testing.assert_allclose(z.offsets,factor*t.offsets,atol=1.e-7,rtol=1.e-11)
                np.testing.assert_allclose(z.history,factor*t.history,atol=1.e-11,rtol=1.e-8)
        bad=[pack(**opts,gradient=q) for q in (-1.,1.e6+1.,np.inf,np.nan)]
        data=pack(**opts,gradient=500.)
        for message in bad+[data[:m]for m in (64,96,100,-1,-32)]:
            try:execute(message)
            except ValueError:continue
            raise AssertionError('bad request accepted')
        try:pack(**{**opts,'frames':opts['frames'][:-1]},gradient=500.)
        except ValueError:pass
        else:raise AssertionError('short frame list')
        s=src.copy();s[:,4]=0.
        z=grow(**opts,spheres=s,gradient=500.)
        assert not z.capped and len(z.xyz)==1 and z.offsets[0]==0
    print('PASS decisions',decisions,'worst relative charge and imbalance',np.max(errors,axis=0))
    print('PASS all midpoint potential histories, maximum absolute discrepancy in V',worst)
    print('PASS exact zero limit, polarity, scaling, rotation, zero field and 30 invalid requests')

if __name__=='__main__':check()
