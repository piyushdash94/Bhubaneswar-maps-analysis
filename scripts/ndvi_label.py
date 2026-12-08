"""Annotates the green-change map (georeferenced from its five study boxes; residual about 3 px):
light main roads, Jaydev Vihar marker, red box on the biggest loss outside the study boxes,
red circles on loss hotspots beside the NH and main roads, and an Old Town direction tag."""
import json
from PIL import Image,ImageDraw,ImageFont
X=lambda lo:7257.37893117*lo-622663.1214071;Y=lambda la:-7738.18266874*la+157734.1595341
B=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
base=Image.open('/home/claude/sv/ndvi_change_map.png').convert('RGBA')
# 1) light main roads, clipped to the map frame
ov=Image.new('RGBA',base.size,(0,0,0,0));d=ImageDraw.Draw(ov)
for e in json.load(open('/home/claude/basemap/major.json'))['elements']:
    h=(e.get('tags') or {}).get('highway')
    if h not in('trunk','primary','secondary'): continue
    pts=[(X(p['lon']),Y(p['lat'])) for p in e['geometry']]
    w={'trunk':4,'primary':3,'secondary':2}[h]
    d.line(pts,fill=(40,40,40,90),width=w+2,joint='curve');d.line(pts,fill=(255,255,255,200),width=w,joint='curve')
frame=Image.new('L',base.size,0);ImageDraw.Draw(frame).rectangle([18,107,603,883],fill=255)
ov.putalpha(Image.composite(ov.getchannel('A'),Image.new('L',base.size,0),frame))
im=Image.alpha_composite(base,ov).convert('RGB');d=ImageDraw.Draw(im)
def tag(x,y,lines,col=(0,0,0),f=B(12)):
    for i,t in enumerate(lines):
        bb=d.textbbox((x,y+i*15),t,font=f);d.rectangle([bb[0]-3,bb[1]-2,bb[2]+3,bb[3]+2],fill='white');d.text((x,y+i*15),t,font=f,fill=col)
# road names
for lo,la,t in [(85.8395,20.2992,'NH16'),(85.8752,20.2905,'NH316')]: tag(X(lo)-18,Y(la)-8,[t],(90,60,20),B(11))
# 2) Jaydev Vihar marker
x,y=X(85.8248),Y(20.2953)
d.ellipse([x-6,y-6,x+6,y+6],fill='white',outline='black',width=2);d.ellipse([x-2.5,y-2.5,x+2.5,y+2.5],fill='black');tag(x+10,y-8,['Jaydev Vihar'])
# 3) red box: the 1 km window with the highest share of strongly red pixels outside the study boxes and the Kuakhai corridor
cx,cy=97,207;d.rectangle([cx-35,cy-35,cx+35,cy+35],outline=(200,0,0),width=4);tag(cx-35,cy+42,['Most green lost','outside the study boxes'],(200,0,0))
# 4) loss hotspots within ~300 m of the NH or a main road (500 m windows, ranked by share of strongly red pixels)
for (hx,hy),lines,(lx,ly) in [((175,708),['Along NH16'],(30,700)),((557,795),['Along NH316'],(470,840)),((547,629),['Palasuni','junction'],(556,588)),((106,316),['West of','Chandrasekharpur'],(128,302))]:
    d.ellipse([hx-17,hy-17,hx+17,hy+17],outline=(200,0,0),width=3);tag(lx,ly,lines,(200,0,0),B(11))
# re-draw the study-box labels on top of the roads
for (lx,ly),t,b in [((167,127),'Patia',0),((50,341),'Sailashree Vihar',0),((478,503),'Satya Vihar (home)',1),((336,676),'Saheed Nagar',0),((118,722),'Nayapalli',0)]:
    f=B(12) if b else ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12);bb=d.textbbox((lx,ly),t,font=f);d.rectangle([bb[0]-3,bb[1]-2,bb[2]+12,bb[3]+3],fill='white');d.text((lx,ly),t,font=f,fill='black')
# 5) Old Town lies about 3 km south of the bottom edge
ox=X(85.8317);t='Old Town box: 3 km south';f3=B(12);bb=d.textbbox((0,0),t,font=f3);tw=bb[2]-bb[0];x0=ox-tw/2-26;y0=853
d.rectangle([x0,y0,x0+tw+34,y0+20],fill='white',outline='black',width=2);d.text((x0+6,y0+3),t,font=f3,fill='black');ax=x0+tw+22;d.polygon([(ax-5,y0+6),(ax+5,y0+6),(ax,y0+15)],fill='black')
im.save('/home/claude/sv/ndvi_change_map_jv.png')
