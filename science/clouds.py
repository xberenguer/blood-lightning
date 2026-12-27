"""Continuous spherical distribution and image, independent of the grid solver."""
import csv
import numpy as np
from field import EPS0, solve, from_clouds, faces, EXE
from verify import residual

def analytic(xyz, sources, ambient=0.0):
    """xyz indexed [coordinate, ...], return voltage and electric field vector."""
    z=xyz[2]
    phi=-ambient*z
    e=np.zeros_like(xyz,dtype=float)
    e[2]=ambient
    for x0,y0,z0,radius,q in sources:
        for sign in (1,-1):
            r=xyz-np.array([x0,y0,z0*sign]).reshape((3,)+(1,)*z.ndim)
            d=np.sqrt((r*r).sum(axis=0))
            u2=np.minimum(1,(d/radius)**2)
            k=q*sign/(4*np.pi*EPS0)
            # Enclosed charge Q(r)/Q = u^3(35-42u²+15u⁴)/8 for u <= 1.
            # Integrate E from infinity for a continuous inner potential.
            phi+=k*(1/np.maximum(d,radius)+(19-35*u2+21*u2**2-5*u2**3)/(16*radius))
            e+=k*r*((35-42*u2+15*u2**2)/8/np.maximum(d,radius)**3)
    return phi,e

def experiment(n):
    L=12800.
    h=L/(n-1)
    z,y,x=np.meshgrid(*([np.linspace(0,L,n)]*3),indexing='ij')
    sources=[(6400,6400,3200,1450,-9),(5400,7400,6600,1800,13)]
    xyz=np.array([x,y,z])
    expected,field=analytic(xyz,sources)
    rho=np.zeros_like(x)
    for x0,y0,z0,r,q in sources:
        u2=((x-x0)**2+(y-y0)**2+(z-z0)**2)/r**2
        rho+=q*np.maximum(1-u2,0)**2/(4*np.pi*r**3*(1/3-2/5+1/7))
    wall=faces(n)
    phi,e,steps,_=from_clouds(n,h,sources)
    assert np.max(abs(phi[wall]-expected[wall]))<1e-6
    assert (phi[0]==0).all()
    rmax=residual(phi,rho,h)
    assert rmax<1.1e-18
    err=lambda v,w: np.linalg.norm(v-w)/np.linalg.norm(w)
    region=(abs(x-6400)<=2800)&(abs(y-6400)<=2800)&(z<=9400)
    err_ground=lambda est:err(est[2,0],field[2,0])
    other,closed,*_=solve(rho,np.zeros_like(rho),h)
    r2=residual(other,rho,h)
    assert r2<1.1e-18
    print('n',n,'phi',err(phi,expected),'field',err(e,field),'ground field',err_ground(e),'ground with artificial walls',err_ground(closed),'residuals',rmax,r2,flush=True)
    return [n,h,steps,err(phi,expected),err(e,field),err_ground(e),err_ground(closed),err(e[:,region],field[:,region]),err(closed[:,region],field[:,region]),rmax,r2]
if __name__=='__main__':
    rows=[experiment(n) for n in (33,65,97)]
    assert rows[2][4]<rows[1][4]<rows[0][4]
    for bad in [[(6400,6400,0,1600,1)],[(6400,6400,1600,1600,1)],[(6400,6400,3200,5,1)],[(6400,6400,3200,1400,np.nan)]]:
        try: from_clouds(33,400,bad)
        except ValueError: pass
        else: raise AssertionError('Invalid cloud accepted')
    with EXE.with_name('boundary.csv').open('w',newline='')as f:
        w=csv.writer(f)
        w.writerow('n spacing_m sweeps rel_phi rel_E ground_Ez_error ground_Ez_closed inner_E_error inner_E_closed residual_C_m3 residual_closed_C_m3'.split())
        w.writerows(rows)
