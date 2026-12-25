"""Losslessly rearrange data/bolts.bin into byte planes for the outer XZ stream."""

import struct
from collections import Counter
from itertools import accumulate

_PROFILES = 299
_PATHS = 2332
_POINTS = 52528
_HEADER = struct.Struct("<288h4B180H")
_POINT = struct.Struct("<HHBB")


def _zig(value: int) -> int:
    return 2 * value if value >= 0 else -2 * value - 1


def _planes(words: list[int]) -> bytes:
    """Keep the low bytes together, followed by the high bytes."""
    return bytes(v & 255 for v in words) + bytes(v >> 8 for v in words)


def _subcell(offset: int, direction: int) -> int:
    # A signed five-bit offset ranges from -16 to +15. Keep the midpoint
    # tie at -16 in either direction, since +16 is not representable.
    return _zig(offset if offset == -16 else direction * offset)


def _byte_delta(value: int, previous: int) -> int:
    # Take the shortest signed difference modulo 256 before zigzag coding.
    return _zig((value - previous + 128) % 256 - 128)


def _offsets(offsets, moves, lengths):
    # Incoming and outgoing step directions predict the subcell displacement.
    # Put similar bends together in the stream. Preserve the tie order.
    groups = [bytearray() for _ in range(4096)]
    book = {v: i for i, (v, _) in enumerate(Counter(offsets).most_common(240))}
    if len(book) != 240:
        raise ValueError("Too few distinct subcell offsets")
    extra = bytearray()
    step = point = 0
    for length in lengths:
        if length == 0:
            continue
        turns = [63, *moves[step:step+length-1], 63]  # 63 marks an endpoint.
        for before, after in zip(turns, turns[1:]):
            key = ((before & 7) << 9) | ((after & 7) << 6) | ((before >> 3) << 3) | (after >> 3)
            v = offsets[point]
            if v in book:
                groups[key].append(book[v])
            else:
                # The top 16 codes carry four bits. Keep the other six in
                # traversal order so the decoder only needs one spill cursor.
                groups[key].append(240 + (v >> 6))
                extra.append(v & 63)
            point += 1
        step += length - 1
    starts = list(accumulate(map(len, groups), initial=0))
    return _planes(starts[:-1]) + _planes(book) + b''.join(groups) + extra


def pack(data: bytes) -> tuple[bytes, bytes, bytes]:
    """Return the halo, path and subcell streams for lightning.unpack_bolts."""
    if len(data) != 602686:
        raise ValueError("Unexpected bolts.bin size")

    lengths, start_x, offsets = [], [], []
    start_y, start_amp, start_width = bytearray(), bytearray(), bytearray()
    moves, amps, widths = bytearray(), bytearray(), bytearray()
    coefficients = [0] * (288 * _PROFILES)
    params = bytearray(4 * _PROFILES)
    histogram = []

    pos = 4 * _PROFILES
    for row, start in enumerate(struct.unpack_from("<299I", data)):
        if pos != start or pos + _HEADER.size > len(data):
            raise ValueError(f"Invalid profile offset at {row}")
        header = _HEADER.unpack_from(data, pos)
        pos += _HEADER.size
        # Group equal frequencies and parameters from all profiles.
        for i, value in enumerate(header[:288]):
            coefficients[i * _PROFILES + row] = _zig(value)
        for i, value in enumerate(header[288:292]):
            params[i * _PROFILES + row] = value
        # The tail is a reverse cumulative histogram.
        tail = header[292:]
        for a, b in zip(tail, tail[1:] + (0,)):
            if a < b:
                raise ValueError(f"Nonmonotone histogram in profile {row}")
            histogram.append(a - b)

        first = len(start_x)
        while True:
            if pos + 2 > len(data):
                raise ValueError(f"Missing terminator in profile {row}")
            count, = struct.unpack_from("<H", data, pos)
            pos += 2
            lengths.append(count)
            if count == 0 and len(start_x) > first:
                break
            if count < 2 or pos + count * _POINT.size > len(data):
                raise ValueError(f"Invalid path length in profile {row}")

            for i in range(count):
                x, y, amp, width = _POINT.unpack_from(data, pos)
                pos += _POINT.size
                if x > 511 * 32 or y > 237 * 32:
                    raise ValueError(f"Point outside profile {row}")
                # Nearest cell plus two signed five-bit subcell offsets.
                cx, cy = (x + 16) // 32, (y + 16) // 32
                if i == 0:
                    sx = sy = 1
                    start_x.append(cx)
                    start_y.append(cy)
                    start_amp.append(amp)
                    start_width.append(width)
                else:
                    dx, dy = cx - prev_x, cy - prev_y
                    if not (-3 <= dx <= 3 and -2 <= dy <= 2):
                        raise ValueError(f"Unencodable cell step in profile {row}")
                    # Predict that each axis keeps its last nonzero direction.
                    # Encode movement relative to it, then align the subcell
                    # offsets with the new direction to group similar bends.
                    moves.append((sx * dx + 3) | ((sy * dy + 2) << 3))
                    if dx:
                        sx = 1 if dx > 0 else -1
                    if dy:
                        sy = 1 if dy > 0 else -1
                    amps.append(_byte_delta(amp, prev_amp))
                    widths.append(_byte_delta(width, prev_width))
                ox = _subcell(x - 32 * cx, sx)
                oy = _subcell(y - 32 * cy, sy)
                offsets.append(ox | (oy << 5))
                prev_x, prev_y, prev_amp, prev_width = cx, cy, amp, width

    if pos != len(data) or len(start_x) != _PATHS or len(offsets) != _POINTS:
        raise ValueError("Unexpected bolts.bin layout")

    halo = _planes(coefficients) + params + _planes(histogram)
    paths = b"".join((_planes(lengths), _planes(start_x), start_y, start_amp,
                      start_width, moves, amps, widths))
    return halo, paths, _offsets(offsets, moves, lengths)
