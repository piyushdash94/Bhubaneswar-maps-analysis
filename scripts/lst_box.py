import os,json,numpy as np,rasterio,urllib.request,concurrent.futures as cf
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
lat,lon=20.2383,85.8317;B=[lon-0.0048,lat-0.0045,lon+0.0048,lat+0.0045];U=[85.79,20.26,85.89,20.38]
prev={(r['date'],r['platform']):r for r in json.load(open('flood/lst_scenes.json')) if 'err' not in r}
tok=json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"))['token']
c=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
items=[]
for yr in range(2013,2027):
    items+=list(c.search(collections=["landsat-c2-l2"],bbox=U,datetime=f"{yr}-03-01/{yr}-05-31",query={"eo:cloud_cover":{"lt":40},"platform":{"in":["landsat-8","landsat-9"]}}).items())
def proc(it):
    key=(it.datetime.date().isoformat(),it.properties['platform'])
    if key not in prev: return None
    try:
        with rasterio.open(it.assets['lwir11'].href+'?'+tok) as s:
            w=from_bounds(*transform_bounds('EPSG:4326',s.crs,*B),transform=s.transform).round_offsets().round_lengths();st=s.read(1,window=w).astype('float32')
        with rasterio.open(it.assets['qa_pixel'].href+'?'+tok) as s: qa=s.read(1,window=w)
        bad=((qa>>1)&1)|((qa>>3)&1)|((qa>>4)&1)|((qa>>7)&1)|(st==0);lst=st*0.00341802+149.0-273.15;lst[bad.astype(bool)]=np.nan
        if np.mean(np.isfinite(lst))<0.7: return None
        return key[0],float(np.nanmedian(lst)-prev[key]['city_median'])
    except Exception: return None
with cf.ThreadPoolExecutor(8) as ex: res=[r for r in ex.map(proc,items) if r]
json.dump(res,open('flood/lst_oldtown.json','w'));print('scenes',len(res))
