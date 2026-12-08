import os,json,numpy as np,rasterio,concurrent.futures as cf
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from rasterio.enums import Resampling
from pystac_client import Client
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
lat,lon=20.2383,85.8317;B=[lon-0.0060,lat-0.0057,lon+0.0060,lat+0.0057]  # small margin around 1 km box
c=Client.open("https://earth-search.aws.element84.com/v1")
def items(yr):
    end=f"{yr}-12-31" if yr<2026 else "2026-11-15"
    its=list(c.search(collections=["sentinel-2-l2a"],bbox=B,datetime=f"{yr}-10-01/{end}",query={"eo:cloud_cover":{"lt":50}}).items());best={}
    for i in its:
        d=i.datetime.date()
        if d not in best or i.properties['eo:cloud_cover']<best[d].properties['eo:cloud_cover']: best[d]=i
    return list(best.values())
def scene(i):
    try:
        with rasterio.open(i.assets['red'].href) as s: crs=s.crs
        b=transform_bounds('EPSG:4326',crs,*B);b=[round(v/10)*10 for v in b];shape=(int((b[3]-b[1])/10),int((b[2]-b[0])/10))
        out={}
        for k in ['red','nir','swir16','green','scl']:
            with rasterio.open(i.assets[k].href) as s:
                w=from_bounds(*b,transform=s.transform)
                out[k]=s.read(1,window=w,out_shape=shape,resampling=Resampling.nearest if k=='scl' else Resampling.bilinear,boundless=True,fill_value=0).astype('float32')
        pb=float(i.properties.get('s2:processing_baseline','0') or 0);off=1000 if pb>=4.0 and not i.properties.get('earthsearch:boa_offset_applied',False) else 0
        for k in ['red','nir','swir16','green']: out[k]-=off
        good=np.isin(out['scl'],[4,5,6,7]);return out,good,b
    except Exception as e: return None
res={}
for yr in range(2017,2027):
    with cf.ThreadPoolExecutor(8) as ex: rs=[r for r in ex.map(scene,items(yr)) if r]
    nd=[];mw=[]
    for o,g,b in rs:
        with np.errstate(all='ignore'):
            n=(o['nir']-o['red'])/(o['nir']+o['red']);m=(o['green']-o['swir16'])/(o['green']+o['swir16'])
        n[~g]=np.nan;m[~g]=np.nan;nd.append(n);mw.append(m)
    ndvi=np.nanmedian(np.stack(nd),0);mndwi=np.nanmedian(np.stack(mw),0)
    np.savez_compressed(f'sv/oldtown_{yr}.npz',ndvi=ndvi,mndwi=mndwi,bounds=np.array(b))
    print(yr,len(rs),flush=True)
