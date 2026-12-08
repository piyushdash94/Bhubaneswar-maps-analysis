import math,io,urllib.request,concurrent.futures as cf,json
from PIL import Image
W,E,S,N=85.8590,85.8770,20.3058,20.3184;z=17;n=2**z
def px(lon,lat):
    r=math.radians(lat);return (lon+180)/360*n*256,(1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n*256
x0,y0=px(W,N);x1,y1=px(E,S)
rel={2010:'10',2015:'18966',2019:'4756',2022:'44710',2026:'32246'}
def tile(a):
    k,tx,ty=a
    u=f"https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/{k}/{z}/{ty}/{tx}"
    for _ in range(3):
        try: return a,Image.open(io.BytesIO(urllib.request.urlopen(u,timeout=30).read())).convert('RGB')
        except Exception: pass
    return a,Image.new('RGB',(256,256),'gray')
txs=range(int(x0//256),int(x1//256)+1);tys=range(int(y0//256),int(y1//256)+1)
with cf.ThreadPoolExecutor(32) as ex: got=dict(ex.map(tile,[(k,tx,ty) for k in rel.values() for tx in txs for ty in tys]))
for yr,k in rel.items():
    cv=Image.new('RGB',(len(txs)*256,len(tys)*256))
    for tx in txs:
        for ty in tys: cv.paste(got[(k,tx,ty)],((tx-txs[0])*256,(ty-tys[0])*256))
    im=cv.crop((int(x0-txs[0]*256),int(y0-tys[0]*256),int(x1-txs[0]*256),int(y1-tys[0]*256)))
    im=im.resize((1100,round(1100*im.size[1]/im.size[0])));im.save(f'/home/claude/sv/swipe/sw_{yr}.jpg',quality=72)
json.dump({'W':W,'E':E,'S':S,'N':N,'z':z,'size':im.size,'x0':x0,'y0':y0,'x1':x1,'y1':y1},open('/home/claude/sv/swipe/extent.json','w'))
print(im.size)
