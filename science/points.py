"""Independent checks for continuous probes. See POINTS.md for the predeclared criteria."""
import csv,subprocess,sys,time
from pathlib import Path
import numpy as np
from field import sample,EPS0,from_clouds,HEADER,POINTS,EXE
from clouds import analytic
from telex import read,L,interpolate,metrics

def relative(a,b):
    return np.linalg.norm(a-b)/np.linalg.norm(b)

def check():
    rng=np.random.default_rng(334851)
    centers=np.array([[6400.,6400.,3200.,1450.,-9.],[5400.,7400.,6600.,1800.,13.]])
    spheres=np.vstack([centers,[6200.,6050.,3100.,800.,2.]])
    ambient=415.
    test=rng.uniform(0,L,(3027,3))
    test[:13,2]=0
    test[13:16]=spheres[:,:3]
    test[16:19]=spheres[:,:3]+spheres[:,3,None]*[1,0,0]
    test[19:211]=spheres[0,:3]+rng.normal(0,520,size=(192,3))
    f=sample(test,spheres,ambient)
    np.testing.assert_array_equal(f,sample(test,spheres,ambient))
    np.testing.assert_allclose(f[:13,:3],0,rtol=0,atol=1e-8)
    v,e=analytic(test.T,spheres,ambient)
    ev=relative(f[:,0],v);ee=relative(f[:,1:],e.T)
    assert max(ev,ee)<1e-11
    pos=test[13:]
    h=.01
    grad=np.stack([(sample(pos-d,spheres,ambient)[:,0]-sample(pos+d,spheres,ambient)[:,0])/(2*h)
                   for d in np.eye(3)*h],axis=1)
    eg=relative(grad,f[13:,1:])
    assert eg<1e-6
    # Independent Gauss integral using quadrature over latitude and azimuth.
    mu,w=np.polynomial.legendre.leggauss(24)
    angles=np.arange(48)*np.pi/24
    radial=np.sqrt(1-mu[:,None]**2)
    unit=np.stack([radial*np.cos(angles),radial*np.sin(angles),mu[:,None]*np.ones(48)],axis=2)
    shell=centers[0]
    errs=[]
    for ratio in (.2,.62,1.,1.3):
        r=ratio*shell[3]
        points=(shell[:3]+r*unit).reshape(-1,3)
        e=sample(points,[shell],ambient)[:,1:].reshape(unit.shape)
        charge=2*np.pi/48*r*r*EPS0*np.sum(w[:,None,None]*unit*e)
        q=mu*.5+.5
        def integral(u):
            t=q*u
            return u*np.dot(w/2,t*t*(1-t*t)**2)
        actual=shell[4]*integral(min(1.,ratio))/integral(1.)
        errs.append(abs(charge/actual-1))
    assert max(errs)<1e-6
    print('Relative potential, E, gradient and flux',ev,ee,eg,max(errs))
    for invalid,sources,bkg,eps in [
        ([[0,0,-1]],centers,0,EPS0),([[0,np.nan,0]],centers,0,EPS0),
        (test,[[0,0,2,2,0]],0,EPS0),(test,[[0,0,3,2,np.inf]],0,EPS0),
        (test,centers,np.nan,EPS0),(test,centers,0,0.),
        (test,centers,0,np.nan),(test,centers,0,1e-18)]:
        try:sample(invalid,sources,bkg,eps)
        except ValueError:pass
        else:raise AssertionError('Invalid input accepted')
    raw=HEADER.pack(POINTS,2,0.,EPS0,0.,0.,2,0.)+centers.tobytes()+test[:2].tobytes()
    for stop in (60,64,121,len(raw)-1):
        p=subprocess.run([EXE],input=raw[:stop],stdout=subprocess.PIPE,timeout=5)
        assert p.returncode==2 and not p.stdout
    points=rng.uniform(1,L-1,(1751,3))
    direct=sample(points,centers)[:,1:]
    err=[]
    for n in (33,65):
        spacing=L/(n-1)
        _,field,*_=from_clouds(n,spacing,centers)
        approx=np.stack([interpolate(a,spacing,points.T) for a in field],axis=1)
        err.append(relative(approx,direct))
    print('Grid vs off-grid probes, 33 and 65 nodes',err)
    assert err[1]<err[0]
    with (EXE.parent/'probes.csv').open('w',newline='')as out:
        w=csv.writer(out)
        w.writerow('relative_phi relative_E gradient flux grid33 grid65'.split())
        w.writerow([ev,ee,eg,max(errs),*err])

def benchmark(archive):
    _,y,z,lat,lon=read(archive)
    train=(z%1000<200)|(z%1000>=800)
    mask=(z%1000>=300)&(z%1000<700)
    ref=np.median(lat[train])
    xyz=np.column_stack([L/2+6371000*np.cos(np.radians(ref))*np.radians(lon-np.median(lon[train])),
                         L/2+6371000*np.radians(lat-ref),z-400])
    src=np.loadtxt(EXE.parent/'sources.csv',delimiter=',',skiprows=1)
    assert src.shape==(9,6) and np.ptp(src[:,5])==0
    s=src[:,:5];ambient=src[0,5]
    def grid():
        v,arr,*_=from_clouds(65,L/64,s,ambient)
        return np.stack([interpolate(field,L/64,xyz.T)for field in [v,*arr]],axis=1)
    def direct():return sample(xyz,s,ambient)
    f=direct();g=grid()
    np.testing.assert_allclose(f[:,3],analytic(xyz.T,s,ambient)[1][2],rtol=1e-11,atol=1e-7)
    t={direct:[],grid:[]}
    for j in range(5):
        for fun in ([direct,grid] if j%2 else [grid,direct]):
            t0=time.perf_counter()
            r=fun()
            t[fun].append(1000*(time.perf_counter()-t0))
            np.testing.assert_array_equal(r,f if fun==direct else g)
    print('Positions',len(z),'held out',mask.sum())
    for fun,a in [(grid,g),(direct,f)]:
        print(fun.__name__,'ms',np.round(t[fun],3),'median',np.median(t[fun]),
              'withheld RMS V/m',metrics(a[mask,3],y[mask])[1])
    print('Median time ratio',np.median(t[grid])/np.median(t[direct]))
    print('RMS method discrepancy on withheld rows V/m',metrics(f[mask,3],g[mask,3])[1])

if __name__=='__main__':
    check()
    if len(sys.argv)>1:benchmark(Path(sys.argv[1]))
