import os,json,numpy as np,rasterio,urllib.request,concurrent.futures as cf
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
L={k:v for k,v in json.load(open('sv/localities.json')).items() if k!='VSS Nagar'}
U=[85.80,20.27,85.88,20.37]
tok=json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"))['token']
c=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
def scene(it):
    try:
        out={'date':it.datetime.date().isoformat(),'platform':it.properties['platform']}
        r=it.assets['red'].href+'?'+tok;n=it.assets['nir08'].href+'?'+tok;q=it.assets['qa_pixel'].href+'?'+tok
        with rasterio.open(r) as s:
            crs=s.crs;w=from_bounds(*transform_bounds('EPSG:4326',crs,*U),transform=s.transform).round_offsets().round_lengths()
            R=s.read(1,window=w).astype('float32');wt=s.window_transform(w)
        with rasterio.open(n) as s: N=s.read(1,window=w).astype('float32')
        with rasterio.open(q) as s: Q=s.read(1,window=w)
        bad=((Q>>1)&1)|((Q>>3)&1)|((Q>>4)&1)|(R==0)|(N==0)
        R=R*2.75e-5-0.2;N=N*2.75e-5-0.2
        if it.properties['platform'] in ('landsat-5','landsat-7'): R=0.0061+0.9047*R; N=0.0412+0.8462*N  # Roy et al. 2016 ETM+ to OLI

        nd=(N-R)/(N+R);nd[bad.astype(bool)]=np.nan
        for name,(lat,lon) in L.items():
            ww=from_bounds(*transform_bounds('EPSG:4326',crs,lon-0.0048,lat-0.0045,lon+0.0048,lat+0.0045),transform=wt).round_offsets().round_lengths()
            sub=nd[ww.row_off:ww.row_off+ww.height,ww.col_off:ww.col_off+ww.width]
            out[name]=None if np.mean(np.isfinite(sub))<0.5 else sub[np.isfinite(sub)].tolist()
        return out
    except Exception as e: return {'err':str(e)[:80]}
items=[]
for yr in range(2000,2027):
    end=f"{yr}-12-31" if yr<2026 else "2026-11-30"
    its=[i for i in c.search(collections=["landsat-c2-l2"],bbox=U,datetime=f"{yr}-10-01/{end}",query={"eo:cloud_cover":{"lt":40}}).items() if i.properties['platform'] in('landsat-5','landsat-7','landsat-8','landsat-9')]
    items+=its
print('scenes',len(items),flush=True)
with cf.ThreadPoolExecutor(8) as ex: res=[r for r in ex.map(scene,items) if 'err' not in r]
# per scene per box: non-green share at several NDVI thresholds (for calibration), and median NDVI
rows=[]
for r in res:
    for n in L:
        v=r.get(n)
        if v is None: continue
        v=np.array(v);rows.append(dict(date=r['date'],platform=r['platform'],box=n,med=float(np.median(v)),**{f't{t}':float(np.mean(v<t)) for t in (0.3,0.35,0.4,0.45,0.5,0.55)}))
json.dump(rows,open('flood/landsat_hist_h.json','w'))
print('usable rows',len(rows),'errors',len(items)-len(res))
