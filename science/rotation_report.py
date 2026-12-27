"""Draw the locked rotation results, replaying actual Blood paths for seed 13410."""
import csv,json
from pathlib import Path
import numpy as np
from frame_check import ANGLES,SEEDS,rot,simulate

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'out'

def table(name):
    with (OUT/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))

def main():
    rows=table('rotation-trees')
    assert len(rows)==2*2*len(SEEDS)*(len(ANGLES)-1)
    reports=[]
    for mode,name in enumerate(('rotation','framed')):
        pairs=[r for r in rows if int(r['frame'])==mode]
        stats=table(name+'-summary')
        bins=[r for r in table(name+'-links') if int(r['grid'])==100 and float(r['ratio'])==1.01]
        assert [float(r['angle']) for r in bins]==list(np.arange(180)/2)
        counts=dict(passed=sum(int(r['passes']) for r in pairs),pairs=len(pairs),
                    missed=sum(int(r['missed']) for r in stats),
                    high=sum(int(r['angles']) for r in stats if float(r['ratio'])>1),
                    low=sum(int(r['blocked']) for r in stats if float(r['ratio'])<1),
                    strip=[int(r['blocked']) for r in bins])
        assert counts['low']==540 and counts['high']==2160
        scenes=[]
        for case in (1,2):
            trees=[]
            for deg in ANGLES:
                t=simulate(case,deg,SEEDS[0],bool(mode))
                points=t.xyz@rot(-deg)
                if deg==0:base=points
                err=float(np.linalg.norm(points-base,axis=1).max())
                if deg:
                    row,=[r for r in pairs if int(r['case'])==case and int(r['seed'])==SEEDS[0] and float(r['angle'])==deg]
                    np.testing.assert_allclose(err,float(row['max_position_m']),rtol=1e-12,atol=1e-10)
                trees.append(dict(points=points.round(4).tolist(),parents=t.parent.tolist(),offset=err))
            scenes.append(trees)
        reports.append(dict(**counts,scenes=scenes))
    data=json.dumps(dict(angles=ANGLES,versions=reports),separators=(',',':'),allow_nan=False)
    html=(ROOT/'rotation.html.in').read_text().replace('__RESULTS__',data)
    (OUT/'Turning the storm.html').write_text(html)
    print('PASS two oblique cases, both versions, nine orientations, first-step bins and row checks')

if __name__=='__main__':main()
