"""Shared road and place labelling for home-centred UTM maps (metres from home)."""
import json,numpy as np
import matplotlib.patheffects as pe
from rasterio.warp import transform as wtr
crs='EPSG:32645'
hx,hy=wtr('EPSG:4326',crs,[85.8677767],[20.3121412]);hx,hy=hx[0],hy[0]
def rel(lons,lats):
    x,y=wtr('EPSG:4326',crs,list(lons),list(lats));return np.array(x)-hx,np.array(y)-hy
WS=lambda w=3:[pe.withStroke(linewidth=w,foreground='white')]
MAJ=json.load(open('/home/claude/basemap/major.json'))['elements']
_cache=[]
for e in MAJ:
    h=e['tags'].get('highway')
    if h in('trunk','primary','secondary') or e['tags'].get('railway')=='rail':
        g=e['geometry'];x,y=rel([p['lon'] for p in g],[p['lat'] for p in g]);_cache.append((h or 'rail',x,y))
# places used across the report (lon,lat)
PLACES={'Patia':(85.8248,20.3604),'Chandrasekharpur':(85.8201,20.3422),'Sailashree Vihar':(85.8090,20.3325),'Mancheswar':(85.8449,20.3223),
 'Satya Vihar':(85.8678,20.3121),'Palasuni':(85.8637,20.3010),'Rasulgarh':(85.8577,20.2955),'VSS Nagar':(85.8475,20.3043),'Acharya Vihar':(85.8295,20.2956),
 'Jaydev Vihar':(85.8248,20.2953),'Saheed Nagar':(85.8485,20.2895),'Nayapalli':(85.8187,20.2832),'Unit-4':(85.8303,20.2788),'Satya Nagar':(85.8532,20.2753),
 'Rly Station':(85.8436,20.2668),'Airport':(85.8130,20.2524),'Baramunda':(85.7953,20.2731),'Khandagiri':(85.7832,20.2661),'Old Town':(85.8317,20.2383),
 'Kapileswar':(85.8287,20.2303),'Sisupalgarh':(85.8527,20.2288),'KIIT':(85.8202,20.3529),'Utkal Univ.':(85.8429,20.3029)}
def roads(ax,lw=1.0,col='#555',alpha=.55,z=6,trunk_col='#d97a2b'):
    for h,x,y in _cache:
        if h=='rail': ax.plot(x,y,color='#222',lw=lw*1.3,ls=(0,(3,2)),alpha=.6,zorder=z)
        elif h=='trunk': ax.plot(x,y,color=trunk_col,lw=lw*2.4,alpha=.85,zorder=z,solid_capstyle='round')
        elif h=='primary': ax.plot(x,y,color=col,lw=lw*1.2,alpha=alpha,zorder=z)
        else: ax.plot(x,y,color=col,lw=lw*.6,alpha=alpha*.8,zorder=z)
def places(ax,names=None,fs=9.5,skip=('Utkal Univ.','Acharya Vihar'),col='#222',z=12,dot=True):
    for n,(lo,la) in PLACES.items():
        if (names and n not in names) or n in skip: continue
        x,y=rel([lo],[la])
        if dot: ax.scatter(x,y,s=10,c=col,zorder=z,lw=0)
        ax.text(x[0]+120,y[0]+60,n,fontsize=fs,color=col,zorder=z,path_effects=WS(3.2 if fs>10.5 else 2.6),weight='semibold' if fs>10.5 else 'normal')
def road_names(ax,fs=9.5,col='#7a3d0c'):
    for lo,la,t,rot in [(85.8440,20.2990,'NH16',-3),(85.8790,20.3300,'NH16',70),(85.8722,20.2540,'NH316',86),(85.8411,20.2560,'Lewis Rd',90),(85.8212,20.3130,'Nandankanan Rd',86),(85.8130,20.3430,'Infocity Rd',0)]:
        x,y=rel([lo],[la]);ax.text(x[0],y[0],t,fontsize=fs,color=col,rotation=rot,ha='center',va='center',weight='bold',zorder=12,path_effects=WS(3))

def place_labels_noverlap(ax,items,fixed_texts=(),obstacles_xy=(),fs=11.5,pad=3):
    """items: list of (x,y,text). Greedy placement around each point, avoiding overlaps;
    draws a leader line when the label sits away from its point."""
    fig=ax.figure;fig.canvas.draw();r=fig.canvas.get_renderer()
    taken=[t.get_window_extent(r).expanded(1.04,1.1) for t in fixed_texts]
    for (ox,oy) in obstacles_xy:
        px,py=ax.transData.transform((ox,oy));from matplotlib.transforms import Bbox
        taken.append(Bbox([[px-9,py-9],[px+9,py+9]]))
    axbb=ax.get_window_extent(r)
    import math
    dirs=[(1,.3),(1,-.6),(-1,.3),(-1,-.6),(0,1),(0,-1),(1,1),(-1,1),(1,-1.3),(-1,-1.3)]
    for x,y,s in items:
        ax.scatter([x],[y],s=14,c='#222',zorder=12,lw=0)
        px,py=ax.transData.transform((x,y))
        from matplotlib.transforms import Bbox
        taken.append(Bbox([[px-4,py-4],[px+4,py+4]]))
        done=False
        for rad in (180,420,700,1000,1350,1700):
            for dx,dy in dirs:
                n=math.hypot(dx,dy);tx,ty=x+dx/n*rad,y+dy/n*rad
                ha='left' if dx>0 else ('right' if dx<0 else 'center');va='bottom' if dy>0.5 else ('top' if dy<-0.9 else 'center')
                t=ax.text(tx,ty,s,fontsize=fs,ha=ha,va=va,zorder=13,weight='bold',color='#1a1a1a',path_effects=WS(3.2))
                bb=t.get_window_extent(r).expanded(1.0,1.0).padded(pad)
                inside=axbb.x0<bb.x0 and bb.x1<axbb.x1 and axbb.y0<bb.y0 and bb.y1<axbb.y1
                if inside and not any(bb.overlaps(o) for o in taken):
                    taken.append(bb)
                    if rad>180: ax.plot([x,tx],[y,ty],color='#222',lw=.9,zorder=12.5)
                    done=True;break
                t.remove()
            if done: break
        if not done: ax.text(x,y,s,fontsize=fs,zorder=13,weight='bold',path_effects=WS(3.2))
    return taken
