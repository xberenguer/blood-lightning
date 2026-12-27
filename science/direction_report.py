"""Replay the registered first seeds through a common Blood sky and projector."""
import base64,csv,json,tempfile
from types import SimpleNamespace
from pathlib import Path
from direction_study import GRIDS,OUT,RULES,sample,seeds
from leader_render import scene,render

def read(tag):
    with (OUT/f'directions-{tag}.csv').open() as f:return list(csv.DictReader(f))

def frames():
    shots=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=scene(Path(tmp))
        for case in (1,2,3):
            seed=seeds(case)[0]
            for h in GRIDS:
                for rule in RULES:
                    row,x,p=sample(case,seed,h,rule)
                    image=render(exe,SimpleNamespace(xyz=x,parent=p),scale='800:520',quality=5)
                    shots.append(dict(row={k:str(v) for k,v in row.items()},xyz=x.round(5).tolist(),
                                      p=p.tolist(),url='data:image/jpeg;base64,'+base64.b64encode(image).decode()))
    return shots

def report(shots):
    runs=read('runs')
    assert len(shots)==36 and len(runs)==576
    for sh in shots:
        assert sh['row'] in runs
    data=dict(shots=shots,summary=read('summary'),scores=read('score'))
    src=Path(__file__).with_name('directions.html.in').read_text()
    (OUT/'Where the bends go.html').write_text(src.replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False)))
    print('PASS all 36 projected paths and their measures match the locked trial runs')

if __name__=='__main__':report(frames())
