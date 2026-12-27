"""SI interface to the line-element branch solver. The seed carries no charge."""
from dataclasses import dataclass
import struct,subprocess
import numpy as np
from leader import Tree,request,HEADER,META,EXE
MODE=int.from_bytes(b'SGM1','little')

@dataclass(frozen=True)
class SegmentTree(Tree):
    parts:int
    def charges(self,n):
        if not 1<=n<=len(self.nodes):raise IndexError(n)
        i=n-1
        return self.history[i*(i-1)//2*self.parts:i*(i+1)//2*self.parts]

def pack(parts=2,radius=1.,**kwargs):
    data=request(scale=radius,**kwargs)
    args=HEADER.unpack_from(data)
    return HEADER.pack(MODE,*args[1:])+struct.pack('<Q',parts)+data[HEADER.size:]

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
    if len(a)!=n*9+n*(n-1)//2*parts or not np.isfinite(a).all():
        raise ArithmeticError('Incorrect segment data')
    return SegmentTree(a[:9*n].reshape(n,9),a[9*n:],bool(stop),parts)

def grow(**kwargs):
    return execute(pack(**kwargs))
