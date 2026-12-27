"""Report the registered gradient experiment, including unresolved endpoints."""
import csv
import numpy as np
from persistence_study import save,OUT
METRICS=['charge_C','span_m','forks_km','advance_m']

def load():
    with (OUT/'internal-runs.csv').open() as f:
        rows=[{k:float(v) if v!='' else np.nan for k,v in r.items()} for r in csv.DictReader(f)]
    assert len(rows)==len(set((r['seed'],r['h'],r['g'],r['target_m']) for r in rows))==432
    return rows

def score():
    rows=load()
    def pick(case,h,g,budget):
        return [x for x in rows if x['h']==h and x['g']==g and x['target_m']==budget and (not case or x['case']==case)]
    gathered=[]
    def summary(case,h,g,budget):
        chosen=pick(case,h,g,budget)
        assert len(chosen)==(12 if case else 36)
        row=dict(case=case,h=h,g=g,target_m=budget,runs=len(chosen),hits=int(sum(x['hit'] for x in chosen)),
                 stops=int(sum(x['stopped']for x in chosen)),peak_V=max(x['max_V']for x in chosen))
        for k in ['difference','offset_V','local_deg',*METRICS]:
            vals=[x[k]for x in chosen if np.isfinite(x[k])]
            row[k+'_n']=len(vals)
            row[k]=np.median(vals) if vals else None
        return row
    rng=np.random.default_rng(905)
    ix=np.hstack([rng.integers(i,i+12,(4096,12))for i in (0,12,24)])
    paired=[]
    for target in (10000,20000):
        for g in (0,500,1000):
            for case in (0,1,2,3):
                for h in ([50,100,200] if target==10000 else [100]):
                    s=summary(case,h,g,target)
                    gathered.append(s)
                    if case==0:print(target,h,g,'stops / hits / diverged / first / local n / degrees / charge / max V',*[round(float(s[k]),4)if s[k]!=None else 'NA' for k in ('stops','hits','difference_n','difference','local_deg_n','local_deg','charge_C','peak_V')])
            a,b=pick(0,100,0,target),pick(0,100,g,target)
            assert [r['seed']for r in a]==[r['seed']for r in b]
            delta=np.array([v['charge_C']-u['charge_C'] for u,v in zip(a,b)])
            boot=delta[ix]
            sample=boot[np.isfinite(boot).any(axis=1)]
            ci=np.percentile(np.nanmedian(sample,axis=1),[2.5,97.5]) if len(sample) else [None,None]
            paired.append(dict(g=g,target_m=target,paired=int(np.isfinite(delta).sum()),change_C=np.nanmedian(delta) if len(sample) else None,low=ci[0],high=ci[1]))
    stability=[]
    for g in (0,500,1000):
        for case in (1,2,3):
            a,b=[summary(case,h,g,10000) for h in (50,100)]
            full=all(x['hits']==x['runs']==x['advance_m_n']for x in (a,b))
            changes={k:a[k]/b[k]-1 if b[k] and a[k]!=None else None for k in METRICS}
            stable=full and all(x is not None and abs(x)<.1 for x in changes.values())
            stability.append(dict(g=g,case=case,full=int(full),stable=int(stable),**changes))
    save(gathered,'internal-summary.csv')
    save(paired,'internal-paired.csv')
    save(stability,'internal-stability.csv')
    print('Stable groups',sum(r['stable'] for r in stability),'of',len(stability))

if __name__=='__main__':score()
