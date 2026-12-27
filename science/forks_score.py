"""Resample complete seeds. Endpoints within a seed always stay paired."""
import csv
import numpy as np
from forks_study import GRIDS,RULES,BASE,SHIFT,ANGLES,OUT,save

METRICS=('forks_km','span_z_m','positive_C')
DETAIL=METRICS+('lateral_km','forks','lateral','repeat_site','positive_links','negative_links',
                'lateral_positive','lateral_negative','total_ends','active_ends','end_steps','end_forced',
                'side_forced','horizontal_m','turn_deg','top_along_m','top_cross_m','length_m','nodes')
def score():
    with (OUT/'forks-runs.csv').open() as f:raw=list(csv.DictReader(f))
    assert len(raw)==768
    lookup={(r['case'],r['azimuth'],int(r['rule_m']),int(r['step_m']),int(r['seed'])):r for r in raw}
    assert len(lookup)==len(raw)
    detail=[];scores=[]
    rng=np.random.default_rng(731)
    for case,seeds,angles,rules in [('aligned',BASE,('',),RULES),('shifted',SHIFT,tuple(map(str,ANGLES)),(0,1000))]:
        idx=rng.integers(len(seeds),size=(4096,len(seeds)))
        diffs={}
        for rule in rules:
            g=np.empty((len(seeds),3,len(angles),len(DETAIL)))
            hits=0
            for j,h in enumerate(GRIDS):
                for k,a in enumerate(angles):
                    records=[lookup[case,a,rule,h,s]for s in seeds]
                    ok=sum(int(r['hit'])for r in records);hits+=ok
                    g[:,j,k]=[[float(r[x]) if r[x]!='' else np.nan for x in DETAIL] for r in records]
                    detail.append(dict(case=case,azimuth=a,rule_m=rule,step_m=h,seeds=len(seeds),hit=ok,
                        **dict(zip(DETAIL,np.median(g[:,j,k],axis=0)))))
                if len(angles)>1:
                    detail.append(dict(case=case,azimuth='mean',rule_m=rule,step_m=h,seeds=len(seeds),hit=sum(r['hit'] for r in detail[-3:]),
                        **dict(zip(DETAIL,np.median(g[:,j].mean(axis=1),axis=0)))))
            y=g.mean(axis=2)[:,:,:len(METRICS)]
            med=np.median(y,axis=0)
            diffs[rule]=abs(y[:,2]-y[:,0])
            gap=np.median(diffs[rule],axis=0)
            orig=np.median(diffs[0],axis=0)
            boot=np.median(diffs[0][idx],axis=1)-np.median(diffs[rule][idx],axis=1)
            ci=np.percentile(boot,[2.5,97.5],axis=0)
            for m,name in enumerate(METRICS):
                relative=abs(med[0,m]/med[1,m]-1) if med[1,m] else np.inf
                scores.append(dict(case=case,rule_m=rule,metric=name,seeds=len(seeds),hits=hits,
                    runs=len(seeds)*3*len(angles),fine=med[0,m],middle=med[1,m],coarse=med[2,m],
                    grid_gap=gap[m],reduction=orig[m]-gap[m],low=ci[0,m],high=ci[1,m],
                    relative=relative,stable=int(relative<.10)))
            if rule in (0,1000):
                print(case,rule,hits,'target crossings',len(seeds)*3*len(angles),'runs')
                for s in scores[-3:]:
                    print(s['metric'],'50 100 200 gap reduction low high change pct',
                          np.round([s[q]for q in ('fine','middle','coarse','grid_gap','reduction','low','high')]+[100*s['relative']],4))
                if rule==1000:
                    print('joint reduction',all(s['reduction']>0 for s in scores[-3:]),
                          'all lower bounds positive',all(s['low']>0 for s in scores[-3:]),
                          'stable',all(s['stable'] and s['hits']==s['runs'] for s in scores[-3:]))
    save(detail,'forks-summary.csv')
    save(scores,'forks-score.csv')
if __name__=='__main__':score()
