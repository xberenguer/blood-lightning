"""Analytic solutions, independent finite differences and failure checks."""
from pathlib import Path
import csv,math,subprocess
import numpy as np
from field import solve,EPS0,EXE,HEADER,RESULT,faces

L=8000.
def box(n):
    z,y,x=np.meshgrid(*([np.linspace(0,L,n)]*3),indexing='ij')
    return (x,y,z),L/(n-1)

def cases(n):
    (x,y,z),h=box(n)
    ones=np.ones_like(x)
    xyz=np.array([x,y,z])
    yield 'uniform',0*x,200*x-310*y+600*z,np.array([-200*ones,310*ones,-600*ones])
    center=xyz-L/2
    yield 'quadratic',6*EPS0*ones,1e8-(center**2).sum(0),2*center
    k=np.array([1,2,1])[:,None,None,None]*np.pi/L
    s=np.sin(k*xyz);c=np.cos(k*xyz)
    phi=8e7*s.prod(0)
    ef=-8e7*k*c*np.array([s[1]*s[2],s[0]*s[2],s[0]*s[1]])
    yield 'sine',EPS0*(k**2).sum()*phi,phi,ef
    # Both singularities are outside. Inside, the box sees a harmonic field.
    voltage=0*x
    field=np.zeros_like(xyz)
    for sign in (1,-1):
        r=xyz-np.array([0.37*L,0.6*L,1.5*L*sign])[:,None,None,None]
        dist=np.linalg.norm(r,axis=0)
        c=sign*24/(4*np.pi*EPS0)
        voltage+=c/dist
        field+=c*r/dist**3
    yield 'image',0*x,voltage,field

def residual(phi,rho,h):
    v=phi[1:-1,1:-1,1:-1]
    lap=sum(np.diff(phi.swapaxes(axis,0)[:,1:-1,1:-1],2,axis=0).swapaxes(axis,0) for axis in range(3))
    assert v.shape==lap.shape
    return np.max(np.abs(EPS0*lap/h**2+rho[1:-1,1:-1,1:-1]))

def charge_error(phi,rho,h):
    """Flux at the edges of the dual mesh around all interior nodes."""
    flux=0.0
    for axis in range(3):
        t=np.moveaxis(phi,axis,0)[:,1:-1,1:-1]
        flux+=h*((t[1]-t[0]).sum()+(t[-2]-t[-1]).sum())
    return abs(flux*EPS0-rho.sum()*h**3)

def compare(n,name,source,truth,target):
    h=L/(n-1)
    mask=faces(n)
    rho=np.where(mask,0,source)
    phi,e,steps,err=solve(rho,np.where(mask,truth,0),h)
    check=residual(phi,rho,h)
    balance=charge_error(phi,rho,h)
    relphi=math.sqrt(((phi-truth)**2).mean()/(truth**2).mean())
    rele=math.sqrt(((e-target)**2).sum()/(target**2).sum())
    rms=math.sqrt(((e-target)**2).sum(axis=0).mean())
    print(f'{name:10s} n={n:2} relphi={relphi:.4g} relE={rele:.4g} RMS={rms:.6g} V/m R={check:.4g} C/m3 Qerr={balance:.3g} C',flush=True)
    assert check<1.1e-18
    assert balance <= 1.1e-18*((n-2)*h)**3+1e-10
    if name in ('uniform','quadratic'):assert max(rele,relphi)<1e-7
    return [name,n,h,relphi,rele,rms,steps,err,check,balance]

def problems():
    rows=[]
    for n in (17,33,65):
        for args in cases(n):
            rows.append(compare(n,*args))
    for label in ['sine','image']:
        errors=np.array([row[3:5] for row in rows if row[0]==label])
        order=np.log2(errors[:-1]/errors[1:])
        print(label,'orders for phi and E',order.round(3))
        assert (order[-1]>1.7).all()
    return rows

def other_checks():
    n=17
    wall=faces(n)
    r=np.zeros(wall.shape);v=np.zeros_like(r);r[8,8,8]=1e-9
    a,e,*_=solve(r,v,100)
    a2,e2,*_=solve(r,v,100)
    assert np.array_equal(a,a2) and np.array_equal(e,e2)
    assert all(e[t,8,8,8]==0 or abs(e[t,8,8,8])<1e-7 for t in range(3))
    assert e[0,8,8,9]>0>e[0,8,8,7] and a[8,8,8]>0
    s=np.zeros_like(r);s[11,8,9]=-2e-9
    b,f,*_=solve(s,v,100)
    c,g,*_=solve(s+r,v,100)
    assert np.linalg.norm(c-a-b)/np.linalg.norm(c)<1e-7
    assert np.linalg.norm(g-e-f)/np.linalg.norm(g)<1e-7
    header=[n,6000,100,EPS0,1.5,1e-18,0,0.0]
    def fail(head,payload,code):
        proc=subprocess.run([EXE],input=HEADER.pack(*head)+payload,capture_output=True,timeout=3)
        assert proc.returncode==code and len(proc.stdout)==(RESULT.size if code==3 else 0)
    data=r.tobytes()+v.tobytes()
    for j,value in [(0,2),(0,130),(1,0),(2,0),(3,0),(3,float('inf')),(4,2),(5,float('nan'))]:
        bad=header.copy();bad[j]=value;fail(bad,data,2)
    fail(header,data[:-1],2)
    bad=r.copy();bad[0,5,8]=1e-12
    fail(header,bad.tobytes()+v.tobytes(),2)
    bad=v.copy();bad[2,3,4]=1e-10
    fail(header,r.tobytes()+bad.tobytes(),2)
    bad=header.copy();bad[1]=1;fail(bad,data,3)
    for x in (float('nan'),float('inf')):
        r[8,8,8]=x;fail(header,r.tobytes()+v.tobytes(),2)
    print('PASS repeatability, symmetry, polarity, superposition, 14 invalid or unconverged cases')
if __name__=='__main__':
    rows=problems()
    other_checks()
    with EXE.with_name('verification.csv').open('w',newline='')as out:
        writer=csv.writer(out)
        writer.writerow('case n spacing_m rel_phi rel_E rms_E_V_per_m sweeps reported_residual_C_per_m3 checked_residual_C_per_m3 charge_error_C'.split())
        writer.writerows(rows)
