#!/usr/bin/env python3
"""Local build for ARM64 Linux. Generates no runtime helpers."""
from pathlib import Path
import os, re, shutil, sys, subprocess as sp, tempfile, tarfile

ROOT = Path(__file__).resolve().parent
COMPILER = os.environ.get("BLOOD") or shutil.which("blood") or str(Path.home()/".local/share/blood-lightning-tools/bin/blood")

def stage(work):
    from tools.pack_sky import pack_sky
    shutil.copytree(ROOT/'src',work/'src')
    shutil.copyfile(ROOT/'package.blood',work/'package.blood')
    pack_sky(work/'src')


def compile_in(work, verify=False):
    env=dict(os.environ, LIBRARY_PATH=str(work), BLOOD_DB=str(work/'store'),TMPDIR=str(work), BLOOD_DAEMON='0')
    def run(*args):
        sp.run(args,cwd=work,env=env,check=True)
    if verify:
        for action in ('test','check','lint'):
            run(COMPILER,action,*(['--release','--timeout','120'] if action=='test' else []))
    from tools.runtime import shrink
    run(COMPILER,'build','--emit','ir','-o','ir')
    ir = work/'ir'
    shrink(ir)
    run('llvm-link',*sorted(ir.glob('*.ll')),'-o','all.bc')
    run('opt','-passes=internalize,globaldce','-internalize-public-api-list=main','all.bc','-o','app.bc')
    libs = re.search(r'libs: \[(.*?)\]', (work/'package.blood').read_text())[1]
    run('clang','-O3','-ffp-contract=off','-fuse-ld=lld','app.bc',
        '-Wl,--gc-sections,--icf=safe,--build-id=none,-z,now,-z,relro,-z,common-page-size=65536',
        *['-l'+lib for lib in re.findall('"([^"]+)"',libs)],'-o','unstripped')
    run('llvm-strip','--strip-sections','unstripped','-o','lightning')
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
        target=ROOT/'dist'
        target.mkdir(exist_ok=True)
        shutil.copyfile(output,target/'.lightning.new')
        (target/'.lightning.new').chmod(0o755)
        (target/'.lightning.new').replace(target/'blood-lightning')
        print('blood-lightning',output.stat().st_size,'bytes')
        bundle(target/'blood-lightning')
if __name__=='__main__':
    build()
