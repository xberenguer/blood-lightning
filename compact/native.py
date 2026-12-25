"""Transform and restore the native tables once, before rendering.

The source tables and the web renderer keep their normal layout. The native
build changes the storage of four constants before any LLVM optimization.
Blood's indexing and bounds checks stay in place.
"""
from pathlib import Path
import lzma
import re
import shutil
from zlib import crc32

from . import pack_bolts, pack_timing
from .runtime import shrink

HERE = Path(__file__).resolve().parent
TABLES = {602686: 'profiles', 289380: 'cues', 73872: 'glow', 7020: 'meta'}


def encode():
    def read(name):
        return (HERE.parent/'data'/f'{name}.bin').read_bytes()

    bolts, cues, glow, meta = map(read, ('bolts', 'cues', 'glow', 'meta'))
    # Group like fields in adjacent bytes. Repeated values then share context.
    header = b''.join(meta[i::9] for i in range(9))
    halo, paths, offsets = pack_bolts.pack(bolts)
    timing = pack_timing.pack(cues, glow, meta)
    # Separate XZ streams reset the statistical model at natural boundaries.
    # lc and pb are the literal and position context bits for LZMA2.
    streams = [('Metadata', header, 3, 0), ('Halo', halo, 4, 0),
               ('Paths', paths, 3, 0), ('Subcell offsets', offsets, 0, 0),
               ('Diffuse light', timing[:73872], 0, 2), ('Timing', timing[73872:], 4, 0)]
    payload = bytearray()
    for label, raw, lc, pb in streams:
        filters = [dict(id=lzma.FILTER_LZMA2, preset=6 | lzma.PRESET_EXTREME,
                        dict_size=1 << 20, lc=lc, lp=0, pb=pb)]
        block = lzma.compress(raw, filters=filters, check=lzma.CHECK_CRC32)
        print(f'{label}: {len(block)} bytes')
        payload.extend(block)
    split = len(header) + len(halo) + len(paths) + len(offsets)
    return bytes(payload), split + len(timing), split, [crc32(x) for x in (bolts,cues,glow,meta)]


def prepare(work):
    block, size, split, checks = encode()
    src = work/'src'
    (src/'direct.blood').unlink()
    for path in HERE.glob('*.blood'):
        shutil.copyfile(path, src/path.name)
    with (src/'packed.blood').open('w') as f:
        print('namespace lightning', file=f)
        print(f'pub const DECODE_BYTES:u64 = {size}', file=f)
        print(f'pub const TIMING_START:u64 = {split}', file=f)
        for name, check in zip(('BOLT','CUE','GLOW','META'), checks):
            print(f'pub const {name}_CRC:u32 = {check}', file=f)
        literal = ''.join('\\x%02x'%x for x in block)
        print(f'pub const PACKED:[u8; {len(block)}] = b"{literal}"', file=f)
    print('Packed tables', len(block), 'bytes')


def storage(module):
    # Blood 0.0.22 names globals by hash. Match only the expected array type
    # and a byte-exact initializer. Reject missing or ambiguous matches.
    text = module.read_text()
    for n, name in TABLES.items():
        filename = 'bolts' if name == 'profiles' else name
        raw = (HERE.parent/'data'/f'{filename}.bin').read_bytes()
        pattern = rf'^(@qconst_val_[a-f0-9]+) = hidden constant \[{n} x i8\] c"(.*)", align 1$'
        (symbol, literal), = re.findall(pattern, text, re.M)
        value = re.sub(rb'\\(\\|[0-9A-Fa-f]{2})',
                       lambda m: b'\\' if m[1] == b'\\' else bytes([int(m[1], 16)]),
                       literal.encode())
        if value != raw:
            raise ValueError(f'Unexpected Blood initializer for {name}')
        text = re.sub(pattern, f'{symbol} = hidden global [{n} x i8] zeroinitializer, align 8', text, flags=re.M)
        text, count = re.subn(rf'^declare i64 @storm_{name}\(\).*$', 
            f'define hidden i64 @storm_{name}() alwaysinline {{\n  ret i64 ptrtoint (ptr {symbol} to i64)\n}}',
            text, flags=re.M)
        if count != 1:
            raise ValueError(f'Unexpected address declaration for {name}')
    module.write_text(text)


def link(work, run):
    ir = work/'ir'
    shrink(ir, native=True)
    run('llvm-link',*sorted(ir.glob('*.ll')),'-S','-o','all.ll')
    storage(work/'all.ll')
    run('opt','-passes=internalize,globaldce','-internalize-public-api-list=main','all.ll','-o','app.bc')
    libs = re.search(r'libs: \[(.*?)\]', (work/'package.blood').read_text())[1]
    run('clang','-O3','-ffp-contract=off','-fuse-ld=lld','app.bc',
        '-Wl,--gc-sections,--icf=safe,--build-id=none,-z,now,-z,relro',
        *['-l'+lib for lib in re.findall('"([^"]+)"',libs)],'-o','unstripped')
    run('llvm-strip','--strip-sections','unstripped','-o','lightning')
