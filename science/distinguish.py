"""Fixed, label-hidden paired diagnostic. See DISCRIMINATION.md for limits."""
import csv
from random import Random

import numpy as np
from field import EXE

def prepare(seed):
    rng = Random(seed)
    with EXE.with_name('predictions.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['subset'] == 'test']
    pairs, key = [], []
    for band in range(1, 10):
        lo = 1000 * band + 300
        bins = [[r for r in rows if start <= float(r['alt_m']) < start + 100]
                for start in range(lo, lo+400, 100)]
        if not all(bins):
            print('Excluded band', band, 'sample counts', list(map(len,bins)))
            continue
        def means(label):
            return [np.mean([float(r[label]) for r in group]) for group in bins]
        for model in ('Blood-65','interpolation'):
            pair = np.array([means('Ez_recorded_V_per_m'), means(model)])
            left, right = rng.sample([0,1],2)
            pairs.append(pair[[left,right]])
            key.append((model,band,left))
    order = rng.sample(range(len(key)),len(key))
    return [pairs[i] for i in order], [key[i] for i in order]

def decide(pair, normalized):
    if normalized:
        centered = pair - pair.mean(axis=1,keepdims=True)
        norm = np.sqrt((centered**2).mean(axis=1,keepdims=True))
        pair = centered / np.where(norm==0,1,norm)
    scores = np.sqrt((np.diff(pair,n=2,axis=1)**2).mean(axis=1))
    return (None if scores[0] == scores[1] else int(scores[1]>scores[0])), scores

def judge(anonymous):
    return [[decide(pair, mode) for mode in (False,True)] for pair in anonymous]

def run(seed=420027):
    anonymous, key = prepare(seed)
    decisions = judge(anonymous)
    results = []
    for (name,band,answer), choices in zip(key, decisions, strict=True):
        for rule,(choice,scores) in zip(('raw','normalized'),choices,strict=True):
            credit = .5 if choice is None else float(choice==answer)
            results.append([name,band,rule,answer,choice,*scores,credit])
    return results

def summary(results):
    return sorted((r[0], r[1], r[2], r[-1]) for r in results)

if __name__=='__main__':
    rows = run()
    assert summary(rows)==summary(run(8415))
    for name in ('Blood-65','interpolation'):
        for rule in ('raw','normalized'):
            scores=[r[-1] for r in rows if r[0]==name and r[2]==rule]
            print(name,rule,'picked balloon',sum(scores),'of',len(scores),'bands')
    with EXE.with_name('pairs.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('model band rule balloon_position_0_left choice_0_left left_score right_score credit'.split())
        w.writerows(rows)
