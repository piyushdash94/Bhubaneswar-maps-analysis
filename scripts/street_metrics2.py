"""Street-layout metrics v2: fresh OpenStreetMap (Dec 2026) and Overture Maps 2026-11-18.0 (OSM + TomTom),
same pipeline for both: build graph -> simplify -> project to UTM -> consolidate intersections (8 m)
-> metrics inside each 1 km box, repeated for 9 shifted boxes (+/-250 m) to show boundary sensitivity."""
import json,math,sys,subprocess,numpy as np,networkx as nx,osmnx as ox,geopandas as gpd
from shapely.geometry import LineString,box
ox.settings.log_console=False;ox.settings.requests_timeout=180
AREAS={'Satya Vihar':(20.3121,85.8678),'Old Town':(20.2383,85.8317),'Saheed Nagar':(20.2895,85.8485),
       'Nayapalli':(20.2832,85.8187),'Sailashree Vihar':(20.3325,85.8090),'Patia':(20.3604,85.8248)}
ROAD={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','living_street','service','road','unknown',
      'motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
FILT='["highway"~"motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|road"]["service"!~"driveway|parking_aisle|drive-through"]["access"!~"private"]'
OUT='/home/claude/streets2'
def graph_from_lines(lines):
    G=nx.MultiDiGraph(crs='EPSG:4326');key=lambda p:(round(p[0],7),round(p[1],7))
    for ls in lines:
        cs=[key(c) for c in ls.coords]
        for a,b in zip(cs,cs[1:]):
            if a==b: continue
            for n in (a,b):
                if n not in G: G.add_node(n,x=n[0],y=n[1])
            if not G.has_edge(a,b): G.add_edge(a,b,0,osmid=0,oneway=False,reversed=False);G.add_edge(b,a,0,osmid=0,oneway=False,reversed=True)
    G=nx.convert_node_labels_to_integers(G)
    for u,v,k,d in G.edges(keys=True,data=True): d['length']=ox.distance.great_circle(G.nodes[u]['y'],G.nodes[u]['x'],G.nodes[v]['y'],G.nodes[v]['x'])
    return G
def get_osm(lat,lon,h):
    import time
    for url in ('https://maps.mail.ru/osm/tools/overpass/api','https://overpass.private.coffee/api','https://overpass-api.de/api','https://overpass.kumi.systems/api'):
        ox.settings.overpass_url=url
        try: return ox.graph_from_bbox((lon-h,lat-h,lon+h,lat+h),custom_filter=FILT,simplify=False,retain_all=True,truncate_by_edge=True)
        except Exception as e: print('overpass',url,str(e)[:80],flush=True);time.sleep(3)
    raise RuntimeError('all overpass mirrors failed')
    G=ox.graph_from_bbox((lon-h,lat-h,lon+h,lat+h),custom_filter=FILT,simplify=False,retain_all=True,truncate_by_edge=True)
    return G
def get_overture(name,lat,lon,h):
    f=f'{OUT}/ov_{name.replace(" ","_")}.geojson'
    subprocess.run(['overturemaps','download',f'--bbox={lon-h},{lat-h},{lon+h},{lat+h}','-f','geojson','--type=segment','-o',f],check=True,capture_output=True)
    g=gpd.read_file(f);g=g[(g['subtype']=='road')&(g['class'].isin(ROAD))]
    lines=[ls for geom in g.geometry for ls in (geom.geoms if geom.geom_type=='MultiLineString' else [geom])]
    return graph_from_lines(lines),g
def prep(G):
    G=ox.simplify_graph(G) if not G.graph.get('simplified') else G
    G=ox.convert.to_undirected(G);Gp=ox.project_graph(G)
    Gc=ox.consolidate_intersections(Gp,tolerance=8,rebuild_graph=True,dead_ends=True)
    return Gp,Gc
def metrics(Gp,Gc,cx,cy,half=500):
    bx=box(cx-half,cy-half,cx+half,cy+half);A=(2*half/1000)**2
    nodes=[(n,d) for n,d in Gc.nodes(data=True) if bx.contains(gpd.points_from_xy([d['x']],[d['y']])[0])]
    sc=[d.get('street_count',0) for n,d in nodes]
    inter=sum(s>=3 for s in sc);four=sum(s>=4 for s in sc);dead=sum(s==1 for s in sc)
    L=0;bins=np.zeros(36);lin=[];ln=[];binsu=np.zeros(36)
    for u,v,d in Gp.edges(data=True):  # lengths/bearings on the simplified undirected graph (consolidation returns a directed graph)
        if u==v: continue
        geom=d.get('geometry') or LineString([(Gp.nodes[u]['x'],Gp.nodes[u]['y']),(Gp.nodes[v]['x'],Gp.nodes[v]['y'])])
        L+=geom.intersection(bx).length
        mid=geom.interpolate(0.5,normalized=True)
        if not bx.contains(mid): continue
        (x0,y0),(x1,y1)=geom.coords[0],geom.coords[-1];st=math.hypot(x1-x0,y1-y0)
        if st<1: continue
        br=(math.degrees(math.atan2(x1-x0,y1-y0))+360)%360
        for b in (br,(br+180)%360):
            bins[int(((b+5)%360)//10)]+=geom.length;binsu[int(((b+5)%360)//10)]+=1
        lin.append(st);ln.append(geom.length)
    def phi(b):
        p=b/b.sum();H=-(p[p>0]*np.log(p[p>0])).sum();return 1-((H-math.log(4))/(math.log(36)-math.log(4)))**2
    return dict(order_w=phi(bins),order_u=phi(binsu),road_km_km2=L/1000/A,intersections_km2=inter/A,four_way_share=four/max(inter,1),
                dead_end_share=dead/max(dead+inter,1),circuity=sum(ln)/max(sum(lin),1),median_segment_m=float(np.median(ln)) if ln else 0,bins=(bins/bins.sum()).round(4).tolist())
res={};src_len={}
for name,(lat,lon) in AREAS.items():
    res[name]={}
    for src in ('osm','overture'):
        try:
            if src=='osm': G=get_osm(lat,lon,0.0125)
            else: G,gdf=get_overture(name,lat,lon,0.0125)
            Gp,Gc=prep(G)
        except Exception as e: print(name,src,'FAILED',str(e)[:150],flush=True);continue
        import pyproj;cx,cy=pyproj.Transformer.from_crs('EPSG:4326',Gp.graph['crs'],always_xy=True).transform(lon,lat)
        runs=[metrics(Gp,Gc,cx+dx,cy+dy) for dx in (-250,0,250) for dy in (-250,0,250)]
        c=runs[4];out={k:round(v,3) for k,v in c.items() if k!='bins'};out['bins']=c['bins']
        for k in ('order_w','intersections_km2','dead_end_share','four_way_share','road_km_km2'):
            vals=[r[k] for r in runs];out[k+'_range']=[round(min(vals),3),round(max(vals),3)]
        if src=='overture': out['tomtom_share_km']=round(float(gdf[gdf['sources'].astype(str).str.contains('TomTom')].to_crs(Gp.graph['crs']).clip(box(cx-500,cy-500,cx+500,cy+500)).length.sum()/1000),2)
        res[name][src]=out;print(name,src,{k:v for k,v in out.items() if k!='bins'},flush=True)
json.dump(res,open(f'{OUT}/street_metrics2.json','w'),indent=1)
