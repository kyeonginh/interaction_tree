"""Shared paving, street furniture and materials for the winter town."""
import math
import bpy
from mathutils import Vector

def apply_street_design(p, key, colors, *, place_lamps=True):
    night, red, wall, green, road, lot, gold, snow = colors
    scene, plan, color = (p['scene'], p['plan'], p['color'])

    def setcol(mat, tone):
        bs = mat.node_tree.nodes['Principled BSDF']
        pin = bs.inputs['Base Color']
        if pin.is_linked:
            pin = pin.links[0].from_node.inputs[1]
        pin.default_value = color(tone)

    def tint(a, b, v):
        return ''.join((f'{round(int(a[i:i + 2], 16) * (1 - v) + int(b[i:i + 2], 16) * v):02x}' for i in (0, 2, 4)))
    for typ, mesh in p['meshes'].items():
        garde = 'garden' in typ
        house = 'house' in typ
        for mat in mesh.materials:
            role = mat.name.split('.')[0]
            tones = {'roof': red if '-1' in typ or 'bakery' in typ else wall, 'ground': lot, 'wall': wall, 'stone': tint(road, night, 0.24), 'ink': night, 'glass': gold if house else tint(green, night, 0.33), 'trim': tint(wall, snow, 0.28)}
            if garde:
                tones.update(glass=green, wall=tint(lot, green, 0.42), trim=tint(wall, snow, 0.49), ink=red if 'berry' in typ else night, roof=tint(road, wall, 0.32))
            if role in tones:
                setcol(mat, tones[role])
    setcol(p['light'], gold)
    setcol(p['meadow'], lot)
    setcol(p['road'], tint(road, lot, 0.55))
    setcol(p['plaza'], road)
    setcol(p['roof'], red)
    mats = []

    def mat(title, col, emit=0):
        m = p['material'](title, col)
        if emit:
            bs = m.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value = color(col)
            bs.inputs['Emission Strength'].default_value = emit
        mats.append(m)
        return len(mats) - 1
    pave = mat('주동선', road)
    grout = mat('줄눈', tint(road, lot, 0.45))
    edging = mat('부지 가장자리', tint(lot, wall, 0.46))
    dark = mat('등주', tint(green, night, 0.68))
    pine = mat('가로수', green)
    light = mat('전구', gold, 1.9)
    ribbon = mat('리본', red)
    # Raised pavement needs its own snow response.
    for index, start_depth, cap in [(pave, 0.38, 0.36), (grout, 0.38, 0.36), (edging, 0.21, 0.77), (pine, 0.19, 0.84)]:
        p['add_snow'](mats[index], p['control'], color(snow), start_depth, cap)
    coords = []
    faces = []
    slots = []

    def poly(pts, m):
        i = len(coords)
        coords.extend(pts)
        faces.append(tuple(range(i, i + len(pts))))
        slots.append(m)

    def rect(x, y, w, d, h, m):
        poly([(x - w / 2, y - d / 2, h), (x + w / 2, y - d / 2, h), (x + w / 2, y + d / 2, h), (x - w / 2, y + d / 2, h)], m)

    def rod(a, b, r, R, m, n=6):
        a, b = (Vector(a), Vector(b))
        v = (b - a).normalized()
        u = v.orthogonal().normalized()
        w = v.cross(u)
        circle = [u * math.cos(i * math.tau / n) + w * math.sin(i * math.tau / n) for i in range(n)]
        lo = [a + r * c for c in circle]
        hi = [b + R * c for c in circle]
        for i in range(n):
            poly([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]], m)
        poly(hi, m)

    def post(x, y, h):
        rod((x, y, 0), (x, y, h), 0.021, 0.016, dark)

    def bulb(x, y, z, r):
        rod((x, y, z - r * 0.7), (x, y, z + r * 0.7), r * 0.66, r, light)

    def lamp(x, y):
        if not place_lamps:
            return
        source = bpy.data.lights.new('등불', 'POINT')
        source.energy = 5
        source.shadow_soft_size = 0.15
        source.color = (1, 0.66, 0.33)
        obj = bpy.data.objects.new('등불', source)
        scene.collection.objects.link(obj)
        obj.location = (x, y, 0.57)
        post(x, y, 0.65)
        rod((x, y, 0.59), (x, y, 0.62), 0.047, 0.073, dark, 4)
        rod((x, y, 0.62), (x, y, 0.76), 0.07, 0.085, light, 4)
        rod((x, y, 0.76), (x, y, 0.81), 0.099, 0.021, dark, 4)
        if key == 'A':
            for i in range(8):
                t = i * math.tau / 8
                rod((x + 0.061 * math.cos(t), y - 0.018, 0.49 + 0.061 * math.sin(t)), (x + 0.061 * math.cos(t + math.tau / 8), y - 0.018, 0.49 + 0.061 * math.sin(t + math.tau / 8)), 0.024, 0.024, pine)
            rod((x, y - 0.032, 0.43), (x + 0.037, y - 0.032, 0.39), 0.022, 0.012, ribbon)

    def tree(x, y):
        post(x, y, 0.45)
        if key == 'B':
            for i in range(6):
                t = i * 2.4
                a = (x, y, 0.31 + 0.036 * i)
                b = (x + 0.13 * math.cos(t), y + 0.13 * math.sin(t), 0.54 + 0.033 * i)
                rod(a, b, 0.016, 0.009, dark)
                bulb(*b, 0.019)
        else:
            for j, (z, r, h) in enumerate([(0.16, 0.19, 0.34), (0.32, 0.15, 0.31), (0.48, 0.11, 0.23)]):
                rod((x, y, z), (x, y, z + h), r, 0.012, pine, 7)
                if key == 'C' or j == 1:
                    bulb(x + r * 0.54, y - r * 0.65, z + 0.06, 0.023)
    roads = set(map(tuple, plan['roads']))
    for X, Y in sorted(roads):
        x, y = (X, -Y)
        if abs(x) < 3 and abs(y) < 3:
            continue
        main = abs(x) == 3 or abs(y) == 3
        if main:
            rect(x, y, 1, 1, -0.009, pave)
        axis = abs(x) == 3 if main else (X, Y + 1) in roads and (X, Y - 1) in roads

        def strip(a, b, w, d, m, z=-0.006):
            if axis:
                rect(x + b, y + a, d, w, z, m)
            else:
                rect(x + a, y + b, w, d, z, m)
        if key == 'A' and main:
            for j in range(3):
                strip(0, -0.49 + j / 3, 1, 0.012, grout)
                for i in (-0.26, 0.24):
                    strip(i + j % 2 * 0.17, -0.333 + j / 3, 0.012, 0.31, grout)
        elif key == 'B' and main:
            strip(0, -0.39, 1, 0.035, edging)
            strip(0, 0.39, 1, 0.035, edging)
            strip(-0.48, 0, 0.012, 0.75, grout)
        elif key == 'C' and main:
            for i in range(4):
                strip(-0.48 + i * 0.25, 0, 0.017, 0.9, grout)
        # Use the pavement edge on straight sections; keep junctions open.
        if (X, Y + 1) not in roads and (X, Y - 1) not in roads:
            axis = False
        elif (X + 1, Y) not in roads and (X - 1, Y) not in roads:
            axis = True
        else:
            continue
        t = Y if axis else X
        offset = 0.35 if (X + Y) % 2 else -0.35
        px = x + (offset if axis else 0)
        py = y + (0 if axis else offset)
        if main:
            if t % 3 == 2:
                lamp(px, py)
            elif t % 3 == 1:
                tree(px, py)
        elif (X * 11 + Y * 7) % 11 == 2:
            lamp(px, py)
    if key == 'C':
        for x, y in [(-3, -8), (-3, 5), (5, 3), (-5, -3), (3, -8)]:
            horizontal = abs(x) == 3

            def cable(t):
                a = (t - 0.5) * 0.86
                return (x + (a if horizontal else 0), y + (0 if horizontal else a), 0.88 - 0.13 * math.sin(math.pi * t))
            for t in [0, 1]:
                px, py, h = cable(t)
                post(px, py, h)
            for i in range(10):
                rod(cable(i / 10), cable((i + 1) / 10), 0.009, 0.009, dark)
                if i % 2:
                    bulb(*cable(i / 10), 0.025)
    # Venue bases cover these markings when a reserved lot fills.
    inside = mat('빈칸 안쪽', tint(lot, wall, 0.08))
    p['add_snow'](mats[inside], p['control'], color(snow), 0.21, 0.77)
    for s in plan['admissions']['mixed']:
        x, y = (s['col'], -s['row'])
        if key == 'A':
            rect(x, y, 0.89, 0.89, -0.025, inside)
            for a in [-0.33, 0.33]:
                for b in [-0.33, 0.33]:
                    rect(x + a, y + b, 0.15, 0.033, -0.022, edging)
                    rect(x + a + math.copysign(0.06, a), y + b - math.copysign(0.05, b), 0.033, 0.13, -0.021, edging)
        elif key == 'B':
            rect(x, y, 0.79, 0.73, -0.024, edging)
            rect(x, y, 0.74, 0.68, -0.02, inside)
        else:
            for a, b in [(-0.32, 0.25), (-0.22, 0.29), (0.23, -0.31)]:
                for i in (-1, 1):
                    rod((x + a, y + b, -0.022), (x + a + 0.025 * i, y + b + 0.015, 0.044), 0.01, 0.002, edging, 4)
    mesh = bpy.data.meshes.new('streets')
    mesh.from_pydata(coords, [], faces)
    for m in mats:
        mesh.materials.append(m)
    for f, i in zip(mesh.polygons, slots):
        f.material_index = i
    scene.collection.objects.link(bpy.data.objects.new('streets', mesh))
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.4
    p['sun'].data.energy = 1.35
