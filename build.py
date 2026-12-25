#!/usr/bin/env python3
"""Local build for ARM64 Linux. Generates no runtime helpers."""
from pathlib import Path
import os, shutil, sys, subprocess as sp, tempfile, tarfile

ROOT = Path(__file__).resolve().parent
COMPILER = os.environ.get("BLOOD") or shutil.which("blood") or str(Path.home()/".local/share/blood-lightning-tools/bin/blood")
def check_profiles(data):
    # Verify every variable-length stroke before the compiler embeds it.
    cursor = 4 * 299
    for i in range(299):
        start = int.from_bytes(data[4*i:4*i+4], 'little')
        if cursor != start or cursor+941 >= len(data):
            raise ValueError(f'Invalid start for profile {i}')
        cursor += 940
        if not any(data[cursor:cursor+2]):
            raise ValueError(f'Empty profile {i}')
        while cursor+1 < len(data) and any(data[cursor:cursor+2]):
            length = int.from_bytes(data[cursor:cursor+2], 'little')
            if length < 2:
                raise ValueError(f'Invalid path in profile {i}')
            cursor += 2 + length*6
        if cursor+1 >= len(data):
            raise ValueError(f'Unterminated profile {i}')
        cursor += 2
    if cursor != len(data):
        raise ValueError('Unexpected data after the last profile')


def stage(work):
    shutil.copytree(ROOT/'src',work/'src')
    shutil.copyfile(ROOT/'package.blood',work/'package.blood')
    (work/'src/direct.blood').write_text('namespace lightning\npub fn load_tables() -> bool { true }\n')
    with (work/'src/data.blood').open('w') as f:
        print('namespace lightning',file=f)
        for symbol,filename,size in [('GLYPHS','glyphs.bin',412),('PROFILES','bolts.bin',602686),
                                      ('ODDS', 'odds.bin', 84),
                                      ('PHASES', 'phases.bin', 6),
                                      ('META', 'meta.bin', 7020),
                                      ('BASE', 'base.bin', 292),
                                      ('CUES', 'cues.bin', 289380),
                                      ('GLOW', 'glow.bin', 73872)]:
            data=(ROOT/'data'/filename).read_bytes()
            if len(data) != size:
                raise ValueError('Unexpected size for '+filename)
            if symbol == 'PROFILES':
                check_profiles(data)
            if symbol == 'PHASES' and (data[0] != 0 or list(data) != sorted(set(data))):
                raise ValueError('Invalid lightning stage boundaries')
            if symbol == 'META':
                for i in range(780):
                    t = 9*i
                    first = int.from_bytes(data[t+6:t+8], 'little')
                    count = data[t+8]
                    if count not in (1,6) or first+count > (486 if i<486 else 299):
                        raise ValueError(f'Invalid lightning fields in profile {i}')
                    if count > 1 and (i < 486 or data[t] <= (ROOT/'data/phases.bin').read_bytes()[-1]):
                        raise ValueError(f'Invalid stage duration in profile {i}')
            literal=''.join('\\x%02x'%x for x in data)
            print(f'pub const {symbol}: [u8; {len(data)}] = b"{literal}"',file=f)

def compile_in(work, verify=False):
    env=dict(os.environ, LIBRARY_PATH=str(work), BLOOD_DB=str(work/'store'),TMPDIR=str(work), BLOOD_DAEMON='0')
    def run(*args):
        sp.run(args,cwd=work,env=env,check=True)
    if verify:
        for action in ('test','check','lint'):
            run(COMPILER,action,*(['--release','--timeout','120'] if action=='test' else []))
    from compact import native
    native.prepare(work)
    if verify:
        run(COMPILER, 'check')
        run(COMPILER, 'lint')
    run(COMPILER,'build','--emit','ir','-o','ir')
    native.link(work, run)
    return work/'lightning'

def bundle(exe):
    name = exe.with_name('Blood-Lightning.tar.xz')
    files = [exe,ROOT/'RUN.txt',ROOT/'CREDITS.txt',*sorted((ROOT/'LICENSES').glob('*.txt'))]
    with tarfile.open(name.with_suffix('.new'), 'w:xz',format=tarfile.USTAR_FORMAT,preset=5) as archive:
        for src in files:
            info = tarfile.TarInfo('Blood Lightning/'+(src.name if src==exe else str(src.relative_to(ROOT))))
            info.mode = 0o755 if src==exe else 0o644
            info.size = src.stat().st_size
            with src.open('rb') as data:
                archive.addfile(info,data)
    name.with_suffix('.new').replace(name)
    print(name.name, name.stat().st_size, 'bytes with notices,', sum(f.stat().st_size for f in files),'bytes unpacked')

def build():
    with tempfile.TemporaryDirectory(prefix='.blood-lightning-build-') as temp:
        work=Path(temp)
        stage(work)
        output=compile_in(work,'--verify' in sys.argv)
        if '--verify' in sys.argv:
            from compact.verify import verify_tables
            verify_tables(ROOT, stage, compile_in)
        target=ROOT/'dist'
        target.mkdir(exist_ok=True)
        shutil.copyfile(output,target/'.lightning.new')
        (target/'.lightning.new').chmod(0o755)
        (target/'.lightning.new').replace(target/'blood-lightning')
        print('blood-lightning',output.stat().st_size,'bytes')
        bundle(target/'blood-lightning')
if __name__=='__main__':
    build()
