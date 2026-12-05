"""Rebuild and verify airport geometry before copying the staged package."""
import contextlib
import io
import json
import math
from pathlib import Path
import runpy
from shapely.geometry import Point, LineString, Polygon

root=Path(__file__).resolve().parents[1]
with contextlib.redirect_stdout(io.StringIO()):
    airport=runpy.run_path(str(root/'tools/build.py'))
walkable=airport['pavement'].union(airport['runway_union'])
assert all(walkable.buffer(.2).covers(line) for _,line,_ in airport['paths'])
assert all(walkable.buffer(.2).covers(line) for _,line,_ in airport['curves'])
assert len(airport['holds'])==len(airport['encounters'])==11
assert len(airport['curves'])==0, 'Unreferenced automatic runway curves returned'
assert airport['exclusion_shape'].is_valid
assert airport['exclusion_shape'].covers(walkable)
for hold in airport['holds']:
    a,b=hold['points'][0],hold['points'][-1]
    vx,vy=b[0]-a[0],b[1]-a[1]
    dx,dy=hold['inward']
    assert (-vy)*dx+vx*dy>0, 'Holding-bar dashed side faces away from runway'
    assert airport['pavement'].buffer(.1).covers(LineString(hold['points'])),hold['name']+' leaves pavement'
for i,point in enumerate(airport['lights']):
    assert Point(point).distance(airport['pavement'])>=1.5
    assert all(math.dist(point,other)>=7.49 for other in airport['lights'][i+1:])
for _,point,_ in airport['parking']:
    assert airport['pavement'].covers(Point(point))
assert all(Point(p).distance(airport['pavement'])>=1.49 for p in airport['signs'])
# The reference inventory is separate from generated parking counts. Eleven
# paint-referenced east stands require eleven T stems, eleven crossbars and
# the internal guide. A future omission must fail this build.
trace=airport['east_apron_trace']
features={name:geom for name,geom in airport['east_apron_markings']}
assert len(features)==23 and len(trace['parking'])==11
assert 'EA-TAXI-U' in features
for stand in trace['parking']:
    stem=features[stand['id']+'-stem'];bar=features[stand['id']+'-crossbar']
    assert stem.distance(bar)<.02, stand['id']+' broken T marking'

# Conservative planar rectangles using Skyhawk published dimensions (11.0m
# span, 8.3m length). These are offline footprint checks, not taxi simulations.
# https://cessna.txtav.com/piston/cessna-skyhawk
footprints=[]
for stand in trace['parking']:
    lon,lat=stand['reference_center_lon_lat'];cx,cy=airport['fromll'](lat,lon)
    angle=math.radians(stand['heading_true_deg']);f=(math.sin(angle),math.cos(angle));r=(f[1],-f[0])
    box=Polygon([(cx+f[0]*a+r[0]*b,cy+f[1]*a+r[1]*b)
                 for a,b in [(-4.15,-5.5),(-4.15,5.5),(4.15,5.5),(4.15,-5.5)]])
    assert airport['pavement'].covers(box), stand['id']+' Skyhawk footprint leaves pavement'
    footprints.append((stand['id'],box))
for i,(name,box) in enumerate(footprints):
    for other,second in footprints[i+1:]:
        assert not box.intersects(second),name+' overlaps '+other

# The FBO starts must clear the observed building footprint, not just the
# generated pavement. The old first start lay inside this footprint.
building=Polygon([airport['fromll'](lat,lon) for lon,lat in airport['network_trace']['fbo_building']['coordinates_lon_lat']])
for name,(cx,cy),heading in airport['parking'][:3]:
    angle=math.radians(heading);f=(math.sin(angle),math.cos(angle));r=(f[1],-f[0])
    box=Polygon([(cx+f[0]*a+r[0]*b,cy+f[1]*a+r[1]*b)
                 for a,b in [(-4.15,-5.5),(-4.15,5.5),(4.15,5.5),(4.15,-5.5)]])
    assert airport['pavement'].covers(box),name+' footprint leaves pavement'
    assert box.distance(building)>3,name+' footprint too close to reference building'
    footprints.append((name,box))
for i,(name,box) in enumerate(footprints):
    assert all(not box.intersects(second) for _,second in footprints[i+1:]),name+' footprint overlap'
guide=features['EA-TAXI-U']
assert airport['pavement'].covers(guide.buffer(5.5)), 'Skyhawk guide corridor leaves pavement'
minimum_parked_guide_clearance=min(box.distance(guide) for _,box in footprints)
assert minimum_parked_guide_clearance>5.5, 'Parked aircraft intrudes into guide wing envelope'

# Airport-wide exact/near-exact duplicate and off-pavement line audit. Ordinary
# intersections and joins are permitted; duplicate complete geometries are not.
lines=[(name,LineString(pts),style) for name,pts,style in airport['markings']]
lines += [(name,line,1) for name,line,width in airport['curves']]
duplicates=[]
for i,(name,line,style) in enumerate(lines):
    assert line.length>.05, name+' degenerate line'
    assert walkable.buffer(.2).covers(line),name+' off pavement'
    for other,second,otherstyle in lines[i+1:]:
        if style==otherstyle and abs(line.length-second.length)<.05 and line.hausdorff_distance(second)<.05:
            duplicates.append([name,other])
assert not duplicates,duplicates
report={
    'geometry_passed':True,'guides_contained_on_pavement':True,
    'holding_bar_orientation_passed':True,'holding_positions':len(airport['holds']),
    'runway_lead_off_curves':len(airport['curves']),'lights':len(airport['lights']),
    'parking_starts':len(airport['parking']),
    'east_apron_positions':len(trace['parking']),'east_apron_T_patterns':11,
    'east_apron_internal_guide':True,'east_apron_reference_inventory_accounted_for':True,
    'fbo_footprints_clear_reference_building':True,
    'skyhawk_footprints_on_pavement':True,'skyhawk_parked_footprints_nonoverlapping':True,
    'skyhawk_internal_guide_wing_envelope_on_pavement':True,
    'minimum_parked_footprint_to_guide_m':round(minimum_parked_guide_clearance,3),
    'airport_line_geometries_checked':len(lines),'duplicate_complete_lines':duplicates,
    'operational_taxi_test':'pending - simulator intentionally not launched',
    'minimum_fixture_pair_spacing_m':round(min(math.dist(a,b) for i,a in enumerate(airport['lights']) for b in airport['lights'][i+1:]),3),
    'minimum_pavement_light_clearance_m':round(min(Point(p).distance(airport['pavement']) for p in airport['lights']),3),
    'lower_overlay_exclusion_covers_airport':True,
    'references':'Google Earth Pro registered overhead views; earlier Esri capture 2026-01-20 is not the Google photography date',
}
(airport['STAGE']/'geometry-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
