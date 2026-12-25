"""Fit the 60 Hz time and intensity tables from live.json and track.bin."""
from pathlib import Path
import argparse
import json
import math
import numpy as np

HERE = Path(__file__).resolve().parents[1]


def frames(wave, rise):
    """Store unmodified cues, a shared phase window and monotone Hermite slopes."""
    n = wave.shape[1]
    fixed = np.zeros(n, bool)
    fixed[[0, rise, n-1]] = True
    slopes = np.zeros_like(wave)
    for channel, y in enumerate(wave.astype(float)):
        delta = np.diff(y)
        a, b = delta[:-1], delta[1:]
        m = a*b > 0
        slopes[channel, 1:-1][m] = np.rint(abs(2*a[m]*b[m]/(a[m]+b[m])))
        # Pin both sides of silence, and all extrema including flat tops
        # and valleys. Flat zero channels impose no timing constraint.
        edges = np.flatnonzero((y[:-1]==0) != (y[1:]==0))
        fixed[edges] = fixed[edges+1] = True
        changes = np.flatnonzero(delta)
        for left, right in zip(changes, changes[1:]):
            if delta[left]*delta[right] < 0:
                fixed[left+1:right+1] = True
    window = np.zeros(n, np.uint8)
    anchors = np.flatnonzero(fixed)
    for lo, hi in zip(anchors, anchors[1:]):
        if hi-lo >= 3:
            phase = np.arange(1, hi-lo)/(hi-lo)
            window[lo+1:hi] = np.rint(255*np.sin(np.pi*phase)**2)
    return np.column_stack((wave.T, window, slopes.T))


def fit(root):
    events = json.loads((root/'live.json').read_text())['events']
    data = np.fromfile(root/'track.bin', 'u1')
    assert len(events)==780 and data.size==1622494
    raw = data[:1620000].reshape(5,-1)
    ids = raw[0].astype(int)+256*raw[1].astype(int)
    lookup = data[-1570:].view('<u2')
    start, duration, rise = np.array([[e['start'], e['len'], e['peak']-e['start']] for e in events]).T
    visible = np.array([e['kind']=='bolt' for e in events])
    gaps = start - np.roll(start+duration,1)
    gaps[0] += raw.shape[1]
    # The diffuse and channel fits are stored in map order, separately
    # for each kind. Preserve which light field produced each joint cue.
    diffuse = np.cumsum(lookup == 0) - 1
    fields = []
    phases = []
    waves = []
    for i, e in enumerate(events):
        frame = slice(start[i],start[i]+duration[i])
        assert list(np.setdiff1d(ids[frame], [0])) == e['m']
        assert bool(np.any(lookup[np.array(e['m'])-1])) == visible[i]
        indices = np.array(e['m'])-1
        assert np.all((lookup[indices] != 0) == visible[i])
        ids_for_event = lookup[indices].astype(int)-1 if visible[i] else diffuse[indices]
        assert np.all(np.diff(ids_for_event) == 1)
        fields.append((int(ids_for_event[0]), len(ids_for_event)))
        if len(ids_for_event)>1:
            # Keep the phase of the rare branching sequence, with the
            # switch tick for each field relative to the start of the cue.
            assert len(ids_for_event)==6 and not phases
            visits = ids[frame].astype(int) - indices[0]
            assert np.all(np.diff(visits) >= 0)
            phases = [int(np.flatnonzero(visits==k)[0]) for k in range(1,7)]
        waves.append(raw[2:,frame])
    assert duration.sum()==np.count_nonzero((ids!=0) | (raw[4]!=0))
    levels = np.array([w.max(1) for w in waves])
    assert np.array_equal(levels[:,1]>0,visible) and visible.sum()==294
    unique, counts = np.unique(gaps,return_counts=True)
    gap_table = np.repeat(unique, counts//math.gcd(*counts))
    assert len(gap_table)==26 and (gap_table<=120).sum()==9
    history = sum(np.roll(visible,k+1)*(1<<k) for k in range(4))
    odds = [round(10000*visible[history==k].mean()) for k in range(16)]
    # shape stays one byte: index within the (type, duration) bucket.
    order = np.lexsort((rise, duration, visible))
    assert rise[order[-1]] == 30 and duration.max()==72
    bases = np.zeros((2,73), '<u2')
    rows, samples = [], []
    cursor = 0
    for j, i in enumerate(order):
        key = int(visible[i]), duration[i]
        if j==0 or key!=prev:
            bases[key] = cursor
            first = j
        prev = key
        assert j-first < 256
        field, count = fields[i]
        assert 0 <= field < (299 if visible[i] else 486)
        rows.append([duration[i], rise[i], *levels[i], j-first,
                     field % 256, field // 256, count])
        samples.append(frames(waves[i], rise[i]))
        cursor += duration[i]
    assert cursor == 41340 and cursor < 65536
    return {
        'phases': bytes(phases),
        'odds': np.r_[gap_table,odds].astype('<u2').tobytes(),
        'meta': np.asarray(rows,dtype=np.uint8).tobytes(),
        'base': bases.astype('<u2').tobytes(),
        'cues': np.concatenate(samples).astype(np.uint8).tobytes(),
    }


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path,help='Directory containing live.json and track.bin')
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--out',type=Path,default=HERE/'data')
    args=ap.parse_args()
    for name,blob in fit(args.root).items():
        dst=args.out/(name+'.bin')
        if args.check:
            if dst.read_bytes()!=blob:
                raise SystemExit(f'{name} is stale')
        else:
            dst.write_bytes(blob)
    print('780 events, 294 visible, 486 cloud, 41340 joint ticks')
