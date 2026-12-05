"""Check the distributable overlay after decoding it with official DSFTool."""
from pathlib import Path
import os, subprocess, tempfile, math, json

root=Path(__file__).resolve().parents[1]
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--package',type=Path,default=root/'build'/'X07_Layout_Update')
package=parser.parse_args().package
tool=os.environ.get('DSFTOOL','DSFTool')
dsf=package/'Earth nav data/+20-090/+27-082.dsf'
with tempfile.TemporaryDirectory(prefix='x07-verify-') as scratch:
    decoded=Path(scratch)/'overlay.txt'
    process=subprocess.run([tool,'--dsf2text',str(dsf),str(decoded)],capture_output=True,text=True)
    assert process.returncode==0,process.stderr
    rows=decoded.read_text().splitlines()
    for kind in ('obj','lin','pol','str'):
        property_line=next(l for l in rows if l.startswith(f'PROPERTY sim/exclude_{kind} '))
        source_line=next(l for l in (package/'overlay-source.txt').read_text().splitlines()
            if l.startswith(f'PROPERTY sim/exclude_{kind} '))
        assert property_line==source_line, 'Exclusion property changed/truncated during compilation'
        rectangle,vertices=property_line.split(' ',2)[2].split(';')
        assert len(rectangle.split('/'))==4
        assert len(vertices.split(','))>=3
        assert all(len(pair.split('/'))==2 for pair in vertices.split(','))
    assert sum(l.startswith('OBJECT ') for l in rows)==187
    assert sum(l.startswith('OBJECT 3 ') for l in rows)==182
    assert sum(l.startswith('BEGIN_POLYGON 0 0 2') for l in rows)==0
    assert sum(l.startswith('BEGIN_POLYGON 1 0 2') for l in rows)==11
    lights=[tuple(map(float,l.split()[2:4])) for l in rows if l.startswith('OBJECT 3 ')]
    def distance(a,b):
        return math.hypot((a[0]-b[0])*111195*math.cos(math.radians(a[1])),(a[1]-b[1])*111195)
    minimum=min(distance(a,b) for i,a in enumerate(lights) for b in lights[i+1:])
    assert minimum>7.4, 'Compiled lights are too close'
    apt=(package/'Earth nav data/apt.dat').read_text().splitlines()
    assert sum(l.startswith('100 ') for l in apt)==2
    assert sum(l.startswith('1300 ') for l in apt)==14
    assert sum(l.startswith('20 ') for l in apt)==11
    assert not any(l.startswith('120 Taxiway edge lighting') for l in apt), 'Old generated lights remain'
    # Verify coordinates survive binary compilation, including each hold endpoint.
    source=(package/'overlay-source.txt').read_text().splitlines()
    # DSFTool reorders primitives into coordinate pools. Match each complete
    # primitive once, preserving polygon endpoint order (hold-bar orientation).
    def primitives(lines):
        result=[];active=None
        for line in lines:
            a=line.split()
            if line.startswith('OBJECT '):
                result.append((tuple(a[:2]),[tuple(map(float,a[2:4]))]))
            elif line.startswith('BEGIN_POLYGON '):active=[tuple(a),[]]
            elif line.startswith('POLYGON_POINT '):active[1].append(tuple(map(float,a[1:3])))
            elif line=='END_POLYGON':result.append(active);active=None
        return result
    wanted=primitives(source);actual=primitives(rows)
    assert len(wanted)==len(actual)
    errors=[]
    for kind,points in wanted:
        candidates=[(max(distance(p,q) for p,q in zip(points,coords)),i)
                    for i,(tag,coords) in enumerate(actual) if tag==kind and len(coords)==len(points)]
        assert candidates,'Missing compiled primitive'
        error,index=min(candidates);actual.pop(index);errors.append(error)
    assert max(errors)<.12, 'DSF coordinate error exceeds 12cm'
    report={'dsf_round_trip':'passed','retained_objects':5,'fixed_lights':182,
        'lead_off_guides':0,'holding_bars':11,'holding_signs':11,
        'coordinates_checked':len(errors),'maximum_compiled_coordinate_error_m':round(max(errors),4),
        'minimum_compiled_fixture_spacing_m':round(minimum,3)}
    (package/'overlay-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
