import numpy as _n
if not hasattr(_n,"in1d"): _n.in1d=_n.isin
import numpy as np, rasterio, json
from rasterio.warp import reproject, Resampling, calculate_default_transform, transform_bounds
from rasterio.windows import from_bounds
from pysheds.grid import Grid
import os
os.environ['GDAL_CURL_CA_BUNDLE']=os.environ['CURL_CA_BUNDLE']='/root/.ccr/ca-bundle.crt'
url="/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N20_00_E085_00_DEM/Copernicus_DSM_COG_10_N20_00_E085_00_DEM.tif"
W,S,E,N=85.68,20.13,86.02,20.47
with rasterio.open(url) as s:
    win=from_bounds(W,S,E,N,s.transform); dem=s.read(1,window=win).astype('float32'); tr=s.window_transform(win); crs=s.crs
dst='EPSG:32645'
t2,w2,h2=calculate_default_transform(crs,dst,dem.shape[1],dem.shape[0],*transform_bounds(crs,crs,W,S,E,N),resolution=30)
out=np.zeros((h2,w2),'float32')
reproject(dem,out,src_transform=tr,src_crs=crs,dst_transform=t2,dst_crs=dst,resampling=Resampling.bilinear)
prof=dict(driver='GTiff',height=h2,width=w2,count=1,dtype='float32',crs=dst,transform=t2,nodata=-9999)
with rasterio.open('/home/claude/flood/dem_utm.tif','w',**prof) as d: d.write(out,1)
g=Grid.from_raster('/home/claude/flood/dem_utm.tif'); d=g.read_raster('/home/claude/flood/dem_utm.tif')
f=g.fill_depressions(g.fill_pits(d)); f=g.resolve_flats(f)
fd=g.flowdir(f); acc=g.accumulation(fd)
res={}
for thr_km2 in [0.5,2.0]:
    thr=thr_km2*1e6/900
    hand=g.compute_hand(fd,f,acc>thr)
    h=np.array(hand,dtype='float32')
    with rasterio.open(f'/home/claude/flood/hand_{thr_km2}.tif','w',**prof) as o: o.write(h,1)
    res[thr_km2]=np.nanpercentile(h[h>=0],[10,25,50,75,90]).round(2).tolist()
np.save('/home/claude/flood/acc.npy',np.array(acc))
print('dem range',float(out[out>-100].min()),float(out.max()),'HAND pct',res)
