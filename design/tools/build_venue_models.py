"""Build with blender -b -P design/tools/build_venue_models.py (Blender 4.3+)."""
import json
import sys
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ASSETS = Path(__file__).resolve().parents[2] / 'docs/village/assets/venues'
OUT = ASSETS / 'models'
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'town-study'))
from garden_lights import garden_ornament

manifest = json.loads((ASSETS / 'manifest.json').read_text())
base = manifest['colorways'][0]
PALETTE = dict(ground='AF7766', wall=base['wall'], roof=base['roof'], trim='F1C593',
               stone='836256', glass='59635B', ink='3F3436', food='DB9B55',
               planter=base['planter'], ribbon=base['ribbon'], grass='507968', path='CAA990',
               brass='9C714A', leaves='33685A', berryglass='D45B58', petals='D42732',
               goldglass='E0B771', ivoryglass='E5D5B5', candle='D4AB88', jadeglass='2A9D87', roseglass='D75586',
               chili_sauce='E43616', rice_cake='FFC68D',
               book_cover='843D39', book_paper='E5CAA0', book_fold='714C36', bookmark='B7423A',
               velvet='BB3958', enamel='38897E', mulberry='895078', honey='E3A64C', snowball='ECE3D2', felt='302B2C', scarf='C73239', carrot='E5883E', wood_seat='A97855', gift_band='E9C788', parcel_red='C44448', parcel_pine='487362',
               tray='544039', batter='EAB164', sear='94522F', skewer='D8AB75',
               broth='93613A', sauce='CB492D', tteok='FFE0A0')
vertices, faces, slots = [], [], []
materials = {}


def surface(points, polygons, material):
    offset = len(vertices)
    vertices.extend(((x-50)/100, (50-y)/100, z/100) for x, y, z in points)
    for polygon in polygons:
        faces.append(tuple(offset+i for i in polygon))
        slots.append(list(PALETTE).index(material))


def loft(first, second, material):
    n = len(first)
    faces = [list(range(n)), list(range(n, n*2))]
    faces.extend((i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n))
    surface(first+second, faces, material)


def slab(outline, z, h, material):
    loft([(x,y,z) for x,y in outline], [(x,y,z+h) for x,y in outline], material)


def box(x,y,w,d,z,h,material='wall'):
    slab([(x,y),(x+w,y),(x+w,y+d),(x,y+d)],z,h,material)


def profile(points, y, depth, material='roof'):
    """Extrude an x/height silhouette from the rear towards the street."""
    loft([(x,y,z) for x,z in points], [(x,y+depth,z) for x,z in points], material)


def along_x(points, x, width, material='roof'):
    loft([(x,y,z) for y,z in points], [(x+width,y,z) for y,z in points], material)


def rod(a,b,r,material='stone',sides=8,top_radius=None):
    axis=(Vector(b)-Vector(a)).normalized()
    tangent=axis.orthogonal().normalized()
    bitangent=axis.cross(tangent)
    ring=[tangent*math.cos(math.tau*i/sides)+bitangent*math.sin(math.tau*i/sides) for i in range(sides)]
    loft([Vector(a)+r*v for v in ring], [Vector(b)+(r if top_radius is None else top_radius)*v for v in ring],material)


def oval(x,y,z,rx,ry,rz,material):
    # Two truncated tips avoid coincident vertices at the poles.
    rings=[]
    for angle in [-89,-50,0,50,89]:
        lat=math.radians(angle)
        rings.append([(x+rx*math.cos(lat)*math.cos(i*math.tau/12),
                       y+ry*math.cos(lat)*math.sin(i*math.tau/12),z+rz*math.sin(lat)) for i in range(12)])
    polygons=[list(range(12)),list(range(48,60))]
    for j in range(4):
        for i in range(12):
            a=j*12+i; b=j*12+(i+1)%12
            polygons.append((a,b,b+12,a+12))
    surface(sum(rings,[]),polygons,material)


def gable(x,y,w,d,z,rise):
    profile([(x,z),(x+w,z),(x+w/2,z+rise)],y,d)


def building(x,y,w,d,h):
    box(x,y,w,d,0,h)
    box(x+w*.10,y+d,w*.16,1.0,0,h*.7,'ink')
    box(x+w*.40,y+d,w*.49,1.1,h*.22,h*.48,'glass')
    # Narrow windows on both flanks and a rear service window remain on their walls when rotated.
    for side in [x-0.8,x+w]:
        box(side,y+d*.30,.8,d*.25,h*.34,h*.35,'glass')
    box(x+w*.15,y-.8,w*.24,.8,h*.38,h*.29,'glass')


def arch(x,y,w,d,height,rise,axis='x'):
    curve=[(x+w*i/16,height+rise*math.sin(math.pi*i/16)) for i in range(17)]
    outline=curve+[(x+w,height-2),(x,height-2)]
    if axis=='x':
        profile(outline,y,d)
    else:
        along_x(outline,y,d)


def stalls(kind,form):
    box(7,10,86,75,0,23)
    box(6,9,88,77,23,3,'trim')
    for x in (10,87):
        box(x,14,3,3,26,38,'stone')
    if kind=='hotteok' and form==1:
        rod((52,31,26),(52,31,77),1.6)
        rim=[(52+39*math.cos(i*math.tau/8),31+25*math.sin(i*math.tau/8),65) for i in range(8)]
        surface(rim+[(52,31,81)], [list(range(8))]+[(i,(i+1)%8,8) for i in range(8)],'roof')
    elif (kind,form) in [('bungeoppang',2),('eomuk',1)]:
        along_x([(8,62),(43,62),(24,79)],5,90)
        if form==2: box(8,9,84,9,26,36)
    elif (kind,form)==('tteokbokki',2):
        arch(5,8,90,40,62,12)
    elif (kind,form)==('tteokbokki',1):
        box(5,8,90,33,62,5,'roof')
        for x in (6,36,66):box(x,39,27,2,53,9,'wall')
    else:
        along_x([(8,68),(8,71),(50,61),(50,58)],5,90)
        if kind=='eomuk':
            for x in (6,29,52,75):box(x,48,19,2,50,9,'wall')
        if kind=='hotteok':box(9,10,80,8,26,40)
    if kind=='bungeoppang':
        box(14,48,38,26,26,3,'ink'); box(14,47,38,3,29,17,'ink')
        for x,y in [(32,61),(66,54),(74,70)]:
            oval(x,y,30,8,4,2,'food')
            slab([(x+6,y),(x+13,y-4),(x+13,y+4)],28,3,'food')
    elif kind=='eomuk':
        box(14,49,70,30,26,5,'stone');box(16,51,66,26,31,1,'glass')
        for i in range(5):
            x=23+i*12
            rod((x,63,31),(x+2,60,54),.9,'trim')
            for j in range(3):oval(x+j%2*2,63-j,33+4*j,4,3,3,'food')
    elif kind=='tteokbokki':
        box(11,44,77,38,26,4,'stone')
        box(13,46,73,34,30,1,'chili_sauce')
        for x,y,dx,dy in [(20,56,12,2),(40,57,11,-6),(64,52,11,3),
                          (40,69,11,4),(58,65,12,-2),(68,75,10,-4)]:
            rod((x,y,32),(x+dx,y+dy,32.6),2.3,'rice_cake')
        oval(25,70,32,5,4,1.7,'stone');rod((27,68,33),(32,52,42),1)
    else:
        rod((50,61,26),(50,61,29),23,'ink',24)
        for x,y in [(37,58),(49,49),(49,72),(62,61)]:
            oval(x,y,30,7,6,2,'food')
        rod((62,61,31),(62,61,33),5,'trim');rod((62,61,33),(62,61,39),1.3)


def counter_display(kind):
    """One raised serving tray at the street side of the awning."""
    box(10, 49, 80, 35, 27, 8, 'tray')
    if kind == 'tteokbokki':
        box(12, 50, 76, 32, 35, 2.5, 'sauce')
        for x, y, tilt in [(20, 58, 5), (49, 58, -4), (29, 73, -4), (63, 73, -5)]:
            rod((x, y, 40), (x+17, y+tilt, 40), 3.8, 'tteok', 10)
    elif kind == 'bungeoppang':
        # A large, street-facing fish. Raise the far edge of its griddle so the
        # forked tail and stamped eye remain visible from the overhead camera.
        start = len(vertices)
        oval(45, 67, 42, 22, 10, 5.5, 'batter')
        slab([(59,67),(77,55),(73,66),(80,76)], 41, 3, 'batter')
        oval(32, 65, 46.1, 2.1, 1.9, .9, 'sear')
        for x in (44, 51):
            rod((x-3,62,46.3),(x+2,71,46.5),1.2,'sear')
        for i in range(start, len(vertices)):
            x, y, z = vertices[i]
            vertices[i] = x, y, z + .55*(y+.22)
    elif kind == 'eomuk':
        box(12, 51, 76, 31, 35, 1, 'broth')
        for x, y in [(24, 62), (48, 67), (72, 64)]:
            rod((x, y, 36), (x+5, y-5, 71), 1.8, 'skewer')
            for k in range(3):
                oval(x+2+(k%2)*3, y-1, 40+k*6, 8.4-k*.5, 4.8, 4, 'batter')
    else:
        for x, y in [(31, 62), (65, 68)]:
            oval(x, y, 38, 15, 12, 4.6, 'batter')
            oval(x-1, y, 41.9, 9, 6.8, 1.1, 'sear')
            oval(x+3, y-2, 42.8, 3, 1.7, .5, 'batter')


def rooftop_book(form):
    """An open hardback on a low saddle, with a visible cover on both sides."""
    base = 80 if form == 1 else 73
    box(36, 29, 28, 22, base-22, 23, 'book_fold')
    for x0, x1, z0, z1, y0, y1 in [
        (13, 50, 6, 0, 49, 38), (50, 87, 0, 6, 38, 49)
    ]:
        # The page block tips upward so it is legible from the wall camera.
        def leaf(inset, gap, offset, thickness, material):
            xa, xb = x0+inset, x1-inset
            za, zb = base+z0+gap, base+z1+gap
            front = [(xa,y0+offset,za),(xb,y1+offset,zb),
                     (xb,y1-13+offset,zb+38-2*gap),(xa,y0-13+offset,za+38-2*gap)]
            loft(front, [(x,y+thickness,z) for x,y,z in front], material)
        leaf(0, 0, -4, 3, 'book_cover')
        leaf(1.8, 2, 0, 4.5, 'book_paper')
        # Two short printed lines follow the slope of each open page.
        def page_point(t, height):
            return (x0+(x1-x0)*t, y0+(y1-y0)*t + 5 - 13*height/38,
                    base+z0+(z1-z0)*t+height)
        for h, end in [(25,.78),(17,.62)]:
            rod(page_point(.22,h), page_point(end,h), 1.05, 'book_fold')
    rod((50,40,base+1),(50,27,base+37),1.6,'book_fold')
    surface([(61,44,base+3),(67,46,base+4),(67,47,base-5),(64,46,base-2),
             (61,45,base-5)], [(0,1,2,3,4)], 'bookmark')


def bakery(form):
    building(9,10,82,63,41)
    if form==1:
        arch(8,7,68,86,42,10,'y')
        box(12,74,63,2,6,32,'ink')
        for x,h in [(21,27),(39,30),(56,25)]:
            rod((x,78,9),(x+4,78,h),4,'trim')
            oval(x+4,78,h,4,4,4,'trim')
            for dz in [5,11]:
                rod((x+1,81.8,h-dz),(x+5,81.8,h-dz+2),.8,'stone')
        box(12,74,63,10,5,4,'roof')
    else:
        gable(6,7,88,69,41,26);box(66,20,11,12,47,25,'stone');box(64,18,15,16,72,3,'roof')
        for x,r,y,mat in [(29,17,74,'trim'),(29,12,77,'ink')]:
            outline=[(x-r,3),(x+r,3)]+[(x+r*math.cos(i*math.pi/16),15+r*math.sin(i*math.pi/16)) for i in range(17)]
            profile(outline,y,3,mat)
        box(49,74,36,3,7,23,'ink');box(48,74,39,9,6,4,'roof')
        for x in (57,75):
            oval(x,79,14,8,4,6,'trim')
            rod((x-3,82,17),(x+2,82,14),.8,'stone')


def shops(kind,form):
    if kind=='bakery':
        bakery(form)
    elif kind=='bookstore':
        if form==1:
            building(18,9,62,70,63)
            along_x([(6,63),(82,63),(6,83)],15,68)
        else:
            building(8,9,43,54,68);box(6,7,47,58,68,3,'roof')
            building(47,19,38,60,47);box(45,17,42,64,47,3,'roof')
    elif kind=='record-shop':
        if form==1:
            outline=[(6,10),(92,10),(92,58),(73,78),(6,78)]
            slab(outline,0,8,'wall');slab(outline,8,21,'glass');slab(outline,29,8,'roof')
            box(12,78,15,1,0,25,'ink')
        else:
            building(8,10,84,66,31);box(6,8,88,70,31,5,'roof')
            for x in [12,49]:profile([(x,36),(x+31,36),(x+31,51)],10,16)
        z=37
        box(13,26,73,44,z,4,'stone')
        rod((39,49,41),(39,49,44),19,'ink',32);rod((39,49,44),(39,49,45),5,'trim',16)
        rod((75,34,41),(75,34,46),3);rod((75,34,46),(69,54,46),1.4,'ink')
        rod((69,54,46),(57,58,45),1.4,'ink')
    elif kind=='florist':
        building(9,13,82,65,29)
        if form==1:
            for x in [8,50]:gable(x,11,42,68,29,19)
        else:
            rim=[(7,10,29),(94,10,29),(94,80,29),(7,80,29)]
            surface(rim+[(50,44,61)],[(0,1,2,3)]+[(i,(i+1)%4,4) for i in range(4)],'roof')
        for x in (10,32,55,78):box(x,78,2,1.8,3,26,'trim')
        for x in (20,41,64):
            box(x,83,10,8,0,7,'stone')
            for dx,h in [(1,14),(5,18),(9,13)]:
                rod((x+5,87,7),(x+dx,87,h),.7);oval(x+dx,87,h,2.7,2.7,2.8,'trim')


def houses(kind,form):
    if kind=='courtyard-house':
        building(8,10,83,30,31);box(6,8,87,34,31,3,'roof')
        for x in ([8] if form==1 else [8,65]):
            building(x,40,26,37,26)
            if form==1:box(x-1,39,28,39,26,3,'roof')
            else:gable(x-1,39,28,39,26,8)
        for x in [9,66]:box(x,88,24,4,0,7,'stone')
    elif kind=='attic-house':
        building(10,13,80,64,36)
        if form==1:gable(7,10,86,70,36,29)
        else:profile([(7,36),(19,56),(50,68),(81,56),(93,36)],10,70)
        for x in ([55] if form==1 else [24,56]):
            box(x,44,15,33,37,15)
            gable(x-1,43,17,35,52,7);box(x+3,77,9,1,40,9,'glass')
    elif kind=='row-house':
        for i in range(3):
            x=6+i*29; y=14+(i*6 if form==2 else 0)
            h=34+(8-i*4 if form==2 else 0)
            building(x,y,28,54,h)
            if form==1:gable(x-0.5,y-2,29,57,h,12)
            else:box(x-0.5,y-1,29,56,h,3,'roof')
    else:
        building(10,13,78,64,33);box(8,11,82,68,33,3,'roof')
        width=77 if form==1 else 54
        box(10,13,width,56,36,24)
        for x in (16,42):box(x,69,16,1,41,13,'glass')
        if form==1:box(8,11,81,60,60,4,'roof')
        else:gable(8,11,58,60,60,13)
        for x in (16,34,52,70,84):rod((x,78,36),(x,78,43),.8)
        rod((16,78,43),(84,78,43),1)


def planting(x,y,rx,ry,z,h):
    """Low faceted foliage with a broad crown and a narrower base."""
    ring=[(-.80,-.70),(-.30,-1),(.68,-.92),(1,-.35),(.91,.55),(.38,1),(-.55,.87),(-1,.32)]
    foot=[(x+rx*a*.76,y+ry*b*.76,z) for a,b in ring]
    rim=[(x+rx*a,y+ry*b,z+h*.76) for a,b in ring]
    crown=[(x+rx*a*.64,y+ry*b*.64,z+h) for a,b in ring]
    n=len(ring)
    faces=[list(range(n)),list(range(2*n,3*n))]
    for start in (0,n):
        for i in range(n):
            j=(i+1)%n
            faces.append((start+i,start+j,start+n+j,start+n+i))
    surface(foot+rim+crown,faces,'leaves')


def pine(x,y,h,r):
    rod((x,y,1),(x+2,y-1,h*.89),3,'stone',8,1.4)
    for dx,dy,z,width in [(-.16,.10,.33,1),(.16,-.06,.56,.78),(.04,-.10,.76,.55)]:
        planting(x+dx*r,y+dy*r,width*r,width*r*.87,z*h,(1-z)*h*.59)


def garden_bench(x, y, width):
    for offset in (3, width-7):
        box(x+offset,y+1,4,11,2,10,'brass')
    box(x,y,width,14,12,3,'wood_seat')
    box(x,y,width,3,15,12,'wood_seat')


def wrapped_parcel(x, y, side, wrap, z=2):
    height = side*.78
    box(x,y,side,side,z,height,wrap)
    box(x+side*.4,y-.4,side*.2,side+.8,z,height+1,'gift_band')
    box(x-.4,y+side*.4,side+.8,side*.2,z,height+1.2,'gift_band')


def gift_tower():
    wrapped_parcel(13, 24, 52, 'parcel_red')
    wrapped_parcel(60, 52, 30, 'mulberry')
    top_z = 2 + 52*.78 + 1.2
    wrapped_parcel(19, 31, 39, 'enamel', top_z)
    bow_z = top_z + 39*.78 + 1.2
    for sign in (-1, 1):
        loop = [(39, 50, bow_z), (39+sign*12, 48, bow_z+15),
                (39+sign*21, 51, bow_z+12), (39+sign*16, 54, bow_z+5),
                (39, 50, bow_z)]
        for a, b in zip(loop, loop[1:]):
            rod(a, b, 3, 'goldglass')
    oval(39, 50, bow_z+2, 5, 5, 4, 'honey')


def candy_cane(x, y, height, sign):
    radius = 11
    bend = height-radius
    points = [(x,y,z) for z in range(4,bend,10)]
    for i in range(9):
        angle = math.pi*i/8
        points.append((x+sign*radius*(1-math.cos(angle)),y,bend+radius*math.sin(angle)))
    points.append((x+sign*2*radius,y,bend-8))
    for i, (a,b) in enumerate(zip(points,points[1:])):
        color = 'ivoryglass' if i%2 else 'berryglass'
        rod(a,b,5,color,12)
        oval(*b,5,5,5,color)


def snow_sleigh():
    # Gold runners curl up at the nose on both sides of a cherry-red sleigh.
    for y in (31, 65):
        rail = [(10,y,7), (65,y,7), (81,y,11), (91,y,22), (90,y,30)]
        for a,b in zip(rail,rail[1:]):
            rod(a,b,2.8,'honey')
        for x in (25,62):
            rod((x,y,7),(x+5,y,19),2.5,'brass')
        edge = [(13,44),(18,46),(27,31),(55,26),(68,29),(85,41),
                (83,27),(71,19),(24,17)]
        profile(edge,y,3,'scarf')
        for a,b in zip(edge[:5],edge[1:6]):
            rod((a[0],y+1,a[1]),(b[0],y+1,b[1]),2,'gift_band')
    box(19,34,55,30,18,5,'wood_seat')
    oval(47,48,40,19,18,20,'snowball')
    oval(48,48,64,15,14,15,'snowball')
    rod((47,48,51),(47,48,56),14,'enamel',16)
    for dx in (-5,5):
        oval(49+dx,60,66,2,2,2,'felt')
    rod((50,60,62),(53,70,62),3,'carrot',8,.5)
    rod((48,48,74),(48,48,78),15,'ivoryglass',16)
    rod((48,48,78),(58,47,94),14,'scarf',16,2)
    oval(59,47,94,4,4,4,'snowball')


def snowman():
    x, y = 49, 47
    for z, width, height in [(25,26,25), (57,20,20), (84,15.5,16)]:
        oval(x,y,z,width,width*.94,height,'snowball')
    rod((x,y,69),(x,y,75),16.5,'scarf',16)
    profile([(52,73),(61,73),(65,51),(57,53)],60,4,'scarf')
    for dx in (-6,6):
        oval(x+dx,y+13,87,2.7,2.4,2.7,'felt')
    rod((x,y+13,82),(x+2,y+25,80),3.5,'carrot',8,.5)
    for z in (49,59):
        oval(x,y+18,z,2.9,2.3,2.9,'felt')
    rod((x,y,96),(x,y,99),19,'felt',16)
    rod((x,y,98),(x-1,y,113),12,'felt',12,10)
    rod((x,y,99),(x,y,103),12.2,'scarf',12)
    for side in (-1,1):
        rod((x+side*16,y,57),(x+side*36,y+1,72),1.9,'wood_seat')
        rod((x+side*28,y+1,66),(x+side*28,y+3,76),1.3,'wood_seat')


def gardens(kind,form):
    box(4,4,92,92,0,1,'grass')
    # Keep the path open between the two low, street-facing planter walls.
    for x in (7,72):
        box(x,84,21,7,1,6,'planter')
        box(x+1,85,19,5,7,1,'grass')
    for i in range(3):
        box(34+i*2,83-i*12,31,9,1,1,'path')
    if kind=='pine-garden':
        trees=([(35,30,83,30),(74,26,43,16)] if form==1
               else [(77,19,45,14)])
        for tree in trees:
            pine(*tree)
        if form==1:
            wrapped_parcel(37,49,25,'parcel_red')
            wrapped_parcel(63,52,20,'parcel_pine')
            wrapped_parcel(21,65,16,'honey')
        else:
            gift_tower()
    elif kind=='berry-garden':
        # Two joined planting bands leave a street-facing forecourt.
        crowns=([(22,27,16,18,31),(48,24,20,16,35),(75,25,17,17,29),
                 (77,48,16,19,27),(77,69,12,16,21)] if form==1
                else [(23,24,15,15,23),(49,23,20,16,27),(76,23,17,16,24),
                      (24,47,15,17,21),(23,68,13,15,18)])
        for x,y,rx,ry,h in crowns:
            planting(x,y,rx,ry,2,h)
            for dx,dy in [(-.34,.15),(.19,.4),(.42,.05)]:
                oval(x+dx*rx,y+dy*ry,h+1,2.7,2.7,2.8,'berryglass')
        if form==1:
            box(8,42,67,34,1,7,'mulberry')
        if form==2:
            # A wide raspberry seat in front of the wreath, clear of the planting.
            for x in (18,71):
                box(x,64,7,18,2,18,'brass')
            box(13,60,70,23,17,6,'gift_band')
            box(15,59,66,22,22,5,'velvet')
            profile([(15,26),(15,43),(22,47),(47,44),(74,47),(81,42),(81,26)],58,5,'velvet')
            for x in (12,78):
                box(x,61,6,18,24,8,'gift_band')
            for x in (16,84):box(x,22,3,4,2,45,'stone')
            box(14,21,75,5,44,4,'stone')
            for x in (25,44,65,78):
                rod((x,25,45),(x+3,28,33),1.5,'glass')
                oval(x+3,28,34,3,3,4,'ink')
    elif kind=='birch-garden':
        beds=([(33,28,28,20),(69,29,23,21),(24,50,17,18)] if form==1
              else [(24,31,18,24),(26,56,16,20),(74,31,19,25)])
        for x,y,rx,ry in beds:planting(x,y,rx,ry,1,19)
        trunks=([(20,20,45),(76,16,48)] if form==1
                else [(15,21,56),(28,15,67),(80,21,59)])
        for i,(x,y,h) in enumerate(trunks):
            lean=(-2,2,0)[i%3]
            rod((x,y,2),(x+lean,y,h),2.7,'trim',8,1.5)
            for dx,z in [(-7,.53),(8,.69)]:
                rod((x+lean*.5,y,z*h),(x+dx,y+2,z*h+12),1.4,'trim',8,.7)
            for z in (23,33):
                rod((x-1,y+2,z),(x+1.5,y+2,z+1.5),.8,'ink')
        if form==1:
            candy_cane(17, 49, 84, 1)
            candy_cane(81, 49, 84, -1)
            wrapped_parcel(21, 68, 17, 'enamel')
        else:
            garden_bench(53,75,33)
    elif form==1:
        for x in (8,28,48,68):box(x,9,19.5,15,1,24,'stone')
        for y in (24,43,62):box(74,y,14,18.5,1,18,'stone')
        snow_sleigh()
        wrapped_parcel(16,73,15,'enamel')
    else:
        box(8,9,83,12,1,14,'stone')
        planting(20,24,12,9,1,15)
        planting(79,24,12,9,1,15)
        snowman()
        garden_bench(53,75,33)


def export(venue):
    vertices.clear()
    faces.clear()
    slots.clear()
    kind,form=venue['id'].rsplit('-',1)
    make={'노점':stalls,'동네 상점':shops,'겨울 가정집':houses,'겨울 정원':gardens}[venue['category']]
    box(0,0,100,100,-1,1,'ground')
    make(kind,int(form))
    if kind == 'bookstore':
        rooftop_book(int(form))
    if venue['category'] == '노점':
        counter_display(kind)
    if venue['category'] == '겨울 정원':
        extra, polygons, roles = garden_ornament(venue['id'])
        offset = len(vertices)
        vertices.extend(extra)
        faces.extend([[offset + i for i in face] for face in polygons])
        slots.extend(list(PALETTE).index(role) for role in roles)
    mesh=bpy.data.meshes.new(venue['id'])
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    for mat in materials.values():mesh.materials.append(mat)
    for polygon,slot in zip(mesh.polygons,slots):polygon.material_index=slot
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new(venue['id'],mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT/(venue['id']+'.glb')),use_selection=True,export_yup=True)
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(mesh)


bpy.ops.wm.read_factory_settings(use_empty=True)
for name,color in PALETTE.items():
    mat=bpy.data.materials.new(name)
    srgb=[int(color[i:i+2],16)/255 for i in (0,2,4)]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in srgb]
    mat.diffuse_color=(*linear,1)
    mat.roughness=1
    materials[name]=mat
selected = set(sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else set()
for venue in manifest['venues']:
    if not selected or venue['id'] in selected:
        export(venue)
