"""SI input and output adapter. The numerical solver is implemented in Blood."""
from pathlib import Path
import struct,subprocess
import numpy as np

EPS0 = 8.8541878188e-12  # F/m, 2022 CODATA
EXE = Path(__file__).resolve().parent/'out'/'storm-field'
HEADER=struct.Struct('<QQ4dQd')
RESULT=struct.Struct('<Qd')

def faces(n):
    mask=np.ones((n,n,n),bool)
    mask[1:-1,1:-1,1:-1]=False
    return mask

def solve(rho, boundary, spacing, epsilon=EPS0, tol=1e-18, limit=6000, omega=None):
    """Arrays indexed [z,y,x]. Returns phi, three components ordered x,y,z, sweeps and residual."""
    rho=np.asarray(rho,dtype='<f8')
    boundary=np.asarray(boundary,dtype='<f8')
    if rho.ndim!=3 or not 3<=len(rho)<=129 or rho.shape!=(len(rho),)*3 or rho.shape!=boundary.shape:
        raise ValueError('Expected matching cubic arrays with 3 to 129 nodes per side')
    n=len(rho)
    wall=faces(n)
    if np.any(rho[wall]!=0):
        raise ValueError('Place charges at interior nodes only')
    if np.any(boundary[~wall]!=0):
        raise ValueError('Set face potentials only, interior must be zero')
    return _run(n,spacing,epsilon,tol,limit,omega,0,0.0,rho.tobytes()+boundary.tobytes(),boundary)

def from_clouds(n,spacing,spheres,ambient=0.0,epsilon=EPS0,tol=1e-18,limit=6000,omega=None):
    """Finite charge regions as [(x_m, y_m, z_m, radius_m, charge_C)], ambient Ez in V/m."""
    spheres=np.asarray(spheres,dtype='<f8')
    if spheres.ndim!=2 or spheres.shape[1]!=5 or not 1<=len(spheres)<=64 or not 3<=n<=129:
        raise ValueError('Expected 1 to 64 spheres and 3 to 129 nodes per side')
    return _run(n,spacing,epsilon,tol,limit,omega,len(spheres),ambient,spheres.tobytes(),None)

def _run(n,spacing,epsilon,tol,limit,omega,k,ambient,data,boundary):
    if omega is None:
        omega=2/(1+np.sin(np.pi/(n-1)))
    payload=HEADER.pack(n,limit,spacing,epsilon,omega,tol,k,ambient)+data
    proc=subprocess.run([EXE],input=payload,stdout=subprocess.PIPE,timeout=120)
    if proc.returncode==3:
        steps,err=RESULT.unpack(proc.stdout)
        raise ArithmeticError(f'No convergence after {steps} sweeps, residual {err:g} C/m³')
    if proc.returncode==2:
        raise ValueError('Input exceeds bounds or is not finite')
    proc.check_returncode()
    steps,err=RESULT.unpack_from(proc.stdout)
    arrays=np.frombuffer(proc.stdout,dtype='<f8',offset=RESULT.size).reshape(4,n,n,n)
    if not np.isfinite(arrays).all() or not 0<=err<=tol:
        raise ArithmeticError('Invalid or unconverged result')
    wall=faces(n)
    if boundary is not None and not np.array_equal(arrays[0,wall],boundary[wall]):
        raise ArithmeticError('Boundary conditions changed')
    return arrays[0],arrays[1:],steps,err

POINTS = int.from_bytes(b'PTS1','little')

def sample(points,spheres,ambient=0.,epsilon=EPS0):
    """One [potential, Ex, Ey, Ez] per [x,y,z] in SI for the flat-ground sphere model."""
    points=np.asarray(points,dtype='<f8')
    spheres=np.asarray(spheres,dtype='<f8')
    if points.ndim!=2 or points.shape[1]!=3 or not 1<=len(points)<=100000:
        raise ValueError('Expected 1 to 100000 positions')
    if spheres.ndim!=2 or spheres.shape[1]!=5 or not 1<=len(spheres)<=64:
        raise ValueError('Expected 1 to 64 spheres')
    request=HEADER.pack(POINTS,len(points),0,epsilon,0,0,len(spheres),ambient)
    p=subprocess.run([EXE],input=request+spheres.tobytes()+points.tobytes(),
                     stdout=subprocess.PIPE,timeout=30)
    if p.returncode==2:
        raise ValueError('Invalid point, source or environment')
    p.check_returncode()
    result=np.frombuffer(p.stdout,dtype='<f8').reshape(len(points),4)
    if not np.isfinite(result).all():
        raise ArithmeticError('Nonfinite field')
    return result
