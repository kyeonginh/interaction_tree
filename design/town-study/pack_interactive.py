"""After interactive_layers.py renders, run this script with TOWN_RENDER_DIR as its argument."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from settled_snow import snow_layers


def walking_surface(layout, pavement):
    """Project a soft strip along connected lanes, excluding the open square."""
    cells = {tuple(road['cell']): road['p'] for road in layout['roads']}
    scale = 40
    xmin = min(x for x, y in cells) - 1
    ymin = min(y for x, y in cells) - 1
    grid = Image.new('L', ((max(x for x, y in cells)-xmin+2)*scale,
                           (max(y for x, y in cells)-ymin+2)*scale))
    brush = ImageDraw.Draw(grid)
    radius = 16
    for x, y in cells:
        if max(abs(x), abs(y)) < 3:
            continue
        px, py = (x-xmin)*scale, (y-ymin)*scale
        brush.ellipse((px-radius, py-radius, px+radius, py+radius), fill=255)
        for dx, dy in ((1, 0), (0, 1)):
            other = (x+dx, y+dy)
            if other in cells and max(map(abs, other)) >= 3:
                brush.line((px, py, px+dx*scale, py+dy*scale), fill=255, width=2*radius+1)
    origin = np.array(cells[0, 0])
    axes = np.column_stack((cells[1, 0]-origin, cells[0, 1]-origin))
    inverse = scale * np.linalg.inv(axes)
    offset = -inverse @ origin - scale*np.array([xmin, ymin])
    mapping = np.column_stack((inverse, offset)).ravel()
    footprint = grid.filter(ImageFilter.GaussianBlur(3)).transform(
        pavement.size, Image.Transform.AFFINE, mapping, Image.Resampling.BILINEAR)
    return np.asarray(ImageChops.multiply(footprint, pavement), dtype=np.float32)/255


def charcoal_night(frame, walkway=None, darkening=0):
    pixels = np.asarray(frame, dtype=np.float32)
    r, g, b = pixels[:, :, :3].transpose(2, 0, 1)
    luma = .2126*r + .7152*g + .0722*b
    cool = np.clip((b-r+6)/15, 0, 1) * np.clip((b-g+8)/12, 0, 1)
    tone = np.clip((luma-24)/40, 0, 1)
    chroma = np.clip((np.maximum(g, b)-r-14)/22, 0, 1)
    target = np.stack((luma-2+8*tone-8*chroma, luma+1+2*chroma,
                       luma-2-5*tone+4*chroma), axis=-1)
    rgb = pixels[:, :, :3] + (target-pixels[:, :, :3])*cool[:, :, None]
    if walkway is not None:
        rgb *= (1-darkening*walkway[:, :, None])
    result = Image.fromarray(np.clip(rgb.round(), 0, 255).astype('uint8'))
    result.putalpha(frame.getchannel('A'))
    return result


def walnut_paving(ground, layout, pavement):
    """Bake staggered walnut flagstones into the dry streets before lights and snow."""
    cells = {tuple(road['cell']): np.array(road['p']) for road in layout['roads']}
    origin = cells[0, 0]
    axes = np.column_stack((cells[1, 0] - origin, cells[0, 1] - origin))
    y, x = np.indices((ground.height, ground.width))
    u, v = (np.linalg.inv(axes) @ np.stack(((x-origin[0]).ravel(),
                                            (y-origin[1]).ravel()))).reshape(2, *y.shape)
    # Keep the plaza open and soften the join at the edge of each plot.
    px, py = np.rint(u).astype(int), np.rint(v).astype(int)
    # Pack signed grid coordinates into unique keys for vectorized membership.
    stride = int(py.max() - py.min() + 1)
    keys = [cx * stride + cy for cx, cy in cells if max(abs(cx), abs(cy)) > 2]
    streets = np.isin(px * stride + py, keys)
    mask = np.array(pavement) * streets
    edge = np.asarray(Image.fromarray(mask).filter(ImageFilter.GaussianBlur(2.6))) / 255
    alpha = (mask * (.28 + .72*edge)).astype('uint8')

    height, width = .34*.70, .64*.70
    across = (v + .007*np.sin(u*5 + v))/height
    row = np.floor(across)
    along = (u + .005*np.sin(v*8))/width + .5*(row % 2) + .12*np.sin(row*51)
    seam = np.minimum(abs(across - np.rint(across))*height, abs(along - np.rint(along))*width)
    shade = (np.asarray(ground.convert('RGB')).mean(axis=2) - 85)*.54
    shade += 5*np.sin(np.floor(along)*132 + row*173) - 23*np.clip(1-seam/.030, 0, 1)
    rgb = [86, 68, 55] + shade[:, :, None] * np.array([1, .81, .69])
    stone = Image.fromarray(np.clip(rgb, 0, 255).astype('uint8'))
    stone.putalpha(Image.fromarray(alpha))
    return Image.alpha_composite(ground.convert('RGBA'), stone)


def pack_garden_lights(lit, dry, layout, destination):
    """Replace only garden lights in the shared exposure atlases."""
    exposure = np.asarray(lit.convert('RGB'),dtype=float)
    delta = np.maximum(exposure - np.asarray(dry.convert('RGB')), 0)
    gain = np.clip((delta.max(axis=2)-6)/22, 0, 1)
    alpha = np.asarray(dry.getchannel('A'))*gain
    layer = Image.fromarray(np.dstack((delta,alpha)).round().astype('uint8'))
    size, columns = layout['tile'], layout['columns']
    for name in ('building-glow', 'shop-light'):
        path = destination / (name+'.webp')
        if not path.is_file():
            continue
        atlas = Image.open(path).convert('RGBA')
        for index, building in enumerate(layout['buildings']):
            if 'garden' in building['venue']:
                x, y = index%columns*size, index//columns*size
                atlas.paste(layer.crop((x,y,x+size,y+size)),(x,y))
        atlas.save(path,lossless=True)


def pack(source, destination):
    layout = json.loads((source / 'scene.json').read_text())
    destination.mkdir(parents=True, exist_ok=True)
    with Image.open(source / 'pavement.png') as pavement:
        alpha = pavement.convert('L').point(lambda value: round(value / 17) * 17)
    walkway = walking_surface(layout, alpha)
    with Image.open(source / 'woodland-floor.png') as floor:
        woodland = np.asarray(floor.convert('L'), dtype=np.float32)/255
    dry_frames = {}
    for name in ('ground', 'ground-snow', 'buildings', 'buildings-snow'):
        path = source / (name + '.png')
        denoised = source / (name + '-clean.png')
        if name.startswith('ground') and denoised.is_file():
            path = denoised
        with Image.open(path) as frame:
            r, g, b, a = frame.convert('RGBA').split()
            graded = Image.merge('RGBA', (r.point(lambda n: round(.83*n)),
                                          g.point(lambda n: round(.90*n)), b, a))
            ground_mask = walkway if name.startswith('ground') else None
            strength = .13 if name == 'ground-snow' else .18
            graded = charcoal_night(graded, ground_mask, strength)
            if name == 'buildings' and (source/'gardens-lit.png').is_file():
                r, g, b, a = Image.open(source/'gardens-lit.png').convert('RGBA').split()
                lit = Image.merge('RGBA', (r.point(lambda n: round(.83*n)),
                                           g.point(lambda n: round(.90*n)), b, a))
                pack_garden_lights(charcoal_night(lit), graded, layout, destination)
            base = name.removesuffix('-snow')
            if name == base:
                dry_frames[base] = graded
                surface = walnut_paving(graded, layout, alpha) if base == 'ground' else graded
                surface.save(destination / (name + '.webp'), quality=90, method=6)
            else:
                for depth, layer in snow_layers(dry_frames.pop(base), graded,
                                                woodland if base == 'ground' else None, walkway):
                    layer.save(destination / f'{base}-{depth}.webp', quality=92, method=6)
    receiver = Image.new('LA', alpha.size, (255, 0))
    receiver.putalpha(alpha)
    receiver.save(destination / 'pavement.png', optimize=True)
    # Add only the tree lights' contribution over any snow depth.
    x, y = layout['tree']
    _, top = layout['star']
    box = (round(x-119), round(top-25), round(x+119), round(y+55))
    def crop(name):
        cleaned = source / (name + '-clean.png')
        with Image.open(cleaned if cleaned.is_file() else source / (name + '.png')) as frame:
            return frame.convert('RGB').crop(box)
    reflected = ImageChops.subtract(crop('tree-lit'), crop('ground'))
    mask = Image.new('L', reflected.size)
    w, h = mask.size
    ImageDraw.Draw(mask).rectangle((12, 12, w-13, h-13), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(4))
    Image.composite(reflected, Image.new('RGB', reflected.size), mask).save(
        destination / 'tree-glow.webp', quality=93, method=6)
    layout['treeGlowOrigin'] = list(box[:2])
    (destination / 'scene.json').write_text(json.dumps(layout, separators=(',', ':')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    pack(args.source, Path(__file__).resolve().parents[2] / 'docs/village/town/layers')
