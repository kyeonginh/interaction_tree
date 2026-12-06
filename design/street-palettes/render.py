"""Render a proposal with blender -b -P render.py -- A (or B, C)."""
import math,runpy,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
root=HERE.parents[1]
out=Path('/tmp/xmas-streets')
out.mkdir(exist_ok=True)
key=sys.argv[-1]
name,night,red,wall,green,road,lot,gold,snow=json.loads((HERE/'palettes.json').read_text())[key]
p=runpy.run_path(str(root/'design/town-study/render.py'))
scene=p['scene'];cam=p['cam'];plan=p['plan'];color=p['color']
from street_scene import apply_street_design
apply_street_design(p,key,(night,red,wall,green,road,lot,gold,snow))
for i,s in enumerate(plan['admissions']['mixed'][:300]):
 obj=bpy.data.objects.new(str(i),p['meshes'][s['venue']]);scene.collection.objects.link(obj);obj.location=(s['col'],-s['row'],0);obj.rotation_euler.z=s['quarterTurn']*math.pi/2
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.40
p['sun'].data.energy=1.35
scene.cycles.samples=5
def render(label,w,h):
 scene.render.resolution_x=w;scene.render.resolution_y=h
 scene.render.filepath=str(out/f'{key}-{label}.png');bpy.ops.render.render(write_still=True)
render('town',1400,788)
scene.cycles.samples=12
cam.location=Vector((3.68,-7.28,.22))+p['direction']*22;cam.data.ortho_scale=4.35
render('street',950,620)

# One future lot, its neighboring pavement and near-edge furnishings.
cam.location=Vector((2.28,-17.20,.08))+p['direction']*22
cam.data.ortho_scale=2.28
render('edge',690,480)
