import json,numpy as np,rasterio,matplotlib,sys;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from scipy.ndimage import gaussian_filter,minimum_filter
from rasterio.warp import transform as wtr,transform_bounds
from rasterio.windows import from_bounds
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe
sys.path.insert(0,'/home/claude/scripts');import maplabels as ML
plt.rcParams.update({'font.size':12,'axes.titlesize':14,'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False})
HOME='#d9622b';G='#0f8b8d';O='/home/claude/figs2/';crs='EPSG:32645';WS=lambda w=3:[pe.withStroke(linewidth=w,foreground='white')]
ww={e['id']:e for e in json.load(open('/home/claude/flood/ww.json'))['elements']}
def geom(i): g=ww[i]['geometry'];return [p['lon'] for p in g],[p['lat'] for p in g]
lo1,la1=geom(744278062);lo2,la2=geom(594234968)
lon=np.r_[lo1,lo2[1:]];lat=np.r_[la1,la2[1:]]
gx,gy=ML.rel(lon,lat)
d=np.r_[0,np.cumsum(np.hypot(np.diff(gx),np.diff(gy)))]/1000
# ---- profile from DEM (building-filtered), channel minimum within ~60 m
with rasterio.open('/home/claude/flood/dem_min.tif') as s:
    dem=s.read(1).astype(float);T=s.transform
dmin=minimum_filter(np.where(np.isfinite(dem),dem,999),size=5)
ux,uy=wtr('EPSG:4326',crs,list(lon),list(lat))
cols=((np.array(ux)-T.c)/T.a).astype(int);rows=((np.array(uy)-T.f)/T.e).astype(int)
z=dmin[rows,cols]
step=np.arange(0,d[-1],0.25);zi=np.interp(step,d,z)
from scipy.ndimage import median_filter
zs=median_filter(zi,9,mode='nearest')
def dist_at(lo,la):
    x,y=ML.rel([lo],[la]);return float(d[np.argmin(np.hypot(gx-x[0],gy-y[0]))])
marks={'Satya Vihar':dist_at(85.8637,20.3080),'Palasuni':dist_at(85.8637,20.3010),'Rasulgarh':dist_at(85.8600,20.2950),'Old Town (east)':dist_at(85.8500,20.2350)}
sl=np.polyfit(step,zs,1)[0]
print('length km',d[-1],'slope m/km',sl,marks,zs[0],zs[-1])
json.dump(dict(length_km=float(d[-1]),slope_m_per_km=float(sl),z_start=float(zs[0]),z_end=float(zs[-1]),marks=marks),open('/home/claude/flood/gangua.json','w'),indent=1)
# ---- A: map
W,S_,E,N=85.80,20.20,85.92,20.38
with rasterio.open('/home/claude/flood/dem_utm.tif') as s:
    win=from_bounds(*transform_bounds('EPSG:4326',crs,W-.01,S_-.01,E+.01,N+.01),transform=s.transform).round_offsets().round_lengths();D=s.read(1,window=win);tr=s.window_transform(win)
with rasterio.open('/home/claude/flood/hand_min.tif') as s: H=s.read(1,window=win)
ext=[tr.c-ML.hx,tr.c+tr.a*D.shape[1]-ML.hx,tr.f+tr.e*D.shape[0]-ML.hy,tr.f-ML.hy]
hs=LightSource(azdeg=315,altdeg=40).hillshade(gaussian_filter(D,1.5),vert_exag=6,dx=30,dy=30)
fig,ax=plt.subplots(figsize=(7.6,10),dpi=130)
ax.set_facecolor('#f4f1ea');ax.imshow(hs,cmap='gray',extent=ext,alpha=.2,vmin=.2,vmax=1)
low=np.where(np.isfinite(H)&(H>=0)&(H<2),1.0,np.nan)
from matplotlib.colors import ListedColormap
ax.imshow(low,cmap=ListedColormap(['#d3e6f2']),extent=ext,alpha=.55,interpolation='nearest')
for i,e in ww.items():
    k=e['tags'].get('waterway');x,y=ML.rel(*geom(i))
    if k=='drain': ax.plot(x,y,color='#7aa6c9',lw=.9,zorder=3)
    elif k in('river','canal') and i not in(744278062,594234968): ax.plot(x,y,color='#3b82c4',lw=2.2 if k=='river' else 1,zorder=3)
ML.roads(ax,lw=.9,col='#555',alpha=.55,z=4)
ax.plot(gx,gy,color='white',lw=7,zorder=5,solid_capstyle='round');ax.plot(gx,gy,color=G,lw=4.2,zorder=6,solid_capstyle='round')
# flow arrows
for k in range(40,len(gx)-5,70):
    ax.annotate('',xy=(gx[k+4],gy[k+4]),xytext=(gx[k],gy[k]),arrowprops=dict(arrowstyle='-|>',color='#064e50',lw=1.8,mutation_scale=16),zorder=7)
bx0,by0=ML.rel([85.8678-.0048],[20.3121-.0045]);bx1,by1=ML.rel([85.8678+.0048],[20.3121+.0045])
ax.add_patch(plt.Rectangle((bx0[0],by0[0]),bx1[0]-bx0[0],by1[0]-by0[0],fill=False,ec=HOME,lw=3,zorder=8,path_effects=WS(5)))
def note(lo,la,t,dx,dy,c='#222',ha='left'):
    x,y=ML.rel([lo],[la]);ax.annotate(t,xy=(x[0],y[0]),xytext=(x[0]+dx,y[0]+dy),fontsize=11.5,color=c,ha=ha,va='center',zorder=12,arrowprops=dict(arrowstyle='-',color='#666',lw=1),bbox=dict(fc='white',ec='none',alpha=.9,pad=2))
note(lon[0],lat[0],'Mapped channel starts here\n(water comes from the\nChandaka forest uplands)',1700,-700)
x_,y_=ML.rel([85.8678+.0048],[20.3121]);ax.text(x_[0]+250,y_[0]+150,'SATYA VIHAR',fontsize=13,weight='bold',color=HOME,zorder=12,path_effects=WS(3.5))
note(85.8637,20.3040,'Palasuni: NH16 bridge over\nthe Gangua, 4 → 6 lanes;\nfresh-water release point\nto dilute pollution',1400,-700)
note(85.8520,20.2380,'Passes east of\nthe Old Town',1500,600)
note(lon[-1],lat[-1],'On to the Daya near\nKanti, then Chilika',1300,600)
x,y=ML.rel([85.8930],[20.3450]);ax.text(x[0],y[0],'Kuakhai\nRiver',fontsize=12,color='#1f5f99',weight='bold',style='italic',path_effects=WS(3),zorder=12)
ML.places(ax,names=('Patia','Chandrasekharpur','Mancheswar','Rasulgarh','Saheed Nagar','Rly Station','Old Town','Sisupalgarh'),fs=11)
xa,ya=ML.rel([W],[S_]);xb,yb=ML.rel([E],[N]);ax.set_xlim(xa[0],xb[0]);ax.set_ylim(ya[0],yb[0]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
for s_ in ax.spines.values(): s_.set_visible(True)
ax.plot([xa[0]+500,xa[0]+2500],[ya[0]+500]*2,color='black',lw=4);ax.text(xa[0]+1500,ya[0]+700,'2 km',ha='center',fontsize=11)
ax.legend(handles=[Line2D([],[],color=G,lw=4,label=f'Gangua through the city ({d[-1]:.0f} km mapped here)'),Line2D([],[],color='#7aa6c9',lw=1,label='City drains (mapped ones)'),Line2D([],[],color='#3b82c4',lw=2.2,label='Kuakhai and other channels'),plt.Rectangle((0,0),1,1,fc='#d3e6f2',label='Ground under 2 m above a drain')],loc='upper center',bbox_to_anchor=(.5,-.01),frameon=False,fontsize=10.5,ncol=1)
ax.set_title('The Gangua: the city\'s main drain runs past Satya Vihar',loc='left',fontsize=13.5)
fig.tight_layout();fig.savefig(O+'gangua_map.png',bbox_inches='tight');plt.close()
# ---- B: profile + rainfall
fig,(a1,a2)=plt.subplots(2,1,figsize=(8.4,8.2),dpi=130,gridspec_kw=dict(height_ratios=[1.15,1]))
a1.fill_between(step,0,zs,color='#cfe3e3');a1.plot(step,zs,color=G,lw=2.6)
for n,v in marks.items():
    zz=np.interp(v,step,zs);c=HOME if n=='Satya Vihar' else '#333'
    a1.scatter(v,zz,s=50,color=c,zorder=5);a1.annotate(n,xy=(v,zz),xytext=(v+(-1.6 if n=='Satya Vihar' else 1.2 if n=='Palasuni' else 0),zz+6+(2 if n=='Palasuni' else 0)),ha='center',fontsize=10.5,color=c,weight='bold' if c==HOME else 'normal',arrowprops=dict(arrowstyle='-',color='#999'))
a1.set_ylim(0,max(zs)+12);a1.set_xlim(0,step[-1]);a1.set_xlabel('Distance along the channel, north to south (km)');a1.set_ylabel('Bed height (m above sea)')
a1.text(.98,.92,f'Average fall: {abs(sl):.1f} m per km\n(elevation model, ±1–2 m)',transform=a1.transAxes,ha='right',va='top',fontsize=10.5,bbox=dict(fc='white',ec='#ccc'))
a1.set_title('A gentle channel: the Gangua\'s fall through the city',loc='left')
mo=['J','F','M','A','M','J','J','A','S','O','N','D'];pr=[12.6,23.8,21.2,43.4,105.6,207.2,378.6,388.8,292.8,174.9,33.9,4.9]
cols=['#9fb6c7']*5+[G]*4+['#9fb6c7']*3
a2.bar(range(12),pr,color=cols);a2.set_xticks(range(12));a2.set_xticklabels(mo)
for i,v in enumerate(pr): a2.text(i,v+6,f'{v:.0f}',ha='center',fontsize=9.5,color='#333')
a2.set_ylabel('Normal rainfall (mm)');a2.set_ylim(0,560)
a2.text(.02,.92,f'June–September brings {sum(pr[5:9]):.0f} of {sum(pr):.0f} mm a year ({sum(pr[5:9])/sum(pr)*100:.0f}%).\nThat is when the Gangua runs full; the rest of the year\nit carries mostly the city\'s wastewater.',transform=a2.transAxes,va='top',fontsize=10.5)
a2.set_title('When the water comes: Bhubaneswar\'s rainfall by month',loc='left')
fig.tight_layout(h_pad=2.2);fig.savefig(O+'gangua_profile.png');plt.close();print('ok')
