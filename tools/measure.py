"""Run the Blood generator against the original 299 visible channels.

The temporary program streams one field at a time. The full 12,000-event
trace never has to sit on disk or in RAM. No display or LED is opened.
"""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from collections import deque
import numpy as np
import reference

sys.dont_write_bytecode = True
sys.path.insert(0, str(reference.ROOT))
import build

if len(sys.argv) != 2:
    raise SystemExit("Usage: python tools/measure.py path/to/full-detail-source")
original = Path(sys.argv[1]).resolve()
scratch = tempfile.TemporaryDirectory(prefix='blood-measure-')
root = Path(scratch.name)
reference.decode(original, root)
build.stage(root)
for module in ('window', 'keyboard', 'renderer_tests', 'weather_tests'):
    (root/'src'/f'{module}.blood').unlink()
entry = root/'src/main.blood'
prefix = entry.read_text().split('pub fn warn')[0]
entry.write_text(prefix.replace('data:[u8]', 'data:u64,length:u64') +
                 Path(__file__).with_suffix('.blood').read_text())
binary = build.compile_in(root)
os.chdir(root)
sky=np.memmap('sky.gray',mode='r',dtype='u1',shape=(68,238,16,512))
ch=np.fromfile('track.bin','<u2',offset=1620924)
assert sorted(ch[ch>0])==list(range(1,300))
glows=np.nonzero(ch)[0][np.argsort(ch[ch>0])]+4
assert list(glows)==sorted(glows)
def ref(i):
 n=glows[i];q=789+i
 return (sky[n//16,:,n%16],sky[q//16,:,q%16])
def props(g,b):
 mask=b>30
 c=(mask[:,1:]!=mask[:,:-1]).sum()+(mask[1:]!=mask[:-1]).sum()
 # Count the number of separated runs cut by each horizontal/vertical line
 # and approximate perimeter. Use a radius of 1 cell to close small gaps.
 u=np.logical_or(mask,np.roll(mask,1,axis=0))
 a=np.logical_or(u,np.roll(u,1,axis=1))
 x=(a[:,1:]&~a[:,:-1]).sum(1)
 y=(a[1:]&~a[:-1]).sum(0)
 def detail(r):return np.abs(g[:,r:].astype('i2')-g[:,:-r]).mean()
 return [mask.sum(),(b>90).sum(),(b>150).sum(),b.mean(),c,mask.sum()*2/max(1,c),np.maximum(0,x-1).sum()+np.maximum(0,y-1).sum(),g.mean(),g.std(),(g>150).sum(),(g>90).sum(),g[mask].mean() if np.any(mask) else 0,detail(1),detail(8),detail(32)]
# Compare the level sent to the keyboard at each event peak with the
# footprint of that flash. Measure the actual maps, before the palette.
import json
track = np.fromfile('track.bin','u1',count=1620000).reshape(5,-1)
events = json.loads(Path('live.json').read_text())['events']
reference_pairs = [[], []]
generated_pairs = [[], []]
for event in events:
 t = event['peak']
 k = int(track[0,t])+256*int(track[1,t])+3
 reference_pairs[int(event['kind']=='bolt')].append((sky[k//16,:,k%16].mean(),track[4,t]))
tab=[];seen=set();r=deque(maxlen=270);clouds=deque(maxlen=446);bad=[];samples=[];unique=set();glow=set();aps=[]
with subprocess.Popen([binary],stdout=subprocess.PIPE) as p:
 for i in range(12000):
  row=struct.unpack('<8Q',p.stdout.read(64))
  key,start,duration,rise,b,us,k,shape=row
  g=p.stdout.read(238*512)
  assert len(g)==238*512 and key not in seen
  seen.add(key);tab.append(row)
  assert hashlib.blake2b(g,digest_size=16).digest() not in glow
  glow.add(hashlib.blake2b(g,digest_size=16).digest())
  generated_pairs[b].append((np.frombuffer(g,"u1").mean(),k))
  if b:
   n=shape
   assert n not in r
   r.append(n)
   data=p.stdout.read(238*512)
   sig=hashlib.blake2b(data,digest_size=16).digest()
   assert sig not in unique
   unique.add(sig)
   c=np.frombuffer(data,'u1').reshape(238,512)
   a=np.frombuffer(g,'u1').reshape(238,512)
   if c.max()<60 or (c>30).sum()<24:bad.append((i,n,int(c.max()),(c>30).sum(),key))
   if len(samples)<1495:samples.append(props(a,c))
  else:
   assert shape not in clouds
   clouds.append(shape)
   if len(aps)<1458:aps.append(np.frombuffer(g,'u1').mean())
 assert p.wait()==0
v=np.array(tab,dtype='u8')
print('events, bolts, hours, events/min, peak LED',len(glow),len(unique),v[-1,1]/216000,len(v)*3600/v[-1,1],v[:,6].max())
print('microseconds median/p95/p99/max per event',np.percentile(v[:,5],[50,95,99,100]),'bad',len(bad),bad[:6])
a=np.array([props(*ref(i)) for i in range(299)])
print('Diffuse mean',np.mean(aps))
for name,u,w in zip('area30 core90 hot150 meanPower perimeter width sideRuns glowMean glowStd area150 area90 haloUnderRay delta1 delta8 delta32'.split(),a.T,np.array(samples).T):
 print(name,'means',round(u.mean(),3),round(w.mean(),3),'medians',round(np.median(u),3),round(np.median(w),3))
assert not bad
for i,label in enumerate(('cloud-only','bolt')):
 ref_corr,gen_corr = [np.corrcoef(np.array(pairs[i]).T)[0,1] for pairs in (reference_pairs,generated_pairs)]
 print(label,'map mean vs peak-tick keyboard level, Pearson r',round(ref_corr,4),round(gen_corr,4))
 assert abs(ref_corr-gen_corr)<0.08

os.chdir(reference.ROOT)
scratch.cleanup()
