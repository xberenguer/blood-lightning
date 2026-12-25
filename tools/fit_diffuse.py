"""Refit the cloud-only flash model. Run from the atlas root, or pass its path."""
from pathlib import Path
import sys
import numpy as np

def fit(root):
    sky = np.memmap(root/'sky.gray', 'u1', 'r', shape=(68,238,16,512))
    idx = np.flatnonzero(np.fromfile(root/'track.bin','<u2',offset=1620924)==0)+4
    assert len(idx)==486
    a = sky[idx//16,::4,idx%16,::4].astype(float)
    y,x = np.mgrid[:238:4,:512:4]
    z = np.log(a-30)
    # Total degree eight, ordered by y then x. The DC level is discarded.
    terms = [9*i+j for j in range(9) for i in range(9-j)]
    basis = np.polynomial.chebyshev.chebvander2d(
        x.ravel()/255.5-1, y.ravel()/118.5-1,[8,8])[:,terms]
    c = z.reshape(len(a),-1) @ np.linalg.pinv(basis).T
    r = z-(c@basis.T).reshape(z.shape)
    def bend(v,k):
        return (v[:,k:-k]-.5*(v[:,2*k:]+v[:,:-2*k])).std((1,2))
    # The second differences distinguish fine texture from broad lobes.
    u = r.transpose(0,2,1)
    stats = np.c_[r.std((1,2)),bend(r,4),bend(u,4),bend(r,2),bend(u,2)]
    q = np.percentile(a,[2,5,10,17,25,37,50,63,75,83,90,94,97,98.5,99.5],axis=(1,2)).T
    # Mix related light distributions at runtime. Neighbours are selected in
    # log space with additional emphasis on the bright footprint.
    f = np.c_[c[:,1:],q/220,stats*2]
    d = (f*f).sum(1)
    near = np.argsort(d[:,None]+d-2*f@f.T,axis=1)[:,1:13]
    # Two base-90 digits per parameter, including the neighbour indices.
    model = np.c_[c[:,1:]*3000+4050,stats*30000,q*32,near]
    data = np.rint(model).astype(int)
    assert data.shape==(486,76) and data.min()>=0 and data.max()<8100
    return (np.stack([data//90,data%90],axis=2)+35).astype('B').tobytes()

if __name__=='__main__':
    raw = fit(Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd())
    path = Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[1]/'data/glow.bin'
    path.write_bytes(raw)
