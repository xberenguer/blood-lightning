"""RCF1 SI adapter. A prescribed tree, constant coefficients, no growth."""
from operator import index
import struct
import subprocess
from types import SimpleNamespace
import numpy as np
from field import HEADER, EPS0, EXE

MODE = int.from_bytes(b'RCF1','little')
META = struct.Struct('<QQ5d')


def pack(xyz, parents, phi, line, dt, steps, *, node, probe, source_V, target_V,
         charges=None, eps=EPS0, radius=1., ground=True, init=0., prop=0.):
    parents = np.asarray(parents)
    xyz = np.asarray(xyz, dtype='<f8')
    n = parents.size
    if (not 1 <= n <= 192 or parents.shape != (n,) or
        parents.dtype.kind not in 'iu' or np.any(parents < 0) or
        np.any(parents > np.arange(n)) or xyz.shape != (n+1,3) or
        np.shape(phi) != (n,) or np.shape(probe) != (3,) or
        not 0 <= index(node) <= n or not 1 <= index(steps) <= 4096 or
        n*steps > 262144 or ground not in (0,1)):
        raise ValueError('Invalid tree, probe or step count')
    if charges is None:
        charges = np.zeros(n)
    if np.shape(charges) != (n,):
        raise ValueError('Expected initial charge per panel')
    rows = np.column_stack((phi, np.broadcast_to(line,(n,)), charges)).astype('<f8')
    return (HEADER.pack(MODE,n,dt,eps,radius,init,int(ground),prop) +
            META.pack(steps,node,*probe,source_V,target_V) + xyz.tobytes() +
            parents.astype('<u8').tobytes() + rows.tobytes())


def execute(data):
    result = subprocess.run([EXE],input=data,stdout=subprocess.PIPE,timeout=30)
    if result.returncode:
        if result.stdout:
            raise ArithmeticError('Unexpected partial solution')
        if result.returncode == 2:
            raise ValueError('Invalid or unresolved flow problem')
        result.check_returncode()
    mode, n = HEADER.unpack_from(data)[:2]
    steps, node = META.unpack_from(data,HEADER.size)[:2]
    if mode != MODE or len(result.stdout) != (steps+1)*(5*n+9)*8:
        raise ArithmeticError('Malformed flow solution')
    a = np.frombuffer(result.stdout,'<f8').reshape(steps+1,-1)
    g = HEADER.size + META.size + 24*(n+1)
    parent = np.frombuffer(data,'<u8',n,g)
    active = np.frombuffer(data,'<f8',3*n,g+8*n).reshape(n,3)[:,1] > 0
    connected = np.r_[False,active]
    connected[parent[active]] = True
    if not np.isfinite(a).all() or np.any(a[:,-1] != connected[node]):
        raise ArithmeticError('Invalid flow solution')
    u = a[:,2*n:3*n+1].copy()
    u[:,~connected] = np.nan
    forward, weight = a[:,-5:-3].copy().T
    if not connected[node]:
        forward[:] = weight[:] = np.nan
    return SimpleNamespace(q=a[:,:n], v=a[:,n:2*n], u=u, connected=connected,
        i0=a[:,3*n+1:4*n+1], i1=a[:,4*n+1:5*n+1], energy=a[:,-8],
        power=a[:,-7], damping=a[:,-6], forward=forward, prop_weight=weight,
        seed=a[:,-3], seed_weight=a[:,-2])


def solve(*args, **kwargs):
    return execute(pack(*args, **kwargs))
