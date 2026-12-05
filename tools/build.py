from pathlib import Path
import sys, json, math, shutil, hashlib, datetime, os, subprocess
PROJECT=Path(__file__).resolve().parents[1]
WORK=PROJECT/'source'
east_apron_trace=json.loads((WORK/'x07-east-apron-trace.json').read_text())
network_trace=json.loads((WORK/'x07-network-trace.json').read_text())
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
def fromll(lat,lon):
    x=6378137*math.radians(float(lon)); y=6378137*math.log(math.tan(math.pi/4+math.radians(float(lat))/2))
    return ((x-g['xmin'])*coslat,(y-g['ymax'])*coslat)
def smooth(points,passes=2):
    # Chaikin refinement retains the two connection endpoints.
    for _ in range(passes):
        q=[points[0]]
        for a,b in zip(points,points[1:]):
            q += [(a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25),(a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75)]
        q.append(points[-1]); points=q
    return points

# Source paint and pavement routes are separate: runway-axis connectors are
# geometry-only extensions, not permission to paint over runway markings.
faa=json.loads((WORK/'x07-faa-runway-data.json').read_text())
ends={r['RWY_END_ID']:r for r in faa['APT_RWY_END.csv']}
axes={a+'-'+b:LineString([fromll(ends[e]['LAT_DECIMAL'],ends[e]['LONG_DECIMAL']) for e in (a,b)])
      for a,b in [('06','24'),('17','35')]}
paths=[];painted_paths={}
for route in network_trace['paths']:
    name=route['name'];pts=[fromll(lat,lon) for lon,lat in route['coordinates_lon_lat']]
    for connection in route['runway_connections']:
        runway,which=connection.split(':'); index=0 if which=='start' else -1
        p=Point(pts[index]);axis=axes[runway];q=axis.interpolate(axis.project(p)).coords[0]
        assert p.distance(Point(q))<45, name+' unexpected runway reference distance'
        if index==0:pts.insert(0,q)
        else:pts.append(q)
    paths.append((name,LineString(pts),route['width_m']))
    if route['paint_coordinates_lon_lat']:
        painted_paths[name]=LineString([fromll(lat,lon) for lon,lat in route['paint_coordinates_lon_lat']])
# Preserve access pavement to the separate east hangar, without a guessed line.
paths.append(('East hangar apron access',LineString([metric((791,400)),metric((781,379))]),25*.3048))
for name,key in [('East tie-down apron access','eastbound_lon_lat'),('East apron westbound branch','westbound_lon_lat')]:
    line=LineString([fromll(lat,lon) for lon,lat in east_apron_trace['entrance'][key]])
    paths.append((name,line,35*.3048));painted_paths[name]=line
joins={'A midfield connector':[(1,'A')],
 'A midfield westbound branch':[(0,'A midfield connector'),(1,'A')],
 'B north hangar access':[(0,'B')], 'B hangar access 2':[(0,'B')],
 'B hangar access 3':[(0,'B')], 'B apron access':[(0,'B')],
 'FBO north southbound branch':[(0,'B'),(1,'B apron access')],
 'B4':[(1,'B')], 'B4 southbound branch':[(0,'B4'),(1,'B')],
 'B north runway connector':[(1,'B')],
 'B north connector southbound branch':[(0,'B north runway connector'),(1,'B')],
 'Terminal apron access':[(1,'A')],
 'Terminal apron eastbound branch':[(0,'Terminal apron access'),(1,'A')],
 'East hangar apron access':[(0,'A')],
 'East tie-down apron access':[(1,'A')],
 'East apron westbound branch':[(0,'East tie-down apron access'),(1,'A')]}
parents={name:line for name,line,_ in paths}
for i,(name,line,width) in enumerate(paths):
    pts=list(line.coords)
    for end,parent in joins.get(name,[]):
        index=0 if end==0 else -1;p=Point(pts[index]);route=parents[parent]
        assert p.distance(route)<30, 'Unexpected reference discrepancy at '+name
        pts[index]=route.interpolate(route.project(p)).coords[0]
        if name in painted_paths:
            paint=list(painted_paths[name].coords);pp=Point(paint[index])
            assert pp.distance(route)<30,name+' paint join discrepancy'
            paint[index]=route.interpolate(route.project(pp)).coords[0]
            painted_paths[name]=LineString(paint)
    paths[i]=(name,LineString(pts),width);parents[name]=paths[i][1]

apron_pixels=[
 ('North T-hangar west apron',[(599,98),(613,95),(648,257),(644,267),(634,269)]),
 ('South T-hangar apron',[(636,270),(657,266),(670,282),(680,322),(659,327),(650,292)]),
 ('Corporate hangar west apron',[(653,348),(675,349),(704,393),(719,406),(707,419),(695,412),(674,378)]),
 ('Terminal tie-down apron',[(697,354),(710,344),(748,374),(757,388),(733,404),(720,401)]),
 ('East hangar apron',[(752,371),(772,361),(795,364),(803,375),(775,392)]),
 ('Main east tie-down apron',[(819,285),(879,249),(923,322),(865,356),(846,336)]),
]
apron_overrides={p['name']:Polygon([fromll(lat,lon) for lon,lat in p['coordinates_lon_lat']])
                 for p in network_trace['aprons']}
apron_overrides['Main east tie-down apron']=Polygon([fromll(lat,lon) for lon,lat in east_apron_trace['apron_boundary_lon_lat']])
aprons=[(name,apron_overrides.get(name,Polygon([metric(p) for p in pts]))) for name,pts in apron_pixels]
junction_pavement=[Polygon([fromll(lat,lon) for lon,lat in p['coordinates_lon_lat']])
                   for p in network_trace['junction_pavement']]
assert all(p.is_valid for p in junction_pavement), 'Invalid traced junction boundary'
surfaces=[line.buffer(width/2,quad_segs=12,cap_style=2,join_style=1) for _,line,width in paths]
pavement=unary_union(surfaces+[poly for _,poly in aprons]+junction_pavement).buffer(0)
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

# The routes already use FAA-axis geometry endpoints. No generic mirrored
# runway paint is added: dark wear tracks are not evidence of painted guides.
encounters=transitions(paths,rwylines,additional_routes={'B north runway connector'})
curves=[]
runway_union=unary_union(rwy_surfaces)
holds=[]
for ref in network_trace['holds']:
    pts=[fromll(lat,lon) for lon,lat in ref['coordinates_lon_lat']]
    line=LineString(pts);p=line.interpolate(.5,normalized=True).coords[0]
    a,b=ref['runway'].split('-');runway=axes[ref['runway']]
    q=runway.interpolate(runway.project(Point(p))).coords[0]
    dx,dy=q[0]-p[0],q[1]-p[1];norm=math.hypot(dx,dy);inward=(dx/norm,dy/norm)
    if -(pts[-1][1]-pts[0][1])*inward[0]+(pts[-1][0]-pts[0][0])*inward[1]<0:pts.reverse()
    holds.append(dict(name=ref['id']+' observed holding marking',points=pts,center=p,inward=inward,
        runway=ref['runway'],route=ref['route'],width=line.length,q=q,runway_line=runway,reference_id=ref['id']))
assert len(holds)==len(encounters), 'Reference hold inventory and runway encounters differ'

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
for name,line in painted_paths.items():
    clipped=line.difference(runway_union.buffer(.1))
    parts=list(clipped.geoms) if hasattr(clipped,'geoms') else [clipped]
    for i,part in enumerate(parts):
        if part.geom_type=='LineString' and part.length>.1:
            marking(name+' centerline'+(' part '+str(i+1) if len(parts)>1 else ''),list(part.coords),1)

# Holding bars and runway lead-offs use DSF .lin overlays, explicitly draped
# over the pavement, including runway surfaces. Do not duplicate them in apt.dat.
hold_count=len(holds)

# FBO positions are explicitly unmarked simulator starts, not invented stands.
# The old first position intersected the visible building footprint.
parking=[]
for stand in network_trace['fbo_parking']:
    lon,lat=stand['reference_center_lon_lat'];p=fromll(lat,lon);heading=stand['heading_true_deg']
    assert pavement.covers(Point(p)),stand['name']+' outside apron'
    out += [f"1300 {coord(p)} {heading:.2f} tie_down props {stand['name']}",'1301 A general_aviation']
    parking.append((stand['name'],p,heading))

# Replace generic east-apron guides with the geographically registered paint.
# The internal U guide has two open ends in the reference; do not invent links.
east_apron_markings=[]
for feature in east_apron_trace['markings']:
    pts=[fromll(lat,lon) for lon,lat in feature['coordinates_lon_lat']]
    assert pavement.buffer(.2).covers(LineString(pts)), feature['id']+' leaves pavement'
    marking(feature['name'],pts,feature['style'])
    east_apron_markings.append((feature['id'],LineString(pts)))
for stand in east_apron_trace['parking']:
    lon,lat=stand['reference_center_lon_lat']; p=fromll(lat,lon)
    assert pavement.covers(Point(p)), stand['id']+' outside apron'
    heading=stand['heading_true_deg']
    out += [f"1300 {coord(p)} {heading:.2f} tie_down props {stand['name']}", '1301 A general_aviation']
    parking.append((stand['name'],p,heading))

# Explicit fixtures replace apt.dat light strings, giving deterministic spacing.
# Fixtures must follow the corrected taxiway pavement. The same fixture asset,
# emission, spacing targets and clearance checks are retained. Runtime review
# remains pending for these revised locations.
lights,light_audit=fixed_lights(paths,pavement,rwylines,aprons,parking,holds)
light_setback=2.0

# Mandatory holding signs accompany each holding bar, outside the pavement.
signs=[]
for hold in holds:
    px,py=hold['center'];dx,dy=hold['inward']; sign_point=None
    for side in (1,-1):
        for distance in (hold['width']/2+3,hold['width']/2+5,hold['width']/2+8,
                         hold['width']/2+12,hold['width']/2+16):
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
 'version':'0.3.0-candidate','runway_exit_guides':len(curves),'holding_signs':len(signs),'fixture_audit':light_audit,
 'east_apron':{'parking_positions':len(east_apron_trace['parking']),
   'T_markings':len(east_apron_trace['parking']),'internal_taxi_guides':1,
   'source_file':'source/x07-east-apron-trace.json','runtime_verified':False},
 'runway_connection_branches':len(encounters),'missing_connections':0,
 'pavement_valid':pavement.is_valid,'pavement_components':len(polys),'edge_light_setback_m':light_setback,
 'edge_lights_exclude_aprons_and_parking':True,'runtime_verified':False,
 'lower_overlay_exclusions':['objects','lines','polygons','strings'],
 'source':'Gateway #66839, FAA NASR 2026-11-26, Google Earth Pro native/registered overhead traces, earlier Esri reference and 2023 airport plan',
 'limits':'Aerial digitization, not a surveyed replica. Existing hangar/FBO object placements preserved. No real-world navigation use.'}
(STAGE/'LOCAL_UPDATE.json').write_text(json.dumps(report,indent=2))
(STAGE/'README_LOCAL_UPDATE.txt').write_text('Local X07 0.3.0 candidate.\nParking, internal apron guide, taxiway paint and holding locations traced in Google Earth Pro.\nRunway endpoints and dimensions from FAA NASR 2026-11-26.\nOriginal Gateway #66839 hangar/FBO/fuel objects preserved for AEP replacement.\nSimulator flight/taxi test pending with the user; prior 0.2 runtime checks do not verify this candidate.\nNot an official Gateway release or surveyed airport reconstruction.\n',encoding='utf-8')

(STAGE/'verification.json').write_text(json.dumps(report,indent=2))
for document in ('README.md','CHANGELOG.md'):
    shutil.copy2(PROJECT/document,STAGE/document)
print(json.dumps(report,indent=2))
