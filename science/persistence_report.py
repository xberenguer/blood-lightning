"""Replay the first registered seed of each geometry through a common renderer."""
import csv,base64,json,tempfile
from types import SimpleNamespace
from pathlib import Path
from persistence_study import OUT,RULES,GRIDS,seeds,sample
from leader_render import scene,render

def table(name):
    with (OUT/('persistence-'+name+'.csv')).open() as f:return list(csv.DictReader(f))

def data():
    rows=table('runs')
    assert len(rows)==648
    score=table('score')
    summary=table('summary')
    shots=[]
    unique={}
    with tempfile.TemporaryDirectory() as tmp:
        exe=scene(Path(tmp))
        for case in (1,2,3):
            seed=seeds(case)[0]
            for h in GRIDS:
                for rule in RULES:
                    row,xyz,parent=sample(case,seed,h,rule)
                    match,=[r for r in rows if all(str(row[k])==r[k] for k in ('case','seed','h','rule'))]
                    assert all(str(v)==match[k] for k,v in row.items())
                    tree=SimpleNamespace(xyz=xyz,parent=parent)
                    key=(xyz.tobytes(),parent.tobytes())
                    if key not in unique:
                        jpg=render(exe,tree,scale='800:520',quality=5)
                        unique[key]='data:image/jpeg;base64,'+base64.b64encode(jpg).decode()
                    shots.append(dict(case=case,h=h,rule=rule,seed=seed,xyz=xyz.round(4).tolist(),
                         parent=parent.tolist(),image=list(unique).index(key),height=row['span_z_m'],nodes=len(xyz)))
    assert len(shots)==27 and len(unique)==24
    print('PASS rendered',len(shots),'registered paths, 100 m controls match')
    return dict(summary=summary,score=score,shots=shots,images=list(unique.values()))

def report():
    page=Path(__file__).with_name('persistence.html.in').read_text()
    page=page.replace('__DATA__',json.dumps(data(),separators=(',',':'),allow_nan=False))
    (OUT/'Direction and distance.html').write_text(page)

if __name__=='__main__':report()
