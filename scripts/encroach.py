import numpy as np, json, rasterio
from rasterio.warp import reproject, Resampling, transform as wtr, transform_bounds
from rasterio.transform import from_bounds as fb
from rasterio.windows import from_bounds
from rasterio.features import rasterize
from shapely.geometry import LineString, mapping
from scipy.ndimage import distance_transform_edt
S='/home/claude/sv/';F='/home/claude/flood/'
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
a=[np.load(S+f's2_{y}.npz') for y in range(2017,2027)]
b=a[0]['bounds'];shape=a[0]['ndvi'].shape;tr=fb(*b,shape[1],shape[0]);crs='EPSG:32645'
early=np.nanmean([x['ndvi'] for x in a[:3]],0);late=np.nanmean([x['ndvi'] for x in a[-3:]],0)
water=np.nanmean([x['mndwi'] for x in a],0)>0
conv=(early>0.4)&((late-early)<-0.15)&~water          # green -> built/bare
green0=(early>0.4)&~water
# HAND onto S2 grid
hand=np.full(shape,np.nan,'float32')
with rasterio.open(F+'hand_2.0.tif') as s: reproject(rasterio.band(s,1),hand,dst_transform=tr,dst_crs=crs,resampling=Resampling.bilinear)
# OSM waterways -> distance
ww=json.load(open(F+'ww.json'))['elements'];lines=[]
kinds={}
for e in ww:
    xs,ys=wtr('EPSG:4326',crs,[p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']])
    lines.append((mapping(LineString(zip(xs,ys))),1));k=e['tags'].get('waterway');kinds[k]=kinds.get(k,0)+1
r=rasterize(lines,out_shape=shape,transform=tr,all_touched=True)
dist=distance_transform_edt(r==0)*10
np.savez_compressed(F+'layers.npz',hand=hand,dist=dist,conv=conv,green0=green0,water=water)
print('waterway kinds',kinds)
low_thr=float(np.nanpercentile(hand[~water],25));print('HAND 25th pct (city sample) =',round(low_thr,2),'m')
rng=np.random.default_rng(0);out={}
for n,(lat,lon) in L.items():
    w=from_bounds(*transform_bounds('EPSG:4326',crs,lon-0.0048,lat-0.0045,lon+0.0048,lat+0.0045),transform=tr).round_offsets().round_lengths()
    sl=(slice(w.row_off,w.row_off+w.height),slice(w.col_off,w.col_off+w.width))
    g,c,h,dd,wa=green0[sl],conv[sl],hand[sl],dist[sl],water[sl]
    land=~wa
    res={'land_px':int(land.sum()),'share_land_within200m_drain':float((dd[land]<=200).mean()),'share_land_low':float((h[land]<=low_thr).mean()),
         'median_hand_m':float(np.nanmedian(h[land])),'green0_share':float(g[land].mean()),'converted_share_of_land':float(c[land].mean())}
    for zname,z in [('drain200',dd<=200),('low',h<=low_thr)]:
        # conversion rate among early-green pixels inside vs outside zone; block bootstrap 10x10 px
        H,Wd=g.shape;bi=(np.arange(H)[:,None]//10)*100+(np.arange(Wd)[None,:]//10);blocks=np.unique(bi)
        def rr(sel):
            m=np.isin(bi,sel)
            gin=g&z&m;gout=g&~z&m
            if gin.sum()<20 or gout.sum()<20: return np.nan
            return (c&gin).sum()/gin.sum()/((c&gout).sum()/gout.sum()+1e-9)
        pt=rr(blocks);boots=[rr(rng.choice(blocks,len(blocks))) for _ in range(500)]
        gin=g&z;gout=g&~z
        res[zname]={'rate_in':float((c&gin).sum()/max(gin.sum(),1)),'rate_out':float((c&gout).sum()/max(gout.sum(),1)),
                    'ratio':float(pt),'ci95':[float(np.nanpercentile(boots,2.5)),float(np.nanpercentile(boots,97.5))],'green_px_in':int(gin.sum())}
    out[n]=res
    print(n,{k:(round(v,3) if isinstance(v,float) else v) for k,v in res.items() if not isinstance(v,dict)})
    for zname in ['drain200','low']: print('   ',zname,{k:(round(v,3) if isinstance(v,float) else [round(x,2) for x in v] if isinstance(v,list) else v) for k,v in res[zname].items()})
json.dump({'low_thr':low_thr,'res':out},open(F+'encroach.json','w'),indent=1)
