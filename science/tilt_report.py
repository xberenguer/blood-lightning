"""Static chart of published summary measures alongside all simulated examples."""
import csv
from pathlib import Path
from statistics import median
from leader import EXE
OUT=EXE.parent

# Lyu et al. (2016), Table 1, in published order. Degrees from vertical.
RADIO={'end':[11,35,38,11,17,6],'mean':[21,29,31,36,40,27]}

def graph(values,source,shade):
    vals=sorted(values)
    levels=[]
    dots=[]
    for v in vals:
        assert 0<=v<=70
        row=next((j for j,last in enumerate(levels) if v>last+1.8),len(levels))
        if row==len(levels):levels.append(v)
        levels[row]=v
        dots.append(f'<i title="{v:.1f}°" style="left:{v/70:.6%};bottom:{6+row*13}px"></i>')
    height=max(50,len(levels)*13+7)
    return f'<div class="row {shade}"><span>{source} <small>· {len(vals)}</small></span><div class="track" style="height:{height}px">{"".join(dots)}</div><strong>{median(vals):.1f}°</strong></div>'

def report():
    with (OUT/'leader-tilt.csv').open() as f:rows=list(csv.DictReader(f))
    page=Path(__file__).with_name('tilt.html.in').read_text()
    blocks=[]
    for key,title,desc in [('end','Overall direction','Tilt of the straight line from the first sampled point to the last.'),
                            ('mean','Direction of individual segments','Average tilt between successive points along each path.')]:
        blocks.append(f'<section><h2>{title}</h2><p>{desc}</p>')
        ticks=''.join(f'<label>{k}°</label>' for k in range(0,71,10))
        blocks.append(f'<div class="row top"><span>Paths</span><div class="axis">{ticks}</div><span>Median</span></div>')
        blocks.append(graph(RADIO[key],'Radio','gold'))
        for tag,title in [('pair','Aligned'),('shift','Offset')]:
            group=[r for r in rows if r['case']==tag and r['cap']=='256']
            assert len(group)==16
            blocks.append(graph([float(r[key+'_265']) for r in group],title,'ice' if tag=='pair' else 'sea'))
        blocks.append('</section>')
    (OUT/'Upward paths.html').write_text(page.replace('CHART_HERE',''.join(blocks)))
if __name__=='__main__':report()
