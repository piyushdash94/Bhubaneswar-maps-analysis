"""Adds a Jaydev Vihar marker to the green-change map (georeferenced from its five study boxes; residual about 3 px)."""
from PIL import Image,ImageDraw,ImageFont
im=Image.open('/home/claude/sv/ndvi_change_map.png').convert('RGB');d=ImageDraw.Draw(im)
X=lambda lo:7257.37893117*lo-622663.1214071;Y=lambda la:-7738.18266874*la+157734.1595341
x,y=X(85.8248),Y(20.2953)
d.ellipse([x-6,y-6,x+6,y+6],fill='white',outline='black',width=2);d.ellipse([x-2.5,y-2.5,x+2.5,y+2.5],fill='black')
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12)
t='Jaydev Vihar';bb=d.textbbox((x+10,y-8),t,font=f);d.rectangle([bb[0]-3,bb[1]-2,bb[2]+3,bb[3]+2],fill='white');d.text((x+10,y-8),t,font=f,fill='black')
im.save('/home/claude/sv/ndvi_change_map_jv.png');print(round(x),round(y))
# Red box: the 1 km window with the highest share of strongly red pixels (change below about -0.15) outside the study boxes and the Kuakhai corridor
im=Image.open('/home/claude/sv/ndvi_change_map_jv.png').convert('RGB');d=ImageDraw.Draw(im)
cx,cy=97,207
d.rectangle([cx-35,cy-35,cx+35,cy+35],outline=(200,0,0),width=4)
f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12)
for i,t in enumerate(['Most green lost','outside the study boxes']):
    bb=d.textbbox((cx-35,cy+42+i*15),t,font=f2);d.rectangle([bb[0]-3,bb[1]-2,bb[2]+3,bb[3]+2],fill='white');d.text((cx-35,cy+42+i*15),t,font=f2,fill=(200,0,0))
im.save('/home/claude/sv/ndvi_change_map_jv.png')
# Old Town lies about 3 km south of the map's bottom edge: mark its direction with a box-and-arrow tag at the edge
im=Image.open('/home/claude/sv/ndvi_change_map_jv.png').convert('RGB');d=ImageDraw.Draw(im)
ox=X(85.8317);by=883
f3=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12)
t='Old Town box: 3 km south'
bb=d.textbbox((0,0),t,font=f3);tw=bb[2]-bb[0]
x0=ox-tw/2-26;y0=by-30
d.rectangle([x0,y0,x0+tw+34,y0+20],fill='white',outline='black',width=2)
d.text((x0+6,y0+3),t,font=f3,fill='black')
ax=x0+tw+22;d.polygon([(ax-5,y0+6),(ax+5,y0+6),(ax,y0+15)],fill='black')
im.save('/home/claude/sv/ndvi_change_map_jv.png')
