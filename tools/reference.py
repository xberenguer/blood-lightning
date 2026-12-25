"""Reproduce the fits in a disposable directory with the full-detail edition."""
import hashlib
import json
import lzma
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

def decode(original, target):
    # Check the reference itself before making any comparisons.
    path = target/'sky.gray'
    with path.open('xb') as f:
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-threads', '1',
                        '-i', original/'data/sky.avif', '-filter_threads', '1',
                        '-pix_fmt', 'gray', '-threads', '1', '-f', 'rawvideo', '-'],
                       stdout=f, check=True)
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == '6b814f69e4308984dad20f33b564fa38143d034c16fe98f41f7b12b2ff822ed9'
    raw = bytearray(lzma.decompress((original/'data/score.xz').read_bytes()))
    times = np.frombuffer(raw, np.uint8, count=1620000).reshape(5, -1)
    np.cumsum(times, axis=1, dtype=np.uint8, out=times)
    assert hashlib.sha256(raw).hexdigest() == '184c29c3185344f07a55d4fa3f180d234d2dc95711a02f1e3e7bf5abd6662dfb'
    (target/'track.bin').write_bytes(raw)
    assert raw[1620000:1620412] == (ROOT/'data/glyphs.bin').read_bytes()
    markup = (original/'docs/Gallery.html').read_text()
    data = markup.split('<script id="data" type="application/json">', 1)[1].split('</script>', 1)[0]
    events = json.loads(data)['events']
    (target/'live.json').write_text(json.dumps(dict(events=events)))

def check(original, work):
    (work/'tools').mkdir()
    shutil.copy(ROOT/'tools/fit_clouds.py', work/'tools')
    decode(original, work)
    def run(*args):
        subprocess.run([sys.executable, '-B', *args], cwd=work, check=True,
                       env=dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1'))
    run(ROOT/'tools/fit_bolts.py', 'sky.gray', 'track.bin', 'bolts.bin')
    assert (ROOT/'data/bolts.bin').read_bytes() == (work/'bolts.bin').read_bytes()
    run(ROOT/'tools/fit_weather.py', work, '--check')
    run(ROOT/'tools/fit_diffuse.py', work, 'glow.bin')
    assert (ROOT/'data/glow.bin').read_bytes() == (work/'glow.bin').read_bytes()
    run('tools/fit_clouds.py')
    print('The reference, glyphs and fitted tables match. Cloud texture targets are listed above.')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python tools/reference.py path/to/full-detail-source')
    with tempfile.TemporaryDirectory(prefix='blood-reference-') as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
