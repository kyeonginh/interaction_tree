"""Render the approved outskirts and lighting study at the two purchase endpoints."""

import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as town
from street_scene import apply_street_design

scene = town.scene
rng = random.Random(281)
apply_street_design(
    vars(town),
    "A",
    [town.palette[k] for k in ("night", "red", "peach", "foliage", "road", "lot", "light", "snow")],
)
districts = [(x * 6, -y * 6) for x, y in town.plan["districts"]]
admissions = town.plan["admissions"]["mixed"]
assert len(admissions) == 400
for index, guest in enumerate(admissions, 1):
    building = bpy.data.objects.new(str(index), town.meshes[guest["venue"]])
    scene.collection.objects.link(building)
    building.location = guest["col"], -guest["row"], 0
    building.rotation_euler.z = math.pi / 2 * guest["quarterTurn"]


def distance_to_town(x, y):
    return min(math.hypot(max(0, abs(x - a) - 3.5), max(0, abs(y - b) - 3.5)) for a, b in districts)


def mesh_object(name, points, faces, materials):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    for mat in materials:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return mesh


# Carry the soil out beyond the lots, fading the ground itself into the burgundy night.
points, faces, tones, winter_tones = [], [], [], []
for y in range(-62, 63):
    for x in range(-62, 63):
        d = distance_to_town(x, y)
        t = min(1, d / (9 + 2.4 * math.sin(x * 0.49 + y * 0.25)))
        t = t * t * (3 - 2 * t)
        ripple = 0.5 + 0.5 * math.sin(x * 0.71 + math.sin(y * 0.4)) * math.cos(y * 0.37 + x * 0.08)

        def tone(inner, outer):
            a, b = town.color(inner), town.color(outer)
            return tuple(
                (v * (1 - t) + w * t) * (1 + (ripple - 0.5) * 0.14 * (1 - t))
                for v, w in zip(a[:3], b[:3])
            ) + (1,)

        tones.append(tone("66444A", "47152B"))
        winter_tones.append(tone("806772", "40192D"))
        i = len(points)
        points.append((x, y, -0.065))
        if x > -62 and y > -62:
            faces.append((i - 126, i - 125, i, i - 1))
terrain = town.material("석류빛 들판", "72504C")
land = mesh_object("들판", points, faces, [terrain])
bs = terrain.node_tree.nodes["Principled BSDF"]
for name, colors in [("Bare", tones), ("Snow", winter_tones)]:
    attr = land.color_attributes.new(name=name, type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", [c for rgba in colors for c in rgba])
mix = terrain.node_tree.nodes.new("ShaderNodeMixRGB")
for slot, name in enumerate(("Bare", "Snow"), 1):
    attr = terrain.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = name
    terrain.node_tree.links.new(attr.outputs["Color"], mix.inputs[slot])
terrain.node_tree.links.new(mix.outputs[0], bs.inputs["Base Color"])

# At the last curb, let irregular shoulders overlap the outer paving. Internal
# district boundaries must never acquire a verge of their own.
edges = []
for x, y in districts:
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (x + 6 * dx, y + 6 * dy) not in districts:
            edges.append((x + 3 * dx, y + 3 * dy, dx, dy))
verge = terrain.copy()
verge.name = "길에서 들판으로"
nodes = verge.node_tree.nodes
alpha = nodes.new("ShaderNodeVertexColor")
alpha.layer_name = "Verge"
verge.node_tree.links.new(alpha.outputs["Color"], nodes["Principled BSDF"].inputs["Alpha"])
verge_mix = next(n for n in nodes if n.type == "MIX_RGB")
pts, quads, opacity, bare, snow = [], [], [], [], []
for j in range(201):
    y = j * 0.25 - 25
    for i in range(201):
        x = i * 0.25 - 25
        near = min(
            math.hypot(max(0, abs(x - ex) - 3 * abs(dy)), max(0, abs(y - ey) - 3 * abs(dx)))
            for ex, ey, dx, dy in edges
        )
        inside = any(abs(x - a) <= 3 and abs(y - b) <= 3 for a, b in districts)
        signed = -near if inside else near
        wave = 0.23 * math.sin(x * 2.2 + y * 1.4) + 0.11 * math.cos(x * 4.2 - y * 3)
        weight = max(0, min(1, (signed + 0.85 + wave) / 1.15))
        weight *= max(0, min(1, (2.2 - signed) / 0.95))
        # Keep connecting roads continuous across the outer curb.
        for start in ((-15, -9), (-15, 9)):
            if abs(y - start[1]) < 0.58 and x < start[0] + 0.2:
                weight *= min(1, max(0, (abs(y - start[1]) - 0.38) * 5))
        opacity.append((weight, weight, weight, 1))
        # Sample the background mesh at precisely the same coordinates.
        ix, iy = math.floor(x) + 62, math.floor(y) + 62
        tx, ty = x % 1, y % 1
        for source, target in ((tones, bare), (winter_tones, snow)):
            target.append(
                tuple(
                    (1 - ty)
                    * ((1 - tx) * source[iy * 125 + ix][c] + tx * source[iy * 125 + ix + 1][c])
                    + ty
                    * (
                        (1 - tx) * source[(iy + 1) * 125 + ix][c]
                        + tx * source[(iy + 1) * 125 + ix + 1][c]
                    )
                    for c in range(4)
                )
            )
        k = len(pts)
        pts.append((x, y, -0.001))
        if i and j and near < 2.5:
            quads.append((k - 202, k - 201, k, k - 1))
strip = mesh_object("부드러운 길 어깨", pts, quads, [verge])
shoulder = bpy.data.objects["부드러운 길 어깨"]
shoulder.visible_shadow = False
shoulder.visible_diffuse = False
for name, values in [("Bare", bare), ("Snow", snow), ("Verge", opacity)]:
    attr = strip.color_attributes.new(name=name, type="FLOAT_COLOR", domain="POINT")
    attr.data.foreach_set("color", [v for rgba in values for v in rgba])

# Gentle bends break the isometric grid only after a road leaves the last occupied block.
paths = [
    [(-15, -9), (-17, -9), (-19.7, -8.6), (-21.8, -8.9), (-25, -11), (-29, -12), (-38, -14)],
    [(-15, 9), (-18, 9), (-21, 9.7), (-23, 11.1), (-26, 12), (-28, 12.3)],
]
lane = town.material("외곽 골목", "805A52")
town.add_snow(lane, town.control, town.color("9E8392"), 0.26, 0.46)
for route in paths:
    pts, quads = [], []
    for i, (x, y) in enumerate(route):
        dx, dy = Vector(route[min(i + 1, len(route) - 1)]) - Vector(route[max(i - 1, 0)])
        n = Vector((-dy, dx)).normalized() * (0.48 - i * 0.022)
        pts.extend([(x + n.x, y + n.y, -0.018), (x - n.x, y - n.y, -0.018)])
        if i:
            quads.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    mesh_object("이어지는 길", pts, quads, [lane])

# Three tiers and a shared trunk keep the surrounding woods in the venue models' idiom.
forest_mats = [town.material("나무줄기", "53373E")]
for i, col in enumerate(("22473F", "31564A", "284A44", "3D544B")):
    m = town.material("전나무 수관", col)
    town.add_snow(m, town.control, town.color("B7A7AB"), 0.31, 0.43)
    forest_mats.append(m)
points, faces, indices = [], [], []


def cone(x, y, z, base, tip, height, angle, mat):
    n = len(points)
    for zz, r in ((z, base), (z + height, tip)):
        points.extend(
            (
                x + r * math.cos(angle + j * math.tau / 7),
                y + r * math.sin(angle + j * math.tau / 7),
                zz,
            )
            for j in range(7)
        )
    for j in range(7):
        k = (j + 1) % 7
        faces.append((n + j, n + k, n + 7 + k, n + 7 + j))
        indices.append(mat)


groves = [
    (-21, 11, 26, 2.8, 1.3),
    (-25, 13, 24, 3.7, 1.4),
    (-15.6, 17.7, 26, 2.4, 1.6),
    (-10, 23, 21, 4.2, 1.7),
    (-18, -6.4, 15, 2.5, 1.2),
    (-22, -11.5, 10, 2, 1.2),
    (0, 24, 10, 2.8, 1.5),
    (10.8, 16.8, 14, 2.2, 1.2),
    (17.8, 11, 13, 2, 1.5),
    (16, -16, 11, 2.2, 1.1),
    (10, -18, 6, 1.8, 1.4),
    (-6, -18, 9, 2.2, 1.1),
]


def on_lane(x, y):
    point = Vector((x, y))
    for route in paths:
        for start, end in zip(route, route[1:]):
            a, b = Vector(start), Vector(end)
            direction = b - a
            fraction = max(0, min(1, (point - a).dot(direction) / direction.length_squared))
            if (point - (a + fraction * direction)).length < 0.47:
                return True
    return False


positions = []
for cx, cy, count, rx, ry in groves:
    for _ in range(count * 4):
        if count <= 0:
            break
        x, y = rng.gauss(cx, rx), rng.gauss(cy, ry)
        if distance_to_town(x, y) < 0.16 or any(
            (x - a) ** 2 + (y - b) ** 2 < 0.26 for a, b in positions
        ):
            continue
        if on_lane(x, y):
            continue
        positions.append((x, y))
        count -= 1
        h = rng.uniform(0.62, 1.8)
        angle = rng.random() * math.tau
        m = rng.randrange(1, 5)
        cone(x, y, -0.06, 0.072 * h, 0.05 * h, 0.39 * h, angle, 0)
        for z, r, l in ((0.14, 0.32, 0.49), (0.38, 0.26, 0.43), (0.59, 0.19, 0.41)):
            cone(x, y, z * h, r * h, 0.008, l * h, angle + z, m)
forest = mesh_object("바깥 전나무 숲", points, faces, forest_mats)
forest.polygons.foreach_set("material_index", indices)


def street_light(x, y, z):
    data = bpy.data.lights.new("문턱 반사광", "POINT")
    data.color = (1, 0.45, 0.17)
    data.shadow_soft_size = 0.23
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    obj.location = (x, y, z)
    return data


existing = [o.data for o in scene.objects if o.type == "LIGHT" and o.data.type == "POINT"]
focus = [street_light(-2.65, y, 0.75) for y in (-11, -8.6, -6.2, -4, -2.1)]
focus += [street_light(x, -0.95, 1.03) for x in (-1.4, 0, 0.9)]
marker = town.material("바깥 등불", "FFD6A1")
glow = marker.node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = town.color("FFD09A")
for x, y in [
    (-17, -8.55),
    (-20.8, -8.16),
    (-24.5, -10.1),
    (-30, -11.75),
    (-18, 9.45),
    (-21.4, 10.35),
]:
    town.box("등주", (x, y, 0.23), (0.055, 0.055, 0.55), forest_mats[0])
    town.box("등불", (x, y, 0.57), (0.15, 0.15, 0.17), marker)
    town.box("갓", (x, y, 0.68), (0.2, 0.2, 0.05), forest_mats[0])
    existing.append(street_light(x, y, 0.48))

windows = []
for key, mesh in town.meshes.items():
    for mat in mesh.materials:
        role = mat.name.split(".")[0]
        shader = mat.node_tree.nodes["Principled BSDF"]
        if role == "glass" and "house" in key:
            shader.inputs["Emission Color"].default_value = town.color("FFD299")
            windows.append(shader)
# Keep separate value ranges for undisturbed roof snow, trodden streets and courtyards.
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    shader = mat.node_tree.nodes.get("Principled BSDF")
    if not shader:
        continue
    color_input = shader.inputs["Base Color"]
    if not color_input.is_linked:
        continue
    node = color_input.links[0].from_node
    if node.type != "MIX_RGB" or mat in (terrain, verge, lane) or mat in forest_mats:
        continue
    role = mat.name.split(".")[0]
    roof = role in ("roof", "무대 지붕")
    tone = (
        "F0CCBA" if roof else ("A58A90" if role in ("광장", "주동선", "골목", "줄눈") else "BA9BA3")
    )
    node.inputs[2].default_value = town.color(tone)
    for n in mat.node_tree.nodes:
        if n.type == "TEX_NOISE":
            n.inputs["Scale"].default_value = 1.3
            n.inputs["Detail"].default_value = 1.2
    # Leave some original pigment showing on awnings and planted ground.
    strength = node.inputs[0].links[0].from_node.inputs[1]
    strength.default_value *= 0.83 if roof else 0.68

scene.cycles.samples = 16
scene.cycles.sample_clamp_indirect = 2.0
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = False
scene.render.resolution_percentage = int(os.environ.get("TOWN_STUDY_PERCENT", "100"))
for purchases, dusk in [(0, 0), (120, 1)]:
    town.snow_amount.default_value = dusk
    mix.inputs[0].default_value = dusk
    verge_mix.inputs[0].default_value = dusk
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.46 - 0.13 * dusk
    town.sun.data.energy = 1.36 - 0.33 * dusk
    for source in existing:
        source.energy = 5 + 14 * dusk
    for source in focus:
        source.energy = 6 + 85 * dusk
    glow.inputs["Emission Strength"].default_value = 1.7 + 1.5 * dusk
    for shader in windows:
        shader.inputs["Emission Strength"].default_value = 0.16 + 1.30 * dusk
    stage = town.light.node_tree.nodes["Principled BSDF"]
    stage.inputs["Emission Color"].default_value = town.color("FFC28B")
    stage.inputs["Emission Strength"].default_value = 0.3 + 2.5 * dusk
    scene.render.filepath = str(town.frames / f"evening-400-{purchases}.png")
    bpy.ops.render.render(write_still=True)
