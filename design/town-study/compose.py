"""Encode the four town views at each depth and prepare the design comparisons."""
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'docs/village/town'
FRAMES = Path(os.environ.get('TOWN_RENDER_DIR','/tmp/winter-town-snow'))
palette = dict(re.findall(r'--(\w+): (#[A-Fa-f0-9]{6});',(OUT/'palette.css').read_text()))
font_path = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
font = ImageFont.truetype(font_path,28,index=1)
small = ImageFont.truetype(font_path,16,index=1)
board = Image.new('RGB',(1800,1120),palette['night'])
draw = ImageDraw.Draw(board)
snow_board = Image.new('RGB',(1800,1200),palette['night'])
snow_draw = ImageDraw.Draw(snow_board)
for i,(key,label) in enumerate([('night','석류빛 밤'),('foliage','식재'),('peach','피치'),('red','레드'),('light','불빛'),('snow','눈'),('road','큰길'),('lot','빈칸')]):
    x = 20+i*224
    snow_draw.rectangle((x,22,x+42,62),fill=palette[key],outline='#7AA59A')
    snow_draw.text((x+56,26),label+'   '+palette[key],font=small,fill=palette['snow'])
for row,count in enumerate((300,400)):
    for column,(key,label) in enumerate([('mixed','혼합'),('market','노점 80%')]):
        for idx,depth in enumerate((0,8,40,120)):
            suffix = f'-snow{depth}' if depth else ''
            name = f'{key}-{count}{suffix}'
            with Image.open(FRAMES/(name+'.png')) as render:
                assert render.size==(2400,1350)
                b=render.getbbox()
                assert b[0]>0 and b[1]>0 and b[2]<2400 and b[3]<1350
                img=Image.new('RGB',render.size,palette['night'])
                img.paste(render,mask=render.getchannel('A'))
                img.save(OUT/(name+'.webp'),quality=91,method=4)
            if depth==0:
                x,y=column*900,row*560
                draw.text((x+30,y+12),f'{count}명   /   {label}',font=font,fill=palette['snow'])
                board.paste(img.resize((900,506),Image.Resampling.LANCZOS),(x,y+52))
            if key=='mixed' and count==400:
                x,y=idx%2*900,80+idx//2*560
                snow_draw.text((x+30,y+12),f'구매 {depth}건',font=font,fill=palette['snow'])
                snow_board.paste(img.resize((900,506),Image.Resampling.LANCZOS),(x,y+52))
draw.line((30,560,1770,560),fill='#43796D')
board.save(HERE/'comparison.jpg',quality=94)
snow_board.save(HERE/'snow-progression.jpg',quality=94)
