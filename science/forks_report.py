"""Matched projections of the first unselected seed per configuration."""
import csv,base64,json,tempfile
from pathlib import Path
from forks_study import BASE,SHIFT,ANGLES,GRIDS,crossing,OUT
from leader_render import scene,render

def records(name):
    with (OUT/name).open() as f:return list(csv.DictReader(f))

def panels():
    allrows=records('forks-runs.csv')
    assert len(allrows)==768 and all(int(r['hit']) and int(r['choices_at_end'])>0 for r in allrows)
    figures=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=scene(Path(tmp))
        for deg in [None,*ANGLES]:
            seed=(BASE if deg is None else SHIFT)[0]
            for h in GRIDS:
                for rule in [0,1000]:
                    row,t=crossing(seed,h,rule,deg)
                    matched=[r for r in allrows if all(str(row[k])==r[k] for k in ['azimuth','seed','step_m','rule_m'])]
                    assert len(matched)==1 and all(str(v)==matched[0][k] for k,v in row.items())
                    jpg=render(exe,t,scale='640:416',quality=6)
                    figures.append(dict(seed=seed,angle=deg,h=h,rule=rule,xyz=t.xyz.astype(int).tolist(),parent=t.parent.tolist(),
                        jpg='data:image/jpeg;base64,'+base64.b64encode(jpg).decode(),
                        span=int(row['span_z_m']),sites=int(row['forks']),laterals=int(row['lateral'])))
    return figures

def report():
    data=[panels(),records('forks-score.csv'),records('forks-summary.csv')]
    page=Path(__file__).with_name('forks.html.in').read_text()
    (OUT/'Branching by distance.html').write_text(page.replace('DATA_HERE',json.dumps(data,separators=(',',':'))))

if __name__=='__main__':report()
