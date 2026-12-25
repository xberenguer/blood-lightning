"""Fit channel topology, width and scattered light to the 299 visible maps.

Usage: python tools/fit_bolts.py sky.gray track.bin data/bolts.bin
Requires ffmpeg and NumPy. No image is included in the executable.
"""
import sys,subprocess,math,heapq
from pathlib import Path
import numpy as np
W=512
H=238
def atlas(p):
 if p.suffix=='.gray': raw=np.memmap(p,dtype='u1',mode='r')
 else:
  raw=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-threads','1','-i',p,'-filter_threads','1','-pix_fmt','gray','-threads','1','-f','rawvideo','-'])
 assert len(raw)==8192*16184
 return np.frombuffer(raw,dtype=np.uint8).reshape(68,H,16,W).transpose(0,2,1,3).reshape(-1,H,W)

def trace(b):
 # A weighted path through the luminous center bridges tiny breaks in a channel.
 yy,xx=np.where(b>16)
 pixels={int(y)*1024+int(x):int(v) for x,y,v in zip(xx,yy,b[yy,xx])}
 edges={}
 steps=[(i+j*1024,math.hypot(i,1.3*j),i%2==0 and j%2==0) for i in range(-2,3) for j in range(-2,3) if i or j]
 for p,v in pixels.items():
  edges[p]=[(p+i,d*(1+0.00011*(170-pixels[p+i])**2)) for i,d,skip in steps if p+i in pixels and
      (not skip or p+i//2 not in pixels)]
 def walk(points,state=None):
  # Only update distances improved by the last branch.
  prev,cost,dist=state if state is not None else ({},{},{})
  for p in points:prev[p]=None;cost[p]=0;dist[p]=0.
  q=[(0,p) for p in sorted(points)]
  while q:
   z,p=heapq.heappop(q)
   if z>cost[p]:continue
   for t,h in edges[p]:
    if z+h < cost.get(t,1e9):
     heapq.heappush(q,(z+h,t));cost[t]=z+h;prev[t]=p
     dist[t]=dist[p]+math.hypot(t%1024-p%1024,1.3*(t//1024-p//1024))
  far=max(dist,key=lambda p:dist[p]*(.55+.45*min(1,pixels[p]/80)))
  seg=[]
  while far is not None:seg.append(far);far=prev[far]
  return seg,dist,dist[seg[0]]
 seen=set();candidates=[]
 for p in sorted(pixels,key=pixels.get,reverse=True):
  if p in seen:continue
  path,comp,length=walk([p]);seen.update(comp)
  if len(comp)<12 or length<4:continue
  path,dist,length=walk([path[0]])
  energy=sum(pixels[q] for q in comp)
  candidates.append((length**.55*energy**.45,path,length,comp))
 if not candidates:raise RuntimeError('no channels')
 candidates.sort(key=lambda k:-k[0])
 def xy(path):return np.array([(p%1024,p//1024)for p in path],dtype=float)

 def ridge(path):
  # Short branches need at least two luminous samples with darker
  # flanks on BOTH sides. Broad trunk shoulders fail this test.
  dx=path[0]%1024-path[-1]%1024
  dy=(path[0]//1024-path[-1]//1024)*1.3
  h=max(.01,math.hypot(dx,dy))
  normal=round(-dy*2.6/h)+1024*round(dx*2/h)
  samples=path[:-1]
  good=sum(pixels[p]>=34 and max(pixels.get(p+normal,0),pixels.get(p-normal,0))<pixels[p]*.69
           for p in samples)
  return good>=2 and good*2>=len(samples)

 # Trace the longest remaining offshoot after each branch is accounted for.
 # The minimum arc stops thickness across the trunk becoming a false twig.
 paths=[]; joints=set()
 for _,main,length,comp in candidates:
  if paths and length<6:continue
  paths.append(main)
  state=({},{},{})
  front=main
  while True:
   path,_,length=walk(front,state)
   if length<3.6:break
   front=path
   if length<8.5 and not ridge(path):
    # Suppress the rejected tip without making it an attachment point.
    state[2][path[0]]=0
    front=[]
    continue
   joints.add(path[-1])
   paths.append(path[::-1])
 verts=[]
 for path in paths:
  coords=xy(path)
  arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(coords,axis=0)*[1,1.3],axis=1))]
  if arc[-1]<1:continue
  points=coords*[1,1.3]
  ids={0,len(path)-1}|{k for k,pt in enumerate(path) if pt in joints}
  def refine(a,d):
   if d-a<=1:return
   span=arc[d]-arc[a]
   t=(arc[a+1:d]-arc[a])/span
   v=points[a+1:d]-points[a]-t[:,None]*(points[d]-points[a])
   error=np.linalg.norm(v,axis=1)+np.minimum(t,1-t)*span*0.15
   mid=error.argmax()
   if error[mid]>.49 or span>3.8:
    j=a+1+mid;ids.add(j)
    refine(a,j);refine(j,d)
  for start,end in zip(sorted(ids),sorted(ids)[1:]):refine(start,end)
  # Sample bands together. Use a narrow intensity-weighted centre so
  # nearby branches cannot drag a kink into the middle of a fork.
  j=np.array(sorted(ids))
  delta=points[np.minimum(j+2,len(path)-1)]-points[np.maximum(j-2,0)]
  dx,dy=(delta/np.maximum(.01,np.linalg.norm(delta,axis=1))[:,None]).T[:,:,None,None]
  u,w=coords[j].T[:,:,None,None]
  x=np.clip(np.rint(u-dy*cross+dx*along).astype(int),0,W-1)
  y=np.clip(np.rint(w+(dx*cross+dy*along)/1.3).astype(int),0,H-1)
  band=b[y,x].astype(float)
  peaks=band.max(axis=2)
  power=.65*peaks[:,2]+.35*np.median(peaks,axis=1)
  narrow=np.median(band.sum(axis=2)/(1+peaks),axis=1)*.5
  width=np.clip(narrow*.45,.6,5.)
  joint=np.array([path[k] in joints for k in j])
  if len(paths)>=9 and arc[-1]<70:
   width[joint]*=.83
   power*=np.where(joint,.90,.96 if len(paths)>=15 else 1.)
  weights=band**2*np.exp(-.22*cross**2-.65*along**2)
  skew=np.clip((cross*weights).sum((1,2))/np.maximum(1,weights.sum((1,2))),-.6,.6)
  skew[joint]=0
  center=coords[j]+skew[:,None]*np.c_[-dy.ravel(),dx.ravel()/1.3]
  unit=np.zeros((len(j),6),dtype='u1')
  unit[:,:4]=np.rint(32*np.clip(center,0,[511,237])).astype('<u2').view('u1').reshape(-1,4)
  unit[:,4]=np.clip(np.rint(power),1,179)
  unit[:,5]=np.clip(np.rint(width*48),1,255)
  verts.extend([len(j)%256,len(j)//256])
  verts.extend(unit.tobytes())
 return verts+[0,0]
along,cross=np.mgrid[-2:3,-6:6.1:.5]

def basis(n,m):
 z=np.cos(np.pi*(np.arange(n)[:,None]+.5)*np.arange(m)[None,:]/n)
 z[:,1:]*=2
 return z/n

a=basis(238,12);b=basis(512,24)
c=a*np.array([238]+[119]*11)
d=b*np.array([512]+[256]*23)
def spread(b):
 t=b[::2,::2].astype('f4')
 t=np.maximum(t,b[1::2,1::2]).copy()
 for p in range(2):
  for j in range(1,len(t)):
   t[j]=np.maximum(t[j],t[j-1]*.887)
   t[j,1:]=np.maximum(t[j,1:],t[j-1,:-1]*.865)
   t[j,:-1]=np.maximum(t[j,:-1],t[j-1,1:]*.865)
  for j in range(1,t.shape[1]):
   t[:,j]=np.maximum(t[:,j],t[:,j-1]*.915)
  t=t[::-1,::-1]
 for r in [1,1]:
  for ax in [0,1]:
   y=np.pad(t,[(r+1,r),(0,0)],mode='edge').cumsum(0)
   t=((y[2*r+1:]-y[:-2*r-1])/(2*r+1)).T
 return t
def low(g):return (c[::2]@(a[::2].T@g@b[::2]*4)@d[::2].T)

def illumination(glow,channel):
 # Fit the soft halo and how strongly it is influenced by a nearby ray.
 # Work on a half-sized field for the distance transform. Only the
 # coefficients and two local scattering gains go into the runtime.
 y=glow[::2,::2].astype(float); z=spread(channel)
 broad=low(y)
 v=np.clip((broad-45)/120,0.,1.)*z
 f=z-low(z)
 h=v-low(v)
 x=np.stack([f-h,h],axis=2).reshape(-1,2)
 # Regularize towards the population estimate when the flash is small.
 lam=0.014*np.sum(f*f)
 co=np.linalg.solve(x.T@x+lam*np.eye(2),x.T@(y-broad).ravel()+lam*np.array([.10,.72]))
 base,top=np.clip(co,[0.,.1],[.93,1.13])
 residual=base*z+(top-base)*v
 coef=a.T@glow@b - 4*a[::2].T@residual@b[::2]
 # Store the cosine coefficients as signed fixed point with 1/512 precision.
 encoded=np.clip(np.rint(coef*512),-32768,32767).astype('<i2')
 # DC is supplied separately. Store one reference level under the
 # bright channel to calibrate its immediate halo after warping.
 encoded[0,0]=round(glow[channel>30].mean())
 return list(encoded.tobytes())+[glow.mean()*2,glow.std()*3,base*200,top*200]
def fit():
 sky=atlas(Path(sys.argv[1]))
 score=Path(sys.argv[2])
 if score.suffix=='.xz':
  import lzma
  score=lzma.decompress(score.read_bytes())
 else:score=score.read_bytes()
 assert len(score)==1622494
 lookup=np.frombuffer(score,dtype='<u2',offset=1620924)
 result=[]
 for n in range(299):
  slot=int(np.nonzero(lookup==n+1)[0][0]);glow=sky[4+slot];channel=sky[789+n]

  # Retain the original channel survival function. A single global width
  # cannot represent a forked crawler and a bright vertical strike equally.
  tail=np.cumsum(np.bincount(channel.ravel(),minlength=256)[::-1])[::-1]
  counts=tail[1:181].astype('<u2')
  assert counts.max()==tail[1]
  result.append(list(np.clip(np.rint(illumination(glow,channel)),0,255).astype('u1'))+
                list(counts.tobytes())+trace(channel))
 sizes=np.array(list(map(len,result)))
 print('profiles',len(result),'total',sizes.sum()+1196,'sizes',np.percentile(sizes,[0,25,50,75,90,100]))
 offsets=np.cumsum(np.r_[1196,sizes[:-1]])
 assert sizes.sum()+1196<2**32
 Path(sys.argv[3]).write_bytes(offsets.astype('<u4').tobytes()+b''.join(bytes(row) for row in result))

if __name__=='__main__':fit()
