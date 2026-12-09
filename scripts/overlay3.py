"""Street tiles: Esri imagery + OpenStreetMap roads (yellow) + lanes found only in Overture 2026-11 (cyan, mostly TomTom); 2x3 grid, large names."""
import json,io,urllib.request,xml.etree.ElementTree as ET,geopandas as gpd
from shapely.geometry import box as _sb
_gpd_box=lambda W,S,E,N: gpd.GeoSeries([_sb(W,S,E,N)],crs=4326).to_crs(32645)
from PIL import Image,ImageDraw,ImageFont
L=json.load(open('/home/claude/sv/localities.json'))
DRIVE={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','living_street','service','road','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',40);Fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
summ=json.load(open('/home/claude/streets2/new_lanes_summary.json'))
order=['Satya Vihar (home)','Saheed Nagar','Nayapalli','Sailashree Vihar','Patia','Old Town']
tiles={}
for i,(name,(lat,lon)) in enumerate(L.items()):
    if name not in order: continue
    W,E,S,N=lon-0.0048,lon+0.0048,lat-0.0045,lat+0.0045;px=560;py=int(px*0.0090/0.0096/0.938)
    u=f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox={W},{S},{E},{N}&bboxSR=4326&imageSR=4326&size={px},{py}&format=jpg&f=image"
    im=Image.open(io.BytesIO(urllib.request.urlopen(u,timeout=60).read())).convert('RGB');d=ImageDraw.Draw(im)
    f=lambda lo,la:((lo-W)/(E-W)*px,(N-la)/(N-S)*py)
    t=ET.parse(f'/home/claude/sv/osm_{i}.xml').getroot();pos={n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in t.iter('node')}
    for w in t.iter('way'):
        tg={x.get('k'):x.get('v') for x in w.findall('tag')}
        if tg.get('highway') not in DRIVE or tg.get('service') in('driveway','parking_aisle'): continue
        pts=[f(*pos[nd.get('ref')]) for nd in w.findall('nd') if nd.get('ref') in pos]
        if len(pts)>1: d.line(pts,fill=(255,230,0),width=2)
    k=name.replace(' (home)','');g=gpd.read_file(f'/home/claude/streets2/new_lanes_{k.replace(" ","_")}.geojson')
    for geom in g.geometry:
        for part in getattr(geom,'geoms',[geom]):
            pts=[f(x,y) for x,y in part.coords]
            if len(pts)>1: d.line(pts,fill=(0,0,0),width=6);d.line(pts,fill=(166,255,77),width=3)
    from shapely.geometry import box as _b
    km=g.to_crs(32645).clip(_gpd_box(W,S,E,N)).length.sum()/1000 if len(g) else 0
    t=f'+{km:.1f} km new lanes';bb=d.textbbox((0,0),t,font=Fs);d.rectangle([px-bb[2]-20,py-bb[3]-16,px,py],fill=(0,0,0));d.text((px-bb[2]-10,py-bb[3]-10),t,font=Fs,fill=(166,255,77))
    tiles[name]=im
w,h=tiles[order[0]].size;bar=62;gap=8
out=Image.new('RGB',(2*w+gap,3*(h+bar)+2*gap),'white');d=ImageDraw.Draw(out)
for k,n in enumerate(order):
    x=(k%2)*(w+gap);y=(k//2)*(h+bar+gap)
    d.rectangle([x,y,x+w,y+bar],fill=(200,74,23) if k==0 else (20,28,36));d.text((x+14,y+bar/2),n.replace(' (home)',' (home)'),font=F,fill='white',anchor='lm')
    out.paste(tiles[n],(x,y+bar))
out.save('/home/claude/sv/osm_overlay3.jpg',quality=84);print(out.size)
