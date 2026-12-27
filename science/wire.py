"""SI adapter to the Blood fixed-segment solver. See WIRE.md."""
import subprocess
import numpy as np
from field import HEADER, EPS0, EXE
MODE=int.from_bytes(b'WIR1','little')
K4=4*np.pi*EPS0

def pack(rows,ground=False,eps=EPS0):
    rows=np.asarray(rows,dtype='<f8')
    if rows.ndim!=2 or rows.shape[1]!=8 or not 1<=len(rows)<=512:
        raise ValueError('Expected 1 to 512 rows of two endpoints, radius, voltage')
    return HEADER.pack(MODE,len(rows),0,eps,0,0,int(ground),0)+rows.tobytes()

def execute(data):
    p=subprocess.run([EXE],input=data,stdout=subprocess.PIPE,timeout=15)
    if p.returncode==2:
        if p.stdout:raise ArithmeticError('Partial result')
        raise ValueError('Invalid or unresolved wire')
    p.check_returncode()
    a=np.frombuffer(p.stdout,'<f8')
    if len(a)!=HEADER.unpack_from(data)[1]+1 or not np.isfinite(a).all():
        raise ArithmeticError('Malformed solution')
    return a[0],a[1:]

def solve(rows,ground=False,eps=EPS0):
    return execute(pack(rows,ground,eps))
