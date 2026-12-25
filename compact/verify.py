"""Byte-for-byte test of the native loader, without a window or keyboard."""

from pathlib import Path
import subprocess
import tempfile


def verify_tables(root, stage, compile_in):
    sources = {'PROFILES':'bolts', 'CUES':'cues', 'GLOW':'glow', 'META':'meta',
               'BASE':'base', 'ODDS':'odds', 'PHASES':'phases', 'GLYPHS':'glyphs'}
    with tempfile.TemporaryDirectory(prefix='blood-table-test-') as d:
        work = Path(d)
        stage(work)
        entry = work/'src/main.blood'
        prefix = entry.read_text().split('pub fn main()')[0]
        output = ''.join(f'        if Sys.out(1,{key})!={key}.len().to_i64() {{ return 2 }}\n'
                         for key in sources)
        entry.write_text(prefix + '''pub fn main() -> u8 {
    provide { Storage, Sys, std.Unsafe } {
        if !load_tables() { return 1 }
''' + output + '''        0
    }
}
''')
        exe = compile_in(work)
        raw = subprocess.check_output([exe], timeout=30)
        cursor = 0
        for name in sources.values():
            original = (root/'data'/f'{name}.bin').read_bytes()
            if raw[cursor:cursor+len(original)] != original:
                raise RuntimeError(f'Lossless reconstruction failed for {name}.bin')
            cursor += len(original)
        if len(raw) != cursor:
            raise RuntimeError('Unexpected bytes after the last table')
        print(f'Exact match: {len(sources)} tables, {cursor} bytes')
