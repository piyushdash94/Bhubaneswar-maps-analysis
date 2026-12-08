import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from rasterio.transform import Affine
from rasterio.warp import transform as wtr
from matplotlib.lines import Line2D
plt.rcParams.update({'font.size':10,'axes.titleweight':'bold','axes.titlesize':11.5,'axes.spines.top':False,'axes.spines.right':False})
F='flood/';HOME='#d9622b';INK='#2f5d7c'
m=json.load(open(F+'model_terrain.json'));short={'Satya Vihar (home)':'Satya Vihar','Saheed Nagar':'Saheed Nagar','Nayapalli':'Nayapalli','Sailashree Vihar':'Sailashree Vihar','Patia':'Patia'}
# stage-area
fig,ax=plt.subplots(figsize=(7.8,4.2),dpi=110)
for n,st in m['stage'].items():
    hs=[float(k) for k in st];v=[st[k]*100 for k in st];c=HOME if 'home' in n else None
    ax.plot([0]+hs,[0]+v,marker='o',ms=4,lw=3 if 'home' in n else 1.6,color=c,label=short[n])
    ax.text(5.08,v[-1],short[n],va='center',fontsize=9,color=c if c else ax.lines[-1].get_color(),weight='bold' if c else 'normal')
ax.axvspan(0,1,color='#2b8cbe',alpha=.06);ax.set_xlim(0,6.2);ax.set_ylim(0,100)
ax.set_xlabel('Water level above the nearest drain (m)');ax.set_ylabel('Share of locality below that level (%)')
ax.set_title('How much of each locality lies within reach of a rising drain')
fig.tight_layout();fig.savefig('figs/stage_area.png',dpi=110);plt.close()
# model + projects map around home
z=np.load(F+'model_terrain.npz');P=z['P'];tr=Affine(*z['tr']);crs=str(z['crs'])
with rasterio.open(F+'hand_min.tif') as s: pass
ww=json.load(open(F+'ww.json'))['elements'];pp=json.load(open(F+'project_points.json'))
ext=[tr.c,tr.c+tr.a*P.shape[1],tr.f+tr.e*P.shape[0],tr.f]
def xy(lon,lat): x,y=wtr('EPSG:4326',crs,[lon],[lat]);return x[0],y[0]
fig,axs=plt.subplots(1,2,figsize=(13,6.4),dpi=110)
for k,ax in enumerate(axs):
    im=ax.imshow(np.log10(np.clip(P,1e-5,0.2)),cmap='magma_r',vmin=-4,vmax=-0.7,extent=ext)
    for e in ww:
        xs,ys=wtr('EPSG:4326',crs,[p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']]);nm=(e['tags'].get('name') or '')
        ax.plot(xs,ys,color='#1a9fff' if 'Gangua' in nm else '#7fb7d9',lw=2.2 if 'Gangua' in nm else 0.8,zorder=3)
    L=json.load(open('sv/localities.json'))
    for n,(lat,lon) in L.items():
        if n=='VSS Nagar': continue
        x0,y0=xy(lon-0.0048,lat-0.0045);x1,y1=xy(lon+0.0048,lat+0.0045)
        ax.add_patch(plt.Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec=HOME if 'home' in n else 'white',lw=2.2 if 'home' in n else 1.2,zorder=4))
        if k==0: ax.text(x0,y1+120,short[n],color='black',fontsize=8.5,bbox=dict(fc='white',ec='none',alpha=.85,pad=1),zorder=6)
    ax.set_xticks([]);ax.set_yticks([])
axs[0].set_title('Terrain-implied flood hazard (model trained on radar water)')
hx,hy=xy(85.8677767,20.3121412)
ax=axs[1];ax.set_xlim(hx-2600,hx+2600);ax.set_ylim(hy-2600,hy+2200);ax.scatter(hx,hy,marker='*',s=180,c='#ffcc00',edgecolor='black',zorder=8)
proj=[('Palasuni bridge over the Gangua: 4→6 lanes (target Jan 2027)',20.3002,85.8648,'s'),('Palasuni–Rasulgarh skywalk (started Jul 2026)',20.2978,85.8612,'^'),('Naharkanta: drainage master-plan priority area',20.3218,85.8790,'D')]
for lab,la,lo,mk in proj:
    x,y=xy(lo,la);ax.scatter(x,y,marker=mk,s=90,c='#00c2a8',edgecolor='black',zorder=9)
x0,y0=xy(85.8612,20.2954);x1,y1=xy(85.8648,20.3002);ax.plot([x0,x1],[y0,y1],color='#00c2a8',lw=3,zorder=7)
ax.set_title('Projects near your home')
ax.legend(handles=[Line2D([],[],marker=mk,ls='',color='#00c2a8',markeredgecolor='black',label=lab) for lab,_,_,mk in proj]+[Line2D([],[],color='#1a9fff',lw=2.2,label='Gangua nullah (8,736-crore rejuvenation)'),Line2D([],[],marker='*',ls='',color='#ffcc00',markeredgecolor='black',ms=12,label='Your home')],loc='lower left',fontsize=8,framealpha=.9)
cb=fig.colorbar(im,ax=axs,shrink=.75,pad=.01);cb.set_ticks([-4,-3,-2,-1]);cb.set_ticklabels(['0.01%','0.1%','1%','10%']);cb.set_label('Modelled chance a cell held new water on 7 Aug 2026 (relative index)')
fig.savefig('figs/projects_model.png',dpi=110,bbox_inches='tight');plt.close()
print('ok')
