from pathlib import Path
import sys, json, math, shutil, hashlib, datetime, os, subprocess
PROJECT=Path(__file__).resolve().parents[1]
WORK=PROJECT/'source'
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from PIL import Image, ImageDraw
from airfield_details import transitions,exit_guides,holding_positions,fixed_lights,write_overlay
SOURCE=WORK/'gateway-base'
STAGE=PROJECT/'build'/'X07_Layout_Update'
if STAGE.exists():
    assert STAGE.resolve().parent==(PROJECT/'build').resolve()
    shutil.rmtree(STAGE)
STAGE.parent.mkdir(exist_ok=True)
g=json.loads((WORK/'x07-imagery-georeference.json').read_text())['extent']
coslat=math.cos(math.radians(27.894))
sx=(g['xmax']-g['xmin'])/1200*coslat
sy=(g['ymax']-g['ymin'])/1000*coslat
def metric(p): return (p[0]*sx,-p[1]*sy)
def pixel(p): return (p[0]/sx,-p[1]/sy)
def ll(p):
    x=g['xmin']+p[0]/coslat; y=g['ymax']+p[1]/coslat
    return (math.degrees(2*math.atan(math.exp(y/6378137))-math.pi/2),math.degrees(x/6378137))
def coord(p):
    lat,lon=ll(p); return f'{lat:.8f} {lon:.8f}'
def smooth(points,passes=2):
    # Chaikin refinement retains the two connection endpoints.
    for _ in range(passes):
        q=[points[0]]
        for a,b in zip(points,points[1:]):
            q += [(a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25),(a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75)]
        q.append(points[-1]); points=q
    return points

# Digitized from the georeferenced aerial reference. Coordinates below are
# pixels in its 1200x1000 overview, not guessed geographic offsets.
routes=[
 ('A',35,[(114,894.7),(87,849),(80,834),(80,821),(88,812),(98,805),(965,293),(976,291),(984,296),(990,306),(1023.1,356.1)],2),
 ('B',35,[(568.6,99),(591,93),(600,94),(605,102),(608,116),(758,810),(762,827),(758,837),(748,841),(735,844),(731.9,830)],2),
 ('A midfield connector',35,[(347,757),(318,708),(315,695),(319,687),(334,666)],2),
 ('B north hangar access',25,[(610,111),(623,108)],0),
 ('B hangar access 2',25,[(640,276),(658,272),(666,275)],1),
 ('B hangar access 3',25,[(652,351),(669,353),(679,361)],1),
 ('B apron access',35,[(665,401),(686,435),(693,440),(702,441),(715,434)],2),
 ('B4',49.5,[(694,660),(706,659),(718,656),(726,655)],1),
 ('Terminal apron access',25,[(741,427),(731,402),(728,395)],1),
 ('East hangar apron access',25,[(791,400),(781,379)],0),
 ('East tie-down apron access',35,[(876,337),(883,348)],0),
]
paths=[]
for name,width,points,refine in routes:
    line=LineString([metric(p) for p in smooth(points,refine)])
    paths.append((name,line,width*.3048))

# Explicitly join the access guides to their parent centerlines. The old draft
# had endpoints near junctions rather than on the parent line.
joins={'A midfield connector':[(1,'A')], 'B north hangar access':[(0,'B')],
 'B hangar access 2':[(0,'B')], 'B hangar access 3':[(0,'B')],
 'B apron access':[(0,'B'),(1,'A')], 'B4':[(1,'B')],
 'Terminal apron access':[(0,'A')], 'East hangar apron access':[(0,'A')],
 'East tie-down apron access':[(1,'A')]}
parents={name:line for name,line,_ in paths if name in ('A','B')}
for i,(name,line,width) in enumerate(paths):
    pts=list(line.coords)
    for end,parent in joins.get(name,[]):
        index=0 if end==0 else -1; p=Point(pts[index]); route=parents[parent]
        assert p.distance(route)<30, 'Unexpected reference discrepancy at '+name
        pts[index]=route.interpolate(route.project(p)).coords[0]
    paths[i]=(name,LineString(pts),width)

apron_pixels=[
 ('North T-hangar west apron',[(599,98),(613,95),(648,257),(644,267),(634,269)]),
 ('South T-hangar apron',[(636,270),(657,266),(670,282),(680,322),(659,327),(650,292)]),
 ('Corporate hangar west apron',[(653,348),(675,349),(704,393),(719,406),(707,419),(695,412),(674,378)]),
 ('Terminal tie-down apron',[(697,354),(710,344),(748,374),(757,388),(733,404),(720,401)]),
 ('East hangar apron',[(752,371),(772,361),(795,364),(803,375),(775,392)]),
 ('Main east tie-down apron',[(819,285),(879,249),(923,322),(865,356),(846,336)]),
]
aprons=[(name,Polygon([metric(p) for p in pts])) for name,pts in apron_pixels]
surfaces=[line.buffer(width/2,quad_segs=8,cap_style=2,join_style=1) for _,line,width in paths]
surfaces += [poly for _,poly in aprons]
pavement=unary_union(surfaces).buffer(0).simplify(.12,preserve_topology=True)
assert pavement.is_valid
assert pavement.geom_type=='Polygon', 'A pavement connection is missing'

faa=json.loads((WORK/'x07-faa-runway-data.json').read_text())
ends={r['RWY_END_ID']:r for r in faa['APT_RWY_END.csv']}
def fromll(lat,lon):
    x=6378137*math.radians(float(lon)); y=6378137*math.log(math.tan(math.pi/4+math.radians(float(lat))/2))
    return ((x-g['xmin'])*coslat,(y-g['ymax'])*coslat)
rwylines=[]; rwy_surfaces=[]; rows=[]
for a,b,width,edge,marks in [('06','24',30.48,2,2),('17','35',22.86,0,1)]:
    p1=fromll(ends[a]['LAT_DECIMAL'],ends[a]['LONG_DECIMAL']); p2=fromll(ends[b]['LAT_DECIMAL'],ends[b]['LONG_DECIMAL'])
    line=LineString([p1,p2]); rwylines.append((a,b,line,width))
    rwy_surfaces.append(line.buffer(width/2,cap_style=2))
    rows.append(f'100 {width:.2f} 1 0 0.25 0 {edge} 0 {a} {coord(p1)} 0 0 {marks} 0 0 {1 if a=="06" else 0} {b} {coord(p2)} 0 0 {marks} 0 0 {1 if b=="24" else 0}')
    # Each defined route must intersect the modeled runway at its end connectors.
assert paths[0][1].distance(rwylines[0][2])<1
assert paths[1][1].distance(rwylines[1][2])<1

# Tie the runway-entry guide ends to the exact FAA runway axes.
for i,(name,line,width) in enumerate(paths):
    if name not in ('A','B','A midfield connector','B4'):continue
    pts=list(line.coords); runway=rwylines[0 if name in ('A','A midfield connector') else 1][2]
    for index in ([0,-1] if name in ('A','B') else [0]):
        p=Point(pts[index]); assert p.distance(runway)<5
        pts[index]=runway.interpolate(runway.project(p)).coords[0]
    paths[i]=(name,LineString(pts),width)
surfaces=[line.buffer(width/2,quad_segs=12,cap_style=2,join_style=1) for _,line,width in paths]
pavement=unary_union(surfaces+[p for _,p in aprons]).buffer(0)
encounters=transitions(paths,rwylines)
curves=exit_guides(encounters)
# Small turn fillets support the guidance, rather than drawing guides across grass.
pavement=unary_union([pavement]+[c.buffer(w/2,quad_segs=12,cap_style=2) for _,c,w in curves]).buffer(0).simplify(.08,preserve_topology=True)
assert pavement.is_valid and pavement.geom_type=='Polygon'
runway_union=unary_union(rwy_surfaces)
for name,curve,width in curves:
    assert pavement.union(runway_union).buffer(.2).covers(curve),name+' leaves pavement'
holds=holding_positions(encounters,pavement)

out=['A','1200 X07 local layout update - FAA 2026-11-26 and georeferenced aerial reference','','1 127 0 0 X07 Lake Wales Muni',
 '1302 city Lake Wales','1302 country United States','1302 state Florida','1302 local_code X07','1302 region_code K7','1302 gui_label 3D',
 '1302 datum_lat 27.89321083','1302 datum_lon -81.62145888','1302 transition_alt 18000','1302 transition_level 18000']+rows
polys=list(pavement.geoms) if pavement.geom_type=='MultiPolygon' else [pavement]
for i,p in enumerate(polys):
    p=orient(p,sign=1)
    out.append(f'110 1 0.00 0.0 X07 taxiway and apron pavement {i+1}')
    for ring in [p.exterior,*p.interiors]:
        pts=list(ring.coords)[:-1]
        for j,point in enumerate(pts): out.append(f'{113 if j==len(pts)-1 else 111} {coord(point)}')

markings=[]
def marking(name,pts,style):
    if len(pts)<2:return
    out.append('120 '+name)
    for i,p in enumerate(pts): out.append(f'{115 if i==len(pts)-1 else 111} {coord(p)}'+(' '+str(style) if i<len(pts)-1 else ''))
    markings.append((name,pts,style))
for name,line,width in paths: marking(name+' centerline',list(line.coords),1)

# Holding bars and runway lead-offs use DSF .lin overlays, explicitly draped
# over the pavement, including runway surfaces. Do not duplicate them in apt.dat.
hold_count=len(holds)

# General aviation parking observed on the two tie-down aprons.
parking=[]
for name,x,y,heading in [
 ('West apron 1',721,370,240),('West apron 2',729,382,240),('West apron 3',738,393,240),
 ('East apron 1',846,278,240),('East apron 2',860,270,240),('East apron 3',874,262,240),
 ('East apron 4',892,278,150),('East apron 5',900,292,150),('East apron 6',908,306,150),
 ('East apron 7',889,326,60),('East apron 8',875,334,60),('East apron 9',861,342,60),
]:
    p=metric((x,y))
    assert pavement.buffer(2).covers(Point(p)),name+' outside apron'
    assert all(Point(p).distance(r)>w/2+25 for _,_,r,w in rwylines),name+' too close to runway'
    out += [f'1300 {coord(p)} {heading} tie_down props {name}','1301 A general_aviation']
    # Nose direction is true heading; short lead-in guides remain on pavement.
    dx=math.sin(math.radians(heading)); dy=math.cos(math.radians(heading))
    lead=[(p[0]-dx*9,p[1]-dy*9),(p[0]+dx*3,p[1]+dy*3)]
    if pavement.buffer(.5).covers(LineString(lead)): marking(name+' guide',lead,1)
    parking.append((name,p,heading))

# Explicit fixtures replace apt.dat light strings, giving deterministic spacing.
lights,light_audit=fixed_lights(paths,pavement,rwylines,aprons,parking,holds)
light_setback=2.0

# Mandatory holding signs accompany each holding bar, outside the pavement.
signs=[]
for hold in holds:
    px,py=hold['center'];dx,dy=hold['inward']; sign_point=None
    for side in (1,-1):
        for distance in (hold['width']/2+3,hold['width']/2+5,hold['width']/2+8):
            candidate=Point(px-dy*distance*side,py+dx*distance*side)
            if candidate.distance(pavement)>=1.5 and all(candidate.distance(Point(p))>3 for p in lights):
                sign_point=candidate.coords[0];break
        if sign_point:break
    assert sign_point, 'No clear sign location at '+hold['name']
    heading=math.degrees(math.atan2(dx,dy))%360
    runway=hold['runway_line'];q=Point(hold['q']);a,b=hold['runway'].split('-')
    if q.distance(Point(runway.coords[0]))<25: label=a.lstrip('0')
    elif q.distance(Point(runway.coords[-1]))<25: label=b.lstrip('0')
    else:
        end=runway.coords[0]; left_score=(end[0]-px)*(-dy)+(end[1]-py)*dx
        label=(a+'-'+b) if left_score>0 else (b+'-'+a)
    location='A' if hold['route'].startswith('A') else 'B'
    out.append(f'20 {coord(sign_point)} {heading:.2f} 0 1 {{@L}}{location}{{@R}}{label}')
    signs.append(sign_point)

# PAPI angles/types follow FAA data. Positions are approximations using a
# level-runway TCH construction, not surveyed fixture coordinates.
for a,b,rwy,width in rwylines:
    for end,reverse,side in [(a,False,1),(b,True,1 if b!='17' else -1)]:
        row=ends[end]; start=rwy.coords[-1] if reverse else rwy.coords[0]; finish=rwy.coords[0] if reverse else rwy.coords[-1]
        dx,dy=finish[0]-start[0],finish[1]-start[1]; n=math.hypot(dx,dy); dx/=n;dy/=n
        angle=float(row['VISUAL_GLIDE_PATH_ANGLE']); along=float(row['THR_CROSSING_HGT'])*.3048/math.tan(math.radians(angle))
        side=-1 if row['VGSI_CODE'].endswith('R') else 1
        p=(start[0]+dx*along-dy*(width/2+15)*side,start[1]+dy*along+dx*(width/2+15)*side)
        kind=2 if row['VGSI_CODE'].startswith('P4') else (7 if side==1 else 8)
        heading=math.degrees(math.atan2(dx,dy))%360
        out.append(f'21 {coord(p)} {kind} {heading:.2f} {angle:.2f} PAPI {end}')

# Keep the existing beacon/windsocks and original Gateway object placements.
old=(WORK/'x07-default-apt.dat').read_text().splitlines()
out += [l for l in old if l.startswith(('18 ','19 '))]
out += ['1051 122800 CTAF/UNICOM','1050 124225 AWOS','99']
shutil.copytree(SOURCE,STAGE)
(STAGE/'Earth nav data'/'apt.dat').write_text('\n'.join(out)+'\n',encoding='utf-8')
dsf_tool=Path(os.environ.get('DSFTOOL','DSFTool'))
dsf_text=STAGE/'overlay-source.txt'
exclusion_shape=orient(unary_union([pavement,runway_union]).convex_hull.buffer(25,join_style=2).simplify(5),sign=1)
exclusion_points=[ll(p) for p in list(exclusion_shape.exterior.coords)[:-1]]
west=min(lon for lat,lon in exclusion_points);east=max(lon for lat,lon in exclusion_points)
south=min(lat for lat,lon in exclusion_points);north=max(lat for lat,lon in exclusion_points)
exclusion=f'{west:.6f}/{south:.6f}/{east:.6f}/{north:.6f};'
# Match WED_DSFExport.cpp: vertex components use '/', vertices use ','.
exclusion+=','.join(f'{lon:.6f}/{lat:.6f}' for lat,lon in exclusion_points)
assert len('PROPERTY sim/exclude_pol '+exclusion)<500, 'DSFTool truncates long text-property lines'
write_overlay(dsf_text,(WORK/'gateway-objects.dsf.txt').read_text(),curves,holds,lights,ll,exclusion)
dsf_path=STAGE/'Earth nav data'/'+20-090'/'+27-082.dsf'
result=subprocess.run([str(dsf_tool),'--text2dsf',str(dsf_text),str(dsf_path)],capture_output=True,text=True)
assert result.returncode==0, result.stdout+'\n'+result.stderr
report={'runways':[{'ends':a+'/'+b,'length_m':round(r.length,2),'width_m':w} for a,b,r,w in rwylines],
 'taxiway_widths_ft':{n:w/.3048 for n,_,w in paths},'parking_positions':len(parking),'holding_position_markings':hold_count,
 'version':'0.2.0','runway_exit_guides':len(curves),'holding_signs':len(signs),'fixture_audit':light_audit,
 'runway_connection_branches':len(encounters),'missing_connections':0,
 'pavement_valid':pavement.is_valid,'pavement_components':len(polys),'edge_light_setback_m':light_setback,
 'edge_lights_exclude_aprons_and_parking':True,'runtime_verified':False,
 'lower_overlay_exclusions':['objects','lines','polygons','strings'],
 'source':'Gateway #66839, FAA NASR 2026-11-26, Esri World Imagery and 2023 airport plan',
 'limits':'Aerial digitization, not a surveyed replica. Existing hangar/FBO object placements preserved. No real-world navigation use.'}
(STAGE/'LOCAL_UPDATE.json').write_text(json.dumps(report,indent=2))
(STAGE/'README_LOCAL_UPDATE.txt').write_text('Local X07 layout update.\nTaxiways and aprons traced from georeferenced Esri reference imagery; A/B widths from airport plan.\nRunway endpoints and dimensions from FAA NASR 2026-11-26.\nOriginal Gateway #66839 hangar/FBO/fuel objects preserved for AEP replacement.\nNot an official Gateway release or surveyed airport reconstruction.\n',encoding='utf-8')

(STAGE/'verification.json').write_text(json.dumps(report,indent=2))
for document in ('README.md','CHANGELOG.md'):
    shutil.copy2(PROJECT/document,STAGE/document)
print(json.dumps(report,indent=2))
