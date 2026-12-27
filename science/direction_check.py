"""Independent tree checks for rotated candidate sets and edge clearance."""
import numpy as np
from persistence_check import geometry,transform
from segments_check import verify
from segments import orientations,grow,pack,execute
from leader_check import DIR
from frame_check import rot,basis

def offsets(frames,axes,ratio=0.):
    # Direct matrix form, with a placeholder for the terminal (unexpanded) site.
    out=[DIR@axes]
    d=DIR if ratio==0 else ratio*DIR/np.linalg.norm(DIR,axis=1)[:,None]
    for w,x,y,z in frames:
        mat=np.array([[w*w+x*x-y*y-z*z,2*(x*y-z*w),2*(x*z+y*w)],
                      [2*(x*y+z*w),w*w-x*x+y*y-z*z,2*(y*z-x*w)],
                      [2*(x*z-y*w),2*(y*z+x*w),w*w-x*x-y*y+z*z]])
        out.append(d@mat.T@axes)
    return np.stack(out+[DIR@axes])

def dot(a,b):return (a*b).sum(axis=-1)
def distance(p,a,b):
    v=b-a
    f=np.clip(dot(p-a,v)/dot(v,v),0.,1.)
    return np.linalg.norm(p-a-f[...,None]*v,axis=-1)

def clear(a,b,c,d,edges,first,last,h):
    # Exhaust the four endpoint-to-segment minima plus the perpendicular
    # between infinite lines where both feet lie inside their segments.
    u=b-a
    v=d-c
    n=np.cross(u,v)
    n2=dot(n,n)
    skew=n2>1.e-22*dot(u,u)*dot(v,v)
    div=np.where(skew,n2,1.)
    s=dot(np.cross(c-a,v),n)/div
    t=dot(np.cross(c-a,u),n)/div
    inner=skew&(s>=0)&(s<=1)&(t>=0)&(t<=1)
    gap=np.minimum.reduce([distance(a,c,d),distance(b,c,d),distance(c,a,b),distance(d,a,b),
                           np.where(inner,abs(dot(a-c,n))/np.sqrt(div),np.inf)])
    for which,other in ((first,d),(last,c)):
        gap=np.where(edges==which,np.minimum(distance(other,a,b),distance(b,c,d)),gap)
    return gap>=.25*h

def permission(t,ends,i,h):
    ids=np.arange(len(ends))//26
    return clear(t.xyz[ids],ends,t.xyz[t.parent[i]],t.xyz[i],ids,t.parent[i],i,h)

def checks():
    unit=DIR/np.linalg.norm(DIR,axis=1)[:,None]
    angles=np.unique(np.round(np.degrees(np.arccos(np.clip(unit@unit.T,-1.,1.))),4))
    assert angles[0]==0. and angles[1]==35.2644
    print('Original turn angles, degrees',angles)
    a=np.zeros((5,3));b=np.tile([1.,0.,0.],(5,1))
    c=np.array([[.75,-.3,.1],[.75,-.3,.3],[.5,.1,0],[2.,0.,0],[0.,0.,0.]])
    d=c+np.array([[0.,1.,0],[0,1.,0],[1.,0,0],[1.,0,0],[0.,1.,0.]])
    # Use one old edge per call, as in the full replay.
    got=[clear(a[i:i+1],b[i:i+1],c[i],d[i],np.array([i]),4,5,1.)[0]for i in range(5)]
    assert got==[False,True,False,True,True],got
    print('PASS skew intersection, separated skew, parallel, disjoint and shared-endpoint checks')

def inputs():
    n=32
    setup=dict(n=n,spacing=1000.,rotate=True,persistence=250.)
    frames=orientations(n,118268)
    src=geometry(2);src[:,4]=0
    stopped=grow(**setup,frames=frames,spheres=src)
    assert len(stopped.xyz)==1 and not stopped.capped
    low=grow(**setup,frames=frames,start=[0.,0.,100.],ambient=350000.,spheres=geometry(1))
    assert len(low.xyz)>1 and low.xyz[:,2].min()>=100.
    first=grow(n=2,frames=orientations(2),spacing=1000.,rotate=True,persistence=250.)
    assert len(first.xyz)==2
    buf=pack(**setup,frames=frames)
    bad=[buf[:95],buf[:-1],buf[:-32]]
    for invalid in [-1.,.1,1.733,np.inf,np.nan]:bad.append(pack(**setup,frames=frames,ratio=invalid))
    for value in [2.,0.,np.nan,np.inf]:
        q=frames.copy();q[-1]=value
        bad.append(pack(**setup,frames=q))
    for payload in bad:
        try:execute(payload)
        except ValueError:pass
        else:raise AssertionError('Invalid request accepted')
    for options in [dict(frames=frames[:-1]),dict(frames=frames[:,1:]),dict(ratio=1.35)]:
        try:pack(**setup,**options)
        except ValueError:pass
        else:raise AssertionError('Invalid frame shape accepted')
    print('PASS zero field, ground, two-site case and',len(bad)+3,'malformed or truncated requests')

def main():
    checks()
    inputs()
    errors=[]
    choices=0
    for case in (1,2,3):
        src=geometry(case)
        n=49
        h=50*2**(case-1)
        tape=np.random.default_rng(13800+case).random(n-1)
        opts=dict(n=n,tape=tape,rotate=True,spacing=1000.,h=h)
        for scale in (0.,250.):
            ref=grow(**opts,persistence=scale,spheres=src)
            identity=grow(**opts,persistence=scale,spheres=src,frames=orientations(n))
            for field in ('nodes','stats','counts','history'):
                np.testing.assert_array_equal(getattr(ref,field),getattr(identity,field))
        for seed,ratio in [(13804+case,0.),(None,1.35),(13804+case,1.35)]:
            q=orientations(n,seed)
            t=grow(**opts,spheres=src,persistence=250.,frames=q,ratio=ratio)
            assert t.capped
            axes=basis(src)
            local=offsets(q,axes,ratio)
            errors.append(verify(t,src,tape,h=h,transform=transform(axes,local),
                                 local=local,permission=permission))
            choices+=len(t.xyz)-1
            np.testing.assert_array_equal(t.xyz[:2],ref.xyz[:2])
            for angle,sign in [(0.,1.),(0.,-1.),(73.4,1.),(203.,-1.)]:
                s=src.copy();s[:,4]*=sign;s[:,:3]=s[:,:3]@rot(angle)
                b=grow(**opts,spheres=s,persistence=250.,frames=-q,ratio=ratio)
                np.testing.assert_array_equal(b.parent,t.parent)
                np.testing.assert_allclose(b.xyz@rot(-angle),t.xyz,rtol=0.,atol=1.e-7)
                np.testing.assert_allclose(b.field,sign*t.field,rtol=1.e-8,atol=1.e-5)
                np.testing.assert_allclose(b.history,sign*t.history,rtol=1.e-8,atol=1.e-11)
    print('Dense solves',choices,'decisions. Worst relative charge error, imbalance',np.max(errors,axis=0))
    print('PASS identity, seed, quaternion sign, ground plane rotation, polarity and all dense selections')

if __name__=='__main__':main()
