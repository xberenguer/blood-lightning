#!/usr/bin/env python3
"""Fit the shared 60 Hz pulse model. Usage: fit_weather.py DECODED_DIR pulses.bin"""

import argparse
import json
from pathlib import Path

import numpy as np


# Offsets from the strike, with single-frame detail around the sharp attack.
KNOTS = np.array([-16, -12, -10, -8, -6, -5, -4, -3, -2, -1, 0, 1, 3, 5,
                  7, 10, 13, 16, 20, 25, 30, 38, 41])
GRID = np.arange(KNOTS[0], KNOTS[-1] + 1)
PROTOTYPES = (5, 6)


def read_source(root):
    events = json.loads((root / 'live.json').read_text())['events']
    track = np.fromfile(root / 'track.bin', 'u1', count=5 * 324000).reshape(5, -1)
    if len(events) != 780 or sum(e['len'] for e in events) != 41340:
        raise ValueError('Unexpected reference score')
    for e in events:
        start, length = e['start'], e['len']
        wave = track[2:, start:start + length].astype(float)
        visible = e['kind'] == 'bolt'
        if bool(wave[1].any()) != visible or not wave[0].any() or not wave[2].any():
            raise ValueError('Event and track disagree')
        # The branching sequence will be synthesized from the single pulses.
        if len(e['m']) == 1:
            yield visible, length, e['peak'] - start, wave


def peak_model(peaks):
    """Interpolate marginal quantiles with correlated ranks driven by LED rank.

    Estimate how far to scatter the two other ranks by matching the observed
    Pearson correlations. Reflect at each end to keep the marginals uniform.
    """
    table = np.rint(np.quantile(peaks, np.linspace(0, 1, 17), axis=0))
    rank = np.arange(257)
    led = np.interp(rank, np.arange(17) * 16, table[:, 2])
    offsets = np.linspace(-1, 1, 33)
    radii = []
    for ch in (0, 1):
        if not peaks[:, ch].any():
            radii.append(0)
            continue
        target = np.corrcoef(peaks[:, ch], peaks[:, 2])[0, 1]
        errors = []
        for radius in range(129):
            shifted = rank[:, None] + np.rint(radius * offsets)
            reflected = 256 - abs(shifted % 512 - 256)
            values = np.interp(reflected, np.arange(17) * 16, table[:, ch])
            corr = np.corrcoef(values.ravel(), np.repeat(led, len(offsets)))[0, 1]
            errors.append(abs(target - corr))
        radii.append(np.argmin(errors))
    return [*table.ravel(), *radii]


def clusters(curves, count):
    """Deterministic Lloyd clustering in joint peak-normalized frame space."""
    x = curves.reshape(len(curves), -1)
    # Split the highest-error cluster using per-frame standard deviations.
    centers = x.mean(axis=0, keepdims=True)
    labels = np.zeros(len(x), dtype=int)
    while len(centers) < count:
        energy = ((x - centers[labels]) ** 2).sum(axis=1)
        group = np.bincount(labels, weights=energy).argmax()
        spread = x[labels == group].std(axis=0)
        centers = np.vstack([centers, centers[group] + spread])
        for _ in range(60):
            dist = np.array([((x - center) ** 2).sum(axis=1) for center in centers])
            updated = dist.argmin(axis=0)
            if np.array_equal(labels, updated):
                break
            labels = updated
            centers = np.array([x[labels == i].mean(axis=0) for i in range(len(centers))])
    sizes = np.bincount(labels)
    if len(sizes) != count or sizes.min() < 3:
        raise ValueError('Insufficient support for joint prototypes')
    return [curves[labels == i] for i in np.argsort(-sizes, kind="stable")]


def prototype(curves):
    # Fit to the actual linear interpolator. Preserve a silent majority at
    # either edge, so long outliers cannot leave the whole cluster glowing.
    basis = np.array([np.interp(GRID, KNOTS, row) for row in np.eye(len(KNOTS))])
    levels = np.linalg.lstsq(basis.T, curves.mean(axis=0), rcond=None)[0]
    levels[(curves[:, KNOTS - GRID[0]] == 0).mean(axis=0) >= 0.5] = 0
    levels[KNOTS == 0] = 1
    return np.rint(255 * levels.clip(0, 1))


def fit(root):
    events = list(read_source(root))
    headers, shapes = [], []
    for visible, count in enumerate(PROTOTYPES):
        rows = [(d, r, w) for v, d, r, w in events if v == visible]
        durations = np.array([d for d, _, _ in rows])
        rises = np.array([r for _, r, _ in rows])
        peaks = np.array([w.max(axis=1) for _, _, w in rows])
        if len(rows) != (486, 293)[visible] or len(np.unique(durations)) != 11:
            raise ValueError('Unexpected type or duration distribution')
        for d in np.unique(durations):
            headers.extend([d, round(255 * (durations <= d).mean()),
                            round(8 * rises[durations == d].mean())])
        headers.extend(peak_model(peaks))
        channels = (0, 1, 2) if visible else (0, 2)
        curves = np.array([
            [np.interp(GRID, np.arange(d) - r, w[ch] / peak[ch], left=0, right=0)
             for ch in channels] for (d, r, w), peak in zip(rows, peaks)
        ]).transpose(0, 2, 1)
        groups = clusters(curves, count)
        cumulative = 0
        for group in groups:
            cumulative += len(group)
            shapes.append(round(255 * cumulative / len(rows)))
            shapes.extend(prototype(group).ravel())
        print(('cloud', 'bolt')[visible], 'cluster sizes', [len(g) for g in groups])
    # Both kind headers, common time grid biased by 16, then weighted curves.
    model = np.array([*headers, *(KNOTS + 16), *shapes])
    if model.size != 850 or model.min() < 0 or model.max() > 255:
        raise ValueError('Invalid pulse model')
    return model.astype('u1').tobytes()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Directory with live.json and track.bin')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    model = fit(args.source)
    args.output.write_bytes(model)
    print(len(model), 'bytes')
