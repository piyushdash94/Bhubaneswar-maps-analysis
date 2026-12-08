import json, numpy as np, rasterio, concurrent.futures as cf
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from rasterio.enums import Resampling
from pystac_client import Client
L=json.load(open('localities.json'))
U=[85.80,20.27,85.88,20.37]
c=Client.open("https://earth-search.aws.element84.com/v1")
def items(yr):
    end=f"{yr}-12-31" if yr<2026 else "2026-11-15"
    its=list(c.search(collections=["sentinel-2-l2a"],bbox=U,datetime=f"{yr}-10-01/{end}",query={"eo:cloud_cover":{"lt":50}}).items())
    best={}
    for i in its:
        d=i.datetime.date()
        if d not in best or i.properties['eo:cloud_cover']<best[d].properties['eo:cloud_cover']: best[d]=i
    return list(best.values())
def read(href,shape,bounds_utm,res):
    with rasterio.open(href) as s:
        w=from_bounds(*bounds_utm,transform=s.transform)
        return s.read(1,window=w,out_shape=shape,resampling=res,boundless=True,fill_value=0).astype('float32')
def scene(i):
    with rasterio.open(i.assets['red'].href) as s: crs=s.crs
    b=transform_bounds('EPSG:4326',crs,*U); b=[round(v/10)*10 for v in b]
    shape=(int((b[3]-b[1])/10),int((b[2]-b[0])/10))
    try:
        bands={k:read(i.assets[k].href,shape,b,Resampling.bilinear if k!='scl' else Resampling.nearest) for k in ['red','nir','swir16','green','scl']}
    except Exception as e: return None
    off=0
    pb=float(i.properties.get('s2:processing_baseline','0') or 0)
    if pb>=4.0 and not i.properties.get('earthsearch:boa_offset_applied',False): off=1000
    for k in ['red','nir','swir16','green']: bands[k]=bands[k]-off
    good=np.isin(bands['scl'],[4,5,6,7])  # veg, bare, water, unclassified
    return bands,good,b,crs
yrs=list(range(2017,2027)); out={}
for yr in yrs:
    its=items(yr)
    with cf.ThreadPoolExecutor(8) as ex: res=[r for r in ex.map(scene,its) if r]
    stk={k:[] for k in ['ndvi','ndbi','mndwi']}
    for bands,good,b,crs in res:
        r,n,s1,g=bands['red'],bands['nir'],bands['swir16'],bands['green']
        with np.errstate(all='ignore'):
            ndvi=(n-r)/(n+r); ndbi=(s1-n)/(s1+n); mndwi=(g-s1)/(g+s1)
        for k,v in zip(stk,[ndvi,ndbi,mndwi]): v[~good]=np.nan; stk[k].append(v)
    comp={k:np.nanmedian(np.stack(v),0) for k,v in stk.items()}
    nobs=np.sum(~np.isnan(np.stack(stk['ndvi'])),0)
    np.savez_compressed(f's2_{yr}.npz',**comp,nobs=nobs,bounds=np.array(b))
    tr=rasterio.transform.from_bounds(*b,comp['ndvi'].shape[1],comp['ndvi'].shape[0])
    out[yr]={'scenes':len(res),'crs':str(crs)}
    for name,(lat,lon) in L.items():
        bb=transform_bounds('EPSG:4326',crs,lon-0.0048,lat-0.0045,lon+0.0048,lat+0.0045)
        w=from_bounds(*bb,transform=tr).round_offsets().round_lengths()
        sl=(slice(w.row_off,w.row_off+w.height),slice(w.col_off,w.col_off+w.width))
        nv,nb,mw=comp['ndvi'][sl],comp['ndbi'][sl],comp['mndwi'][sl]
        land=(mw<0)&~np.isnan(nv)
        bu=nb-nv
        out[yr][name]={'ndvi':float(np.nanmean(nv[land])),'ndbi':float(np.nanmean(nb[land])),
            'built_frac':float(np.mean(bu[land]>0)),'green_frac':float(np.mean(nv[land]>0.4)),'px':int(land.sum()),'min_obs':int(nobs[sl].min())}
    print(yr,len(res),{k:round(v['built_frac'],3) for k,v in out[yr].items() if isinstance(v,dict)},flush=True)
json.dump(out,open('s2_results.json','w'),indent=1)
