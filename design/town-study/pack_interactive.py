"""After interactive_layers.py renders, run this script with TOWN_RENDER_DIR as its argument."""
import argparse
import json
from pathlib import Path

from PIL import Image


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
    (destination / 'scene.json').write_text(json.dumps(layout, separators=(',', ':')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    pack(args.source, Path(__file__).resolve().parents[2] / 'docs/village/town/layers')
