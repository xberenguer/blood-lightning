"""Check full-path rotation, not just the first step. See FRAME.md."""
import numpy as np
from clouds import analytic
from leader import PAIR, SEED
from segments import grow,pack,execute
from segments_check import verify
from forks_check import recalculate
from forks_study import save
import rotation

ANGLES=(0.,7.,22.5,41.,61.,112.,175.,263.,312.7)
SEEDS=range(13410,13418)

def rot(angle):
    c,s=np.cos(np.radians(angle)),np.sin(np.radians(angle))
    return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])

def sources(case):
    s=PAIR.copy()
    if case==1:s[1,0]=1000.
    else:s[:,:2]=[[-350,240],[700,600]]
    return s

def basis(src):
    f=analytic(SEED[:,None],src)[1][:,0]
    if f@(src[1,:3]-src[0,:3])<0:f=-f
    f/=np.linalg.norm(f)
    y=np.cross([0.,0.,1.],f)
    y/=np.linalg.norm(y)
    return np.stack((np.cross(y,f),y,f))

def simulate(case,angle,seed,rotate):
    s=sources(case);s[:,:3]=s[:,:3]@rot(angle)
    return grow(n=64,spheres=s,seed=seed,spacing=1000.,rotate=rotate)

def checks():
    tape=np.random.default_rng(13409).random(63)
    params=dict(n=64,spacing=1000.,tape=tape)
    a=grow(**params)
    b=grow(**params,rotate=True)
    for name in ('nodes','history','stats'):
        np.testing.assert_array_equal(getattr(a,name),getattr(b,name))
    src=sources(2)
    t=grow(**params,rotate=True,spheres=src)
    err=verify(t,src,tape,transform=recalculate,basis=basis(src))
    print('Dense oblique replay relative charge and imbalance',*err)
    reverse=src.copy();reverse[:,4]*=-1
    neg=grow(**params,rotate=True,spheres=reverse)
    np.testing.assert_array_equal(neg.xyz,t.xyz)
    np.testing.assert_array_equal(neg.parent,t.parent)
    np.testing.assert_allclose(neg.history,-t.history,rtol=1e-9,atol=1e-11)
    np.testing.assert_allclose(neg.field,-t.field,rtol=1e-8,atol=1e-5)
    delta=np.array([143.,-797.,0.])
    moved=src.copy();moved[:,:3]+=delta
    shift=grow(**params,rotate=True,spheres=moved,start=SEED+delta)
    np.testing.assert_allclose(shift.xyz,t.xyz+delta,rtol=0.,atol=1e-7)
    np.testing.assert_allclose(shift.history,t.history,atol=1e-11,rtol=1e-8)
    zero=src.copy();zero[:,4]=0
    dead=grow(**params,rotate=True,spheres=zero)
    assert not dead.capped and len(dead.xyz)==1
    low=grow(**params,rotate=True,start=[0.,0.,100.],ambient=350000.,spheres=src)
    assert len(low.xyz)>1 and low.xyz[:,2].min()>=100.
    for bad in [dict(start=[0,0,99.]),dict(h=.01),dict(ambient=np.nan),dict(parts=0),dict(radius=22.)]:
        try:execute(pack(**params,rotate=True,**bad))
        except ValueError:pass
        else:raise AssertionError('Invalid request accepted')
    print('PASS vertical identity, polarity, translation, no field, ground and five invalid requests')

def study():
    rows=[]
    for frame in [False,True]:
        for case in [1,2]:
            group=[]
            for seed in SEEDS:
                ref=simulate(case,0.,seed,frame)
                for deg in ANGLES[1:]:
                    t=simulate(case,deg,seed,frame)
                    assert t.capped==ref.capped and len(t.xyz)==len(ref.xyz)
                    same=np.array_equal(t.parent,ref.parent)
                    off=np.linalg.norm(t.xyz@rot(-deg)-ref.xyz,axis=1)
                    qerr=np.linalg.norm(t.history-ref.history)/np.linalg.norm(ref.history)
                    fd=abs(t.field-ref.field)
                    agree=bool(same and max(off)<1.e-7 and qerr<1.e-8 and np.all(fd<=1.e-5+abs(ref.field)*1.e-8))
                    group.append(dict(frame=int(frame),case=case,seed=seed,angle=deg,n=len(t.xyz),
                               parents=int(same),max_position_m=max(off),charge_rel=qerr,
                               max_field_V_m=max(fd),passes=int(agree)))
            rows.extend(group)
            print('seed frame',frame,'case',case,'passes',sum(r['passes']for r in group),'/',len(group),
                  'worst position (m), relative charge, field (V/m)',
                  *[max(r[k]for r in group) for k in ['max_position_m','charge_rel','max_field_V_m']],flush=True)
    save(rows,'rotation-trees.csv')
    assert all(r['passes']for r in rows if r['frame'])

if __name__=='__main__':
    checks()
    study()
    rotation.main(True)
