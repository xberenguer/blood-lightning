"""SI interface to the line-element branch solver. The seed carries no charge."""
from dataclasses import dataclass
import struct,subprocess
import numpy as np
from leader import Tree,request,HEADER,META,EXE
MODE=int.from_bytes(b'SGM1','little')
FORKS=int.from_bytes(b'FRK1','little')
FRAME=int.from_bytes(b'FRK2','little')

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

def pack(parts=2,radius=1.,spacing=None,rotate=False,**kwargs):
    data=request(scale=radius,**kwargs)
    args=HEADER.unpack_from(data)
    mode=MODE if spacing is None else FORKS
    if rotate:
        if spacing is None:raise ValueError('Use spacing=0 to rotate the raw field rule')
        mode=FRAME
    options=struct.pack('<Q',parts) if spacing is None else struct.pack('<Qd',parts,spacing)
    return HEADER.pack(mode,*args[1:])+options+data[HEADER.size:]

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
    audit=HEADER.unpack_from(payload)[0] in (FORKS,FRAME)
    end=n*9+n*(n-1)//2*parts
    if len(a)!=end+6*n*audit or not np.isfinite(a).all():
        raise ArithmeticError('Incorrect segment data')
    tree=(a[:9*n].reshape(n,9),a[9*n:end],bool(stop),parts)
    if audit:
        return ForkTree(*tree,a[end:].reshape(n,6),struct.unpack_from('<d',payload,HEADER.size+8)[0])
    return SegmentTree(*tree)

def grow(**kwargs):
    return execute(pack(**kwargs))
