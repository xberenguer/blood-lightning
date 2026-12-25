"""Lossless prefilter for the procedural edition's glow and timing tables."""

import math

FRAMES = 41340
ROWS = 486
FIELDS = 76


def _check_frames(cues: bytes, meta: bytes) -> None:
    """Check every omitted byte against the rules in tools/fit_weather.py."""
    if len(meta) != 780 * 9 or sum(meta[::9]) != FRAMES:
        raise ValueError("Invalid timing metadata")
    start = 0
    for event, (n, rise) in enumerate(zip(meta[::9], meta[1::9])):
        if rise >= n:
            raise ValueError(f"Invalid peak in event {event}")
        block = cues[start:start + 7 * n]
        start += len(block)
        fixed = {0, rise, n - 1}
        for channel in range(3):
            wave = block[channel::7]
            slopes = bytearray(n)
            previous = last = 0
            for i in range(1, n):
                delta = wave[i] - wave[i - 1]
                if not delta:
                    continue
                if not wave[i] or not wave[i - 1]:
                    fixed.update((i - 1, i))
                if previous * delta < 0:
                    fixed.update(range(last, i))  # Include the whole flat extremum.
                elif previous and last == i - 1:
                    slopes[last] = round(abs(2 * previous * delta / (previous + delta)))
                previous, last = delta, i
            if slopes != block[4 + channel::7]:
                raise ValueError(f"Unexpected slopes in event {event}, channel {channel}")

        window = bytearray(n)
        anchors = sorted(fixed)
        for lo, hi in zip(anchors, anchors[1:]):
            span = hi - lo
            if span >= 3:
                for k in range(1, span):
                    # Preserve the original fit at the two half-integer ties
                    # independently of the build host's math library.
                    if 4 * k == span:
                        window[lo + k] = 127
                    elif 4 * k == 3 * span:
                        window[lo + k] = 128
                    else:
                        window[lo + k] = round(255 * math.sin(math.pi * (k / span)) ** 2)
        if window != block[3::7]:
            raise ValueError(f"Unexpected phase window in event {event}")


def pack(cues: bytes, glow: bytes, meta: bytes) -> bytes:
    """Return two glow planes followed by three reversed cue delta planes."""
    if len(cues) != 7 * FRAMES or len(glow) != 2 * ROWS * FIELDS:
        raise ValueError("Invalid timing table size")
    _check_frames(cues, meta)

    # Transpose the base-90 pairs by field. Splitting at five bits puts the
    # common multiples of 32 in the percentile deltas on a byte boundary.
    plane = ROWS * FIELDS
    out = bytearray(2 * plane)
    for row in range(ROWS):
        previous = 0
        for field in range(FIELDS):
            pos = 2 * (row * FIELDS + field)
            a, b = glow[pos] - 35, glow[pos + 1] - 35
            if not (0 <= a < 90 and 0 <= b < 90):
                raise ValueError(f"Invalid glow digits at byte {pos}")
            value = a * 90 + b
            if field < 44:
                offset = value - 4050
                value = 2 * offset if offset >= 0 else -2 * offset - 1
            elif 49 <= field < 64:
                value, previous = value - previous, value
                if value < 0:
                    raise ValueError(f"Decreasing glow percentiles in row {row}")
            index = field * ROWS + row
            out[index] = value >> 5
            out[plane + index] = value & 31

    # Backwards puts the smooth tails first. Keep sky and keys adjacent
    # so the compressor can reuse their similar curves.
    for channel in (0, 2, 1):
        previous = 0
        for sample in reversed(cues[channel::7]):
            out.append((sample - previous) & 255)
            previous = sample
    return bytes(out)
