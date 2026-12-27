"""Conditional current-tail experiment for the Säntis 2021-07-24 flash."""
import argparse
import csv
import hashlib
from pathlib import Path
import struct
import subprocess
from urllib.request import Request, urlopen

import numpy as np

EXE = Path(__file__).resolve().parent/'out'/'storm-pulse'
URL = 'https://zenodo.org/api/records/14035777/files/dgtz2_ch1.dat/content'
FILES = [
    ('Santis-current.header', 0, 23, '28cc4b8bade766f1e2e99f0802cdb222a9c6e3f1202fb73dc381a9439f669be9'),
    ('Santis-950-995.raw', 95000024, 99500023, 'ba019a7db5390365b098fcc75212c6b0bc2e4d047e869046fa360924c76646d9')
]
DT = 0.5e-6

def source(directory, fetch):
    pieces = []
    for name, a, b, checksum in FILES:
        path = directory/name
        if fetch and not path.exists():
            req = Request(URL, headers={'Range':f'bytes={a}-{b}'})
            with urlopen(req,timeout=40) as stream:
                if stream.getheader('Content-Range') != f'bytes {a}-{b}/240000024':
                    raise ValueError('Server did not return the requested range')
                raw = stream.read(b-a+2)
            if hashlib.sha256(raw).hexdigest() != checksum:
                raise ValueError('Unexpected response')
            path.parent.mkdir(exist_ok=True,parents=True)
            with path.open('xb') as out:
                out.write(raw)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != checksum:
            raise ValueError('Data version mismatch')
        pieces.append(raw)
    gain, offset, step = struct.unpack('>ddd', pieces[0])
    assert step == 2e-8
    counts = np.frombuffer(pieces[1],dtype='>i2')
    peak = int(counts.argmin())
    assert 10000 <= peak < len(counts)-11500
    # Convert only the 430 µs window next to the main pulse.
    amps = (counts[peak-10000:peak+11500].astype(float)*gain+offset)*20000
    print('Raw minimum A',amps[10000], 'at digitizer time ms',950+peak*step*1000)
    base = float(np.median(amps[:5000]))
    values = amps[6000:].reshape(-1,25).mean(axis=1)
    time = (np.arange(len(values)) - 160 + .5)*DT
    return time, values, base

def simulate(n,t0,dt,start,rise,decay,scale,base):
    req = struct.pack('<Q7d',n,t0,dt,start,rise,decay,scale,base)
    data = subprocess.check_output([EXE],input=req,timeout=6)
    out = np.frombuffer(data,dtype='<f8')
    assert len(out)==n and np.isfinite(out).all()
    return out

def verify():
    rise, decay = 3.5e-6, 25e-6
    step = 0.01e-6
    t = (np.arange(100001)-500)*step
    observed = simulate(len(t),t[0],step,0,rise,decay,1000,0)
    s = np.maximum(t,0)
    exact = 1000*(1-np.exp(-s/rise))**2*np.exp(-s/decay)
    np.testing.assert_allclose(observed,exact,atol=1e-9,rtol=1e-11)
    assert np.max(abs(observed[:501]))==0
    shifted = simulate(len(t),t[0]+1e-4,step,1e-4,rise,decay,-2000,15)
    np.testing.assert_allclose(shifted,15-2*exact,atol=1e-9,rtol=1e-11)
    charge = 1000*(decay-2/(1/decay+1/rise)+1/(1/decay+2/rise))
    assert abs(step*observed.sum()/charge-1)<1e-9
    for j, v in [(0,0),(0,1000001),(2,0),(3,np.nan),(4,0),(5,-1),(6,np.inf),(7,-np.inf)]:
        args=[10,0,step,0,rise,decay,1000,0]
        args[j]=v
        p=subprocess.run([EXE],input=struct.pack('<Q7d',*args),capture_output=True,timeout=2)
        assert p.returncode==2 and not p.stdout
    print('PASS pulse equation, support, shift, scale, integral and 8 invalid cases')

def fit(t,delta):
    # Coarse rectangular mesh in onset, log rise and log decay, then repeated
    # symmetric refinement inside the original bounds. Solve amplitude exactly.
    lo = np.array([-80e-6,np.log(.2e-6),np.log(2e-6)])
    hi = np.array([-.5e-6,np.log(80e-6),np.log(2000e-6)])
    low, high = lo.copy(), hi.copy()
    best = (np.inf,)
    for k in range(6):
        sizes = np.array([81,24,35]) if not k else np.array([11,11,11])
        axes = [np.linspace(a,b,n) for a,b,n in zip(low,high,sizes)]
        for onset in axes[0]:
            s = np.maximum(0,t-onset)
            front = np.expm1(-s/np.exp(axes[1])[:,None])**2
            tail = np.exp(-s/np.exp(axes[2])[:,None])
            dot = (front*delta) @ tail.T
            norm = (front**2) @ (tail**2).T
            alpha = np.minimum(0,dot/norm)
            loss = delta@delta - alpha*dot
            i,j = np.unravel_index(loss.argmin(),loss.shape)
            if loss[i,j]<best[0]:
                best = loss[i,j],np.array([onset,axes[1][i],axes[2][j]]),alpha[i,j]
        step = (high-low)/(sizes-1)
        low = np.maximum(lo,best[1]-step*1.5)
        high = np.minimum(hi,best[1]+step*1.5)
    _, pars, a = best
    return pars[0],np.exp(pars[1]),np.exp(pars[2]),a

def exponential(t,delta,n):
    decay = np.geomspace(2e-6,2000e-6,2049)
    basis = np.exp(-(t[-40:]-t[-40])/decay[:,None])
    dot = basis@delta[-40:]
    a = np.minimum(0,dot/np.sum(basis*basis,axis=1))
    j = np.argmax(dot*a)
    return a[j]*np.exp(-(np.arange(n)+40)*DT/decay[j])

def evaluate(directory, fetch=False):
    t, y, base = source(directory,fetch)
    split = 220
    assert len(y)==620 and t[split-1]<30e-6<t[split]
    train = y[:split]
    args = fit(t[:split], train-base)
    print('Base A',base,'start, rise, decay (s), coefficient (A)',list(map(float,args)))
    pulse = simulate(len(t),t[0],DT,*args,base)
    onset,rise,decay,scale = args
    s = np.maximum(t-onset,0)
    np.testing.assert_allclose(pulse,base+scale*(1-np.exp(-s/rise))**2*np.exp(-s/decay),atol=1e-7)
    predictions = {
        'Blood':pulse[split:],
        'constant':np.full(400,base),
        'last-5us':np.full(400,np.mean(train[-10:])),
        'exponential':base+exponential(t[:split],train-base,400),
    }
    target = y[split:]
    with EXE.with_name('current.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('source n rmse_A mae_A bias_A excess_charge_C excess_action_A2s'.split())
        for name,x in [('tower',target),*predictions.items()]:
            diff = x-target
            row = [name,len(x),float(np.sqrt(np.mean(diff**2))),float(np.mean(abs(diff))),
                   float(np.mean(diff)),float(DT*np.sum(x-base)),float(DT*np.sum((x-base)**2))]
            w.writerow(row)
            print(*row)
    with EXE.with_name('pulse.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('time_us subset tower_A Blood_A pre_pulse_A last_A exponential_A'.split())
        for i in range(len(t)):
            extra = ['',''] if i<split else [predictions[k][i-split] for k in ('last-5us','exponential')]
            w.writerow([round(t[i]*1e6,2),'fit' if i<split else 'test',y[i],pulse[i],base,*extra])

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',nargs='?',type=Path)
    parser.add_argument('--fetch',action='store_true')
    args = parser.parse_args()
    verify()
    if args.directory:
        evaluate(args.directory,args.fetch)
