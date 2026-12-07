"""Dimensions of the central spruce and sightline for the interactive overview."""
TREE_X, TREE_Y = .20, .36
TREE_WIDTH, TREE_HEIGHT = 1.92, 1.75
STAGE_CENTER = (-2.05, -.48)
DROP_PIXELS = 38


def tree_point(x, y, z):
    return (TREE_X + TREE_WIDTH*x, TREE_Y + TREE_WIDTH*y, TREE_HEIGHT*z)


def reserve_sightline(town, slots, count):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    scene = town.scene

    def screen(x, y, z):
        uv = world_to_camera_view(scene, scene.camera, Vector((x, y, z)))
        return uv.x*1600, (1-uv.y)*900

    cx, base = screen(*tree_point(0, 0, 0))
    _, tip = screen(*tree_point(0, 0, 3.51))
    half_width = .84 * TREE_WIDTH * 1600 / scene.camera.data.ortho_scale

    def clear(slot):
        x, y = screen(slot['col'], -slot['row'], 0)
        # Covers the largest atlas sprite, its plot offset and its entire fall.
        top, bottom = y-44-DROP_PIXELS, y+23
        if top > base+15 or bottom < tip-8:
            return True
        reach = half_width * min(1, max(0, (bottom-tip+8)/(base-tip-20)))
        return abs(x-cx) > reach + 42

    spares = [slot for slot in slots[count:] if clear(slot)]
    if count == len(slots):
        # A full-capacity bake uses the other street-facing lots in the same districts.
        roads = set(map(tuple, town.plan["roads"]))
        occupied = {(s["col"], s["row"]) for s in slots}
        offsets = town.manifest["modelPlacement"]["roadOffsetByQuarterTurn"]
        for gx, gy in town.plan["districts"]:
            for x in range(6*gx-2, 6*gx+3):
                for y in range(6*gy-2, 6*gy+3):
                    if (x, y) in roads or (x, y) in occupied:
                        continue
                    for q, (dx, dy) in enumerate(offsets):
                        if (x+dx, y+dy) in roads:
                            slot = dict(col=x, row=y, quarterTurn=q)
                            if clear(slot):
                                spares.append(slot)
                            break
    # Preserve the reviewed 300-person arrangement when extending it to 400.
    result = reserve_sightline(town, slots, 300) if count > 300 else []
    claimed = {(s["col"], s["row"]) for s in result}
    for guest in slots[len(result):count]:
        if (guest["col"], guest["row"]) not in claimed and clear(guest):
            result.append(guest)
            continue
        # Keep the chosen venue and finish. These spare plots already face a street.
        def priority(slot):
            q = slot['quarterTurn']
            return (q != guest['quarterTurn'], q >= 2,
                    (slot['col']-guest['col'])**2 + (slot['row']-guest['row'])**2)
        spot = min(spares, key=priority)
        spares.remove(spot)
        result.append({**guest, **{k: spot[k] for k in ('col', 'row', 'quarterTurn')}})
    return result
