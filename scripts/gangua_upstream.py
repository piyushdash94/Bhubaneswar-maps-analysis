import numpy as _n
if not hasattr(_n,"in1d"): _n.in1d=_n.isin
import numpy as np,rasterio,json
from pysheds.grid import Grid
from rasterio.warp import transform as wtr
F='/home/claude/flood/'
g=Grid.from_raster(F+'dem_min.tif');d=g.read_raster(F+'dem_min.tif')
f=g.resolve_flats(g.fill_depressions(g.fill_pits(d)));fd=g.flowdir(f);acc=np.array(g.accumulation(fd))*900/1e6
T=rasterio.open(F+'dem_min.tif').transform
ww={e['id']:e for e in json.load(open(F+'ww.json'))['elements']}
def up(lo,la,r=3):
    x,y=wtr('EPSG:4326','EPSG:32645',[lo],[la]);c,rw=~T*(x[0],y[0]);c,rw=int(c),int(rw)
    return round(float(acc[rw-r:rw+r+1,c-r:c+r+1].max()),1)
for i in (744278062,746487532,594234968):
    g_=ww[i]['geometry'];print(i,'end',g_[-1]['lat'],g_[-1]['lon'],'upstream at end km2',up(g_[-1]['lon'],g_[-1]['lat']),' at start',up(g_[0]['lon'],g_[0]['lat']))
# points along main Gangua route southward
g2=ww[594234968]['geometry']
for k in range(0,len(g2),60): print(' gangua',round(g2[k]['lat'],4),round(g2[k]['lon'],4),up(g2[k]['lon'],g2[k]['lat']))
