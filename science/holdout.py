"""Frozen single-peak conditional comparisons, August 2016. See HOLDOUT.md."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zlib

import numpy as np
from archive2016 import FILES, resources
from current import EXE, DT, fit, simulate, exponential
from heidler import evaluate

SPLIT = 220
TIME = (np.arange(620)-160+.5)*DT
P = EXE.parent

def heidler_fit(t, delta):
    """Least squares on the available samples only. All units SI."""
    lo = np.array([-80e-6,np.log(2),np.log(.2e-6),np.log(2e-6)])
    hi = np.array([-.5e-6,np.log(128),np.log(80e-6),np.log(2000e-6)])
    low,high = lo.copy(),hi.copy()
    best = (np.inf,)
    for k in range(6):
        sizes = np.array([81,10,24,35]) if not k else np.array([9,7,9,11])
        axes = [np.linspace(a,b,n) for a,b,n in zip(low,high,sizes)]
        order,rise = np.meshgrid(np.exp(axes[1]),np.exp(axes[2]),indexing='ij')
        order,rise = order.flatten(),rise.flatten()
        decay = np.exp(axes[3])
        mask = rise[:,None]>decay[None,:]
        for onset in axes[0]:
            s = np.maximum(0,t-onset)
            logtime = np.log(np.maximum(s,1e-50))
            front = np.exp(-np.logaddexp(0,order[:,None]*(np.log(rise)[:,None]-logtime)))
            front[:,s==0]=0
            tail = np.exp(-s/decay[:,None])
            dot = (front*delta)@tail.T
            norm = (front**2)@(tail**2).T
            alpha = np.minimum(0,dot/np.maximum(1e-40,norm))
            loss = delta@delta - alpha*dot
            loss[mask | (norm<1e-40)] = np.inf
            i,j = np.unravel_index(loss.argmin(),loss.shape)
            if loss[i,j]<best[0]:
                pars = np.array([onset,np.log(order[i]),np.log(rise[i]),np.log(decay[j])])
                best = loss[i,j],pars,alpha[i,j]
        step = (high-low)/(sizes-1)
        low = np.maximum(lo,best[1]-step*1.5)
        high = np.minimum(hi,best[1]+step*1.5)
    _,pars,a = best
    n,r,d = np.exp(pars[1:])
    eta = np.exp(-r/d*(n*d/r)**(1/n))
    return [float(x) for x in (pars[0],a*eta,n,r,d)]

def estimators(train,base):
    # Reflect around the local background to reuse the original negative-pulse fit.
    if len(train)!=SPLIT:
        raise ValueError('Exactly 220 training averages required')
    sign = 1 if np.mean(train[158:162])<base else -1
    delta = sign*(train-base)
    t = TIME[:SPLIT]
    a = fit(t,delta)
    b = heidler_fit(t,delta)
    v1 = simulate(len(TIME),TIME[0],DT,*a,0)
    v2 = evaluate([b],TIME[0], DT,len(TIME))[0]
    estimates = {
        'single':base+sign*v1[SPLIT:],
        'heidler':base+sign*v2[SPLIT:],
        'background':np.full(400,base),
        'last':np.full(400,np.mean(train[-10:])),
        'exponential':base+sign*exponential(t,delta,400)
    }
    return estimates,[sign,*a,*b]

def extract(folder,event,checksum):
    # Only a 430 µs excerpt is kept. The uncompressed trace is a temporary file.
    resources(folder)
    member = 'current data/'+event+'/dgtz1_ch1.dat'
    rar = folder/(event+'.rar')
    unrar = shutil.which('unrar')
    args = [unrar,'p','-inul','-p-',str(rar),member] if unrar else ['bsdtar','-xOf',str(rar),member]
    with tempfile.TemporaryFile(dir=folder) as f:
        subprocess.run(args,stdout=f,check=True,timeout=90)
        if f.tell()!=240000024:
            raise ValueError('Unexpected record length')
        f.seek(0)
        crc = 0
        for part in iter(lambda:f.read(1024*1024),b''):
            crc=zlib.crc32(part,crc)
        if crc!=checksum:
            raise ValueError('Incorrect CRC32')
        f.seek(0)
        header=f.read(24)
        gain,off,dt=struct.unpack('>ddd',header)
        np.testing.assert_allclose([gain,off,dt],[.00017130299238488078,-.000773034174926579,2e-8],rtol=1e-10)
        data=np.memmap(f,offset=24,dtype='>i2',mode='r',shape=(120000000,))
        level=float(np.median(data[:5000000]))
        best=(-1,0)
        for i in range(0,len(data),1000000):
            block=data[i:i+1000000].reshape(-1,25).mean(axis=1)
            score=abs(block-level)
            index=int(np.argmax(score))
            if score[index]>best[0]:
                best=(score[index],i+25*index)
        ix=best[1]
        pos=ix+np.argmax(abs(data[ix:ix+25]-level))
        if pos<10000 or pos+11500>len(data):
            raise ValueError('Incomplete test interval')
        window=data[pos-10000:pos+11500]
        if window.max()==32767 or window.min()==-32768:
            raise ValueError('Digital endpoint detected')
        fragment=header+struct.pack('<Q',pos)+window.tobytes()
        del window,data
    dest=folder/(event+'.window')
    if dest.exists() and dest.read_bytes()!=fragment:
        raise ValueError('Archived excerpt differs')
    if not dest.exists():
        dest.write_bytes(fragment)
    print(event,'verified',f'{crc:08x}',hashlib.sha256(fragment).hexdigest(),flush=True)

def read(folder,event):
    fragment=(folder/(event+'.window')).read_bytes()
    if len(fragment)!=43032:
        raise ValueError('Bad excerpt length')
    gain,off,dt=struct.unpack('>ddd',fragment[:24])
    index,=struct.unpack('<Q',fragment[24:32])
    assert 10000 <= index <= 120000000-11500 and dt==2e-8
    amps=(np.frombuffer(fragment,dtype='>i2',offset=32).astype(float)*gain+off)*20000
    return index*dt,amps[10000],float(np.median(amps[:5000])),amps[6000:].reshape(-1,25).mean(axis=1)

def write(name,fields,rows):
    with (P/name).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(fields.split())
        w.writerows(rows)

def score(folder):
    scores,params,traces=[],[],[]
    for event,*_ in FILES:
        when,peak,base,values=read(folder,event)
        models,pars=estimators(values[:SPLIT].copy(),base)
        target=values[SPLIT:]
        params.append([event,when,peak,base,*pars])
        print(event,'peak A',round(peak,2),'time s',when,flush=True)
        for label,x in [('recorded',target),*models.items()]:
            error=x-target
            row=[event,label,len(x),np.sqrt(np.mean(error**2)),np.mean(abs(error)),np.mean(error),
                 DT*np.sum(x-base),DT*np.sum((x-base)**2)]
            print(label,'RMSE A',round(float(row[3]),2),'Q C',round(float(row[6]),5))
            scores.append(row)
        traces.extend([event,round(us,2),*line] for us,*line in zip(TIME[SPLIT:]*1e6,target,*models.values(),strict=True))
    write('holdout.csv','event model n rmse_A mae_A bias_A charge_C action_A2s',scores)
    write('holdout-fits.csv','event peak_time_s peak_A base_A reflection start_s rise_s decay_s scale_A heidler_start_s amplitude_A power front_s decay2_s',params)
    write('holdout-tails.csv','event time_us recorded_A single_A heidler_A background_A last_A exponential_A',traces)
    for name in models:
        print(name,'mean RMSE A',round(float(np.mean([row[3] for row in scores if row[1]==name])),2))

def check():
    target=[-6e-6,-11000,3.5,4e-6,90e-6]
    y=evaluate([target],TIME[0],DT,len(TIME))[0]
    estimate,_=estimators(y[:SPLIT],0)
    other,_=estimators(-y[:SPLIT]+200,200)
    for name in estimate:
        np.testing.assert_allclose(estimate[name],200-other[name],atol=1e-7)
    rms=float(np.sqrt(np.mean((y[SPLIT:]-estimate['heidler'])**2)))
    print('Synthetic 200 µs RMS A',rms)
    assert rms<250
    try:estimators(y,0)
    except ValueError:pass
    else:raise AssertionError('Fit accepted test samples')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?')
    parser.add_argument('--extract',action='store_true')
    args=parser.parse_args()
    check()
    if args.folder:
        if args.extract:
            for event,_,_,checksum in FILES:
                extract(args.folder,event,checksum)
        score(args.folder)
