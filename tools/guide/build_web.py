"""Build only the offline interactive renderer with Blood 0.0.22 and LLVM."""
import sys,os,re,base64,tempfile,subprocess as sp
from pathlib import Path as P
here=P(__file__).resolve().parent
repo=here.parents[1]
sys.path.insert(0,str(repo))
import build

from compact.runtime import shrink

scratch=tempfile.TemporaryDirectory(prefix='blood-guide-')
tmp=P(scratch.name)
root=tmp/'ir-build'
root.mkdir();build.stage(root)
src=root/'src'
for p in src.glob('*tests.blood'):p.unlink()
for name in ['window','keyboard']:(src/f'{name}.blood').unlink()
p=src/'main.blood'
p.write_text(p.read_text().split('pub fn warn')[0]+(here/'webmain.blood').read_text())
p=src/'sky.blood'
s=p.read_text().replace('    let first = phase','    let control = std.ffi.Ptr.from_raw<u32>(2000000).read_at(2)\n    let first = phase')
for i,(name,offset,var,default) in enumerate([('raw','','u',81),('far','+673','v',154),('near','+1267','w',97)]):
 key=f'let {name} = strip(a.plane,row{offset},{var})'
 assert key in s
 s=s.replace(key,f'let {name} = if (control&{1<<i})==0 {{ {default}.0 }} else {{ strip(a.plane,row{offset},{var}) }}')
p.write_text(s)
p=src/'letters.blood'
p.write_text(p.read_text().replace('    gradients(c)','    let off=(std.ffi.Ptr.from_raw<u32>(2000000).read_at(2)&32)==0\n    gradients(c)').replace('let empty = z<','let empty = off || z<'))
env=dict(os.environ,BLOOD_DB=str(root/'store'),TMPDIR=str(root),BLOOD_DAEMON='0')
def run(*a):sp.run(a,cwd=root,env=env,check=True)
ir=root/'ir'
run(build.COMPILER,'build','--emit','ir','-o','ir')
shrink(ir)
run('llvm-link',*sorted(ir.glob('*.ll')),'-o','all.bc')
run('opt','-passes=internalize,globaldce,default<O2>,globaldce','-internalize-public-api-list=main','all.bc','-S','-o','draw.ll')
s=(root/'draw.ll').read_text()
s=re.sub('^target datalayout = .*','',s,flags=re.M)
s=re.sub('^target triple = .*','target triple = "wasm32-unknown-unknown"',s,flags=re.M)
s=s.replace('@main(', '@render(')
s=re.sub(' "(?:target-cpu|target-features|tune-cpu)"="[^"]*"','',s)
(root/'web.ll').write_text(s)
run('llc','-mtriple=wasm32-unknown-unknown','-O3','-filetype=obj','web.ll','-o','draw.o')
run('wasm-ld','--allow-undefined','--no-entry','--initial-memory=50331648','--max-memory=50331648','--export=render','--strip-all','draw.o','-o','../draw.wasm')

bundle=(here/'runtime.js').read_text()
data=base64.b64encode((tmp/'draw.wasm').read_bytes()).decode()
bundle+="\nfunction makeEngine(){return renderer(Uint8Array.from(atob('"+data+"'),c=>c.charCodeAt(0)))}\n"
(repo/'docs/render.js').write_text(bundle)
