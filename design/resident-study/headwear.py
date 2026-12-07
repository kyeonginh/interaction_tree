"""Resident hairstyle and headwear geometry, in the local forward (-Y) frame."""
import math

import numpy as np
from mathutils import Vector


def _fade_hairline(angle):
    # Straight across the brow, a square corner at each temple, open above the ears.
    angle = abs(angle)
    anchors = ((0,.842),(.76,.842),(.82,.838),(.88,.813),(1.04,.812),
               (1.36,.795),(1.70,.792),(2.18,.774),(math.pi,.753))
    return float(np.interp(angle,*zip(*anchors)))


def fade_color(x,y,z,skin_rgb):
    angle = abs(math.atan2(x/.135, -(y+.012)/.119))
    edge = _fade_hairline(angle)
    if z < edge:
        return skin_rgb
    side = min(1.0,max(0.0,(angle-.79)/.46))
    amount = min(1.0,max(0.0,(z-_fade_hairline(angle))/(.006+.053*side)))
    density = 1-side*(1-amount*amount*(3-2*amount))
    radial = math.hypot(x/.138,(y+.012)/.122)
    theta = math.atan2(x/.138,-(y+.012)/.122)
    ridge = _wave_ridge(radial, theta) * min(1,max(0,(z-.835)/.026))
    hair_rgb = (.132+.068*ridge, .101+.050*ridge, .094+.044*ridge)
    return tuple(a+(b-a)*density for a,b in zip(skin_rgb,hair_rgb))


def _wave_ridge(radius, angle):
    # The wide arcs drift away from a perfectly concentric pattern around the crown.
    x = radius*math.sin(angle) - .20
    y = -radius*math.cos(angle) - .56
    distance = math.hypot(x*.87, y)
    return .5+.5*math.cos(distance*math.tau*2.65+.60*x*y)


def _wave_fade(surface):
    # A single continuous head carries the fade. Its lower rings match the other
    # residents' twelve-sided face exactly; only the crown has a wavy contour.
    count = 72
    sections = 34
    rows = []
    face_z = (.642,.673,.735,.825,.846)
    face_x = (.080,.120,.136,.135,.132)
    face_y = (.080,.101,.117,.119,.117)
    for j in range(sections):
        row = []
        for i in range(count):
            angle = math.tau*i/count - math.pi
            edge = _fade_hairline(angle)
            facet = math.cos(math.pi/12)/math.cos((angle+math.pi/12)%(math.pi/6)-math.pi/12)
            if j < 3:
                z = face_z[j]
            elif j == 3:
                z = edge-.001
            elif j <= 12:
                z = edge+(.846-edge)*(j-4)/8
            else:
                z = None

            if z is not None:
                rx = facet * float(np.interp(z,face_z,face_x))
                ry = facet * float(np.interp(z,face_z,face_y))
            else:
                lat = (j-12)/(sections-12)*math.pi/2
                # Soften the cheek facets gradually above the temple.
                profile = facet+(1-facet)*math.sin(lat)
                rx,ry = .132*profile*math.cos(lat),.117*profile*math.cos(lat)
                z = .846+.053*math.sin(lat)
                wave = .0035*_wave_ridge(rx/.138,angle)*math.sin(2*lat)
                rx += wave
                ry += wave
                z += wave
            row.append((rx*math.sin(angle),-.012-ry*math.cos(angle),z))
        rows.append(row)
    points = [v for ring in rows for v in ring]
    tip = len(points)
    points.append((0,-.012,.899))
    polygons = [tuple(reversed(range(count)))]
    for j in range(len(rows)-1):
        for i in range(count):
            a = j*count+i
            b = j*count+(i+1)%count
            polygons.append((a,b,b+count,a+count))
    base = (len(rows)-1)*count
    polygons.extend((base+i,base+(i+1)%count,tip) for i in range(count))
    surface(points,polygons,'wave_fade')


def build_hair(hair, accessory, surface, oval, sleeve):
    def shell(rows, shade, smooth=False):
        n = len(rows[0])
        faces = []
        for row in range(len(rows) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append((row*n+i, row*n+j, (row+1)*n+j, (row+1)*n+i))
        faces += [tuple(reversed(range(n))), tuple(range((len(rows)-1)*n, len(rows)*n))]
        vertices = [v for row in rows for v in row]
        if accessory == 'santa' and shade == 'hair':
            # Tuck the front and temples under the fur band; keep the bun outside the back.
            fitted = []
            for x,y,z in vertices:
                if z > .839 and y < .123:
                    z = min(z,.878)
                    radius = math.hypot(x/.152,y/.138)
                    if radius > 1:
                        x,y = x/radius,y/radius
                fitted.append((x,y,z))
            vertices = fitted
        surface(vertices, faces, shade, smooth=smooth)

    def lock(points, widths, depths, shade='hair', normal=(0,-1,0)):
        rows = []
        # Subdivide the guide using cubic tangents while retaining the faceted cross section.
        guides = np.asarray([(*p,w,d) for p,w,d in zip(points,widths,depths)])
        samples = []
        for i in range(len(guides)-1):
            a,b = guides[i:i+2]
            da = (b-guides[max(0,i-1)])*.5
            db = (guides[min(i+2,len(guides)-1)]-a)*.5
            samples.extend((a, (a+b)*.5 + (da-db)*.125))
        samples.append(guides[-1])
        points = [Vector(v[:3]) for v in samples]
        widths, depths = [v[3] for v in samples], [v[4] for v in samples]
        for i,(p,w,d) in enumerate(zip(points,widths,depths)):
            along = (points[min(i+1,len(points)-1)] - points[max(0,i-1)]).normalized()
            across = Vector(normal).cross(along).normalized()
            face = along.cross(across)
            rows.append([tuple(p + across*(w*math.cos(k*math.tau/8))
                               + face*(d*math.sin(k*math.tau/8))) for k in range(8)])
        shell(rows, shade)

    if hair == 'wave_fade':
        _wave_fade(surface)
    elif hair == 'swept_quiff':
        # Front and back profiles share rings with the temple and sideburn.
        # Only the front projects forward before turning back over the forehead.
        angles = (0,.42,.72,.92,1.06,1.22,1.33,1.51,1.76,2.22,math.pi)
        edge_z = (.850,.858,.853,.843,.823,.778,.763,.786,.790,.772,.750)
        # From hairline to crown: lateral radius, front radius, rear radius,
        # front height and the fraction of the climb at the sides and nape.
        profile = ((.140,.125,.125,.850,0),(.142,.132,.131,.867,.17),
                   (.144,.138,.133,.887,.33),(.146,.141,.133,.906,.49),
                   (.146,.137,.131,.925,.61),(.143,.127,.126,.939,.71),
                   (.135,.107,.116,.949,.80),(.121,.084,.100,.951,.88),
                   (.098,.061,.079,.947,.94),(.069,.039,.055,.940,.98),
                   (.036,.019,.029,.935,.996),(.002,.001,.002,.932,1))
        rows = []
        for j,(rx,forward,rear,front_z,climb) in enumerate(profile):
            ring = []
            t = j/(len(profile)-1)
            arch = math.sin(math.pi*t)
            for index in range(72):
                root_angle = (index/72*2-1)*math.pi
                edge = float(np.interp(abs(root_angle),angles,edge_z))
                flow = math.tanh((root_angle-.48)*3)
                angle = root_angle+.50*flow*climb*max(0,math.cos(root_angle))
                side,front = math.sin(angle),math.cos(angle)
                brow = max(front,0)**1.25
                base = edge + (.932-edge)*climb
                z = base + brow*(front_z-(.850+(.932-.850)*climb))
                # Broad tufts fan away from an off-centre part and comb back over the ears.
                part = math.exp(-((root_angle-.48)/.15)**2)
                groove = sum(math.exp(-((root_angle-offset)/.12)**2)
                             for offset in (-.81,-.32,.09,.93))
                z += arch*brow*(.014*(.3-side)-.021*part-.008*groove)
                comb = math.cos(2*math.pi*(t*2.6+.31*(1-front)))
                texture = .003*arch*comb*(1-brow)
                x = (rx+texture)*side
                y = -.009 - ((forward if front>0 else rear)+texture)*front
                ring.append((x,y,z))
            rows.append(ring)
        shell(rows,'hair')
    elif hair == 'side_braid':
        # Snug swept-back hair follows the skull all the way to the existing plait.
        rows = []
        for radius,height,influence in ((.93,.841,1),(.98,.845,.65),(1,.848,.30),
                                        (.97,.855,.12),(.91,.868,0),(.79,.882,0),
                                        (.60,.893,0),(.34,.901,0),(.03,.904,0)):
            ring = []
            for index in range(40):
                angle = math.tau*index/40
                side,front = math.sin(angle),math.cos(angle)
                hem = .765+.079*max(front,0)**2-.030*max(-front,0)
                x = .141*radius*side
                y = -.012-.126*radius*front
                z = height+(hem-.841)*influence
                ring.append((x,y,z))
            rows.append(ring)
        shell(rows,'hair',smooth=True)
    else:
        # Shape the silhouette in one continuous surface, including the back of the long cut.
        rows = [[] for _ in range(7)]
        segments = 48 if hair == 'curly' else 24
        for i in range(segments):
            angle = i * math.tau / segments
            side, front = math.sin(angle), math.cos(angle)
            forehead = max(front, 0)**2
            hem = .761 + .082 * forehead - .023 * max(-front, 0)
            width = 1.0
            crown = .938
            lower_x = lower_y = 0.0
            collar_clearance = 0.0
            bottom_width = .94
            if hair == 'short':
                crown = .903
                hem += .019 * (1 - forehead)
            elif hair == 'curly':
                # Broad, staggered lobes give the hair a scalloped edge without separate strands.
                lobe = math.cos(7 * angle + .42 * math.sin(2 * angle))
                width = 1.10
                hem -= .012 + .016 * lobe
                bottom_width = .90
                crown = .937
                if accessory == 'santa':
                    crown = .930
            elif hair == 'high_half_up':
                # Leave the ears and forehead open; the untied lower layer follows the back.
                fall = max(0.0, min(1.0, (.25-front)/.80))
                fall = fall*fall*(3-2*fall)
                hem -= .247*fall
                lower_y = .081*fall
                lower_x = .031*fall
                collar_clearance = .058*fall
                bottom_width -= .14*fall
            elif hair == 'long':
                # Leave the face and ears open. Only the rear panel falls past the scarf.
                fall = max(0.0, min(1.0, (.48 - front) / .97))
                fall = fall * fall * (3 - 2 * fall)
                hem -= .269 * fall
                lower_x = .087 * fall
                lower_y = .080 * fall
                collar_clearance = .050 * fall
                bottom_width -= .22 * fall
            # The tiny inset at the hem closes the mesh without a visible underside from above.
            for row,(radius,z,shift) in enumerate((
                (bottom_width*.90,hem+.004,1.0), (bottom_width,hem,1.0),
                (1.0,hem+(.842-hem)*.39,-.29), (1.02,.842,0.0),
                (.91,.842+(crown-.842)*.60,0.0), (.58,crown-.015,0.0), (.08,crown,0.0),
            )):
                if hair == 'curly':
                    curl = math.cos(7 * angle + row*.37 + .42*math.sin(2*angle))
                    radius *= 1 + (.045 if row < 2 else .062) * curl
                    if row in (3,4,5):
                        z += .007 * curl
                rx = .144 * side * radius * width
                ry = -.008 - .130 * front * radius * width
                if hair == 'high_half_up':
                    # An arched front hairline exposes the forehead between the two loose sections.
                    z += (.023,.023,.019,.016,.009,.002,0)[row]*forehead
                if row == 2:
                    ry += collar_clearance
                rows[row].append((rx+lower_x*shift,ry+lower_y*max(0,shift),z))
        shell(rows,'hair')

    if hair == 'high_half_up':
        # A raised tie folds back in one arc, separate from the loose lower layer.
        root_y,root_z = (.139,.880) if accessory == 'santa' else (.067,.918)
        lock([(0,root_y,root_z-.021),(-.005,root_y+.013,root_z+.026),
              (-.012,root_y+.048,root_z+.044),(-.021,root_y+.083,root_z+.019),
              (-.036,.183,.845),(-.046,.181,.739),(-.050,.173,.640),
              (-.076,.158,.558),(-.095,.145,.546)],
             (.036,.045,.057,.064,.068,.060,.055,.037,.007),
             (.033,.041,.058,.065,.069,.058,.046,.023,.005),normal=(1,0,0))
        # Offset the part slightly. The long, flat sections bend inward at the tips.
        for sign in (-1,1):
            lock([(-.026,-.074,.918),(sign*.072,-.105,.888),
                  (sign*.112,-.101,.824),(sign*.132,-.088,.749),
                  (sign*.139,-.076,.675),(sign*.146,-.089,.576),
                  (sign*.138,-.120,.514),(sign*.119,-.134,.489),
                  (sign*.099,-.136,.486)],
                 (.006,.024,.024,.017,.014,.018,.019,.012,.002),
                 (.007,.012,.014,.013,.010,.012,.012,.008,.003))
    elif hair == 'side_braid':
        # One plait turns at the collar and falls forward over a single shoulder.
        guide = [(.096,.064,.776),(.146,.045,.725),(.169,-.013,.664),
                 (.157,-.075,.607),(.132,-.115,.542),(.111,-.132,.475),
                 (.108,-.130,.426)]
        for strand in range(3):
            points, widths = [], []
            for step in range(25):
                t = step/24
                p = min(int(t*6),5)
                center = Vector(guide[p]).lerp(Vector(guide[p+1]),t*6-p)
                phase = 1.62*math.tau*t + strand*math.tau/3
                spread = .028*(1-.55*t)
                center.x += spread * math.cos(phase)
                center.y += spread*.72 * math.sin(phase)
                points.append(tuple(center))
                widths.append(.029*(1-.65*t))
            lock(points,widths,[w*.88 for w in widths])
        oval(.108,-.130,.425,.022,.019,.012,'boot')
        lock([(.108,-.130,.425),(.110,-.132,.405),(.122,-.131,.382)],
             [.014,.018,.003],[.014,.016,.002])
    elif hair == 'pigtails':
        for side in (-1,1):
            lock([(side*.108,.062,.788),(side*.139,.073,.739),
                  (side*.161,.061,.682),(side*.187,.036,.610),
                  (side*.208,.002,.581)],
                 (.027,.032,.048,.034,.008),(.023,.028,.037,.028,.008))
    elif hair == 'bun':
        y,z = (.151,.885) if accessory == 'santa' else (.081,.955)
        oval(.005,y,z+.007,.083,.077,.073,'hair')

    if accessory == 'santa':
        # Fold the cone sideways so its tip drops below the crown.
        rows = []
        for x,y,z,rx,ry in [(0,0,.859,.150,.138),(0,0,.910,.150,.139),
                              (.012,.011,.957,.126,.115),(.043,.016,1.004,.085,.077),
                              (.089,.018,1.027,.055,.057),(.133,.015,1.014,.038,.043),
                              (.158,.010,.977,.017,.020)]:
            rows.append([(x+rx*math.cos(i*math.tau/16),y+ry*math.sin(i*math.tau/16),z)
                         for i in range(16)])
        shell(rows,'santa_red')
        oval(.159,.008,.96,.040,.039,.041,'fur')
        rows = [[(r*.161*math.cos(i*math.tau/20),r*.151*math.sin(i*math.tau/20),z)
                 for i in range(20)] for z,r in ((.847,.99),(.854,1.02),(.884,1.02),(.893,.96))]
        shell(rows,'fur')
    elif accessory == 'reindeer':
        band_radius, band_height = {
            'curly': (.164,.169), 'wave_fade': (.137,.103), 'side_braid': (.142,.108),
        }.get(hair,(.143,.145))
        points=[(band_radius*math.cos(a),.007,.798+band_height*math.sin(a)) for a in
                (math.pi*i/12 for i in range(13))]
        for a,b in zip(points,points[1:]):
            sleeve(a,b,.014,'red')
        for side in (-1,1):
            def twig(coords, widths):
                height = .77*(band_height-.145)
                points=[(side*x,y,z+height) for x,y,z in coords]
                lock(points,widths,[w*.86 for w in widths],'antler')
            twig([(.093,.012,.90),(.111,.013,.969),(.160,.019,1.024),(.173,.019,1.085)],
                 [.017,.021,.017,.006])
            twig([(.113,.014,.964),(.089,.013,1.001),(.091,.013,1.035)],[.016,.013,.005])
            twig([(.155,.018,1.017),(.192,.019,1.041),(.204,.016,1.06)],[.014,.012,.005])

    elif accessory == 'headphones':
        # The bridge follows the crown; the cups sit outside the hair at ear height.
        span = .165 if hair == 'curly' else .146
        top = {'curly':.978, 'short':.911, 'wave_fade':.899, 'swept_quiff':.941, 'side_braid':.911}.get(hair,.946)
        arc = [(span*math.copysign(abs(math.cos(t))**.74,math.cos(t)),-.019,.780+(top-.780)*math.sin(t)**.80)
               for t in (i*math.pi/16 for i in range(17))]
        lock(arc,[.019]*17,[.015]*17,'pine',(0,-1,0))
        for side in (-1,1):
            oval(side*span,-.017,.782,.031,.061,.075,'pine')
            oval(side*(span+.018),-.018,.782,.038,.060,.073,'fur')
