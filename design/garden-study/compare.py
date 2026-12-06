"""Build both comparisons from transparent PNG renders at the same scale."""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument('original_town', type=Path, help='400-person snowless frame before the garden revision')
parser.add_argument('tile_dir', type=Path)
args = parser.parse_args()
out = Path(__file__).resolve().parent
night = '#471923'
cream = '#FDFCF1'
fontfile = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def label(draw, xy, value, size=24, anchor='la'):
    draw.text(xy,value,font=ImageFont.truetype(fontfile,size,index=1),fill=cream,anchor=anchor)

def place(canvas, image, xy, size):
    small=image.resize(size,Image.Resampling.LANCZOS)
    canvas.paste(small,xy,small.getchannel('A'))

frame=Image.open(args.original_town).convert('RGBA')
board=Image.new('RGB',(1800,590))
d=ImageDraw.Draw(board)
for index,(name,bg) in enumerate([('청록 밤','#0D514B'),('버건디 밤',night)]):
    x=index*900
    d.rectangle((x,0,x+899,589),fill=bg)
    label(d,(x+32,23),name+'   '+bg)
    place(board,frame,(x,65),(900,506))
board.save(out/'night-comparison.jpg',quality=94)

board=Image.new('RGB',(1480,800),night)
d=ImageDraw.Draw(board)
keys=['empty','pine-garden','berry-garden','birch-garden','stone-garden']
names=['빈 칸','소나무 정원','겨울 열매 정원','자작나무 정원','돌담 정원']
centers=[202+273*i for i in range(5)]
for x,name in zip(centers,names):
    label(d,(x,18),name,24,'ma')
# Orthographic ground width is sqrt(2) world units, with frame width 1.75 units.
mini_w=round(40*1.75/math.sqrt(2))
for form,y in [(1,65),(2,420)]:
    label(d,(17,y+96),f'{form}안',21)
    label(d,(17,y+260),'40px',17)
    for x,key in zip(centers,keys):
        file=key if key=='empty' else f'{key}-{form}'
        im=Image.open(args.tile_dir/(file+'.png')).convert('RGBA')
        place(board,im,(x-131,y),(262,218))
        place(board,im,(x-mini_w//2,y+249),(mini_w,round(mini_w*5/6)))
d.line((18,385,1462,385),fill='#75424A')
board.save(out/'garden-comparison.png',optimize=True)
