"""Render the two village sizes at four stages of evening light with Blender, using shared venue meshes."""
import json
import math
import os
import re
import sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ASSETS=HERE.parents[1]/'docs/village/assets/venues'
OUT=HERE.parents[1]/'docs/village/town'
sys.path.insert(0,str(HERE))
from snow_material import add_snow, snow_control
palette=dict(re.findall(r'--(\w+): #([A-Fa-f0-9]{6});',(OUT/'palette.css').read_text()))
frames=Path(os.environ.get('TOWN_RENDER_DIR','/tmp/winter-town-snow'))
frames.mkdir(parents=True,exist_ok=True)
plan=json.loads((HERE/'layout.json').read_text())
manifest=json.loads((ASSETS/'manifest.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene

control, snow_amount=snow_control()

def color(code):
    rgb=[int(code[i:i+2],16)/255 for i in (0,2,4)]
    return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]+[1]

def paint(mat,tone):
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value=color(tone)
    bsdf.inputs['Roughness'].default_value=1

def material(name,tone):
    mat=bpy.data.materials.new(name)
    paint(mat,tone)
    return mat

def box(name,center,dimensions,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    obj=bpy.context.object
    obj.name=name
    obj.dimensions=dimensions
    obj.data.materials.append(mat)
    return obj

garden_bulbs = {
    'berryglass': ('FF6257', 2.1), 'petals': ('F93220', .86),
    'goldglass': ('FFCD7D', 3), 'ivoryglass': ('FFF1BC', 2.4), 'candle': ('FFA868', .55),
    'jadeglass': ('33C29E', 2.0), 'roseglass': ('FF598F', 1.8)
}
schemes = {scheme['id']: scheme for scheme in manifest['colorways']}
finishes = {}

def guest_building(index, guest):
    """An admission owns one colorway; its shape and materials are shared across placements."""
    obj = bpy.data.objects.new(str(index), meshes[guest['venue']])
    scheme = schemes[guest.get('colorway', 'coral')]
    for slot in obj.material_slots:
        original = slot.material
        role = original.name.split('.')[0]
        if role not in scheme:
            continue
        key = (original, scheme['id'])
        if key not in finishes:
            mat = original.copy()
            base = mat.node_tree.nodes['Principled BSDF'].inputs['Base Color']
            if base.is_linked:
                base = base.links[0].from_node.inputs[1]
            base.default_value = color(scheme[role])
            finishes[key] = mat
        slot.link = 'OBJECT'
        slot.material = finishes[key]
    scene.collection.objects.link(obj)
    obj.location = guest['col'], -guest['row'], 0
    obj.rotation_euler.z = math.pi / 2 * guest['quarterTurn']
    return obj

meshes={}
for item in manifest['venues']:
    key=item['id']
    bpy.ops.import_scene.gltf(filepath=str(ASSETS/item['model']))
    obj,=[o for o in bpy.context.selected_objects if o.type=='MESH']
    mesh=obj.data
    form=item['form']
    warm=key.split('-')[0] in ('bakery','hotteok','bookstore','eomuk','attic','record')
    colors=dict(ground='346758',wall='DE9982',roof=palette['red'] if warm else palette['peach'],trim='FFE2AB',glass='44594D',ink='383C34',stone='886152')
    if item['category']=='겨울 정원':
        colors.update(wall='5E8976',glass=palette['foliage'],stone='889486',trim='EBDFC7',roof='B9A989')
        if key.startswith('berry-garden'):
            colors['ink']=palette['red']
    if item['category']=='겨울 가정집':
        colors.update(glass=palette['light'],roof=palette['red'] if form==1 else palette['peach'])
    for slot in obj.material_slots:
        mat=slot.material
        role=mat.name.split('.')[0]
        if role in colors:
            paint(mat,colors[role])
        if role in garden_bulbs:
            tone, intensity = garden_bulbs[role]
            shader = mat.node_tree.nodes['Principled BSDF']
            shader.inputs['Emission Color'].default_value = color(tone)
            level = mat.node_tree.nodes.new('ShaderNodeGroup')
            level.node_tree = control
            gain = mat.node_tree.nodes.new('ShaderNodeMath')
            gain.operation = 'MULTIPLY'
            gain.inputs[1].default_value = intensity
            mat.node_tree.links.new(level.outputs[0], gain.inputs[0])
            mat.node_tree.links.new(gain.outputs[0], shader.inputs['Emission Strength'])
        if role in ('roof','ground') or item['category']=='겨울 정원' and role in ('glass','wall','stone','grass','leaves','planter','path'):
            start,strength=(.01,.97) if role=='roof' else (.19,.84)
            add_snow(mat,control,color(palette['snow']),start,strength)
    mesh.use_fake_user=True
    meshes[key]=mesh
    bpy.data.objects.remove(obj,do_unlink=True)

meadow=material('미입장 부지','366456')
add_snow(meadow,control,color(palette['snow']),.21,.77)
for gx,gy in plan['districts']:
    box('부지',(6*gx,-6*gy,-.05),(6.0,6.0,.04),meadow)
road=material('골목','4E766A')
plaza=material('광장','94A489')
for mat in (road,plaza):
    add_snow(mat,control,color(palette['snow']),.38,.36)
# A unified ground mesh keeps neighboring cells level and avoids tile seams.
verts=[];faces=[];indices=[]
for x,y in plan['roads']:
    n=len(verts)
    verts.extend([(x+a,-y+b,-.012) for a,b in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])
    faces.append((n,n+1,n+2,n+3))
    indices.append(int(abs(x)<=2 and abs(y)<=2))
mesh=bpy.data.meshes.new('paths')
mesh.from_pydata(verts,[],faces)
mesh.materials.append(road);mesh.materials.append(plaza)
for face,i in zip(mesh.polygons,indices):face.material_index=i
scene.collection.objects.link(bpy.data.objects.new('연결된 길과 광장',mesh))
stage=material('무대 단','4C4740')
roof=material('무대 지붕',palette['red'])
add_snow(roof,control,color(palette['snow']),.01,.97)
light=material('무대 조명',palette['light'])
box('무대',(-.35,.45,.12),(2.8,1.65,.24),stage)
for x in (-1.67,.97):
    for y in (-.30,1.18):box('기둥',(x,y,.72),(.07,.07,1.10),stage)
box('무대 차양',(-.35,.45,1.32),(2.88,1.74,.12),roof)
for x in (-1.36,-.85,-.34,.17,.68):box('등',(x,-.41,1.23),(.14,.08,.11),light)
box('계단',(-.35,-.52,.05),(2.3,.30,.1),stage)

scene.world=bpy.data.worlds.new('Ambient')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.86,.93,.90,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.75
bpy.ops.object.light_add(type='SUN',location=(-5,-6,10))
sun=bpy.context.object
sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
sun.data.energy=2.4
sun.data.angle=.12
direction=Vector((8,-8,6.53)).normalized()
rot=(-direction).to_track_quat('-Z','Y')
right=rot@Vector((1,0,0)); up=rot@Vector((0,1,0))
corners=[Vector((x+dx,-y+dy,z)) for x,y in plan['roads'] for dx,dy in [(-.5,-.5),(.5,-.5),(-.5,.5),(.5,.5)] for z in (0,1)]
xx=[p.dot(right) for p in corners];yy=[p.dot(up) for p in corners]
target=right*((min(xx)+max(xx))/2)+up*((min(yy)+max(yy))/2)
bpy.ops.object.camera_add(location=target+direction*75)
cam=bpy.context.object
cam.rotation_euler=rot.to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=max(max(xx)-min(xx),(max(yy)-min(yy))*16/9)*1.06
scene.camera=cam
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.cycles.use_denoising=False
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
scene.render.resolution_x=2400
scene.render.resolution_y=1350
scene.render.resolution_percentage=100
if __name__=='__main__':
    from street_scene import apply_street_design
    apply_street_design(globals(), 'A', [palette[role] for role in
                        ('night','red','peach','foliage','road','lot','light','snow')])
    # Use the same evening light for both population snapshots at a given depth.
    windows = {mat for key, mesh in meshes.items() if 'house' in key
               for mat in mesh.materials if mat.name.split('.')[0] == 'glass'}
    for mat in windows:
        mat.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = color(palette['light'])
    lamps = [obj.data for obj in scene.objects if obj.type=='LIGHT' and obj.data.type=='POINT']
    bulbs = bpy.data.materials['전구'].node_tree.nodes['Principled BSDF']
    stage_lights = light.node_tree.nodes['Principled BSDF']
    stage_lights.inputs['Emission Color'].default_value = color(palette['light'])
    for count, admission in enumerate(plan['admissions']['mixed'], 1):
        guest_building(count, admission)
        if count not in (300,400):
            continue
        for purchases, depth, dusk in [(0,0,0), (8,.46,.20), (40,.71,.60), (120,1,1)]:
            snow_amount.default_value = depth
            scene.world.node_tree.nodes['Background'].inputs[1].default_value = .40 - .12*dusk
            sun.data.energy = 1.35 - .42*dusk
            for lamp in lamps:
                lamp.energy = 5 + 18*dusk
            bulbs.inputs['Emission Strength'].default_value = 1.9 + 2.6*dusk
            stage_lights.inputs['Emission Strength'].default_value = .85*dusk
            for mat in windows:
                mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .95*dusk
            suffix = f'-snow{purchases}' if purchases else ''
            scene.render.filepath = str(frames/f'mixed-{count}{suffix}.png')
            bpy.ops.render.render(write_still=True)
