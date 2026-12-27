"""Offline report for numerical checks and the first predeclared growth seed."""
from pathlib import Path
import base64,csv,json,tempfile
import numpy as np
from segments_study import crossing,SEEDS,STEPS
from segments import grow
from frozen import targets
from dataclasses import replace
from leader_render import OUT,scene,render

def read(filename):
    with (OUT/filename).open() as f:return list(csv.DictReader(f))

def report():
    trials=read('segment-study.csv')
    control=read('wire.csv')
    fixed=read('wire-frozen.csv')
    assert len(trials)==224 and len(control)==54 and len(fixed)==64
    assert all(int(r['hit']) and int(r['choices']) for r in trials)
    result={}
    with tempfile.TemporaryDirectory() as tmp:
        exe=scene(Path(tmp))
        for rule in ('line2','scaled','fixed','line1','mixed'):
            result[rule]=[]
            for h in STEPS:
                mode='line'+str(h//50) if rule=='mixed' else rule
                if rule=='mixed' and h!=200:
                    result[rule].append(None)
                    continue
                subset=[r for r in trials if r['mode']==mode and int(r['step_m'])==h]
                assert [int(r['seed']) for r in subset]==list(SEEDS)
                row,t=crossing(SEEDS[0],h,mode)
                assert all(str(v)==subset[0][k] for k,v in row.items())
                med=lambda k:float(np.median([float(r[k]) for r in subset]))
                jpg=render(exe,t)
                result[rule].append(dict(grid=h,parts=row['parts'],nodes=t.xyz.astype(int).tolist(),
                    parent=t.parent.tolist(),positive=(t.field>0).astype(int).tolist(),radius=row['radius_m'],
                    span=med('span_z_m'),forks=med('forks'),charge=med('positive_C'),length=med('length_m'),
                    image='data:image/jpeg;base64,'+base64.b64encode(jpg).decode()))
    data=[]
    for r in control:
        data.append([float(r[k]) for k in ('b_m','intervals','dipole_rel','field_1m_rel','field_10m_rel','field_50m_rel','field_100m_rel')]+[r['rule']])
    stats=[]
    for n in (1,2,4):
        subset=[r for r in fixed if int(r['parts'])==n]
        assert len(subset)==16
        stats.append([n]+[float(np.median([float(r[k]) for r in subset])) for k in ('positive_rel','variation')]+[sum(int(r['same_candidate']) for r in subset)])
    examples=[]
    for seed in range(13110,13126):
        t=grow(n=66,seed=seed)
        shape=replace(t,nodes=t.nodes[:65],history=t.history[:64*65],capped=False)
        choices=targets(shape)[0]
        selected=[choices[int(r['candidate'])][:4].astype(int).tolist() for r in fixed if int(r['seed'])==seed]
        assert len(selected)==4 and selected[1]==[int(t.parent[-1]),*t.xyz[-1].astype(int)]
        examples.append(dict(seed=seed,xyz=shape.xyz.astype(int).tolist(),parents=shape.parent.tolist(),selected=selected))
    page=Path(__file__).with_name('wire.html.in').read_text()
    (OUT/'Charge and branches.html').write_text(page.replace('DATA_HERE',json.dumps([result,data,stats,examples],separators=(',',':'))))
if __name__=='__main__':report()
