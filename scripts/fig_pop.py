import json,numpy as np,rasterio,matplotlib,sys;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import matplotlib.patheffects as pe
sys.path.insert(0,'/home/claude/scripts');import maplabels as ML
plt.rcParams.update({'font.size':12,'axes.titlesize':14,'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False})
HOME='#d9622b';INK='#2f5d7c';O='/home/claude/figs2/'
cy=[1951,1961,1971,1981,1991,2001,2011];cp=[16512,38211,105491,219211,411542,648032,837737]
wp=json.load(open('/home/claude/pop/bmc_pop.json'));wy=[int(k) for k in wp];wv=[wp[k] for k in wp]
base,b2040=885363,1372000
r=(b2040/base)**(1/29)-1
py=np.arange(2011,2041);pv=base*(1+r)**(py-2011)
out={'census':dict(zip(cy,cp)),'cdp_rate':r,'cdp_2026':float(base*(1+r)**15),'worldpop_bmc':wp}
# ---- A: growth chart
fig,ax=plt.subplots(figsize=(8.6,5.4),dpi=130)
ax.fill_between(cy,0,np.array(cp)/1e5,color='#c9dbe8',alpha=.7,zorder=1)
ax.plot(cy,np.array(cp)/1e5,'-o',color=INK,lw=2.6,ms=7,zorder=4,label='Census count (city)')
for i in range(1,len(cy)):
    g=(cp[i]/cp[i-1]-1)*100
    ax.text(cy[i]-5,(cp[i]+cp[i-1])/2e5+0.35,f'+{g:.0f}%',ha='center',fontsize=10.5,color='#3c6e8f',zorder=5,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
ax.plot(py,pv/1e5,'--',color=HOME,lw=2.4,zorder=3,label='Draft 2040 plan projection (municipal area)')
ax.scatter(wy,np.array(wv)/1e5,marker='D',s=55,color='#7a7a7a',zorder=4,label='Satellite-based estimate (WorldPop, model)')
ax.axvline(2027.2,color='#555',lw=1.2,ls=':');ax.text(2026.4,2.0,'Census 2027:\nfirst count\nsince 2011',ha='right',fontsize=10.5,color='#333')
ax.annotate('13.7 lakh\nby 2040',xy=(2040,b2040/1e5),xytext=(2031.5,15.6),fontsize=11,color=HOME,weight='bold',arrowprops=dict(arrowstyle='->',color=HOME))
ax.text(1952,10.6,'Growth per decade is slowing:\nfrom +131% in the 1950s to +29%\nin the 2000s. A maturing city.',fontsize=11,color='#333',va='top')
ax.text(1951,1.3,'1951: 16,512',fontsize=10.5,color=INK);ax.text(2007,9.4,'2011: 8.4 lakh',fontsize=10.5,color=INK,ha='right')
ax.set_xlim(1948,2042);ax.set_ylim(0,17);ax.set_ylabel('People (lakh; 10 lakh = 1 million)')
ax.legend(loc='upper left',frameon=False,fontsize=10.5)
ax.set_title('Bhubaneswar: from 16,000 people to over a million',loc='left')
fig.tight_layout();fig.savefig(O+'pop_growth.png');plt.close()
# ---- B: density map 2025
with rasterio.open('/home/claude/pop/bbsr_2025.tif') as s:
    a=s.read(1);t=s.transform
W,S_,E,N=85.744,20.218,85.931,20.378
c0=int((W-t.c)/t.a);c1=int((E-t.c)/t.a);r0=int((N-t.f)/t.e);r1=int((S_-t.f)/t.e)
sub=a[r0:r1,c0:c1].astype(float)
lo0=t.c+c0*t.a;lo1=t.c+c1*t.a;la0=t.f+r0*t.e;la1=t.f+r1*t.e
x0,y0=ML.rel([lo0],[la1]);x1,y1=ML.rel([lo1],[la0])
sub=np.where(sub<=0,np.nan,sub)
from matplotlib.colors import LogNorm
fig=plt.figure(figsize=(9.6,17.4),dpi=130);gs=fig.add_gridspec(5,1,height_ratios=[10.4,.55,.32,1.35,3.9],hspace=0,left=0.01,right=0.99)
ax=fig.add_subplot(gs[0]);cax=fig.add_subplot(gs[2]);ax.set_facecolor('#f4f1ea')
from matplotlib.colors import ListedColormap as LC,BoundaryNorm
from rasterio.windows import from_bounds as _fb
BND=[1,10,25,50,75,100,125,150,250];CM=LC(['#1a9850','#66bd63','#a6d96a','#e6f598','#fee08b','#fdae61','#f46d43','#a50026'])
sub=np.where(sub<1,np.nan,sub)
im=ax.imshow(sub,cmap=CM,norm=BoundaryNorm(BND,CM.N),extent=[x0[0],x1[0],y0[0],y1[0]],interpolation='nearest',alpha=.92,zorder=1)
for e in json.load(open('/home/claude/flood/ww.json'))['elements']:
    k=e['tags'].get('waterway')
    if k in('river','canal'):
        x,y=ML.rel([p['lon'] for p in e['geometry']],[p['lat'] for p in e['geometry']]);ax.plot(x,y,color='#2166ac',lw=2 if k=='river' else 1,zorder=3)
ML.roads(ax,lw=.9,col='#444',alpha=.45,z=4,trunk_col='#222')
def boxpop(la,lo):
    w=_fb(lo-.0048,la-.0045,lo+.0048,la+.0045,transform=t).round_offsets().round_lengths();return float(a[w.row_off:w.row_off+w.height,w.col_off:w.col_off+w.width].clip(0).sum())
boxes=[('Satya Vihar',20.3121,85.8678,'study'),('Old Town',20.2383,85.8317,'study'),('Saheed Nagar',20.2895,85.8485,'study'),('Nayapalli',20.2832,85.8187,'study'),('Sailashree Vihar',20.3325,85.8090,'study'),('Patia',20.3604,85.8248,'study'),
       ('Khandagiri',20.2661,85.7832,'ref'),('Sisupalgarh',20.2288,85.8527,'ref'),('Benupur',20.2806,85.9045,'ref'),('Kalyanpur',20.3733,85.8639,'ref'),
       ('Laxmisagar',20.2685,85.8485,'hot'),('Badagada',20.2490,85.8505,'hot')]
vals={n:boxpop(la,lo) for n,la,lo,k in boxes}
fixed=[];obs=[]
side={'Nayapalli':'L','Benupur':'B','Khandagiri':'B','Kalyanpur':'B','Sisupalgarh':'R','Laxmisagar':'L','Badagada':'R'}
for n,la,lo,k in boxes:
    bx0,by0=ML.rel([lo-.0048],[la-.0045]);bx1,by1=ML.rel([lo+.0048],[la+.0045]);h=n=='Satya Vihar';ref=k=='ref';hot=k=='hot'
    ax.add_patch(plt.Rectangle((bx0[0],by0[0]),bx1[0]-bx0[0],by1[0]-by0[0],fill=False,ec='#0b5d1e' if ref else ('#111'),ls='--' if ref else (':' if hot else '-'),lw=4 if h else (2.2),zorder=8,path_effects=[pe.withStroke(linewidth=7 if h else 4.5,foreground='white')]))
    sd=side.get(n,'R')
    lx,ly,ha_,va_={'R':(bx1[0]+120,by1[0]-40,'left','top'),'RB':(bx1[0]+120,by0[0]+60,'left','top'),'L':(bx0[0]-120,by1[0]-40,'right','top'),'B':(bx0[0]+(bx1[0]-bx0[0])/2,by0[0]-120,'center','top')}[sd]
    fixed.append(ax.text(lx,ly,f"{n}\n~{vals[n]/1000:.1f}k people",ha=ha_,va=va_,fontsize=12.5,weight='bold' if (h or hot) else 'normal',style='italic' if ref else 'normal',color=HOME if h else ('#0b5d1e' if ref else ('#a50026' if hot else '#111')),zorder=9,bbox=dict(fc='white',ec='none',alpha=.92,pad=1.8)))
    obs+=[(bx0[0]+i_*(bx1[0]-bx0[0])/3,by0[0]+j_*(by1[0]-by0[0])/3) for i_ in range(4) for j_ in range(4)]
for lo,la,tt,rot in [(85.8728,20.2665,'NH316',86),(85.8790,20.3300,'NH16',70)]:
    xx,yy=ML.rel([lo],[la]);fixed.append(ax.text(xx[0],yy[0],tt,fontsize=11,color='#222',rotation=rot,ha='center',va='center',weight='bold',zorder=12,path_effects=[pe.withStroke(linewidth=3.2,foreground='white')]))
xa,ya=ML.rel([W],[S_]);xb,yb=ML.rel([E],[N]);ax.set_xlim(xa[0],xb[0]);ax.set_ylim(ya[0],yb[0]);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
for s_ in ax.spines.values(): s_.set_visible(True)
ax.plot([xa[0]+600,xa[0]+2600],[ya[0]+600]*2,color='black',lw=4);fixed.append(ax.text(xa[0]+1600,ya[0]+800,'2 km',ha='center',fontsize=11))
skipn={n for n,_,_,_ in boxes}|{'Unit-4','Rly Station','Satya Nagar'}
items=[(ML.rel([lo],[la])[0][0],ML.rel([lo],[la])[1][0],n) for n,(lo,la) in ML.PLACES.items() if n not in skipn]
ML.place_labels_noverlap(ax,items,fixed_texts=fixed,obstacles_xy=obs,fs=11)
cb=fig.colorbar(im,cax=cax,orientation='horizontal',ticks=BND,spacing='uniform');cb.set_ticklabels(['1','10','25','50','75','100','125','150','190+']);cb.set_label('People per hectare (one 100 m × 100 m square), 2025 model',fontsize=12)
cb.ax.text(0,1.25,'◀ Green: open, thinly settled',transform=cb.ax.transAxes,fontsize=12,weight='bold',color='#1a7837',va='bottom')
cb.ax.text(1,1.25,'Red: most crowded ▶',transform=cb.ax.transAxes,fontsize=12,weight='bold',color='#a50026',ha='right',va='bottom')
ax.set_title('Where people live, 2025 estimate',loc='left',fontsize=16)
# ranking bar chart
bx=fig.add_subplot(gs[4].subgridspec(1,2,width_ratios=[.2,.8],wspace=0)[1]);order=sorted(vals,key=vals.get)
KD=dict((b[0],b[3]) for b in boxes);cols=[HOME if n=='Satya Vihar' else {'ref':'#1a9850','hot':'#a50026'}.get(KD[n],'#5b6b7a') for n in order]
bx.barh(range(len(order)),[vals[n] for n in order],color=cols)
for i_,n in enumerate(order): bx.text(vals[n]+200,i_,f'{vals[n]/1000:.1f}k',va='center',fontsize=11.5,color=cols[i_],weight='bold' if n=='Satya Vihar' else 'normal')
bx.set_yticks(range(len(order)));bx.set_yticklabels(order,fontsize=11.5)
for lab in bx.get_yticklabels():
    if lab.get_text()=='Satya Vihar': lab.set_color(HOME);lab.set_fontweight('bold')
bx.set_xlim(0,max(vals.values())*1.15);bx.set_xlabel('People in each 1 km² box, 2025 (modelled)',fontsize=12)
bx.legend(handles=[Patch(color='#1a9850',label='Lower-density places, for comparison'),Patch(color='#5b6b7a',label='Areas compared in this report'),Patch(color='#a50026',label='Dense hotspots, for comparison'),Patch(color=HOME,label='Satya Vihar')],loc='lower right',frameon=False,fontsize=10.5)
bx.set_title('From village edge to dense core',loc='left',fontsize=14)
fig.savefig(O+'pop_density.png',bbox_inches='tight',pad_inches=.15);plt.close()
json.dump(vals,open('/home/claude/pop/density_boxes.json','w'),indent=1)
bp=json.load(open('/home/claude/pop/box_pop.json'))
# ---- C: people per box
order=['Satya Vihar','Old Town','Patia','Nayapalli','Saheed Nagar','Sailashree Vihar']
fig,ax=plt.subplots(figsize=(8.2,4.4),dpi=130)
for i,n in enumerate(order[::-1]):
    v15,v25,v30=bp['2015'][n],bp['2025'][n],bp['2030'][n];h=n=='Satya Vihar'
    ax.plot([v15,v30],[i,i],color='#bbb',lw=3,zorder=1)
    ax.scatter(v15,i,s=60,color='white',edgecolor=HOME if h else INK,lw=2,zorder=3)
    ax.scatter(v25,i,s=110,color=HOME if h else INK,zorder=4)
    ax.scatter(v30,i,s=60,marker='>',color=HOME if h else INK,alpha=.6,zorder=3)
    ax.text(v30+300,i,f'{v25/1000:.1f}k',va='center',fontsize=11,color=HOME if h else '#333',weight='bold' if h else 'normal')
ax.set_yticks(range(len(order)));ax.set_yticklabels(order[::-1])
for lab in ax.get_yticklabels():
    if lab.get_text()=='Satya Vihar': lab.set_color(HOME);lab.set_fontweight('bold')
ax.set_xlim(9000,21500);ax.set_xlabel('People in the 1 km² box (modelled)')
ax.legend(handles=[Line2D([],[],marker='o',ls='',mfc='white',mec=INK,mew=2,ms=8,label='2015'),Line2D([],[],marker='o',ls='',color=INK,ms=10,label='2025'),Line2D([],[],marker='>',ls='',color=INK,alpha=.6,ms=8,label='2030 projection')],loc='upper center',bbox_to_anchor=(.5,-.2),frameon=False,ncol=3,fontsize=10.5)
ax.set_title('Satya Vihar has the most room to grow',loc='left')
fig.tight_layout();fig.savefig(O+'pop_boxes.png');plt.close()
json.dump(out,open('/home/claude/pop/pop_summary.json','w'),indent=1);print(out['cdp_2026'],r)
