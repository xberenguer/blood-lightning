"""SI interface to the Blood channel solver. See LEADER.md."""
from dataclasses import dataclass
import struct,subprocess
import numpy as np
from field import EPS0,EXE,HEADER

MODE=int.from_bytes(b'LDR1','little')
META=struct.Struct('<QQ')
PAIR=np.array([[0.,0.,4000.,1500.,-24.],[0.,0.,8000.,1500.,24.]])
SEED=np.array([0.,0.,6000.])

@dataclass(frozen=True)
class Tree:
    nodes:np.ndarray
    history:np.ndarray
    capped:bool
    @property
    def xyz(self):return self.nodes[:,:3]
    @property
    def parent(self):return self.nodes[:,4].astype(int)
    @property
    def field(self):return self.nodes[:,5]
    def charges(self,n):
        if not 1<=n<=len(self.nodes):raise IndexError(n)
        return self.history[n*(n-1)//2:n*(n+1)//2]
    def summary(self):
        p=self.xyz
        n=len(p)
        q=self.charges(n)
        lengths=np.linalg.norm(p[1:]-p[self.parent[1:]],axis=1)
        degree=np.bincount(self.parent[1:],minlength=n)+(np.arange(n)>0)
        return dict(nodes=n,capped=int(self.capped),length_m=lengths.sum(),forks=(degree>=3).sum(),
                    span_x_m=np.ptp(p[:,0]),span_y_m=np.ptp(p[:,1]),span_z_m=np.ptp(p[:,2]),
                    positive_links=(self.field>0).sum(),negative_links=(self.field<0).sum(),
                    positive_C=q[q>0].sum(),negative_C=q[q<0].sum())

def request(spheres=PAIR,start=SEED,h=100.,threshold=80000.,scale=.35,n=96,seed=12710,ambient=0.,tape=None,eps=EPS0):
    s=np.asarray(spheres,'<f8');p=np.asarray(start,'<f8')
    if not 2<=n<=256 or p.shape!=(3,) or s.ndim!=2 or s.shape[1]!=5 or not 1<=len(s)<=64:
        raise ValueError('Expected 2 to 256 nodes, one origin and 1 to 64 spheres')
    if tape is None:tape=np.random.default_rng(seed).random(n-1)
    t=np.asarray(tape,'<f8')
    if t.shape!=(n-1,):raise ValueError('One quantile per possible step')
    return HEADER.pack(MODE,n,h,eps,threshold,scale,len(s),ambient)+s.tobytes()+p.tobytes()+t.tobytes()

def run(payload):
    p=subprocess.run([EXE],input=payload,stdout=subprocess.PIPE,timeout=20)
    if p.returncode==2:
        if p.stdout:raise ArithmeticError('Partial tree on failure')
        raise ValueError('Invalid tree request or numerical failure')
    p.check_returncode()
    n,stop=META.unpack_from(p.stdout)
    limit=HEADER.unpack_from(payload)[1]
    if not 1<=n<=limit or stop!=int(n==limit):raise ArithmeticError('Inconsistent stop')
    vals=np.frombuffer(p.stdout,dtype='<f8',offset=META.size)
    if len(vals)!=9*n+n*(n+1)//2 or not np.isfinite(vals).all():raise ArithmeticError('Malformed result')
    return Tree(vals[:9*n].reshape(n,9),vals[9*n:],bool(stop))

def grow(**kwargs):
    return run(request(**kwargs))
