"""Measure populations of strikes. Emit global quantiles, never coordinates of a path."""
from pathlib import Path
from fit_bolts import trace
import numpy as np

def channels(folder):
    # Use the same 299 channels used by the published comparison. Only
    # population statistics survive. No path file is ever written.
    atlas = np.memmap(folder/'sky.gray', mode='r', dtype='u1', shape=(68,238,16,512))
    for n in range(789,1088):
        yield trace(atlas[n//16,:,n%16])


def fit(folder):
    groups = [[] for _ in range(5)]
    bends = [[] for _ in range(7)]
    lengths = []
    for main, *branches in channels(folder):
        if main[0,1] > main[-1,1]:
            main = main[::-1]
        a,b = main[[0,-1],:2]
        physical = main * [1,1.32,1,1]
        arc = np.r_[0,np.cumsum(np.linalg.norm(np.diff(physical[:,:2],axis=0),axis=1))]
        distance = np.linalg.norm((a-b)*[1,1.32])
        # Long looping channels and the four classes of edge contact.
        kind = (4 if arc[-1] > distance*1.6 else
                0 if a[1]<1 and b[1]>236 else
                1 if a[1]<1 else 2 if b[1]>236 else 3)
        groups[kind].append([abs(b[0]-a[0]), b[1]-a[1], main[:,2].mean(),
                             main[:,3].mean()*48,len(branches)])
        for branch in branches:
            lengths.append(np.linalg.norm((branch[-1,:2]-branch[0,:2])*[1,1.32]))
        # Midpoint deviation normal to each chord in physical, not grid, units.
        for j in range(7):
            samples = np.arange(0, arc[-1], 2**j)
            v = np.array([np.interp(samples,arc,p) for p in physical.T]).T
            d = v[2:]-v[:-2]
            z = v[1:-1]-(v[2:]+v[:-2])/2
            offset = abs(d[:,0]*z[:,1]-d[:,1]*z[:,0])/np.maximum(1,(d[:,:2]**2).sum(1))
            bends[j].extend(np.c_[offset*512,abs(z[:,2]),abs(z[:,3])*48])
    # Three quantiles per characteristic and a sketch of the branch length tail.
    output = list(np.cumsum(list(map(len,groups)))[:-1]*256/299)
    for g in groups:
        output.extend(np.percentile(g,[10,50,90],axis=0).T.ravel())
    for v in bends:
        output.extend(np.percentile(v,84,axis=0))
    output.extend(np.percentile(lengths,[5,25,50,75,90,97,99]))
    assert len(output)==107
    return np.rint(output).clip(0,255).astype('u1').tobytes()

if __name__=='__main__':
    import sys
    Path(sys.argv[2]).write_bytes(fit(Path(sys.argv[1])))
