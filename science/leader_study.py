"""Paired, synthetic sensitivity study. Keep seed order fixed before seeing outcomes."""
import csv,hashlib,time
import numpy as np
from leader import EXE,PAIR,grow

def setup(tag):
    s=PAIR.copy()
    if tag=='shift':s[1,0]+=1000
    h={'fine':50.,'coarse':200.}.get(tag,100.)
    return dict(spheres=s,h=h,threshold=160000. if tag=='weak'else 80000.,
                scale={'small':.25,'large':.45}.get(tag,.35),n=round(9600/h))
TAGS=['pair','weak','fine','coarse','small','large','shift']
def study():
    data=[]
    start=time.monotonic()
    for tag in TAGS:
        kw=setup(tag)
        group=[]
        for seed in range(12710,12726):
            t=grow(**kw,seed=seed)
            s=t.summary()
            s['path_digest']=hashlib.sha256(t.xyz.tobytes()+t.parent.tobytes()).hexdigest()
            row=dict(case=tag,seed=seed,step_m=kw['h'],radius_m=kw['h']*kw['scale'],
                     threshold_V_m=kw['threshold'],cap=kw['n'],**s)
            group.append(row);data.append(row)
        print(tag,'nodes forks Zspan length positive_C capped unique',
              *[round(float(np.median([q[k]for q in group])),3) for k in ('nodes','forks','span_z_m','length_m','positive_C')],
              sum(r['capped']for r in group),len({q['path_digest']for q in group}),flush=True)
    with (EXE.parent/'leader-sensitivity.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader();writer.writerows(data)
    print('Runs',len(data),'seconds',round(time.monotonic()-start,2))
if __name__=='__main__': study()
