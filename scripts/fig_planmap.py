import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from rasterio.warp import transform as wtr,transform_bounds
from rasterio.windows import from_bounds
from matplotlib.colors import LightSource
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter,uniform_filter
import matplotlib.patheffects as pe
plt.rcParams.update({'font.size':12,'axes.titlesize':14,'axes.titleweight':'bold'})
crs='EPSG:32645';F='flood/'
hx,hy=wtr('EPSG:4326',crs,[85.8677767],[20.3121412]);hx,hy=hx[0],hy[0]
def rel(lo,la): x,y=wtr('EPSG:4326',crs,[lo],[la]);return x[0]-hx,y[0]-hy
pl=json.load(open('plan/places.json'))['elements']
units={e['tags']['name']:(e.get('lat',e.get('center',{}).get('lat')),e.get('lon',e.get('center',{}).get('lon'))) for e in pl if e['tags'].get('name','').startswith('Unit-') and e['tags'].get('place')}
units['Saheed Nagar (10th unit)']=(20.2895,85.8485)
apts=[(e.get('lat',e.get('center',{}).get('lat')),e.get('lon',e.get('center',{}).get('lon'))) for e in pl if e['tags'].get('building')=='apartments']
oshb={'Acharya Vihar':(20.2956,85.8295,165),'Jayadev Vihar':(20.2953,85.8248,66),'VSS Nagar':(20.3043,85.8475,1017),'Baramunda':(20.2731,85.7953,2224),'Satya Nagar':(20.2753,85.8532,362),'Chandrasekharpur':(20.3422,85.8201,7155),'Dumduma':(20.2434,85.7869,3194),'Patia':(20.3605,85.8248,1229),'Jagamara':(20.2553,85.8060,233),'Aiginia':(20.2496,85.7834,280)}
bda={'Sailashree Vihar':(20.3325,85.8090),'Niladri Vihar':(20.3270,85.8130),'Kalinga Nagar':(20.2680,85.7623),'Pokhariput':(20.2344,85.8138)}
W,S_,E,N=85.755,20.215,85.915,20.385
with rasterio.open(F+'dem_utm.tif') as s:
    win=from_bounds(*transform_bounds('EPSG:4326',crs,W,S_,E,N),transform=s.transform).round_offsets().round_lengths();dem=s.read(1,window=win);tr=s.window_transform(win)
with rasterio.open(F+'hand_min.tif') as s: hand=s.read(1,window=win)
ext=[tr.c-hx,tr.c+tr.a*dem.shape[1]-hx,tr.f+tr.e*dem.shape[0]-hy,tr.f-hy]
hs=LightSource(azdeg=315,altdeg=35).hillshade(gaussian_filter(dem,1),vert_exag=8,dx=30,dy=30)
v=np.isfinite(hand);mh=uniform_filter(np.where(v,np.clip(hand,0,40),0),33)/np.maximum(uniform_filter(v.astype(float),33),1e-6)
def hat(lo,la):
    x,y=rel(lo,la);c=int((x+hx-tr.c)/tr.a);r=int((y+hy-tr.f)/tr.e)
    return float(mh[r,c]) if 0<=r<mh.shape[0] and 0<=c<mh.shape[1] else np.nan
stats={'Koenigsberger units':[hat(lo,la) for la,lo in units.values()],'Housing Board':[hat(lo,la) for la,lo,_ in oshb.values()],'BDA schemes':[hat(lo,la) for la,lo in bda.values()],'Old Town':[hat(85.8317,20.2383)],'Satya Vihar':[hat(85.8678,20.3121)]}
print({k:(round(float(np.nanmedian(v)),1),len(v)) for k,v in stats.items()})
json.dump({k:[float(x) for x in v] for k,v in stats.items()},open(F+'plan_hand.json','w'))
fig,ax=plt.subplots(figsize=(7.4,8.6),dpi=120)
ax.imshow(hs,cmap='gray',extent=ext,alpha=.55)
ax.imshow(np.clip(np.where(hand<0,np.nan,hand),0,12),cmap='Blues_r',vmin=0,vmax=12,extent=ext,alpha=.35)
for e in json.load(open(F+'ww.json'))['elements']:
    xs,ys=wtr('EPSG:4326',crs,[p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']])
    ax.plot(np.array(xs)-hx,np.array(ys)-hy,color='#5b9bd5',lw=1.3 if e['tags'].get('waterway')=='river' else .7,alpha=.8,zorder=2)
for la,lo in apts:
    x,y=rel(lo,la);ax.scatter(x,y,s=9,c='#6b6b6b',alpha=.7,zorder=3,lw=0)
x,y=rel(85.8317,20.2383);ax.scatter(x,y,s=420,marker='*',c='#c9a227',edgecolor='black',zorder=7);ax.text(x+250,y-60,'Old Town\n(temple town, c. 1050 CE on)',fontsize=10.5,weight='bold',zorder=8,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
for n,(la,lo) in units.items():
    x,y=rel(lo,la);ax.scatter(x,y,s=90,marker='s',c='#2f5d7c',edgecolor='white',lw=1,zorder=6)
xs=[rel(lo,la)[0] for la,lo in units.values()];ys=[rel(lo,la)[1] for la,lo in units.values()]
ax.text(np.min(xs)-200,np.max(ys)+350,'Koenigsberger\'s capital units\n(1948 onwards)',fontsize=10.5,color='#2f5d7c',weight='bold',ha='left',zorder=8,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
for n,(la,lo,u) in oshb.items():
    x,y=rel(lo,la);ax.scatter(x,y,s=30+u/12,marker='o',c='#1b9e77',alpha=.75,edgecolor='white',lw=1,zorder=5)
for n,(la,lo) in bda.items():
    x,y=rel(lo,la);ax.scatter(x,y,s=110,marker='D',c='#7b4fb3',edgecolor='white',lw=1,zorder=6)
for n in ['Chandrasekharpur','Dumduma','Baramunda','VSS Nagar','Patia']:
    la,lo,u=oshb[n];x,y=rel(lo,la);ax.text(x+180,y+120,f'{n}',fontsize=9.5,color='#11664d',zorder=8,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
x,y=rel(85.8090,20.3325);ax.text(x-180,y+200,'Sailashree / Niladri Vihar',fontsize=9.5,color='#5a3790',ha='right',zorder=8,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
ax.add_patch(plt.Rectangle((-500,-500),1000,1000,fill=False,ec='#d9622b',lw=3,zorder=9,path_effects=[pe.withStroke(linewidth=6,foreground='white')]))
ax.text(600,-150,'Satya Vihar\n(private plots on\nlow farmland)',fontsize=10.5,color='#b44a17',weight='bold',zorder=9,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
ax.set_xlim(ext[0]+300,ext[1]-300);ax.set_ylim(ext[2]+300,ext[3]-300);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
ax.plot([ext[0]+800,ext[0]+2800],[ext[2]+800]*2,color='black',lw=4);ax.text(ext[0]+1800,ext[2]+1000,'2 km',ha='center',fontsize=11)
ax.legend(handles=[Line2D([],[],marker='*',ls='',color='#c9a227',mec='black',ms=16,label='Old Town, the temple town'),Line2D([],[],marker='s',ls='',color='#2f5d7c',ms=10,label='Capital units, planned from 1948'),Line2D([],[],marker='o',ls='',color='#1b9e77',ms=11,alpha=.8,label='Housing Board colonies, from 1970 (size = homes)'),Line2D([],[],marker='D',ls='',color='#7b4fb3',ms=10,label='BDA planned schemes, from 1983'),Line2D([],[],marker='o',ls='',color='#6b6b6b',ms=5,label='Named apartment blocks in OpenStreetMap (incomplete)')],
          loc='upper center',bbox_to_anchor=(.5,-.01),ncol=1,frameon=False,fontsize=10.5)
ax.set_title('Who built Bhubaneswar, and on what ground',loc='left')
fig.tight_layout();fig.savefig('figs2/planmap.png',dpi=120);plt.close();print('ok',len(units),len(apts))
