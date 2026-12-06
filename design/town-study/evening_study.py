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
# The poster moves from saturated red into coral and peach across large areas.
apply_street_design(
    vars(town),
    "A",
    [
        "8F313E",
        "DE3D44",
        "F8AF94",
        "0D514B",
        "E87766",
        "C35952",
        "FFDCAB",
        "FFE9CD",
    ],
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


# Carry the soil out beyond the lots, carrying the coral ground through gaps in the trees.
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

        tones.append(tone("CD6157", "A84045"))
        winter_tones.append(tone("BA797D", "96424B"))
        i = len(points)
        points.append((x, y, -0.065))
        if x > -62 and y > -62:
            faces.append((i - 126, i - 125, i, i - 1))
terrain = town.material("코랄빛 들판", "C35A54")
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

# Gentle bends break the isometric grid only after a road leaves the last occupied block.
paths = [
    [(-15, -9), (-17, -9), (-19.7, -8.6), (-21.8, -8.9), (-25, -11), (-29, -12), (-38, -14)],
    [(-15, 9), (-18, 9), (-21, 9.7), (-23, 11.1), (-26, 12), (-28, 12.3)],
]
lane = town.material("외곽 골목", "D7675C")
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

# Across the front, a bank opens onto water. Screen-oriented coordinates let
# its shape follow the village from this fixed overhead camera.
root2 = math.sqrt(2)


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


water = town.material("겨울 물가", "356864")
shoal = town.material("얕은 물", "588B7D")
rock = town.material("돌 둔덕", "AA8176")
town.add_snow(rock, town.control, town.color("F6DCC6"), 0.13, 0.82)
ground_bank = town.material("물가 흙길", "CE7F69")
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
ripple = town.material("물결", "8EADA2")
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
mesh_object("잔물결", pts, faces, [ripple])


# A two-level outcrop continues through the upper-left corner. The flatter
# shelves can support pines; the broken rock faces remain visible between them.
def smoothstep(value):
    t = max(0, min(1, value))
    return t * t * (3 - 2 * t)


def ridge_height(u, v, d):
    if u > 2 or v > -4 or d < 0.25:
        return 0
    profile = d + 0.64 * math.sin(u * 0.71 - v * 0.19) + 0.32 * math.cos(u * 0.93 + v * 0.61)
    shoulder = smoothstep((-u + 2) / 5) * smoothstep((-v - 4) / 4)
    return shoulder * (
        1.22 * smoothstep((profile - 0.65) / 1.22)
        + 1.58 * smoothstep((profile - 3.3) / 1.26)
        + 0.42 * smoothstep((profile - 7.4) / 1.12)
    )


ridge_face = town.material("단층 바위", "9B7676")
ridge_shelf = town.material("바위 위 이끼", "597266")
town.add_snow(ridge_face, town.control, town.color("E1CBC2"), 0.23, 0.44)
town.add_snow(ridge_shelf, town.control, town.color("EBDCCA"), 0.15, 0.75)
pts = []
faces = []
bands = []
nx, ny = 92, 92
for j in range(ny):
    for i in range(nx):
        u, v = -40 + i * 0.49, -45 + j * 0.49
        x, y, _ = world(u, v, 0)
        h = ridge_height(u, v, distance_to_town(x, y))
        pts.append((x, y, h - 0.06))
        k = len(pts) - 1
        if i and j:
            for face in ((k - nx - 1, k, k - nx), (k - nx - 1, k - 1, k)):
                levels = [pts[idx][2] for idx in face]
                if max(levels) > 0.02:
                    faces.append(face)
                    bands.append(int(max(levels) - min(levels) < 0.20))
ridge = mesh_object("북서쪽 바위 능선", pts, faces, [ridge_face, ridge_shelf])
ridge.polygons.foreach_set("material_index", bands)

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
            world(u + a * scale, v + b * scale, 0.04 + h * (z + rng.uniform(-0.06, 0.06)))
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

# Three tiers and a shared trunk keep the surrounding woods in the venue models' idiom.
forest_mats = [town.material("나무줄기", "53373E")]
for i, col in enumerate(("105249", "246356", "15443C", "427768")):
    m = town.material("전나무 수관", col)
    town.add_snow(m, town.control, town.color("D5CFC1"), 0.35, 0.35)
    forest_mats.append(m)
# The upper part of each crown has its own deposition response. Even the
# steep spruce tips turn pale while sheltered lower boughs keep their green.
forest_caps = []
for foliage in forest_mats[1:]:
    cap = foliage.copy()
    cap.name = "윗가지의 눈"
    nodes = cap.node_tree.nodes
    mix_node = next(n for n in nodes if n.type == "MIX_RGB")
    mix_node.inputs[2].default_value = town.color("E4DBD2")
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
            if (point - (a + fraction * direction)).length < 0.47:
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
for turn in range(4):
    angle = turn * math.pi / 2
    tx, ty = round(math.cos(angle)), round(math.sin(angle))
    for distance in (3.0, 5.15, 7.45, 9.9, 12.6):
        x, y = distance * tx - 2.74 * ty, distance * ty + 2.74 * tx
        if abs(distance) < 4 or (round(x), -round(y)) in road_cells:
            focus.append(street_light(x, y, 0.82))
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

# Short covered market galleries on each side leave the four middle entries
# open. They are plaza furnishings, outside the 400 admission slots.
canopy_mats = [
    town.material("장터 진홍 차양", "DE3D44"),
    town.material("장터 코랄 차양", "EE7863"),
    town.material("장터 소나무 차양", "356558"),
]
for canopy in canopy_mats:
    town.add_snow(canopy, town.control, town.color("FFE7CD"), 0.11, 0.59)
timber = town.material("장터 기둥", "713F3A")
counter = town.material("장터 매대", "DE936F")
for side in range(4):
    angle = side * math.pi / 2
    tx, ty = round(math.cos(angle)), round(math.sin(angle))
    for slot, t in enumerate((-1.77, -0.91, 0.91, 1.77)):
        # Narrow end bays also leave a passage around each corner.
        x, y = tx * t - ty * 2.23, ty * t + tx * 2.23

        def at(u, v, z):
            return x + u * tx - v * ty, y + u * ty + v * tx, z

        verts = [
            at(u, v, z)
            for u in (-0.419, 0.419)
            for v, z in ((-0.34, 0.59), (0, 0.83), (0.34, 0.59))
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
    if (
        node.type != "MIX_RGB"
        or mat in (terrain, lane, rock, ground_bank, ridge_face, ridge_shelf)
        or mat in forest_mats
        or mat in canopy_mats
    ):
        continue
    role = mat.name.split(".")[0]
    roof = role in ("roof", "무대 지붕")
    tone = (
        "FADBC1" if roof else ("E4ADAF" if role in ("광장", "주동선", "골목", "줄눈") else "E8B8B0")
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
# Fade contrast in the outer landscape according to distance from the actual
# lots. The widest branches still occlude the road, but cannot outshine it.
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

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
shade = 0.44 * np.clip((t + 0.04) / 1.65, 0, 1) + 0.44 * np.clip((t - 0.9) / 5.1, 0, 1)
frame = np.maximum(abs((i + 0.5) / w - 0.5) * 2, abs((j + 0.5) / h - 0.5) * 2)
shade += 0.10 * np.clip((frame - 0.78) / 0.22, 0, 1)
mask = bpy.data.images.new("숲 바깥 그늘", width=w, height=h, float_buffer=True)
mask.colorspace_settings.name = "Non-Color"
rgba = np.ones((h, w, 4), dtype=np.float32)
rgba[:, :, :3] = np.minimum(shade, 0.92)[:, :, None]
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
falloff.inputs[2].default_value = town.color("39343E")
comp.links.new(scale.outputs[0], falloff.inputs[0])
comp.links.new(passes.outputs["Image"], falloff.inputs[1])
final = comp.nodes.new("CompositorNodeComposite")
comp.links.new(falloff.outputs[0], final.inputs[0])

for purchases, dusk in [(0, 0), (120, 1)]:
    town.snow_amount.default_value = dusk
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
    stage.inputs["Emission Color"].default_value = town.color("FFC28B")
    stage.inputs["Emission Strength"].default_value = 0.3 + 2.5 * dusk
    scene.render.filepath = str(town.frames / f"evening-400-{purchases}.png")
    bpy.ops.render.render(write_still=True)
