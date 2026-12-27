"""First link rotational invariance of a synthetic horizontal dipole. See ROTATION.md."""
import numpy as np
from field import EPS0,sample
from clouds import analytic
from leader import SEED
from leader_check import DIR
from segments import grow
from forks_study import save,GRIDS

RATIOS=(.95,1.01,1.05,1.10,1.25)
THRESHOLD=80000.
DRAW=.28125
AZIMUTHS=np.arange(0.,90.,.5)

def sources(angle,ratio):
    u=np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle)),0.])
    d=2000.
    z=SEED[2]
    q=4*np.pi*EPS0*THRESHOLD*ratio/(2*(1/d**2-d/(d*d+4*z*z)**1.5))
    return u,np.array([[*(SEED-d*u),1500.,q],[*(SEED+d*u),1500.,-q]])

def trial(h,angle,ratio,axis,src,rotate=False):
    directions=DIR
    if rotate:
        # A horizontal field gives a downward local x and transverse y.
        directions=DIR@np.stack(([0.,0.,-1.],np.cross([0.,0.,1.],axis),axis))
    xyz=np.vstack([SEED,SEED+h*axis,SEED+h*directions])
    voltage=analytic(xyz.T,src)[0]
    witness=(voltage[0]-voltage[1])/h
    field=(voltage[0]-voltage[2:])/(h*np.linalg.norm(DIR,axis=1))
    w=np.maximum(0,abs(field)-THRESHOLD)
    t=grow(n=2,h=h,spheres=src,tape=[DRAW],spacing=1000.,rotate=rotate)
    assert np.count_nonzero(w)==t.nodes[0,7] and t.capped==bool(w.sum())
    np.testing.assert_allclose(t.stats[0,0],w.sum(),rtol=1e-9,atol=1e-7)
    if t.capped:
        j=np.searchsorted(w.cumsum(),w.sum()*DRAW,side='right')
        np.testing.assert_allclose(t.xyz[1],xyz[2+j],rtol=0,atol=1e-8)
        np.testing.assert_allclose(field[j],t.field[1],rtol=1e-10)
    return dict(ratio=ratio,grid=h,angle=angle,axis_V_m=witness,max_grid_V_m=max(abs(field)),
                choices=np.count_nonzero(w),blocked=int(not t.capped),
                missed=int(not t.capped and witness>THRESHOLD))

def main(rotate=False):
    results=[];groups=[]
    for ratio in RATIOS:
        for angle in AZIMUTHS:
            axis,src=sources(angle,ratio)
            measured=sample([SEED],src)[0,1:]
            assert np.linalg.norm(measured-axis*THRESHOLD*ratio)/(THRESHOLD*ratio)<1.e-10
            for h in GRIDS:results.append(trial(h,angle,ratio,axis,src,rotate))
        for h in GRIDS:
            subset=[r for r in results if r['ratio']==ratio and r['grid']==h]
            limit=1. if ratio<=1. else max(0.,1.-np.arccos(1./ratio)/(np.pi/8))
            blocked=sum(r['blocked']for r in subset)
            missed=sum(r['missed']for r in subset)
            groups.append(dict(ratio=ratio,grid=h,angles=len(subset),blocked=blocked,missed=missed,
                symmetry=int(blocked in (0,len(subset))),uniform_limit=limit,
                min_grid_V_m=min(r['max_grid_V_m'] for r in subset),
                max_grid_V_m=max(r['max_grid_V_m'] for r in subset),
                witness_V_m=np.mean([r['axis_V_m'] for r in subset])))
            print('E/Emin',ratio,'grid',h,'blocked',blocked,'missed valid',missed,'of',len(subset),'uniform limit',round(limit,4),flush=True)
    assert len(results)==2700
    prefix='framed' if rotate else 'rotation'
    save(results,prefix+'-links.csv');save(groups,prefix+'-summary.csv')
    print('PASS field and numerical decision checks. Symmetry passes',sum(r['symmetry'] for r in groups),'of',len(groups))
if __name__=='__main__':main()
