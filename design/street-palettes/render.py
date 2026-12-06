"""Render a proposal with blender -b -P render.py -- A (or B, C)."""
import math,runpy,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
root=HERE.parents[1]
out=Path('/tmp/xmas-streets')
out.mkdir(exist_ok=True)
key=sys.argv[-1]
name,night,red,wall,green,road,lot,gold,snow=json.loads((HERE/'palettes.json').read_text())[key]
p=runpy.run_path(str(root/'design/town-study/render.py'))
scene=p['scene'];cam=p['cam'];plan=p['plan'];color=p['color']
def setcol(mat,tone):
 bs=mat.node_tree.nodes['Principled BSDF'];pin=bs.inputs['Base Color']
 if pin.is_linked:pin=pin.links[0].from_node.inputs[1]
 pin.default_value=color(tone)
def tint(a,b,v):
 return ''.join(f'{round(int(a[i:i+2],16)*(1-v)+int(b[i:i+2],16)*v):02x}' for i in (0,2,4))
for typ,mesh in p['meshes'].items():
 garde='garden' in typ;house='house' in typ
 for mat in mesh.materials:
  role=mat.name.split('.')[0]
  tones={'roof':red if ('-1' in typ or 'bakery' in typ) else wall,'ground':lot,'wall':wall,'stone':tint(road,night,.24),'ink':night,'glass':gold if house else tint(green,night,.33),'trim':tint(wall,snow,.28)}
  if garde:tones.update(glass=green,wall=tint(lot,green,.42),trim=tint(wall,snow,.49),ink=red if 'berry' in typ else night,roof=tint(road,wall,.32))
  setcol(mat,tones[role])
setcol(p['meadow'],lot);setcol(p['road'],tint(road,lot,.55));setcol(p['plaza'],road);setcol(p['roof'],red)
mats=[]
def mat(title,col,emit=0):
 m=p['material'](title,col)
 if emit:
  bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Emission Color'].default_value=color(col);bs.inputs['Emission Strength'].default_value=emit
 mats.append(m);return len(mats)-1
pave=mat('주동선',road);grout=mat('줄눈',tint(road,lot,.45));edging=mat('부지 가장자리',tint(lot,wall,.46));dark=mat('등주',tint(green,night,.68));pine=mat('가로수',green);light=mat('전구',gold,1.9);ribbon=mat('리본',red)
coords=[];faces=[];slots=[]
def poly(pts,m):
 i=len(coords);coords.extend(pts);faces.append(tuple(range(i,i+len(pts))));slots.append(m)
def rect(x,y,w,d,h,m):
 poly([(x-w/2,y-d/2,h),(x+w/2,y-d/2,h),(x+w/2,y+d/2,h),(x-w/2,y+d/2,h)],m)
def rod(a,b,r,R,m,n=6):
 a,b=Vector(a),Vector(b);v=(b-a).normalized();u=v.orthogonal().normalized();w=v.cross(u)
 circle=[u*math.cos(i*math.tau/n)+w*math.sin(i*math.tau/n) for i in range(n)]
 lo=[a+r*c for c in circle];hi=[b+R*c for c in circle]
 for i in range(n):poly([lo[i],lo[(i+1)%n],hi[(i+1)%n],hi[i]],m)
 poly(hi,m)
def post(x,y,h):
 rod((x,y,0),(x,y,h),.021,.016,dark)
def bulb(x,y,z,r):
 rod((x,y,z-r*.7),(x,y,z+r*.7),r*.66,r,light)
def lamp(x,y):
 source=bpy.data.lights.new('등불','POINT')
 source.energy=5;source.shadow_soft_size=.15;source.color=(1,.66,.33)
 obj=bpy.data.objects.new('등불',source);scene.collection.objects.link(obj);obj.location=(x,y,.57)
 post(x,y,.65)
 rod((x,y,.59),(x,y,.62),.047,.073,dark,4)
 rod((x,y,.62),(x,y,.76),.070,.085,light,4)
 rod((x,y,.76),(x,y,.81),.099,.021,dark,4)
 if key=='A':
  for i in range(8):
   t=i*math.tau/8
   rod((x+.061*math.cos(t),y-.018,.49+.061*math.sin(t)),(x+.061*math.cos(t+math.tau/8),y-.018,.49+.061*math.sin(t+math.tau/8)),.024,.024,pine)
  rod((x,y-.032,.43),(x+.037,y-.032,.39),.022,.012,ribbon)
def tree(x,y):
 post(x,y,.45)
 if key=='B':
  for i in range(6):
   t=i*2.4
   a=(x,y,.31+.036*i);b=(x+.13*math.cos(t),y+.13*math.sin(t),.54+.033*i)
   rod(a,b,.016,.009,dark);bulb(*b,.019)
 else:
  for j,(z,r,h) in enumerate([(.16,.19,.34),(.32,.15,.31),(.48,.11,.23)]):
   rod((x,y,z),(x,y,z+h),r,.012,pine,7)
   if key=='C' or j==1:bulb(x+r*.54,y-r*.65,z+.06,.023)
roads=set(map(tuple,plan['roads']))
for X,Y in sorted(roads):
 x,y=X,-Y
 if abs(x)<3 and abs(y)<3:continue
 main=abs(x)==3 or abs(y)==3
 if main:rect(x,y,1,1,-.009,pave)
 # Long seams for slate, offset brick courses, or transverse plank joints.
 axis=abs(x)==3 if main else ((X,Y+1) in roads and (X,Y-1) in roads)
 def strip(a,b,w,d,m,z=-.006):
  if axis:rect(x+b,y+a,d,w,z,m)
  else:rect(x+a,y+b,w,d,z,m)
 if key=='A' and main:
  for j in range(3):
   strip(0,-.49+j/3,1,.012,grout)
   for i in (-.26,.24):strip(i+(j%2)*.17,-.333+j/3,.012,.31,grout)
 elif key=='B' and main:
  strip(0,-.39,1,.035,edging);strip(0,.39,1,.035,edging);strip(-.48,0,.012,.75,grout)
 elif key=='C' and main:
  for i in range(4):strip(-.48+i*.25,0,.017,.9,grout)
 # Keep the walkable center free. Only select non-intersection road edges.
 if (X,Y+1) not in roads and (X,Y-1) not in roads:axis=False
 elif (X+1,Y) not in roads and (X-1,Y) not in roads:axis=True
 else:continue
 t=Y if axis else X
 offset=.35 if (X+Y)%2 else -.35
 px=x+(offset if axis else 0);py=y+(0 if axis else offset)
 if main:
  if t%3==2:lamp(px,py)
  elif t%3==1:tree(px,py)
 elif (X*11+Y*7)%11==2:lamp(px,py)
# Selected gateway lights across the main approach, only in C.
if key=='C':
 for x,y in [(-3,-8),(-3,5),(5,3),(-5,-3),(3,-8)]:
  horizontal=abs(x)==3
  def cable(t):
   a=(t-.5)*.86
   return (x+(a if horizontal else 0),y+(0 if horizontal else a),.88-.13*math.sin(math.pi*t))
  for t in [0,1]:
   px,py,h=cable(t);post(px,py,h)
  for i in range(10):
   rod(cable(i/10),cable((i+1)/10),.009,.009,dark)
   if i%2:bulb(*cable(i/10),.025)
# Only lots that can actually receive an admission get an edge treatment.
inside=mat('빈칸 안쪽',tint(lot,wall,.08))
for s in plan['admissions']['mixed'][300:]:
 x,y=s['col'],-s['row']
 if key=='A':
  rect(x,y,.89,.89,-.025,inside)
  for a in [-.33,.33]:
   for b in [-.33,.33]:
    rect(x+a,y+b,.15,.033,-.022,edging)
    rect(x+a+math.copysign(.06,a),y+b-math.copysign(.05,b),.033,.13,-.021,edging)
 elif key=='B':
  rect(x,y,.79,.73,-.024,edging)
  rect(x,y,.74,.68,-.020,inside)
 else:
  for a,b in [(-.32,.25),(-.22,.29),(.23,-.31)]:
   for i in (-1,1):rod((x+a,y+b,-.022),(x+a+.025*i,y+b+.015,.044),.01,.002,edging,4)
mesh=bpy.data.meshes.new('streets');mesh.from_pydata(coords,[],faces)
for m in mats:mesh.materials.append(m)
for f,i in zip(mesh.polygons,slots):f.material_index=i
scene.collection.objects.link(bpy.data.objects.new('streets',mesh))
for i,s in enumerate(plan['admissions']['mixed'][:300]):
 obj=bpy.data.objects.new(str(i),p['meshes'][s['venue']]);scene.collection.objects.link(obj);obj.location=(s['col'],-s['row'],0);obj.rotation_euler.z=s['quarterTurn']*math.pi/2
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.40
p['sun'].data.energy=1.35
scene.cycles.samples=5
def render(label,w,h):
 scene.render.resolution_x=w;scene.render.resolution_y=h
 scene.render.filepath=str(out/f'{key}-{label}.png');bpy.ops.render.render(write_still=True)
render('town',1400,788)
scene.cycles.samples=12
cam.location=Vector((3.68,-7.28,.22))+p['direction']*22;cam.data.ortho_scale=4.35
render('street',950,620)

# One future lot, its neighboring pavement and near-edge furnishings.
cam.location=Vector((2.28,-17.20,.08))+p['direction']*22
cam.data.ortho_scale=2.28
render('edge',690,480)
