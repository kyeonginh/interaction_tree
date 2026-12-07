"""Export the two market figures used for scale in the finale street shot."""
from pathlib import Path
import sys
import bpy

study = Path(__file__).resolve().parent
sys.path.insert(0, str(study))
from residents import build_resident

target = study.parents[1] / 'docs/village/town/lane'
for style, color, skin, hair, accessory in [
        ('duffle','honey','umber','wave_fade','none'),
        ('longpuffer','berry','tan','side_braid','santa')]:
    bpy.ops.object.select_all(action='DESELECT')
    mesh = build_resident(style, colorway=color, skin_tone=skin, hairstyle=hair, accessory=accessory)
    obj = bpy.data.objects.new(style,mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(target / (style+'.glb')), use_selection=True)
