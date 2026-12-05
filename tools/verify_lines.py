"""Check actual apt.dat line geometry for shared segments after export."""
from pathlib import Path
import argparse,json,math
from shapely.geometry import LineString
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--package',type=Path,default=root/'build/X07_Layout_Update')
package=parser.parse_args().package
lines=[];active=None
for row in (package/'Earth nav data/apt.dat').read_text().splitlines():
    a=row.split()
    if row.startswith('120 '):active=[row[4:],[],None]
    elif active and a[0] in ('111','115'):
        lat,lon=map(float,a[1:3])
        active[1].append((lon*111195*math.cos(math.radians(27.894)),lat*111195))
        if len(a)>3:active[2]=a[3]
        if a[0]=='115':
            lines.append((active[0],LineString(active[1]),active[2]));active=None
overlaps=[]
for i,(name,line,style) in enumerate(lines):
    for other,second,other_style in lines[i+1:]:
        length=line.intersection(second).length
        if style==other_style and length>.2:
            overlaps.append(dict(lines=[name,other],overlap_m=length))
report=dict(apt_line_count=len(lines),same_style_partial_overlaps_over_20cm=overlaps,
    limits='Exact shared segments only; near-parallel doubles require reference/visual review.')
(package/'line-overlap-audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
assert not overlaps,'Duplicate partial paint segments found'
