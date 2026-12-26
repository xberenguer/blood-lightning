"""Reproduce the fits in a disposable directory with the full-detail edition."""
import hashlib
import json
import lzma
import os
from pathlib import Path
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
    assert raw[1620000:1620412] == table('GLYPHS')
    markup = (original/'docs/Gallery.html').read_text()
    data = markup.split('<script id="data" type="application/json">', 1)[1].split('</script>', 1)[0]
    events = json.loads(data)['events']
    (target/'live.json').write_text(json.dumps(dict(events=events)))


def table(key):
    src = (ROOT/'src/rules.blood').read_text()
    fields = src.split('pub const '+key+':',1)[1].split('= [',1)[1].split(']',1)[0]
    return bytes(int(v) for v in fields.split(','))


def verify(work):
    import fit_weather, fit_shape
    assert fit_shape.fit(work) == table('MEASURE')
    assert fit_weather.fit(work) == table('PULSES')
    src = (ROOT/'src/diffuse.blood').read_text()
    args = [sys.executable, '-B', ROOT/'tools/fit_glow.py', work]
    fresh = subprocess.check_output(args,text=True)
    for line in fresh.splitlines():
        if not line.startswith('priv const GLOW_'):
            continue
        key,values = line.split(' = ')
        existing = next(x for x in src.splitlines() if x.startswith(key+' = ')).split(' = ')[1]
        np.testing.assert_allclose(json.loads(existing),json.loads(values),atol=0.000011,rtol=0)
    assert fresh.count('priv const GLOW_') == 10
    print("Reference hashes, alphabet, shape, timing and lighting coefficients verified.")


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tools/reference.py path/to/full-detail-source")
    with tempfile.TemporaryDirectory(prefix='blood-reference-') as temp:
        decode(Path(sys.argv[1]).resolve(),Path(temp))
        verify(Path(temp))
