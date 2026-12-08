import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from rasterio.warp import transform as wtr, transform_bounds
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,'axes.titleweight':'bold'})
F='/home/claude/flood/';S='/home/claude/sv/'
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
short={'Satya Vihar (home)':'Satya Vihar','Saheed Nagar':'Saheed Nagar','Nayapalli':'Nayapalli','Sailashree Vihar':'Sailashree Vihar','Patia':'Patia'}
spots=json.load(open(F+'spots.json'))
keep=['Palasuni','Rasulgarh','Nayapalli','Jayadev Vihar','Acharya Vihar','Saheed Nagar','Dumduma','Old Town','Satya Nagar','Chandrasekharpur','Rangamatia']
spots={k:v for k,v in spots.items() if k in keep};json.dump(spots,open(F+'spots_verified.json','w'),indent=1)
W,S_,E,N=85.74,20.20,85.93,20.40
with rasterio.open(F+'dem_utm.tif') as s:
    crs=s.crs;win=from_bounds(*transform_bounds('EPSG:4326',crs,W,S_,E,N),transform=s.transform).round_offsets().round_lengths()
    dem=s.read(1,window=win);tr=s.window_transform(win)
with rasterio.open(F+'hand_min.tif') as s: hand=s.read(1,window=win)
with rasterio.open(F+'channels.tif') as s: ch=s.read(1,window=win)
ext=[tr.c,tr.c+tr.a*dem.shape[1],tr.f+tr.e*dem.shape[0],tr.f]
def xy(lon,lat): x,y=wtr('EPSG:4326',crs,[lon],[lat]);return x[0],y[0]
ww=json.load(open(F+'ww.json'))['elements']
def draw_common(ax,labels=True,spots_on=True):
    for e in ww:
        xs,ys=wtr('EPSG:4326',crs,[p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']])
        k=e['tags'].get('waterway');ax.plot(xs,ys,color='#1f4e9c' if k=='river' else '#2b8cbe',lw=1.4 if k=='river' else 0.9,alpha=.9,zorder=3)
    for n,(lat,lon) in L.items():
        x0,y0=xy(lon-0.0048,lat-0.0045);x1,y1=xy(lon+0.0048,lat+0.0045);home='home' in n
        ax.add_patch(plt.Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec='#d9622b' if home else 'black',lw=2.4 if home else 1.3,zorder=5))
        if labels: ax.text(x0,y1+150,short[n],fontsize=9,weight='bold' if home else 'normal',zorder=6,bbox=dict(fc='white',ec='none',alpha=.85,pad=1.5))
    if spots_on:
        for n,v in spots.items():
            x,y=xy(v['lon'],v['lat']);ax.scatter(x,y,s=55,marker='v',c='#c51b1b',edgecolor='white',lw=.8,zorder=7)
    ax.set_xlim(ext[0],ext[1]);ax.set_ylim(ext[2],ext[3]);ax.set_xticks([]);ax.set_yticks([])
ls=LightSource(azdeg=315,altdeg=35);hs=ls.hillshade(gaussian_filter(dem,1),vert_exag=8,dx=30,dy=30)
fig,axs=plt.subplots(1,2,figsize=(13,6.6),dpi=110)
ax=axs[0];ax.imshow(hs,cmap='gray',extent=ext,alpha=1)
im=ax.imshow(dem,cmap='terrain',vmin=0,vmax=90,extent=ext,alpha=.62);draw_common(ax)
fig.colorbar(im,ax=ax,shrink=.7,label='Elevation above sea level (m, Copernicus DEM, EGM2008)')
ax.set_title('Elevation above sea level')
ax=axs[1];ax.imshow(hs,cmap='gray',extent=ext)
h=np.where(hand<0,np.nan,hand);im=ax.imshow(np.clip(h,0,15),cmap='YlGnBu_r',vmin=0,vmax=15,extent=ext,alpha=.75);draw_common(ax,labels=False)
fig.colorbar(im,ax=ax,shrink=.7,label='Height above nearest drain, HAND (m)')
ax.set_title('Height above nearest drain (HAND)')
from matplotlib.lines import Line2D
fig.legend(handles=[Line2D([],[],marker='v',ls='',color='#c51b1b',label='Reported waterlogging locality (news, 2014–2026)'),
    Line2D([],[],color='#2b8cbe',label='Mapped drains, canals and streams (OSM)'),Line2D([],[],color='#d9622b',lw=2.4,label='Satya Vihar study box'),Line2D([],[],color='black',lw=1.3,label='Comparison localities')],
    loc='lower center',ncol=4,frameon=False,fontsize=9.5)
fig.subplots_adjust(left=.01,right=.97,top=.94,bottom=.08,wspace=.08);fig.savefig('/home/claude/figs/terrain_city.png',dpi=110);plt.close()
# --- Satya Vihar close-up + cross-section
lat0,lon0=20.3121412,85.8677767
z=json.load(open(F+'..'+'/sv/localities.json'))
with rasterio.open(F+'dem_min.tif') as s:
    dmin=s.read(1,window=win)
fig=plt.figure(figsize=(13,5.6),dpi=110);gs=fig.add_gridspec(1,2,width_ratios=[1,1.35])
ax=fig.add_subplot(gs[0]);ax.imshow(hs,cmap='gray',extent=ext);ax.imshow(np.clip(h,0,15),cmap='YlGnBu_r',vmin=0,vmax=15,extent=ext,alpha=.75)
draw_common(ax,labels=False,spots_on=True)
hx,hy=xy(lon0,lat0);ax.scatter(hx,hy,s=120,marker='*',c='#ffcc00',edgecolor='black',zorder=9)
ax.set_xlim(hx-2200,hx+2200);ax.set_ylim(hy-2000,hy+2000);ax.set_title('Around your home (star): HAND close-up, 4 × 4 km')
# transect W->E through home
lons=np.linspace(85.840,85.900,300);xs,ys=wtr('EPSG:4326',crs,list(lons),[lat0]*300)
r,c=rasterio.transform.rowcol(tr,xs,ys);r=np.array(r);c=np.array(c)
prof=dem[r,c];profm=dmin[r,c];d=(np.array(xs)-xs[0])/1000
ax.plot(xs,ys,color='#d9622b',lw=1.8,ls='--',zorder=8)
ax2=fig.add_subplot(gs[1]);ax2.fill_between(d,0,profm,color='#c9b79c',alpha=.9,label='Ground (buildings filtered out)')
ax2.plot(d,prof,color='#6b5b45',lw=.8,alpha=.8,label='Surface incl. buildings/trees')
hd=(hx-xs[0])/1000;ax2.axvline(hd,color='#d9622b',lw=1.5);ax2.text(hd+.05,38,'your home (~18 m)',color='#d9622b')
# mark drains crossing the transect
for e in ww:
    k=e['tags'].get('waterway');pl=np.array([[p['lon'],p['lat']] for p in e['geometry']])
    for (a1,b1),(a2,b2) in zip(pl[:-1],pl[1:]):
        if (b1-lat0)*(b2-lat0)<=0 and b1!=b2:
            lo=a1+(lat0-b1)*(a2-a1)/(b2-b1)
            if lons[0]<=lo<=lons[-1]:
                xx,_=wtr('EPSG:4326',crs,[lo],[lat0]);dx=(xx[0]-xs[0])/1000
                ax2.axvline(dx,color='#2b8cbe',lw=1,alpha=.7);ax2.text(dx,8.5,('Kuakhai river' if k=='river' and not e['tags'].get('name') else (e['tags'].get('name') or k))[:18],rotation=90,fontsize=8,color='#1f4e9c',va='bottom')
ax2.set_xlabel('Distance west → east along the dashed line (km)');ax2.set_ylabel('Elevation (m above sea level)')
ax2.set_ylim(8,max(42,np.nanmax(prof)+3));ax2.legend(loc='upper right',fontsize=8.5,frameon=False)
ax2.annotate('river embankment',xy=(3.55,20.5),xytext=(4.3,30),fontsize=8.5,arrowprops=dict(arrowstyle='->',color='#555'))
ax2.set_title('West–east cross-section through your home')
fig.tight_layout();fig.savefig('/home/claude/figs/terrain_home.png',dpi=110);plt.close()
print('home elevation (ground) m:',float(profm[np.argmin(abs(d-hd))]),' profile min/max',float(np.nanmin(profm)),float(np.nanmax(profm)))
