"""Independent discrete checks, energy, disconnected charge, limits and invalid messages."""
import struct
import numpy as np
import capacitance as cap

def incidence(n):
    i,j=np.triu_indices(n,1)
    return np.eye(n)[i]-np.eye(n)[j]

def audit(C,q,b0,dt,b,g,t,sol):
    # Independent charge-space solve. Blood instead factors C + theta dt L.
    n=len(q)
    B=incidence(n)
    P=np.linalg.inv(C)
    L=np.einsum('ke,ei,ej->kij',g,B,B)
    prev=np.vstack((q,sol.q[:-1]))
    change=sol.q-prev
    start=prev@P.T+b
    end=sol.q@P.T+b
    dtL=L*dt[:,None,None]
    expected=np.linalg.solve(np.eye(n)+t*dtL@P, -dtL@start[:,:,None])[:,:,0]
    stage=start+t*(end-start)
    currents=(sol.stage@B.T)*g
    dissipated=dt*np.sum(g*(stage@B.T)**2,axis=1)
    loss=(t-.5)*np.sum((change@P.T)*change,axis=1)
    work=(prev*np.diff(np.vstack((b0,b)),axis=0)).sum(1)
    F=((.5*(sol.q@P.T)+b)*sol.q).sum(1)
    F0=q@(.5*(P@q)+b0)
    error=np.diff(np.r_[F0,F])-work+dissipated+loss
    def mx(x):return np.abs(x).max()
    incident=(g>0)@np.abs(B)
    assert np.array_equal(sol.q[incident==0],prev[incident==0])
    assert (sol.heat>=0).all() and (sol.damping>=-1e-17).all()
    eV=max(mx(stage-sol.stage),mx(end-sol.voltage),mx((expected-change)@P.T))
    eq=max(mx(change-expected),mx(change+dt[:,None]*(currents@B)),mx(sol.q.sum(1)-q.sum()))
    eJ=max(mx(error),mx(np.cumsum(error)),mx(dissipated-sol.heat),mx(loss-sol.damping),
           mx(work-sol.work),mx(F-sol.energy),
           mx(sol.energy-F0-np.cumsum(sol.work-sol.heat-sol.damping)))
    return eV,eq,eJ

def test():
    rng=np.random.default_rng(165232)
    all_errors=[]; runs=0
    for n in [2,3,4,7,16,32]:
        W=np.triu(rng.uniform(.01,.1,(n,n)),1)
        W=W+W.T
        C=(np.diag(.8+W.sum(1))-W)*1e-9
        b0=rng.normal(0,50,n)
        q=rng.normal(0,3e-8,n)
        assert abs(q.sum())>1e-10
        dt=rng.uniform(.1,2.,80)*1e-6
        b=rng.normal(0,40,(len(dt),n))
        g=rng.uniform(0,20e-6,(len(dt),n*(n-1)//2))
        g[0:10]=0.
        i,j=np.triu_indices(n,1)
        left=np.arange(n)<n//2
        g[20:60,left[i]!=left[j]]=0.
        for t in (1.,.5):
            args=C,q,b0,dt,b,g,t
            y=cap.solve(*args)
            all_errors.append(audit(*args,y))
            np.testing.assert_allclose(y.q[20:60,left].sum(1),y.q[19,left].sum(),rtol=0,atol=1e-18)
            np.testing.assert_array_equal(y.q[:10],np.tile(q,(10,1)))
            z=cap.solve(C,q,b0+6400.,dt,b+6400.,g,t)
            np.testing.assert_allclose(z.q,y.q,rtol=0,atol=1e-18)
            np.testing.assert_allclose(z.voltage-6400.,y.voltage,rtol=0,atol=1e-8)
            # Relabel the nodes in reverse order, including all link inputs.
            order=np.arange(n)[::-1]
            index=np.zeros((n,n),int)
            index[i,j]=index[j,i]=np.arange(len(i))
            z=cap.solve(C[::-1,::-1],q[::-1],b0[::-1],dt,b[:,::-1],g[:,index[order[i],order[j]]],t)
            np.testing.assert_allclose(z.q[:,::-1],y.q,rtol=0,atol=1e-18)
            zero=cap.solve(C,0*q,0*b0,dt,0*b,g,t)
            assert np.all(zero.voltage==0) and np.all(zero.q==0) and np.all(zero.heat==0)
            runs+=4
    peak=np.max(all_errors,axis=0)
    assert np.all(peak <= [1e-7,1e-15,1e-12]),peak
    print('CAP1',runs,'runs, errors V C J',*peak)
    # Two uncoupled equal capacitors. The exact differential mode decays as exp(-20).
    for t in (1.,.5):
        y=cap.solve(1e-9*np.eye(2),[1e-9,-1e-9],[0.,0.],[1e-6],[[0.,0.]],[[.01]],t)
        expected=(1-20*(1-t))/(1+20*t)
        assert abs(y.voltage[0,0]-expected)<1e-12 and y.heat[0]>0
        print('Stiff case',t,'factor',y.voltage[0,0],'exact',np.exp(-20))
    args=(1e-9*np.eye(2),[1e-9,-1e-9],[0.,0.],[1e-6],[[0.,0.]],[[.01]])
    z,h,end=cap.resolved(*args)
    assert len(end)==1 and end[0]==len(h)-1 and abs(h.sum()-1e-6)<1e-18
    assert abs(z.voltage[-1,0]/np.exp(-20)-1)<.03 and (z.voltage[:,0]>0).all()
    print("Refined stiff case",len(h),"steps, factor",z.voltage[-1,0])
    for bad in (0.,1e-20,2.,np.nan):
        try:cap.resolved(*args,resolution=bad)
        except ValueError:continue
        raise AssertionError(("unresolved or invalid step setting",bad))
    packet=cap.pack(1e-9*np.eye(2),[1e-9,-1e-9],[0.,0.],[1e-6]*2,[[0.,0.]]*2,[[.01]]*2)
    def replace(pos,value,kind='d'):
        return packet[:pos]+struct.pack('<'+kind,value)+packet[pos+8:]
    invalid=[packet[:5],packet[:64],packet[:-1],replace(8,0,'Q'),replace(8,16385,'Q'),
             replace(48,1,'Q'),replace(48,33,'Q'),replace(16,.4),replace(16,np.nan),
             replace(24,1.),replace(32,1.),replace(40,1.),replace(56,np.nan),
             replace(64,0.),replace(72,1e-12),replace(80,-1e-10),replace(88,np.inf),
             replace(96,np.nan),replace(112,-np.inf),replace(128,0.),replace(136,np.nan),
             replace(152,-1.),replace(160,2.),replace(184,np.nan)]
    for k,data in enumerate(invalid):
        try:cap.execute(data)
        except ValueError:continue
        raise AssertionError(('bad input accepted',k))
    print('Rejected',len(invalid),'malformed or truncated packets with no partial output')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    test()
