"""Use the town camera angle, materials and lights for the eight garden proofs."""
from pathlib import Path
import runpy

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
project = runpy.run_path(str(HERE.parent/'town-study/render.py'))
scene = project['scene']
cam = project['cam']
for obj in scene.objects:
    if obj.type == 'MESH':
        obj.hide_render = True
cam.location = Vector((0,0,.25)) + project['direction']*8
cam.data.ortho_scale = 1.75
scene.render.resolution_x = 360
scene.render.resolution_y = 300
scene.cycles.samples = 20
frames = project['frames']/'garden-tiles'
frames.mkdir(exist_ok=True)

def capture(obj, name):
    scene.render.filepath = str(frames/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    obj.hide_render = True

empty = project['box']('empty',(0,0,-.016),(1,1,.032),project['meadow'])
capture(empty,'empty')
for key,mesh in project['meshes'].items():
    if '-garden-' in key:
        obj=bpy.data.objects.new(key,mesh)
        scene.collection.objects.link(obj)
        capture(obj,key)
