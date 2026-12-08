import numpy as np, json, math, io, urllib.request, concurrent.futures as cf
from PIL import Image, ImageDraw
from rasterio.transform import from_bounds as fb, xy
from rasterio.warp import transform as wtr, transform_bounds
from rasterio.windows import from_bounds
S='/home/claude/sv/'
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
a=[np.load(S+f's2_{y}.npz') for y in (2024,2025,2026)]
b=a[0]['bounds'];shape=a[0]['ndvi'].shape;tr=fb(*b,shape[1],shape[0]);crs='EPSG:32645'
late=np.nanmean([x['ndvi'] for x in a],0);water=np.nanmean([x['mndwi'] for x in a],0)>0
inbox=np.zeros(shape,bool)
for n,(lat,lon) in L.items():
    w=from_bounds(*transform_bounds('EPSG:4326',crs,lon-0.0048,lat-0.0045,lon+0.0048,lat+0.0045),transform=tr).round_offsets().round_lengths()
    inbox[w.row_off:w.row_off+w.height,w.col_off:w.col_off+w.width]=True
cand=inbox&~water&~np.isnan(late)
rng=np.random.default_rng(42);pts=[]
for cls,mask in [(1,cand&(late>0.4)),(0,cand&(late<=0.4))]:
    rr,cc=np.where(mask);idx=rng.choice(len(rr),50,replace=False)
    for i in idx: pts.append((int(rr[i]),int(cc[i]),cls))
rng.shuffle(pts)
strata={'green_px':int((cand&(late>0.4)).sum()),'nongreen_px':int((cand&(late<=0.4)).sum())}
z=19
def tile(x,y):
    u=f"https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/26334/{z}/{y}/{x}"
    return Image.open(io.BytesIO(urllib.request.urlopen(u,timeout=30).read())).convert('RGB')
def chip(p):
    r,c,_=p; X,Y=xy(tr,r,c); lon,lat=wtr(crs,'EPSG:4326',[X],[Y]); lon,lat=lon[0],lat[0]
    n=2**z; fx=(lon+180)/360*n; rl=math.radians(lat); fy=(1-math.log(math.tan(rl)+1/math.cos(rl))/math.pi)/2*n
    mpp=156543.03*math.cos(rl)/n; half=25/mpp  # 50 m chip
    x0,y0=int((fx*256-half)//256),int((fy*256-half)//256); x1,y1=int((fx*256+half)//256),int((fy*256+half)//256)
    cv=Image.new('RGB',((x1-x0+1)*256,(y1-y0+1)*256))
    for tx in range(x0,x1+1):
        for ty in range(y0,y1+1): cv.paste(tile(tx,ty),((tx-x0)*256,(ty-y0)*256))
    cx,cy=fx*256-x0*256,fy*256-y0*256
    im=cv.crop((int(cx-half),int(cy-half),int(cx+half),int(cy+half))).resize((150,150))
    d=ImageDraw.Draw(im);s=5/mpp*150/(2*half);d.rectangle([75-s,75-s,75+s,75+s],outline=(255,0,0),width=2)
    return im
with cf.ThreadPoolExecutor(16) as ex: chips=list(ex.map(chip,pts))
for m in range(2):
    M=Image.new('RGB',(10*154,5*174),'white');d=ImageDraw.Draw(M)
    for k in range(50):
        i=m*50+k;x,y=(k%10)*154,(k//10)*174
        M.paste(chips[i],(x,y+20));d.text((x+4,y+2),str(i),fill='black',font_size=16)
    M.save(f'/home/claude/flood/chips_{m}.jpg',quality=85)
json.dump({'pts':pts,'strata':strata},open('/home/claude/flood/sample.json','w'))
print('ok',strata)
