"""Prepare full-size web previews and a four-panel comparison after render.py."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'docs/village/town'
board=Image.new('RGB',(1800,1120),'#0D514B')
draw=ImageDraw.Draw(board)
font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',28,index=1)
for row,count in enumerate((300,400)):
    for column,(key,label) in enumerate([('mixed','혼합'),('market','노점 80%')]):
        name=f'{key}-{count}'
        with Image.open(OUT/(name+'.png')) as render:
            assert render.size==(2400,1350)
            b=render.getbbox()
            assert b[0]>0 and b[1]>0 and b[2]<2400 and b[3]<1350
            img=Image.new('RGB',render.size,'#0D514B')
            img.paste(render,mask=render.getchannel('A'))
            img.save(OUT/(name+'.webp'),quality=94,method=5)
        x,y=column*900,row*560
        draw.text((x+30,y+12),f'{count}명   /   {label}',font=font,fill='#FFEBD8')
        board.paste(img.resize((900,506),Image.Resampling.LANCZOS),(x,y+52))
draw.line((30,560,1770,560),fill='#43796D')
board.save(HERE/'comparison.jpg',quality=94)
