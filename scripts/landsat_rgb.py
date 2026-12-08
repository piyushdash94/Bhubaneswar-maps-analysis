"""True-colour Landsat chips of Satya Vihar for years before high-resolution imagery (1988-2009)."""
import os,json,numpy as np,rasterio,urllib.request
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from pystac_client import Client
from PIL import Image,ImageDraw
for k in ['GDAL_CURL_CA_BUNDLE','CURL_CA_BUNDLE']: os.environ[k]='/root/.ccr/ca-bundle.crt'
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
lat0,lon0=20.3121,85.8678;H=0.0135  # ~3 km frame, 1 km box in the middle
B=[lon0-H,lat0-H,lon0+H,lat0+H]
tok=json.load(urllib.request.urlopen("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"))['token']
c=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
out=[]
for yr in [1990,1995,2000,2005,2009]:
    its=list(c.search(collections=["landsat-c2-l2"],bbox=B,datetime=f"{yr-1}-11-01/{yr+1}-03-31",query={"eo:cloud_cover":{"lt":15}}).items())
    its=[i for i in its if i.properties['platform'] in('landsat-5','landsat-7')]
    # prefer Landsat 5 (no stripe gaps after 2003 on Landsat 7), then lowest cloud, then nearest to Jan of yr
    its.sort(key=lambda i:(i.properties['platform']!='landsat-5',i.properties['eo:cloud_cover'],abs((i.datetime.year-yr)*12+i.datetime.month-1)))
    done=False
    for it in its[:6]:
        try:
            arr=[]
            for b in ('red','green','blue'):
                with rasterio.open(it.assets[b].href+'?'+tok) as s:
                    w=from_bounds(*transform_bounds('EPSG:4326',s.crs,*B),transform=s.transform).round_offsets().round_lengths()
                    arr.append(s.read(1,window=w).astype('float32'))
            a=np.stack(arr,-1);
            if (a==0).mean()>0.02: continue
            a=a*2.75e-5-0.2
            lo,hi=np.percentile(a,2),np.percentile(a,98);a=np.clip((a-lo)/(hi-lo),0,1)**0.85
            im=Image.fromarray((a*255).astype('uint8')).resize((560,560),Image.BICUBIC)
            d=ImageDraw.Draw(im);f=0.0048/H;g=0.0045/H
            d.rectangle([280-280*f,280-280*g,280+280*f,280+280*g],outline=(255,255,255),width=3)
            d.ellipse([272,272,288,288],outline=(255,45,45),width=3)
            im.save(f'/home/claude/sv/landsat_rgb/ls_{yr}.jpg',quality=80)
            out.append({'year':yr,'date':it.datetime.date().isoformat(),'platform':it.properties['platform'],'cloud':it.properties['eo:cloud_cover'],'id':it.id})
            print(out[-1],flush=True);done=True;break
        except Exception as e: print('skip',it.id,str(e)[:80])
    if not done: print('none for',yr)
json.dump(out,open('/home/claude/sv/landsat_rgb/scenes.json','w'),indent=1)
