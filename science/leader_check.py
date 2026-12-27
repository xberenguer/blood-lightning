"""Direct solve, link replay, charge and symmetry checks independent of Blood."""
import csv
import itertools
import numpy as np
from leader import grow,run,request,PAIR,SEED,EPS0,EXE
from clouds import analytic

DIR=np.array(list(itertools.product([-1.,0.,1.],repeat=3)))[:,::-1]
DIR=DIR[(DIR!=0).any(axis=1)]

def matrix(a,b,self_radius):
    d=np.linalg.norm(a[:,None,:]-b[None,:,:],axis=-1)
    r=np.linalg.norm(a[:,None,:]-b[None,:,:]*[1,1,-1],axis=-1)
    return (1/np.where(d==0,self_radius,d)-1/r)/(4*np.pi*EPS0)

def verify(tree,tape,sources=PAIR,h=100.,scale=.35,threshold=80000.,ambient=0.):
    n=len(tree.nodes)
    xyz=tree.xyz
    assert len(np.unique(xyz,axis=0))==n and np.all(xyz[:,2]>=h)
    assert tree.parent[0]==-1 and np.array_equal(xyz[0],SEED)
    bg=analytic(xyz.T,sources,ambient)[0]
    np.testing.assert_allclose(bg,tree.nodes[:,3],rtol=1e-12,atol=1e-6)
    K=matrix(xyz,xyz,h*scale)
    trial_xyz=(xyz[:,None,:]+h*DIR[None,:,:]).reshape(-1,3)
    dest_bg=analytic(trial_xyz.T,sources,ambient)[0]
    potential=matrix(trial_xyz,xyz,h*scale)
    length=h*np.linalg.norm(DIR,axis=1)
    metrics=[]
    for i in range(1,n+1):
        # Full dense system in physical units, independent of incremental factorization.
        A=np.zeros((i+1,i+1))
        A[:i,:i]=K[:i,:i];A[:i,i]=-1;A[i,:i]=1
        solved=np.linalg.solve(A,np.r_[-bg[:i],0])
        q=tree.charges(i);v=tree.nodes[i-1,6]
        err=np.linalg.norm(solved[:-1]-q)/max(np.linalg.norm(solved[:-1]),1.e-12)
        neutral=abs(q.sum())/max(abs(q).sum(),1.e-12)
        volts=max(abs(bg[:i]+K[:i,:i]@q-v))/max(1.,max(abs(bg[:i])))
        assert err<1e-9 and neutral<1e-10 and volts<1e-9,(i,err,neutral,volts)
        np.testing.assert_allclose(v,solved[-1],rtol=1e-10,atol=1e-6)
        metrics.append([err,neutral,volts])
        if i==n and tree.capped:
            assert tree.nodes[i-1,7]==-1
            continue
        end=26*i
        pts=trial_xyz[:end]
        occupied={tuple(p) for p in xyz[:i]}
        usable=np.array([tuple(p) not in occupied and p[2]>=h for p in pts])
        field=(solved[-1]-dest_bg[:end]-potential[:end,:i]@solved[:-1])/np.tile(length,i)
        weights=np.maximum(abs(field)-threshold,0)*usable
        assert (weights>0).sum()==tree.nodes[i-1,7]
        np.testing.assert_allclose(weights.sum(),tree.nodes[i-1,8],rtol=1e-10,atol=1e-6)
        if i==n:
            assert not weights.any()
            continue
        j=np.searchsorted(weights.cumsum(),weights.sum()*tape[i-1],side='right')
        assert j//26==tree.parent[i] and np.array_equal(pts[j],xyz[i])
        np.testing.assert_allclose(field[j],tree.field[i],rtol=1e-10)
    return np.max(metrics,axis=0)

def checks():
    zero=PAIR.copy();zero[:,4]=0.
    def uniform(v,n=2,r=.25):
        return grow(spheres=zero,ambient=v,threshold=90000.,n=n,tape=np.full(n-1,r))
    for f in (0.,89999.,90000.,-90000.):
        a=uniform(f)
        assert not a.capped and len(a.xyz)==1 and a.charges(1)[0]==0. and a.nodes[0,7]==0
    a=uniform(100000.)
    assert a.nodes[0,7]==2 and a.xyz[1,2]==5900
    assert uniform(100000.,r=.75).xyz[1,2]==6100
    # Difference of two potential constraints for q and -q.
    z0,z1=a.xyz[:,2]
    expected=(100000.*(z0-z1))*4*np.pi*EPS0/(2/35-1/(2*z0)-1/(2*z1)-2/abs(z0-z1)+2/(z0+z1))
    np.testing.assert_allclose(a.charges(2),[expected,-expected],rtol=1e-12)
    for axis in range(2):
        src=np.array([[0.,0.,6000.,800.,12.]])
        src[0,axis]+=1900
        potentials=analytic(np.vstack([SEED,SEED+100*DIR]).T,src)[0]
        slopes=abs(potentials[0]-potentials[1:])/(100*np.linalg.norm(DIR,axis=1))
        threshold=np.sort(slopes)[-2:].mean()
        turn=grow(spheres=src,n=2,threshold=threshold)
        assert turn.nodes[0,7]==1 and np.array_equal(turn.xyz[1]-SEED,np.eye(3)[axis]*100)
    tape=np.random.default_rng(12710).random(95)
    original=grow(tape=tape)
    assert original.summary()['forks']>0 and original.field.max()>0 and original.field.min()<0
    again=grow(tape=tape)
    np.testing.assert_array_equal(original.nodes,again.nodes)
    np.testing.assert_array_equal(original.history,again.history)
    for factor in (-1.,2.):
        other=PAIR.copy();other[:,4]*=factor
        t=grow(spheres=other,tape=tape,threshold=abs(factor)*80000.)
        np.testing.assert_array_equal(original.xyz,t.xyz)
        np.testing.assert_array_equal(original.parent,t.parent)
        np.testing.assert_allclose(original.history*factor,t.history,atol=1e-10)
        np.testing.assert_allclose(original.field*factor,t.field,atol=1e-6)
    delta=np.array([850.,-1460.,0.])
    moved=PAIR.copy();moved[:,:3]+=delta
    translated=grow(spheres=moved,tape=tape,start=SEED+delta)
    np.testing.assert_array_equal(translated.xyz,original.xyz+delta)
    np.testing.assert_array_equal(translated.history,original.history)
    shifted=PAIR.copy();shifted[1,0]+=1000
    diagnostics=[]
    for tag,src,threshold in [('pair',PAIR,80000.),('tilt',shifted,80000.),('weak',PAIR,160000.)]:
        tree=grow(spheres=src,tape=tape,threshold=threshold)
        values=verify(tree,tape,src,threshold=threshold)
        print(tag,len(tree.xyz),'max relative charge, imbalance, voltage defect',*values,flush=True)
        diagnostics.append([tag,len(tree.xyz),*values])
    p=request()
    for bad in [p[:53],p[:-1],request(tape=np.ones(95)),request(tape=np.full(95,np.nan)),request(scale=.5),
                request(threshold=-1.),request(ambient=np.inf),request(eps=0),request(h=0),
                request(spheres=[[0,0,0,1,2.]]),request(start=[0,0,50]),request(start=[0.,np.nan,100.])]:
        try:run(bad)
        except ValueError:pass
        else:raise AssertionError('Bad request accepted')
    with (EXE.parent/'leader-verify.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['case','nodes','rel_charge','net_charge_fraction','rel_voltage_residual'])
        w.writerows(diagnostics)
    print('PASS uniform, two-node, rotation, polarity, rescaling, translation, replay and invalid inputs')
if __name__=='__main__':checks()
