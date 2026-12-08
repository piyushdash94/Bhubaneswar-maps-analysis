"""Draws Gangua, east canal, Kuakhai and NH16 onto the year-slider images (Landsat 3 km frames, Wayback 1 km box)."""
import json,math,glob,sys,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
X=json.load(open('/home/claude/sv/swipe/extent.json'));n=2**X['z'];Wd,Ht=X['size']
def merc(lon,lat,z=17):
    N=2**z;r=math.radians(lat);return (lon+180)/360*N*256,(1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*N*256
def inv(px,py,z=17):
    N=2**z;lon=px/(N*256)*360-180;lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*py/(N*256)))));return lon,lat
sx=Wd/(X['x1']-X['x0']);sy=Ht/(X['y1']-X['y0'])
canal=[inv(X['x0']+x/sx,X['y0']+y/sy,X['z']) for x,y in [(652,140),(670,200),(685,300),(698,400),(710,500),(722,600),(730,680)]]
ww={e['id']:e for e in json.load(open('/home/claude/flood/ww.json'))['elements']}
gang=[[(p['lon'],p['lat']) for p in ww[i]['geometry']] for i in (744278062,1535665096,746487532,594234968,1220576184)]
lat0,lon0=20.3121,85.8678;H=.0135
riv=[[(p['lon'],p['lat']) for p in e['geometry']] for e in ww.values() if e['tags'].get('waterway')=='river' and any(abs(p['lon']-lon0)<.03 and abs(p['lat']-lat0)<.03 for p in e['geometry'])]
nodes={};ways={}
for f in sorted(glob.glob('/home/claude/osmhome/t*.xml')):
    r=ET.parse(f).getroot()
    for nd in r.iter('node'): nodes[nd.get('id')]=(float(nd.get('lon')),float(nd.get('lat')))
    for w in r.iter('way'): ways[w.get('id')]=({t.get('k'):t.get('v') for t in w.iter('tag')},[x.get('ref') for x in w.iter('nd')])
nh=[[nodes[r] for r in refs if r in nodes] for tg,refs in ways.values() if tg.get('highway') in('trunk','motorway') and 'NH16' in (tg.get('ref','')+tg.get('ref:old','')+'NH16' if tg.get('ref','').startswith('NH16') or tg.get('ref:old')=='NH5' else '')]
if not nh: nh=[[nodes[r] for r in refs if r in nodes] for tg,refs in ways.values() if tg.get('highway') in('trunk',)]
try: F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
except Exception: F=lambda s:ImageFont.load_default()
def draw(im,P,labels,nh_on=True,scale=1.0,kuakhai=True):
    im=im.convert('RGBA');ov=Image.new('RGBA',im.size,(0,0,0,0));d=ImageDraw.Draw(ov);w=max(2,int(3*scale))
    def line(pts,col,wd,dash=False):
        q=[P(*p) for p in pts]
        if dash:
            for i in range(len(q)-1):
                (a,b),(c,e)=q[i],q[i+1];L=math.hypot(c-a,e-b);k=int(L//10)
                for j in range(0,k,2): t0=j/k;t1=min(1,(j+1)/k);d.line([(a+(c-a)*t0,b+(e-b)*t0),(a+(c-a)*t1,b+(e-b)*t1)],fill=col,width=wd)
        else: d.line(q,fill=col,width=wd,joint='curve')
    if kuakhai:
        for r in riv: line(r,(0,20,50,110),w+4);line(r,(150,225,255,230),w)
    for g in gang: line(g,(0,20,50,120),w+4);line(g,(56,182,255,255),w+1)
    line(canal,(0,20,50,120),w+3);line(canal,(127,224,255,255),w,dash=True)
    if nh_on:
        for r in nh: line(r,(0,0,0,120),w+5);line(r,(255,138,61,255),w+2)
    for lo,la,t,c in labels:
        x,y=P(lo,la);f=F(int(15*scale));d.text((x,y),t,font=f,fill=c,stroke_width=3,stroke_fill=(0,0,0,170),anchor='mm')
    return Image.alpha_composite(im,ov).convert('RGB')
if __name__=='__main__':
    nhyear=int(sys.argv[1]) if len(sys.argv)>1 else 0
    # Landsat 3 km frames (geographic, 560 px)
    PL=lambda lo,la:((lo-(lon0-H))/(2*H)*560,(lat0+H-la)/(2*H)*560)
    LL=[(85.8560,20.3230,'Gangua',(127,211,255)),(85.8775,20.3215,'Kuakhai',(190,240,255)),(85.8640,20.2995,'NH16',(255,178,122))]
    for y in (1987,1990,1995,2000,2005,2009):
        im=Image.open(f'/home/claude/sv/landsat_rgb/ls_{y}_enh.jpg')
        draw(im,PL,[l for l in LL if l[2]!='NH16' or y>=nhyear],nh_on=y>=nhyear).save(f'/home/claude/sv/landsat_rgb/ls_{y}_ov.jpg',quality=86)
    # Wayback 1 km box (Web Mercator, 800 px wide)
    W,E,S,N=lon0-.0048,lon0+.0048,lat0-.0045,lat0+.0045;x0,y0=merc(W,N);x1,y1=merc(E,S)
    for f in sorted(glob.glob('/home/claude/sv/years/sv_20??.jpg')):
        yr=int(f[-8:-4]);src=f.replace('.jpg','_enh.jpg') if yr<2017 else f;im=Image.open(src);k=im.size[0]/(x1-x0)
        PW=lambda lo,la:((merc(lo,la)[0]-x0)*k,(merc(lo,la)[1]-y0)*k)
        draw(im,PW,[(85.8640,20.3150,'Gangua',(127,211,255)),(85.8697,20.3150,'East canal',(190,240,255)),(85.8708,20.3088,'NH16',(255,178,122))],scale=1.45,kuakhai=False).save(f.replace('.jpg','_ov.jpg'),quality=80)
    print('nh ways',len(nh),'rivers',len(riv))
