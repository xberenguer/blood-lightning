"""Render a standalone, offline chart of the fixed Flight 41 comparison."""
import csv
import json
from pathlib import Path
from field import EXE

def table(name):
    with EXE.with_name(name).open() as f:
        return list(csv.DictReader(f))

def data(row, keys):
    return [round(float(row[k]), 6) for k in keys.split()]

def render():
    fields = {r['time']:r for r in table('strength.csv')}
    traces = []
    for row in table('predictions.csv'):
        if row['subset'] != 'test':
            continue
        strength = fields[row['time']]
        assert strength['alt_m'] == row['alt_m']
        v = data(row,'alt_m Ez_recorded_V_per_m Blood-65 interpolation Blood-33 continuous')
        m = data(strength,'observed_V_m model_V_m interp_V_m observed_horizontal_V_m model_horizontal_V_m interp_horizontal_V_m')
        traces.append(v+m)
    traces.sort()
    assert len(traces) == 473
    doc = Path(__file__).with_name('report.html.in').read_text()
    EXE.with_name('Flight 41.html').write_text(doc.replace('OBSERVATIONS',json.dumps(traces,separators=(',',':'))))

if __name__=='__main__':
    render()
