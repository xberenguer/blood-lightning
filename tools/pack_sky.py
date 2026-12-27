"""Replace the staged sky profiles with one lossless fifth-difference stream."""

from itertools import pairwise
from pathlib import Path
import re
from string import Template
from struct import Struct

ROWS = 238
CURVES = ("CLOUD_PIVOT", "CLOUD_GAIN", "CLOUD_CURVE", "CLOUD_TEXTURE", "CLOUD_RIM")
SCALE = 10_000_000
F32 = Struct("<f")
TABLE = re.compile(rf"^priv const (CLOUD_\w+):\[f32;{ROWS}\] = \[([^\]]+)\]$", re.M)


def _scaled(literal: str, location: str) -> int:
    # Read the seven decimal places directly. Never round a new source format.
    if not re.fullmatch(r"-?[0-9]+\.[0-9]{7}", literal):
        raise ValueError(f"{location}: expected seven decimal places, got {literal!r}")
    value = int(literal.replace(".", ""))
    if not -(1 << 31) <= value < 1 << 31:
        raise ValueError(f"{location}: scaled value outside i32")

    # Blood rounds twice: i32 -> f32, then f32 division. Compare bits for -0 too.
    numerator = F32.unpack(F32.pack(value))[0]
    if F32.pack(numerator / SCALE) != F32.pack(float(literal)):
        raise ValueError(f"{location}: cannot reconstruct {literal} exactly as f32")
    return value


def _encode(values: list[int]) -> bytes:
    # Each pass starts at zero, with no reset between curves. The first four
    # passes and the original samples are exactly the decoder's five running sums.
    for order in range(1, 6):
        values = [b - a for a, b in pairwise([0, *values])]
        if any(not -(1 << 31) <= v < 1 << 31 for v in values):
            raise ValueError(f"sky difference of order {order} overflows i32")

    data = bytearray()
    for delta in values:
        n = 2 * delta if delta >= 0 else -2 * delta - 1
        # n is a signed i32 in Blood. At most five groups, last shift <= 28.
        if n >= 1 << 31:
            raise ValueError("sky zigzag code exceeds nonnegative i32")
        while n >= 128:
            data.append((n & 127) | 128)
            n >>= 7
        data.append(n)
    return bytes(data)


DECODER = Template("""priv const FIT:[u8;$size] = [$data]

pub fn expand(fit:std.ffi.MutPtr<f32>) needs { std.Unsafe } {
    let pos=0u64
    let a=0i32
    let b=0i32
    let c=0i32
    let d=0i32
    let e=0i32
    for i in 0..${count}u64 {
        let n=0i32
        let shift=0i32
        loop {
            let part=FIT[pos]
            pos+=1
            n=n|((part&127).to_i32()<<shift)
            if part<128 { break }
            shift+=7
        }
        let delta=if (n&1)==0 { n/2 } else { -1-n/2 }
        a+=delta
        b+=a
        c+=b
        d+=c
        e+=d
        fit.write_at(CELLS+i,e.to_f32()/${scale}.0)
    }
}
""")


def _replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one staged occurrence of {old!r}")
    return text.replace(old, new)


def pack_sky(src: Path) -> None:
    """Run on build.stage's private src copy, before compilation or tests."""
    if src.resolve() == Path(__file__).resolve().parents[1] / "src":
        raise ValueError("refusing to pack the source tree in place")
    sky_path = src / "sky.blood"
    letters_path = src / "letters.blood"
    sky = sky_path.read_text()
    letters = letters_path.read_text()

    if f"pub const ROWS:u64 = {ROWS}" not in (src / "assets.blood").read_text().splitlines():
        raise ValueError("unexpected sky row count")
    tables = TABLE.findall(sky)
    if tuple(name for name, _ in tables) != CURVES:
        raise ValueError(f"expected five [f32;{ROWS}] profiles in order {CURVES}")

    sky = TABLE.sub("", sky)
    values = []
    for name, body in tables:
        tokens = body.split(",")
        if len(tokens) != ROWS:
            raise ValueError(f"{name}: expected {ROWS} samples, got {len(tokens)}")
        sky = _replace_once(sky, f"{name}[y]", f"c.levels.read_at(CELLS+{len(values)}+y)")
        values.extend(_scaled(t.strip(), f"{name}[{i}]") for i, t in enumerate(tokens))
    if "CLOUD_" in sky:
        raise ValueError("unexpected sky profile declaration or use")

    data = _encode(values)
    sky += DECODER.substitute(
        size=len(data), data=",".join(map(str, data)), count=len(values), scale=SCALE
    )

    # Put the expanded curves above the 512 by 238 working levels.
    # One allocation keeps the eight-pointer Canvas small enough to copy.
    levels = "levels:std.ffi.MutPtr.from_raw<f32>(Sys.alloc(CELLS*4))"
    letters = _replace_once(letters, levels, levels.replace("CELLS*4", f"(CELLS+{len(values)})*4"))
    letters = _replace_once(letters, "    for i in 0..3290u64 {\n",
                            "    expand(c.levels)\n    for i in 0..3290u64 {\n")

    sky_path.write_text(sky)
    letters_path.write_text(letters)
