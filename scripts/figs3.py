import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from rasterio.warp import transform as wtr,transform_bounds
from scipy.ndimage import uniform_filter
plt.rcParams.update({'font.size':12,'axes.titlesize':14,'axes.titleweight':'bold','axes.labelsize':12,'xtick.labelsize':11.5,'ytick.labelsize':11.5,'axes.spines.top':False,'axes.spines.right':False})
F='flood/';S='sv/';O='figs2/';HOME='#d9622b';INK='#2f5d7c'
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
short={'Satya Vihar (home)':'Satya Vihar','Saheed Nagar':'Saheed Nagar','Nayapalli':'Nayapalli','Sailashree Vihar':'Sailashree Vihar','Patia':'Patia','Old Town':'Old Town'}
col={'Satya Vihar (home)':HOME,'Patia':'#8a7fb5','Nayapalli':'#5f9e8f','Saheed Nagar':'#5b7fa6','Sailashree Vihar':'#2f5d7c','Old Town':'#b08d1a'}
# 1 rank of height above drain
sp=json.load(open(F+'spots_verified.json'))
with rasterio.open(F+'hand_min.tif') as s: hand=s.read(1);tr=s.transform;crs=s.crs
v=np.isfinite(hand);mh=uniform_filter(np.where(v,np.clip(hand,0,40),0),33)/np.maximum(uniform_filter(v.astype(float),33),1e-6)
def at(lon,lat): x,y=wtr('EPSG:4326',crs,[lon],[lat]);r,c=rasterio.transform.rowcol(tr,x[0],y[0]);return float(mh[r,c])
rows=[(short[n],at(lo,la),'box') for n,(la,lo) in L.items()]+[(n+(' (news)' if n in short.values() else ''),at(p['lon'],p['lat']),'spot') for n,p in sp.items()]
rows.sort(key=lambda r:r[1])
fig,ax=plt.subplots(figsize=(7.2,7.4))
for i,(n,val,k) in enumerate(rows):
    c=HOME if n=='Satya Vihar' else ('#c51b1b' if k=='spot' else INK)
    ax.hlines(i,0,val,color=c,alpha=.35,lw=3);ax.scatter(val,i,s=110 if n=='Satya Vihar' else 60,marker='v' if k=='spot' else 's',color=c,zorder=3)
    ax.text(val+0.35,i,f'{val:.1f} m',va='center',fontsize=11)
ax.set_yticks(range(len(rows)));ax.set_yticklabels([r[0] for r in rows])
for t,(n,_,k) in zip(ax.get_yticklabels(),rows):
    if n=='Satya Vihar': t.set_color(HOME);t.set_fontweight('bold')
ax.set_xlim(0,19);ax.set_xlabel('Average height above the nearest drain (m)')
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([],[],marker='s',ls='',color=INK,label='Localities we compared'),Line2D([],[],marker='v',ls='',color='#c51b1b',label='Places named in waterlogging news')],frameon=False,loc='lower right',fontsize=11)
ax.set_title('Satya Vihar sits lowest of all 16 places',loc='left');fig.tight_layout();fig.savefig(O+'hand_rank.png',dpi=120);plt.close()
# 2 heat
lst=json.load(open(F+'lst_summary.json'));order=sorted(lst,key=lambda n:lst[n]['overall'])
fig,ax=plt.subplots(figsize=(7.2,3.9))
for i,n in enumerate(order):
    d=lst[n];c=HOME if 'home' in n else INK
    ax.errorbar(d['overall'],i,xerr=[[d['overall']-d['ci'][0]],[d['ci'][1]-d['overall']]],fmt='o',color=c,ms=9,capsize=4,lw=2)
    ax.text(d['ci'][1]+0.05,i,f"{d['overall']:+.1f} °C",va='center',fontsize=11.5,color=c,weight='bold' if 'home' in n else 'normal')
ax.axvline(0,color='#999',lw=1,ls='--');ax.text(0.02,len(order)-.45,'city average',fontsize=10,color='#777')
ax.set_yticks(range(len(order)));ax.set_yticklabels([short[n] for n in order]);ax.set_xlim(-1.3,0.95)
ax.set_xlabel('Ground temperature vs city average, March–May (°C)');ax.set_title('Satya Vihar runs cooler than the city',loc='left')
fig.tight_layout();fig.savefig(O+'heat.png',dpi=120);plt.close()
# 3 green dumbbell
t=json.load(open(F+'trends_lm.json'));ns=sorted(t,key=lambda n:t[n]['lm_late']['LPI'])
fig,ax=plt.subplots(figsize=(7.2,3.9))
for i,n in enumerate(ns):
    a,b=t[n]['lm_early']['LPI'],t[n]['lm_late']['LPI'];c=HOME if 'home' in n else INK
    ax.plot([a,b],[i,i],color=c,lw=3,alpha=.5);ax.scatter(a,i,s=70,facecolor='white',edgecolor=c,lw=2,zorder=3);ax.scatter(b,i,s=80,color=c,zorder=3)
    ax.text(max(a,b)+1.2,i,f'{a:.0f}% → {b:.0f}%',va='center',fontsize=11,color=c,weight='bold' if 'home' in n else 'normal')
ax.set_yticks(range(len(ns)));ax.set_yticklabels([short[n] for n in ns]);ax.set_xlim(0,62)
ax.set_xlabel('Biggest single green area, as % of the locality');ax.set_title('Satya Vihar\'s main green area is shrinking',loc='left')
ax.legend(handles=[Line2D([],[],marker='o',ls='',mfc='white',mec='#555',label='2017–19'),Line2D([],[],marker='o',ls='',color='#555',label='2024–26')],frameon=False,loc='lower right')
fig.tight_layout();fig.savefig(O+'green.png',dpi=120);plt.close()
# 4 landsat gap
g=json.load(open(F+'landsat_gap.json'));ys=[a for a,b in g['gap']];vs=[b*100 for a,b in g['gap']]
fig,ax=plt.subplots(figsize=(7.2,4.0))
ax.bar(ys,vs,color='#e8b79c',width=.8)
per={'2000–04':(2000,2004),'2005–10':(2005,2010),'2011–16':(2011,2016),'2017–21':(2017,2021),'2022–26':(2022,2026)}
for lab,(a,b) in per.items():
    m=np.mean([v for y,v in zip(ys,vs) if a<=y<=b]);ax.hlines(m,a-.4,b+.4,color=HOME,lw=3.5);ax.text((a+b)/2,m-4.5,f'{m:.0f}',ha='center',fontsize=12,color=HOME,weight='bold')
ax.axhline(0,color='#333',lw=1.2);ax.set_ylim(-48,6);ax.set_ylabel('Points less built-up')
ax.text(2000,2.2,'0 = as built-up as the planned colonies',fontsize=10.5,color='#444')
ax.set_title('Satya Vihar has been catching up since 2000',loc='left');fig.tight_layout();fig.savefig(O+'long_gap.png',dpi=120);plt.close()
# 5 stage curve
m=json.load(open(F+'model_terrain.json'))
fig,ax=plt.subplots(figsize=(7.2,4.6))
lab_y=[]
for n,st in sorted(m['stage'].items(),key=lambda kv:-kv[1]['2']):
    hs=[0]+[float(k) for k in st];v=[0]+[st[k]*100 for k in st];c=col[n]
    ax.plot(hs,v,marker='o',ms=5,lw=3.5 if 'home' in n else 2,color=c)
    y=v[-1];
    while any(abs(y-yy)<5 for yy in lab_y): y-=5
    lab_y.append(y);ax.text(5.12,y,f"{short[n]}",va='center',fontsize=11,color=c,weight='bold' if 'home' in n else 'normal')
st=m['stage']['Satya Vihar (home)']
ax.annotate(f"2 m: {st['2']*100:.0f}% of Satya Vihar",xy=(2,st['2']*100),xytext=(2.4,60),fontsize=11,color=HOME,arrowprops=dict(arrowstyle='->',color=HOME))
ax.annotate(f"1 m: {st['1']*100:.0f}%",xy=(1,st['1']*100),xytext=(1.2,8),fontsize=11,color=HOME,arrowprops=dict(arrowstyle='->',color=HOME))
ax.set_xlim(0,6.4);ax.set_ylim(0,102);ax.set_xlabel('If drain water rises this high (m)…');ax.set_ylabel('…this share is reached (%)')
ax.set_title('How much each locality a rising drain would reach',loc='left');fig.tight_layout();fig.savefig(O+'stage.png',dpi=120);plt.close()
print('ok')
