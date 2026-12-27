"""Numerical checks against the frozen Conduction fixtures and separate formulations."""
import csv
from pathlib import Path
import struct
import numpy as np
from numpy.linalg import norm
import flow
import wire
from flow_reference import Channel, EPS, T, K, mesh, network, potential

ROOT = Path(__file__).resolve().parent
checks, convergence, resolution, diagnostics = [], [], [], []


def write(name, rows):
    with (ROOT/'out'/('flow-'+name+'.csv')).open('w', newline='') as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)


def check(case, test, error, limit=1.e-9):
    checks.append(dict(case=case, test=test, error=error, limit=limit))
    if not 0 <= error < limit:
        raise AssertionError(checks[-1])


def rel(a, b):
    return norm(a-b)/norm(b)


def problem(shape, h):
    m = Channel(shape,h)
    xyz, e, tip = mesh(shape,h)
    args = dict(xyz=xyz, parents=e[:,0], phi=m.phi, line=K, eps=EPS, node=tip,
                probe=m.probe[0], source_V=-xyz[tip,2], target_V=-m.probe[0,2],
                init=1., prop=2.)
    return m, args


def fixtures(shape):
    with (ROOT/'flow_fixtures.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['shape'] == shape]
    m, args = problem(shape,100)
    assert len(rows) == len(m.a) and all(abs(float(r['dt_s'])/(T/8)-1) < 1.e-12 for r in rows)
    s = flow.solve(**args,dt=T/8,steps=1)
    steady = flow.solve(**args,dt=m.tau/64,steps=2048)
    _, raw = wire.solve(np.column_stack((m.a,m.b,np.ones(len(rows)),m.phi)),True,EPS)
    for name, data in dict(q1_C=s.q[1], v1_V=s.v[1], vstart_V=s.u[1,m.e[:,0]],
                           vend_V=s.u[1,m.e[:,1]], in_start_A=s.i0[1], in_end_A=s.i1[1],
                           qinf_C=steady.q[-1], raw_qinf_C=raw).items():
        check(shape, name, rel(data,np.array([float(r[name]) for r in rows])))


def dynamics(shape):
    m, args = problem(shape,25)
    dt = m.tau/64
    s = flow.solve(**args,dt=dt,steps=2048)
    scale = .5*m.eq@m.P@m.eq
    total = np.abs(s.q).sum(axis=1).max()
    check(shape,'equilibrium',rel(s.q[-1],m.eq))
    check(shape,'neutrality',abs(s.q.sum(axis=1)).max()/total,1.e-10)
    check(shape,'power balance',abs(np.diff(s.energy)+dt*s.power[1:]+s.damping[1:]).max()/scale,1.e-10)
    check(shape,'increase',max(0.,np.diff(s.energy).max())/scale,1.e-12)
    check(shape,'damping sign',max(0.,-s.damping.min())/scale,1.e-12)
    check(shape,'continuity',abs(np.diff(s.q,axis=0)-dt*(s.i0+s.i1)[1:]).max()/total,1.e-10)
    residual = np.zeros_like(s.u)
    for i,(a,b) in enumerate(m.e):
        residual[:,a] += s.i0[:,i]
        residual[:,b] += s.i1[:,i]
    check(shape,'Kirchhoff',abs(residual).max()/abs(s.i0).max(),1.e-10)
    check(shape,'forward voltage',rel(s.forward,np.array([m.probe_field(q) for q in s.q])))
    assert np.all(s.seed == 1.) and not s.seed_weight.any()
    assert s.prop_weight[0] == 0 and s.prop_weight[-1] > 0
    assert np.array_equal(s.prop_weight,np.maximum(0,abs(s.forward)-2))
    equal = flow.solve(**dict(args,prop=1.125,init=.75),dt=dt,steps=1)
    assert equal.prop_weight[0] == 0 and equal.seed_weight[0] == .25
    first = int(np.flatnonzero(s.prop_weight > 0)[0])
    diagnostics.append(dict(shape=shape,tau_s=m.tau,dt_s=dt,initial_V_m=s.forward[0],
        first_above_2_step=first,previous_V_m=s.forward[first-1],first_V_m=s.forward[first],
        final_V_m=s.forward[-1],energy_drop_J=-s.energy[-1],
        heat_J=s.power[1:].sum()*dt,discrete_damping_J=s.damping.sum()))
    errors = []
    for steps in (4,8,16,32,64,128,256):
        q = flow.solve(**args,dt=m.tau/steps,steps=steps).q[-1]
        err = rel(q,m.exact(m.tau))
        order = np.log2(errors[-1]/err) if errors else None
        convergence.append(dict(shape=shape,steps=steps,dt_s=m.tau/steps,error=err,order=order))
        errors.append(err)
    assert (np.diff(errors) < 0).all()
    check(shape,'order deviation',abs(order-1),.15)


def spatial(shape):
    def obs(m, q):
        return np.array([np.maximum(q,0).sum(), (m.x[:,2]-6000)@q, m.probe_field(q)])
    series = []
    for h in (100,50,25,12.5,6.25):
        m, args = problem(shape,h)
        s = flow.solve(**args,dt=T/256,steps=256)
        v = obs(m,s.q[-1])
        check(shape,'probe '+str(h),abs(v[2]-s.forward[-1])/abs(v[2]))
        series.append((h,v,obs(m,m.exact(T))))
    for h,v,exact in series:
        row = dict(shape=shape,h_m=h,T_s=T,steps=256)
        for j,var in enumerate(('positive_C','dipole_Cm','forward_V_m')):
            row[var] = v[j]
            row[var+'_mesh_rel'] = abs(v[j]/series[-1][1][j]-1)
            row[var+'_time_rel'] = abs(v[j]/exact[j]-1)
        resolution.append(row)


def pair():
    m, args = problem('straight',400)
    tau = 400/(K*(m.P[0,0]+m.P[1,1]-m.P[0,1]-m.P[1,0]))
    s = flow.solve(**args,dt=tau/8,steps=32)
    predicted = (1.-(1+1/8)**(-np.arange(33.)))[:,None]*m.eq
    check('two','closed form',rel(s.q,predicted))
    check('two','tau',abs(m.tau/tau-1))


def irregular():
    # A tilted fork with unequal panels. Use endpoint distances and a nodal
    # voltage solve, independent of the asinh kernel and transfer basis.
    x = np.array([[0,0,70],[0,0,101],[8,0,140],[2,0,179],[2,0,240],
                  [40,20,145],[54,30,168],[17,19,112]],float)
    p = np.array([0,1,2,3,2,5,1])
    n = len(p)
    a, b = x[p], x[1:]
    mid = .5*(a+b)
    phi = mid@[.25,.5,-1.]
    line = np.array([.01,.011,.05,.004,.02,.03,.009])
    q0 = np.array([1,3,-5,7,-2,-1,-3])*1.e-9
    dt = T/128
    args = dict(xyz=x,parents=p,phi=phi,line=line,dt=dt,steps=17,charges=q0,
                node=4,probe=x[4]+[0,0,70],source_V=-239.5,target_V=-309.5,eps=EPS)
    raw = potential(mid,a,b,True)
    P = (raw+raw.T)*.5
    def dense(name, data):
        s = flow.solve(**data)
        H,W,L = network(np.column_stack((p,np.arange(1,n+1))),norm(a-b,axis=1),data['line'])
        M = np.eye(n)+dt*L@P
        rows = [data['charges']]
        for _ in range(data['steps']):
            rows.append(np.linalg.solve(M,rows[-1]-dt*L@phi))
        q = np.array(rows)
        v = q@P.T+phi
        u = v@W.T
        connected = H.sum(axis=1)>0
        check(name,'dense charge',rel(s.q,q))
        check(name,'dense voltage',rel(s.v,v))
        check(name,'dense junctions',rel(s.u[:,connected],u[:,connected]))
        assert np.array_equal(s.connected,connected) and np.isnan(s.u[:,~connected]).all()
        check(name,'dense power',rel(s.power,np.einsum('ij,ij->i',v@L,v)))
        return s

    base = dense('irregular',args)
    flip = flow.solve(**dict(args,phi=-phi,charges=-q0,source_V=239.5,target_V=309.5))
    offset = flow.solve(**dict(args,phi=phi+2**18,source_V=2**18-239.5,target_V=2**18-309.5))
    scaled = flow.solve(**dict(args,dt=dt/4,line=line*4))
    for key in ('q','v','u','i0','i1','forward','power','energy','damping'):
        data = getattr(base,key)
        sign = 1 if key in ('power','energy','damping') else -1
        gain = 4 if key in ('i0','i1','power') else 1
        shift = 2**18 if key in ('v','u') else 0
        check('polarity',key,rel(sign*getattr(flip,key),data))
        check('reference',key,rel(getattr(offset,key)-shift,data))
        check('units',key,rel(getattr(scaled,key)/gain,data))

    # Reverse the entire chain and swap child subtrees in the irregular tree.
    m, chain = problem('straight',100)
    normal = flow.solve(**chain,dt=dt,steps=17)
    reverse = flow.solve(**dict(chain,xyz=chain['xyz'][::-1],phi=m.phi[::-1],node=0),dt=dt,steps=17)
    check('reverse','charge',rel(reverse.q[:,::-1],normal.q))
    check('reverse','current',rel(reverse.i0[:,::-1],normal.i1))
    idx = np.array([0,6,1,4,5,2,3])
    vtx = np.r_[0,idx+1]
    inv = np.argsort(vtx)
    swapped = flow.solve(**dict(args,xyz=x[vtx],parents=inv[p[idx]],node=inv[4],
                                phi=phi[idx],line=line[idx],charges=q0[idx]))
    check('permutation','voltage',rel(swapped.u[:,inv],base.u))
    check('permutation','probe',rel(swapped.forward,base.forward))

    # Open the link spanning vertices 1 and 2 after the first 17 steps.
    broken = line.copy()
    broken[1] = 0
    cut = dense('switch',dict(args,charges=base.q[-1],line=broken))
    assert np.all(cut.q[:,1] == base.q[-1,1])
    for group in ([0,6],[1],[2,3,4,5]):
        total = cut.q[:,group].sum(axis=1)
        check('break',str(group),abs(total-total[0]).max()/abs(cut.q).sum(axis=1).max(),1.e-10)
    opened = flow.solve(**dict(args,line=0.))
    assert np.all(opened.q == q0) and not opened.power.any() and not opened.connected.any()
    assert np.isnan(opened.forward).all() and np.isnan(opened.prop_weight).all()
    assert np.all(opened.seed == 1.)
    solo = flow.solve(x[:2],[0],phi[:1],K,dt,4,node=1,probe=x[2],
                      source_V=-101.,target_V=-140.,ground=False)
    assert not solo.q.any() and not solo.power.any()


def invalid():
    _, args = problem('straight',400)
    case = flow.pack(**args,dt=T,steps=1)
    def replace(offset, code, value):
        b = bytearray(case)
        struct.pack_into('<'+code,b,offset,value)
        return b
    xyz = flow.HEADER.size+flow.META.size
    parents = xyz+3*24
    data = parents+2*8
    cases = [case[:8],case[:-1],case[:xyz],replace(8,'Q',193),replace(16,'d',0),
             replace(24,'d',-1),replace(32,'d',200),replace(40,'d',np.nan),
             replace(48,'Q',2),replace(56,'d',-1),replace(64,'Q',0),replace(64,'Q',4097),
             replace(72,'Q',3),replace(96,'d',6800),replace(xyz+16,'d',0),
             replace(xyz+24+16,'d',6000),replace(xyz+48+16,'d',6000),
             replace(xyz,'d',np.inf),replace(parents,'Q',1),replace(parents+8,'Q',2),
             replace(data,'d',np.nan),replace(data+8,'d',-K),replace(data+16,'d',1.e-6)]
    for i,packet in enumerate(cases):
        try:
            flow.execute(packet)
        except ValueError:
            continue
        raise AssertionError(('invalid packet accepted',i))
    print('Rejected',len(cases),'invalid inputs without partial output')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    pair()
    for shape in ('straight','fork'):
        fixtures(shape)
        dynamics(shape)
        spatial(shape)
    irregular()
    invalid()
    for name, rows in [('checks',checks),('time',convergence),('mesh',resolution),('tips',diagnostics)]:
        write(name,rows)
    print('PASS',len(checks),'numerical checks plus isolation, switch and threshold assertions')
