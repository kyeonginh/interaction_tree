"""Eight winter garden installations. Geometry is shared by instances of each venue."""

from math import cos, pi, sin, tau

import bpy
from mathutils import Vector


def install_garden_lights(town, admissions):
    materials = []
    for name, paint, lit, strength in (
        ("황동 받침", "9C714A", "000000", 0),
        ("정원 잎", "33685A", "000000", 0),
        ("석류빛 유리", "D45B58", "FF6257", 2.1),
        ("포인세티아 포엽", "D42732", "F93220", 0.86),
        ("샴페인 유리", "E0B771", "FFCD7D", 3.0),
        ("상아색 유리", "E5D5B5", "FFF1BC", 2.4),
        ("촛등의 유백색 잔", "D4AB88", "FFA868", 0.55),
    ):
        mat = town.material(name, paint)
        shader = mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = 0.38
        if strength:
            shader.inputs["Emission Color"].default_value = town.color(lit)
            level = mat.node_tree.nodes.new("ShaderNodeGroup")
            level.node_tree = town.control
            gain = mat.node_tree.nodes.new("ShaderNodeMath")
            gain.operation = "MULTIPLY"
            gain.inputs[1].default_value = strength
            mat.node_tree.links.new(level.outputs[0], gain.inputs[0])
            mat.node_tree.links.new(gain.outputs[0], shader.inputs["Emission Strength"])
        materials.append(mat)

    # Faces look slightly out to the street and up towards the isometric camera.
    across = Vector((0.94, 0.342, 0)).normalized()
    up = Vector((0, 0, 1))
    normal = across.cross(up)
    tilt = (up * 0.83 - normal * 0.55).normalized()
    front = across.cross(tilt)
    meshes = {}
    for key in town.meshes:
        if "-garden-" not in key:
            continue
        vertices, faces, slots = [], [], []

        def rings(rows, slot, cap=True):
            first = len(vertices)
            n = len(rows[0])
            for coords in rows:
                vertices.extend(coords)
            if cap:
                faces.append(tuple(reversed(range(first, first + n))))
                slots.append(slot)
            for r in range(len(rows) - 1):
                for i in range(n):
                    a = first + r * n
                    j = (i + 1) % n
                    faces.append((a + i, a + j, a + n + j, a + n + i))
                    slots.append(slot)
            if cap:
                a = first + (len(rows) - 1) * n
                faces.append(tuple(range(a, a + n)))
                slots.append(slot)

        def tube(points, radius, slot, closed=False):
            pts = list(map(Vector, points))
            if closed:
                pts.append(pts[0])
            rows = []
            for i, center in enumerate(pts):
                prev = pts[i - 1] if i else (pts[-2] if closed else pts[0])
                after = pts[i + 1] if i + 1 < len(pts) else (pts[1] if closed else pts[-1])
                axis = (after - prev).normalized()
                guide = up if abs(axis.z) < 0.85 else across
                u = axis.cross(guide).normalized()
                v = axis.cross(u)
                rows.append(
                    [
                        center + radius * (u * cos(k * tau / 8) + v * sin(k * tau / 8))
                        for k in range(8)
                    ]
                )
            rings(rows, slot)

        def bead(center, radius, slot):
            center = Vector(center)
            rings(
                [
                    [
                        center
                        + Vector(
                            (
                                radius * cos(lat) * cos(t),
                                radius * cos(lat) * sin(t),
                                radius * sin(lat),
                            )
                        )
                        for t in (k * tau / 8 for k in range(8))
                    ]
                    for lat in (-1.49, -0.68, 0, 0.68, 1.49)
                ],
                slot,
            )

        def post(x, y, h):
            tube([(x, y, 0.018), (x, y, h)], 0.014, 0)

        def star(center, radius, slot):
            center = Vector(center)
            pts = [
                center
                + (across * sin(k * pi / 5) + tilt * cos(k * pi / 5))
                * radius
                * (0.47 if k % 2 else 1)
                for k in range(10)
            ]
            tube(pts, 0.014 if radius > 0.12 else 0.009, slot, True)

        def poinsettia(x, y, h, r, phase):
            center = Vector((x, y, h))
            tube([(x - 0.025, y + 0.025, 0.018), (x - 0.018, y + 0.018, h * 0.60), center], 0.012, 1)
            # Broad lower leaves and a shorter, offset whorl of scarlet bracts.
            for k in range(12):
                t = (k % 6 + (0.52 if k >= 6 else 0)) * tau / 6 + phase
                length = r * (0.73 if k >= 6 else 1)
                axis = across * sin(t) + tilt * cos(t)
                side = across * cos(t) - tilt * sin(t)
                rows = []
                for distance, width, depth in (
                    (0.01, 0.012, 0),
                    (0.44, 0.25, 0.13),
                    (0.74, 0.14, 0.16),
                    (1, 0.008, 0.13),
                ):
                    p = (
                        center
                        + length * (distance * axis + depth * front)
                        + (0.022 if k >= 6 else 0) * front
                    )
                    rows.append(
                        [
                            p + width * r * side,
                            p + r * 0.055 * front,
                            p - width * r * side,
                            p - r * 0.055 * front,
                        ]
                    )
                rings(rows, 3 if k < 6 else 2)
            for k in range(4):
                a = k * tau / 4
                bead(
                    center + front * 0.045 + r * 0.103 * (across * cos(a) + tilt * sin(a)),
                    r * 0.091,
                    4,
                )

        if key == "pine-garden-1":
            # Two swags wrap the outer edges of the layered pine. Their front
            # halves remain legible even when the broad branches collect snow.
            for z, radius, shift in ((0.40, 0.30, -0.035), (0.60, 0.235, 0.018)):
                ring = []
                for i in range(40):
                    a = i * tau / 40
                    point = Vector(
                        (
                            -0.16 + shift + radius * cos(a),
                            0.21 + radius * 0.92 * sin(a),
                            z + 0.05 * cos(3 * a + 0.4),
                        )
                    )
                    ring.append(point)
                    if i % 4 == 0:
                        bead(point - up * 0.014, 0.030, 2 if i % 8 else 4)
                tube(ring, 0.013, 4, True)
        elif key == "pine-garden-2":
            post(0.13, -0.19, 0.38)
            star((0.13, -0.19, 0.50), 0.228, 4)
            star((0.13, -0.19, 0.50), 0.143, 2)
        elif key == "berry-garden-1":
            for x, y, h, r, phase in (
                (-0.25, -0.19, 0.29, 0.15, 0.35),
                (-0.11, 0.06, 0.54, 0.205, 0.03),
                (0.18, -0.10, 0.36, 0.17, 0.46),
                (0.30, 0.17, 0.47, 0.11, 0.25),
            ):
                poinsettia(x, y, h, r, phase)
        elif key == "berry-garden-2":
            center = Vector((0.025, -0.08, 0.48))
            post(center.x, center.y, 0.26)
            ring = []
            for i in range(36):
                a = tau * i / 36
                radial = across * cos(a) + up * sin(a)
                tangent = -across * sin(a) + up * cos(a)
                p = center + 0.246 * radial
                ring.append(p)
                # Overlapping, tapered sprays preserve an evergreen silhouette in daylight.
                for sign in (-1, 1):
                    tube(
                        [
                            p,
                            p + 0.058 * tangent + sign * 0.032 * radial,
                            p + 0.092 * tangent + sign * 0.049 * radial,
                        ],
                        0.021,
                        1,
                    )
                if i % 6 == 2:
                    for offset in (-0.025, 0.012):
                        bead(p + offset * tangent + 0.038 * normal, 0.030, 2)
                elif i % 3 == 0:
                    bead(p + normal * 0.046, 0.017, 4)
            tube(ring, 0.040, 1, True)
            knot = center + up * 0.245 + normal * 0.075
            for sign in (-1, 1):
                axis = across * sign
                loop = [
                    knot,
                    knot + axis * 0.095 + up * 0.065,
                    knot + axis * 0.116 + up * 0.02,
                    knot + axis * 0.093 - up * 0.015,
                    knot,
                ]
                tube(loop, 0.021, 3)
                tube(
                    [knot, knot + axis * 0.028 - up * 0.064, knot + axis * 0.060 - up * 0.12],
                    0.018,
                    3,
                )
            bead(knot, 0.032, 2)
        elif key == "birch-garden-1":
            ends = [Vector((-0.35, 0.15, 0.60)), Vector((0.27, 0.17, 0.58))]
            anchors = ends
            ends = [p + Vector((0, -0.19, -0.022)) for p in anchors]
            for root, end in zip(anchors, ends):
                tube([root, end], 0.012, 0)
            wire = [ends[0].lerp(ends[1], i / 12) - up * 0.055 * sin(pi * i / 12) for i in range(13)]
            tube(wire, 0.009, 0)
            for i, r, drop in ((2, 0.083, 0.04), (6, 0.13, 0.06), (11, 0.089, 0.04)):
                p = wire[i]
                tube([p, p - up * drop], 0.007, 0)
                star(p - up * (drop + r), r, 5 if i != 6 else 4)
        elif key == "birch-garden-2":
            # Downward bells lean over the forecourt like a bank of snowdrops.
            for x, y, h, r in (
                (-0.26, -0.18, 0.36, 0.078),
                (-0.06, -0.01, 0.55, 0.105),
                (0.18, -0.13, 0.43, 0.083),
            ):
                arc = [
                    Vector((x - 0.045, y, 0.02)),
                    Vector((x - 0.065, y, h * 0.70)),
                    Vector((x - 0.02, y, h)),
                    Vector((x + 0.065, y, h + 0.015)),
                    Vector((x + 0.09, y, h - 0.045)),
                ]
                tube(arc, 0.014, 1)
                cap = arc[-1]
                rows = []
                for scale, lower in ((0.20, 0), (0.68, 0.04), (1, 0.105)):
                    rows.append(
                        [
                            cap
                            + Vector(
                                (
                                    scale * r * cos(k * tau / 12),
                                    scale * r * sin(k * tau / 12),
                                    -lower - (0.032 if scale == 1 and k % 2 == 0 else 0),
                                )
                            )
                            for k in range(12)
                        ]
                    )
                rings(rows, 5)
                bead(cap - up * 0.14, r * 0.40, 4)
        elif key == "stone-garden-1":
            for x, y, h, r in (
                (-0.26, -0.15, 0.21, 0.10),
                (-0.08, 0.02, 0.34, 0.12),
                (0.18, -0.10, 0.25, 0.092),
            ):

                def rim(radius, z):
                    return [
                        Vector((x + radius * cos(k * tau / 8), y + radius * sin(k * tau / 8), z))
                        for k in range(8)
                    ]

                rings(
                    [
                        rim(r * 0.83, 0.022),
                        rim(r * 0.94, h * 0.72),
                        rim(r, h),
                        rim(r * 0.74, h),
                        rim(r * 0.59, h * 0.60),
                    ],
                    6,
                )
                rings([rim(r * 0.95, h * 0.74), rim(r * 0.97, h * 0.88)], 4, False)
                bead((x, y, h + 0.014), r * 0.56, 4)
                bead((x, y, h + 0.08), r * 0.27, 5)
        else:  # Crescent over the stepped stone garden, open to the street.
            post(0.045, -0.16, 0.38)
            center = Vector((0.04, -0.16, 0.53))
            outline = []
            for i in range(29):
                a = (55 + i * 250 / 28) * pi / 180
                outline.append((0.245 * cos(a), 0.245 * sin(a)))
            for i in range(1, 21):
                t = i / 21
                outline.append(
                    (
                        0.245 * cos(55 * pi / 180) - 0.22 * sin(t * pi),
                        0.245 * sin(55 * pi / 180) * (2 * t - 1),
                    )
                )
            contour = [center + across * x + up * z for x, z in outline]
            rings([[p - normal * 0.022 for p in contour], [p + normal * 0.022 for p in contour]], 4)
            star(center + 0.15 * across + up * 0.04, 0.067, 5)
        mesh = bpy.data.meshes.new(key + " · 겨울 조형물")
        mesh.from_pydata(vertices, [], faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", slots)
        meshes[key] = mesh
    for index, guest in enumerate(admissions, 1):
        if guest["venue"] in meshes:
            obj = bpy.data.objects.new(guest["venue"] + " · 정원 조명", meshes[guest["venue"]])
            town.scene.collection.objects.link(obj)
            obj.parent = town.scene.objects[str(index)]
    return meshes
