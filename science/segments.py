"""SI interface to the line-element branch solver. The seed carries no charge."""
from dataclasses import dataclass
import struct,subprocess
import numpy as np
from leader import Tree,request,HEADER,META,EXE
MODE=int.from_bytes(b'SGM1','little')
FORKS=int.from_bytes(b'FRK1','little')
FRAME=int.from_bytes(b'FRK2','little')
TURN=int.from_bytes(b'FRK3','little')
LOCAL=int.from_bytes(b'FRK4','little')
INTERNAL=int.from_bytes(b'FRK5','little')

@dataclass(frozen=True)
class SegmentTree(Tree):
    parts:int
    def charges(self,n):
        if not 1<=n<=len(self.nodes):raise IndexError(n)
        i=n-1
        return self.history[i*(i-1)//2*self.parts:i*(i+1)//2*self.parts]

@dataclass(frozen=True)
class ForkTree(SegmentTree):
    # Weighted sums, mean lengths (end and side), side probability, active ends.
    stats:np.ndarray
    spacing:float

@dataclass(frozen=True)
class TurnTree(ForkTree):
    # Per decision, number of active non-root tips already aligned, tilted, capped.
    counts:np.ndarray
    persistence:float

@dataclass(frozen=True)
class GradientTree(TurnTree):
    gradient:float
    offsets:np.ndarray
    def potentials(self,n):
        if not 1<=n<=len(self.nodes):raise IndexError(n)
        return self.nodes[n-1,6]+self.offsets[:n]

def orientations(n,seed=None):
    """Scalar-first unit quaternions in the seed frame. None preserves its axes."""
    if seed is None:return np.tile([1.,0.,0.,0.],(n-2,1))
    q=np.random.default_rng([seed,41073]).normal(size=(n-2,4))
    return q/np.linalg.norm(q,axis=1)[:,None]

def pack(parts=2,radius=1.,spacing=None,rotate=False,persistence=None,frames=None,ratio=0.,gradient=None,**kwargs):
    data=request(scale=radius,**kwargs)
    args=HEADER.unpack_from(data)
    mode=MODE if spacing is None else FORKS
    if rotate:
        if spacing is None:raise ValueError('Use spacing=0 to rotate the raw field rule')
        mode=FRAME
    options=struct.pack('<Q',parts) if spacing is None else struct.pack('<Qd',parts,spacing)
    if persistence is not None:
        if mode!=FRAME:raise ValueError('Set rotate=True and spacing to request tip persistence')
        mode=TURN
        options+=struct.pack('<d',persistence)
    extra=b''
    if frames is not None:
        if mode!=TURN:raise ValueError('A local frame requires a persistence request')
        frames=np.asarray(frames,dtype='<f8')
        if frames.shape!=(args[1]-2,4):raise ValueError('One quaternion per non-root selection site')
        mode=LOCAL
        options+=struct.pack('<d',ratio)
        extra=frames.tobytes()
    elif ratio!=0:raise ValueError('A length ratio requires frames')
    if gradient is not None:
        if mode!=LOCAL:raise ValueError('An internal field requires local frames')
        mode=INTERNAL
        options+=struct.pack('<d',gradient)
    return HEADER.pack(mode,*args[1:])+options+data[HEADER.size:]+extra

def execute(payload):
    p=subprocess.run([EXE],input=payload,stdout=subprocess.PIPE,timeout=45)
    if p.returncode==2:
        if p.stdout:raise ArithmeticError('Partial response')
        raise ValueError('Invalid segment request or numerical failure')
    p.check_returncode()
    parts=struct.unpack_from('<Q',payload,HEADER.size)[0]
    n,stop=META.unpack_from(p.stdout)
    if not 1<=n<=HEADER.unpack_from(payload)[1] or stop!=int(n==HEADER.unpack_from(payload)[1]):
        raise ArithmeticError('Unexpected stop')
    a=np.frombuffer(p.stdout,'<f8',offset=META.size)
    mode=HEADER.unpack_from(payload)[0]
    audit=mode in (FORKS,FRAME,TURN,LOCAL,INTERNAL)
    end=n*9+n*(n-1)//2*parts
    if len(a)!=end+6*n*audit+3*n*(mode in (TURN,LOCAL,INTERNAL))+n*(mode==INTERNAL) or not np.isfinite(a).all():
        raise ArithmeticError('Incorrect segment data')
    tree=(a[:9*n].reshape(n,9),a[9*n:end],bool(stop),parts)
    if audit:
        fork=(*tree,a[end:end+6*n].reshape(n,6),struct.unpack_from('<d',payload,HEADER.size+8)[0])
        if mode in (TURN,LOCAL,INTERNAL):
            turn=(*fork,a[end+6*n:end+9*n].reshape(n,3),struct.unpack_from('<d',payload,HEADER.size+16)[0])
            if mode==INTERNAL:
                return GradientTree(*turn,struct.unpack_from('<d',payload,HEADER.size+32)[0],a[end+9*n:])
            return TurnTree(*turn)
        return ForkTree(*fork)
    return SegmentTree(*tree)

def grow(**kwargs):
    return execute(pack(**kwargs))
