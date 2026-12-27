"""Paired grid comparisons for the three prespecified storm geometries."""
import csv
import numpy as np
from persistence_study import OUT,GRIDS,RULES,seeds
from forks_study import save

MAIN=('advance_m','span_z_m','positive_C','forks_km')
DETAIL=MAIN+('turn_deg','straight','link_m','eligible')

def score():
    rng=np.random.default_rng(739)
    with (OUT/'persistence-runs.csv').open() as f:rows=list(csv.DictReader(f))
    data={(int(r['case']),int(r['seed']),int(r['h']),r['rule']):r for r in rows}
    assert len(data)==len(rows)==648
    summary=[]
    gaps=[]
    for case in (1,2,3):
        group=list(seeds(case))
        idx=rng.integers(0,len(group),(4096,len(group)))
        diff={}
        stable={}
        changes={}
        for rule in RULES:
            values=[]
            reaches=0
            for h in GRIDS:
                tests=[data[case,s,h,rule] for s in group]
                vals=np.array([[float(r[k])for k in DETAIL] for r in tests])
                reached=sum(int(r['hit'])for r in tests)
                counts=np.array([[int(r[k])for k in ('aligned','solved','capped')] for r in tests]).sum(axis=0)
                reaches+=reached
                values.append(vals)
                summary.append(dict(case=case,rule=rule,h=h,runs=len(group),hit=reached,missing=sum(int(r['eligible'])==0 for r in tests),
                    **dict(zip(DETAIL,np.nanmedian(vals,axis=0))),examined=counts.sum(),
                    cap_fraction=counts[2]/counts.sum() if counts.sum() else ''))
            x=np.stack(values,axis=1)[:,:,:len(MAIN)]
            diff[rule]=abs(x[:,2]-x[:,0])
            med=np.median(x,axis=0)
            ratio=(med[0]-med[1])/med[1]
            changes[rule]=ratio
            stable[rule]=reaches==3*len(group) and np.all(abs(ratio)<.1)
            print('case',case,rule,'change, percent',np.round(100*ratio,2),'stable',stable[rule])
        ratio=changes['metres']
        for rule in RULES[:2]:
            base=diff[rule]
            after=diff['metres']
            before,now=np.median(base,axis=0),np.median(after,axis=0)
            draws=np.median(base[idx],axis=1)-np.median(after[idx],axis=1)
            lo,hi=np.percentile(draws,[2.5,97.5],axis=0)
            for i,k in enumerate(MAIN):
                gaps.append(dict(case=case,control=rule,metric=k,seeds=len(group),base=before[i],after=now[i],
                                 reduction=before[i]-now[i],low=lo[i],high=hi[i],relative_change=ratio[i],
                                 stable=int(abs(ratio[i])<.10),all_stable=int(stable['metres'])))
            print('reduction vs',rule,'lower bound, change, upper bound',np.round(np.c_[lo,before-now,hi],3))
    assert len(gaps)==24
    print('All six lower bounds positive for advance',all(r['low']>0 for r in gaps if r['metric']=='advance_m'))
    print('All stable',all(r['all_stable'] for r in gaps),'reached',sum(r['hit']for r in summary),'missing',sum(r['missing']for r in summary))
    save(summary,'persistence-summary.csv')
    save(gaps,'persistence-score.csv')

if __name__=='__main__':score()
