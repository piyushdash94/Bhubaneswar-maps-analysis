import json,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from rasterio.transform import Affine
from rasterio.warp import transform as wtr
from matplotlib.lines import Line2D
F='flood/';HOME='#d9622b';crs='EPSG:32645'
z=np.load(F+'model_terrain.npz');P=z['P'];tr=Affine(*z['tr'])
hx,hy=wtr('EPSG:4326',crs,[85.8677767],[20.3121412]);hx,hy=hx[0],hy[0]
ext=[tr.c-hx,tr.c+tr.a*P.shape[1]-hx,tr.f+tr.e*P.shape[0]-hy,tr.f-hy]
def rel(lon,lat):
    x,y=wtr('EPSG:4326',crs,list(np.atleast_1d(lon)),list(np.atleast_1d(lat)));return np.array(x)-hx,np.array(y)-hy
ww=json.load(open(F+'ww.json'))['elements']
L={k:v for k,v in json.load(open('sv/localities.json')).items() if k!='VSS Nagar'}
short={'Satya Vihar (home)':'Satya Vihar','Saheed Nagar':'Saheed Nagar','Nayapalli':'Nayapalli','Sailashree Vihar':'Sailashree Vihar','Patia':'Patia'}
def base(ax,lim):
    im=ax.imshow(np.log10(np.clip(P,1e-5,0.2)),cmap='magma_r',vmin=-4,vmax=-0.7,extent=ext,interpolation='nearest')
    for e in ww:
        x,y=rel([p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']]);k=e['tags'].get('waterway')
        ax.plot(x,y,color='#1a9fff' if k in('canal','drain') else '#7fb7d9',lw=1.6 if k in('canal','drain') else 1.0,zorder=3)
    for n,(lat,lon) in L.items():
        x0,y0=rel(lon-0.0048,lat-0.0045);x1,y1=rel(lon+0.0048,lat+0.0045)
        ax.add_patch(plt.Rectangle((x0[0],y0[0]),x1[0]-x0[0],y1[0]-y0[0],fill=False,ec=HOME if 'home' in n else 'white',lw=2.4 if 'home' in n else 1.4,zorder=4))
    ax.set_xlim(*lim[0]);ax.set_ylim(*lim[1]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
    return im
# city panel
fig,ax=plt.subplots(figsize=(7,7.6),dpi=110)
im=base(ax,((ext[0],ext[1]),(ext[2],ext[3])))
for n,(lat,lon) in L.items():
    x,y=rel(lon-0.0048,lat+0.0045);ax.text(x[0],y[0]+150,short[n],fontsize=9,weight='bold' if 'home' in n else 'normal',bbox=dict(fc='white',ec='none',alpha=.85,pad=1),zorder=6)
cb=fig.colorbar(im,ax=ax,shrink=.7,pad=.02);cb.set_ticks([-4,-3,-2,-1]);cb.set_ticklabels(['0.01%','0.1%','1%','10%']);cb.set_label('Terrain-implied flood hazard (relative index)')
ax.set_title('Where terrain says water will stand',fontweight='bold')
fig.tight_layout();fig.savefig('figs/hazard_city.png',dpi=110);plt.close()
# near-home projects panel
fig,ax=plt.subplots(figsize=(7.6,7.2),dpi=110)
im=base(ax,((-2600,2600),(-2400,2400)))
ax.scatter(0,0,marker='*',s=220,c='#ffcc00',edgecolor='black',zorder=9)
proj=[('Palasuni bridge on NH16 over the canal: 4→6 lanes (target Jan 2027)',20.3010,85.8637,'s'),('Naharkanta: drainage master-plan priority area',20.3218,85.8790,'D')]
for lab,la,lo,mk in proj:
    x,y=rel(lo,la);ax.scatter(x,y,marker=mk,s=110,c='#00c2a8',edgecolor='black',zorder=9)
x,y=rel([85.8579,85.8637],[20.2954,20.3010]);ax.plot(x,y,color='#00c2a8',lw=4,zorder=8,solid_capstyle='round')
x,y=rel(85.8628,20.3150);ax.annotate('canal mapped as "Gangua Canal"',xy=(x[0],y[0]),xytext=(x[0]-2000,y[0]+900),fontsize=8.5,color='white',arrowprops=dict(arrowstyle='->',color='white'),bbox=dict(fc='#1a4f7a',ec='none',pad=2))
x,y=rel(85.8735,20.3150);ax.text(x[0]+60,y[0],'Kuakhai',rotation=-62,color='#1a4f7a',fontsize=9,weight='bold')
ax.legend(handles=[Line2D([],[],marker='s',ls='',color='#00c2a8',markeredgecolor='black',label='Palasuni bridge widening, NH16 (target Jan 2027)'),Line2D([],[],color='#00c2a8',lw=4,label='Palasuni–Rasulgarh skywalk (started Jul 2026)'),Line2D([],[],marker='D',ls='',color='#00c2a8',markeredgecolor='black',label='Naharkanta drainage priority area (across the Kuakhai)'),Line2D([],[],color='#1a9fff',lw=1.6,label='Canals and drains (OSM)'),Line2D([],[],marker='*',ls='',color='#ffcc00',markeredgecolor='black',ms=12,label='Your home')],
          loc='upper center',bbox_to_anchor=(0.5,-0.01),ncol=1,fontsize=8.5,frameon=False)
ax.set_title('Projects within 3 km of your home',fontweight='bold')
fig.tight_layout();fig.savefig('figs/projects_home.png',dpi=110,bbox_inches='tight');plt.close()
print('ok')
