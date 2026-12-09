"""Lanes in Overture 2026-11-18 (OSM updates + TomTom) that are not in the OpenStreetMap extract used for the maps.
A segment part counts as new if it lies more than 10 m from every old OSM road and is at least 20 m long."""
import json,glob,xml.etree.ElementTree as ET,geopandas as gpd
from shapely.geometry import LineString
from shapely.ops import unary_union
ROAD={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','living_street','service','road','unknown','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
def old_osm(files):
    nodes={};lines=[]
    for f in files:
        t=ET.parse(f).getroot()
        for n in t.iter('node'): nodes[n.get('id')]=(float(n.get('lon')),float(n.get('lat')))
        for w in t.iter('way'):
            tg={x.get('k'):x.get('v') for x in w.findall('tag')}
            if 'highway' not in tg: continue
            p=[nodes[nd.get('ref')] for nd in w.findall('nd') if nd.get('ref') in nodes]
            if len(p)>1: lines.append(LineString(p))
    return gpd.GeoSeries(lines,crs=4326).to_crs(32645)
def new_lanes(ovfile,oldfiles,bbox):
    ov=gpd.read_file(ovfile);ov=ov[(ov['subtype']=='road')&(ov['class'].isin(ROAD))].to_crs(32645)
    ov['src']=ov['sources'].astype(str).map(lambda s:'TomTom' if 'TomTom' in s and 'OpenStreetMap' not in s else 'OSM')
    buf=unary_union(old_osm(oldfiles).buffer(10))
    out=[]
    for g,src,cl in zip(ov.geometry,ov['src'],ov['class']):
        d=g.difference(buf)
        for part in getattr(d,'geoms',[d]):
            if not part.is_empty and part.length>=20: out.append({'geometry':part,'src':src,'class':cl,'len':part.length})
    g=gpd.GeoDataFrame(out,crs=32645).to_crs(4326) if out else gpd.GeoDataFrame(columns=['geometry','src','class','len'],geometry='geometry',crs=4326)
    g=g.cx[bbox[0]:bbox[2],bbox[1]:bbox[3]]
    return g
if __name__=='__main__':
    res={}
    g=new_lanes('/home/claude/streets2/ov_home_big.geojson',sorted(glob.glob('/home/claude/osmhome/t*.xml')),(85.8425,20.2885,85.8935,20.3365))
    g.to_file('/home/claude/streets2/new_lanes_home.geojson',driver='GeoJSON');res['home']=g.groupby('src')['len'].sum().round().to_dict()
    L=json.load(open('/home/claude/sv/localities.json'))
    for i,(n,(la,lo)) in enumerate(L.items()):
        if n=='VSS Nagar': continue
        k=n.replace(' (home)','');f='/home/claude/streets2/ov_'+k.replace(' ','_')+'.geojson'
        g=new_lanes(f,[f'/home/claude/sv/osm_{i}.xml'],(lo-.0048,la-.0045,lo+.0048,la+.0045))
        g.to_file(f'/home/claude/streets2/new_lanes_{k.replace(" ","_")}.geojson',driver='GeoJSON');res[k]=g.groupby('src')['len'].sum().round().to_dict()
    json.dump(res,open('/home/claude/streets2/new_lanes_summary.json','w'),indent=1);print(res)
