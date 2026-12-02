"""Rebuild and verify airport geometry before copying the staged package."""
import contextlib
import io
import json
import math
from pathlib import Path
import runpy
from shapely.geometry import Point, LineString

root=Path(__file__).resolve().parents[1]
with contextlib.redirect_stdout(io.StringIO()):
    airport=runpy.run_path(str(root/'tools/build.py'))
walkable=airport['pavement'].union(airport['runway_union'])
assert all(walkable.buffer(.2).covers(line) for _,line,_ in airport['paths'])
assert all(walkable.buffer(.2).covers(line) for _,line,_ in airport['curves'])
assert len(airport['holds'])==len(airport['encounters'])==10
assert len(airport['curves'])==16
assert airport['exclusion_shape'].is_valid
assert airport['exclusion_shape'].covers(walkable)
for hold in airport['holds']:
    a,b=hold['points'][0],hold['points'][-1]
    vx,vy=b[0]-a[0],b[1]-a[1]
    dx,dy=hold['inward']
    assert (-vy)*dx+vx*dy>0, 'Holding-bar dashed side faces away from runway'
    assert airport['pavement'].buffer(.1).covers(LineString(hold['points']))
for i,point in enumerate(airport['lights']):
    assert Point(point).distance(airport['pavement'])>=1.5
    assert all(math.dist(point,other)>=7.49 for other in airport['lights'][i+1:])
for _,point,_ in airport['parking']:
    assert airport['pavement'].covers(Point(point))
assert all(Point(p).distance(airport['pavement'])>=1.49 for p in airport['signs'])
report={
    'geometry_passed':True,'guides_contained_on_pavement':True,
    'holding_bar_orientation_passed':True,'holding_positions':len(airport['holds']),
    'runway_lead_off_curves':len(airport['curves']),'lights':len(airport['lights']),
    'parking_starts':len(airport['parking']),
    'minimum_fixture_pair_spacing_m':round(min(math.dist(a,b) for i,a in enumerate(airport['lights']) for b in airport['lights'][i+1:]),3),
    'minimum_pavement_light_clearance_m':round(min(Point(p).distance(airport['pavement']) for p in airport['lights']),3),
    'lower_overlay_exclusion_covers_airport':True,
    'recent_imagery_capture':'2026-01-20',
}
(airport['STAGE']/'geometry-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
