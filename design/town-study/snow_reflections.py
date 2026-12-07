"""Bake warm bounce onto snow near the windows of each village sprite."""
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter


def bake(layers):
    with Image.open(layers / 'building-glow.webp') as lamps:
        light = ImageChops.multiply(lamps.convert('L'), lamps.getchannel('A'))
    # The eaves are a few pixels above the windows in the fixed camera.
    # The atlas gutters are wider than this shift and blur combined.
    under_eaves = Image.new('L', light.size)
    under_eaves.paste(light, (0, -5))
    spill = under_eaves.filter(ImageFilter.GaussianBlur(3))
    spill = spill.point(lambda n: min(210, 3*n))
    with Image.open(layers / 'buildings-deep.webp') as snow:
        receiver = ImageChops.multiply(spill, snow.getchannel('A'))
    reflection = Image.new('RGBA', receiver.size, (255, 207, 146, 0))
    reflection.putalpha(receiver)
    reflection.save(layers / 'snow-window-glow.webp', lossless=True)


if __name__ == '__main__':
    bake(Path(__file__).resolve().parents[2] / 'docs/village/town/layers')
