"""Render the approved outskirts and lighting study for the 300- and 400-person purchase views."""

import json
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

festival_preview = os.environ.get("TOWN_NIGHT_STUDY") == "festival"
preview_layers = festival_preview and os.environ.get("TOWN_INTERACTIVE_LAYERS") == "1"
scene = town.scene
rng = random.Random(281)
apply_street_design(
    vars(town),
    "A",
    [town.palette[k] for k in ("night", "red", "peach", "foliage", "road", "lot", "light", "snow")],
    place_lamps=not festival_preview,
)
districts = [(x * 6, -y * 6) for x, y in town.plan["districts"]]
admissions = town.plan["admissions"]["mixed"]
assert len(admissions) == 400
population = int(os.environ.get("TOWN_AUDIENCE", "400"))
if population not in (300, 400):
    raise ValueError("Supported population snapshots: 300 and 400")
if preview_layers:
    from plaza import reserve_sightline, STAGE_CENTER
    bpy.context.view_layer.update()
    admissions = reserve_sightline(town, admissions, population)
    # Move all parts of the single stage as one low, modest canopy.
    for obj in scene.objects:
        if obj.name.split(".")[0] in {"무대", "기둥", "무대 차양", "등", "계단"}:
            x, y, z = obj.location
            obj.location = (STAGE_CENTER[0] + .56*(x+.35), STAGE_CENTER[1] + .56*(y-.45), .5*z)
            obj.scale.x *= .56
            obj.scale.y *= .56
            obj.scale.z *= .50
    roof_shader = town.roof.node_tree.nodes["Principled BSDF"]
    roof_mix = roof_shader.inputs["Base Color"].links[0].from_node
    roof_mix.inputs[1].default_value = town.color("566164")
else:
    admissions = admissions[:population]
for index, guest in enumerate(admissions, 1):
    town.guest_building(index, guest)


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


# A single continuous surface carries the hillside into the village soil.
root2 = math.sqrt(2)


def smoothstep(value):
    t = max(0, min(1, value))
    return t * t * (3 - 2 * t)


def ridge_height(u, v, d):
    if d <= 0 or v >= -3 or u >= 4:
        return 0
    shoulder = smoothstep((4 - u) / 7) * smoothstep((-3 - v) / 6) * smoothstep(d / 3.25)
    spine = -15.5 + 1.8 * math.sin((v + 10) * 0.24)
    summit = 2.1 * math.exp(-(((u - spine) / 4.7) ** 2) - ((v + 17) / 10.5) ** 2)
    saddle = 0.76 + 0.22 * math.sin(u * 0.49 + v * 0.18) + 0.18 * math.cos(v * 0.55)
    return shoulder * (summit + saddle)


def soil_offset(distance):
    # Meet the paving at grade, then ease down to the forest floor.
    return .004 - .069 * smoothstep(max(0, min(1, distance / .95)))


def elevation_at(x, y):
    return ridge_height((x + y) / root2, (x - y) / root2, distance_to_town(x, y))


def blend(a, b, t):
    return tuple(v + (w - v) * t for v, w in zip(a, b))


ground_snow = ("97AAC2", "607C97") if festival_preview else ("BA797D", "A4A89B")
soil, heath, snow_soil, snow_heath = map(town.color, (town.palette["lot"], "51654E", *ground_snow))
points, faces, tones, winter_tones = [], [], [], []
resolution = 249
for row in range(resolution):
    for col in range(resolution):
        x, y = (col - 124) * 0.5, (row - 124) * 0.5
        d = distance_to_town(x, y)
        z = ridge_height((x + y) / root2, (x - y) / root2, d)
        growth = smoothstep(d / (2.1 + 0.45 * math.cos(x * 0.58 + y * 0.4)))
        variation = 0.93 + 0.07 * math.sin(x * 0.81 + math.sin(y * 0.61)) * math.cos(y * 0.66)
        for colors, inner, outer in ((tones, soil, heath), (winter_tones, snow_soil, snow_heath)):
            shade = blend(inner, outer, growth)
            colors.append(tuple(c * variation for c in shade[:3]) + (1,))
        i = len(points)
        points.append((x, y, z + soil_offset(d)))
        if row and col:
            faces.append((i - resolution - 1, i - resolution, i, i - 1))
terrain = town.material("사암빛 들판", town.palette["lot"])
land = mesh_object("숲 비탈과 들판", points, faces, [terrain])
land.polygons.foreach_set("use_smooth", [True] * len(faces))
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

# Gentle bends break the isometric grid only after a road leaves the last occupied block.
paths = [
    [(-15, -9), (-17, -9), (-19.7, -8.6), (-21.8, -8.9), (-25, -11), (-29, -12), (-38, -14)],
    [
        (-21, 9),
        (-22.1, 9),
        (-23.2, 9.34),
        (-24.15, 10.12),
        (-25.55, 10.5),
        (-26.8, 10.35),
        (-29, 11.25),
    ],
]
lane = town.material("다져진 흙길", "A8946F")
town.add_snow(lane, town.control, town.color("CEB9A3"), 0.26, 0.44)
for route in paths:
    pts, quads = [], []
    samples = []
    for start, end in zip(route, route[1:]):
        a, b = Vector(start), Vector(end)
        steps = math.ceil((b - a).length / 0.32)
        samples.extend(a.lerp(b, j / steps) for j in range(steps))
    samples.append(Vector(route[-1]))
    for i, (x, y) in enumerate(samples):
        dx, dy = samples[min(i + 1, len(samples) - 1)] - samples[max(i - 1, 0)]
        n = Vector((-dy, dx)).normalized() * (0.54 - 0.20 * i / (len(samples) - 1))
        for px, py in ((x + n.x, y + n.y), (x - n.x, y - n.y)):
            height = elevation_at(px, py) + soil_offset(distance_to_town(px, py))
            pts.append((px, py, height + 0.012))
        if i:
            quads.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    mesh_object("이어지는 길", pts, quads, [lane])


# Across the front, a bank opens onto water. Screen-oriented coordinates let
# its shape follow the village from this fixed overhead camera.
def world(u, v, z):
    return (u + v) / root2, (u - v) / root2, z


shoreline = [
    (-42, 4),
    (-25, 4),
    (-21, 5),
    (-18, 8),
    (-15, 17.7),
    (-10, 22.8),
    (-7, 23.4),
    (-3, 22.3),
    (1, 23.3),
    (4, 21.6),
    (9, 18.0),
    (13, 19.8),
    (17, 18.0),
    (22, 12),
    (42, 10),
]


def bank(u):
    for (a, h), (b, k) in zip(shoreline, shoreline[1:]):
        if u <= b:
            f = max(0, (u - a) / (b - a))
            return h + (k - h) * f * f * (3 - 2 * f) + 0.14 * math.sin(u * 2.1)
    return shoreline[-1][1]


water = town.material("겨울 바다", "316D91")
shoal = town.material("얕은 물", "519CA4")
rock = town.material("돌 둔덕", "938875")
town.add_snow(rock, town.control, town.color("F6DCC6"), 0.13, 0.82)
ground_bank = town.material("물가 흙길", "B7A784")
town.add_snow(ground_bank, town.control, town.color("F2D8C9"), 0.16, 0.65)
pts = []
faces = []
bands = []
for step_index in range(169):
    u = -42 + step_index * 0.5
    v = bank(u)
    for across, z in [
        (-0.78, -0.055),
        (-0.27, 0.18),
        (0.05, 0.22),
        (0.40, 0.065),
        (0.58, 0.015),
        (1.18, 0.015),
        (42, 0.015),
    ]:
        pts.append(world(u, v + across, z))
    if step_index:
        i = step_index * 7
        for k, material_index in enumerate((0, 0, 1, 1, 2, 3)):
            faces.append((i + k - 7, i + k, i + k + 1, i + k - 6))
            bands.append(material_index)
shore = mesh_object("물가와 돌기슭", pts, faces, [ground_bank, rock, shoal, water])
shore.polygons.foreach_set("material_index", bands)
# The camera-oriented (u,v) basis reverses winding.
shore.flip_normals()
ripple = town.material("물결", "9BC4C9")
pts = []
faces = []
for _ in range(370):
    u = rng.uniform(-32, 32)
    v = bank(u) + rng.uniform(0.7, 11)
    width = rng.uniform(0.14, 0.83)
    i = len(pts)
    pts.extend(
        world(u + a, v + b, 0.025) for a, b in [(-width, 0), (0, -0.042), (width, 0.04), (0, 0.028)]
    )
    faces.append((i + 3, i + 2, i + 1, i))
# Broken wave crests run parallel to the actual shoreline.
for j in range(95):
    u0 = rng.uniform(-30, 30)
    span = rng.uniform(0.5, 2.4)
    offset = rng.uniform(0.65, 2.15)
    start = len(pts)
    for k in range(9):
        f = k / 8
        u = u0 + span * f
        v = bank(u) + offset + 0.10 * math.sin(math.pi * f)
        width = 0.008 + 0.034 * math.sin(math.pi * f)
        pts.extend((world(u, v - width, 0.032), world(u, v + width, 0.032)))
        n = start + 2 * k
        if k:
            faces.append((n - 2, n - 1, n + 1, n))
mesh_object("잔물결", pts, faces, [ripple])


# Angular boulders occupy the exposed shoreline and two breaks in the trees.
cliffs = [(-19, -4, 2.1), (14, -16.5, 2.7), (17.4, -11, 2.0)]
pts = []
faces = []


def boulder(u, v, rx, ry, h):
    i = len(pts)
    ang = rng.uniform(0, math.tau)
    profile = []
    for j in range(7):
        t = ang + j * math.tau / 7
        profile.append(
            (rx * math.cos(t) * rng.uniform(0.80, 1.1), ry * math.sin(t) * rng.uniform(0.82, 1.08))
        )
    for scale, z in [(1, 0), (0.90, 0.55), (0.57, 0.93)]:
        pts.extend(
            world(
                u + a * scale,
                v + b * scale,
                elevation_at(*world(u, v, 0)[:2]) + 0.04 + h * (z + rng.uniform(-0.06, 0.06)),
            )
            for a, b in profile
        )
    for j in range(7):
        for ring in (0, 7):
            k = (j + 1) % 7
            faces.append((i + ring + j + 7, i + ring + k + 7, i + ring + k, i + ring + j))
    faces.append(tuple(i + 14 + j for j in reversed(range(7))))


for _ in range(145):
    u = rng.uniform(-28, 28)
    if math.sin(u * 0.77) + math.cos(u * 0.38) > 0.25:
        size = rng.uniform(0.16, 0.58)
        boulder(u, bank(u) + rng.uniform(-0.55, 0.96), size, size * 0.73, size * 0.78)
for u, v, rad in cliffs:
    for _ in range(30):
        a, b = rng.gauss(u, rad * 0.72), rng.gauss(v, rad * 0.45)
        x, y, _ = world(a, b, 0)
        if distance_to_town(x, y) > 0.3:
            size = rng.uniform(0.42, 1.28)
            boulder(a, b, size, size * 0.78, size * 0.77)
mesh_object("기슭과 숲 바위", pts, faces, [rock])


# Change the surface and edges through the threshold. Short runs of edging
# mark the outer bends, leaving openings and a clear walking width.
def along_route(route, metres, lateral):
    for a, b in zip(route, route[1:]):
        start, end = Vector(a), Vector(b)
        forward = (end - start).normalized()
        length = (end - start).length
        if metres <= length:
            return start + forward * metres + Vector((-forward.y, forward.x)) * lateral
        metres -= length
    raise ValueError("Point lies beyond this trail")


def trail_stone(route, distance, offset, length, width, height):
    x, y = along_route(route, distance, offset)
    boulder((x + y) / root2, (x - y) / root2, length, width, height)


saved_rng = rng.getstate()
rng.seed(751)
rubble = town.material("숲길의 돌", "897C70")
town.add_snow(rubble, town.control, town.color("E5D6C2"), 0.13, 0.70)
pts, faces = [], []
for index, route in enumerate(paths):
    high_side = (1, -1)[index]
    # Three larger weathered stones gather at the first turn.
    for t, offset, radius in [
        (1.52, 0.85, 0.35),
        (1.87, 1.02, 0.43),
        (2.21, 0.8, 0.20),
        (3.9, 0.68, 0.22),
        (4.31, 0.83, 0.32),
        (4.66, 0.83, 0.18),
    ]:
        trail_stone(route, t, high_side * offset, radius, radius * 0.79, radius * 0.70)
    # A short, broken retaining lip is aligned with the last houses.
    for t in (0.20, 0.53, 0.92, 1.25, 2.86, 3.16):
        trail_stone(
            route, t, -high_side * rng.uniform(0.55, 0.67), rng.uniform(0.15, 0.23), 0.13, 0.14
        )
mesh_object("숲길 돌턱과 굽이 바위", pts, faces, [rubble])

setts = town.material("출구 판석", "C8B893")
town.add_snow(setts, town.control, town.color("E9DCC5"), 0.25, 0.44)
pts, faces = [], []
for route in paths:
    for t in (0.23, 0.56, 0.93, 1.34, 1.83, 2.41, 3.15, 4.08, 5.21, 6.65):
        for off in (-0.25, 0.0, 0.25):
            if t > 1.0 and rng.random() < min(0.7, t * 0.12):
                continue
            trail_stone(
                route,
                t + rng.uniform(-0.07, 0.07),
                off + rng.uniform(-0.045, 0.045),
                rng.uniform(0.095, 0.16),
                rng.uniform(0.08, 0.13),
                rng.uniform(0.014, 0.024),
            )
mesh_object("돌포장에서 자갈로 바뀌는 길", pts, faces, [setts])
rng.setstate(saved_rng)

# Three tiers and a shared trunk keep the surrounding woods in the venue models' idiom.
forest_mats = [town.material("나무줄기", "53373E")]
for i, col in enumerate(("105249", "246356", "15443C", "427768")):
    m = town.material("전나무 수관", col)
    town.add_snow(m, town.control, town.color("849AB6" if festival_preview else "D5CFC1"), 0.35, 0.35)
    forest_mats.append(m)
# The upper part of each crown has its own deposition response. Even the
# steep spruce tips turn pale while sheltered lower boughs keep their green.
forest_caps = []
for foliage in forest_mats[1:]:
    cap = foliage.copy()
    cap.name = "윗가지의 눈"
    nodes = cap.node_tree.nodes
    mix_node = next(n for n in nodes if n.type == "MIX_RGB")
    mix_node.inputs[2].default_value = town.color("A0B3CD" if festival_preview else "E4DBD2")
    mix_node.inputs[0].links[0].from_node.inputs[1].default_value = 0.96
    z_node = next(n for n in nodes if n.type == "SEPXYZ")
    slope = z_node.outputs["Z"].links[0].to_node
    slope.inputs[1].default_value = 0.03
    slope.outputs[0].links[0].to_node.inputs[1].default_value = 4.6
    forest_caps.append(cap)
forest_mats.extend(forest_caps)
bark = town.material("겨울 가지", "907467")
town.add_snow(bark, town.control, town.color("D5CEC4"), 0.12, 0.68)
forest_mats.append(bark)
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


def branch(start, end, radius, tip):
    axis = (Vector(end) - Vector(start)).normalized()
    lateral = axis.orthogonal().normalized()
    vertical = axis.cross(lateral)
    first = len(points)
    for center, r in [(Vector(start), radius), (Vector(end), tip)]:
        for j in range(5):
            t = j * math.tau / 5
            points.append(tuple(center + r * (lateral * math.cos(t) + vertical * math.sin(t))))
    for j in range(5):
        k = (j + 1) % 5
        faces.append((first + j, first + k, first + k + 5, first + j + 5))
        indices.append(len(forest_mats) - 1)


def winter_tree(x, y, z, h, angle, mat, umbrella):
    root = (x, y, z)
    fork = (x + 0.10 * h * math.cos(angle), y + 0.10 * h * math.sin(angle), z + h * 0.49)
    branch(root, fork, h * 0.058, h * 0.043)
    for j in range(4):
        t = angle + j * 2.40
        rise = 0.65 + 0.08 * j
        radius = (0.43 - 0.055 * j) * h
        elbow = (
            fork[0] + radius * 0.58 * math.cos(t),
            fork[1] + radius * 0.58 * math.sin(t),
            fork[2] + 0.08 * h,
        )
        end = (fork[0] + radius * math.cos(t), fork[1] + radius * math.sin(t), z + h * rise)
        branch(fork, elbow, h * 0.033, h * 0.024)
        branch(elbow, end, h * 0.024, h * 0.012)
        if umbrella:
            # Flattened pillows on offset limbs make a spreading pine silhouette.
            cone(*end, 0.17 * h, 0.35 * h, 0.105 * h, t, mat)
            cone(end[0], end[1], end[2] + 0.105 * h, 0.35 * h, 0.20 * h, 0.115 * h, t, mat + 4)
            cone(end[0], end[1], end[2] + 0.22 * h, 0.20 * h, 0.009, 0.045 * h, t, mat + 4)
        else:
            for side in (-1, 1):
                tip = (
                    end[0] + 0.13 * h * math.cos(t + side * 0.8),
                    end[1] + 0.13 * h * math.sin(t + side * 0.8),
                    end[2] + 0.15 * h,
                )
                branch(end, tip, 0.013 * h, 0.003 * h)


def on_lane(x, y):
    point = Vector((x, y))
    for route in paths:
        for start, end in zip(route, route[1:]):
            a, b = Vector(start), Vector(end)
            direction = b - a
            fraction = max(0, min(1, (point - a).dot(direction) / direction.length_squared))
            opening = max(0, 1 - (point - Vector(route[0])).length / 6)
            if (point - (a + fraction * direction)).length < 0.60 + 0.60 * opening:
                return True
    return False


# Stagger the trees throughout a continuous belt. The road remains solid right
# through the woods; its last stretches disappear behind overlapping crowns.
step = 0.74
trees = 0
for row in range(-44, 45):
    for col in range(-44, 45):
        x = step * (col + 0.5 * (row % 2) + rng.uniform(-0.32, 0.32))
        y = step * (row + rng.uniform(-0.32, 0.32))
        d = distance_to_town(x, y)
        belt = 10.6 + 1.4 * math.sin(0.28 * x + 0.22 * y) + 1.1 * math.cos(0.39 * y - 0.09 * x)
        u, v = (x + y) / root2, (x - y) / root2
        elevation = ridge_height(u, v, d)
        if d == 0 or (d > belt and elevation < 0.5) or on_lane(x, y):
            continue
        if elevation > 0.12:
            slope = abs(elevation - ridge_height(u, v, d + 0.50))
            cluster = math.cos(u * 0.8 + v * 0.42) + math.sin(v * 0.96)
            if slope > 0.36 or cluster < 0.29:
                continue
        front = v > 7
        if v > bank(u) - 0.85:
            continue
        if any(((u - a) / r) ** 2 + ((v - b) / (0.74 * r)) ** 2 < 1 for a, b, r in cliffs):
            continue
        # Dense rear woods, with openings on the near bank and winding shoulders.
        glade = math.sin(u * 0.43 + v * 0.17) + 0.68 * math.sin(v * 0.71 - u * 0.21)
        if front and glade < 0.56 or not front and d < 2.0 and glade < -0.74:
            continue
        # Short inner trees reveal the last roofs while taller outer ranks
        # overlap at projection height, especially around bends in the lanes.
        h = rng.uniform(1.45, 2.38) * (0.73 + 0.27 * min(d, 1.6) / 1.6)
        spread = rng.uniform(0.88, 1.19)
        angle = rng.uniform(0, math.tau)
        mat = rng.choice((1, 1, 2, 2, 3, 3, 4))
        # Species follow the site, with leafless groves at the water and wide
        # pines on ledges. Adjacent groups read at different scales from the wall.
        species = rng.random()
        if species < (0.55 if front else 0.13):
            winter_tree(x, y, elevation, h * 1.12, angle, mat, False)
            trees += 1
            continue
        if species < (0.76 if front else 0.43):
            winter_tree(x, y, elevation, h, angle, mat, True)
            trees += 1
            continue
        cone(x, y, elevation - 0.06, 0.065 * h, 0.045 * h, 0.35 * h, angle, 0)
        # Rounded understory clusters break up the repeating spruce profiles.
        grove = math.sin(x * 0.62 + y * 0.28) + math.cos(y * 0.73 - x * 0.19)
        if grove > 0.64 and rng.random() < 0.62:
            crown = ((0.22, 0.23), (0.44, 0.46), (0.68, 0.40), (0.82, 0.24), (0.91, 0.012))
            for (z, r), (top, rt) in zip(crown, crown[1:]):
                cone(
                    x,
                    y,
                    elevation + z * h,
                    r * h * spread,
                    rt * h * spread,
                    (top - z) * h,
                    angle,
                    mat + 4 if z >= 0.68 else mat,
                )
        else:
            for base, rise, length in ((0.10, 0.42, 0.52), (0.33, 0.35, 0.50), (0.57, 0.25, 0.43)):
                split = 0.44 + 0.08 * math.sin(angle + base)
                mid = rise * spread * h * (1 - split) + 0.013 * split
                cone(
                    x,
                    y,
                    elevation + base * h,
                    rise * spread * h,
                    mid,
                    length * h * split,
                    angle + base,
                    mat,
                )
                cone(
                    x,
                    y,
                    elevation + (base + length * split) * h,
                    mid,
                    0.013,
                    length * h * (1 - split),
                    angle + base,
                    mat + 4,
                )
        trees += 1
print(f"Rendered population: {len(admissions)} participant tiles, {trees} forest trees", flush=True)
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
# Four diagonal directions on screen, each with lights along the curb, plus
# reflected light beneath the plaza canopies. Keep the stage slightly quieter.
road_cells = set(map(tuple, town.plan["roads"]))
focus = []
for turn in range(0 if festival_preview else 4):
    angle = turn * math.pi / 2
    tx, ty = round(math.cos(angle)), round(math.sin(angle))
    for distance in (3.0, 5.15, 7.45, 9.9, 12.6):
        x, y = distance * tx - 2.74 * ty, distance * ty + 2.74 * tx
        if abs(distance) < 4 or (round(x), -round(y)) in road_cells:
            focus.append(street_light(x, y, 0.82))
marker = town.material("바깥 등불", "FFD6A1")
glow = marker.node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = town.color("FFE19A" if festival_preview else "FFD09A")
for x, y in [
    (-17, -8.55),
    (-20.8, -8.16),
    (-24.5, -10.1),
    (-30, -11.75),
    (-21.15, 9.53),
    (-24.0, 10.55),
]:
    ground = elevation_at(x, y)
    town.box("등주", (x, y, ground + 0.23), (0.055, 0.055, 0.55), forest_mats[0])
    town.box("등불", (x, y, ground + 0.57), (0.15, 0.15, 0.17), marker)
    town.box("갓", (x, y, ground + 0.68), (0.2, 0.2, 0.05), forest_mats[0])
    existing.append(street_light(x, y, ground + 0.48))

# Short covered market galleries on each side leave the four middle entries
# open. They are plaza furnishings, outside the 400 admission slots.
canopy_mats = [
    town.material("장터 진홍 차양", "DE3D44"),
    town.material("장터 코랄 차양", "EE7863"),
    town.material("장터 소나무 차양", "356558"),
]
for canopy in canopy_mats:
    town.add_snow(
        canopy, town.control, town.color("E0E8F0" if festival_preview else "FFE7CD"), 0.11, 0.59
    )
timber = town.material("장터 기둥", "713F3A")
counter = town.material("장터 매대", "DE936F")
for side in range(4):
    angle = side * math.pi / 2
    tx, ty = round(math.cos(angle)), round(math.sin(angle))
    for slot, t in enumerate((-1.77, -0.91, 0.91, 1.77)):
        # Narrow end bays also leave a passage around each corner.
        x, y = tx * t - ty * 2.23, ty * t + tx * 2.23

        # Leave the tree a clear corner within the plaza, away from the stage roof.
        if festival_preview and ((x > 1.25 and y > 1.25) or (x > 2 and y > 0.5)):
            continue

        if preview_layers and (side != 1 or slot not in (0, 3)):
            continue

        def at(u, v, z):
            return x + u * tx - v * ty, y + u * ty + v * tx, z

        verts = [
            at(u, v, z) for u in (-0.419, 0.419) for v, z in ((-0.34, 0.59), (0, 0.83), (0.34, 0.59))
        ]
        mesh_object(
            "시장 맞배 차양",
            verts,
            [(0, 3, 4, 1), (1, 4, 5, 2), (0, 1, 2), (5, 4, 3)],
            [canopy_mats[(slot + side) % 3]],
        )
        stall = town.box("장터 매대", at(0, 0.02, 0.18), (0.71, 0.47, 0.32), counter)
        stall.rotation_euler.z = angle
        for u in (-0.34, 0.34):
            for v in (-0.24, 0.24):
                town.box("차양 기둥", at(u, v, 0.41), (0.045, 0.045, 0.42), timber)
        fascia = town.box("처마 불빛", at(0, -0.322, 0.574), (0.79, 0.025, 0.036), marker)
        fascia.rotation_euler.z = angle
    for t in (-1.45, 1.45):
        x, y = tx * t - ty * 1.76, ty * t + tx * 1.76
        focus.append(street_light(x, y, 0.70))

windows = []
for key, mesh in town.meshes.items():
    for mat in mesh.materials:
        role = mat.name.split(".")[0]
        shader = mat.node_tree.nodes["Principled BSDF"]
        if role == "glass" and "house" in key:
            shader.inputs["Emission Color"].default_value = town.color(
                "FFD46D" if festival_preview else "FFD299"
            )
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
    if (
        node.type != "MIX_RGB"
        or mat in (terrain, lane, rock, ground_bank, rubble, setts)
        or mat in forest_mats
        or mat in canopy_mats
    ):
        continue
    role = mat.name.split(".")[0]
    roof = role in ("roof", "무대 지붕")
    tone = (
        "FADBC1" if roof else ("E4ADAF" if role in ("광장", "주동선", "골목", "줄눈") else "E8B8B0")
    )
    if festival_preview:
        tone = (
            "E9F1F5"
            if roof
            else ("A2B8D0" if role in ("광장", "주동선", "골목", "줄눈") else "BCC9D6")
        )
    node.inputs[2].default_value = town.color(tone)
    for n in mat.node_tree.nodes:
        if n.type == "TEX_NOISE":
            n.inputs["Scale"].default_value = 1.3
            n.inputs["Detail"].default_value = 1.2
    # Leave some original pigment showing on awnings and planted ground.
    strength = node.inputs[0].links[0].from_node.inputs[1]
    strength.default_value *= 0.83 if roof else 0.68

scene.cycles.samples = int(os.environ.get("TOWN_STUDY_SAMPLES", "16"))
scene.cycles.sample_clamp_indirect = 2.0
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = False
scene.render.resolution_percentage = int(os.environ.get("TOWN_STUDY_PERCENT", "100"))
# Fade contrast in the outer landscape according to distance from the actual
# lots. The widest branches still occlude the road, but cannot outshine it.
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

study_view = os.environ.get("TOWN_VIEW", "overview")
if study_view == "market-doorway":
    # The actual bungeoppang cart and attic house share this street in layout.json.
    center = Vector((-5.47, 3.72, 0.26))
    # A higher view keeps the food counter visible behind the street lamps.
    view_direction = Vector((-5.8, -8.0, 8.5)).normalized()
    scene.camera.location = center + view_direction * 75
    scene.camera.rotation_euler = (-view_direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = 4.15
    scene.render.resolution_x, scene.render.resolution_y = 1184, 800
elif study_view == "resident-market":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resident-study"))
    from residents import market_samples

    market_samples(scene)
    center = Vector((-6.06, 3.44, .32))
    direction = Vector((-2.0, -8.0, 6.8)).normalized()
    scene.camera.location = center + direction * 75
    scene.camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = 2.95
    scene.render.resolution_x, scene.render.resolution_y = 1050, 690
bpy.context.view_layer.update()


def camera_xy(x, y):
    pos = world_to_camera_view(scene, scene.camera, Vector((x, y, 0)))
    return np.array([pos.x, pos.y])


w, h = 680, 384
origin = camera_xy(0, 0)
axes = np.column_stack((camera_xy(1, 0) - origin, camera_xy(0, 1) - origin))
j, i = np.mgrid[:h, :w]
xy = np.linalg.solve(
    axes, np.stack(((i + 0.5) / w - origin[0], (j + 0.5) / h - origin[1])).reshape(2, -1)
)
x, y = xy.reshape(2, h, w)
distance = np.full((h, w), 1e3)
for a, b in districts:
    distance = np.minimum(distance, np.maximum(np.abs(x - a) - 3.0, np.abs(y - b) - 3.0))
# Overlapping district edges have the same distance as an external edge;
# distance is zeroed inside all lots before feathering the outer silhouette.
t = np.clip(distance, 0, None)
shade = 0.24 * np.clip(t / 3.0, 0, 1) + 0.34 * np.clip((t - 1.0) / 6.5, 0, 1)
frame = np.maximum(abs((i + 0.5) / w - 0.5) * 2, abs((j + 0.5) / h - 0.5) * 2)
shade += 0.10 * np.clip((frame - 0.78) / 0.22, 0, 1)
mask = bpy.data.images.new("숲 바깥 그늘", width=w, height=h, float_buffer=True)
mask.colorspace_settings.name = "Non-Color"
rgba = np.ones((h, w, 4), dtype=np.float32)
rgba[:, :, :3] = np.minimum(shade, 0.66)[:, :, None]
mask.pixels.foreach_set(rgba.ravel())
mask.update()
scene.use_nodes = True
comp = scene.node_tree
comp.nodes.clear()
passes = comp.nodes.new("CompositorNodeRLayers")
source = comp.nodes.new("CompositorNodeImage")
source.image = mask
scale = comp.nodes.new("CompositorNodeScale")
scale.space = "RENDER_SIZE"
comp.links.new(source.outputs["Image"], scale.inputs["Image"])
falloff = comp.nodes.new("CompositorNodeMixRGB")
falloff.blend_type = "MULTIPLY"
falloff.inputs[2].default_value = (0.30, 0.40, 0.48, 1)
comp.links.new(scale.outputs[0], falloff.inputs[0])
comp.links.new(passes.outputs["Image"], falloff.inputs[1])
final = comp.nodes.new("CompositorNodeComposite")
comp.links.new(falloff.outputs[0], final.inputs[0])

stages = {0: (0, 0), 8: (0.46, 0.20), 40: (0.71, 0.60), 120: (1, 1)}
purchases_to_render = map(
    int, os.environ.get("TOWN_PURCHASES", "120" if festival_preview else "0,8,40,120").split(",")
)
if festival_preview:
    from festival_lights import decorate, shop_frontages, light_night

    lane_width = float(os.environ.get("TOWN_LANE_WIDTH", "0.75"))
    if not 0.65 <= lane_width <= 1:
        raise ValueError("TOWN_LANE_WIDTH must be between 0.65 and 1.00")
    shop_frontages(town, admissions, lane_width)
    if study_view == "overview":
        # Link a color sample to its first actual tile in this fixed-camera preview.
        anchors = {}
        for i, guest in enumerate(admissions, 1):
            key = guest["venue"] + "/" + guest.get("colorway", "coral")
            if key not in anchors:
                center = scene.objects[str(i)].location + Vector((0, 0, .25))
                uv = world_to_camera_view(scene, scene.camera, center)
                anchors[key] = [round(uv.x, 5), round(1 - uv.y, 5)]
        (town.frames / f"anchors-{population}.json").write_text(json.dumps(anchors))
    before = set(bpy.data.lights)
    decorate(town, [] if preview_layers else admissions, central_tree=preview_layers)
    festive_sources = [(lamp, lamp.energy) for lamp in bpy.data.lights if lamp not in before]
    festive_bulbs = [
        (
            mat.node_tree.nodes["Principled BSDF"],
            mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value,
        )
        for mat in [*bpy.data.meshes["축제 거리"].materials, bpy.data.materials["전구"]]
        if mat.use_nodes
    ]
    glare = comp.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.25
    glare.size = 7
    glare.mix = -0.65
    comp.links.new(falloff.outputs[0], glare.inputs[0])
    comp.links.new(glare.outputs[0], final.inputs[0])

if festival_preview and preview_layers:
    from interactive_layers import bake
    bake(town, admissions, windows, festive_bulbs, glow)
    purchases_to_render = ()

for purchases in purchases_to_render:
    depth, dusk = stages[purchases]
    town.snow_amount.default_value = depth
    mix.inputs[0].default_value = dusk
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.46 - 0.13 * dusk
    town.sun.data.energy = 1.36 - 0.33 * dusk
    for source in existing:
        source.energy = 8 + 18 * dusk
    for source in focus:
        source.energy = 9 + 39 * dusk
    glow.inputs["Emission Strength"].default_value = 1.7 + 1.5 * dusk
    for shader in windows:
        shader.inputs["Emission Strength"].default_value = 0.16 + 1.30 * dusk
    stage = town.light.node_tree.nodes["Principled BSDF"]
    stage.inputs["Emission Color"].default_value = town.color(
        "FFE19A" if festival_preview else "FFC28B"
    )
    stage.inputs["Emission Strength"].default_value = 0.3 + 2.5 * dusk
    scene.render.filepath = str(town.frames / f"evening-{population}-{purchases}.png")
    if festival_preview:
        light_night(town, existing, focus, windows, glow, stage, dusk)
        for lamp, energy in festive_sources:
            lamp.energy = energy * dusk
        for shader, energy in festive_bulbs:
            shader.inputs["Emission Strength"].default_value = energy * dusk
            if energy > 0:
                # In the opening frame these are small pieces of tinted glass in daylight.
                shade = town.color("997D62")
                lit = shader.inputs["Emission Color"].default_value
                shader.inputs["Base Color"].default_value = tuple(
                    a + (b - a) * dusk for a, b in zip(shade, lit)
                )
        suffix = "" if study_view == "overview" else f"-{study_view}"
        scene.render.filepath = str(town.frames / f"festival-{population}-{purchases}{suffix}.png")
    bpy.ops.render.render(write_still=True)
