import json, math, xml.etree.ElementTree as ET, networkx as nx, numpy as np
L=json.load(open('localities.json'))
DRIVE={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','living_street','service','road',
       'motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
def hav(a,b):
    R=6371000;p1,p2=math.radians(a[0]),math.radians(b[0]);dl=math.radians(b[1]-a[1]);dp=p2-p1
    return 2*R*math.asin(math.sqrt(math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2))
def bearing(a,b):
    y=math.sin(math.radians(b[1]-a[1]))*math.cos(math.radians(b[0]))
    x=math.cos(math.radians(a[0]))*math.sin(math.radians(b[0]))-math.sin(math.radians(a[0]))*math.cos(math.radians(b[0]))*math.cos(math.radians(b[1]-a[1]))
    return (math.degrees(math.atan2(y,x))+360)%360
res={}
for i,(name,(lat,lon)) in enumerate(L.items()):
    t=ET.parse(f'osm_{i}.xml').getroot()
    pos={n.get('id'):(float(n.get('lat')),float(n.get('lon'))) for n in t.iter('node')}
    inner=lambda p:abs(p[0]-lat)<=0.0045 and abs(p[1]-lon)<=0.0048
    G=nx.Graph(); hw_count={}; bldg=0; bldg_area=0
    for w in t.iter('way'):
        tg={x.get('k'):x.get('v') for x in w.findall('tag')}
        refs=[nd.get('ref') for nd in w.findall('nd') if nd.get('ref') in pos]
        if 'building' in tg and len(refs)>2 and all(inner(pos[r]) for r in refs): bldg+=1
        h=tg.get('highway')
        if h not in DRIVE or tg.get('service') in ('driveway','parking_aisle','drive-through') or tg.get('access')=='private': continue
        for a,b in zip(refs,refs[1:]):
            G.add_edge(a,b,length=hav(pos[a],pos[b]),hw=h)
    deg=dict(G.degree())
    nin=[n for n in G if inner(pos[n])]
    inter=[n for n in nin if deg[n]>=3]; dead=[n for n in nin if deg[n]==1]
    # length & orientation inside inner box
    L_in=0; bins=np.zeros(36); hwlen={}
    for a,b,d in G.edges(data=True):
        m=((pos[a][0]+pos[b][0])/2,(pos[a][1]+pos[b][1])/2)
        if not inner(m): continue
        L_in+=d['length']; hwlen[d['hw']]=hwlen.get(d['hw'],0)+d['length']
        br=bearing(pos[a],pos[b])
        for x in (br,(br+180)%360): bins[int(((x+5)%360)//10)]+=d['length']
    p=bins/bins.sum(); H=-(p[p>0]*np.log(p[p>0])).sum()
    Hmax,Hg=math.log(36),math.log(4); phi=1-((H-Hg)/(Hmax-Hg))**2
    # simplified segments (intersection-to-intersection / dead-end)
    seg=[]; seen=set()
    for s in G:
        if deg[s]==2: continue
        for nb in G[s]:
            if (s,nb) in seen: continue
            path=[s,nb]; ln=G[s][nb]['length']
            while deg[path[-1]]==2:
                nxt=[x for x in G[path[-1]] if x!=path[-2]]
                if not nxt: break
                ln+=G[path[-1]][nxt[0]]['length']; path.append(nxt[0])
                if path[-1]==s: break
            seen.add((path[-1],path[-2])); seen.add((s,nb))
            mid=pos[path[len(path)//2]]
            if inner(mid): seg.append(ln)
    area=(0.009*111.0)*(0.0096*111.0*math.cos(math.radians(lat)))
    res[name]={'area_km2':round(area,3),'road_km_per_km2':round(L_in/1000/area,1),
      'intersections_per_km2':round(len(inter)/area,1),'dead_end_share':round(len(dead)/max(1,len(dead)+len(inter)),3),
      'median_segment_m':round(float(np.median(seg)),1),'orientation_order':round(float(phi),3),
      'arterial_share':round(sum(v for k,v in hwlen.items() if k not in('residential','living_street','service','unclassified','road'))/max(L_in,1),3),
      'osm_buildings':bldg,'orientation_bins':[round(float(x),4) for x in p[:18]+p[18:]]}
    print(name,{k:v for k,v in res[name].items() if k!='orientation_bins'})
json.dump(res,open('osm_results.json','w'),indent=1)
