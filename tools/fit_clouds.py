"""Extract cloud fit targets from sky.gray and compare the isolated Blood harness.

Run with numpy, OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. With no options
only the reference atlas is read. Use --pages 48 --exe PATH to read from
a compiled probe. Each request to that test program is (seed, page, pad).
No images or coefficients are embedded by this tool.
"""
from pathlib import Path
import argparse
import hashlib
import struct
import subprocess
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WINDOW = 2048 * 238
WIDTHS = (673, 594, 774)
NAMES = ("July", "Lyon", "Beach")
LAGS = (1, 2, 4, 8, 16, 32, 64, 128)


def strips(plane):
    return np.split(plane[:238, :sum(WIDTHS)], np.cumsum(WIDTHS)[:-1], axis=1)


def rms(data):
    return np.sqrt(np.mean(np.square(data, dtype=np.float64)))


def measure(plane):
    """Axis structure functions, spectral power and signed uphill gradients."""
    z = plane.astype(np.float32)
    m = {"mean, std": [z.mean(), z.std()], "percentiles 1,10,50,90,99":
         np.percentile(z, (1, 10, 50, 90, 99))}
    for axis, v in [('x', z), ('y', z.T)]:
        m[axis+' RMS increments'] = [rms(v[:, d:]-v[:, :-d]) for d in LAGS]
        # Window the differences to avoid spectrum leakage from the two
        # unrelated ends. Sample every third scan line to limit working memory.
        delta = np.diff(v[::3], axis=1)
        win = np.hanning(delta.shape[1]).astype(np.float32)
        power = np.mean(abs(np.fft.rfft(delta * win, axis=1))**2, axis=0)
        freq = np.fft.rfftfreq(len(win))
        band = np.searchsorted(freq, 1.0 / np.array([128,64,32,16,8,4,2]))
        band[-1] = len(freq)
        m[axis+' gradient power (%)'] = 100*np.add.reduceat(power, np.r_[0,band[:-1]])/power.sum()
    corr = []
    for d in (1, 4, 8, 16):
        gx = z[d:-d, 4*d:] - z[d:-d, :-4*d]
        gy = z[2*d:, 2*d:-2*d] - z[:-2*d, 2*d:-2*d]
        corr.append(np.mean(gx*gy)/(rms(gx)*rms(gy)))
    m['xy gradient cosine'] = corr
    return {k: np.asarray(v, dtype=float) for k,v in m.items()}


def height_fit(plane):
    # Regress July's vertical diffuse light against the same compact lobes
    # as cloud_stratus. The runtime also warps height and adds fine noise.
    y = np.arange(238)
    def bell(center, scale):
        return np.maximum(0, 1-((y-center)/(3*scale))**2)**4
    basis = np.stack([np.ones_like(y), bell(-11,33), bell(43,23),
                      bell(99,32), bell(246,24)], axis=1)
    return np.linalg.lstsq(basis, plane.mean(axis=1), rcond=None)[0]


def fmt(arr):
    return ' '.join(f'{x:6.2f}' for x in arr)


def check(exe, seed, count):
    # Process just two pages at a time. The harness separately guards both
    # ends of the allocation and checks all seven unused bytes of each row.
    history = [set() for _ in WIDTHS]
    joins = [[] for _ in WIDTHS]
    adjacent = [[] for _ in WIDTHS]
    totals = [dict() for _ in WIDTHS]
    prev = None
    times = []
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for page in range(count):
            pad = (page * 131 + 91) & 255
            start = time.perf_counter()
            proc.stdin.write(struct.pack('<3Q', seed, page, pad))
            proc.stdin.flush()
            data = proc.stdout.read(WINDOW)
            times.append((time.perf_counter() - start) * 1000)
            if len(data) != WINDOW:
                raise RuntimeError(f'Blood failed at page {page}')
            buf = np.frombuffer(data, dtype=np.uint8).reshape(238,2048)
            assert np.all(buf[:,2041:] == pad), 'overwrote row padding'
            current = strips(buf)
            for i, p in enumerate(current):
                digest = hashlib.sha256(p.tobytes()).digest()
                assert digest not in history[i], f'duplicate {NAMES[i]} page {page}'
                history[i].add(digest)
                if prev is not None:
                    joins[i].append(rms(p[:,0].astype(float)-prev[i][:,-1]))
                    # Remove the height profile shared by all page windows.
                    x = p - p.mean(axis=1,keepdims=True)
                    z = prev[i] - prev[i].mean(axis=1,keepdims=True)
                    adjacent[i].append(np.mean(x*z)/(rms(x)*rms(z)))
                for k,v in measure(p).items():
                    totals[i][k] = totals[i].get(k,0) + v/count
            prev = current
        proc.stdin.close()
        assert proc.wait() == 0
    print(f'Seed {seed}, {count} pages, median {np.median(times):.1f} ms/page including pipe transfer')
    for i in range(3):
        print(f'{NAMES[i]}: {len(history[i])} unique strips, join RMS {rms(joins[i]):.3f}, '
              f'mean adjacent-page correlation {np.mean(adjacent[i]):.3f}')
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pages', type=int, default=0)
    parser.add_argument('--seed', type=int, default=230717)
    parser.add_argument('--exe', type=Path, default=None)
    args = parser.parse_args()
    if not 0 <= args.seed < 2**64:
        parser.error('seed must be an unsigned 64-bit integer')
    if args.pages and not args.exe:
        parser.error('--pages requires --exe')
    if args.pages and args.pages<2:
        parser.error('--pages needs at least two pages')
    atlas = np.memmap(ROOT/'sky.gray', mode='r', dtype=np.uint8, shape=(16184,8192))
    orig = strips(atlas)
    print('July fitted light coefficients', fmt(height_fit(orig[0])))
    model = check(args.exe.resolve(), args.seed, args.pages) if args.pages else None
    print('RMS lags', LAGS, '   Power bins in cycles per pixel split at 1/128 through 1/4')
    for i, plane in enumerate(orig):
        print(NAMES[i])
        for k,v in measure(plane).items():
            print(f'{k:<24} ref',fmt(v))
            if model:
                print(' '*24, 'gen',fmt(model[i][k]))


if __name__ == '__main__':
    main()
