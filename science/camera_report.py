"""Run after camera.py. Embed original decoded frames."""
from pathlib import Path
import base64
import csv
import json
import subprocess
import sys
import hashlib

source = Path(sys.argv[1]).resolve()
assert hashlib.sha256(source.read_bytes()).hexdigest()=='4166d98639d37884da47919f65c6a473c8e43c3b90a9d05e1f45791f4baa1312'
out = Path(__file__).resolve().parent/'out'
folder = out/'optical'
folder.mkdir(exist_ok=True)
subprocess.run(['ffmpeg','-v','error','-y','-threads','1','-i',source,'-filter_threads','1',
                '-vf', r'select=between(n\,400\,442)','-fps_mode','passthrough','-start_number','400',
                '-threads','1',folder/'%03d.png'],check=True)
with open(out/'optical.csv') as f:
    readings = list(csv.DictReader(f))
points = [int(r['sum_positive_vs_first']) for r in readings[400:443]]
assert points.index(max(points))==7
frames = ['data:image/png;base64,'+base64.b64encode((folder/f'{k}.png').read_bytes()).decode()
          for k in range(400,443)]
template = Path(__file__).with_name('camera.html.in').read_text()
(out/'Camera sequence.html').write_text(template.replace('PHOTOS',json.dumps(frames)).replace('LUMA',json.dumps(points)))
