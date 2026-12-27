"""CAP1. Fixed conducting bodies, all quantities SI. Each output is one interval."""
from types import SimpleNamespace
import subprocess
import numpy as np
from field import EXE, HEADER

MODE = int.from_bytes(b'CAP1','little')

def pack(C, q, baseline, dt, drives, conductance, theta=1.):
    """Conductance columns follow np.triu_indices(n,1). All drive changes occur first."""
    C,q,baseline,dt,drives,conductance = (np.asarray(x,dtype='<f8') for x in
        (C,q,baseline,dt,drives,conductance))
    n,k = q.size,dt.size
    e = n*(n-1)//2
    if not (2<=n<=32 and 1<=k<=16384 and n*n+2*n+k*(1+n+e)<=1048576 and
            (3*n+4)*k<=524288 and theta in (1.,.5) and C.shape==(n,n) and
            q.shape==baseline.shape==(n,) and dt.shape==(k,) and
            drives.shape==(k,n) and conductance.shape==(k,e)):
        raise ValueError('CAP1 count, dimensions or integration rule')
    records=np.column_stack((dt,drives,conductance)).astype('<f8',copy=False)
    return (HEADER.pack(MODE,k,theta,0.,0.,0.,n,0.) + C.tobytes() +
            q.tobytes() + baseline.tobytes() + records.tobytes())

def execute(data):
    result=subprocess.run([EXE],input=data,stdout=subprocess.PIPE,timeout=30)
    if result.returncode:
        if result.stdout:
            raise ArithmeticError('Unexpected partial result')
        if result.returncode==2:
            raise ValueError('Rejected or numerically unresolved capacitor network')
        result.check_returncode()
    mode,k,theta,_,_,_,n,_=HEADER.unpack_from(data)
    if mode!=MODE or len(result.stdout)!=8*(3*n+4)*k:
        raise ArithmeticError('CAP1 reply size or mode')
    y=np.frombuffer(result.stdout,'<f8').reshape(k,3*n+4)
    if not np.isfinite(y).all():
        raise ArithmeticError('Non-finite CAP1 solution')
    return SimpleNamespace(q=y[:,:n], voltage=y[:,n:2*n], stage=y[:,2*n:3*n],
        energy=y[:,-4], work=y[:,-3], heat=y[:,-2], damping=y[:,-1])

def solve(*args,**kwargs):
    return execute(pack(*args,**kwargs))

def resolved(C,q,baseline,dt,drives,conductance,resolution=.1):
    """Midpoint on a refined grid. Keep every switch, including drive-only jumps.

    Returns the full substep solution, substep lengths and zero-based indices
    of each original endpoint. Work, heat and damping are per substep.
    """
    pack(C,q,baseline,dt,drives,conductance,.5)
    C=np.asarray(C,dtype=float)
    dt=np.asarray(dt,dtype=float)
    g=np.asarray(conductance,dtype=float)
    n=len(C)
    i,j=np.triu_indices(n,1)
    r=C.sum(axis=1)
    if not (0<resolution<=1 and np.all(np.isfinite(C)) and
            np.array_equal(C,C.T) and np.all(C[i,j]<=0.) and np.all(r>0.) and
            np.all((dt>=1e-15)&(dt<=1.)) and np.all((g>=0.)&(g<=1e6))):
        raise ValueError('Invalid step control, duration, capacitance or link')
    degrees=np.zeros((len(dt),n))
    for k,(a,b) in enumerate(zip(i,j)):
        degrees[:,a]+=g[:,k]
        degrees[:,b]+=g[:,k]
    with np.errstate(over='ignore',invalid='ignore'):
        count=np.maximum(1.,np.ceil(dt*np.max(2.*degrees/r,axis=1)/resolution))
    total=count.sum()
    if not (total<=16384 and n*n+2*n+total*(1+n+len(i))<=1048576 and
            total*(3*n+4)<=524288 and np.all(dt/count>=1e-15)):
        raise ValueError('Refined grid exceeds CAP1 capacity or time resolution')
    count=count.astype(np.int64)
    h=np.repeat(dt/count,count)
    y=solve(C,q,baseline,h,np.repeat(drives,count,axis=0),np.repeat(g,count,axis=0),.5)
    return y,h,np.cumsum(count)-1
