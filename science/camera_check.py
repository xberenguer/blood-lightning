"""Check shutter integration against exact overlap counts. Run from science/."""
import math,struct,subprocess,random
PIX=1048576
SEC=2000000000
def raw(x,w):
    payload=bytearray(struct.pack('<QQQ',20261230,len(x),len(w)))
    for a,b,s in x:payload+=struct.pack('<ddd',a/SEC,b/SEC,s/PIX)
    for a,b in w:payload+=struct.pack('<dd',a/SEC,b/SEC)
    return payload
def call(binary,code=0):
    z=subprocess.run(['out/storm-camera'],input=binary,capture_output=True,timeout=6)
    assert z.returncode==code and not z.stderr,(z.returncode,z.stderr[:80])
    if code:assert not z.stdout
    return list(struct.iter_unpack('<dddd',z.stdout))
def reference(x,w):
    result=[]
    for a,b in w:
        span=b-a;total=0;ticks=0
        for lf,rt,p in x:
            dt=max(0,min(rt,b)-max(lf,a))
            total+=dt*p;ticks+=dt
        assert 0<=ticks<=span
        result.append((total/(PIX*ticks) if ticks else 0.,ticks/span,total/(PIX*span),(total+255*PIX*(span-ticks))/(span*PIX)))
    return result
def compute(x,w,name,log):
    y=call(raw(x,w))
    ref=reference(x,w)
    assert len(y)==len(ref)==len(w)
    e=[max(abs(p[j]-q[j]) for p,q in zip(y,ref)) for j in range(4)]
    assert e[0]<1e-9 and e[1]<1e-12 and e[2]<1e-9 and e[3]<1e-9,e
    assert all(0<=cov<=1 and lo<=hi and lo>=-1e-10 and hi<=255+1e-10 and lo-1e-9<=v<=hi+1e-9 for v,cov,lo,hi in y)
    log.append(dict(test=name,n=len(x),windows=len(w),mean_error=e[0],coverage_error=e[1],lower_error=e[2],upper_error=e[3]))
    return y
def test():
    log=[]
    def run(n,x,w):return compute(x,w,n,log)
    t=50000
    x=[(-t,0,13*PIX),(0,t,13*PIX),(2*t,3*t,13*PIX)]
    w=[(j*t,(j+1)*t) for j in range(-2,4)]
    y=run('constant with gaps',x,w)
    assert max(abs(p[0]-v) for p,v in zip(y,[0.,13.,13.,0.,13.,0.]))<1e-12
    assert y[0]==(0.,0.,0.,255.)
    step=[(-t,t,13*PIX),(2*t,3*t,13*PIX)]
    assert run('split invariance',step,w)==y
    z=run('mixed coverage',[(-t,t,255*PIX),(t,2*t,0)],[(-2*t,3*t)])
    assert abs(z[0][0]-170)<1e-10 and abs(z[0][1]-.6)<1e-12
    rng=random.Random(20261227)
    def spans(count,wide):
        k=-20000000;v=[]
        for i in range(count):
            k+=rng.randrange(0,wide//5)
            b=k+rng.randrange(wide//2,wide+1)
            v.append((k,b));k=b
        return v
    def near(y,z):
        assert all(abs(v-u)<(2e-12 if j==1 else 2e-9) for p,q in zip(y,z) for j,(v,u) in enumerate(zip(p,q)))
    for k in range(16):
        x=[(a,b,rng.randrange(255*PIX+1)) for a,b in spans(450,100000)]
        w=spans(33,1500000)
        y=run('irregular '+str(k),x,w)
        z=run('split '+str(k),[(l,r,v) for a,b,v in x for l,r in [(a,(a+b)//2),((a+b)//2,b)]],w);near(y,z)
        d=22000001
        z=run('translation '+str(k),[(a+d,b+d,v) for a,b,v in x],[(a+d,b+d) for a,b in w]);near(y,z)
    good=raw(x,w)
    bad=[good[:-1],good+b'x',b'',raw([],w),raw(x,[]),raw(list(reversed(x)),w),raw(x,list(reversed(w))),
        raw([(0,0,0)],w),raw([(0,t,0),(t-1,2*t,0)],w),raw([(0,t,math.nan)],w),raw([(0,t,math.inf)],w),
        raw([(0,t,-1)],w),raw([(0,t,255*PIX+1)],w),raw(x,[(0,t),(t-1,t+1)]),raw(x,[(t,t)])]
    for value in bad:call(value,2)
    print('valid suites',len(log),'windows',sum(r['windows'] for r in log),'invalid',len(bad))
    assert len(log)==51 and sum(r['windows'] for r in log)==1597
    assert len(bad)==15

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    from build import ROOT,compile_package
    import os
    os.chdir(ROOT)
    compile_package(ROOT/'camera',ROOT/'out'/'storm-camera')
    test()
