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


OUTFITS = ('duffle', 'puffer', 'cape', 'peacoat', 'parka', 'shearling',
           'quilt', 'longpuffer', 'anorak', 'dundee', 'overalls', 'pleats')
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

    if style not in OUTFITS or (hairstyle is not None and hairstyle not in HAIR_STUDY):
        raise ValueError("Unknown outfit or hairstyle")
    coat, hat, scarf = COLORWAYS[colorway or {'puffer':'pine','cape':'honey'}.get(style,'coral')]
    if accessory is not None and accessory not in HEADWEAR:
        raise ValueError("Unknown headwear")
    skin = skin_tone or ('umber' if style == 'puffer' else 'tan')
    if skin not in SKINS:
        raise ValueError("Unknown skin tone")
    for side in (-1,1):
        x=side*.065
        foot_y=side*.055
        sleeve((x,0,.34),(x,foot_y,.075),.044,'blue')
        oval(x,foot_y-.020,.056,.057,.090,.051,'boot')
        rings([(.006,.055,.083),(.025,.056,.084)],'sole',8,(x,foot_y-.02))
    if style in ('puffer','longpuffer'):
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
    for side in (-1,1):
        y=-side*.038
        sleeve((side*.124,.003,.582),(side*.174,y,.385),.055,coat)
        oval(side*.173,y-.008,.361,.041,.04,.048,scarf if style!='puffer' else 'gold')
    rings([(.635,.087,.078),(.70,.088,.077)],skin)
    if hairstyle != 'wave_fade':
        rings([(.642,.080,.08),(.673,.120,.101),(.735,.136,.117),(.825,.135,.119),
               (.868,.110,.100)],skin,12,center=(0,-.012))
    oval(0,-.131,.742,.023,.023,.025,skin)
    for side in (-1,1):
        oval(side*.051,-.118,.772,.011,.008,.013,'hair')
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
    if hairstyle == 'wave_fade':
        tint = mesh.color_attributes.new(name='fade_tint', type='BYTE_COLOR', domain='POINT')
        skin_rgb = tuple(int(COLORS[skin][i:i+2],16)/255 for i in (0,2,4))
        for vertex, datum in zip(mesh.vertices, tint.data):
            datum.color_srgb = (*fade_color(*vertex.co,skin_rgb),1)
    mesh.update()
    return mesh


def market_samples(scene):
    for style,x,y,angle in [('duffle',-6.52,3.10,-35),('puffer',-6.02,3.18,-20),
                             ('cape',-5.51,3.13,15)]:
        figure=bpy.data.objects.new(style,build_resident(style))
        scene.collection.objects.link(figure)
        figure.location=(x,y,.009)
        figure.rotation_euler.z=math.radians(angle)
        figure.scale=(.52,)*3
