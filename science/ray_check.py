"""RCF2 single vs batch regressions and boundary tests. No external observations."""
import struct
import numpy as np
from flow_reference import mesh, EPS, K
import flow

NAMES = ('crown','spur','foot','heel','lower','upcast','below','above',
         'joint','side','upper','downcast')
ORIGIN = np.array([[0,0,700],[240,0,580],[0,0,0],[0,0,0],[0,0,100],[0,0,100],
                   [0,0,300],[0,0,325],[0,0,400],[120,0,490],[0,0,600],[0,0,600]])+[0,0,6000]
DELTA = np.array([[0,0,100],[80,0,60],[0,0,-100],[0,60,80],[0,100,0],[0,60,80],
                  [0,100,0],[0,100,0],[0,100,0],[0,100,0],[0,100,0],[0,60,-80]])
STATE = ('q','v','u','i0','i1','energy','power','damping','connected')
RAYS = ('forward','prop_weight','seed','seed_weight')


def fixture(h=25, dt=1.e-6, steps=320):
    xyz,e,_ = mesh('fork',h)
    nodes = np.array([np.flatnonzero((xyz==x).all(1)).item() for x in ORIGIN])
    target = xyz[nodes]+DELTA
    common = dict(xyz=xyz, parents=e[:,0], phi=-.5*(xyz[e[:,0],2]+xyz[1:,2]),
                  line=K, dt=dt, steps=steps, eps=EPS, init=1., prop=2.)
    rays = dict(nodes=nodes,probes=target,source_V=-xyz[nodes,2],target_V=-target[:,2])
    return common,rays


def single(rays,i):
    return dict(node=rays['nodes'][i],probe=rays['probes'][i],
                source_V=rays['source_V'][i],target_V=rays['target_V'][i])


def compare(one,batch,i):
    for key in STATE:
        assert np.array_equal(getattr(one,key),getattr(batch,key),equal_nan=True),key
    for key in RAYS:
        assert np.array_equal(getattr(one,key),getattr(batch,key)[:,i],equal_nan=True),key


def controls():
    base,rays = fixture()
    m = len(rays['nodes'])
    s = flow.solve_many(**base,**rays)
    for i in range(m):
        compare(flow.solve(**base,**single(rays,i)),s,i)
    for key in RAYS:
        assert getattr(s,key).shape == (321,m)
    assert not np.any(s.seed_weight) and s.seed[0,0]==1.
    assert not s.prop_weight[0,0] and s.prop_weight[-1,0]>0
    # Reorder, duplicate and split the possible signs into two gates.
    idx = np.tile(np.arange(m)[::-1],3)
    pol = np.repeat([0,1,-1],m)
    perm = {k:v[idx] for k,v in rays.items()}
    flip = flow.solve_many(**base,**perm,polarity=pol)
    for key in STATE:
        assert np.array_equal(getattr(s,key),getattr(flip,key))
    for key in ('forward','seed','seed_weight'):
        assert np.array_equal(getattr(s,key)[:,idx],getattr(flip,key))
    both,pos,neg = np.split(flip.prop_weight,3,axis=1)
    assert np.array_equal(both,pos+neg) and not (pos*neg).any()
    assert np.array_equal(pos,np.maximum(s.forward[:,::-1]-2.,0))
    assert np.array_equal(neg,np.maximum(-s.forward[:,::-1]-2.,0))
    flip_data = dict(perm,source_V=-perm['source_V'],target_V=-perm['target_V'])
    rev = flow.solve_many(**dict(base,phi=-base['phi']),**flip_data,polarity=-pol)
    assert np.array_equal(rev.forward,-flip.forward)
    assert np.array_equal(rev.prop_weight,flip.prop_weight)
    assert np.array_equal(rev.seed,-flip.seed)
    for mult in ([-1,1,1],[1,-1,1]):
        r = flow.solve_many(**dict(base,xyz=base['xyz']*mult),**dict(rays,probes=rays['probes']*mult))
        assert np.array_equal(r.forward,s.forward)
    low = flow.solve_many(**dict(base,init=.5,prop=1.125),**rays)
    assert low.prop_weight[0,0]==0 and low.seed_weight[0,0]==.5
    assert np.array_equal(low.forward,s.forward)
    opened = flow.solve_many(**dict(base,line=0.,charges=s.q[10]),**rays)
    assert np.isnan(opened.forward).all() and np.isnan(opened.prop_weight).all()
    assert np.array_equal(s.seed,opened.seed) and (opened.q==s.q[10]).all()
    line = np.full(len(base['phi']),K)
    j = rays['nodes'][6]
    line[j-1:j+1]=0
    broken = dict(base,line=line,charges=s.q[10])
    split = flow.solve_many(**broken,**rays)
    assert np.isnan(split.forward[:,6]).all() and not split.connected[j]
    assert np.isfinite(split.forward[:,0]).all() and split.connected[rays['nodes'][0]]
    for i in range(m):
        compare(flow.solve(**broken,**single(rays,i)),split,i)


def bounds():
    base,rays = fixture()
    data = flow.pack_many(**base,**rays)
    def put(offset,fmt,value):
        b=bytearray(data)
        struct.pack_into('<'+fmt,b,offset,value)
        return b
    count=flow.HEADER.size
    first=count+flow.COUNT.size
    last=first+11*flow.RAY.size
    for packet in (data[:count],data[:first-1],data[:last+4],data[:-1],
                   put(count,'Q',0),put(count,'Q',4097),put(count+8,'Q',0),
                   put(count+8,'Q',257),put(count+8,'Q',2**64-1),
                   put(first,'Q',3),put(last,'Q',3),put(last+8,'Q',41),
                   put(last+16,'d',np.inf),put(last+32,'d',-1),put(last+48,'d',np.nan),
                   put(last+40,'d',np.inf),put(first+32,'d',6700.)):
        try:
            flow.execute(packet)
        except ValueError:
            continue
        raise AssertionError('Accepted malformed batch')
    for change in (dict(polarity=2),dict(polarity=1.5),dict(polarity=[1,-1]),
                   dict(nodes=[]),dict(nodes=rays['nodes']+.25),dict(nodes=[-1]*12),
                   dict(probes=rays['probes'][:-1]),dict(target_V=[[0]*12])):
        try:
            flow.pack_many(**base,**dict(rays,**change))
        except ValueError:
            continue
        raise AssertionError('Accepted invalid argument')
    for n,m,steps in [(1,1,1),(192,256,512),(64,32,4096)]:
        x=np.arange(n+1)*10.
        xyz=np.column_stack([x,x*0,x*0+5000])
        args=dict(xyz=xyz,parents=np.arange(n),phi=-x[:-1]-5,line=K,steps=steps,dt=1.e-6,
                  probes=np.tile(xyz[-1]+[100,0,0],(m,1)),nodes=[n]*m,source_V=-x[-1],
                  target_V=-x[-1]-100,ground=False)
        result=flow.solve_many(**args)
        assert result.q.shape==(steps+1,n) and result.forward.shape==(steps+1,m)
        assert np.all(result.forward==result.forward[:,0,None])
        over=bytearray(flow.pack_many(**args))
        struct.pack_into('<Q',over,count,steps+1 if m==256 else 4097)
        try:
            flow.execute(over)
        except ValueError:
            continue
        raise AssertionError('Accepted excessive history')


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    controls()
    bounds()
    print('PASS 24 exact single-probe controls, ordering, sign, reflection, ignition, opens, limits and malformed requests')
