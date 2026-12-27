"""Compute the locked angle and grid metrics with paired seed resampling."""
import csv
import numpy as np
from direction_study import GRIDS,RULES,OUT,seeds,save

METRICS='advance_m span_z_m positive_C forks_km'.split()
OTHER='straight under5 gentle turn_deg longest_m link_m eligible'.split()

def score():
    with (OUT/'directions-runs.csv').open() as f:rows=list(csv.DictReader(f))
    lookup={(int(r['case']),r['rule'],int(r['h']),int(r['seed'])):r for r in rows}
    assert len(lookup)==len(rows)==576
    rng=np.random.default_rng(743)
    summary=[]
    changes=[]
    for case in (1,2,3):
        seed=list(seeds(case))
        idx=rng.integers(0,len(seed),(4096,len(seed)))
        reference=None
        for rule in RULES:
            reach=0
            missing=0
            values={}
            for h in GRIDS:
                selected=[lookup[case,rule,h,s]for s in seed]
                v={k:np.array([float(r[k])for r in selected])for k in METRICS+OTHER}
                values[h]=v
                states=np.array([[int(r[k])for r in selected]for k in ['aligned','solved','capped']])
                hit=sum(int(r['hit'])for r in selected)
                absent=sum(int(r['eligible'])==0 for r in selected)
                summary.append(dict(case=case,rule=rule,h=h,runs=len(selected),hit=hit,missing=absent,
                    **{k:np.nanmedian(y)for k,y in v.items()},examined=states.sum(),
                    cap_fraction=states[2].sum()/states.sum() if states.sum() else np.nan))
                reach+=hit;missing+=absent
            fine=values[50]
            if rule=='fixed':reference=fine
            paired=reference['under5']-fine['under5']
            delta=np.median(paired)
            lo,hi=np.percentile(np.median(paired[idx],axis=1),[2.5,97.5])
            gain=np.median(fine['gentle'])-np.median(reference['gentle'])
            relative=np.median(fine['advance_m'])/np.median(reference['advance_m'])-1
            angle=bool(delta>.1 and lo>0 and gain>0)
            preserve=bool(abs(relative)<.1)
            shifts={k:np.median(fine[k])/np.median(values[100][k])-1 for k in METRICS}
            gaps={k:np.median(abs(fine[k]-values[200][k])) for k in METRICS}
            eligible=reach==48 and missing==0
            passes=sum(abs(x)<.10 for x in shifts.values())
            changes.append(dict(case=case,rule=rule,runs=48,hits=reach,missing=missing,
                          paired=delta,low=lo,high=hi,gentle_gain=gain,advance_change=relative,
                          angle=int(eligible and angle),preserve=int(eligible and preserve),
                          **{'change_'+k:v for k,v in shifts.items()},
                          **{'gap_'+k:v for k,v in gaps.items()},passes=passes,stable=int(eligible and passes==4)))
            print(case,rule,'paired under5 reduction, 95% limits, gentle gain and advance change, percent',
                  np.round(np.array([delta,lo,hi,gain,relative])*100,2),'50 vs 100',np.round(np.array(list(shifts.values()))*100,2),
                  'passes',passes)
    primary=[r for r in changes if r['rule']=='rotate']
    print('PASS complete data' if all(r['hits']==48 and not r['missing'] for r in changes) else 'INCOMPLETE')
    print('Primary', {k:sum(r[k] for r in primary)for k in ['angle','preserve','stable']},'of',len(primary))
    save(changes,'directions-score.csv')
    save(summary,'directions-summary.csv')

if __name__=='__main__':score()
