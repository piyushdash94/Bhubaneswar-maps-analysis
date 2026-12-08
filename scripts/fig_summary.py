import json,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
import rasterio
from rasterio.warp import transform as wtr,transform_bounds
from rasterio.windows import from_bounds
from scipy.ndimage import uniform_filter
plt.rcParams.update({'font.size':10,'axes.titleweight':'bold','axes.titlesize':11.5,'axes.spines.top':False,'axes.spines.right':False})
F='flood/';S='sv/';HOME='#d9622b';INK='#2f5d7c'
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
short={'Satya Vihar (home)':'Satya Vihar','Saheed Nagar':'Saheed Nagar','Nayapalli':'Nayapalli','Sailashree Vihar':'Sailashree Vihar','Patia':'Patia'}
sp=json.load(open(F+'spots_verified.json'))
with rasterio.open(F+'hand_min.tif') as s: hand=s.read(1);tr=s.transform;crs=s.crs
v=np.isfinite(hand);mh=uniform_filter(np.where(v,np.clip(hand,0,40),0),33)/np.maximum(uniform_filter(v.astype(float),33),1e-6)
def at(lon,lat):
    x,y=wtr('EPSG:4326',crs,[lon],[lat]);r,c=rasterio.transform.rowcol(tr,x[0],y[0]);return float(mh[r,c])
rows=[(short[n],at(lo,la),'box') for n,(la,lo) in L.items()]+[(n+(' (news)' if n in short.values() else ''),at(p['lon'],p['lat']),'spot') for n,p in sp.items()]
rows.sort(key=lambda r:r[1])
fig,ax=plt.subplots(figsize=(8.5,6.2),dpi=110)
for i,(n,val,k) in enumerate(rows):
    c=HOME if n=='Satya Vihar' else ('#c51b1b' if k=='spot' else INK)
    ax.hlines(i,0,val,color=c,alpha=.35,lw=2);ax.scatter(val,i,s=70 if n=='Satya Vihar' else 45,marker='v' if k=='spot' else 's',color=c,zorder=3)
    ax.text(val+0.3,i,f'{val:.1f} m',va='center',fontsize=8.5,color='#333')
ax.set_yticks(range(len(rows)));ax.set_yticklabels([r[0] for r in rows])
for t,(n,_,k) in zip(ax.get_yticklabels(),rows):
    if n=='Satya Vihar': t.set_color(HOME);t.set_fontweight('bold')
ax.set_xlabel('Average height above nearest drain within ~1 km (m)')
ax.set_title('Satya Vihar sits lower than every reported waterlogging spot')
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([],[],marker='s',ls='',color=INK,label='Study localities'),Line2D([],[],marker='v',ls='',color='#c51b1b',label='Localities named in waterlogging news')],frameon=False,loc='lower right')
fig.tight_layout();fig.savefig('figs/hand_rank.png',dpi=110);plt.close()
# heat dot plot
lst=json.load(open(F+'lst_summary.json'))
fig,ax=plt.subplots(figsize=(7.5,3.4),dpi=110);names=list(lst)
order=sorted(names,key=lambda n:lst[n]['overall'])
for i,n in enumerate(order):
    d=lst[n];c=HOME if 'home' in n else INK
    ax.errorbar(d['overall'],i,xerr=[[d['overall']-d['ci'][0]],[d['ci'][1]-d['overall']]],fmt='o',color=c,ms=7,capsize=3)
    ax.text(d['ci'][1]+0.04,i,f"{d['overall']:+.2f} °C",va='center',fontsize=9)
ax.axvline(0,color='#999',lw=1,ls='--');ax.set_yticks(range(len(order)));ax.set_yticklabels([short[n] for n in order])
ax.set_xlabel('Surface temperature vs same-day area median, Mar–May 2013–2026 (°C)');ax.set_title('Satya Vihar runs cooler, with no warming trend')
fig.tight_layout();fig.savefig('figs/heat.png',dpi=110);plt.close()
# green fragmentation
t=json.load(open(F+'trends_lm.json'))
fig,axs=plt.subplots(1,2,figsize=(9.5,3.6),dpi=110)
ns=list(t);x=np.arange(len(ns))
for ax,key,lab in [(axs[0],'LPI','Largest green patch (% of land)'),(axs[1],'PD','Green patches per 100 ha')]:
    e=[t[n]['lm_early'][key] for n in ns];l=[t[n]['lm_late'][key] for n in ns]
    ax.bar(x-0.18,e,0.36,color='#a9c4a0',label='2017–19');ax.bar(x+0.18,l,0.36,color=[HOME if 'home' in n else '#4f7d48' for n in ns],label='2024–26')
    ax.set_xticks(x);ax.set_xticklabels([short[n].replace(' ','\n') for n in ns],fontsize=8.5);ax.set_title(lab)
axs[0].legend(frameon=False,fontsize=8.5)
fig.suptitle('Satya Vihar\'s one big green area is breaking up',fontweight='bold',fontsize=11.5);fig.tight_layout();fig.savefig('figs/green_frag.png',dpi=110);plt.close()
print('ok',[ (r[0],round(r[1],1)) for r in rows])
