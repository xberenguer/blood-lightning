"""Blocked altitude interpolation on Stock et al. TELEX flight 41. See PROTOCOL.md."""
import csv,hashlib,io,sys,zipfile
from pathlib import Path
import numpy as np
from clouds import analytic
from field import EXE,from_clouds

DIGEST='e2853aa36640c0b5726a42d8a51fd28b6a67a76ac9c7e4103dd005199eeb4419'
TABLE='TELEX_raw/EFM_2004_Flt41.SD.asci.Exyz.Dmerge.csv'
L=12800.
def read(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:raise ValueError('TELEX file version mismatch')
    with zipfile.ZipFile(path)as z:
        raw=z.read(TABLE)
    assert b'Ez(V/m)' in raw[:255] and b'Alt(m)' in raw[:255]
    t,ez,alt,lat,lon=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=5,usecols=[0,1,4,9,10]).T
    geolocated=(abs(lat)<=90)&(abs(lon)<=180)
    in_range=(alt>=1000)&(alt<10000)
    good=geolocated & in_range & (abs(ez)<999999)
    print('Invalid coordinates', (~geolocated).sum(), 'then out of altitude range', (geolocated & ~in_range).sum(),
          'then invalid Ez', (geolocated & in_range & ~good).sum())
    print('Read',len(alt),'valid in range',good.sum(),'excluded',(~good).sum())
    return [a[good] for a in (t,ez,alt,lat,lon)]

def interpolate(a,h,xyz):
    p=xyz[::-1]/h
    if np.any(p<0) or np.any(p>len(a)-1):
        raise ValueError('Measurement outside box')
    lower=np.minimum(p.astype(int),len(a)-2)
    t=p-lower
    result=0
    for corner in np.ndindex(2,2,2):
        index=np.array(corner)[:,None]
        result+=a[tuple(lower+index)]*np.prod(np.where(index,t,1-t),axis=0)
    return result

def metrics(pred,y):
    d=pred-y
    rms=np.sqrt(np.mean(d*d))
    obs=np.sqrt(np.mean(y*y))
    corr=np.corrcoef(pred,y)[0,1] if np.ptp(pred)>0 and np.ptp(y)>0 else None
    return [len(y),float(rms),float(obs),float(np.mean(abs(d))),float(np.mean(d)),
            float(rms/obs),float(np.mean(np.sign(pred)==np.sign(y))),None if corr is None else float(corr)]

def linear(alt,y,train):
    heights,idx=np.unique(alt[train],return_inverse=True)
    level=np.bincount(idx,weights=y[train])/np.bincount(idx)
    return np.interp(alt,heights,level)

def run(path):
    t,y,alt,lat,lon=read(path)
    phase=alt%1000
    train=(phase<200)|(phase>=800)
    test=(phase>=300)&(phase<700)
    blocks=(alt//1000).astype(int)
    assert not np.any(train&test) and set(blocks[test])==set(range(1,10))
    print('Training',train.sum(),'test',test.sum(),'buffer',sum(~(train|test)))
    lat0=np.median(lat[train]);lon0=np.median(lon[train])
    dy=6371000*np.radians(lat-lat0)
    dx=6371000*np.cos(np.radians(lat0))*np.radians(lon-lon0)
    xyz=np.array([dx+L/2,dy+L/2,alt-400.0])
    print('x,y,z range',xyz.min(axis=1).round(1),xyz.max(axis=1).round(1))
    regions=np.array([[L/2,L/2,h,1250.,1.]for h in range(1500,9501,1000)])
    # Fit one coefficient per source using only training observations.
    # The last column is a constant background in units of 1000 V/m.
    matrix=np.column_stack([analytic(xyz[:,train],[s])[1][2] for s in regions]+[np.full(train.sum(),1000.)])
    beta,_,rank,_=np.linalg.lstsq(matrix,y[train],rcond=None)
    assert rank==len(beta)
    regions[:,-1]=beta[:-1];base=1000*beta[-1]
    print('Condition number',round(np.linalg.cond(matrix),2),'Q in C',beta[:-1].round(2),'ambient V/m',round(base,2))
    print('Training RMSE (V/m)',round(metrics(matrix@beta,y[train])[1],2))
    predictions={'zero':np.zeros(len(y)),'interpolation':linear(alt,y,train)}
    for n in (33,65):
        h=L/(n-1)
        _,e,steps,res=from_clouds(n,h,regions,base)
        predictions['Blood-'+str(n)]=interpolate(e[2],h,xyz)
        print(n,steps,res)
    vector=np.array([interpolate(component,h,xyz) for component in e])
    np.testing.assert_array_equal(vector[2],predictions['Blood-65'])
    predictions['continuous']=analytic(xyz,regions,base)[1][2]
    out=EXE.parent
    with (out/'flight41.csv').open('w',newline='')as f:
        writer=csv.writer(f)
        writer.writerow('model band_km count rmse_V_per_m observed_rms_V_per_m mae_V_per_m bias_V_per_m relative_rms sign_agreement correlation'.split())
        for name,model in predictions.items():
            for index in range(10):
                which=test if not index else test&(blocks==index)
                row=metrics(model[which],y[which])
                writer.writerow([name,index or 'overall',*row])
                if not index:print(name,*(None if v is None else round(v,5)for v in row))
    with (out/'predictions.csv').open('w',newline='')as f:
        w=csv.writer(f);w.writerow(['time','alt_m','Ez_recorded_V_per_m','subset',*predictions])
        w.writerows(zip(t,alt,y,np.where(test,'test',np.where(train,'training','buffer')),*predictions.values()))
    print('Blood vs same smooth continuous field, held-out RMSE V/m',metrics(predictions['Blood-65'][test],predictions['continuous'][test])[1])
    with (out/'vector-predictions.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['time','Ex_V_per_m','Ey_V_per_m','Ez_V_per_m'])
        w.writerows(zip(t,*vector))
    with (out/'sources.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['x_m','y_m','z_m','radius_m','charge_C','common_background_Ez_V_per_m'])
        w.writerows([*s,base] for s in regions)

if __name__=='__main__':
    run(Path(sys.argv[1]))
