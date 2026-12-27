"""Verify a sum of Heidler terms against a published analytic case. See HEIDLER.md."""
import csv
import struct
import subprocess

import numpy as np
from current import EXE

# Gamerota et al., DOI 10.1109/TEMC.2011.2176131, Table III.
# Positive amplitudes are magnitudes of a negative first stroke.
FIRST = [(0, 3000, order, 4e-6, 20e-6) for order in (2,3,9,11)] + [
    (0,20000,85,4.5e-6,23e-6),(0,15000,2,20e-6,240e-6)]
HEADER = struct.Struct('<3Q2d3Q')

def evaluate(terms, start, step, n):
    terms = np.asarray(terms,dtype='<f8')
    if terms.ndim!=2 or terms.shape[1]!=5:
        raise ValueError('Expected one or more rows of 5 pulse parameters')
    request = HEADER.pack(20261226,n,len(terms),start,step,0,0,0)+terms.tobytes()
    proc = subprocess.run([EXE],input=request,capture_output=True,timeout=20)
    if proc.returncode==2 and not proc.stdout:
        raise ValueError('Invalid waveform or time range')
    proc.check_returncode()
    fields = np.frombuffer(proc.stdout,dtype='<f8').reshape(n,4)
    if not np.isfinite(fields).all():
        raise ArithmeticError('Nonfinite result')
    return fields.T

def reference(terms,time):
    current = np.zeros_like(time)
    derivative = np.zeros_like(time)
    for start,a,p,r,d in terms:
        m = time>start
        t = time[m]-start
        # Compute log I directly, including the approximate amplitude correction.
        logcorr = r/d*np.exp(np.log(p*d/r)/p)
        logfront = -np.logaddexp(0,p*(np.log(r)-np.log(t)))
        y = a*np.exp(logfront+logcorr-t/d)
        current[m] += y
        derivative[m] += y*(-np.expm1(logfront)*p/t - 1/d)
    return current,derivative

def relative(x,y):
    return np.max(abs(x-y))/np.max(abs(y))

def audit(terms,start,dt,n):
    time = start + dt*np.arange(n)
    current,rate,q,action = evaluate(terms,start,dt,n)
    exact,slope = reference(terms,time)
    assert relative(current,exact)<1e-9 and relative(rate,slope)<1e-9
    for vals,integral in [(exact,q),(exact**2,action)]:
        np.testing.assert_allclose(0.5*dt*np.sum(vals[1:]+vals[:-1]),integral[-1],rtol=1e-10)
    assert action[0]==0 and q[0]==0 and np.all(np.diff(action)>=0)
    return time,current,rate,q,action

def checks():
    dt = 5e-9
    a = (-5e-6,1500,2.5,2e-6,4e-6)
    b = (0,-2200,180,1e-6,10e-6)
    args = (-6e-6,dt,40000)
    t,x,v,q,h = audit([a,b],*args)
    pieces = evaluate([a],*args)+evaluate([b],*args)
    np.testing.assert_allclose([x,v,q],pieces[:3],rtol=1e-8,atol=1e-8)
    reflected = [(t+1e-6,-y,k,r,d) for t,y,k,r,d in (a,b)]
    flip = evaluate(reflected,args[0]+1e-6,*args[1:])
    for left,right in zip(flip,[-x,-v,-q,h]):
        assert relative(left,right)<1e-10
    assert (x[t<a[0]]==0).all() and abs(x[-1])<1e-4
    audit([(0,3000,256,1e-12,1e-6)],0,1e-7,1000)
    for j,value in [(0,np.nan),(1,np.inf),(2,1),(2,257),(3,0),(4,1e-9)]:
        row=list(a);row[j]=value
        try:
            evaluate([row],*args)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid parameter accepted')
    for clip in [b'',b'\0'*39]:
        proc=subprocess.run([EXE],input=HEADER.pack(20261226,4,1,0,dt,0,0,0)+clip,capture_output=True,timeout=3)
        assert proc.returncode==2 and not proc.stdout
    print('PASS Heidler derivative, sums, signs, translation, charge, action and invalid inputs')

def benchmark():
    table = []
    for ns in (20,10,5):
        t,y,r,q,h = audit(FIRST,0,ns*1e-9,1+1000000//ns)
        peak = int(y.argmax())
        fall = peak+np.flatnonzero(y[peak:]<=y[peak]/2)[0]
        half = np.interp(y[peak]/2,y[fall-1:fall+1][::-1],t[fall-1:fall+1][::-1])
        numerical = (y[2:]-y[:-2])/(2*ns*1e-9)
        row=[ns,y[peak]*1e-3,t[peak]*1e6,r.max()*1e-9,(half-t[peak])*1e6,q[-1],h[-1],
             relative(numerical,r[1:-1])]
        print('step / peak / peak time / slew / half decay / charge / action / derivative check',*(round(float(v),7) for v in row))
        table.append(row)
    assert table[-1][-1]<table[-2][-1]<table[0][-1] and table[-1][-1]<0.002
    for col in (1,3,5,6):
        assert abs(table[-1][col]/table[-2][col]-1)<.001
    with EXE.with_name('heidler.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('dt_ns peak_kA peak_us max_rise_kA_us half_decay_us charge_C action_A2s derivative_fd_rel'.split())
        w.writerows(table)
    with EXE.with_name('reference-pulse.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('t_us I_kA dI_kA_us charge_C action_A2s'.split())
        keep = (t<=10e-6) | (np.arange(len(t))%100==0)
        w.writerows(zip(t[keep]*1e6,y[keep]/1000,r[keep]/1e9,q[keep],h[keep]))

if __name__=='__main__':
    checks()
    benchmark()
