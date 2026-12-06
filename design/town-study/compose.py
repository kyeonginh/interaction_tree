"""Encode both town views at each depth and prepare the snow comparison."""
import os
import re
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'docs/village/town'
FRAMES = Path(os.environ.get('TOWN_RENDER_DIR','/tmp/winter-town-snow'))
palette = dict(re.findall(r'--([\w-]+): (#[A-Fa-f0-9]{6});',(OUT/'palette.css').read_text()))
font_path = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
font = ImageFont.truetype(font_path,28,index=1)
small = ImageFont.truetype(font_path,16,index=1)
snow_board = Image.new('RGB',(1800,1200),palette['night'])
snow_draw = ImageDraw.Draw(snow_board)
for i,(key,label) in enumerate([('night','코랄빛 밤'),('foliage','식재'),('peach','피치'),('red','레드'),('light','불빛'),('snow','눈'),('road','큰길'),('lot','빈칸')]):
    x = 20+i*224
    snow_draw.rectangle((x,22,x+42,62),fill=palette[key],outline='#7AA59A')
    snow_draw.text((x+56,26),label+'   '+palette[key],font=small,fill=palette['snow'])
for count in (300,400):
    festival = os.environ.get('TOWN_NIGHT_STUDY') == 'festival'
    prefix = 'festival' if festival else 'evening'
    if festival:
        shutil.copyfile(FRAMES/f'anchors-{count}.json', OUT/f'anchors-{count}.json')
    for idx,depth in enumerate((0,8,40,120)):
        suffix = f'-snow{depth}' if depth else ''
        name = f'mixed-{count}{suffix}'
        with Image.open(FRAMES/f'{prefix}-{count}-{depth}.png') as render:
            if render.size != (2400,1350):
                raise ValueError(f'Unexpected size: {render.size} for {name}')
            if 'A' in render.getbands() and render.getchannel('A').getextrema() != (255,255):
                raise ValueError(f'Uncovered landscape in {name}')
            img=render.convert('RGB')
            img.save(OUT/(name+'.webp'),quality=92,method=5)
        if count==400:
            x,y=idx%2*900,80+idx//2*560
            snow_draw.text((x+30,y+12),f'구매 {depth}건',font=font,fill=palette['snow'])
            snow_board.paste(img.resize((900,506),Image.Resampling.LANCZOS),(x,y+52))
snow_board.save(HERE/'snow-progression.jpg',quality=94)
