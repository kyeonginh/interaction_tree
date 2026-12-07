"""Bake snow receivers for the fixed overhead camera from its road and tree geometry."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def bake(folder):
    layout = json.loads((folder / 'scene.json').read_text())
    pavement = np.asarray(Image.open(folder / 'pavement.png').convert('RGBA'))[:, :, 3] / 255
    height, width = pavement.shape
    basis = {tuple(r['cell']): np.array(r['p']) for r in layout['roads']}
    origin = basis[0, 0]
    inverse = np.linalg.inv(np.column_stack((basis[1, 0]-origin, basis[0, 1]-origin)))
    rows, cols = np.indices((height, width))
    x, z = (inverse @ np.stack(((cols-origin[0]).ravel(), (rows-origin[1]).ravel()))).reshape(2, height, width)
    distance = np.full_like(x, 1.)
    for a, b in np.asarray(layout['endingRoads']):
        # Restrict each distance calculation to its own projected street.
        left, top = np.maximum(0, np.floor(np.minimum(a, b)-28).astype(int))
        right, bottom = np.ceil(np.maximum(a, b)+28).astype(int)
        region = np.s_[top:bottom, left:right]
        start, delta = inverse @ (a-origin), inverse @ (b-a)
        dx, dz = x[region]-start[0], z[region]-start[1]
        t = np.clip((dx*delta[0]+dz*delta[1]) / (delta @ delta), 0, 1)
        distance[region] = np.minimum(distance[region], np.hypot(dx-t*delta[0], dz-t*delta[1]))
    drift = .5 + .25*np.sin(4*x+1.2*z) + .25*np.sin(5*z-1.8*x)
    bank = np.clip(1-abs(distance-.39)/(.085+.15*drift), 0, 1)
    level = 106+36*drift+14*bank
    alpha = pavement * bank * (.48+.47*drift)
    Image.fromarray(np.dstack((level+5, level+3, level, 255*alpha)).astype('uint8')).save(folder/'roadside-snow.webp', lossless=True)

    crown = Image.open(folder/'tree-occlusion.webp').convert('RGBA')
    r, g, b, a = np.asarray(crown, dtype=float).transpose(2, 0, 1)
    blurred = np.asarray(crown.getchannel('G').filter(ImageFilter.GaussianBlur(3)), dtype=float)
    # Light-facing needle facets hold powder. Preserve the bare recesses and baubles.
    needles = np.clip((g-r-1)/5, 0, 1)*np.clip((g-b)/3, 0, 1)
    cover = needles*np.clip((g-13+(g-blurred)*.9)/20, 0, 1)
    level = np.clip(72+1.5*g, 0, 157)
    Image.fromarray(np.dstack((level+6, level+4, level, a*cover)).astype('uint8')).save(folder/'tree-snow.webp',lossless=True)


if __name__ == '__main__':
    bake(Path(__file__).resolve().parents[2] / 'docs/village/town/layers')
