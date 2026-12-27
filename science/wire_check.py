"""Independent segment integration, dense solve and exact prolate reference."""
import csv
import numpy as np
from wire import K4,EXE,solve,pack,execute

def mean_kernel(test,rows,r,ground):
    # Integrate in terms of endpoint distances. For a probe inside
    # the axial extent use a rationalized denominator at small radii.
    a,b=rows[:,:3],rows[:,3:6]
    delta=b-a
    length=np.linalg.norm(delta,axis=1)
    def direct(x):
        dx=x[:,None,:]-a
        z=(delta*dx).sum(axis=2)/length
        r2=((dx-z[:,:,None]*(delta/length[:,None]))**2).sum(axis=2)+np.asarray(r)[:,None]**2
        da=np.sqrt(z*z+r2)
        db=np.sqrt((z-length)**2+r2)
        den=np.where((z>=0)&(z<=length),r2/(da+abs(z))+r2/(db+abs(z-length)),da+db-length)
        return np.log1p(2*length/den)/length
    k=direct(test)
    return k-direct(test*[1,1,-1]) if ground else k

def dense(rows,ground=False):
    centers=.5*(rows[:,:3]+rows[:,3:6])
    return augmented(mean_kernel(centers,rows,rows[:,6],ground),rows[:,7])

def augmented(k,phi):
    n=len(k)
    mat=np.zeros((n+1,n+1))
    mat[:n,:n]=k;mat[:n,n]=-1;mat[n,:n]=1
    s=np.linalg.solve(mat,np.r_[-phi,0])
    return s[-1],s[:-1]*K4

def compare(rows,ground):
    v,q=solve(rows,ground)
    vr,qr=dense(rows,ground)
    rel=np.linalg.norm(q-qr)/np.linalg.norm(qr)
    neutral=abs(q.sum())/np.abs(q).sum()
    assert rel<1e-9 and neutral<1e-10,(rel,neutral)
    np.testing.assert_allclose(v,vr,rtol=1e-10,atol=1.e-5)
    return rel,neutral

def checks():
    xyz=np.array([[0.,0.,200.],[0.,0.,260.],[90.,0.,310.],[1.,83.,390.],[0.,10.,540.]])
    r=np.c_[xyz[:-1],xyz[1:],np.full(4,1.),-4.e4*(xyz[1:,2]+xyz[:-1,2])]
    for ground in [False,True]:
        print('Bend, ground',ground,'relative charge error / neutrality',compare(r,ground))
        v,q=solve(r,ground)
        a=r.copy();a[:,7]*=-2
        av,aq=solve(a,ground)
        np.testing.assert_allclose(aq,-2*q,rtol=1.e-10)
        np.testing.assert_allclose(av,-2*v,rtol=1.e-10)
        a[:,:7]=r[:,:7]*3;a[:,7]=r[:,7]*3
        np.testing.assert_allclose(solve(a,ground)[1],q*9,rtol=1e-10)
        a=r[::-1,[3,4,5,0,1,2,6,7]]
        np.testing.assert_allclose(solve(a,ground)[1],q[::-1],rtol=1e-10)
        a=r.copy();a[:,7]=42.
        assert solve(a,ground)[0]==42. and not solve(a,ground)[1].any()
    # Mirrored twin directly produces the ground image matrix.
    mirrored=r*np.array([1,1,-1,1,1,-1,1,1])
    v,q=solve(r,True)
    mirror=mirrored.copy()
    mirror[:,7]=2*v-r[:,7]
    np.testing.assert_allclose(solve(np.vstack((r,mirror)))[1],np.r_[q,-q],rtol=1e-10)
    bad=[pack(r)[:-1],pack(r)[:63],pack(np.vstack((r,r[:1]))),pack(r,eps=0),pack(mirrored,True),pack(r,2)]
    for col,value in [(0,np.nan),(1,np.inf),(7,np.nan),(6,16),(6,0),(6,-2)]:
        a=r.copy();a[0,col]=value;bad.append(pack(a))
    for data in bad:
        try:execute(data)
        except ValueError:pass
        else:raise AssertionError('Accepted an invalid wire')
    print('PASS polarity, rescaling, endpoint and row reversal, constant voltage, ground image,',len(bad),'invalid requests')

def geometry(n,b,c=1000.,E=80000.):
    f=np.sqrt((c-b)*(c+b))
    k=K4*E/(2*np.log((c+f)/b)-2*f/c)
    edges=np.linspace(-f,f,n+1)
    z=.5*(edges[:-1]+edges[1:])
    x=np.zeros(n)
    rows=np.c_[x,x,edges[:-1],x,x,edges[1:],b*np.sqrt(1-(z/c)**2),-E*z]
    return rows,edges,z,k

def case(n,b,c=1000.,E=80000.):
    rows,edges,z,k=geometry(n,b,c,E)
    f=edges[-1];length=2*f/n
    probe=c+np.array([1.,10.,50.,100.])
    def axial(t):return t*np.log((t+f)/(t-f))-2*f
    exact=E+k/K4*(2*f*probe/((probe-f)*(probe+f))-np.log((probe+f)/(probe-f)))
    d=1.e-4
    np.testing.assert_allclose(E-k/K4*(axial(probe+d)-axial(probe-d))/(2*d),exact,rtol=2e-8)
    # Independent surface check away from the poles and midpoint nodes.
    s=c*np.linspace(-.999,.999,1000)
    rho=b*np.sqrt(1-(s/c)**2)
    near=s-f;far=s+f
    lin=np.hypot(near,rho)-np.hypot(far,rho)+s*(np.arcsinh(far/rho)-np.arcsinh(near/rho))
    np.testing.assert_allclose(lin*k/K4,s*E,atol=1e-4,rtol=1.e-12)
    coords=np.c_[rho,np.zeros(len(s)),s]
    rel,defect=compare(rows,False)
    data=[]
    for rule in ['nodes','centers','line']:
        pos=edges if rule=='nodes' else z
        if rule=='line':
            v,q=solve(rows)
            # Field from the integrated charge of each interval.
            ax=E+((1/(probe[:,None]-edges[1:])-1/(probe[:,None]-edges[:-1]))/length)@(q/K4)
            potential=mean_kernel(coords,rows,np.zeros_like(s),False)@(q/K4)
        else:
            D=np.abs(pos[:,None]-pos)
            np.fill_diagonal(D,.35*length)
            v,q=augmented(1/D,-E*pos)
            ax=E+(1/(probe[:,None]-pos)**2)@(q/K4)
            potential=(1/np.hypot(s[:,None]-pos,rho[:,None]))@(q/K4)
        surface=np.sqrt(np.mean((potential-s*E-v)**2))/(E*c)
        neutral=abs(q.sum())/np.abs(q).sum()
        assert neutral<1e-10
        err=np.abs(ax/exact-1)
        row=dict(b_m=b,intervals=n,rule=rule,h_m=length,dipole_Cm=q@pos,
            exact_Cm=2*k*f**3/3,dipole_rel=abs(q@pos/(2*k*f**3/3)-1),
            positive_rel=abs(q[q>0].sum()/(k*f*f/2)-1),surface_rms=surface,
            neutrality=neutral,dense_charge_rel=rel if rule=='line' else '',
            **{f'field_{p}m_rel':e for p,e in zip([1,10,50,100],err)})
        data.append(row)
    return data

def study():
    checks()
    allrows=[]
    for b in [.1,.5,1.]:
        for n in [8,16,32,64,128,256]:
            group=case(n,b)
            allrows.extend(group)
            print(b,n,'dipole and 50 m field errors (%) nodes, centers, line',
                  np.array([[r[k]*100 for k in ('dipole_rel','field_50m_rel')] for r in group]).round(5).tolist())
    print('Worst line versus dense charge error',max(r['dense_charge_rel'] for r in allrows if r['rule']=='line'))
    with (EXE.parent/'wire.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
    for i in range(0,len(allrows),3):
        a,b,c=allrows[i:i+3]
        if c['intervals']>=128:
            for k in ['dipole_rel','field_50m_rel']:
                assert c[k]<min(.01,a[k],b[k]),(k,c)
    print('PASS 128 and 256 interval dipole and 50 m field targets for three radii')
if __name__=='__main__':study()
