import numpy as _n
if not hasattr(_n,"in1d"): _n.in1d=_n.isin
import numpy as np,rasterio,json
from pysheds.grid import Grid
from rasterio.warp import transform as wtr
from scipy.spatial import cKDTree
F='/home/claude/flood/'
g=Grid.from_raster(F+'dem_min.tif');d=g.read_raster(F+'dem_min.tif')
f=g.resolve_flats(g.fill_depressions(g.fill_pits(d)));fd=g.flowdir(f);acc=np.array(g.accumulation(fd))
fdA=np.array(fd);F_=np.array(f);D=np.array(d);accR=g.accumulation(fd)
with rasterio.open(F+'dem_min.tif') as s: T=s.transform
dirmap={64:(-1,0),128:(-1,1),1:(0,1),2:(1,1),4:(1,0),8:(1,-1),16:(0,-1),32:(-1,-1)}
L={'Satya Vihar':(20.3121,85.8678),'Old Town':(20.2383,85.8317),'Saheed Nagar':(20.2895,85.8485),'Nayapalli':(20.2832,85.8187),'Sailashree Vihar':(20.3325,85.8090),'Patia':(20.3604,85.8248)}
# OSM mapped water features
ww=json.load(open(F+'ww.json'))['elements']
pts=[];kind=[]
for e in ww:
    k=e['tags'].get('waterway');n=e['tags'].get('name','')
    for p in e['geometry']: pts.append((p['lon'],p['lat']));kind.append((k,n))
X,Y=wtr('EPSG:4326','EPSG:32645',[p[0] for p in pts],[p[1] for p in pts]);tree=cKDTree(np.c_[X,Y])
out={}
for thr in (0.25,0.5,2.0):
    chR=accR>thr*1e6/900;ch=np.array(chR)
    hand=np.array(g.compute_hand(fd,f,chR),dtype=float)
    for n,(la,lo) in L.items():
        xs,ys=wtr('EPSG:4326','EPSG:32645',[lo-.0048,lo+.0048],[la-.0045,la+.0045])
        c0,r0=~T*(xs[0],ys[1]);c1,r1=~T*(xs[1],ys[0]);c0,c1,r0,r1=int(c0),int(c1),int(r0),int(r1)
        h=hand[r0:r1,c0:c1];h=h[np.isfinite(h)&(h>=0)]
        rec=out.setdefault(n,{});rec[f'hand_med_{thr}km2']=round(float(np.median(h)),1)
        if thr==2.0:
            # trace flow from box centre and a grid of cells to first channel
            tg=[];dist=[]
            for rr in range(r0,r1,6):
                for cc in range(c0,c1,6):
                    r,c,k=rr,cc,0
                    while not ch[r,c] and k<3000:
                        v=fdA[r,c]
                        if v not in dirmap: break
                        dr,dc=dirmap[v];r+=dr;c+=dc;k+=1
                    if ch[r,c]: tg.append(acc[r,c]*900/1e6);dist.append(k*30)
            tg=np.array(tg);rec['drains_to_channel_upstream_km2_median']=round(float(np.median(tg)),1)
            rec['share_draining_to_>500km2_channel']=round(float((tg>500).mean()),2)
            rec['flowpath_to_channel_m_median']=int(np.median(dist))
            # independent check: elevation above nearest mapped OSM water feature
            cxs,cys=np.meshgrid(np.arange(c0,c1),np.arange(r0,r1));wx,wy=T*(cxs+.5,cys+.5)
            dd,ii=tree.query(np.c_[wx.ravel(),wy.ravel()])
            wc=((np.array(X)[ii]-T.c)/T.a).astype(int);wr=((np.array(Y)[ii]-T.f)/T.e).astype(int)
            ok=(wr>=0)&(wr<D.shape[0])&(wc>=0)&(wc<D.shape[1])
            diff=D[r0:r1,c0:c1].ravel()[ok]-D[wr[ok],wc[ok]]
            rec['height_above_nearest_mapped_waterway_m_median']=round(float(np.median(diff)),1)
            rec['nearest_mapped_waterway_dist_m_median']=int(np.median(dd))
            ks=[kind[i] for i in ii];from collections import Counter
            rec['nearest_mapped_waterway_types']=Counter(k[0]+(':'+k[1] if k[1] else '') for k in ks).most_common(3)
            rec['ground_elev_m_median']=round(float(np.median(D[r0:r1,c0:c1])),1)
print(json.dumps(out,indent=1))
json.dump(out,open('/home/claude/flood/hand_check.json','w'),indent=1)
