import os,json,numpy as np,rasterio,urllib.request
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds,reproject,Resampling
from pystac_client import Client
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
tok=json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-1-rtc"))['token']
c=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
B=[85.74,20.20,85.93,20.40]
its=[i for i in c.search(collections=["sentinel-1-rtc"],bbox=B,datetime="2026-06-01/2026-08-25").items() if i.properties.get('sat:relative_orbit')==121]
its.sort(key=lambda i:i.datetime)
print([i.datetime.date().isoformat() for i in its])
grid=None;stack={}
for i in its:
    h=i.assets['vh'].href+'?'+tok
    with rasterio.open(h) as s:
        if grid is None:
            bb=transform_bounds('EPSG:4326',s.crs,*B);w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths()
            a=s.read(1,window=w).astype('float32');grid=dict(crs=s.crs,transform=s.window_transform(w),shape=a.shape)
        else:
            a=np.zeros(grid['shape'],'float32')
            reproject(rasterio.band(s,1),a,dst_transform=grid['transform'],dst_crs=grid['crs'],resampling=Resampling.bilinear)
    a[a<=0]=np.nan;stack[i.datetime.date().isoformat()]=10*np.log10(a)
np.savez_compressed('flood/sar_vh.npz',**{k.replace('-','_'):v for k,v in stack.items()})
json.dump({'crs':str(grid['crs']),'transform':list(grid['transform'])[:6],'shape':grid['shape'],'dates':list(stack)},open('flood/sar_grid.json','w'))
print('saved',{k:float(np.nanmedian(v)) for k,v in stack.items()})
