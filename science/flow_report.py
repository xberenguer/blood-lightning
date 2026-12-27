"""Render charge and field histories sampled directly from the Blood solver."""
from pathlib import Path
import json
import numpy as np
from flow_check import problem, K
from flow import solve

ROOT = Path(__file__).resolve().parent
DT, END = 1.e-6, 320


def trace(shape, cut=None):
    m, args = problem(shape,25)
    first = solve(**args,dt=DT,steps=END if cut is None else cut)
    if cut is not None:
        line = np.full(len(m.a),K)
        line[12] = 0
        rest = solve(**dict(args,line=line,charges=first.q[-1]),dt=DT,steps=END-cut)
        assert (rest.q[:,12] == first.q[-1,12]).all()
        assert np.array_equal(first.q[-1],rest.q[0])
    def rows(key):
        x = getattr(first,key)
        return x if cut is None else np.concatenate([x[:-1],getattr(rest,key)])
    def compact(x):
        return x.round(5).tolist()
    panel = rows('q')*1.e9
    forward = rows('forward')
    current = rows('i0')*1.e3
    # Retain the signed inflow at the start of panel 13 as an independent cut monitor.
    assert cut is None or (current[cut:,12]==0).all()
    print(shape,cut,'tip',forward[[0,10,60,-1]],'section nC',panel[[0,10,60,-1],12],
          'section mA',current[[0,10,60,-1],12],'range',panel.min(),panel.max())
    return dict(xz=(args['xyz'][:,[0,2]]-[0,6000]).tolist(),parents=args['parents'].tolist(),
                tip=args['node'].item() if hasattr(args['node'],'item') else args['node'],
                q=compact(panel), field=compact(forward), current=compact(current[:,12]),
                energy=compact(-rows('energy')*1.e6), cut=cut)


def main():
    results = [trace('straight'),trace('fork'),trace('fork',10)]
    assert results[1]['q'][:11] == results[2]['q'][:11]
    data = json.dumps(results,allow_nan=False,separators=(',',':'))
    page = (ROOT/'flow.html.in').read_text()
    assert page.count('__DATA__') == 1
    (ROOT/'out'/'How charge moves.html').write_text(page.replace('__DATA__',data))


if __name__ == '__main__':
    main()
