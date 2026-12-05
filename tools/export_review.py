"""Export built geometry as KML annotations for review in Google Earth Pro."""
import argparse
import contextlib
import io
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

parser=argparse.ArgumentParser()
parser.add_argument('output',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
with contextlib.redirect_stdout(io.StringIO()):
    airport=runpy.run_path(str(root/'tools/build.py'))
K='{http://www.opengis.net/kml/2.2}'
ET.register_namespace('',K[1:-1])
tree=ET.Element(K+'kml'); doc=ET.SubElement(tree,K+'Document')
ET.SubElement(doc,K+'name').text='X07 geometry review - annotations'
for name,color in [('measured','ffffff00'),('guidance','ffff00ff'),('holding','ff00a5ff'),('pavement','ff00ff00'),('old','ff0000ff')]:
    style=ET.SubElement(doc,K+'Style',id=name); line=ET.SubElement(style,K+'LineStyle')
    ET.SubElement(line,K+'color').text=color; ET.SubElement(line,K+'width').text='2'

def folder(name):
    f=ET.SubElement(doc,K+'Folder');ET.SubElement(f,K+'name').text=name
    return f

def line(parent,name,points,style):
    p=ET.SubElement(parent,K+'Placemark');ET.SubElement(p,K+'name').text=name
    ET.SubElement(p,K+'styleUrl').text='#'+style
    ls=ET.SubElement(p,K+'LineString');ET.SubElement(ls,K+'tessellate').text='1'
    ET.SubElement(ls,K+'coordinates').text=' '.join(f'{lon:.10f},{lat:.10f},0' for lat,lon in (airport['ll'](p) for p in points))

f=folder('Measured east apron paint - cyan')
for name,geom in airport['east_apron_markings']:
    line(f,name,list(geom.coords),'measured')
f=folder('Actual built pavement boundaries - green')
poly=airport['pavement']
line(f,'Airport pavement exterior',list(poly.exterior.coords),'pavement')
for i,ring in enumerate(poly.interiors):line(f,'Pavement island '+str(i),list(ring.coords),'pavement')
f=folder('Actual apt.dat paint - magenta')
for name,pts,style in airport['markings']:
    line(f,name,pts,'guidance')
f=folder('Actual DSF holding bars - orange')
for h in airport['holds']:
    line(f,h['name'],h['points'],'holding')
ET.indent(tree)
args.output.parent.mkdir(parents=True,exist_ok=True)
ET.ElementTree(tree).write(args.output,encoding='utf-8',xml_declaration=True)
print(args.output)
