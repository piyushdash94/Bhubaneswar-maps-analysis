import json,numpy as np,rasterio,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from rasterio.transform import Affine
from rasterio.warp import reproject,Resampling,transform as wtr,transform_bounds
from rasterio.windows import from_bounds
from scipy.ndimage import median_filter,label
from skimage.filters import threshold_otsu
F='flood/';S='sv/'
g=json.load(open(F+'sar_grid.json'));tr=Affine(*g['transform']);crs=g['crs'];z=np.load(F+'sar_vh.npz')
d=lambda k:median_filter(z[k],size=5)
pre=np.nanmedian(np.stack([d('2026_07_02'),d('2026_07_14'),d('2026_07_26')]),0);post=d('2026_08_07');later=d('2026_08_19')
diff=post-pre
v=diff[np.isfinite(diff)];otsu=float(threshold_otsu(v[(v>-10)&(v<5)]))
perm=pre<-20
fl=(diff<-3)&(post<-18)&~perm
lab,n=label(fl);sizes=np.bincount(lab.ravel());keep=sizes>=10;keep[0]=False;fl=keep[lab]
# HAND onto SAR grid
hand=np.full(diff.shape,np.nan,'float32')
with rasterio.open(F+'hand_min.tif') as s: reproject(rasterio.band(s,1),hand,dst_transform=tr,dst_crs=crs,resampling=Resampling.bilinear)
valid=np.isfinite(diff)&np.isfinite(hand)&(hand>=0)&~perm
print(f'Otsu threshold on difference image: {otsu:.2f} dB (paper-style); rule used: diff<-3 dB & post<-18 dB, >=10 connected px')
print(f'flagged flooded area: {fl[valid].sum()*1e-4:.2f} km2 of {valid.sum()*1e-4:.1f} km2 ({fl[valid].mean()*100:.2f}%)')
bins=[0,1,2,4,8,15,200];out={'otsu':otsu,'flood_km2':float(fl[valid].sum()*1e-4),'by_hand':[]}
for a,b in zip(bins[:-1],bins[1:]):
    m=valid&(hand>=a)&(hand<b);out['by_hand'].append([a,b,float(fl[m].mean()*100),float(m.sum()*1e-4)])
    print(f'  HAND {a:>3}-{b:<3} m: {fl[m].mean()*100:5.2f}% flagged  (area {m.sum()*1e-4:6.1f} km2)')
# localities and spots
L={k:v for k,v in json.load(open(S+'localities.json')).items() if k!='VSS Nagar'}
def win(lon,lat,dlon,dlat):
    w=from_bounds(*transform_bounds('EPSG:4326',crs,lon-dlon,lat-dlat,lon+dlon,lat+dlat),transform=tr).round_offsets().round_lengths()
    return (slice(w.row_off,w.row_off+w.height),slice(w.col_off,w.col_off+w.width))
out['boxes']={}
for n,(lat,lon) in L.items():
    sl=win(lon,lat,0.0048,0.0045);out['boxes'][n]=float(fl[sl][valid[sl]].mean()*100)
    print(f'  box {n[:16]:16} flagged {out["boxes"][n]:.2f}%  mean dB change {np.nanmean(diff[sl]):+.2f}')
sp=json.load(open(F+'spots_verified.json'));out['spots']={}
for n,p in sp.items():
    sl=win(p['lon'],p['lat'],0.0048,0.0045);out['spots'][n]=float(fl[sl][valid[sl]].mean()*100)
print('  reported spots (1 km around each): flagged %:',{k:round(v,2) for k,v in out['spots'].items()})
json.dump(out,open(F+'sar_result.json','w'),indent=1)
np.savez_compressed(F+'sar_flood.npz',fl=fl,diff=diff,hand=hand)
# figure
ext=[tr.c,tr.c+tr.a*diff.shape[1],tr.f+tr.e*diff.shape[0],tr.f]
fig,axs=plt.subplots(1,2,figsize=(13,6.6),dpi=110,gridspec_kw=dict(width_ratios=[1.15,1]))
ax=axs[0];im=ax.imshow(np.clip(diff,-8,8),cmap='RdBu',vmin=-8,vmax=8,extent=ext)
from matplotlib.colors import ListedColormap
ax.imshow(np.ma.masked_where(~fl,fl.astype(float)),cmap=ListedColormap(['#ffd400']),extent=ext,interpolation='nearest')
for n,(lat,lon) in L.items():
    x0,y0=wtr('EPSG:4326',crs,[lon-0.0048],[lat-0.0045]);x1,y1=wtr('EPSG:4326',crs,[lon+0.0048],[lat+0.0045])
    ax.add_patch(plt.Rectangle((x0[0],y0[0]),x1[0]-x0[0],y1[0]-y0[0],fill=False,ec='#d9622b' if 'home' in n else 'black',lw=2.2 if 'home' in n else 1.2))
for n,p in sp.items():
    x,y=wtr('EPSG:4326',crs,[p['lon']],[p['lat']]);ax.scatter(x,y,marker='v',s=50,c='#c51b1b',edgecolor='white',lw=.8,zorder=5)
ax.set_xticks([]);ax.set_yticks([]);fig.colorbar(im,ax=ax,shrink=.7,label='Radar change, 7 Aug 2026 vs July baseline (dB)')
ax.set_title('Radar flood check, day after the 6 Aug 2026 rain\nyellow = new standing water (VH drop >3 dB)',fontsize=11)
ax=axs[1];bh=out['by_hand'];lbl=[f'{a}–{b}' if b<200 else f'>{a}' for a,b,_,_ in bh]
ax.bar(lbl,[x[2] for x in bh],color=['#08306b','#2171b5','#6baed6','#9ecae1','#c6dbef','#deebf7'],edgecolor='#444')
for i,x in enumerate(bh): ax.text(i,x[2]+0.02,f'{x[2]:.2f}%',ha='center',fontsize=9)
ax.set_xlabel('Height above nearest drain, HAND (m)');ax.set_ylabel('Share of land flagged as new water (%)')
ax.set_title('Radar-detected water sits on the lowest ground',fontsize=11);ax.spines[['top','right']].set_visible(False)
fig.tight_layout();fig.savefig('figs/sar.png',dpi=110)
