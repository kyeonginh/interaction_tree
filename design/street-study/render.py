"""From this directory, run blender -b -P render.py. Writes two transparent renders."""
from pathlib import Path
import json
import math

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / 'docs/village/assets/venues'
layout = json.loads((HERE / 'layout.json').read_text())
manifest = json.loads((ASSETS / 'manifest.json').read_text())
models = {item['id']: ASSETS / item['model'] for item in manifest['venues']}
roads = set(map(tuple, layout['roads']))
slots = layout['slots']
plots = {(s['col'],s['row']) for s in slots}
assert len(slots) == len(plots) == 12 and not plots & roads
for slot in slots:
    dx, dy = manifest['modelPlacement']['roadOffsetByQuarterTurn'][slot['quarterTurn']]
    assert (slot['col'] + dx, slot['row'] + dy) in roads


def linear_color(color):
    rgb = [int(color[i:i+2],16)/255 for i in (0,2,4)]
    return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]+[1]


def paint(material, color):
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = linear_color(color)
    shader.inputs['Roughness'].default_value = 1


def cube(name, point, dimensions, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=point)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    obj.data.materials.append(material)


def render(scenario):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    road = bpy.data.materials.new('lane')
    paint(road,'719887')
    for x,y in roads:
        cube('길',(x,-y,-.026),(1,1,.035),road)
    for slot in slots:
        key = slot[scenario]
        bpy.ops.import_scene.gltf(filepath=str(models[key]))
        obj, = [o for o in bpy.context.selected_objects if o.type=='MESH']
        obj.location = (slot['col'],-slot['row'],0)
        obj.rotation_mode = "XYZ"
        obj.rotation_euler.z = slot['quarterTurn'] * math.pi / 2
        bpy.context.view_layer.update()
        dx, dy = manifest["modelPlacement"]["roadOffsetByQuarterTurn"][slot["quarterTurn"]]
        facing = obj.matrix_world.to_quaternion() @ Vector((0,-1,0))
        assert (facing - Vector((dx,-dy,0))).length < .001
        garden = 'garden' in key
        # Shared night palette study, same model always has the same colors.
        roof = 'C86659' if key.split('-')[0] in ('bakery','hotteok','bookstore','eomuk','attic') else 'EAA38C'
        colors = dict(ground='406B5C', wall='D59A83', roof=roof, trim='F3CE9E', glass='42564B', ink='3C3E38', stone='96594F')
        if garden:
            colors.update(wall='739782',glass='315E50',stone='8A8877',trim='D6C6A1')
        for entry in obj.material_slots:
            mat=entry.material
            role = mat.name.split('.')[0]
            if role in colors:
                paint(mat,colors[role])
    scene.world=bpy.data.worlds.new('ambient')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.83,.90,.86,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.7
    bpy.ops.object.light_add(type='AREA',location=(-4,-5,10))
    lamp=bpy.context.object
    lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy=920
    lamp.data.shape='DISK'
    lamp.data.size=5
    target=Vector((-.72,-1.28,.20))
    bpy.ops.object.camera_add(location=target+Vector((8,-8,6.53)))
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'
    camera.data.ortho_scale=8.0
    scene.camera=camera
    scene.render.engine='CYCLES'
    scene.cycles.samples=24
    scene.cycles.use_denoising=False
    scene.render.film_transparent=True
    scene.view_settings.view_transform='Standard'
    scene.render.resolution_x=1400
    scene.render.resolution_y=950
    scene.render.resolution_percentage=100
    scene.render.filepath=str(HERE / (scenario+'.png'))
    bpy.ops.render.render(write_still=True)


for scenario in ('mixed','market'):
    render(scenario)
