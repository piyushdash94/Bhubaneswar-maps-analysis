import os,json,numpy as np,rasterio,urllib.request,concurrent.futures as cf
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
L={k:v for k,v in json.load(open('/home/claude/sv/localities.json')).items() if k!='VSS Nagar'}
U=[85.79,20.26,85.89,20.38]
tok=json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"))['token']
c=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
items=[]
for yr in range(2013,2027):
    its=list(c.search(collections=["landsat-c2-l2"],bbox=U,datetime=f"{yr}-03-01/{yr}-05-31",query={"eo:cloud_cover":{"lt":40},"platform":{"in":["landsat-8","landsat-9"]}}).items())
    items+=its
print('scenes',len(items),flush=True)
def proc(it):
    try:
        hl=it.assets['lwir11'].href+'?'+tok; hq=it.assets['qa_pixel'].href+'?'+tok
        with rasterio.open(hl) as s:
            crs=s.crs; bb=transform_bounds('EPSG:4326',crs,*U); w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths()
            st=s.read(1,window=w).astype('float32'); wt=s.window_transform(w)
        with rasterio.open(hq) as s: qa=s.read(1,window=w)
        bad=((qa>>1)&1)|((qa>>3)&1)|((qa>>4)&1)|((qa>>7)&1)|(st==0)
        lst=st*0.00341802+149.0-273.15; lst[bad.astype(bool)]=np.nan
        if np.mean(~np.isnan(lst))<0.5: return None
        ref=np.nanmedian(lst); out={'date':it.datetime.date().isoformat(),'platform':it.properties['platform'],'city_median':float(ref)}
        for n,(lat,lon) in L.items():
            b2=transform_bounds('EPSG:4326',crs,lon-0.0048,lat-0.0045,lon+0.0048,lat+0.0045)
            ww=from_bounds(*b2,transform=wt).round_offsets().round_lengths()
            sub=lst[ww.row_off:ww.row_off+ww.height,ww.col_off:ww.col_off+ww.width]
            if np.mean(~np.isnan(sub))<0.7: out[n]=None
            else: out[n]=float(np.nanmedian(sub)-ref)
        return out
    except Exception as e: return {'err':str(e)[:80],'date':it.datetime.date().isoformat()}
with cf.ThreadPoolExecutor(8) as ex: res=[r for r in ex.map(proc,items) if r]
res.sort(key=lambda r:r['date'])
json.dump(res,open('/home/claude/flood/lst_scenes.json','w'),indent=1)
ok=[r for r in res if 'err' not in r];print('usable',len(ok),'errors',sum('err' in r for r in res))
for r in ok: print(r['date'],round(r['city_median'],1),{k[:6]:(round(v,2) if v is not None else None) for k,v in r.items() if k in L})
