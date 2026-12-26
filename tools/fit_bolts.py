"""Recover channel centerlines offline, one map at a time."""
import heapq
import math
import numpy as np

W, H = 512, 238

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
  verts.append(np.column_stack((np.rint(32*np.clip(center,0,[511,237]))/32,
                  np.clip(np.rint(power),1,179),np.clip(np.rint(width*48),1,255)/48)))
 return verts

along,cross=np.mgrid[-2:3,-6:6.1:.5]
