import math,io,urllib.request,concurrent.futures as cf
from PIL import Image
lat0,lon0=20.3121,85.8678;W,E,S,N=lon0-.0048,lon0+.0048,lat0-.0045,lat0+.0045;z=17;n=2**z
def px(lon,lat):
    r=math.radians(lat);return (lon+180)/360*n*256,(1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n*256
x0,y0=px(W,N);x1,y1=px(E,S)
rel={2010:'10',2015:'18966',2016:'2168',2018:'18820',2019:'4756',2022:'44710',2023:'25982',2024:'16453',2025:'48925',2026:'32246'}
def tile(a):
    k,tx,ty=a
    u=f"https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/{k}/{z}/{ty}/{tx}"
    for _ in range(3):
        try: return a,Image.open(io.BytesIO(urllib.request.urlopen(u,timeout=30).read())).convert('RGB')
        except Exception: pass
    return a,Image.new('RGB',(256,256),'gray')
txs=range(int(x0//256),int(x1//256)+1);tys=range(int(y0//256),int(y1//256)+1)
jobs=[(k,tx,ty) for k in rel.values() for tx in txs for ty in tys]
with cf.ThreadPoolExecutor(32) as ex: got=dict(ex.map(tile,jobs))
for yr,k in rel.items():
    cv=Image.new('RGB',(len(txs)*256,len(tys)*256))
    for tx in txs:
        for ty in tys: cv.paste(got[(k,tx,ty)],((tx-txs[0])*256,(ty-tys[0])*256))
    im=cv.crop((int(x0-txs[0]*256),int(y0-tys[0]*256),int(x1-txs[0]*256),int(y1-tys[0]*256)))
    im.resize((800,int(800*im.size[1]/im.size[0]))).save(f'/home/claude/sv/years/sv_{yr}.jpg',quality=70)
print('ok',im.size)
