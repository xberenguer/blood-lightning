"""Read raw 8-bit luma samples from the public Säntis video. No enhancement."""
from pathlib import Path
import subprocess,csv,sys
import numpy as np
import hashlib
p=Path(sys.argv[1]).resolve()
output=Path(__file__).resolve().parent/'out'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='4166d98639d37884da47919f65c6a473c8e43c3b90a9d05e1f45791f4baa1312'
proc=subprocess.Popen(['ffmpeg','-v','error','-threads','1','-i',str(p),'-filter_threads','1','-vf','extractplanes=y','-pix_fmt','gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
size=512*512
observations=[]
frames={}
for i in range(1890):
    frame=proc.stdout.read(size)
    assert len(frame)==size
    a=np.frombuffer(frame,dtype='u1').reshape(512,512)[:478]
    if i==0: ref=a.copy()
    diff=np.maximum(a.astype('i2')-ref,0)
    if i in (407,417,422):frames[i]=diff
    observations.append([i,i/30,int(a.max()),int(diff.sum()),int((diff>12).sum()),int((diff>48).sum()),int((a>=235).sum())])
assert not proc.stdout.read(1) and proc.wait()==0
with open(output/'optical.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow('index playback_seconds max_Y sum_positive_vs_first count_above_12 count_above_48 count_Y_ge_235'.split())
    w.writerows(observations)
d=np.array(observations)
print('first',observations[0])
for j in [3,4,5]:
 ix=d[:,j].argmax()
 print('peak',j,observations[ix])
 mask=d[:,j]>.10*d[:,j].max()
 print('10% active',sum(mask),np.nonzero(mask)[0][[0,-1]])
print([(i,int(d[i,3]))for i in range(400,1151,50)])

# Brightness comparisons use decoded pixels, with no optical calibration.
indices = (407,417,422)
for k in indices:
    print(k, 'relative signal', observations[k][3]/observations[407][3])
print('Mean interval from embedded timestamps, µs', (549831-378405)/1889)
with open(output/'footprints.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow('threshold peak_pixels later_pixels intersection_pixels later_inside_peak intersection_over_union'.split())
    for threshold in (12,24,48,96):
        peak=frames[407]>threshold
        later=frames[422]>threshold
        inside=int(np.sum(peak&later))
        line=[threshold,int(peak.sum()),int(later.sum()),inside,inside/int(later.sum()),inside/int((peak|later).sum())]
        out.writerow(line)
        print(*line)
