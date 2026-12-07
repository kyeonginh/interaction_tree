"""Christmas night study, rendered via TOWN_NIGHT_STUDY=festival in evening_study.py.

The champagne-gold branching lights reference Marunouchi Naka-dori.
https://www.gotokyo.org/en/spot/ev002/index.html
"""

import math
import random

import numpy as np

from venue_fit import frontage_bounds

import bpy
from mathutils import Vector


def decorate(town, admissions, central_tree=False):
    dark = town.material("축제 등주", "263141")
    green = town.material("광장 전나무", "184B41")
    needles = town.material("광장 전나무 끝가지", "396C5E")
    berry = town.material("유리 장식", "DA2937")
    gold = town.material("따뜻한 전구", "FFE197")
    shader = gold.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = town.color("FFE19C")
    shader.inputs["Emission Strength"].default_value = 4.4
    wire_gold = town.material("전구 줄", "AF6922")
    wire_shader = wire_gold.node_tree.nodes["Principled BSDF"]
    wire_shader.inputs["Emission Color"].default_value = town.color("FFC26A")
    wire_shader.inputs["Emission Strength"].default_value = 0.85
    amber = town.material("호박색 펜던트", "F4A842")
    amb = amber.node_tree.nodes["Principled BSDF"]
    amb.inputs["Emission Color"].default_value = town.color("FFAC3A")
    amb.inputs["Emission Strength"].default_value = 3.2
    pearl = town.material("진주빛 가지 전구", "FFF0CB")
    pearl_shader = pearl.node_tree.nodes["Principled BSDF"]
    pearl_shader.inputs["Emission Color"].default_value = town.color("FFE7AF")
    pearl_shader.inputs["Emission Strength"].default_value = 4.6
    vertices, faces, slots = [], [], []

    def face(points, slot):
        start = len(vertices)
        vertices.extend(points)
        faces.append(tuple(range(start, len(vertices))))
        slots.append(slot)

    def rod(a, b, low, high, slot, sides=6):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        rim = [
            u * math.cos(i * math.tau / sides) + v * math.sin(i * math.tau / sides)
            for i in range(sides)
        ]
        bottom = [a + low * d for d in rim]
        top = [b + high * d for d in rim]
        for i in range(sides):
            j = (i + 1) % sides
            face([bottom[i], bottom[j], top[j], top[i]], slot)
        face(top, slot)

    def bulb(p, r, slot=4):
        x, y, z = p
        rod((x, y, z - r), p, r * 0.20, r, slot)
        rod(p, (x, y, z + r), r, r * 0.24, slot)

    def light(x, y, z, energy, radius):
        src = bpy.data.lights.new("눈길에 비치는 등불", "POINT")
        src.energy, src.shadow_soft_size, src.color = energy, radius, (1, 0.68, 0.26)
        obj = bpy.data.objects.new(src.name, src)
        town.scene.collection.objects.link(obj)
        obj.location = x, y, z

    roads = {(x, -y) for x, y in town.plan["roads"]}
    existing = [
        o.location.copy() for o in town.scene.objects if o.type == "LIGHT" and o.data.type == "POINT"
    ]
    posts = 0
    for x, y in sorted(roads):
        if max(abs(x), abs(y)) < 3:
            continue
        horizontal = (x - 1, y) in roads and (x + 1, y) in roads
        vertical = (x, y - 1) in roads and (x, y + 1) in roads
        if horizontal == vertical:
            continue
        t = x if horizontal else y
        lane = y if horizontal else x
        if (t + 2 * lane) % 7 != 1:
            continue
        edge = 0.39 if (x - y) % 2 == 0 else -0.39
        px, py = (x, y + edge) if horizontal else (x + edge, y)
        if any((p.x - px) ** 2 + (p.y - py) ** 2 < 2.1**2 for p in existing):
            continue
        existing.append(Vector((px, py, 0)))
        rod((px, py, 0), (px, py, 0.38), 0.022, 0.015, 0)
        rod((px, py, 0.37), (px, py, 0.40), 0.042, 0.055, 0, 4)
        rod((px, py, 0.40), (px, py, 0.49), 0.045, 0.056, 4, 4)
        rod((px, py, 0.49), (px, py, 0.54), 0.072, 0.014, 0, 4)
        light((px + x) / 2, (py + y) / 2, 0.43, 4.8, 0.20)
        posts += 1

    # A pair of suspended swags marks each market entrance.
    for turn in range(4):
        c = round(math.cos(turn * math.pi / 2))
        s = round(math.sin(turn * math.pi / 2))

        def rotated(x, y, z):
            return (c * x - s * y, s * x + c * y, z)

        for along in (4.2,):
            for offset in (-0.43, 0.43):
                a = rotated(along, 3 + offset, 0)
                rod(a, rotated(along, 3 + offset, 0.81), 0.027, 0.022, 0)
            points = [
                rotated(along, 2.57 + 0.86 * i / 12, 0.81 - 0.12 * math.sin(math.pi * i / 12))
                for i in range(13)
            ]
            for a, b in zip(points, points[1:]):
                rod(a, b, 0.010, 0.010, 0, 4)
            for i in (1, 3, 5, 7, 9, 11):
                bulb(points[i], 0.039)

    # The front edge of the roof varies among the eight stall models.
    # Join only adjacent stalls that face the same street.
    stall_eaves = {}
    # Warm strips are mounted inside the awnings, casting onto the counter and apron.
    for index, guest in enumerate(admissions, 1):
        if guest["category"] != "노점":
            continue
        building = town.scene.objects[str(index)]
        dx, row = town.manifest["modelPlacement"]["roadOffsetByQuarterTurn"][guest["quarterTurn"]]
        normal = Vector((dx, -row, 0))
        tangent = Vector((row, dx, 0))
        center = building.location - 0.056 * building.scale.y * normal
        center.z += 0.53 * building.scale.z
        half_strip = tangent * (0.25 * building.scale.x)
        rod(center - half_strip, center + half_strip, 0.009, 0.009, 6, 5)
        src = bpy.data.lights.new("매대 아래로 향하는 처마등", "AREA")
        src.shape, src.size, src.size_y = "RECTANGLE", 0.52 * building.scale.x, 0.09
        src.energy, src.color = 4.2, (1.0, 0.61, 0.28)
        obj = bpy.data.objects.new(src.name, src)
        town.scene.collection.objects.link(obj)
        obj.location = center
        obj.rotation_euler = (
            (0.90 * normal + Vector((0, 0, -0.70))).to_track_quat("-Z", "Y").to_euler()
        )
        roof_vertices = {
            i
            for poly in building.data.polygons
            if building.data.materials[poly.material_index].name.split(".")[0] == "roof"
            for i in poly.vertices
        }
        coords = [building.data.vertices[i].co for i in roof_vertices]
        front_y = min(v.y for v in coords)
        edge = [v for v in coords if v.y < front_y + 0.04]
        z = min(v.z for v in edge)
        # Round parasols have a narrow leading point; anchor the garland at the sides.
        span = 0.44 * (max(v.x for v in coords) - min(v.x for v in coords))
        midpoint = building.location - normal * front_y * building.scale.y
        midpoint.z += z * building.scale.z - 0.015
        half = tangent * span * building.scale.x
        stall_eaves[guest["col"], -guest["row"]] = (
            guest["quarterTurn"],
            tangent,
            normal,
            midpoint - half,
            midpoint + half,
        )

    def swag_greenery(a, b, outward, sag):
        pts = [
            a.lerp(b, i / 10) - Vector((0, 0, sag * math.sin(i * math.pi / 10))) for i in range(11)
        ]
        for i, (left, right) in enumerate(zip(pts, pts[1:])):
            rod(left, right, 0.030, 0.028, 1, 6)
            tip = right + outward * 0.030 - Vector((0, 0, 0.040 if i % 2 else 0.027))
            rod(left, tip, 0.034, 0.004, 2 if i % 3 == 0 else 1, 5)
            if i in (2, 7):
                bulb(tip, 0.015, 4)

    for (x, y), (turn, tangent, outward, left, right) in stall_eaves.items():
        step_x, step_y = round(tangent.x), round(tangent.y)
        prev = stall_eaves.get((x - step_x, y - step_y))
        nxt = stall_eaves.get((x + step_x, y + step_y))
        joined = nxt is not None and nxt[0] == turn
        if not joined and (prev is None or prev[0] != turn):
            continue
        swag_greenery(left, right, outward, 0.085)
        if joined:
            swag_greenery(right, nxt[3], outward, 0.025)
            knot = right.lerp(nxt[3], 0.5) + outward * 0.035
            up = Vector((0, 0, 1))
            for sign in (-1, 1):
                side = tangent * sign
                a = knot + 0.085 * side + 0.035 * up
                b = knot + 0.097 * side - 0.025 * up
                face([knot, a, b], 3)
                face([knot, knot + 0.035 * side - 0.105 * up, knot + 0.077 * side - 0.099 * up], 3)
            bulb(knot, 0.025, 3)

    # Long, suspended festoons follow short runs of actual streets. Each span
    # stays on one side of the path, so the walking surface remains visible.
    for x, y, dx, dy in [
        (-9, -8, 0, 1),
        (-9, 1, 0, 1),
        (-9, 9, 1, 0),
        (4, 9, 1, 0),
        (9, -8, 0, 1),
        (9, 3, 0, 1),
        (-8, -9, 1, 0),
        (1, -9, 1, 0),
        (-2, -3, 1, 0),
        (-3, -2, 0, 1),
        (3, -2, 0, 1),
        (-2, 3, 1, 0),
    ]:
        if not all((x + i * dx, y + i * dy) in roads for i in range(5)):
            continue

        def swag(s, z, side=0.34):
            return (x + s * dx - side * dy, y + s * dy + side * dx, z)

        span_end = 2 if (x, y, dx, dy) == (3, -2, 0, 1) else 4
        for s in range(0, span_end + 1, 2):
            rod(swag(s, 0.04), swag(s, 0.84), 0.027, 0.020, 0)
        for off in range(0, span_end, 2):
            ring = [swag(off + i / 10, 0.84 - 0.13 * math.sin(math.pi * i / 20)) for i in range(21)]
            for a, b in zip(ring, ring[1:]):
                rod(a, b, 0.014, 0.014, 5, 4)
            for i in (1, 4, 7, 10, 13, 16, 19):
                px, py, pz = ring[i]
                drop = 0.045 if i != 10 else 0.085
                rod((px, py, pz), (px, py, pz - drop), 0.009, 0.009, 0, 4)
                bulb((px, py, pz - drop), 0.028 if i != 10 else 0.045, 4 if i != 10 else 6)

    # Champagne lights follow real forked branches on both sides of the street.
    # Each bulb sits on a twig; a small octahedron keeps tree geometry light.
    def pin(pos, radius, slot):
        x, y, z = pos
        ring = [(x + radius, y, z), (x, y + radius, z), (x - radius, y, z), (x, y - radius, z)]
        for i in range(4):
            j = (i + 1) % 4
            face([ring[i], ring[j], (x, y, z + radius)], slot)
            face([ring[j], ring[i], (x, y, z - radius)], slot)

    for x, y in sorted(roads):
        if max(abs(x), abs(y)) < 3:
            continue
        horizontal = (x - 1, y) in roads and (x + 1, y) in roads
        vertical = (x, y - 1) in roads and (x, y + 1) in roads
        if horizontal == vertical:
            continue
        t = x if horizontal else y
        # Groups occupy two or three consecutive verges, with gaps between crowns.
        lane = y if horizontal else x
        group, member = divmod(t + (3 * lane) % 7, 7)
        if member >= 2 + (group + lane) % 2 or max(abs(x), abs(y)) <= 3:
            continue
        rng = random.Random((x + 50) * 1031 + y)
        side = 1 if (group + lane) % 2 else -1
        along = Vector((1, 0, 0) if horizontal else (0, 1, 0))
        inward = Vector((0, -side, 0) if horizontal else (-side, 0, 0))
        foot = Vector((x, y, 0.006)) - 0.41 * inward + rng.uniform(-0.08, 0.08) * along
        fork = foot + Vector((0, 0, rng.uniform(0.52, 0.70))) + 0.06 * inward
        rod(foot, fork, 0.033, 0.022, 0)
        for direction in (-1, 1):
            joint = fork + direction * along * rng.uniform(0.19, 0.32) + 0.08 * inward
            joint.z += rng.uniform(0.19, 0.29)
            rod(fork, joint, 0.024, 0.015, 0, 5)
            for twig in range(3):
                end = (
                    joint + direction * rng.uniform(0.24, 0.48) * along + (twig - 0.6) * 0.18 * inward
                )
                end.z += rng.uniform(0.11, 0.38)
                bend = joint.lerp(end, 0.52)
                bend.z += rng.uniform(-0.04, 0.04)
                rod(joint, bend, 0.014, 0.009, 0, 4)
                rod(bend, end, 0.009, 0.003, 0, 4)
                if rng.random() < 0.18:
                    continue
                for f in (0.22, 0.64, 0.94):
                    pin(bend.lerp(end, f), rng.uniform(0.015, 0.024), 7 if twig == 2 else 4)
                pin(joint.lerp(bend, 0.68), 0.018, 6)

    # A single tall, decorated spruce in the open space beside the stage.
    tree_start = len(vertices)
    x, y = 1.85, 1.77
    rod((x, y, 0), (x, y, 2.66), 0.09, 0.01, 0)
    layers = [
        (0.28, 0.72, 1.05),
        (0.67, 0.62, 1.00),
        (1.04, 0.52, 0.93),
        (1.40, 0.423, 0.84),
        (1.74, 0.316, 0.75),
        (2.04, 0.224, 0.63),
        (2.31, 0.14, 0.54),
    ]
    for j, (z, r, h) in enumerate(layers):
        z, r, h = z * 1.23, r * 1.14, h * 1.23
        tips = []
        for i in range(24):
            a = i * math.tau / 24 + j * 0.31
            radius = r * (0.81 if i % 2 else 1)
            tips.append(
                (x + radius * math.cos(a), y + radius * math.sin(a), z + (0.12 if i % 2 else 0))
            )
        for i, p in enumerate(tips):
            face([p, tips[(i + 1) % len(tips)], (x, y, z + h)], 1 if i % 4 else 2)
        for i in range(max(6, 23 - 3 * j)):
            n = max(6, 23 - 3 * j)
            a = i * math.tau / n + j * 0.9
            hbulb = 0.095 + 0.06 * math.sin(2 * a + 0.4 * j)
            br = r * (1 - hbulb / h) * 0.97
            px, py, pz = x + br * math.cos(a), y + br * math.sin(a), z + hbulb
            if i % 4:
                bulb((px, py, pz), 0.038, 4)
            else:
                radius = 0.109 * (1 - 0.07 * j)
                kind = (j + i//4) % 3 if central_tree else 0
                if kind == 2:
                    # A folded ivory bow viewed along the local branch tangent.
                    tangent = Vector((-math.sin(a), math.cos(a), 0))
                    up = Vector((0, 0, 1))
                    knot = Vector((px, py, pz))
                    for sign in (-1, 1):
                        side = sign * radius * tangent
                        face([knot, knot+side*1.23+up*radius*.68,
                              knot+side*1.38-up*radius*.38], 9)
                        face([knot, knot+side*.66-up*radius*1.08,
                              knot+side*.20-up*radius*1.15], 9)
                    bulb(knot, radius*.30, 8)
                    continue
                for lo, hi in zip((-1.48, -0.72, 0, 0.72), (-0.72, 0, 0.72, 1.48)):
                    rod(
                        (px, py, pz + radius * math.sin(lo)),
                        (px, py, pz + radius * math.sin(hi)),
                        radius * math.cos(lo),
                        radius * math.cos(hi),
                        8 if kind == 1 else 3,
                        10,
                    )
                rod(
                    (px, py, pz + 0.94 * radius),
                    (px, py, pz + 1.12 * radius),
                    radius * 0.24,
                    radius * 0.22,
                    5,
                )
    bulb((x, y, 3.50), 0.06)
    if central_tree:
        from plaza import tree_point
        vertices[tree_start:] = [tree_point(px-x, py-y, pz) for px, py, pz in vertices[tree_start:]]
        light(*tree_point(.36, -.40, 1.25), 9, .38)
    else:
        light(x + 0.36, y - 0.40, 1.25, 9, 0.38)
    mesh = bpy.data.meshes.new("축제 거리")
    mesh.from_pydata(vertices, [], faces)
    for m in (dark, green, needles, berry, gold, wire_gold, amber, pearl):
        mesh.materials.append(m)
    if central_tree:
        for name, tone in (("샴페인 금빛 오너먼트", "EABE6E"), ("아이보리 벨벳 리본", "FFEDCE")):
            mesh.materials.append(town.material(name, tone))
    mesh.polygons.foreach_set("material_index", slots)
    town.scene.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    print(f"Festival scene: {posts} additional street lamps, market garlands, 1 spruce", flush=True)


def light_night(town, existing, focus, windows, glow, stage, dusk):
    def fade(start, end):
        return tuple(a + (b - a) * dusk for a, b in zip(start, end))

    sky = town.scene.world.node_tree.nodes["Background"]
    sky.inputs[0].default_value = fade((0.86, 0.93, 0.90, 1), (0.14, 0.27, 0.75, 1))
    sky.inputs[1].default_value = 0.46 - 0.34 * dusk
    town.sun.data.color = fade((1, 1, 1), (0.10, 0.28, 0.78))
    town.sun.data.energy = 1.36 - 0.88 * dusk
    for group, energy in ((existing, 8), (focus, 8)):
        for lamp in group:
            lamp.color, lamp.energy = (1, 0.73, 0.34), energy * dusk
    for shader in windows:
        shader.inputs["Base Color"].default_value = fade(town.color("926E67"), town.color("FFD790"))
        shader.inputs["Emission Strength"].default_value = 0.85 * dusk
    glow.inputs["Emission Strength"].default_value = 1.15 * dusk
    stage.inputs["Emission Strength"].default_value = 1.05 * dusk


def shop_frontages(town, admissions, width_ratio):
    """Level paving and snowy plots share a plane; the existing grid decides land use."""
    roads = {(x, -y) for x, y in town.plan["roads"]}
    plots = {
        (6 * gx + i, -6 * gy + j)
        for gx, gy in town.plan["districts"]
        for i in range(-2, 3)
        for j in range(-2, 3)
    } - roads
    offsets = town.manifest["modelPlacement"]["roadOffsetByQuarterTurn"]
    # Put the regained space at the front of each plot. Keep the public square
    # and admission coordinates fixed across camera views and purchase counts.
    margin = (1 - width_ratio) / 2
    # Fit the silhouette in venue-local axes, ignoring the glTF's square base.
    # Center the frontage, then put the front edge toward its actual street.
    frontage = 0.96
    depth = 0.87
    front_edge = 0.40 + 0.60 * margin
    bounds = {}
    for venue, mesh in town.meshes.items():
        visible = {
            i
            for face in mesh.polygons
            if mesh.materials[face.material_index].name.split(".")[0] != "ground"
            for i in face.vertices
        }
        points = np.array([mesh.vertices[i].co[:] for i in visible])
        bounds[venue] = frontage_bounds(venue, points)
    for index, guest in enumerate(admissions, 1):
        x, y = guest["col"], -guest["row"]
        dx, row = offsets[guest["quarterTurn"]]
        normal = Vector((dx, -row, 0))
        tangent = Vector((row, dx, 0))
        lo, hi = bounds[guest["venue"]]
        sx = frontage / (hi[0] - lo[0])
        sy = depth / (hi[1] - lo[1])
        sz = min(1.13, (sx + sy) / 2) if guest["category"] == "노점" else 1
        building = town.scene.objects[str(index)]
        building.scale = (sx, sy, sz)
        building.location = (
            Vector((x, y, 0.002))
            - tangent * ((lo[0] + hi[0]) / 2 * sx)
            + normal * (front_edge + lo[1] * sy)
        )
        assert -0.5 <= front_edge - depth < front_edge <= 0.5
    print(
        f"Fitted {len(admissions)} venues, {len(bounds)} meshes: width={frontage}, depth={depth}",
        flush=True,
    )

    # Store foot traffic in world space. Adjacent shops and streets sample the
    # same field; the venue mesh and its grid never dictate a snow boundary.
    cells = sorted(roads | plots)
    xmin = min(x for x, y in cells) - 0.5
    ymin = min(y for x, y in cells) - 0.5
    width = int(max(x for x, y in cells) + 0.5 - xmin)
    height = int(max(y for x, y in cells) + 0.5 - ymin)
    density = 24
    deposit = np.ones((height * density, width * density), dtype=np.float32)

    def stamp(cx, cy, rx, ry, along_x):
        sx, sy = (rx, ry) if along_x else (ry, rx)
        left = max(0, int((cx - sx - xmin) * density))
        right = min(width * density, math.ceil((cx + sx - xmin) * density))
        low = max(0, int((cy - sy - ymin) * density))
        high = min(height * density, math.ceil((cy + sy - ymin) * density))
        xx = xmin + (np.arange(left, right) + 0.5) / density
        yy = ymin + (np.arange(low, high)[:, None] + 0.5) / density
        dist = ((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2
        # Coherent variation is shared by all neighboring stamps.
        dist += 0.08 * np.sin(xx * 11 + yy * 6) + 0.045 * np.sin(yy * 18 - xx * 9)
        field = deposit[low:high, left:right]
        np.minimum(field, np.clip((dist - 0.40) / 0.60, 0, 1), out=field)

    for x, y in sorted(roads):
        for dx, dy in ((1, 0), (0, 1)):
            if (x + dx, y + dy) in roads:
                stamp(x + 0.5 * dx, y + 0.5 * dy, 1.00, 0.58 * width_ratio, bool(dx))
        if abs(x) <= 2 and abs(y) <= 2:
            stamp(x, y, 1.1, 1.1, True)
    for guest in admissions:
        x, y = guest["col"], -guest["row"]
        dx, row = offsets[guest["quarterTurn"]]
        dy = -row
        house = guest["category"] == "겨울 가정집"
        across = -0.23 if house else 0
        reach = (0.50 if house else 0.46) + margin * 0.6
        stamp(
            x + reach * dx - across * dy,
            y + reach * dy + across * dx,
            0.64,
            0.14 if house else (0.40 if guest["category"] == "노점" else 0.24),
            bool(dx),
        )

    image = bpy.data.images.new(
        "길과 출입구의 적설 분포",
        width=width * density,
        height=height * density,
        float_buffer=True,
        is_data=True,
    )
    pixels = np.ones((*deposit.shape, 4), dtype=np.float32)
    pixels[:, :, :3] = deposit[:, :, None]
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    ground = town.material("매대에서 골목으로 이어지는 포장", town.palette["road"])
    tree = ground.node_tree
    shader = tree.nodes["Principled BSDF"]
    sample = tree.nodes.new("ShaderNodeTexImage")
    sample.image = image
    sample.extension = "EXTEND"
    level = tree.nodes.new("ShaderNodeGroup")
    level.node_tree = town.control
    coverage = tree.nodes.new("ShaderNodeMath")
    coverage.operation = "MULTIPLY"
    tree.links.new(sample.outputs["Color"], coverage.inputs[0])
    tree.links.new(level.outputs[0], coverage.inputs[1])
    # Worn sandstone is slightly darker even before the first purchase.
    dry_paving = tree.nodes.new("ShaderNodeMixRGB")
    dry_paving.inputs[1].default_value = town.color(town.palette["road"])
    dry_paving.inputs[2].default_value = town.color("BDA981")
    tree.links.new(sample.outputs["Color"], dry_paving.inputs[0])
    paving = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(dry_paving.outputs[0], paving.inputs[1])
    paving.inputs[2].default_value = town.color("716A71")
    tree.links.new(level.outputs[0], paving.inputs[0])
    surface = tree.nodes.new("ShaderNodeMixRGB")
    surface.inputs[2].default_value = town.color("DBE4EB")
    tree.links.new(paving.outputs[0], surface.inputs[1])
    tree.links.new(coverage.outputs[0], surface.inputs[0])
    tree.links.new(surface.outputs[0], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.83
    shader.inputs["Emission Color"].default_value = town.color("829DCB")
    ambient = tree.nodes.new("ShaderNodeMath")
    ambient.operation = "MULTIPLY"
    ambient.inputs[1].default_value = 0.08
    tree.links.new(coverage.outputs[0], ambient.inputs[0])
    tree.links.new(ambient.outputs[0], shader.inputs["Emission Strength"])
    verts, faces, uvs = [], [], []
    for x, y in cells:
        first = len(verts)
        for u, v in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            verts.append((x + u, y + v, 0.006))
            uvs.extend(((x + u - xmin) / width, (y + v - ymin) / height))
        faces.append(tuple(range(first, first + 4)))
    mesh = bpy.data.meshes.new("눈과 포장을 함께 받는 골목 바닥")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(ground)
    mesh.uv_layers.new().data.foreach_set("uv", uvs)
    town.scene.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
