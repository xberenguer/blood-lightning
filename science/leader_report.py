"""Portable replay. Irregular 3D coordinates and per-iteration charges come from Blood."""
from pathlib import Path
import base64,csv,hashlib,json
import numpy as np
from leader import grow
from leader_study import setup,TAGS
from leader_render import OUT
def report():
    rows=list(csv.DictReader((OUT/'leader-sensitivity.csv').open()))
    content={}
    for tag in TAGS:
        opts=setup(tag);t=grow(**opts,seed=12710)
        group=[r for r in rows if r['case']==tag]
        assert len(group)==16 and group[0]['seed']=='12710'
        assert hashlib.sha256(t.xyz.tobytes()+t.parent.tobytes()).hexdigest()==group[0]['path_digest']
        med=lambda key:float(np.median([float(r[key])for r in group]))
        image=base64.b64encode((OUT/('leader-'+tag+'.jpg')).read_bytes()).decode()
        content[tag]=dict(pts=t.xyz.astype(int).tolist(),parent=t.parent.tolist(),charge=t.history.round(7).tolist(),
            field=t.field.round(1).tolist(),choices=t.nodes[:,7].astype(int).tolist(),capped=t.capped,step=opts['h'],
            radius=opts['h']*opts['scale'],threshold=opts['threshold']/1000,source=opts['spheres'].tolist(),
            photo='data:image/jpeg;base64,'+image,span=med('span_z_m'),length=med('length_m'),forks=med('forks'),
            total=med('positive_C'),stops=sum(int(r['capped'])for r in group))
    with (OUT/'leader-radius.csv').open() as f:
        audit=list(csv.DictReader(f))
    assert len(audit)==96 and all(int(r['hit'])==1 and int(r['choices'])>0 for r in audit)
    controls=[]
    for step in [50,100,200]:
        group=[r for r in audit if r['mode']=='fixed' and int(r['step_m'])==step]
        assert len(group)==16
        span=np.median([float(r['span_z_m']) for r in group])/1000
        controls.append(f'<div class="bar"><span>{step} m</span><div><i style="width:{span/3:.5%}"></i></div><b>{span:.2f} km</b></div>')
    page=Path(__file__).with_name('leader.html.in').read_text()
    (OUT/'Growing a leader.html').write_text(page.replace('CONTROLS_HERE',''.join(controls)).replace('RUNS_HERE',json.dumps(content,separators=(',',':'))))
if __name__=='__main__':report()
