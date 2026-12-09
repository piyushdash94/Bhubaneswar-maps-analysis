import numpy as _n
if not hasattr(_n,"in1d"): _n.in1d=_n.isin
import json,glob,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import xml.etree.ElementTree as ET
from rasterio.warp import transform as wtr
from rasterio.windows import from_bounds
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import LineString
from pysheds.grid import Grid
plt.rcParams.update({'font.size':11.5,'axes.titleweight':'bold','axes.titlesize':12})
crs='EPSG:32645';HOME='#d9622b';TEAL='#00a693'
hx,hy=wtr('EPSG:4326',crs,[85.8677767],[20.3121412]);hx,hy=hx[0],hy[0]
def rel(lons,lats): x,y=wtr('EPSG:4326',crs,list(lons),list(lats));return np.array(x)-hx,np.array(y)-hy
# ---------- OSM
nodes={};ways={}
for f in sorted(glob.glob('osmhome/t*.xml')):
    t=ET.parse(f).getroot()
    for n in t.iter('node'): nodes[n.get('id')]=(float(n.get('lon')),float(n.get('lat')))
    for w in t.iter('way'):
        tg={x.get('k'):x.get('v') for x in w.findall('tag')}
        if 'highway' in tg or 'waterway' in tg: ways[w.get('id')]=(tg,[nd.get('ref') for nd in w.findall('nd')])
roads=[];water=[]
for wid,(tg,refs) in ways.items():
    pts=[nodes[r] for r in refs if r in nodes]
    if len(pts)<2: continue
    x,y=rel([p[0] for p in pts],[p[1] for p in pts])
    if 'highway' in tg: roads.append((wid,tg,x,y))
    else: water.append((wid,tg,x,y))
LIM=((-2600,2600),(-2400,2400))
import geopandas as _gpd,matplotlib.patheffects as PE
# lanes found only in Overture 2026-11 (mostly TomTom), not in the OSM extract above
newl=[]
for _g in _gpd.read_file('/home/claude/streets2/new_lanes_home.geojson').geometry:
    for _p in getattr(_g,'geoms',[_g]):
        _xs,_ys=zip(*_p.coords);_x,_y=rel(_xs,_ys);newl.append((_x,_y))
from shapely.geometry import LineString as _LS,box as _box
newbox=sum(_LS(list(zip(x,y))).intersection(_box(-500,-500,500,500)).length for x,y in newl)/1000
def draw_new(ax,z=2.7):
    for x,y in newl: ax.plot(x,y,color='#a6ff4d',lw=1.8,zorder=z,solid_capstyle='round',path_effects=[PE.withStroke(linewidth=3.4,foreground='#1d3b0a')])
WAT={wid:(tg,x,y) for wid,tg,x,y in water}
def flow_arrows(ax,x,y,ts,col,ms=15,z=6.6):
    L=np.concatenate([[0],np.cumsum(np.hypot(np.diff(x),np.diff(y)))])
    for t in ts:
        d=t*L[-1];i=min(np.searchsorted(L,d),len(x)-1);i=max(i,1)
        x1,y1,x0,y0=x[i],y[i],x[i-1],y[i-1]
        if not(LIM[0][0]+100<x1<LIM[0][1]-100 and LIM[1][0]+100<y1<LIM[1][1]-100): continue
        ax.annotate('',xy=(x1,y1),xytext=(x1-(x1-x0)*0.01-(x1-x0)/max(np.hypot(x1-x0,y1-y0),1e-6),y1-(y1-y0)/max(np.hypot(x1-x0,y1-y0),1e-6)),arrowprops=dict(arrowstyle='-|>',color=col,lw=0,mutation_scale=ms,path_effects=[PE.withStroke(linewidth=2.5,foreground='white')]),zorder=z)
inside=lambda x,y:(x>LIM[0][0])&(x<LIM[0][1])&(y>LIM[1][0])&(y<LIM[1][1])
cls={'trunk':('#c0392b',4.2,'National highway (NH16)'),'trunk_link':('#c0392b',1.6,None),'primary':('#e67e22',2.8,'Main road'),'primary_link':('#e67e22',1.4,None),'secondary':('#f1c40f',2.2,'Secondary road'),'tertiary':('#8e8e8e',1.6,'Collector road'),'unclassified':('#b0b0b0',1.0,'Local lane'),'residential':('#b0b0b0',1.0,'Local lane'),'living_street':('#b0b0b0',1.0,None),'service':('#d0d0d0',0.6,None)}
# road metrics
def seglen(x,y): return float(np.sum(np.hypot(np.diff(x),np.diff(y))))

import matplotlib.patheffects as _pe
def street_names(ax,fs=9.6,maxn=11,col='#333',avoid=(),gap=700):
    avoid=list(avoid)+[(1200,2600,950,1550)]
    best={}
    for wid,tg,x,y in roads:
        n=tg.get('name');h=tg.get('highway')
        if not n or h in('service','footway','path','track'): continue
        m=inside(x,y)&(np.abs(x)<LIM[0][1]-250)&(np.abs(y)<LIM[1][1]-250)
        if m.sum()<2: continue
        xs,ys=x[m],y[m];L=seglen(xs,ys)
        if L<300 or len(n)>24 or n.startswith('Road ') or any(k in n for k in ('Bridge','Flyover','Lane ','Bypass')): continue
        rank={'trunk':5,'primary':4,'secondary':3,'tertiary':2}.get(h,1)
        k=(rank,L)
        if n not in best or k>best[n][0]: best[n]=(k,xs,ys)
    taken=[]
    for n,(k,xs,ys) in sorted(best.items(),key=lambda kv:kv[1][0],reverse=True)[:maxn]:
        i=len(xs)//2;i0=max(0,i-1);i1=min(len(xs)-1,i+1)
        ang=np.degrees(np.arctan2(ys[i1]-ys[i0],xs[i1]-xs[i0]))
        if ang>90: ang-=180
        if ang<-90: ang+=180
        if any(np.hypot(xs[i]-a,ys[i]-b)<gap for a,b in taken): continue
        if any(r[0]<xs[i]<r[1] and r[2]<ys[i]<r[3] for r in avoid): continue
        if np.hypot(xs[i],ys[i])<700: continue
        taken.append((xs[i],ys[i]))
        ax.text(xs[i],ys[i],n,fontsize=fs if k[0]>1 else fs-.8,rotation=ang,rotation_mode='anchor',ha='center',va='center',color=col,style='italic' if k[0]==1 else 'normal',weight='bold' if k[0]>=3 else 'normal',zorder=11,path_effects=[_pe.withStroke(linewidth=2.6,foreground='white')])
PL={'Palasuni':(85.8637,20.3010),'Rasulgarh':(85.8577,20.2955),'VSS Nagar':(85.8475,20.3043),'Mancheswar':(85.8449,20.3223),'Kuakhai River':(85.8878,20.3235),'Gangua':(85.8585,20.3290)}
def place_labels(ax,fs=10.5,skip=()):
    for n,(lo,la) in PL.items():
        if n in skip: continue
        x,y=rel([lo],[la])
        if not(LIM[0][0]<x[0]<LIM[0][1] and LIM[1][0]<y[0]<LIM[1][1]): continue
        blue=n in('Kuakhai River','Gangua')
        ax.text(x[0],y[0],n.upper() if not blue else n,fontsize=fs,color='#0b4f8a' if blue else '#4a3b2a',weight='bold',style='italic' if blue else 'normal',ha='center',zorder=11.5,path_effects=[_pe.withStroke(linewidth=3.2,foreground='white')])
box=lambda x,y:(np.abs(x)<500)&(np.abs(y)<500)
lens={};lanes_nh={};bridge_len=0;nh_len=0
for wid,tg,x,y in roads:
    h=tg.get('highway')
    m=box(x,y)
    if m.sum()>=2: lens[h]=lens.get(h,0)+seglen(x[m],y[m])
    if tg.get('ref','').startswith('NH16') or h=='trunk':
        mm=inside(x,y)
        if mm.sum()>=2:
            L=seglen(x[mm],y[mm]);nh_len+=L;lanes_nh[tg.get('lanes','untagged')]=lanes_nh.get(tg.get('lanes','untagged'),0)+L
            if tg.get('bridge')=='yes': bridge_len+=L
tot=sum(lens.values());narrow=sum(v for k,v in lens.items() if k in('residential','unclassified','service','living_street','track'))
print('Satya Vihar box road km',round(tot/1000,2),'local lanes share',round(narrow/tot,2),{k:round(v) for k,v in lens.items()})
print('NH16 in map window (m) by lanes tag',{k:round(v) for k,v in lanes_nh.items()},'bridge length',round(bridge_len))
# ---------- terrain / flow
with rasterio.open('flood/hand_min.tif') as s:
    win=from_bounds(hx-3000,hy-2800,hx+3000,hy+2800,s.transform).round_offsets().round_lengths()
    H=s.read(1,window=win);tr=s.window_transform(win)
ext=[tr.c-hx,tr.c+tr.a*H.shape[1]-hx,tr.f+tr.e*H.shape[0]-hy,tr.f-hy]
g=Grid.from_raster('flood/dem_min.tif');d=g.read_raster('flood/dem_min.tif')
fl=g.resolve_flats(g.fill_depressions(g.fill_pits(d)));fd=np.array(g.flowdir(fl));acc=np.array(g.accumulation(g.flowdir(fl)),dtype='float32')
with rasterio.open('flood/dem_min.tif') as s: full_tr=s.transform
sl=(slice(win.row_off,win.row_off+win.height),slice(win.col_off,win.col_off+win.width))
fd=fd[sl];acc=acc[sl];upkm2=acc*900/1e6
dirs={64:(0,1),128:(1,1),1:(1,0),2:(1,-1),4:(0,-1),8:(-1,-1),16:(-1,0),32:(-1,1)}
def cell_xy(r,c): return tr.c+tr.a*(c+.5)-hx, tr.f+tr.e*(r+.5)-hy
def up_at(lon,lat):
    x,y=rel([lon],[lat]);c=int((x[0]+hx-tr.c)/tr.a);r=int((y[0]+hy-tr.f)/tr.e)
    w=upkm2[r-2:r+3,c-2:c+3];return float(w.max())
pts={'Canal beside Satya Vihar':(85.8628,20.3122),'Canal at Palasuni bridge':(85.8637,20.3010)}
ups={k:up_at(*v) for k,v in pts.items()};print('upstream area km2',{k:round(v,1) for k,v in ups.items()})
# ---------- FIGURE 1: roads
fig,ax=plt.subplots(figsize=(7.6,7.4),dpi=110)
ax.imshow(np.clip(H,0,10),cmap='Blues_r',vmin=0,vmax=10,extent=ext,alpha=.28)
for wid,tg,x,y in sorted(roads,key=lambda r:list(cls).index(r[1].get('highway')) if r[1].get('highway') in cls else -1,reverse=True):
    h=tg.get('highway')
    if h not in cls: continue
    c,w,_=cls[h];ax.plot(x,y,color=c,lw=w,solid_capstyle='round',zorder=3 if h.startswith('trunk') else 2)
for wid,tg,x,y in water:
    ax.plot(x,y,color='#2b8cbe',lw=1.4 if tg.get('waterway') in('canal','drain') else 1.0,zorder=2.5,alpha=.9)
draw_new(ax)
# widening stretch: NH16 within 350 m of the canal crossing
bx,by=rel([85.8637],[20.3010])
for wid,tg,x,y in roads:
    if tg.get('highway')=='trunk':
        m=np.hypot(x-bx[0],y-by[0])<350
        if m.sum()>=2: ax.plot(x[m],y[m],color=TEAL,lw=9,alpha=.55,zorder=2.8,solid_capstyle='round')
ax.add_patch(plt.Rectangle((-500,-500),1000,1000,fill=False,ec=HOME,lw=2.4,zorder=5))
sx,sy=rel([85.8579,85.8637],[20.2954,20.3010]);ax.plot(sx,sy,color='#7d3cff',lw=3,ls=(0,(4,2)),zorder=6)
ax.scatter(0,0,marker='*',s=230,c='#ffcc00',edgecolor='black',zorder=9)
ax.annotate('Palasuni bridge\n4 → 6 lanes, target Jan 2027',xy=(bx[0],by[0]),xytext=(450,-2330),fontsize=8.6,weight='semibold',arrowprops=dict(arrowstyle='->',lw=1.1),path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
ax.annotate('Skywalk + 3 foot\noverbridges (Jul 2026)',xy=(sx.mean(),sy.mean()),xytext=(-1250,-2330),fontsize=8.6,weight='semibold',arrowprops=dict(arrowstyle='->',lw=1.1),path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
ax.text(-2450,640,f'Satya Vihar box: {tot/1000:.1f} km of road,\n{narrow/tot*100:.0f}% of it local lanes;\n+{newbox:.1f} km new lanes (Overture 2026)',fontsize=9.2,color=HOME,weight='bold',path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
ax.text(LIM[0][1]-80,LIM[1][1]-120,'Capital Region Ring Road (2028–29):\nbypasses the city, outside this map',ha='right',va='top',fontsize=8.6,weight='semibold',path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
street_names(ax,avoid=[(-2600,-200,550,1150),(150,2600,1700,2400),(-1400,2600,-2400,-1900)]);place_labels(ax);ax.set_xlim(*LIM[0]);ax.set_ylim(*LIM[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
ax.plot([LIM[0][0]+150,LIM[0][0]+1150],[LIM[1][0]+150]*2,color='black',lw=3);ax.text(LIM[0][0]+650,LIM[1][0]+210,'1 km',ha='center',fontsize=10.5)
ax.legend(handles=[Line2D([],[],color='#c0392b',lw=4,label='NH16'),Line2D([],[],color='#e67e22',lw=2.8,label='Main road'),Line2D([],[],color='#f1c40f',lw=2.2,label='Secondary road'),Line2D([],[],color='#8e8e8e',lw=1.6,label='Collector road'),Line2D([],[],color='#b0b0b0',lw=1,label='Local lane'),Line2D([],[],color=TEAL,lw=8,alpha=.55,label='Stretch being widened'),Line2D([],[],color='#7d3cff',lw=3,ls='--',label='Skywalk'),Line2D([],[],color='#2b8cbe',lw=1.4,label='Canals and drains'),Line2D([],[],color='#a6ff4d',lw=2.4,path_effects=[PE.withStroke(linewidth=4,foreground='#1d3b0a')],label='New lanes (Overture 2026)')],loc='upper center',bbox_to_anchor=(0.5,-0.01),ncol=4,fontsize=10,frameon=False)
ax.set_title('Roads today and the road projects within 3 km')
fig.savefig('figs2/detail_roads.png',dpi=110,bbox_inches='tight');plt.close()
# ---------- FIGURE 2: drains + flow
fig=plt.figure(figsize=(8.4,9.2),dpi=110);ax=fig.add_axes([0.01,0.165,0.98,0.80]);cax=fig.add_axes([0.22,0.135,0.56,0.016])
im=ax.imshow(np.clip(H,0,10),cmap='YlGnBu_r',vmin=0,vmax=10,extent=ext,alpha=.8)
for wid,tg,x,y in roads:
    if tg.get('highway') in('trunk','primary','secondary'): ax.plot(x,y,color='#444',lw=1.2,alpha=.5,zorder=2)
ch=upkm2>=2
lw_of=lambda a: 0.8+1.6*np.log10(a)
rr,cc=np.where(ch)
for r,c in zip(rr,cc):
    dx,dy=dirs.get(int(fd[r,c]),(0,0))
    if dx==0 and dy==0: continue
    x0,y0=cell_xy(r,c);x1,y1=x0+dx*30,y0+dy*30
    ax.plot([x0,x1],[y0,y1],color='#08306b',lw=lw_of(upkm2[r,c]),alpha=.65,zorder=3,solid_capstyle='round')
qs=[]
for r,c in zip(rr,cc):
    if (r+c)%7 or upkm2[r,c]<3: continue
    dx,dy=dirs.get(int(fd[r,c]),(0,0));x0,y0=cell_xy(r,c)
    if dx==dy==0 or not(LIM[0][0]<x0<LIM[0][1] and LIM[1][0]<y0<LIM[1][1]): continue
    qs.append((x0,y0,dx,dy))
pass  # modelled flow arrows dropped for clarity; mapped channel arrows drawn below
# trace route from canal beside Satya Vihar
x0,y0=rel([85.8628],[20.3122]);c0=int((x0[0]+hx-tr.c)/tr.a);r0=int((y0[0]+hy-tr.f)/tr.e)
w=upkm2[r0-3:r0+4,c0-3:c0+4];i,j=np.unravel_index(np.argmax(w),w.shape);r,c=r0-3+i,c0-3+j
route=[cell_xy(r,c)]
for _ in range(400):
    dx,dy=dirs.get(int(fd[r,c]),(0,0))
    if dx==dy==0: break
    r,c=r-dy,c+dx
    if not(0<=r<fd.shape[0] and 0<=c<fd.shape[1]): break
    route.append(cell_xy(r,c))
route=np.array(route);ax.plot(route[:,0],route[:,1],color='#ffd400',lw=3.2,zorder=5.5,path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=5,foreground='black')])
GANG=['744278062','594234968','1535665094','1535665095','746487532','1535665097','1535665096']
for wid,(tg,x,y) in WAT.items():
    if wid in('77349732','1446837869','77349958'): continue   # sparse river lines; the Kuakhai is shown by its own arrow below
    big=wid in GANG
    col='#0b57d0' if big else '#ff4fa3';lw=3.0 if big else 1.6
    ax.plot(x,y,color=col,lw=lw,zorder=5.2,solid_capstyle='round',path_effects=[PE.withStroke(linewidth=lw+2.4,foreground='white')])
g=WAT['744278062'];flow_arrows(ax,g[1],g[2],(.62,.72,.84,.93),'#0b57d0')
wb=[WAT[k] for k in ('1535665094','1535665095','746487532','1535665097','1535665096')]
wx=np.concatenate([w[1] for w in wb]);wy=np.concatenate([w[2] for w in wb]);flow_arrows(ax,wx,wy,(.35,.7,.9),'#0b57d0')
g2=WAT['594234968'];flow_arrows(ax,g2[1],g2[2],(.03,.08,.13),'#0b57d0')
for kk,ts in (('636960139',(.75,.88,.97)),('364407207',(.15,.4))):
    if kk in WAT: c=WAT[kk];flow_arrows(ax,c[1],c[2],ts,'#ff4fa3',ms=12)
c=WAT['636960139'];i=np.argmin(np.abs(c[2]-1400));ax.text(c[1][i]-120,c[2][i],'Side canal',fontsize=8.6,weight='bold',color='#c2185b',ha='right',path_effects=[PE.withStroke(linewidth=3,foreground='white')],zorder=10)
ax.annotate('',xy=(1680,-1250),xytext=(900,350),arrowprops=dict(arrowstyle='-|>',color='#0b57d0',lw=3.2,mutation_scale=24,path_effects=[PE.withStroke(linewidth=6,foreground='white')]),zorder=7)
ax.text(1080,-620,'Kuakhai flows\nsouth-east',fontsize=9.5,weight='bold',color='#0b3d91',rotation=-58,ha='center',va='center',path_effects=[PE.withStroke(linewidth=3,foreground='white')],zorder=10)
ax.annotate('Gangua under NH16,\non to the Daya',xy=(6,-812),xytext=(-520,-2050),fontsize=8.6,weight='semibold',color='#0b3d91',arrowprops=dict(arrowstyle='->',lw=1.1,color='#0b3d91'),path_effects=[PE.withStroke(linewidth=3,foreground='white')],zorder=10)
jx,jy=g[1][-1],g[2][-1];ax.scatter([jx],[jy],s=70,c='white',edgecolors='#0b57d0',linewidths=2.4,zorder=7)
ax.annotate('West branch joins\nthe Gangua here',xy=(jx,jy),xytext=(jx-1250,jy-330),fontsize=8.6,weight='semibold',color='#0b3d91',arrowprops=dict(arrowstyle='-',lw=1,color='#0b3d91'),path_effects=[PE.withStroke(linewidth=3,foreground='white')],zorder=10)
ec=json.load(open('/home/claude/sv/swipe/east_canal_lonlat.json'));ecx,ecy=rel([p[0] for p in ec],[p[1] for p in ec])
ax.plot(ecx,ecy,color='#062a4a',lw=5,alpha=.6,zorder=6.2);ax.plot(ecx,ecy,color='#7fe0ff',lw=2.6,ls=(0,(4,2.5)),zorder=6.3)
ax.annotate('East canal',xy=(ecx[3],ecy[3]),xytext=(ecx[3]-640,ecy[3]+280),fontsize=8.6,weight='semibold',color='#0b4f8a',arrowprops=dict(arrowstyle='->',lw=1.1,color='#0b4f8a'),path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
ax.add_patch(plt.Rectangle((-500,-500),1000,1000,fill=False,ec=HOME,lw=2.4,zorder=6))
ax.scatter(0,0,marker='*',s=230,c='#ffcc00',edgecolor='black',zorder=9)
x,y=rel([85.8628],[20.3122]);ax.scatter(x,y,s=45,c='white',edgecolor='black',zorder=8)
ax.annotate(f"Gangua beside Satya Vihar:\n{ups['Canal beside Satya Vihar']:.0f} km² of the city drains past here",xy=(x[0],y[0]),xytext=(x[0]-2100,y[0]+600),fontsize=8.6,weight='semibold',arrowprops=dict(arrowstyle='->',lw=1.1),path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
ax.annotate('Elevation model: very flat,\n~0.4 m fall per km',xy=(route[min(60,len(route)-1),0],route[min(60,len(route)-1),1]),xytext=(350,-2250),fontsize=8.6,weight='semibold',arrowprops=dict(arrowstyle='->',lw=1.1),path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
x,y=rel([85.8637],[20.3010]);ax.scatter(x,y,s=60,marker='s',c='#00a693',edgecolor='black',zorder=8)
ax.annotate('NH16 Palasuni bridge\nover the side canal',xy=(x[0],y[0]),xytext=(-2480,-1520),fontsize=8.6,weight='semibold',arrowprops=dict(arrowstyle='->',lw=1.1),path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
street_names(ax,fs=8.8,maxn=7,gap=1100,avoid=[(-2600,-600,-1600,-1100),(300,2000,-2400,-1900)]);place_labels(ax,fs=9.5,skip=('Palasuni','Kuakhai River'));ax.set_xlim(*LIM[0]);ax.set_ylim(*LIM[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
ax.plot([LIM[0][0]+150,LIM[0][0]+1150],[LIM[1][0]+150]*2,color='black',lw=3);ax.text(LIM[0][0]+650,LIM[1][0]+210,'1 km',ha='center',fontsize=10.5)
cb=fig.colorbar(im,cax=cax,orientation='horizontal');cb.set_label('Height above nearest drain (m)',fontsize=10.5);cb.ax.tick_params(labelsize=10)
ax.legend(handles=[Line2D([],[],color='#0b57d0',lw=3,label='Gangua, arrows = flow (OSM)'),Line2D([],[],color='#ff4fa3',lw=1.6,label='Other mapped canals and drains'),Line2D([],[],color='#08306b',lw=2.5,label='Flow paths (width = upstream area)'),Line2D([],[],color='#ffd400',lw=3.2,label='Route of water leaving the Gangua here'),Line2D([],[],color='#7fe0ff',lw=2.6,ls=(0,(4,2.5)),label='East canal (traced from images)')],loc='lower center',bbox_to_anchor=(0.5,0.0),bbox_transform=fig.transFigure,ncol=2,fontsize=8.8,frameon=False,columnspacing=1.2,handlelength=1.6,borderaxespad=0.2)
ax.set_title('Drains and which way water runs')
fig.savefig('figs2/detail_drains.png',dpi=200,bbox_inches='tight',pad_inches=0.04);plt.close()
# ---------- FIGURE 3: water-level scenarios
fig,ax=plt.subplots(figsize=(7.6,7.0),dpi=110)
bands=np.full(H.shape,np.nan);Hc=np.where(np.isfinite(H)&(H>=0),H,np.nan)
for i,(a,b) in enumerate([(0,1),(1,1.5),(1.5,2),(2,3)]): bands[(Hc>=a)&(Hc<b)]=i
from matplotlib.colors import ListedColormap
cm=ListedColormap(['#08306b','#2171b5','#6baed6','#c6dbef'])
ax.imshow(np.full(H.shape,1),cmap=ListedColormap(['#f4f1ea']),extent=ext)
ax.imshow(np.ma.masked_invalid(bands),cmap=cm,vmin=-.5,vmax=3.5,extent=ext,interpolation='nearest',alpha=.9)
for wid,tg,x,y in roads:
    h=tg.get('highway')
    if h in cls: ax.plot(x,y,color='#555',lw=max(.4,cls[h][1]*.45),alpha=.55,zorder=3)
for wid,tg,x,y in water: ax.plot(x,y,color='#ff4fa3',lw=1.3,zorder=4)
draw_new(ax,z=3.5)
ax.add_patch(plt.Rectangle((-500,-500),1000,1000,fill=False,ec=HOME,lw=2.6,zorder=6))
ax.scatter(0,0,marker='*',s=230,c='#ffcc00',edgecolor='black',zorder=9)
st=json.load(open('flood/model_terrain.json'))['stage']['Satya Vihar (home)']
ax.text(520,480,f"Inside the box:\nwithin 1 m: {st['1']*100:.0f}%\nwithin 1.5 m: {st['1.5']*100:.0f}%\nwithin 2 m: {st['2']*100:.0f}%\nwithin 3 m: {st['3']*100:.0f}%",fontsize=8.6,weight='semibold',va='top',path_effects=[__import__('matplotlib.patheffects',fromlist=['x']).withStroke(linewidth=3,foreground='white')],zorder=10)
street_names(ax,maxn=7,gap=1100,avoid=[(500,1800,-300,900)]);place_labels(ax);ax.set_xlim(*LIM[0]);ax.set_ylim(*LIM[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
ax.plot([LIM[0][0]+150,LIM[0][0]+1150],[LIM[1][0]+150]*2,color='black',lw=3);ax.text(LIM[0][0]+650,LIM[1][0]+210,'1 km',ha='center',fontsize=10.5)
ax.legend(handles=[Patch(color='#08306b',label='0–1 m above drain'),Patch(color='#2171b5',label='1–1.5 m'),Patch(color='#6baed6',label='1.5–2 m'),Patch(color='#c6dbef',label='2–3 m'),Patch(color='#f4f1ea',label='over 3 m'),Line2D([],[],color='#a6ff4d',lw=2.4,path_effects=[PE.withStroke(linewidth=4,foreground='#1d3b0a')],label='New lanes (Overture 2026)')],loc='upper center',bbox_to_anchor=(0.5,-0.01),ncol=3,fontsize=10.5,frameon=False)
ax.set_title('What a higher or lower drain peak would reach')
fig.savefig('figs2/detail_stage.png',dpi=110,bbox_inches='tight');plt.close()
json.dump(dict(box_road_km=tot/1000,local_share=narrow/tot,nh_lanes=lanes_nh,bridge_len=bridge_len,upstream=ups),open('flood/detail_metrics.json','w'),indent=1)
print('ok')
