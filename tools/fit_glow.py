"""Fit the shared lighting model. Usage: python fit_glow.py DECODED_DIR

Print the constant block for diffuse.blood. Only the tile pairing in the tail
of track.bin is used. No cue, timestamp or profile is part of the model.
"""
from pathlib import Path
import argparse
import numpy as np

# One sample per 4x4 cell. The final cell row is only two pixels high.
HEIGHT, WIDTH = 60, 128
PERCENTILES = [3, 10, 22, 37, 52, 70, 85, 94, 98, 99.5]
BANDS = np.array([8., 24., 72., 216.])
LAGS = np.array([1, 2, 4, 8, 12, 16, 24, 32, 48])


def channel_distance(cores):
    """Chamfer distance in map samples, with slightly faster lateral spread."""
    peak = np.maximum.reduce([
        cores[:, dy::4, dx::4] for dy in range(2) for dx in range(4)
    ])
    for dy in (2, 3):
        for dx in range(4):
            np.maximum(peak[:, :-1], cores[:, dy::4, dx::4], out=peak[:, :-1])
    d = np.where(peak > 13, np.maximum(0., 13. - (13./170)*peak), 2000.).astype('f')
    for _ in range(2):
        for j in range(1, HEIGHT):
            row, prev = d[:, j], d[:, j-1]
            np.minimum(row, prev+4.3, out=row)
            np.minimum(row[:, 1:], prev[:, :-1]+5.9, out=row[:, 1:])
            np.minimum(row[:, :-1], prev[:, 1:]+5.9, out=row[:, :-1])
        for i in range(1, WIDTH):
            np.minimum(d[:, :, i], d[:, :, i-1]+4., out=d[:, :, i])
        d = d[:, ::-1, ::-1]
    return d


def texture(residual):
    """Match squared log-light differences at 4..192 pixels on both axes.

    The autocorrelation of a cubic B-spline is a degree-seven spline.
    Search the horizontal stretch, fitting nonnegative power per band.
    """
    def corr(u):
        return sum(k*np.maximum(4-u-i, 0)**7
                   for i, k in enumerate([1, -8, 28, -56]))/2416

    variogram = np.array([[np.mean((a[..., k:]-a[..., :-k])**2) for k in LAGS]
                          for a in (residual, residual.transpose(0, 2, 1))])
    lag = 4*LAGS[:, None]/BANDS
    best = np.inf
    for ratio in np.arange(1., 2.01, .025):
        design = 2*(1-corr(np.vstack([lag/ratio, lag])))/variogram.reshape(-1, 1)
        # Four unknowns. Try all possible active sets.
        for mask in range(1, 16):
            active = np.flatnonzero(mask & (1 << np.arange(4)))
            power = np.zeros(4)
            target = np.ones(len(design))
            power[active] = np.linalg.lstsq(design[:, active], target, rcond=None)[0]
            loss = np.sum((design @ power - target)**2)
            if power.min() >= 0 and loss < best:
                best = loss
                # Convert RMS to the range of uniform lattice samples.
                result = [ratio, *np.sqrt(power)*np.sqrt(12)/(2416/5040)]
    return result


def fit(maps, cores=None):
    light = maps[:, 1::4, 1::4].astype('f')
    # The first two principal components model differences in exposure
    # and contrast. Orient them deterministically for reproducible fits.
    # The runtime linearly interpolates between knots. Fit the piecewise
    # linear curve over the whole histogram to avoid bias in the highlights.
    edges = np.r_[0, PERCENTILES, 99.8]
    grid = np.linspace(.05, 99.95, 1000)
    basis = np.array([np.interp(grid, edges, col) for col in np.eye(len(edges))])
    rank = np.rint(grid*(HEIGHT*WIDTH-1)/100).astype(int)
    data = np.sort(light.reshape(len(light), -1))[:, rank]
    lo, hi = (53, 206) if cores is None else (32, 212)
    curves = (data - lo*basis[0] - hi*basis[-1]) @ np.linalg.pinv(basis[1:-1])
    mean = curves.mean(0)
    _, s, vt = np.linalg.svd(curves-mean, full_matrices=False)
    modes = vt[:2] * (s[:2]/np.sqrt(len(light)))[:, None]
    modes *= np.sign(modes.sum(1))[:, None]

    # Joint regression after centering within each map. Absolute brightness
    # comes from the quantiles, so only spatial differences matter here.
    y, x = np.mgrid[:HEIGHT, :WIDTH]
    y = (y-29.5)/30
    terms = [-((x-63.5)/64)**2, -y*y, y]
    if cores is not None:
        d = channel_distance(cores)
        terms.extend(1/(1+(d/r)**2) for r in (155., 44., 13.))
    design = np.stack([np.broadcast_to(t, light.shape) for t in terms]).astype('f')
    design -= design.mean((2, 3), keepdims=True)
    design = design.reshape(len(terms), -1).T
    target = np.log(light-(30 if cores is None else 10))
    target -= target.mean((1, 2), keepdims=True)
    coeff = np.linalg.lstsq(design, target.ravel(), rcond=None)[0]
    residual = target - (design @ coeff).reshape(light.shape)
    return dict(TONE=mean, FIRST=modes[0], SECOND=modes[1], SHAPE=coeff,
                BAND=texture(residual))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decoded', type=Path)
    root = parser.parse_args().decoded
    atlas = np.memmap(root/'sky.gray', 'u1', 'r', shape=(68, 238, 16, 512))
    pairs = np.fromfile(root/'track.bin', '<u2', offset=1620924)
    if len(pairs) != 785 or not np.array_equal(np.sort(pairs[pairs > 0]), np.arange(1, 300)):
        raise ValueError('Unexpected tile pairing')

    def tiles(i):
        return atlas[i//16, :, i%16, :]

    models = {
        'SHEET': fit(tiles(4+np.flatnonzero(pairs == 0))),
        'RAY': fit(tiles(4+np.flatnonzero(pairs)), tiles(788+pairs[pairs > 0])),
    }
    for name, model in models.items():
        for param, values in model.items():
            data = ', '.join(f'{v:.5f}' for v in values)
            print(f'priv const GLOW_{name}_{param}:[f32;{len(values)}] = [{data}]')


if __name__ == '__main__':
    main()
