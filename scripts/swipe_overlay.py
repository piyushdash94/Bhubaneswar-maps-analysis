"""Builds the SVG overlay (roads, Gangua, east canal, Kuakhai, Satya Vihar box, home) for the swipe images."""
import json,math,glob,xml.etree.ElementTree as ET,numpy as np
X=json.load(open('/home/claude/sv/swipe/extent.json'));n=2**X['z'];Wd,Ht=X['size']
sx=Wd/(X['x1']-X['x0']);sy=Ht/(X['y1']-X['y0'])
def P(lon,lat):
    r=math.radians(lat);x=(lon+180)/360*n*256;y=(1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n*256
    return (x-X['x0'])*sx,(y-X['y0'])*sy
def path(pts):
    q=[P(lo,la) for lo,la in pts];return 'M'+' L'.join(f'{a:.1f},{b:.1f}' for a,b in q)
nodes={};ways={}
for f in sorted(glob.glob('/home/claude/osmhome/t*.xml')):
    r=ET.parse(f).getroot()
    for nd in r.iter('node'): nodes[nd.get('id')]=(float(nd.get('lon')),float(nd.get('lat')))
    for w in r.iter('way'): ways[w.get('id')]=({t.get('k'):t.get('v') for t in w.iter('tag')},[x.get('ref') for x in w.iter('nd')])
inb=lambda p:X['W']-.002<p[0]<X['E']+.002 and X['S']-.002<p[1]<X['N']+.002
roads={'trunk':[],'major':[]};east=None
for wid,(tg,refs) in ways.items():
    pts=[nodes[r] for r in refs if r in nodes]
    if not any(inb(p) for p in pts): continue
    h=tg.get('highway')
    if h in('trunk','trunk_link','motorway'): roads['trunk'].append(path(pts))
    elif h in('primary','secondary','tertiary'): roads['major'].append(path(pts))
    if wid=='594010119': east=pts
    if h in('residential','unclassified','living_street') and len(pts)>3:
        L=sum(math.hypot((pts[i+1][0]-pts[i][0])*104000,(pts[i+1][1]-pts[i][1])*111000) for i in range(len(pts)-1))
        if L>450: roads.setdefault('local',[]).append(path(pts))
ww={e['id']:e for e in json.load(open('/home/claude/flood/ww.json'))['elements']}
gang=[path([(p['lon'],p['lat']) for p in ww[i]['geometry']]) for i in (744278062,1535665096,746487532,594234968,1220576184)]
# east canal: offset the embankment road ~14 m east (perpendicular), only within the straight stretch
e=[(lo,la) for lo,la in east if 20.3050<la<20.3190]
e.sort(key=lambda p:-p[1]);arr=np.array(e);dx=arr[-1,0]-arr[0,0];dy=arr[-1,1]-arr[0,1]
nx,ny=dy*111000,-dx*104000;L=math.hypot(nx,ny);nx,ny=nx/L,ny/L
if nx<0: nx,ny=-nx,-ny
# east canal is not in OpenStreetMap: traced by hand from the Jan 2026 image (pixel coordinates)
canal='M652,140 L670,200 L685,300 L698,400 L710,500 L722,600 L730,680'
hx,hy=P(85.8677767,20.3121412);b0=P(85.8678-.0048,20.3121+.0045);b1=P(85.8678+.0048,20.3121-.0045)
def lab(lo,la,t,c,rot=0,anchor='middle',size=22):
    size=int(size*1.4)
    x,y=P(lo,la);return f'<text x="{x:.0f}" y="{y:.0f}" transform="rotate({rot} {x:.0f} {y:.0f})" text-anchor="{anchor}" font-size="{size}" font-weight="700" fill="{c}" stroke="#000" stroke-width="4" paint-order="stroke" stroke-opacity=".55">{t}</text>'
svg=[f'<svg class="ov" id="swov" viewBox="0 0 {Wd} {Ht}" preserveAspectRatio="none" aria-hidden="true">']
svg+= [f'<path d="{d}" fill="none" stroke="#fff6d8" stroke-opacity=".75" stroke-width="2.6" stroke-linecap="round"/>' for d in roads.get('local',[])]
svg+= [f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="9" stroke-linecap="round"/><path d="{d}" fill="none" stroke="#ffcf5c" stroke-width="4.5" stroke-linecap="round"/>' for d in roads['major']]
svg+= [f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".4" stroke-width="12" stroke-linecap="round"/><path d="{d}" fill="none" stroke="#ff8a3d" stroke-width="7" stroke-linecap="round"/>' for d in roads['trunk']]
svg+= [f'<path d="{d}" fill="none" stroke="#062a4a" stroke-opacity=".5" stroke-width="10" stroke-linecap="round"/><path d="{d}" fill="none" stroke="#38b6ff" stroke-width="5.5" stroke-linecap="round"/>' for d in gang]
svg.append(f'<path d="{canal}" fill="none" stroke="#062a4a" stroke-opacity=".5" stroke-width="9"/><path d="{canal}" fill="none" stroke="#7fe0ff" stroke-width="4.5" stroke-dasharray="10 6"/>')
mg=json.load(open('/home/claude/sv/swipe/marg2.json'))['path'];md=path(mg)
svg.append(f'<path d="{md}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><path d="{md}" fill="none" stroke="#ffcf5c" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')
mx,my=P(*mg[len(mg)*2//3])
svg.append(f'<text x="{mx:.0f}" y="{my+34:.0f}" text-anchor="middle" font-size="24" font-weight="700" fill="#ffe9a8" stroke="#000" stroke-width="4" paint-order="stroke" stroke-opacity=".6">Satya Vihar Marg 2</text>')
svg.append(f'<rect x="{b0[0]:.0f}" y="{b0[1]:.0f}" width="{b1[0]-b0[0]:.0f}" height="{b1[1]-b0[1]:.0f}" fill="none" stroke="#fff" stroke-width="3" stroke-dasharray="12 8" opacity=".85"/>')
svg.append(f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="11" fill="none" stroke="#ff2d2d" stroke-width="4"/>')
svg+=[lab(85.8618,20.3150,'Gangua','#7fd3ff',-62),'<text x="655" y="330" transform="rotate(-83 655 330)" text-anchor="middle" font-size="28" font-weight="700" fill="#bdf1ff" stroke="#000" stroke-width="4" paint-order="stroke" stroke-opacity=".55">East canal</text>',lab(85.8752,20.3157,'Kuakhai River','#bdf1ff',-35,size=24),
      lab(85.8740,20.3080,'NH16','#ffb27a',-45),lab(85.8640,20.3172,'Satya Vihar box','#ffffff',0,'start',18)]
svg.append('</svg>')
open('/home/claude/sv/swipe/overlay.svg','w').write(''.join(svg));print('roads',len(roads['major']),'trunk',len(roads['trunk']),'local',len(roads.get('local',[])))
