"""Render saved data without access to source measurements or a network."""
import csv
import json
from pathlib import Path

import numpy as np
from current import EXE

def read(name):
    with EXE.with_name(name+'.csv').open() as f:
        return list(csv.DictReader(f))

def build():
    scores,readings=read('external'),read('external-curves')
    cases=[]
    for day in dict.fromkeys(s['date'] for s in scores):
        group=[s for s in scores if s['date']==day]
        labels=[s['model'] for s in group]
        assert labels==['observed','two','one','exp','last','zero']
        samples=[s for s in readings if s['date']==day]
        times=[float(s['time_s'])*1e6 for s in samples]
        values=[[float(s[k+'_A']) for s in samples[(0 if k=='measured' else 28):]]
                for k in ['measured',*labels[1:]]]
        assert len(times)==len(values[0])==78 and times[27]<30<times[28]
        for trace,score in zip(values[1:],group[1:],strict=True):
            assert len(trace)==50
            np.testing.assert_allclose(np.mean((np.array(values[0][28:])-trace)**2)**.5,float(score['rms_A']))
        cases.append(dict(date=day,t=times,y=values,
            rms=[float(s['rms_A']) for s in group],
            area=[float(s['relative_integral_error']) for s in group]))
    assert len(cases)==2
    html=Path(__file__).with_name('external.html.in').read_text()
    EXE.with_name('Two currents.html').write_text(html.replace('MEASUREMENTS',json.dumps(cases,allow_nan=False,separators=(',',':'))))

if __name__=='__main__':
    build()
