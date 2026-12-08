import json,io,urllib.request,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw
L=json.load(open('localities.json'))
DRIVE={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','living_street','service','road','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
tiles=[]
for i,(name,(lat,lon)) in enumerate(L.items()):
    if name=='VSS Nagar': continue
    W,E,S,N=lon-0.0048,lon+0.0048,lat-0.0045,lat+0.0045;px=560;py=int(px*0.0090/0.0096/0.938*1)  # approx square in metres
    u=f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox={W},{S},{E},{N}&bboxSR=4326&imageSR=4326&size={px},{py}&format=jpg&f=image"
    im=Image.open(io.BytesIO(urllib.request.urlopen(u,timeout=40).read())).convert('RGB')
    d=ImageDraw.Draw(im);t=ET.parse(f'osm_{i}.xml').getroot()
    pos={n.get('id'):(float(n.get('lat')),float(n.get('lon'))) for n in t.iter('node')}
    f=lambda p:((p[1]-W)/(E-W)*px,(N-p[0])/(N-S)*py)
    for w in t.iter('way'):
        tg={x.get('k'):x.get('v') for x in w.findall('tag')}
        if tg.get('highway') not in DRIVE or tg.get('service') in('driveway','parking_aisle'): continue
        pts=[f(pos[nd.get('ref')]) for nd in w.findall('nd') if nd.get('ref') in pos]
        if len(pts)>1: d.line(pts,fill=(255,230,0),width=2)
    d.rectangle([0,0,px,26],fill='black');d.text((6,4),name,fill='white',font_size=18)
    tiles.append(im)
w,h=tiles[0].size;P=Image.new('RGB',(w*3+8,h*2+4),'white')
for k,im in enumerate(tiles): P.paste(im,((k%3)*(w+4),(k//3)*(h+4)))
P.save('osm_overlay2.jpg',quality=82);print(P.size)
