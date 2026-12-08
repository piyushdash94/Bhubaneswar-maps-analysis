"""Green-change map 2017–19 -> 2024–26 (Sentinel-2 Oct–Dec NDVI medians), wider extent incl. the Old Town."""
import json,sys,numpy as np,matplotlib
matplotlib.use('Agg');import matplotlib.pyplot as plt,matplotlib.patheffects as pe
from affine import Affine
from pyproj import Transformer
from scipy.ndimage import uniform_filter
plt.rcParams['font.family']='DejaVu Sans'
m=json.load(open('/home/claude/ndvi/meta.json'));T=Affine(*m['transform']);H,Wd=m['shape']
tr=Transformer.from_crs('EPSG:4326',m['crs'],always_xy=True)
d=np.load('/home/claude/ndvi/dchange.npy');water=np.load('/home/claude/ndvi/water.npy')
x0,y0=T*(0,0);x1,y1=T*(Wd,H)
U=lambda lo,la:tr.transform(lo,la)
def rc(x,y):
    c,r=~T*(x,y);return r,c
show=np.ma.masked_where(water|np.isnan(d),d)
fig=plt.figure(figsize=(8.2,13.2),dpi=150)
ax=fig.add_axes([0.04,0.12,0.92,0.83]);cax=fig.add_axes([0.14,0.06,0.72,0.016])
cm=plt.get_cmap('RdYlGn').copy();cm.set_bad('#dfe7ee')
im=ax.imshow(show,cmap=cm,vmin=-0.3,vmax=0.3,extent=[x0,x1,y1,y0],interpolation='nearest')
WS=lambda w=3:[pe.withStroke(linewidth=w,foreground='white')]
# light main roads
for e in json.load(open('/home/claude/basemap/major.json'))['elements']:
    h=(e.get('tags') or {}).get('highway')
    if h not in('trunk','primary','secondary'): continue
    xs,ys=zip(*[U(p['lon'],p['lat']) for p in e['geometry']])
    lw={'trunk':2.4,'primary':1.7,'secondary':1.1}[h]
    ax.plot(xs,ys,color='#333',lw=lw+1.2,alpha=.35,solid_capstyle='round',zorder=3);ax.plot(xs,ys,color='white',lw=lw,alpha=.85,solid_capstyle='round',zorder=4)
for lo,la,t,rot in [(85.8380,20.2992,'NH16',-8),(85.8738,20.2640,'NH316',84)]:
    x,y=U(lo,la);ax.text(x,y,t,fontsize=9.5,weight='bold',color='#6b3d0c',rotation=rot,ha='center',va='center',zorder=9,path_effects=WS(3))
# study boxes
boxes={'Satya Vihar (home)':(20.3121,85.8678,'T'),'Old Town':(20.2383,85.8317,'R'),'Saheed Nagar':(20.2895,85.8485,'T'),'Nayapalli':(20.2832,85.8187,'B'),'Sailashree Vihar':(20.3325,85.8090,'T'),'Patia':(20.3604,85.8248,'T')}
excl=[]
for n,(la,lo,sd) in boxes.items():
    xa,ya=U(lo-.0048,la-.0045);xb,yb=U(lo+.0048,la+.0045);home=n.startswith('Satya')
    ax.add_patch(plt.Rectangle((xa,ya),xb-xa,yb-ya,fill=False,ec='black',lw=2.4 if home else 1.6,ls='-' if home else (0,(4,2.5)),zorder=6))
    excl.append((xa,ya,xb,yb))
    lx,ly,ha,va={'R':(xb+80,yb,'left','top'),'T':(xa,yb+60,'left','bottom'),'B':(xa,ya-60,'left','top')}[sd]
    ax.text(lx,ly,n,fontsize=10.5,weight='bold' if home else 'normal',ha=ha,va=va,zorder=10,bbox=dict(fc='white',ec='none',pad=1.6,alpha=.95))
# Jaydev Vihar
x,y=U(85.8248,20.2953);ax.scatter([x],[y],s=46,c='white',edgecolors='black',linewidths=1.6,zorder=11);ax.scatter([x],[y],s=6,c='black',zorder=12)
ax.text(x+120,y+40,'Jaydev Vihar',fontsize=10,weight='bold',zorder=12,bbox=dict(fc='white',ec='none',pad=1.4,alpha=.95))
# loss share per 1 km and 500 m windows (strong loss = NDVI down by more than 0.15)
lossm=np.where(water|np.isnan(d),0,(d<-0.15)).astype(float);valid=uniform_filter((~(water|np.isnan(d))).astype(float),100)
f1=uniform_filter(lossm,100)/np.maximum(valid,1e-3);f5=uniform_filter(lossm,50)/np.maximum(uniform_filter((~(water|np.isnan(d))).astype(float),50),1e-3)
def mask_boxes(g,pad):
    g=g.copy()
    for xa,ya,xb,yb in excl:
        r0,c0=rc(xa-pad,yb+pad);r1,c1=rc(xb+pad,ya-pad);g[max(0,int(r0)):int(r1),max(0,int(c0)):int(c1)]=0
    g[:60]=0;g[-60:]=0;g[:,:60]=0;g[:,-60:]=0;g[valid<.8]=0
    return g
g=mask_boxes(f1,500);r,c=np.unravel_index(g.argmax(),g.shape);bx,by=T*(c,r)
ax.add_patch(plt.Rectangle((bx-500,by-500),1000,1000,fill=False,ec='#c00000',lw=2.8,zorder=8))
ax.text(bx-500,by-560,'Most green lost outside\nthe study boxes (%d%%)'%round(g[r,c]*100),fontsize=9.5,weight='bold',color='#c00000',va='top',zorder=12,bbox=dict(fc='white',ec='none',pad=1.4,alpha=.95))
out={'redbox':[float(by),float(bx),round(float(g[r,c])*100,1)]}
# roadside hotspots: 500 m windows within ~300 m of a trunk/primary road
rp=[]
for e in json.load(open('/home/claude/basemap/major.json'))['elements']:
    if (e.get('tags') or {}).get('highway') in('trunk','primary'): rp+=[U(p['lon'],p['lat']) for p in e['geometry']]
rp=np.array(rp);g2=mask_boxes(f5,250);rr0,cc0=rc(bx-700,by+700);rr1,cc1=rc(bx+700,by-700);g2[max(0,int(rr0)):int(rr1),max(0,int(cc0)):int(cc1)]=0
hs=[]
while len(hs)<3:
    r,c=np.unravel_index(g2.argmax(),g2.shape);x,y=T*(c,r);v=g2[r,c];g2[max(0,r-150):r+150,max(0,c-150):c+150]=0
    if np.min(np.hypot(rp[:,0]-x,rp[:,1]-y))<300: hs.append((x,y,v))
out['roadside']=[]
inv=Transformer.from_crs(m['crs'],'EPSG:4326',always_xy=True)
for x,y,v in hs:
    ax.add_patch(plt.Circle((x,y),300,fill=False,ec='#c00000',lw=2,zorder=8));lo,la=inv.transform(x,y);out['roadside'].append([round(la,4),round(lo,4),round(float(v)*100,1)])
hx=[h[0] for h in hs];hy=[h[1] for h in hs]
lx,ly=U(85.8655,20.2560);ax.text(lx,ly,'Red circles: most new\nbuilding beside NH316\nand main roads',fontsize=9.5,weight='bold',color='#c00000',ha='right',va='bottom',zorder=12,bbox=dict(fc='white',ec='none',pad=1.4,alpha=.95))
# big patches, checked against Esri imagery 2018 vs 2025
for t,la,lo in [('A',20.3215,85.8056),('B',20.2753,85.8285),('C',20.2325,85.8000),('D',20.3170,85.8085),('E',20.3241,85.8352)]:
    x,y=U(lo,la);ax.text(x,y,t,fontsize=10,weight='bold',ha='center',va='center',zorder=13,bbox=dict(boxstyle='circle,pad=0.25',fc='white',ec='black',lw=1.2))
ax.set_xlim(x0,x1);ax.set_ylim(y1,y0);ax.invert_yaxis() if y1>y0 else None
ax.set_xticks([]);ax.set_yticks([])
ax.plot([x1-2600,x1-600],[y0-700,y0-700],color='black',lw=4,zorder=12);ax.text(x1-1600,y0-550,'2 km',ha='center',fontsize=10,zorder=12,path_effects=WS())
ax.set_title('Where green turned to built, 2017–19 to 2024–26',fontsize=13.5,weight='bold',loc='left',pad=8)
cb=fig.colorbar(im,cax=cax,orientation='horizontal',ticks=[-0.3,-0.15,0,0.15,0.3]);cb.ax.tick_params(labelsize=10)
cb.set_label('Change in greenness (NDVI), Oct–Dec medians',fontsize=10.5)
cb.ax.text(0,1.6,'◀ built over / cleared',transform=cb.ax.transAxes,fontsize=10.5,weight='bold',color='#a50026',va='bottom')
cb.ax.text(1,1.6,'greener ▶',transform=cb.ax.transAxes,fontsize=10.5,weight='bold',color='#1a7837',ha='right',va='bottom')
fig.savefig('/home/claude/figs2/ndvi_change2.png',facecolor='white',bbox_inches='tight',pad_inches=0.25)
json.dump(out,open('/home/claude/ndvi/hotspots.json','w'));print(out)
