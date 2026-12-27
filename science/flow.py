"""RCF1 and RCF2 SI adapters. A prescribed tree, constant coefficients, no growth."""
from operator import index
import struct
import subprocess
from types import SimpleNamespace
import numpy as np
from field import HEADER, EPS0, EXE

MODE = int.from_bytes(b'RCF1','little')
META = struct.Struct('<QQ5d')
BATCH = int.from_bytes(b'RCF2','little')
COUNT = struct.Struct('<QQ')
RAY = struct.Struct('<QQ5d')


def pack_many(xyz, parents, phi, line, dt, steps, *, nodes, probes, source_V, target_V,
              polarity=0, charges=None, eps=EPS0, radius=1., ground=True, init=0., prop=0.):
    parents = np.asarray(parents)
    xyz = np.asarray(xyz, dtype='<f8')
    nodes = np.asarray(nodes)
    n, m = parents.size, nodes.size
    if (not 1 <= n <= 192 or parents.shape != (n,) or
        parents.dtype.kind not in 'iu' or np.any(parents < 0) or
        np.any(parents > np.arange(n)) or xyz.shape != (n+1,3) or
        np.shape(phi) != (n,) or np.shape(probes) != (m,3) or
        nodes.shape != (m,) or nodes.dtype.kind not in 'iu' or
        np.any(nodes < 0) or np.any(nodes > n) or not 1 <= m <= 256 or
        not 1 <= index(steps) <= 4096 or m*steps > 131072 or
        n*steps > 262144 or ground not in (0,1)):
        raise ValueError('Invalid tree, probe or step count')
    if charges is None:
        charges = np.zeros(n)
    if np.shape(charges) != (n,):
        raise ValueError('Expected initial charge per panel')
    rows = np.column_stack((phi, np.broadcast_to(line,(n,)), charges)).astype('<f8')
    signs = np.broadcast_to(polarity,(m,))
    if signs.dtype.kind not in 'iu' or not np.isin(signs,(-1,0,1)).all():
        raise ValueError('Propagation polarity must be -1, 0 or +1 per ray')
    sources = np.broadcast_to(source_V,(m,))
    targets = np.broadcast_to(target_V,(m,))
    descriptors = b''.join(RAY.pack(2 if sign == -1 else int(sign),node,*probe,src,dst)
        for sign,node,probe,src,dst in zip(signs,nodes,probes,sources,targets,strict=True))
    return (HEADER.pack(BATCH,n,dt,eps,radius,init,int(ground),prop) +
            COUNT.pack(steps,m) + descriptors + xyz.tobytes() +
            parents.astype('<u8').tobytes() + rows.tobytes())


def pack(xyz, parents, phi, line, dt, steps, *, node, probe, source_V, target_V,
         charges=None, eps=EPS0, radius=1., ground=True, init=0., prop=0.):
    """Retain the RCF1 single-direction wire format and scalar-per-time result."""
    data = pack_many(xyz,parents,phi,line,dt,steps,nodes=[index(node)],probes=[probe],
                     source_V=source_V,target_V=target_V,charges=charges,eps=eps,
                     radius=radius,ground=ground,init=init,prop=prop)
    # RCF1 omits the RCF2 direction count and polarity after the step count.
    end = HEADER.size+8
    return struct.pack('<Q',MODE)+data[8:end]+data[end+16:]


def execute(data):
    result = subprocess.run([EXE],input=data,stdout=subprocess.PIPE,timeout=30)
    if result.returncode:
        if result.stdout:
            raise ArithmeticError('Unexpected partial solution')
        if result.returncode == 2:
            raise ValueError('Invalid or unresolved flow problem')
        result.check_returncode()
    mode, n = HEADER.unpack_from(data)[:2]
    if mode == MODE:
        steps, node = META.unpack_from(data,HEADER.size)[:2]
        nodes = np.array([node])
        start = HEADER.size+META.size
    elif mode == BATCH:
        steps, m = COUNT.unpack_from(data,HEADER.size)
        start = HEADER.size+COUNT.size
        if not 1 <= m <= 256:
            raise ArithmeticError('Invalid ray count')
        nodes = np.array([RAY.unpack_from(data,start+i*RAY.size)[1] for i in range(m)])
        start += m*RAY.size
    else:
        raise ArithmeticError('Unknown flow mode')
    if len(result.stdout) != (steps+1)*(5*n+4+5*len(nodes))*8:
        raise ArithmeticError('Malformed flow solution')
    a = np.frombuffer(result.stdout,'<f8').reshape(steps+1,-1)
    g = start + 24*(n+1)
    parent = np.frombuffer(data,'<u8',n,g)
    active = np.frombuffer(data,'<f8',3*n,g+8*n).reshape(n,3)[:,1] > 0
    connected = np.r_[False,active]
    connected[parent[active]] = True
    rays = a[:,5*n+4:].reshape(steps+1,len(nodes),5)
    if not np.isfinite(a).all() or np.any(rays[:,:,4] != connected[nodes]):
        raise ArithmeticError('Invalid flow solution')
    u = a[:,2*n:3*n+1].copy()
    u[:,~connected] = np.nan
    forward, weight, seed, ignition = (rays[:,:,i].copy() for i in range(4))
    forward[:,~connected[nodes]] = np.nan
    weight[:,~connected[nodes]] = np.nan
    if mode == MODE:
        forward,weight,seed,ignition = (x[:,0] for x in (forward,weight,seed,ignition))
    return SimpleNamespace(q=a[:,:n], v=a[:,n:2*n], u=u, connected=connected,
        i0=a[:,3*n+1:4*n+1], i1=a[:,4*n+1:5*n+1], energy=a[:,5*n+1],
        power=a[:,5*n+2], damping=a[:,5*n+3], forward=forward, prop_weight=weight,
        seed=seed, seed_weight=ignition)


def solve(*args, **kwargs):
    return execute(pack(*args, **kwargs))


def solve_many(*args, **kwargs):
    """All four field arrays are [step, direction]. Polarity affects propagation only."""
    return execute(pack_many(*args, **kwargs))
