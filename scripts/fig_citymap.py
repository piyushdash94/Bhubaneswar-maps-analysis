import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from rasterio.warp import transform as wtr,transform_bounds
from rasterio.windows import from_bounds
from matplotlib.colors import LightSource,ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch,Rectangle,FancyArrow
from scipy.ndimage import gaussian_filter,uniform_filter
import matplotlib.patheffects as pe
plt.rcParams.update({'font.size':12,'font.family':'DejaVu Sans'})
crs='EPSG:32645';F='flood/'
hx,hy=wtr('EPSG:4326',crs,[85.8677767],[20.3121412]);hx,hy=hx[0],hy[0]
def rel(lo,la):
    x,y=wtr('EPSG:4326',crs,list(np.atleast_1d(lo)),list(np.atleast_1d(la)));return np.array(x)-hx,np.array(y)-hy
def P(lo,la): x,y=rel(lo,la);return x[0],y[0]
W_=lambda c:[pe.withStroke(linewidth=c,foreground='white')]
def lab(lo,la,s,dx=0,dy=0,**k):
    x,y=P(lo,la);k.setdefault('fontsize',11);k.setdefault('zorder',12);sw=k.pop('sw',3.2)
    ax.text(x+dx,y+dy,s,path_effects=W_(sw),**k)
W,S_,E,N=85.756,20.218,85.912,20.378
with rasterio.open(F+'dem_utm.tif') as s:
    win=from_bounds(*transform_bounds('EPSG:4326',crs,W-.01,S_-.01,E+.01,N+.01),transform=s.transform).round_offsets().round_lengths();dem=s.read(1,window=win);tr=s.window_transform(win)
with rasterio.open(F+'hand_min.tif') as s: hand=s.read(1,window=win)
ext=[tr.c-hx,tr.c+tr.a*dem.shape[1]-hx,tr.f+tr.e*dem.shape[0]-hy,tr.f-hy]
hs=LightSource(azdeg=315,altdeg=40).hillshade(gaussian_filter(dem,1.5),vert_exag=6,dx=30,dy=30)
v=np.isfinite(hand)&(hand>=0);mh=uniform_filter(np.where(v,np.clip(hand,0,40),40),5)
low=np.where(mh<2,1.0,np.nan)
fig,ax=plt.subplots(figsize=(10,11.6),dpi=150)
ax.set_facecolor('#f4f1ea')
ax.imshow(hs,cmap='gray',extent=ext,alpha=.18,zorder=0,vmin=.2,vmax=1)
ax.imshow(low,cmap=ListedColormap(['#d3e6f2']),extent=ext,alpha=.8,zorder=1,interpolation='nearest')
# water
for e in json.load(open(F+'ww.json'))['elements']:
    t=e['tags'].get('waterway');g=e['geometry']
    if t not in('river','canal'):continue
    x,y=rel([p['lon'] for p in g],[p['lat'] for p in g])
    ax.plot(x,y,color='#3b82c4',lw=2.6 if t=='river' else 1.1,alpha=.9,zorder=3,solid_capstyle='round')
maj=json.load(open('basemap/major.json'))['elements']
for e in maj:
    if e['tags'].get('natural')=='water':
        g=e['geometry'];x,y=rel([p['lon'] for p in g],[p['lat'] for p in g]);ax.fill(x,y,color='#3b82c4',alpha=.7,zorder=3,lw=0)
# roads
sty={'secondary':(1.0,'#9a948a',4),'primary':(1.7,'#6e6a63',5),'trunk':(3.4,'#d97a2b',6),'motorway':(3.4,'#d97a2b',6)}
for e in sorted(maj,key=lambda e:sty.get(e['tags'].get('highway'),(0,0,0))[2]):
    h=e['tags'].get('highway')
    if h in sty:
        lw,c,z=sty[h];g=e['geometry'];x,y=rel([p['lon'] for p in g],[p['lat'] for p in g])
        if h in('trunk','motorway'): ax.plot(x,y,color='white',lw=lw+2.2,zorder=z-.5,solid_capstyle='round')
        ax.plot(x,y,color=c,lw=lw,zorder=z,solid_capstyle='round')
    elif e['tags'].get('railway')=='rail':
        g=e['geometry'];x,y=rel([p['lon'] for p in g],[p['lat'] for p in g])
        ax.plot(x,y,color='#222',lw=2.4,zorder=7);ax.plot(x,y,color='white',lw=1.2,ls=(0,(4,4)),zorder=7.1)
    elif e['tags'].get('aeroway')=='aerodrome':
        g=e['geometry'];x,y=rel([p['lon'] for p in g],[p['lat'] for p in g]);ax.fill(x,y,color='#d9d4c8',zorder=2,lw=0)
    elif e['tags'].get('aeroway')=='runway':
        g=e['geometry'];x,y=rel([p['lon'] for p in g],[p['lat'] for p in g]);ax.plot(x,y,color='#5a5650',lw=5,zorder=4,solid_capstyle='butt')
# planning layers
pl=json.load(open('plan/places.json'))['elements']
units={e['tags']['name']:(e.get('lat'),e.get('lon')) for e in pl if e['tags'].get('name','').startswith('Unit-') and e['tags'].get('place') and e.get('lat')}
for n,(la,lo) in units.items():
    x,y=P(lo,la);ax.scatter(x,y,s=170,marker='s',c='#2f5d7c',edgecolor='white',lw=1.2,zorder=9)
    ax.text(x,y,n.split('-')[1],color='white',fontsize=8.5,weight='bold',ha='center',va='center',zorder=10)
oshb={'Acharya Vihar':(20.2956,85.8295,165),'Jayadev Vihar':(20.2953,85.8248,66),'VSS Nagar':(20.3043,85.8475,1017),'Baramunda':(20.2731,85.7953,2224),'Satya Nagar':(20.2753,85.8532,362),'Chandrasekharpur':(20.3422,85.8201,7155),'Dumduma':(20.2434,85.7869,3194),'Patia':(20.3605,85.8248,1229),'Jagamara':(20.2553,85.8060,233),'Aiginia':(20.2496,85.7834,280)}
for n,(la,lo,u) in oshb.items():
    x,y=P(lo,la);ax.scatter(x,y,s=40+u/9,marker='o',c='#1b9e77',alpha=.55,edgecolor='#0f6e52',lw=1,zorder=8)
bda={'Sailashree Vihar':(20.3325,85.8090),'Niladri Vihar':(20.3270,85.8130),'Kalinga Nagar':(20.2680,85.7623),'Pokhariput':(20.2344,85.8138)}
for n,(la,lo) in bda.items():
    x,y=P(lo,la);ax.scatter(x,y,s=120,marker='D',c='#7b4fb3',edgecolor='white',lw=1.2,zorder=9)
# study localities (1 km boxes)
locs=[('Satya Vihar',20.3121,85.8678,'#d9622b'),('Old Town',20.2383,85.8317,'#b08d1a'),('Saheed Nagar',20.2895,85.8485,'#5b7fa6'),('Nayapalli',20.2832,85.8187,'#6f9a8d'),('Sailashree Vihar',20.3325,85.8090,'#2f5d7c'),('Patia',20.3604,85.8248,'#8a7fb5')]
for n,la,lo,c in locs:
    x0,y0=P(lo-.0048,la-.0045);x1,y1=P(lo+.0048,la+.0045)
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=n=='Satya Vihar',fc='#ffd9c2',alpha=.85 if n=='Satya Vihar' else 1,ec='none',zorder=10))
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec=c,lw=3.6 if n=='Satya Vihar' else 2.4,zorder=11,path_effects=W_(6)))
# labels: study localities (bold, own colour)
L=dict(fontsize=13.5,weight='bold',sw=4)
lab(85.8678,20.3121,'SATYA VIHAR\n(home)',dx=-650,dy=750,color='#b44a17',ha='center',**L)
lab(85.8317,20.2383,'OLD TOWN',dx=-620,dy=0,color='#8a6d0f',ha='right',va='center',**L)
lab(85.8485,20.2895,'Saheed Nagar',dx=0,dy=-700,color='#3f5f86',ha='center',va='center',**L)
lab(85.8187,20.2832,'Nayapalli',dx=-600,dy=180,color='#4d7a6c',ha='right',va='center',**L)
lab(85.8090,20.3325,'Sailashree\nVihar',dx=-620,dy=0,color='#2f5d7c',ha='right',va='center',**L)
lab(85.8248,20.3604,'Patia',dx=-600,dy=0,color='#6a5f99',ha='right',va='center',**L)
# landmarks
lm=[('Lingaraj Temple',85.8337,20.2384,'^','#8a6d0f',(250,-420),'left'),('Bhubaneswar\nRly Station',85.8436,20.2668,'o','#222',(250,-80),'left'),('Mancheswar\nStation',85.8449,20.3223,'o','#222',(-250,120),'right'),
    ('Airport',85.8130,20.2524,'P','#444',(0,-650),'center'),('Utkal\nUniversity',85.8429,20.3029,'v','#444',(-260,40),'right'),('KIIT',85.8202,20.3529,'v','#444',(260,0),'left')]
for n,lo,la,m,c,(dx,dy),ha in lm:
    x,y=P(lo,la);ax.scatter(x,y,s=95,marker=m,c=c,edgecolor='white',lw=1,zorder=12)
    ax.text(x+dx,y+dy,n,fontsize=10.5,ha=ha,va='center',color='#222',style='italic',zorder=12,path_effects=W_(3))
# plan-layer labels
G=dict(fontsize=10.5,color='#0f6e52',sw=3)
for n,(dx,dy,ha) in {'Chandrasekharpur':(420,-80,'left'),'Dumduma':(0,-520,'center'),'Baramunda':(0,-520,'center'),'VSS Nagar':(330,0,'left'),'Satya Nagar':(300,-260,'left'),'Jagamara':(330,0,'left'),'Acharya Vihar':(150,330,'left')}.items():
    la,lo,u=oshb[n];lab(lo,la,n,dx=dx,dy=dy,ha=ha,va='center',**G)
B=dict(fontsize=10.5,color='#5a3790',sw=3)
lab(85.8130,20.3270,'Niladri Vihar',dx=0,dy=-420,ha='center',**B)
lab(85.7623,20.2680,'Kalinga\nNagar',dx=280,dy=0,ha='left',va='center',**B)
lab(85.8138,20.2344,'Pokhariput',dx=0,dy=-480,ha='center',**B)
ux=[P(lo,la)[0] for la,lo in units.values()];uy=[P(lo,la)[1] for la,lo in units.values()]
tx,ty=P(85.7840,20.2930);u8=P(85.8108,20.2771);ax.annotate('',xy=(u8[0]-170,u8[1]+60),xytext=(tx-200,ty-330),arrowprops=dict(arrowstyle='->',color='#2f5d7c',lw=1.6,connectionstyle='arc3,rad=0.45'),zorder=12)
ax.text(tx,ty,'Capital units 1–9\n(1948 plan)',fontsize=10.5,weight='bold',color='#2f5d7c',ha='center',va='center',zorder=12,path_effects=W_(3.5))
# places & roads
T=dict(fontsize=10.5,color='#5b5750',sw=3)
lab(85.8577,20.2955,'Rasulgarh',dx=120,dy=-330,ha='left',**T)
lab(85.8637,20.3010,'Palasuni',dx=330,dy=-120,ha='left',**T)
lab(85.8527,20.2288,'Sisupalgarh',dx=250,dy=0,ha='left',va='center',**T)
R=dict(fontsize=10.5,color='#a3531b',weight='bold',sw=3.5)
lab(85.8835,20.3330,'NH16',dx=-230,dy=0,ha='center',va='center',rotation=72,**R)
lab(85.8722,20.2520,'NH316 (Puri bypass)',dx=120,dy=0,ha='left',rotation=86,**R)
lab(85.8411,20.2470,'Lewis Rd',dx=-120,dy=0,ha='right',rotation=90,fontsize=9.5,color='#55524c',sw=3)
lab(85.8120,20.3430,'Infocity Rd',dx=0,dy=170,ha='center',fontsize=9.5,color='#55524c',sw=3)
WL=dict(fontsize=12,color='#1f5f99',style='italic',weight='bold',sw=3.5)
lab(85.8930,20.3620,'Kuakhai\nRiver',dx=150,dy=0,ha='left',va='center',**WL)
lab(85.8530,20.3400,'Gangua\ncanal',dx=250,dy=0,ha='left',va='center',fontsize=10.5,color='#1f5f99',style='italic',sw=3)
lab(85.8360,20.2450,'Bindu\nSagar',dx=200,dy=-40,ha='left',va='top',fontsize=9.5,color='#1f5f99',style='italic',sw=3)
# frame
x0,y0=P(W,S_);x1,y1=P(E,N)
ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
for s in ax.spines.values(): s.set_color('#999')
ax.plot([x0+700,x0+2700],[y0+700]*2,color='#222',lw=5,solid_capstyle='butt',zorder=13);ax.plot([x0+700,x0+1700],[y0+700]*2,color='white',lw=3,solid_capstyle='butt',zorder=13.1)
ax.text(x0+1700,y0+950,'2 km',ha='center',fontsize=11,zorder=13,path_effects=W_(3))
ax.annotate('',xy=(x1-450,y0+1500),xytext=(x1-450,y0+500),arrowprops=dict(arrowstyle='-|>',lw=2.5,color='#222',mutation_scale=22),zorder=13)
ax.text(x1-450,y0+1600,'N',ha='center',va='bottom',fontsize=14,weight='bold',zorder=13,path_effects=W_(3))
ax.text(x0+500,y1-450,'West: higher laterite upland',fontsize=11,color='#6b5a3a',style='italic',va='top',zorder=13,path_effects=W_(3))
ax.text(x1-1400,y0+500,'East: low alluvial\nland by the Kuakhai',fontsize=11,color='#1f5f99',style='italic',ha='right',zorder=13,path_effects=W_(3))
h=[Patch(fc='none',ec='#d9622b',lw=3,label='Study areas, about 1 km² each'),Patch(fc='#d3e6f2',label='Low ground: under 2 m above the nearest drain'),
   Line2D([],[],color='#d97a2b',lw=3.4,label='National highways'),Line2D([],[],color='#6e6a63',lw=1.8,label='Main city roads'),Line2D([],[],color='#222',lw=2.4,ls=(0,(2,1.2)),label='Railway'),Line2D([],[],color='#3b82c4',lw=2.6,label='River and canals'),
   Line2D([],[],marker='s',ls='',color='#2f5d7c',ms=11,label='Capital units, from 1948'),Line2D([],[],marker='o',ls='',color='#1b9e77',alpha=.6,ms=12,label='Housing Board colonies (size = homes)'),Line2D([],[],marker='D',ls='',color='#7b4fb3',ms=9,label='BDA schemes, from 1983'),Line2D([],[],marker='^',ls='',color='#8a6d0f',ms=10,label='Landmarks')]
ax.legend(handles=h,loc='upper center',bbox_to_anchor=(.5,-.008),ncol=2,frameon=False,fontsize=11,handlelength=2.2,columnspacing=1.4)
ax.set_title('Bhubaneswar: where everything in this report sits',loc='left',fontsize=16,weight='bold')
fig.savefig('figs2/planmap.png',dpi=150,bbox_inches='tight',pad_inches=.15);plt.close();print('ok')
