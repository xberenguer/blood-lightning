"""Build a self-contained, reproducible replay from the measured and estimated traces."""
import csv
import json
from pathlib import Path
from current import EXE

def render():
    with EXE.with_name('pulse.csv').open() as f:
        table = list(csv.reader(f))[1:]
    points = [[float(r[0]),*[None if not x else round(float(x)/1000,7) for x in r[2:]]] for r in table]
    assert len(points)==620 and sum(r[1]=='test' for r in table)==400
    template = Path(__file__).with_name('pulse.html.in').read_text()
    EXE.with_name('Tower pulse.html').write_text(template.replace('OBSERVATIONS',json.dumps(points,separators=(',',':'))))

if __name__=='__main__':
    render()
