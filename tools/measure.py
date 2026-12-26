"""Compare distributions of generated flashes to the reference. No window or LED."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build

def source(folder):
    atlas=np.memmap(folder/'sky.gray',mode='r',dtype='u1',shape=(68,238,16,512))
    times=np.fromfile(folder/'track.bin','u1',count=1620000).reshape(5,-1)
    keys=np.fromfile(folder/'track.bin','<u2',offset=1620924)
    def tile(i):return atlas[i//16,:,i%16]
    for item in json.loads((folder/'live.json').read_text())['events']:
        t=item['peak']
        n=int(times[0,t])+256*int(times[1,t])-1
        yield tile(4+n),tile(788+int(keys[n])) if keys[n] else None, times[4,t]

def sample(root,n,save,seed):
    build.stage(root)
    for mod in ['window','keyboard','renderer_tests','weather_tests','phase_tests']:
        (root/'src'/f'{mod}.blood').unlink(missing_ok=True)
    entry=root/'src/main.blood'
    prefix=entry.read_text().split('pub fn warn')[0]
    main=Path(__file__).with_suffix('.blood').read_text()
    entry.write_text(prefix.replace('data:[u8]', 'data:u64,length:u64') + main.replace("STORM_SEED",str(seed)+"u64").replace("SAMPLES",f"{n}u64"))
    executable=build.compile_in(root)
    stats=[]
    hashes=[set(),set()]
    def read(stream,kind):
        raw=stream.read(512*238)
        assert len(raw)==512*238
        digest=hashlib.blake2b(raw,digest_size=16).digest()
        assert digest not in hashes[kind]
        hashes[kind].add(digest)
        return np.frombuffer(raw,'u1').reshape(238,512)
    with subprocess.Popen([executable],stdout=subprocess.PIPE) as p:
        for i in range(n):
            row=struct.unpack('<10Q',p.stdout.read(80))
            stats.append(row)
            g,b=read(p.stdout,0), None
            if row[4]:
                b=read(p.stdout,1)
                if save and len(hashes[1])<=40:
                    with (save/f"bolt-{len(hashes[1]):02d}.pgm").open('wb') as f:
                        f.write(b'P5\n512 238\n255\n'+b.tobytes())
            yield g,b,row[6]
        assert p.wait()==0
    d=np.array(stats,'u8')
    print('events, visible, multi, simulated hours',len(hashes[0]),len(hashes[1]),(d[:,9]>1).sum(),round(d[-1,1]/216000,2))
    for name,t in [('prepare',d[:,7]),('draw',d[:300,8])]:
        print(name,'microseconds 50/95/99/max',np.percentile(t,[50,95,99,100]).round(1))

def summarize(stream):
    maps,glows=[],[[],[]]
    for g,b,k in stream:
        glows[int(b is not None)].append((g.mean(),g.std(),k))
        if b is None: continue
        mask=b>30
        area=mask.sum()
        edges=(mask[:,1:]!=mask[:,:-1]).sum()+(mask[1:]!=mask[:-1]).sum()
        y,x=np.nonzero(mask)
        maps.append([area,(b>90).sum(),(b>150).sum(),b.mean(),edges,2*area/max(edges,1),
                     np.ptp(x),np.ptp(y),g[mask].mean(),b.max()])
    a=np.array(maps)
    for key,k in zip('area30 core90 hot150 power perimeter width dx dy nearGlow maximum'.split(),a.T):
        print(f'{key:<10}',np.round(np.r_[k.mean(),np.percentile(k,[10,50,90])],3))
    for name,group in zip(('cloud','bolt'),glows):
        v=np.array(group)
        print(name,'light, deviation, keyboard',v.mean(0).round(3),'r',np.corrcoef(v[:,0],v[:,2])[0,1].round(3))
    print('weak channels',np.count_nonzero((a[:,0]<24)|(a[:,-1]<60)))
    return a

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('reference', type=Path, help='Full-detail source folder or its decoded maps')
    ap.add_argument('--count',type=int,default=12000)
    ap.add_argument("--seed",type=int,default=17318341)
    ap.add_argument('--examples',type=Path)
    args=ap.parse_args()
    if args.count < 300 or not 0 <= args.seed < 2**64:
        ap.error('Use at least 300 events and an unsigned 64-bit seed.')
    if args.examples:
        args.examples.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='generated-storm-') as tmp:
        root=Path(tmp)
        folder=args.reference
        if not (folder/'sky.gray').is_file():
            import reference
            folder=root/'decoded'
            folder.mkdir()
            reference.decode(args.reference,folder)
        print('Original peaks. Mean, 10th, 50th and 90th percentile')
        ref=summarize(source(folder))
        print('Generated peaks for seed',args.seed)
        measured=summarize(sample(root,args.count,args.examples,args.seed))
        assert measured[:,0].min() >= 24 and measured[:,-1].min() >= 60
