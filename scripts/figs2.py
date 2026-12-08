import numpy as _n
if not hasattr(_n,"in1d"): _n.in1d=_n.isin
import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.colors import LightSource,ListedColormap,BoundaryNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from rasterio.warp import transform as wtr,transform_bounds
from rasterio.windows import from_bounds
from rasterio.transform import Affine
from scipy.ndimage import gaussian_filter,uniform_filter
plt.rcParams.update({'font.size':12,'axes.titlesize':14,'axes.titleweight':'bold','axes.labelsize':12,'legend.fontsize':11,'xtick.labelsize':11,'ytick.labelsize':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':120})
F='flood/';S='sv/';O='figs2/';HOME='#d9622b';INK='#2f5d7c';crs='EPSG:32645'
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
short={'Satya Vihar (home)':'Satya Vihar','Saheed Nagar':'Saheed Nagar','Nayapalli':'Nayapalli','Sailashree Vihar':'Sailashree Vihar','Patia':'Patia','Old Town':'Old Town'}
spots=json.load(open(F+'spots_verified.json'));ww=json.load(open(F+'ww.json'))['elements']
hx,hy=wtr('EPSG:4326',crs,[85.8677767],[20.3121412]);hx,hy=hx[0],hy[0]
def rel(lons,lats): x,y=wtr('EPSG:4326',crs,list(lons),list(lats));return np.array(x)-hx,np.array(y)-hy
def scalebar(ax,x0,y0,km=1,fs=11):
    ax.plot([x0,x0+km*1000],[y0,y0],color='black',lw=4,solid_capstyle='butt',zorder=20);ax.text(x0+km*500,y0+180,f'{km} km',ha='center',fontsize=fs,zorder=20,bbox=dict(fc='white',ec='none',alpha=.8,pad=1))
import matplotlib.patheffects as pe
import sys;sys.path.insert(0,'/home/claude/scripts');import maplabels as ML
BOXN=('Satya Vihar','Saheed Nagar','Nayapalli','Sailashree Vihar','Patia','Old Town')
def labels(ax):
    ML.roads(ax);ML.places(ax,skip=BOXN+('Unit-4','Utkal Univ.','Acharya Vihar'));ML.road_names(ax)
def boxes(ax,labels=True,fs=11,homec=HOME):
    for n,(lat,lon) in L.items():
        x0,y0=rel([lon-0.0048],[lat-0.0045]);x1,y1=rel([lon+0.0048],[lat+0.0045]);home='home' in n
        ax.add_patch(plt.Rectangle((x0[0],y0[0]),x1[0]-x0[0],y1[0]-y0[0],fill=False,ec=homec if home else 'black',lw=3.2 if home else 1.6,zorder=8,path_effects=[pe.withStroke(linewidth=6 if home else 3.5,foreground='white')]))
        if labels: ax.text(x1[0]+120,y1[0]-80,short[n],fontsize=fs,weight='bold' if home else 'normal',color=homec if home else 'black',va='top',zorder=9,bbox=dict(fc='white',ec='none',alpha=.95,pad=2))
def rivers(ax,lw=1.1,col='#2b8cbe'):
    for e in ww:
        x,y=rel([p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']]);k=e['tags'].get('waterway')
        ax.plot(x,y,color='#1f4e9c' if k=='river' else col,lw=lw*1.4 if k=='river' else lw,alpha=.9,zorder=5)
def spots_plot(ax,s=80):
    for n,v in spots.items():
        x,y=rel([v['lon']],[v['lat']]);ax.scatter(x,y,s=s,marker='v',c='#c51b1b',edgecolor='white',lw=1,zorder=10)
W,S_,E,N=85.76,20.215,85.92,20.39
with rasterio.open(F+'dem_utm.tif') as s:
    win=from_bounds(*transform_bounds('EPSG:4326',crs,W,S_,E,N),transform=s.transform).round_offsets().round_lengths();dem=s.read(1,window=win);tr=s.window_transform(win)
with rasterio.open(F+'hand_min.tif') as s: hand=s.read(1,window=win)
with rasterio.open(F+'dem_min.tif') as s: dmin=s.read(1,window=win)
ext=[tr.c-hx,tr.c+tr.a*dem.shape[1]-hx,tr.f+tr.e*dem.shape[0]-hy,tr.f-hy]
hs=LightSource(azdeg=315,altdeg=35).hillshade(gaussian_filter(dem,1),vert_exag=8,dx=30,dy=30)
CITY=((ext[0]+300,ext[1]-300),(ext[2]+300,ext[3]-300))
def citymap(fn,layer,cmap,vmin,vmax,label,title,ticks=None,cats=None,clean=False):
    fig,ax=plt.subplots(figsize=(8.6,10.4) if clean else (7.2,8.0))
    ax.imshow(hs,cmap='gray',extent=ext)
    if cats is not None:
        im=ax.imshow(layer,cmap=cmap,norm=cats,extent=ext,alpha=.8,interpolation='nearest')
    else: im=ax.imshow(layer,cmap=cmap,vmin=vmin,vmax=vmax,extent=ext,alpha=.68)
    if clean:
        rivers(ax);ML.roads(ax,lw=1.1,col='#444',alpha=.6)
        fixed=[]
        for lo,la,t,rot in [(85.8790,20.3300,'NH16',70),(85.7905,20.2650,'NH16',45),(85.8722,20.2540,'NH316',86),(85.8212,20.3130,'Nandankanan Rd',86),(85.8411,20.2560,'Lewis Rd',90),(85.8100,20.3480,'Infocity Rd',0)]:
            xx,yy=rel([lo],[la]);fixed.append(ax.text(xx[0],yy[0],t,fontsize=11,color='#7a3d0c',rotation=rot,ha='center',va='center',weight='bold',zorder=12,path_effects=[pe.withStroke(linewidth=3.5,foreground='white')]))
        xx,yy=rel([85.8960],[20.3600]);fixed.append(ax.text(xx[0],yy[0],'Kuakhai\nRiver',fontsize=13,color='white',weight='bold',style='italic',ha='center',zorder=12,path_effects=[pe.withStroke(linewidth=3,foreground='#0b2f66')]))
        n0=len(ax.texts);boxes(ax,fs=13.5);fixed+=ax.texts[n0:];spots_plot(ax,s=120)
        ax.set_xlim(*CITY[0]);ax.set_ylim(*CITY[1]);ax.set_aspect('equal')
        obs=[(rel([v['lon']],[v['lat']])[0][0],rel([v['lon']],[v['lat']])[1][0]) for v in spots.values()]
        from matplotlib.patches import Rectangle as _R
        for p_ in ax.patches:
            if isinstance(p_,_R):
                x0_,y0_=p_.get_xy();w_,h_=p_.get_width(),p_.get_height()
                obs+=[(x0_+i*w_/3,y0_+j*h_/3) for i in range(4) for j in range(4)]
        items=[(rel([lo],[la])[0][0],rel([lo],[la])[1][0],n) for n,(lo,la) in ML.PLACES.items() if n not in ('Satya Vihar','Saheed Nagar','Nayapalli','Sailashree Vihar','Patia','Old Town','Unit-4')]
        ML.place_labels_noverlap(ax,items,fixed_texts=fixed,obstacles_xy=obs,fs=11)
    else:
        rivers(ax);labels(ax);boxes(ax);spots_plot(ax)
    ax.set_xlim(*CITY[0]);ax.set_ylim(*CITY[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
    for s_ in ax.spines.values(): s_.set_visible(True)
    scalebar(ax,CITY[0][0]+500,CITY[1][0]+500,2)
    cb=fig.colorbar(im,ax=ax,orientation='horizontal',shrink=.85,pad=.03,aspect=30)
    cb.set_label(label)
    if ticks: cb.set_ticks(ticks[0]);cb.set_ticklabels(ticks[1])
    if clean:
        cb.ax.tick_params(labelsize=12.5);cb.set_label(label,fontsize=13)
        cb.ax.text(0,1.35,'◀ Low: water collects',transform=cb.ax.transAxes,fontsize=12.5,weight='bold',color='#2c3f87',va='bottom')
        cb.ax.text(1,1.35,'High: drains away ▶',transform=cb.ax.transAxes,fontsize=12.5,weight='bold',color='#6b6b2a',ha='right',va='bottom')
        ax.set_title(title,loc='left',fontsize=16)
        ax.legend(handles=[Line2D([],[],marker='v',ls='',color='#c51b1b',ms=12,label='Waterlogging reported in the news'),Line2D([],[],color=HOME,lw=3.5,label='Satya Vihar (1 km² box)'),Line2D([],[],color='black',lw=1.8,label='Other areas compared')],loc='upper left',framealpha=.95,fontsize=12)
        fig.tight_layout();fig.savefig(O+fn,dpi=120);plt.close();return
    ax.set_title(title,loc='left')
    ax.legend(handles=[Line2D([],[],marker='v',ls='',color='#c51b1b',ms=10,label='Waterlogging reported in news'),Line2D([],[],color=HOME,lw=3,label='Satya Vihar (1 km box)')],loc='upper left',framealpha=.92,fontsize=10)
    fig.tight_layout();fig.savefig(O+fn,dpi=120);plt.close()
citymap('elev_city.png',dem,'terrain',0,90,'Height above sea level (m)','Land height across the city')
h=np.where(hand<0,np.nan,hand)
citymap('hand_city.png',np.clip(h,0,15),'YlGnBu_r',0,15,'Metres above the nearest drain or stream','How high each place sits above its nearest drain',clean=True)
# hazard in 5 classes (quintiles of built-up 1-km windows -> use pixel thresholds from urban distribution)
z=np.load(F+'model_terrain.npz');P=z['P'];trP=Affine(*z['tr'])
extP=[trP.c-hx,trP.c+trP.a*P.shape[1]-hx,trP.f+trP.e*P.shape[0]-hy,trP.f-hy]
wcb=np.zeros(P.shape,'float32')
import os
os.environ['GDAL_CURL_CA_BUNDLE']=os.environ['CURL_CA_BUNDLE']='/root/.ccr/ca-bundle.crt';os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR'
from rasterio.warp import reproject,Resampling
with rasterio.open("/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N18E084_Map.tif") as s_:
    w_=from_bounds(85.74,20.20,85.93,20.40,s_.transform);src=s_.read(1,window=w_)
    reproject((src==50).astype('float32'),wcb,src_transform=s_.window_transform(w_),src_crs=s_.crs,dst_transform=trP,dst_crs=crs,resampling=Resampling.average)
urb=(uniform_filter(wcb,33)>=0.4)&np.isfinite(P)
q=np.nanpercentile(P[urb],[40,70,85,95]);print('urban thresholds',q)
cls=np.digitize(P,q).astype(float);cls[~np.isfinite(P)]=np.nan
cm=ListedColormap(['#fff5eb','#fdd0a2','#fd8d3c','#d94801','#7f2704']);nrm=BoundaryNorm(np.arange(-.5,5.5),5)
fig,ax=plt.subplots(figsize=(7.2,8.6))
im=ax.imshow(cls,cmap=cm,norm=nrm,extent=extP,interpolation='nearest')
rivers(ax,col='#4a90c2');labels(ax);boxes(ax,homec='#0a2a66')
ax.set_xlim(*CITY[0]);ax.set_ylim(*CITY[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);[s_.set_visible(True) for s_ in ax.spines.values()]
scalebar(ax,CITY[0][0]+500,CITY[1][0]+500,2)
ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(cm.colors,['Very low (lowest 40% of built-up land)','Low (next 30%)','Medium (next 15%)','High (next 10%)','Very high (top 5%)'])],loc='upper left',framealpha=.92,fontsize=10,title='Flood hazard, ranked against built-up land',title_fontsize=10,ncol=2) if False else ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(cm.colors,['Very low (bottom 40%)','Low (next 30%)','Medium (next 15%)','High (next 10%)','Very high (top 5%)'])],loc='upper center',bbox_to_anchor=(.5,-.01),ncol=3,frameon=False,fontsize=10,title='Flood hazard, ranked against all built-up land',title_fontsize=10.5)
ax.set_title('Where terrain says water will stand',loc='left');fig.tight_layout();fig.savefig(O+'hazard_classes.png',dpi=120);plt.close()
# class shares per box
tb={}
for n,(lat,lon) in L.items():
    x0,y0=rel([lon-0.0048],[lat-0.0045]);x1,y1=rel([lon+0.0048],[lat+0.0045])
    c0=int((x0[0]+hx-trP.c)/trP.a);c1=int((x1[0]+hx-trP.c)/trP.a);r0=int((y1[0]+hy-trP.f)/trP.e);r1=int((y0[0]+hy-trP.f)/trP.e)
    sub=cls[r0:r1,c0:c1];sub=sub[np.isfinite(sub)];tb[n]=[float(np.mean(sub==k)) for k in range(5)]
json.dump(tb,open(F+'hazard_class_shares.json','w'),indent=1);print('hazard class shares (VL..VH):',{short[k]:[round(x*100) for x in v] for k,v in tb.items()})
# class share stacked bar
fig,ax=plt.subplots(figsize=(7.2,3.8));order=sorted(tb,key=lambda n:tb[n][3]+tb[n][4])
left=np.zeros(len(order))
for k,(c,l) in enumerate(zip(cm.colors,['Very low','Low','Medium','High','Very high'])):
    v=np.array([tb[n][k]*100 for n in order]);ax.barh([short[n] for n in order],v,left=left,color=c,edgecolor='white',label=l)
    for i,(a,b) in enumerate(zip(left,v)):
        if b>=9: ax.text(a+b/2,i,f'{b:.0f}%',ha='center',va='center',fontsize=10,color='white' if k>=3 else 'black')
    left+=v
ax.set_xlim(0,100);ax.set_xlabel('Share of the locality (%)');ax.legend(ncol=5,loc='upper center',bbox_to_anchor=(.45,-.25),frameon=False,fontsize=10,handlelength=1)
for t in ax.get_yticklabels():
    if t.get_text()=='Satya Vihar': t.set_color(HOME);t.set_fontweight('bold')
ax.set_title('How much of each locality is high hazard',loc='left');fig.tight_layout();fig.savefig(O+'hazard_bars.png',dpi=120);plt.close()
# home profile (single panel, bigger)
lat0=20.3121412;lons=np.linspace(85.840,85.900,300);xs,ys=wtr('EPSG:4326',crs,list(lons),[lat0]*300)
r,c=rasterio.transform.rowcol(tr,xs,ys);prof=dmin[np.array(r),np.array(c)];d=(np.array(xs)-xs[0])/1000;hd=(hx-xs[0])/1000
fig,ax=plt.subplots(figsize=(7.2,4.2))
ax.fill_between(d,8,prof,color='#c9b79c');ax.plot(d,prof,color='#6b5b45',lw=1.2)
ax.axvline(hd,color=HOME,lw=2);ax.text(hd+.06,39,'Your home\n~18 m',color=HOME,fontsize=11,weight='bold',va='top')
ax.annotate('Canal on Satya Vihar\'s\nwest edge (~16 m)',xy=(2.4,16.3),xytext=(0.3,27),fontsize=10.5,arrowprops=dict(arrowstyle='->'))
ax.annotate('River embankment',xy=(3.55,20.5),xytext=(4.05,31),fontsize=10.5,arrowprops=dict(arrowstyle='->'))
ax.annotate('Kuakhai riverbed (~12 m)',xy=(3.95,12.3),xytext=(4.3,10),fontsize=10.5,arrowprops=dict(arrowstyle='->'))
ax.text(0.1,36.5,'Higher ground\nto the west',fontsize=10.5,color='#555')
ax.set_ylim(8,42);ax.set_xlim(0,6.3);ax.set_xlabel('Distance west → east (km)');ax.set_ylabel('Height above sea level (m)')
ax.set_title('A slice through Satya Vihar, west to east',loc='left');fig.tight_layout();fig.savefig(O+'home_profile.png',dpi=120);plt.close()
# radar map + bars
sg=json.load(open(F+'sar_grid.json'));zs=np.load(F+'sar_flood.npz');trS=Affine(*sg['transform']);flood=zs['fl']
extS=[trS.c-hx,trS.c+trS.a*flood.shape[1]-hx,trS.f+trS.e*flood.shape[0]-hy,trS.f-hy]
fig,ax=plt.subplots(figsize=(7.2,8.0))
with rasterio.open(F+'dem_utm.tif') as s: pass
ax.imshow(hs,cmap='gray',extent=ext,alpha=.9)
ax.imshow(np.ma.masked_where(~flood,flood.astype(float)),cmap=ListedColormap(['#0057e7']),extent=extS,interpolation='nearest')
rivers(ax,col='#7fb7d9',lw=.8);labels(ax);boxes(ax);spots_plot(ax)
ax.set_xlim(*CITY[0]);ax.set_ylim(*CITY[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);[s_.set_visible(True) for s_ in ax.spines.values()]
scalebar(ax,CITY[0][0]+500,CITY[1][0]+500,2)
ax.legend(handles=[Patch(color='#0057e7',label='New standing water seen by radar'),Line2D([],[],marker='v',ls='',color='#c51b1b',ms=10,label='Waterlogging reported in news')],loc='upper left',framealpha=.92,fontsize=10)
ax.set_title('Radar, morning after the 6 Aug 2026 rain',loc='left');fig.tight_layout();fig.savefig(O+'radar_map.png',dpi=120);plt.close()
sr=json.load(open(F+'sar_result.json'));bh=sr['by_hand']
fig,ax=plt.subplots(figsize=(7.2,3.9));lbl=[f'{a}–{b} m' if b<200 else f'over {a} m' for a,b,_,_ in bh]
cols=['#08306b','#2171b5','#6baed6','#9ecae1','#c6dbef','#deebf7'];v=[x[2] for x in bh]
ax.bar(lbl,v,color=cols,edgecolor='#444')
for i,x in enumerate(v): ax.text(i,x+0.4,f'{x:.1f}%' if x>=0.1 else f'{x:.2f}%',ha='center',fontsize=11)
ax.set_xlabel('Height above the nearest drain');ax.set_ylabel('Land under new water (%)');ax.set_ylim(0,22)
ax.set_title('Radar water sits on the lowest ground',loc='left');fig.tight_layout();fig.savefig(O+'radar_bars.png',dpi=120);plt.close()
print('ok')
