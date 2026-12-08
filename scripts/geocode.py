import json,time,urllib.request,urllib.parse
spots={"Palasuni":"2019 Pioneer","GGP Colony":"2019 Pioneer; 2026 PTI","Nayapalli":"2019 Pioneer; 2024 OdishaTV; 2019 DH","Jayadev Vihar":"2019 Pioneer; HRVA 2014","Acharya Vihar":"2019 Pioneer; HRVA 2014","Rasulgarh":"OdishaBytes; 2025 BMC advisory","Bomikhal":"OdishaBytes","Badagada":"2025 PTI","Laxmisagar":"2025 PTI; 2026 PTI","Behera Sahi":"OdishaTV","Saheed Nagar":"2026 PTI","Paika Nagar":"Deccan Herald","Dumduma":"Deccan Herald","Gouri Nagar":"Deccan Herald","Old Town":"OdishaBytes","Satya Nagar":"OdishaBytes","Chandrasekharpur":"HRVA 2014","Rangamatia":"HRVA 2014","Salia Sahi":"HRVA 2014"}
out={}
for n,src in spots.items():
    r=None
    for q in [f"{n}, Bhubaneswar",f"{n.replace(' ','')}, Bhubaneswar"]:
        u="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode(dict(q=q,format='json',limit=1,viewbox='85.70,20.42,85.95,20.18',bounded=1))
        j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'piyush-locality-study/1.0'}),timeout=20));time.sleep(1.1)
        if j: r=j[0];break
    if not r:
        u="https://photon.komoot.io/api/?"+urllib.parse.urlencode(dict(q=f"{n} Bhubaneswar",limit=1,lat=20.29,lon=85.83))
        f=json.load(urllib.request.urlopen(u,timeout=20))['features']
        if f:
            lo,la=f[0]['geometry']['coordinates']
            if 85.70<lo<85.95 and 20.18<la<20.42: r={'lat':la,'lon':lo,'display_name':'photon:'+str(f[0]['properties'].get('name'))}
    if r: out[n]={'lat':float(r['lat']),'lon':float(r['lon']),'src':src,'match':r['display_name'][:60]}
    print(n,'->',(round(float(r['lat']),4),round(float(r['lon']),4),r['display_name'][:50]) if r else 'NOT FOUND')
json.dump(out,open('flood/spots.json','w'),indent=1)
