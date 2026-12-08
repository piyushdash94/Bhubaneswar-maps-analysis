"""Sentinel-2 NDVI change, Oct–Dec medians 2017–19 vs 2024–26, over central and north-east Bhubaneswar incl. the Old Town."""
import os,json,sys,numpy as np,rasterio,urllib.request
from rasterio.warp import transform_bounds,reproject,Resampling
from rasterio.windows import from_bounds
from pystac_client import Client
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
W,S,E,N=85.7976,20.2280,85.8782,20.3700
tok=json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a"))['token']
c=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
ref=None
def grab(years):
    stack=[]
    global ref
    for y in years:
        its=list(c.search(collections=["sentinel-2-l2a"],bbox=[W,S,E,N],datetime=f"{y}-10-01/{y}-12-31",query={"eo:cloud_cover":{"lt":20}}).items())
        its.sort(key=lambda i:i.properties['eo:cloud_cover'])
        n=0
        for it in its:
            if n>=4: break
            try:
                arr={}
                for b in ('B04','B08','SCL'):
                    with rasterio.open(it.assets[b].href+'?'+tok) as s:
                        bb=transform_bounds('EPSG:4326',s.crs,W,S,E,N);w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths()
                        a=s.read(1,window=w).astype('float32');tr=s.window_transform(w)
                        if ref is None: ref=(s.crs,tr,a.shape if b!='SCL' else None)
                        if b=='SCL':
                            out=np.zeros(ref[2],'float32');reproject(a,out,src_transform=tr,src_crs=s.crs,dst_transform=ref[1],dst_crs=ref[0],resampling=Resampling.nearest);a=out
                        elif a.shape!=ref[2] or tr!=ref[1]:
                            out=np.zeros(ref[2],'float32');reproject(a,out,src_transform=tr,src_crs=s.crs,dst_transform=ref[1],dst_crs=ref[0],resampling=Resampling.bilinear);a=out
                        arr[b]=a
                r,nir,scl=arr['B04'],arr['B08'],arr['SCL']
                off=1000 if it.datetime.year>=2022 else 0  # processing baseline 04.00 adds +1000 to L2A reflectance from Jan 2022
                bad0=(r==0)
                r=r-off;nir=nir-off
                bad=np.isin(scl,[0,1,3,8,9,10])|bad0
                if bad.mean()>0.3: continue
                nd=(nir-r)/(nir+r+1e-6);nd[bad]=np.nan;stack.append(nd);n+=1;print(y,it.id,it.properties['eo:cloud_cover'],flush=True)
            except Exception as e: print('skip',it.id,str(e)[:90],flush=True)
    return np.nanmedian(np.stack(stack),0)
a=np.load('/home/claude/ndvi/ndvi_a.npy') if 'b' in sys.argv else grab([2017,2018,2019])
if 'b' in sys.argv:
    m=json.load(open('/home/claude/ndvi/meta.json'));from affine import Affine;from rasterio.crs import CRS;ref=(CRS.from_string(m['crs']),Affine(*m['transform']),tuple(m['shape']))
b=grab([2024,2025,2026])
np.save('/home/claude/ndvi/ndvi_a.npy',a);np.save('/home/claude/ndvi/ndvi_b.npy',b)
json.dump({'crs':str(ref[0]),'transform':list(ref[1])[:6],'shape':list(ref[2]),'bbox':[W,S,E,N]},open('/home/claude/ndvi/meta.json','w'))
print('done',a.shape)
