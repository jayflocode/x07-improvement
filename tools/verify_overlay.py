"""Check the distributable overlay after decoding it with official DSFTool."""
from pathlib import Path
import os, subprocess, tempfile, math, json

root=Path(__file__).resolve().parents[1]
package=root/'X07_Layout_Update'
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
    assert sum(l.startswith('OBJECT ') for l in rows)==175
    assert sum(l.startswith('OBJECT 3 ') for l in rows)==170
    assert sum(l.startswith('BEGIN_POLYGON 0 0 2') for l in rows)==16
    assert sum(l.startswith('BEGIN_POLYGON 1 0 2') for l in rows)==10
    lights=[tuple(map(float,l.split()[2:4])) for l in rows if l.startswith('OBJECT 3 ')]
    def distance(a,b):
        return math.hypot((a[0]-b[0])*111195*math.cos(math.radians(a[1])),(a[1]-b[1])*111195)
    minimum=min(distance(a,b) for i,a in enumerate(lights) for b in lights[i+1:])
    assert minimum>7.4, 'Compiled lights are too close'
    apt=(package/'Earth nav data/apt.dat').read_text().splitlines()
    assert sum(l.startswith('100 ') for l in apt)==2
    assert sum(l.startswith('1300 ') for l in apt)==12
    assert sum(l.startswith('20 ') for l in apt)==10
    assert not any(l.startswith('120 Taxiway edge lighting') for l in apt), 'Old generated lights remain'
    print(json.dumps({'dsf_round_trip':'passed','retained_objects':5,'fixed_lights':170,
        'lead_off_guides':16,'holding_bars':10,'holding_signs':10,
        'minimum_compiled_fixture_spacing_m':round(minimum,3)},indent=2))
