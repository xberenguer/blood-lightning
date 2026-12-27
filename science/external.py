"""Nonuniform sample times and locked external comparison. See LANGMUIR.md."""
import argparse
import struct
import subprocess
from pathlib import Path

import numpy as np
from current import EXE
from heidler import reference
from holdout import heidler_fit, write
from langmuir import load_flash, FLASHES

def measured(rows, times):
    t=np.asarray(times,dtype='<f8')
    p=np.asarray(rows,dtype='<f8')
    if t.ndim!=1 or p.ndim!=2 or p.shape[1]!=5:
        raise ValueError('Clock or term shape')
    packet=struct.pack('<8Q',20261227,len(t),len(p),0,0,0,0,0)+p.tobytes()+t.tobytes()
    r=subprocess.run([EXE],input=packet,capture_output=True,timeout=5)
    if r.returncode==2 and not r.stdout:
        raise ValueError('Invalid clock or pulse')
    r.check_returncode()
    z=np.frombuffer(r.stdout,dtype='<f8').reshape(len(t),4).T
    if not np.isfinite(z).all():
        raise ArithmeticError('Non-finite Blood output')
    return z

def pair_fit(t,y):
    if len(y)!=7 or len(t)!=7:
        raise ValueError('Exactly seven samples')
    start,rise,n=-4e-6,2e-6,4
    best=(np.inf,)
    def basis(tau):
        return reference([[start,1,n,rise,tau]],t)[0]
    fast=np.geomspace(4e-6,60e-6,25)
    slow=np.geomspace(80e-6,2000e-6,33)
    for p in fast:
        x=basis(p)
        for q in slow:
            z=basis(q)
            a=np.column_stack((x,z))
            full=np.linalg.lstsq(a,y,rcond=None)[0]
            for u,v in (full,(max(0,x@y/(x@x)),0),(0,max(0,z@y/(z@z))),(0,0)):
                if min(u,v)<0:continue
                err=x*u+z*v-y
                loss=err@err
                if loss<best[0]:
                    best=loss,[[start,u,n,rise,p],[start,v,n,rise,q]]
    return best[1]

def predict(t,train,clock):
    if len(t)!=28 or len(train)!=28 or t[20]!=0 or clock[0]<=t[-1]:
        raise ValueError('Expected 28 training samples and a separate target clock')
    double=pair_fit(t[-7:],train[-7:])
    single=heidler_fit(t,-train)
    single[1]*=-1
    tau=np.geomspace(2e-6,2e-3,2049)
    b=np.exp(-(t[-6:]-t[-6])/tau[:,None])
    amp=np.maximum(0,(b@train[-6:])/np.sum(b*b,axis=1))
    j=np.argmin(((amp[:,None]*b-train[-6:])**2).sum(1))
    results={'two':measured(double,clock)[0],'one':measured([single],clock)[0],
        'exp':amp[j]*np.exp(-(clock-t[-6])/tau[j]),
        'last':np.full(len(clock),train[-2:].mean()),'zero':np.zeros(len(clock))}
    return results,double,single

def integral(y,t):
    return np.sum(np.diff(t)*0.5*(y[1:]+y[:-1]))

def checks():
    from heidler import evaluate
    rows=[[-4e-6,8400.,4,2e-6,np.geomspace(4e-6,60e-6,25)[8]],
          [-4e-6,1250.,4,2e-6,np.geomspace(80e-6,2e-3,33)[13]]]
    t=np.arange(-20,58)*4e-6
    np.testing.assert_allclose(measured(rows,t),evaluate(rows,t[0],4e-6,len(t)),rtol=1e-10,atol=1e-8)
    t[31:]-=0.1e-6
    t[:18]+=1.1e-9*np.arange(18)
    v,s,q,a=measured(rows,t)
    for x,y in zip((v,s),reference(rows,t),strict=True):
        np.testing.assert_allclose(x,y,rtol=1e-10,atol=1e-7)
    for x,out in [(v,q),(v*v,a)]:
        np.testing.assert_allclose(np.r_[0,np.cumsum((x[1:]+x[:-1])*np.diff(t)*.5)],out,rtol=1e-11)
    pred,_,_=predict(t[:28],v[:28],t[28:])
    np.testing.assert_allclose(pred['two'],v[28:],rtol=1e-9)
    for z in ([],[np.inf],[np.nan],[1001.],[0,-1],[0,0],[0,1.001],[0,1e-16]):
        try:measured(rows,z)
        except ValueError:continue
        raise AssertionError('Accepted a malformed clock')
    try:predict(t[:28],v,t[28:])
    except ValueError:pass
    else:raise AssertionError('Accepted the hidden tail')
    print('PASS actual timestamps, uniform compatibility, independent waveform and slope, integrals, eight invalid clocks, hidden synthetic tail')

def score(folder):
    results=[];predictions=[];fits=[]
    for date in FLASHES:
        clock,current=map(np.asarray,load_flash(date,folder/'polarity_asymmetries_data.zip'))
        assert np.all(np.isfinite(clock)) and np.all(np.diff(clock)>0) and np.all(np.isfinite(current))
        i=int(abs(current).argmax())
        if i<50 or i+57>=len(clock):
            print(date,'ineligible, censored at record boundary');continue
        base=np.median(current[i-50:i-25])
        y=abs(current[i-20:i+58]-base)
        t=clock[i-20:i+58]-clock[i]
        if not y[20]:
            print(date,'ineligible, no peak above background');continue
        flag=bool(abs(current[i])>=96000 or any(np.all(current[k:k+3]==current[i]) for k in range(i-2,i+1)))
        held=t[28:]
        models,pair,single=predict(t[:28].copy(),y[:28].copy(),held)
        target=y[28:]
        truth=integral(target,held)
        print(date,'peak index',i,'time',clock[i],'s, supplied departure',y[20],'A, clipping flag',flag)
        fits.extend([date,i,clock[i],current[i],base,flag,j,*term] for j,term in zip(('fast','slow','single'),[*pair,single]))
        for label,x in [('observed',target),*models.items()]:
            rms=np.sqrt(np.mean((x-target)**2))
            area=integral(x,held)
            if label in ('two','one'):
                rows=pair if label=='two' else [single]
                np.testing.assert_allclose(measured(rows,held)[2,-1],area,rtol=1e-12)
            results.append([date,label,len(x),rms,np.mean(abs(x-target)),rms/y[20],area,(area/truth-1 if truth else np.nan),flag])
            print(label,'RMS A',round(float(rms),2),'magnitude integral C',round(float(area),6))
        predictions.extend([date,*line]for line in zip(t,y,*[np.r_[np.full(28,np.nan),z] for z in models.values()],strict=True))
    write('external.csv','date model count rms_A mae_A relative_peak_rms magnitude_integral_C relative_integral_error clip_warning',results)
    write('external-fits.csv','date index stamp_s raw_A baseline_A clip_warning term start_s amplitude_A power rise_s decay_s',fits)
    write('external-curves.csv','date time_s measured_A two_A one_A exp_A last_A zero_A',predictions)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path,nargs='?')
    args=ap.parse_args()
    checks()
    if args.folder:
        score(args.folder)
