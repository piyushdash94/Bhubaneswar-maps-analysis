import json,base64,math,io
from PIL import Image
S='/home/claude/sv/'
osm=json.load(open(S+'osm_results.json'));tr=json.load(open(S+'trend.json'))
# street metrics v2 (fresh OSM Dec 2026 + Overture 2026-11-18, simplified/consolidated graph, 9 shifted boxes)
_v2=json.load(open('/home/claude/streets2/street_metrics2.json'))
for _n in list(osm):
    _k=_n.replace(' (home)','')
    if _k not in _v2 or 'osm' not in _v2[_k]: continue
    _o=_v2[_k]['osm'];_b=_o['bins']
    osm[_n].update({'orientation_order':_o['order_w'],'dead_end_share':_o['dead_end_share'],'intersections_per_km2':_o['intersections_km2'],
      'road_km_per_km2':_o['road_km_km2'],'orientation_bins':[_b[i]+_b[i+18] for i in range(18)],'order_range':_o['order_w_range'],
      'four_way':_o['four_way_share'],'ov_inter':_v2[_k]['overture']['intersections_km2'],'ov_order':_v2[_k]['overture']['order_w']})
yrs=list(range(2017,2027))
order=['Satya Vihar (home)','Old Town','Patia','Nayapalli','Saheed Nagar','Sailashree Vihar']
label={'Satya Vihar (home)':'Satya Vihar','Patia':'Patia','Nayapalli':'Nayapalli','Saheed Nagar':'Saheed Nagar','Sailashree Vihar':'Sailashree Vihar','Old Town':'Old Town'}
kind={'Satya Vihar (home)':'Private plotting on old fields','Old Town':'Historic temple town','Patia':'Mostly market-led','Nayapalli':'Mixed, organic core','Saheed Nagar':'Organised grid','Sailashree Vihar':'BDA planned layout'}
col={'Satya Vihar (home)':'var(--home)','Old Town':'#b08d1a','Patia':'#8a7fb5','Nayapalli':'#6f9a8d','Saheed Nagar':'#5b7fa6','Sailashree Vihar':'#2f5d7c'}
def b64(path,maxw=None,q=80):
    im=Image.open(path).convert('RGB')
    if maxw and im.width>maxw: im=im.resize((maxw,int(im.height*maxw/im.width)))
    buf=io.BytesIO();im.save(buf,'JPEG',quality=q);return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
def b64W(p,w=None,q=80): return b64(p,1000,80)
# line chart
W,H,ml,mr,mt,mb=640,320,44,150,16,30
x=lambda y:ml+(y-2017)/9*(W-ml-mr); yv=lambda v:mt+(1-(v-0.35)/0.45)*(H-mt-mb)
g=[]
for t in [0.4,0.5,0.6,0.7,0.8]:
    g.append(f'<line x1="{ml}" x2="{W-mr}" y1="{yv(t):.1f}" y2="{yv(t):.1f}" class="grid"/><text x="{ml-6}" y="{yv(t)+4:.1f}" class="ax" text-anchor="end">{int(t*100)}%</text>')
for y in [2017,2019,2021,2023,2025]: g.append(f'<text x="{x(y):.1f}" y="{H-8}" class="ax" text-anchor="middle">{y}</text>')
ends=[]
for n in order[::-1]:
    v=tr[n]['nonveg'];pts=' '.join(f'{x(y):.1f},{yv(a):.1f}' for y,a in zip(yrs,v))
    w=3.2 if 'home' in n else 1.6
    op='' if 'home' in n else 'opacity="0.85"'
    g.append(f'<polyline points="{pts}" fill="none" stroke="{col[n]}" stroke-width="{w}" stroke-linejoin="round" {op}/>')
    g.append(f'<circle cx="{x(2026):.1f}" cy="{yv(v[-1]):.1f}" r="{4 if "home" in n else 3}" fill="{col[n]}"/>')
    ends.append([yv(v[-1]),n,v[-1]])
ends.sort();prev=-99
for e in ends:
    yy=max(e[0],prev+17);prev=yy
    fw='font-weight="700"' if 'home' in e[1] else ''
    g.append(f'<text x="{x(2026)+8:.1f}" y="{yy+4:.1f}" class="lab" fill="{col[e[1]]}" {fw}>{label[e[1]]} {e[2]*100:.0f}%</text>')
line=f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of land without vegetation by year">{"".join(g)}</svg>'
# roses
def rose(n):
    p=osm[n]['orientation_bins'];R=46;cx=cy=56;mx=max(p);s=[]
    for i,v in enumerate(p+p):
        a0=math.radians(i*10-5-90);a1=math.radians(i*10+5-90);r=R*math.sqrt(v/mx)
        s.append(f'<path d="M{cx},{cy} L{cx+r*math.cos(a0):.1f},{cy+r*math.sin(a0):.1f} A{r:.1f},{r:.1f} 0 0 1 {cx+r*math.cos(a1):.1f},{cy+r*math.sin(a1):.1f} Z" fill="{col[n]}"/>')
    return f'<figure class="rose"><svg viewBox="0 0 112 112"><circle cx="56" cy="56" r="46" class="ring"/>{"".join(s)}</svg><figcaption><b>{label[n]}</b><span>order {osm[n]["orientation_order"]:.2f}</span></figcaption></figure>'
roses=''.join(rose(n) for n in order)
# table
def cell(v,fmt,best,worst,higher_better):
    return f'<td class="num">{fmt.format(v)}</td>'
rows=''
for n in order:
    o=osm[n];t=tr[n]
    rows+=f'<tr class="{"home" if "home" in n else ""}"><th scope="row">{label[n]}<small>{kind[n]}</small></th><td class="num">{o["orientation_order"]:.2f}<small>{o["order_range"][0]:.2f}–{o["order_range"][1]:.2f}</small></td><td class="num">{o["dead_end_share"]*100:.0f}%</td><td class="num">{o["intersections_per_km2"]:.0f}</td><td class="num">{o["road_km_per_km2"]:.0f}</td><td class="num">{t["last3"]*100:.0f}%</td><td class="num">{t["slope_pts_per_yr"]:+.1f}</td></tr>'
sv,ref=tr['Satya Vihar (home)'],None
html=open('/home/claude/scripts/template5.html').read()

_ps=json.load(open('/home/claude/pop/pop_summary.json'))
_imgs=[(2010,'April 2010'),(2015,'December 2015'),(2016,'October 2016'),(2018,'January 2018'),(2019,'January 2019'),(2022,'January 2022'),(2023,'February 2023'),(2024,'January 2024'),(2025,'April 2025'),(2026,'January 2026')]
_built=dict(zip(range(2017,2027),tr['Satya Vihar (home)']['nonveg']))
growdata=json.dumps({'census':{int(k):v for k,v in _ps['census'].items()},'base2011':837737,'rate':_ps['cdp_rate'],
 'built':_built,
 'imgs':[[1948,'1950s',b64('/home/claude/sv/landsat_rgb/map_1950s.jpg',560,78),'map']]+[[y,l,b64(f'/home/claude/sv/landsat_rgb/ls_{y}_ov.jpg',560,78),'ls'] for y,l in [(1987,'December 1987'),(1990,'January 1990'),(1995,'January 1995'),(2000,'December 1999'),(2005,'January 2005'),(2009,'February 2009')]]+[[y,l,b64(f'/home/claude/sv/years/sv_{y}_ov.jpg',560,70)] for y,l in _imgs],
 'events':[[1948,'New capital planned by Otto Koenigsberger, for 40,000 people'],[1951,'First census: 16,512 people'],[1954,'No bridge here yet: a track meets a ferry on the Kuakhai where NH16 now crosses (1954 map)'],[1968,'Odisha State Housing Board set up'],[1979,'Bhubaneswar becomes a municipality'],[1983,'Bhubaneswar Development Authority formed'],[1987,'Highway (then NH-5) and its Kuakhai bridge beside Satya Vihar: first seen on satellite, Dec 1987. Built between 1954 and 1987'],[1994,'Municipal Corporation formed'],[2002,'NH-5 four-laned between Jagatpur, Cuttack and Bhubaneswar'],[2010,'First clear satellite image of Satya Vihar; city plan for 2030 prepared; NH-5 renumbered NH16'],[2011,'Census: 8.4 lakh people'],[2017,'Sentinel-2 record of Satya Vihar begins'],[2026,'Census house-listing; Gangua revival and Palasuni bridge under way']]})
for k,v in {'{{LINE}}':line,'{{ROSES}}':roses,'{{ROWS}}':rows,'{{ELEV}}':b64W('/home/claude/figs2/elev_city.png',860,80),'{{HANDC}}':b64W('/home/claude/figs2/hand_city.png',860,80),'{{PROFILE}}':b64('/home/claude/figs2/home_profile.png',860,82),'{{RANK}}':b64('/home/claude/figs2/hand_rank.png',860,82),'{{RADARMAP}}':b64W('/home/claude/figs2/radar_map.png',860,80),'{{RADARBARS}}':b64('/home/claude/figs2/radar_bars.png',860,82),'{{HAZMAP}}':b64W('/home/claude/figs2/hazard_classes.png',860,80),'{{HAZBARS}}':b64('/home/claude/figs2/hazard_bars.png',860,82),'{{STAGE2}}':b64('/home/claude/figs2/stage.png',860,82),'{{DR2}}':b64W('/home/claude/figs2/detail_roads.png',880,80),'{{DD2}}':b64W('/home/claude/figs2/detail_drains.png',1400,90),'{{DS2}}':b64W('/home/claude/figs2/detail_stage.png',880,80),'{{LONG}}':b64('/home/claude/figs2/long_gap.png',860,82),'{{GREEN2}}':b64('/home/claude/figs2/green.png',860,82),'{{HEAT2}}':b64('/home/claude/figs2/heat.png',860,82),'{{PLANMAP}}':b64('/home/claude/figs2/planmap.png',1500,80),'{{POPG}}':b64('/home/claude/figs2/pop_growth.png',1000,82),'{{POPD}}':b64('/home/claude/figs2/pop_density.png',1100,80),'{{POPB}}':b64('/home/claude/figs2/pop_boxes.png',1000,82),'{{GMAP}}':b64('/home/claude/figs2/gangua_map.png',1000,80),'{{GPROF}}':b64('/home/claude/figs2/gangua_profile.png',1000,82),'{{GROWDATA}}':growdata,'{{SW2010}}':b64('/home/claude/sv/swipe/sw_2010.jpg',1100,70),'{{SW2026}}':b64('/home/claude/sv/swipe/sw_2026.jpg',1100,70),'{{SWOVERLAY}}':open('/home/claude/sv/swipe/overlay.svg').read(),'{{SWYEARS}}':json.dumps({str(y):[b64(f'/home/claude/sv/swipe/sw_{y}.jpg',1100,70),l] for y,l in [(2010,'April 2010'),(2015,'December 2015'),(2019,'January 2019'),(2022,'January 2022')]}),'{{IMG2010}}':b64(S+'img_2010-04.jpg',1100,72),'{{IMG2026}}':b64(S+'img_2026-01.jpg',1100,72),'{{VIZDATA}}':open('/home/claude/flood/viz_data.json').read(),'{{MAP}}':b64('/home/claude/figs2/ndvi_change2.png',1000,80),'{{OVERLAY}}':b64(S+'osm_overlay3.jpg',1128,74),'{{YEARS}}':b64(S+'satya_vihar_2010_2026.jpg',1100,74),'{{TERRAIN_CITY}}':b64('/home/claude/figs/terrain_city.png',1400,80),'{{TERRAIN_HOME}}':b64('/home/claude/figs/terrain_home.png',1400,80),'{{HAND_RANK}}':b64('/home/claude/figs/hand_rank.png',935,82),'{{SAR}}':b64('/home/claude/figs/sar.png',1400,80),'{{HEAT}}':b64('/home/claude/figs/heat.png',825,82),'{{GREEN}}':b64('/home/claude/figs/green_frag.png',1045,82),'{{HAZARD_CITY}}':b64('/home/claude/figs/hazard_city.png',800,80),'{{STAGE}}':b64('/home/claude/figs/stage_area.png',860,82),'{{D_ROADS}}':b64('/home/claude/figs/detail_roads.png',860,80),'{{D_DRAINS}}':b64('/home/claude/figs/detail_drains.png',860,80),'{{D_STAGE}}':b64('/home/claude/figs/detail_stage.png',860,80),'{{PROJECTS}}':b64('/home/claude/figs/projects_home.png',800,80),'{{LGAP}}':b64('/home/claude/figs/landsat_gap.png',880,82),
  '{{SV0}}':f'{sv["first3"]*100:.0f}','{{SV1}}':f'{sv["last3"]*100:.0f}','{{SVS}}':f'{sv["slope_pts_per_yr"]:.1f}','{{SVR}}':f'{sv["r"]:.2f}','{{SVDE}}':f'{osm["Satya Vihar (home)"]["dead_end_share"]*100:.0f}','{{SNDE}}':f'{osm["Saheed Nagar"]["dead_end_share"]*100:.0f}',
  '{{SVOR}}':f'{osm["Satya Vihar (home)"]["orientation_order"]:.2f}','{{SLOR}}':f'{osm["Sailashree Vihar"]["orientation_order"]:.2f}'}.items(): html=html.replace(k,v)
open('/home/claude/report/index.html','w').write(html);print(len(html)//1024,'KB')
