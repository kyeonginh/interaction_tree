"""Build flat-shaded winter residents with interchangeable clothes and hair. +Z is up, -Y is forward, ground is Z=0."""
import math

import bpy
from mathutils import Vector
from headwear import build_hair, fade_color

COLORS = {
    "coral": "BF403D", "red": "913639", "pine": "24584D", "sage": "80A491",
    "gold": "D8A854", "cream": "F7DDB0", "blue": "304052", "sole": "392E31",
    "boot": "684737", "hair": "48302B", "skin": "D29A72", "blush": "A76449",
    "brownskin": "A87553", "ochre": "B58142",
}


OUTFITS = ('suit', 'santa_dress', 'santa_suit', 'rudolph', 'slip_dress', 'moto_jacket', 'duffle',
           'hoodie', 'puffer', 'longpuffer', 'peacoat', 'dundee')
LEGACY_OUTFITS = ('parka', 'anorak', 'overalls', 'cape', 'shearling', 'quilt', 'pleats')
COLORWAYS = {'coral': ('coral', 'cream', 'pine'), 'pine': ('pine', 'sage', 'cream'),
             'honey': ('gold', 'red', 'red'), 'night': ('blue', 'cream', 'gold'),
             'cream': ('cream', 'pine', 'ochre'), 'berry': ('red', 'sage', 'cream')}
SKINS = {'porcelain': 'F0C5A3', 'peach': 'E4AF88', 'tan': 'D29A72',
         'umber': 'A87553', 'chestnut': '895B46', 'espresso': '67483F'}
HAIR = ('high_half_up', 'wave_fade', 'swept_quiff', 'side_braid')
HAIR_STUDY = (*HAIR, 'short', 'curly', 'bun', 'long', 'pigtails')
HEADWEAR = ('none', 'santa', 'reindeer', 'headphones')
COLORS.update(santa_red='CB343A', fur='F8E9CA', antler='BB8156')
COLORS.update(SKINS)


def build_resident(style, *, colorway=None, skin_tone=None, hairstyle=None, accessory=None):
    """Return one colored mesh in a relaxed walking pose, about one unit tall."""
    verts, faces, slots = [], [], []
    materials = {}

    def rings(levels, shade, segments=10, center=(0, 0), lean=(0, 0)):
        first = len(verts)
        for j, (z, rx, ry) in enumerate(levels):
            t = j / (len(levels)-1)
            for k in range(segments):
                a = 2 * math.pi * (k + .5) / segments
                verts.append((center[0] + lean[0]*t + rx*math.cos(a),
                              center[1] + lean[1]*t + ry*math.sin(a), z))
        faces.append(tuple(first+k for k in reversed(range(segments))))
        for j in range(len(levels)-1):
            base = first + j*segments
            for k in range(segments):
                n = (k+1) % segments
                faces.append((base+k, base+n, base+n+segments, base+k+segments))
        faces.append(tuple(first + (len(levels)-1)*segments+k for k in range(segments)))
        index = materials.setdefault(shade, len(materials))
        slots.extend([index] * (2 + (len(levels)-1)*segments))

    def oval(x, y, z, w, d, h, shade):
        rings([(z+h*s, w*r, d*r) for s,r in
               [(-1,.26),(-.67,.77),(0,1),(.68,.75),(1,.20)]],shade,center=(x,y))

    def sleeve(a, b, radius, shade):
        a,b=Vector(a),Vector(b)
        offset=len(verts)
        length=(b-a).length
        rings([(0,.76*radius,.76*radius),(.2*length,radius,radius),
               (.94*length,.82*radius,.82*radius),(length,.64*radius,.64*radius)],shade,8)
        rotation=(b-a).to_track_quat('Z','Y')
        verts[offset:]=[tuple(a+rotation@Vector(p)) for p in verts[offset:]]

    def front_panel(points, shade):
        start = len(verts)
        verts.extend(points)
        faces.append(tuple(range(start, start+len(points))))
        slots.append(materials.setdefault(shade,len(materials)))

    if style not in (*OUTFITS, *LEGACY_OUTFITS) or (hairstyle is not None and hairstyle not in HAIR_STUDY):
        raise ValueError("Unknown outfit or hairstyle")
    coat, hat, scarf = COLORWAYS[colorway or {'puffer':'pine','cape':'honey','rudolph':'honey'}.get(style,'coral')]
    if accessory is not None and accessory not in HEADWEAR:
        raise ValueError("Unknown headwear")
    skin = skin_tone or ('umber' if style == 'puffer' else 'tan')
    if skin not in SKINS:
        raise ValueError("Unknown skin tone")
    hood_up = style == 'rudolph' and accessory in (None, 'none')
    santa = style in ('santa_dress','santa_suit')
    party = santa or style in ('suit','slip_dress','moto_jacket')
    for side in (-1,1):
        x=side*.065
        foot_y=side*.055
        if style in ('slip_dress','santa_dress'):
            # Follow the walking pose with a tapered ankle and a rounded calf.
            levels = [(.072,.023,.025),(.102,.024,.027),(.134,.030,.032),
                      (.164,.038,.040),(.189,.039,.041),(.219,.034,.036),
                      (.248,.036,.037),(.34,.045,.046)]
            start = len(verts)
            rings(levels,skin,center=(x,0))
            for i,(z,_,_) in enumerate(levels):
                shift = foot_y*(.34-z)/(.34-.072)
                for k in range(start+i*10,start+(i+1)*10):
                    px,py,pz = verts[k]
                    verts[k] = (px,py+shift,pz)
        elif style=='rudolph':
            rings([(.081,.042,.049),(.105,.052,.056),(.205,.059,.069),
                   (.342,.073,.077)],coat,12,center=(x,foot_y),lean=(0,-foot_y))
        elif style=='santa_suit':
            rings([(.128,.044,.049),(.150,.051,.056),(.195,.058,.066),
                   (.260,.063,.070),(.348,.068,.073)],coat,12,
                  center=(x,foot_y*.78),lean=(0,-foot_y*.78))
        else:
            leg_shade = coat if style=='suit' else ('sole' if party else 'blue')
            sleeve((x,0,.34),(x,foot_y,.075),.044,leg_shade)
        if santa:
            top = .138 if style=='santa_dress' else .171
            rings([(.060,.044,.052),(top-.012,.050,.052),(top,.048,.050)],
                  'sole',12,center=(x,foot_y),lean=(0,-foot_y*.20))
        oval(x,foot_y-.020,.056,.057,.090,.051,'sole' if santa else 'boot')
        rings([(.006,.055,.083),(.025,.056,.084)],'sole',8,(x,foot_y-.02))
    if style=='suit':
        rings([(.304,.155,.113),(.33,.155,.117),(.455,.129,.094),
               (.592,.166,.116),(.640,.137,.097),(.655,.089,.080)],coat,14)
        front_panel([(-.064,-.096,.651),(-.058,-.120,.597),
                     (0,-.124,.465),(.058,-.120,.597),(.064,-.096,.651)],'fur')
        for side in (-1,1):
            front_panel([(side*x,y,z) for x,y,z in ((.074,-.096,.651),(.126,-.086,.603),
                        (.084,-.116,.581),(.104,-.114,.563),(.008,-.127,.452))],'sole')
        front_panel([(-.018,-.119,.633),(.018,-.119,.633),(.009,-.125,.607),
                     (.018,-.129,.547),(0,-.130,.518),(-.018,-.129,.547),
                     (-.009,-.125,.607)],'sole')
        for z in (.435,.390):
            oval(.011,-.110,z,.010,.009,.010,'gold')
        front_panel([(.075,-.105,.564),(.102,-.099,.586),(.116,-.092,.564)],'fur')
    elif style=='santa_dress':
        rings([(.527,.130,.095),(.598,.147,.101),(.620,.126,.088),(.647,.082,.073)],skin,16)
        # The fur hem follows the same soft folds as the skirt.
        skirt_start = len(verts)
        rings([(.246,.191,.143),(.265,.190,.142),(.310,.172,.133),(.407,.125,.101),
               (.450,.113,.094),(.535,.137,.102),(.576,.150,.106)],coat,32)
        rings([(.240,.191,.144),(.247,.195,.146),(.262,.191,.144),(.266,.190,.143)],'fur',32)
        for k in range(skirt_start,len(verts)):
            px,py,z = verts[k]
            strength = max(0, (.407-z)/.167)
            fold = math.cos(8*math.atan2(py/.143,px/.191))
            verts[k] = (px*(1+.050*strength*fold),py*(1+.050*strength*fold),
                        z+.004*strength*fold)
        trim_start = len(verts)
        rings([(.568,.154,.109),(.575,.164,.117),(.595,.168,.117),
               (.606,.165,.109)],'fur',24)
        for k in range(trim_start,len(verts)):
            px,py,z = verts[k]
            dip = max(0,-py/.119)*(1-abs(px)/.18)
            verts[k] = (px,py,z-.024*dip)
        for z in (.486,.525):
            oval(0,-.109,z,.012,.009,.012,'gold')
    elif style=='santa_suit':
        rings([(.310,.151,.119),(.325,.160,.124),(.384,.151,.122),
               (.453,.137,.109),(.552,.163,.121),(.607,.165,.116),
               (.646,.105,.084)],coat,16)
        rings([(.305,.151,.119),(.314,.158,.124),(.328,.162,.126)],'fur',16)
        for bottom,top,y0,y1 in ((.321,.384,-.125,-.122),(.384,.453,-.122,-.109),
                                  (.453,.552,-.109,-.121),(.552,.607,-.121,-.116),
                                  (.607,.636,-.116,-.091)):
            front_panel([(-.021,y0-.004,bottom),(.021,y0-.004,bottom),
                         (.021,y1-.004,top),(-.021,y1-.004,top)],'fur')
        rings([(.604,.129,.097),(.618,.143,.107),(.649,.105,.087)],'fur',16)
    elif style=='slip_dress':
        rings([(.505,.125,.088),(.566,.135,.097),(.604,.139,.095),
               (.622,.119,.082),(.647,.080,.070)],skin,16)
        # A single bodice wraps under the arms and rises to the two strap anchors.
        start = len(verts)
        segments = 24
        rings([(.169,.199,.141),(.223,.190,.138),(.436,.131,.104),
               (.512,.143,.105),(.545,.146,.110)],coat,segments)
        # Leave the neck opening clear around the torso.
        faces.pop()
        slots.pop()
        for i in range(segments):
            angle = 2*math.pi*(i+.5)/segments
            x,y,z = verts[start+4*segments+i]
            lobe = max(0,1-abs(abs(math.cos(angle))-.59)/.5)
            verts[start+4*segments+i] = (x,y,z+.043*lobe-.012*max(math.sin(angle),0))
        for side in (-1,1):
            strap = [(side*.086,-.090,.581),(side*.090,-.082,.608),
                     (side*.094,-.058,.626),(side*.096,-.018,.638),
                     (side*.096,.026,.635),(side*.093,.059,.621),
                     (side*.089,.080,.602),(side*.086,.090,.569)]
            for first,second in zip(strap,strap[1:]):
                front_panel([(x+dx,y,z) for (x,y,z),dx in
                             ((first,-.008),(first,.008),(second,.008),(second,-.008))],coat)
        sleeve((.115,-.102,.301),(.134,-.102,.182),.006,hat)
    elif style=='moto_jacket':
        for side in (-1,1):
            rings([(.276,.069,.093),(.409,.077,.105)],'sole',12,center=(side*.066,0))
        rings([(.403,.145,.113),(.431,.153,.121),(.571,.167,.122),
               (.623,.159,.106),(.650,.098,.082)],coat,14)
        for side in (-1,1):
            front_panel([(side*x,y,z) for x,y,z in ((.07,-.078,.649),(.137,-.078,.600),
                        (.103,-.104,.579),(.115,-.107,.554),(.026,-.124,.519))],'sole')
        sleeve((-.074,-.109,.424),(.067,-.126,.574),.008,'fur')
        for side in (-1,1):
            sleeve((side*.087,-.104,.465),(side*.118,-.088,.487),.007,'fur')
    elif style=='rudolph':
        rings([(.277,.125,.102),(.310,.145,.117),(.398,.151,.119),
               (.515,.146,.113),(.588,.151,.103),(.641,.087,.074)],coat,16)
        oval(0,-.110,.427,.084,.019,.118,'fur')
        oval(0,.124,.331,.043,.051,.049,'fur')
        if not hood_up:
            # Fold the soft ears and embroidered antlers down against the hood.
            for side in (-1,1):
                sleeve((side*.060,.163,.563),(side*.071,.153,.494),.012,'boot')
                sleeve((side*.069,.157,.523),(side*.094,.146,.506),.009,'boot')
                front_panel([(side*x,y,z) for x,y,z in ((.077,.148,.590),
                            (.137,.127,.549),(.102,.148,.552))],coat)
            rings([(.475,.044,.045),(.501,.086,.062),(.571,.124,.084),
                   (.641,.114,.066),(.656,.093,.045)],coat,14,center=(0,.087))
    elif style=='hoodie':
        rings([(.310,.141,.104),(.337,.143,.106),(.350,.155,.116),
               (.510,.153,.113),(.575,.164,.111),(.610,.144,.099),
               (.645,.087,.073)],coat,16)
        # The folded hood gathers at the neck and drops to a point between the shoulders.
        start = len(verts)
        rings([(.609,.145,.092),(.633,.152,.104),(.655,.124,.088),
               (.645,.090,.070)],coat,20,center=(0,.021))
        for k in range(start,len(verts)):
            x,y,z = verts[k]
            back = max(0,(y-.021)/.104)
            z -= (.110 if k-start<20 else .028)*back**2
            verts[k] = (x,y+.044*back,z)
        for side in (-1,1):
            sleeve((side*.036,-.079,.620),(side*.043,-.111,.542),.006,'fur')
            front_panel([(side*x,y,z) for x,y,z in ((0,-.122,.429),(.054,-.119,.429),
                        (.090,-.099,.386),(.090,-.099,.355),(0,-.122,.355))],coat)
            sleeve((side*.055,-.121,.424),(side*.086,-.104,.387),.005,hat)
    elif style in ('puffer','longpuffer'):
        if style=='longpuffer':
            for z in (.15,.22):
                rings([(z,.166,.121),(z+.025,.179,.135),(z+.085,.171,.128)],coat,12)
        for z,rx,ry in [(.29,.173,.127),(.39,.18,.135),(.49,.177,.132)]:
            rings([(z,rx*.87,ry*.88),(z+.025,rx,ry),(z+.078,rx*1.02,ry),
                   (z+.115,rx*.84,ry*.86)],coat,12)
        rings([(.58,.144,.115),(.66,.105,.09)],coat)
    elif style=='cape':
        rings([(.19,.174,.128),(.23,.177,.13),(.49,.113,.088),(.62,.104,.082)],'ochre')
        rings([(.385,.221,.147),(.41,.220,.147),(.59,.152,.108),(.664,.09,.079)],coat,12)
    elif style=='duffle':
        rings([(.25,.157,.118),(.275,.161,.122),(.51,.142,.106),(.614,.151,.106),
               (.65,.100,.080)],coat)
        for z in (.405,.486,.561):
            oval(0,-.106,z,.034,.012,.01,'cream')
    else:
        hem, width = {'peacoat':(.29,.164), 'parka':(.23,.173), 'shearling':(.32,.172),
                      'quilt':(.31,.148), 'anorak':(.34,.178), 'dundee':(.16,.166),
                      'overalls':(.31,.148), 'pleats':(.36,.154)}[style]
        rings([(hem,width,.123),(hem+.026,width,.126),(.55,.151,.110),
               (.617,.155,.106),(.654,.101,.080)],coat)
        if style == 'peacoat':
            for x in (-.052,.052):
                for z in (.39,.46,.53):
                    oval(x,-.109,z,.014,.011,.014,hat)
        elif style == 'parka':
            oval(0,.078,.628,.143,.080,.110,hat)
            for x in (-.083,.083):
                sleeve((x-.023,-.100,.385),(x+.023,-.114,.413),.014,hat)
        elif style == 'shearling':
            rings([(hem-.012,width,.125),(hem+.032,width*1.01,.126)],hat)
            for side in (-1,1):
                sleeve((side*.082,-.081,.64),(side*.036,-.118,.54),.038,hat)
        elif style == 'quilt':
            for z in (.38,.45,.52):
                for side in (-1,1):
                    sleeve((0,-.122,z),(side*.112,-.079,z+.046),.012,hat)
        elif style == 'anorak':
            oval(0,-.114,.454,.083,.019,.052,hat)
            oval(0,.075,.645,.147,.080,.119,coat)
        elif style == 'dundee':
            rings([(.41,.154,.120),(.445,.155,.122)],hat)
            sleeve((.052,-.112,.432),(.087,-.129,.326),.019,hat)
        elif style == 'overalls':
            rings([(.285,.15,.124),(.41,.159,.13)],hat)
            oval(0,-.105,.461,.09,.032,.075,hat)
            for side in (-1,1):
                sleeve((side*.073,-.107,.48),(side*.086,-.071,.627),.024,hat)
        elif style == 'pleats':
            rings([(.18,.201,.149),(.21,.202,.15),(.395,.135,.104)],hat,14)
    if santa:
        width,depth,z = (.126,.105,.441) if style=='santa_dress' else (.147,.119,.439)
        rings([(z-.018,width,depth),(z+.018,width,depth)],'sole',16)
        for half_w,half_h,offset,shade in ((.031,.022,.007,'gold'),(.019,.011,.009,'sole')):
            front_panel([(x,-depth-offset,z+h) for x,h in
                         ((-half_w,-half_h),(half_w,-half_h),(half_w,half_h),(-half_w,half_h))],shade)
    for side in (-1,1):
        y=-side*.038
        if style=='slip_dress':
            # Follow the arm from the heel of the hand up to a rounded shoulder.
            arm = ((.323,.012,.013,.176),(.335,.029,.023,.175),(.361,.034,.026,.174),
                   (.389,.026,.022,.172),(.450,.033,.031,.164),(.487,.034,.033,.155),
                   (.551,.040,.039,.145),(.587,.043,.041,.135),(.606,.036,.034,.130),
                   (.619,.019,.019,.124))
            start = len(verts)
            rings([(z,w,d) for z,w,d,_ in arm],skin)
            for i,(z,w,d,center_x) in enumerate(arm):
                center_y = y*max(0,(.604-z)/.281)
                for k in range(start+10*i,start+10*(i+1)):
                    x0,y0,z0 = verts[k]
                    verts[k] = (side*center_x+x0,center_y+y0,z0)
            continue
        if style=='santa_dress':
            oval(side*.136,0,.579,.048,.044,.041,skin)
            sleeve((side*.134,0,.582),(side*.159,y*.55,.480),.039,skin)
            sleeve((side*.155,y*.5,.495),(side*.175,y,.384),.038,coat)
            rings([(.479,.041,.040),(.493,.041,.040)],'fur',12,center=(side*.157,y*.52))
        else:
            sleeve((side*.124,.003,.582),(side*.174,y,.385),
                   .052 if style=='santa_suit' else (.046 if party else .055),coat)
            if style=='santa_suit':
                oval(side*.172,y,.394,.048,.045,.021,'fur')
        if style=='hoodie':
            rings([(.379,.040,.036),(.404,.044,.039)],coat,12,center=(side*.172,y))
        hand = 'boot' if style=='rudolph' else (skin if party or style=='hoodie' else (scarf if style!='puffer' else 'gold'))
        oval(side*.173,y-.008,.361,.041,.04,.048,'sole' if style=='santa_suit' else hand)
    rings([(.635,.087,.078),(.70,.088,.077)],skin)
    if hood_up or hairstyle != 'wave_fade':
        rings([(.642,.080,.08),(.673,.120,.101),(.735,.136,.117),(.825,.135,.119),
               (.868,.110,.100)],skin,12,center=(0,-.012))
    if style == 'rudolph':
        oval(0,-.122,.731,.048,.027,.033,'fur')
        oval(0,-.148,.744,.031,.023,.023,'santa_red')
    else:
        oval(0,-.131,.742,.023,.023,.025,skin)
    for side in (-1,1):
        oval(side*.051,-.118,.772,.011,.008,.013,'hair')
    if not party and style not in ('hoodie','rudolph'):
        rings([(.605,.125,.097),(.62,.139,.106),(.663,.127,.102)],scarf)
        if style!='cape':
            sleeve((.070,-.081,.624),(.092,-.125,.487),.027,scarf)
    for side in (-1,1):
        oval(side*.128,.001,.758,.022,.028,.036,skin)

    smooth_faces = []
    def surface(points, polygons, shade, *, smooth=False):
        if smooth:
            smooth_faces.extend(range(len(faces), len(faces)+len(polygons)-2))
        offset = len(verts)
        verts.extend(points)
        faces.extend(tuple(offset + i for i in polygon) for polygon in polygons)
        slots.extend([materials.setdefault(shade, len(materials))] * len(polygons))
    if hood_up:
        # Ring the face opening, then turn the fabric over the crown and down the nape.
        shell = []
        count = 32
        for rx,rz,cz,y in ((.125,.106,.764,-.084),(.137,.120,.765,-.099),
                            (.154,.146,.772,-.087),(.171,.159,.779,-.044),
                            (.169,.157,.781,.028),(.146,.143,.784,.086),
                            (.100,.102,.784,.132),(.018,.022,.782,.153)):
            for j in range(count):
                a = j*math.tau/count
                shell.append((rx*math.cos(a),y,cz+rz*math.sin(a)))
        faces_hood = [(j+row*count,j+(row+1)*count,
                       (j+1)%count+(row+1)*count,(j+1)%count+row*count)
                      for row in range(len(shell)//count-1) for j in range(count)]
        faces_hood.append(tuple(reversed(range(len(shell)-count,len(shell)))))
        surface(shell,faces_hood,coat,smooth=True)
        for side in (-1,1):
            # Broad pointed ears sit below the antlers, opening towards the viewer.
            rings([(.850,.018,.018),(.873,.038,.026),(.892,.043,.029),
                   (.916,.025,.016),(.928,.004,.004)],coat,12,
                  center=(side*.124,.016),lean=(side*.117,0))
            front_panel([(side*x,y,z) for x,y,z in ((.152,-.005,.867),(.174,-.014,.880),
                        (.219,-.001,.910),(.196,-.010,.883))],'boot')
            def branch(path):
                for (x,y,z,r),(nx,ny,nz,nr) in zip(path,path[1:]):
                    sleeve((side*x,y,z),(side*nx,ny,nz),r,'boot')
                    oval(side*nx,ny,nz,nr,nr,nr,'boot')
            branch([(.082,.012,.908,.021),(.098,.022,.958,.021),
                    (.145,.032,.998,.018),(.158,.040,1.046,.012),(.151,.048,1.074,.006)])
            branch([(.106,.025,.965,.014),(.089,.014,.996,.011),(.087,.011,1.021,.005)])
            branch([(.147,.032,1.001,.013),(.182,.025,1.026,.010),(.189,.025,1.041,.005)])
    else:
        build_hair(hairstyle or 'swept_quiff', accessory or 'none', surface, oval, sleeve)
    mesh=bpy.data.meshes.new(style)
    mesh.from_pydata(verts,[],faces)
    for index in smooth_faces:
        mesh.polygons[index].use_smooth = True
    for name in materials:
        label='Resident / '+name
        m=bpy.data.materials.get(label)
        if m is None:
            m=bpy.data.materials.new(label)
            m.use_nodes=True
            hex_color = COLORS['hair'] if name == 'wave_fade' else COLORS[name]
            rgb=[int(hex_color[i:i+2],16)/255 for i in (0,2,4)]
            lin=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
            shader=m.node_tree.nodes['Principled BSDF']
            shader.inputs['Base Color'].default_value=(*lin,1)
            shader.inputs['Roughness'].default_value=.93
            if name == 'wave_fade':
                tint = m.node_tree.nodes.new('ShaderNodeVertexColor')
                tint.layer_name = 'fade_tint'
                m.node_tree.links.new(tint.outputs['Color'], shader.inputs['Base Color'])
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',slots)
    if hairstyle == 'wave_fade' and not hood_up:
        tint = mesh.color_attributes.new(name='fade_tint', type='BYTE_COLOR', domain='POINT')
        skin_rgb = tuple(int(COLORS[skin][i:i+2],16)/255 for i in (0,2,4))
        for vertex, datum in zip(mesh.vertices, tint.data):
            datum.color_srgb = (*fade_color(*vertex.co,skin_rgb),1)
    mesh.update()
    return mesh


def market_samples(scene):
    for style,x,y,angle in [('duffle',-6.52,3.10,-35),('puffer',-6.02,3.18,-20),
                             ('longpuffer',-5.51,3.13,15)]:
        figure=bpy.data.objects.new(style,build_resident(style))
        scene.collection.objects.link(figure)
        figure.location=(x,y,.009)
        figure.rotation_euler.z=math.radians(angle)
        figure.scale=(.52,)*3
