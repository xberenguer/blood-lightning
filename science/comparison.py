"""Generate the three-flash comparison from locked outputs."""
import csv
import json
from pathlib import Path
from statistics import mean
from current import EXE

def load(name):
    with EXE.with_name(name+'.csv').open() as f:
        return list(csv.DictReader(f))

def build():
    scores,records,samples=map(load,['holdout','holdout-fits','holdout-tails'])
    methods=['recorded','single','heidler','exponential','last','background']
    cases=[]
    for rec in records:
        key=rec['event']
        metrics={r['model']:[float(r[x]) for x in ('rmse_A','mae_A','charge_C','action_A2s')]
                 for r in scores if r['event']==key}
        series=[[float(s[k+'_A'])/1000 for k in methods] for s in samples if s['event']==key]
        assert len(series)==400
        for j,method in enumerate(methods):
            assert abs(1000*mean((s[0]-s[j])**2 for s in series)**.5-metrics[method][0])<1e-7
        cases.append(dict(date=key[8:10]+' Aug 2016',tag=key[11:19].replace('.',':'),
                          peak=float(rec['peak_A'])/1000,scores=[metrics[m] for m in methods],traces=series))
    assert len(cases)==3
    data=json.dumps(cases,allow_nan=False,separators=(',',':'))
    html=Path(__file__).with_name('comparison.html.in').read_text().replace('MEASUREMENTS',data)
    EXE.with_name('Three flashes.html').write_text(html)

if __name__=='__main__':
    build()
