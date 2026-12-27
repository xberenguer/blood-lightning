"""Compile the isolated field and current solvers. No desktop, hardware or network access."""
from pathlib import Path
import os, shutil, subprocess, tempfile

ROOT = Path(__file__).resolve().parent
def compile_package(source, target):
    compiler=os.environ.get('BLOOD') or shutil.which('blood') or str(Path.home()/'.local/share/blood-lightning-tools/bin/blood')
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        work=Path(tmp).resolve()
        shutil.copytree(source/'src',work/'src')
        shutil.copy2(source/'package.blood',work)
        env=dict(os.environ,BLOOD_DB=str(work/'store'),BLOOD_DAEMON='0',TMPDIR=str(work))
        for args in (['check'],['lint'],['build','--release','-o',target.name]):
            subprocess.run([compiler,*args],cwd=work,env=env,check=True)
        (work/target.name).replace(target)
    print(target.name,target.stat().st_size,'bytes')
def build():
    compile_package(ROOT, ROOT/'out'/'storm-field')
    compile_package(ROOT/'pulse', ROOT/'out'/'storm-pulse')

if __name__=='__main__':
    build()
