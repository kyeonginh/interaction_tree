from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
d=Path('/tmp/xmas-streets');out=Path(__file__).resolve().parent
presets=json.loads((out/'palettes.json').read_text())
paper='#F2EEE6';ink='#282824'
def txt(draw,xy,text,size=22,bold=False,fill=ink):
 f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size,index=1)
 draw.text(xy,text,font=f,fill=fill)
def pic(key,label,night):
 im=Image.open(d/f'{key}-{label}.png').convert('RGBA')
 bg=Image.new('RGB',im.size,'#'+night);bg.paste(im,mask=im.getchannel('A'));return bg
wide=Image.new('RGB',(1740,1308),paper);D=ImageDraw.Draw(wide)
notes={'A':('리스 가로등과 작은 전나무','흙바닥 · 모서리 벽돌 네 쌍'), 'B':('샴페인색 가지 조명과 등주','큰 판석 한 장 · 얇은 테두리'), 'C':('전나무와 처진 전구줄','겨울 흙 · 가장자리의 마른 풀')}
for i,(k,(title,night,*cols)) in enumerate(presets.items()):
 x=20+i*577
 txt(D,(x,12),k+'   '+title,29,True)
 palettes=[night]+cols
 for j,(role,h) in enumerate(zip(['밤','지붕','벽','나무','큰길','빈칸','등불','눈'],palettes)):
  xx=x+j*68
  D.rectangle((xx,73,xx+62,117),fill='#'+h)
  txt(D,(xx,124),role,18)
 full=pic(k,'town',night)
 street=pic(k,'street',night)
 empty=pic(k,'edge',night)
 wide.paste(full.resize((548,308),Image.Resampling.LANCZOS),(x,169))
 txt(D,(x,492),notes[k][0],22,True)
 wide.paste(street.resize((548,358),Image.Resampling.LANCZOS),(x,536))
 txt(D,(x,912),notes[k][1],22,True)
 wide.paste(empty.resize((548,381),Image.Resampling.LANCZOS).crop((0,10,548,342)),(x,956))
 # Full resolution sheets show the paving, street furniture and original color codes.
 sheet=Image.new('RGB',(1440,1570),paper);sd=ImageDraw.Draw(sheet)
 txt(sd,(36,18),k+'   '+title,35,True)
 for j,(role,h) in enumerate(zip(['밤','지붕','벽','나무','큰길','빈칸','등불','눈'],palettes)):
  xx=36+j*173
  sd.rectangle((xx,94,xx+152,132),fill='#'+h);txt(sd,(xx,139),role+'  #'+h,17)
 sheet.paste(full.resize((1368,770),Image.Resampling.LANCZOS),(36,191))
 txt(sd,(36,980),notes[k][0],25,True);txt(sd,(743,980),notes[k][1],25,True)
 sheet.paste(street.resize((678,442),Image.Resampling.LANCZOS),(36,1033))
 sheet.paste(empty.resize((661,460),Image.Resampling.LANCZOS),(743,1033))
 sheet.save(out/f'{k}.jpg',quality=94)
wide.save(out/'comparison.jpg',quality=94)
