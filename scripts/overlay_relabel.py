"""Re-lays the six street-overlay tiles in a 2x3 grid with large, phone-readable place names."""
from PIL import Image,ImageDraw,ImageFont
src=Image.open('/home/claude/sv/osm_overlay2.jpg');w,h=560,559
names=['Satya Vihar (home)','Saheed Nagar','Nayapalli','Sailashree Vihar','Patia','Old Town']
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',40);bar=62;gap=8
out=Image.new('RGB',(2*w+gap,3*(h-26+bar)+2*gap),'white')
for k,n in enumerate(names):
    t=src.crop(((k%3)*(w+4),(k//3)*(h+4)+26,(k%3)*(w+4)+w,(k//3)*(h+4)+h))
    x=(k%2)*(w+gap);y=(k//2)*(h-26+bar+gap)
    d=ImageDraw.Draw(out);d.rectangle([x,y,x+w,y+bar],fill=(200,74,23) if k==0 else (20,28,36));d.text((x+14,y+bar/2),n,font=f,fill='white',anchor='lm')
    out.paste(t,(x,y+bar))
out.save('/home/claude/sv/osm_overlay3.jpg',quality=82);print(out.size)
