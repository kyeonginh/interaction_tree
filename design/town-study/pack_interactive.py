"""After interactive_layers.py renders, run this script with TOWN_RENDER_DIR as its argument."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter


def pack(source, destination):
    layout = json.loads((source / 'scene.json').read_text())
    destination.mkdir(parents=True, exist_ok=True)
    for name in ('ground', 'ground-snow', 'buildings', 'buildings-snow'):
        path = source / (name + '.png')
        denoised = source / (name + '-clean.png')
        if name.startswith('ground') and denoised.is_file():
            path = denoised
        with Image.open(path) as frame:
            r, g, b, a = frame.convert('RGBA').split()
            graded = Image.merge('RGBA', (r.point(lambda n: round(.83*n)),
                                          g.point(lambda n: round(.90*n)), b, a))
            graded.save(destination / (name + '.webp'), quality=90, method=6)
    with Image.open(source / 'pavement.png') as pavement:
        alpha = pavement.convert('L').point(lambda value: round(value / 17) * 17)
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
