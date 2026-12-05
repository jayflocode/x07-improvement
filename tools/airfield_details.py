"""Construct and audit runway transitions, holding positions and fixed lights."""
import math
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points, unary_union

def unit(v):
    n=math.hypot(*v)
    return (v[0]/n,v[1]/n)

def transitions(paths, runways, additional_routes=()):
    """Enumerate each actual route/runway encounter and each paved branch."""
    encounters=[]; seen=[]
    for name,line,width in paths:
        if name not in {'A','B','A midfield connector','B4',*additional_routes}:
            continue
        for a,b,runway,rwidth in runways:
            cross=line.intersection(runway)
            hits=list(cross.geoms) if hasattr(cross,'geoms') else [cross]
            hits=[h for h in hits if h.geom_type=='Point']
            # Projected endpoint joins can differ from the axis by floating-point
            # roundoff. Check both ends even when another crossing was found;
            # otherwise the second runway-end entry can silently disappear.
            for endpoint in (line.coords[0],line.coords[-1]):
                p=Point(endpoint)
                if p.distance(runway)<.01:
                    hit=nearest_points(runway,p)[0]
                    if not any(hit.distance(old)<.1 for old in hits):hits.append(hit)
            if not hits and line.distance(runway)<1.2:
                hits=[nearest_points(runway,line)[0]]
            for hit in hits:
                q=hit.coords[0]
                if any(n==name and aa==a and hit.distance(Point(prev))<2 for n,aa,prev in seen):continue
                seen.append((name,a,q))
                s=line.project(hit)
                for direction in (-1,1):
                    available=s if direction<0 else line.length-s
                    if available<7:continue
                    def branch(t,s=s,direction=direction,line=line):
                        return line.interpolate(max(0,min(line.length,s+direction*t))).coords[0]
                    encounters.append(dict(name=name,line=line,width=width,a=a,b=b,runway=runway,
                        rwidth=rwidth,q=q,station=s,direction=direction,available=available,branch=branch))
    return encounters

def exit_guides(encounters):
    curves=[]
    for e in encounters:
        r=e['runway']; q=e['q']; sr=r.project(Point(q)); u=unit((r.coords[-1][0]-r.coords[0][0],r.coords[-1][1]-r.coords[0][1]))
        radius=min(14,e['available']*.65)
        if radius<5:continue
        for side in (-1,1):
            if not 1<sr+side*radius<r.length-1:continue
            p0=(q[0]+u[0]*side*radius,q[1]+u[1]*side*radius)
            p3=e['branch'](radius)
            p2sample=e['branch'](max(0,radius-2))
            tangent=unit((p3[0]-p2sample[0],p3[1]-p2sample[1]))
            p1=(p0[0]-u[0]*side*radius*.5523,p0[1]-u[1]*side*radius*.5523)
            p2=(p3[0]-tangent[0]*radius*.5523,p3[1]-tangent[1]*radius*.5523)
            pts=[]
            for i in range(33):
                t=i/32; v=1-t
                pts.append(tuple(v**3*p0[j]+3*v*v*t*p1[j]+3*v*t*t*p2[j]+t**3*p3[j] for j in (0,1)))
            curves.append((f"{e['name']} runway {e['a']}-{e['b']} lead-off {len(curves)+1}",LineString(pts),e['width']))
    return curves

def holding_positions(encounters,pavement):
    holds=[]
    for e in encounters:
        # Local simulation placement; exact field markings remain an imagery check.
        clearance=43 if e['a']=='06' else 36
        target=e['runway'].buffer(clearance)
        s0=e['station']; sign=e['direction']; line=e['line']
        # First outward crossing of the runway protection envelope.
        last=Point(e['branch'](0)); distance=None
        for k in range(1,math.ceil(e['available'])+1):
            now=Point(e['branch'](min(k,e['available'])))
            if target.covers(last) and not target.covers(now):
                lo=max(0,k-1);hi=min(k,e['available'])
                for _ in range(25):
                    mid=(lo+hi)/2
                    if target.covers(Point(e['branch'](mid))):lo=mid
                    else:hi=mid
                distance=(lo+hi)/2;break
            last=now
        if distance is None:raise AssertionError('No holding position on '+e['name']+' runway '+e['a'])
        p=e['branch'](distance)
        near=nearest_points(Point(p),e['runway'])[1].coords[0]
        inward=unit((near[0]-p[0],near[1]-p[1]))
        # Texture left = dashed; texture right = solid, as in X-Plane's 4/54 .lin.
        tangent=(inward[1],-inward[0])
        ray=LineString([(p[0]-tangent[0]*45,p[1]-tangent[1]*45),(p[0]+tangent[0]*45,p[1]+tangent[1]*45)])
        clipped=ray.intersection(pavement)
        parts=list(clipped.geoms) if hasattr(clipped,'geoms') else [clipped]
        parts=[part for part in parts if part.geom_type=='LineString' and part.distance(Point(p))<.1]
        assert len(parts)==1, 'Ambiguous hold-bar pavement cross-section'
        pts=list(parts[0].coords)
        if (pts[-1][0]-pts[0][0])*tangent[0]+(pts[-1][1]-pts[0][1])*tangent[1]<0:pts.reverse()
        assert LineString(pts).length>=e['width']*.98
        holds.append(dict(name=f"{e['name']} hold runway {e['a']}-{e['b']}",points=pts,center=p,inward=inward,
            runway=e['a']+'-'+e['b'],route=e['name'],width=e['width'],q=e['q'],runway_line=e['runway']))
    return holds

def fixed_lights(paths,pavement,runways,aprons,parking,holds):
    points=[]; setbacks=[]
    runway_keepout=unary_union([r.buffer(width/2+12,cap_style=3) for _,_,r,width in runways])
    apron_keepout=unary_union([p.buffer(3) for _,p in aprons])
    for name,route,width in paths:
        if name not in ('A','B','A midfield connector','B4'):continue
        for side in (-1,1):
            offset=route.offset_curve(side*(width/2+2.0),quad_segs=12)
            parts=list(offset.geoms) if hasattr(offset,'geoms') else [offset]
            for edge in parts:
                station=0
                while station<=edge.length:
                    p=edge.interpolate(station)
                    before=edge.interpolate(max(0,station-5)); after=edge.interpolate(min(edge.length,station+5))
                    middle=edge.interpolate(station)
                    v1=(middle.x-before.x,middle.y-before.y);v2=(after.x-middle.x,after.y-middle.y)
                    turn=0
                    if math.hypot(*v1)>0.01 and math.hypot(*v2)>0.01:
                        u1,u2=unit(v1),unit(v2);turn=math.degrees(math.acos(max(-1,min(1,u1[0]*u2[0]+u1[1]*u2[1]))))
                    if (p.distance(pavement)>=1.5 and not runway_keepout.covers(p)
                        and not apron_keepout.covers(p) and all(p.distance(Point(c))>=8 for _,c,_ in parking)
                        and all(p.distance(LineString(h['points']))>=3 for h in holds)
                        and all(p.distance(Point(old))>=7.5 for old in points)):
                        points.append(p.coords[0]);setbacks.append(p.distance(pavement))
                    station+=10 if turn>7 else 30
    assert points
    return points,dict(count=len(points),minimum_pavement_clearance_m=round(min(setbacks),3),
        straight_target_spacing_m=30,curve_target_spacing_m=10,minimum_pair_spacing_m=7.5,
        nominal_edge_setback_m=2.0)

def write_overlay(path,base_text,curves,holds,lights,ll,exclusion):
    # .lin polygons are explicitly open: parameter 0, longitude/latitude only.
    text=base_text.split('# Result code:')[0].rstrip()+'\n'
    # Lower overlays use the old airport layout; retain library replacements.
    for kind in ('obj','lin','pol','str'):
        text+=f'PROPERTY sim/exclude_{kind} {exclusion}\n'
    text+='OBJECT_DEF lib/airport/lights/slow/taxi_edge.obj\n'
    text+='POLYGON_DEF lib/airport/lines/51_single_taxi_b.lin\n'
    text+='POLYGON_DEF lib/airport/lines/54_double_hold_b.lin\n'
    text+='FILTER 0\n'
    for _,line,_ in curves:
        text+='BEGIN_POLYGON 0 0 2\nBEGIN_WINDING\n'
        for point in line.coords:
            lat,lon=ll(point);text+=f'POLYGON_POINT {lon:.9f} {lat:.9f}\n'
        text+='END_WINDING\nEND_POLYGON\n'
    for hold in holds:
        text+='BEGIN_POLYGON 1 0 2\nBEGIN_WINDING\n'
        for point in hold['points']:
            lat,lon=ll(point);text+=f'POLYGON_POINT {lon:.9f} {lat:.9f}\n'
        text+='END_WINDING\nEND_POLYGON\n'
    for point in lights:
        lat,lon=ll(point);text+=f'OBJECT 3 {lon:.9f} {lat:.9f} 0.0\n'
    path.write_text(text,encoding='utf-8')
