#!/usr/bin/env python3
"""Banque d'herbes : chaque plante modelée en volume dans Blender, puis rendue en tuiles découpées sans lumière
(la couleur seule, aucune ombre peinte). tools/blender/post_herbes.py assemble l'atlas et les maillages.

Usage : OUT=<dossier de rendu> [SPP=24] python3 tools/blender/blend_herbes.py [-- plante...]
        (ou blender -b -P tools/blender/blend_herbes.py -- plante...)
Sorties : OUT/<plante>_<tuile>.png (RVBA) et OUT/<plante>.json (bouts des tiges, en mètres dans la tuile).
Tout est calculé (aucune photo ni scan) et reproductible.
"""
import json, math, os, random, sys

import bpy
from mathutils import Matrix, Vector

OUT = os.environ.get('OUT', '/tmp/herbes')
SPP = int(os.environ.get('SPP', '24'))


def lin(c):
    """Couleur sRGB (0 à 255) vers linéaire, comme l'attend le rendu."""
    return tuple(((v / 255.0) / 12.92 if v <= 10.31475 else (((v / 255.0) + .055) / 1.055) ** 2.4) for v in c)


def mel(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def teinte(c, k):
    return tuple(max(0.0, min(255.0, v * k)) for v in c)


class Forme:
    """Accumule des facettes colorées puis en fait un objet."""

    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def point(self, p, c):
        self.v.append(tuple(p))
        self.c.append(lin(c) + (1.0,))
        return len(self.v) - 1

    def ruban(self, pts, larg, cols, face=Vector((0, -1, 0)), nervure=1.16, torsion=None):
        """Ruban à trois rangs de sommets (bord, nervure claire, bord), tourné vers la caméra."""
        ids = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            s = t.cross(face)
            s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0))
            w = larg[i] * .5 * (torsion[i] if torsion else 1.0)
            ids.append((self.point(p - s * w, teinte(cols[i], .9)), self.point(p + face * w * .35, teinte(cols[i], nervure)),
                        self.point(p + s * w, cols[i])))
        for a, b in zip(ids, ids[1:]):
            self.f.append((a[0], a[1], b[1], b[0]))
            self.f.append((a[1], a[2], b[2], b[1]))

    def poly(self, pts, cols):
        ids = [self.point(p, c) for p, c in zip(pts, cols)]
        self.f.append(tuple(ids))

    def eventail(self, centre, cc, bord, cols):
        """Surface en éventail autour d'un centre (pétale, feuille)."""
        c = self.point(centre, cc)
        ids = [self.point(p, k) for p, k in zip(bord, cols)]
        for a, b in zip(ids, ids[1:]):
            self.f.append((c, a, b))

    def objet(self, nom):
        me = bpy.data.meshes.new(nom)
        me.from_pydata(self.v, [], self.f)
        col = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(self.c):
            col.data[i].color = c
        me.materials.append(matiere())
        ob = bpy.data.objects.new(nom, me)
        bpy.context.collection.objects.link(ob)
        return ob


def matiere():
    """Émission de la couleur du sommet : le rendu est l'albédo, sans lumière ni ombre."""
    m = bpy.data.materials.get('albedo')
    if m:
        return m
    m = bpy.data.materials.new('albedo')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    a = nt.nodes.new('ShaderNodeAttribute')
    a.attribute_name = 'col'
    e = nt.nodes.new('ShaderNodeEmission')
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(a.outputs['Color'], e.inputs['Color'])
    nt.links.new(e.outputs['Emission'], o.inputs['Surface'])
    return m


def scene_vide():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SPP
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.cycles.transparent_max_bounces = 0
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    return sc


def rendre(sc, chemin, larg, haut, px, dessus=False):
    """Vue orthographique : de face (x de -larg/2 à larg/2, z de 0 à haut) ou de dessus (centrée)."""
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    cam.ortho_scale = max(larg, haut)
    ob = bpy.data.objects.new('cam', cam)
    bpy.context.collection.objects.link(ob)
    if dessus:
        ob.location = (0, 0, 5)
        ob.rotation_euler = (0, 0, 0)
    else:
        ob.location = (0, -5, haut / 2)
        ob.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y = px
    sc.render.filepath = chemin
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ oyats

def brin(F, r, base, az, ouvert, courbe, long_, larg, cols, n=14, large_max=9.0):
    """Feuille étroite arquée : part presque droite, se courbe vers sa pointe."""
    p = Vector(base)
    pts, ws, cs, tor = [], [], [], []
    ph = r.uniform(0, 6.28)
    for i in range(n + 1):
        s = i / n
        th = ouvert + courbe * s ** 2.2
        d = Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)))
        pts.append(p.copy())
        ws.append(larg * (1.0 - s ** 2.4) * min(1.0, .45 + s * 5) + .0009)
        c = mel(cols[0], cols[1], s / .35)
        c = mel(c, cols[2], (s - .62) / .38)
        tache = .86 + .28 * abs(math.sin(ph + s * 23.0)) if r.random() < .25 else 1.0
        cs.append(teinte(c, tache))
        tor.append(.55 + .45 * abs(math.cos(ph + s * 4.0)))
        p += d * (long_ / n)
    F.ruban(pts, ws, cs, torsion=tor)
    return pts


def epi(F, r, base, az, haut, penche, col):
    """Tige et panicule dense et pâle, faite d'épillets dressés."""
    p = Vector(base)
    pts = []
    for i in range(13):
        s = i / 12
        th = penche * s * s
        pts.append(p.copy())
        p += Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th))) * (haut / 12)
    F.ruban(pts, [.0055] * 13, [mel((92, 102, 62), (156, 138, 90), i / 12) for i in range(13)], nervure=1.06)
    axe = (pts[-1] - pts[-2]).normalized()
    haut_epi = r.uniform(.17, .23)
    for k in range(150):
        t = k / 150
        o = pts[-1] + axe * (t * haut_epi) + Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * .007 * (1 - .7 * t)
        a = r.uniform(0, 6.28)
        d = (axe + Vector((math.cos(a), math.sin(a), 0)) * r.uniform(.12, .38)).normalized()
        c = teinte(col, r.uniform(.82, 1.14))
        F.ruban([o, o + d * .012, o + d * .026], [.0042, .0046, .0008], [teinte(c, .88), c, teinte(c, 1.1)])


OYAT_AGES = [  # pied, milieu, pointe sèche
    [(170, 156, 108), (126, 146, 102), (188, 180, 128)],
    [(182, 158, 102), (146, 154, 102), (208, 186, 128)],
    [(178, 146, 88), (178, 156, 98), (216, 190, 128)],
]


def oyats(nom):
    infos = {}
    # trois bandes de feuilles (jeune, mêlée, sèche) : 46 cm sur 1 m
    for k in range(3):
        sc = scene_vide()
        r = random.Random(100 + k)
        F = Forme()
        for i in range(34):
            cols = OYAT_AGES[min(2, max(0, k + (1 if r.random() < .22 else 0) - (1 if r.random() < .15 else 0)))]
            base = (r.uniform(-.045, .045), r.uniform(-.05, .05), -.01)
            ouvert = r.uniform(.01, .12)
            # les feuilles très courbées retombent surtout vers l'avant ou l'arrière, pour tenir dans la bande
            if r.random() < .65:
                az, courbe = r.choice((0.0, math.pi)) + r.uniform(-.8, .8), r.uniform(.15, .8)
            else:
                az, courbe = r.choice((0.0, math.pi)) + r.choice((-1, 1)) * r.uniform(.9, 1.35), r.uniform(1.0, 1.9)
            brin(F, r, base, az, ouvert, courbe, r.uniform(.6, 1.04), r.uniform(.0095, .0135), cols)
        F.objet('brins')
        rendre(sc, "%s/%s_s%d.png" % (OUT, nom, k), .46, 1.0, (392, 852))
    # hampes à épis pâles
    sc = scene_vide()
    r = random.Random(140)
    F = Forme()
    for x, h in ((-.07, .69), (.015, .74), (.085, .62)):
        epi(F, r, (x * .4, r.uniform(-.02, .02), 0), 0.0 if x > 0 else math.pi, h, r.uniform(.06, .16), (198, 172, 116))
    for i in range(7):
        brin(F, r, (r.uniform(-.03, .03), 0, 0), r.choice((0.0, math.pi)), r.uniform(.03, .16), r.uniform(.1, .4), r.uniform(.3, .55), .007, OYAT_AGES[0])
    F.objet('epis')
    rendre(sc, '%s/%s_epi.png' % (OUT, nom), .46, 1.0, (392, 852))
    # motte entière (loin et Low), deux âges
    for k in range(2):
        sc = scene_vide()
        r = random.Random(160 + k)
        F = Forme()
        for i in range(190):
            cols = OYAT_AGES[min(2, k + (1 if r.random() < .3 else 0))]
            a = r.uniform(0, 6.28)
            d = r.uniform(0, .11)
            ouvert = r.uniform(.02, .3)
            courbe = r.uniform(.2, .8) if r.random() < .5 else r.uniform(1.0, 2.1)
            brin(F, r, (d * math.cos(a), d * math.sin(a), -.01), a + r.uniform(-.4, .4), ouvert, courbe, r.uniform(.45, .94), r.uniform(.012, .017), cols, n=10)
        for i in range(3):
            a = r.uniform(0, 6.28)
            epi(F, r, (.05 * math.cos(a), .05 * math.sin(a), 0), a, r.uniform(.6, .75), r.uniform(.1, .3), (198, 172, 116))
        F.objet('motte')
        rendre(sc, '%s/%s_motte%d.png' % (OUT, nom, k), 1.0, 1.0, (512, 512))
    return infos


# ------------------------------------------------------------------ coquelicots

ROUGE = (180, 18, 12)


def petale(F, r, centre, angle, ouverture, rayon, col, z0, froisse=1.0):
    """Pétale rond et froissé vu de dessus : tache noire au pied, veines, bord irrégulier."""
    anneaux = [0.0, .18, .34, .55, .78, 1.0]
    n = 26
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    rangs = []
    for ri, q in enumerate(anneaux):
        rang = []
        for i in range(n + 1):
            u = i / n * 2 - 1
            a = angle + u * ouverture
            bord = 1.0 - .16 * abs(u) ** 2.4 + froisse * (.05 * math.sin(u * 9 + ph[0]) + .03 * math.sin(u * 21 + ph[1]))
            d = rayon * q * bord
            z = z0 + rayon * (.28 * q * q + froisse * .07 * q * math.sin(u * 8 + ph[2]) + froisse * .03 * math.sin(q * 11 + u * 5 + ph[3]))
            p = Vector((centre[0] + d * math.cos(a), centre[1] + d * math.sin(a), centre[2] + z))
            veine = 1.0 + .09 * math.sin(u * 27 + ph[1]) * (1 - q * .5) + .05 * math.sin(u * 8 + q * 9 + ph[2])
            if q <= .19:
                c = (26, 8, 18)
            elif q <= .35:
                c = mel((46, 8, 20), (158, 14, 14), (q - .18) / .17 + .25 * math.sin(u * 13 + ph[3]))
            else:
                c = mel((176, 18, 14), col, (q - .34) / .4)
                c = mel(c, teinte(col, 1.16), (q - .8) / .2)
            rang.append(F.point(p, teinte(c, veine)))
        rangs.append(rang)
    for a, b in zip(rangs, rangs[1:]):
        for i in range(n):
            F.f.append((a[i], a[i + 1], b[i + 1], b[i]))


def coeur(F, r, centre, rayon, etamines=True):
    """Ovaire sombre, rayons du stigmate et couronne d'étamines noires."""
    z = centre[2]
    bord = [Vector((centre[0] + rayon * math.cos(i / 16 * 6.283), centre[1] + rayon * math.sin(i / 16 * 6.283), z)) for i in range(17)]
    F.eventail(Vector((centre[0], centre[1], z + rayon * .55)), (70, 78, 48), bord, [(40, 44, 30)] * 17)
    for i in range(9):
        a = i / 9 * 6.283 + .2
        o = Vector((centre[0], centre[1], z + rayon * .62))
        F.ruban([o, o + Vector((math.cos(a), math.sin(a), 0)) * rayon * .8], [rayon * .16, rayon * .06],
                [(132, 110, 132), (96, 78, 100)], face=Vector((0, 0, 1)))
    if not etamines:
        return
    for i in range(70):
        a = r.uniform(0, 6.283)
        d = rayon * r.uniform(1.15, 2.1)
        o = Vector((centre[0] + d * math.cos(a), centre[1] + d * math.sin(a), z + rayon * .5 + r.uniform(0, rayon * .4)))
        e = rayon * .16
        F.poly([o + Vector((math.cos(k / 6 * 6.283), math.sin(k / 6 * 6.283), 0)) * e for k in range(6)], [(34, 14, 38)] * 6)


def feuille_lobee(F, r, base, az, long_, col):
    """Feuille découpée du pied (pennatifide)."""
    axe, cote = [], []
    p = Vector(base)
    for i in range(15):
        s = i / 14
        th = .35 + 1.0 * s
        axe.append(p.copy())
        p += Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th) * .8)) * (long_ / 14)
    F.ruban(axe, [.0038 * (1 - s / 16) for s in range(15)], [teinte(col, 1.18)] * 15)
    for i in range(2, 13, 2):
        t = (axe[i + 1] - axe[i - 1]).normalized()
        s = t.cross(Vector((0, -1, 0))).normalized()
        for sens in (-1, 1):
            lobe = long_ * .17 * math.sin(math.pi * (i + 1) / 15) * r.uniform(.6, 1.15)
            d = (s * sens + t * .9).normalized()
            F.ruban([axe[i], axe[i] + d * lobe * .55, axe[i] + d * lobe], [lobe * .42, lobe * .3, lobe * .04],
                    [col, teinte(col, r.uniform(.9, 1.1)), teinte(col, 1.1)])
    F.ruban([axe[-2], axe[-1] + (axe[-1] - axe[-2]) * 1.6], [.014, .002], [col, teinte(col, 1.1)])


def tige(F, r, base, az, haut, penche, courbure, larg=.0048):
    """Tige grêle et velue ; renvoie son bout et sa direction."""
    p = Vector(base)
    pts = []
    ph = r.uniform(0, 6.28)
    for i in range(17):
        s = i / 16
        th = penche + courbure * s ** 2 + .07 * math.sin(s * 9 + ph)
        pts.append(p.copy())
        p += Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th))) * (haut / 16)
    col = (74, 98, 50)
    F.ruban(pts, [larg * (1 - .25 * i / 16) for i in range(17)], [mel((104, 92, 54), col, i / 6) for i in range(17)], nervure=1.18)
    for i in range(46):
        k = r.randrange(2, 16)
        o = pts[k].lerp(pts[k - 1], r.random())
        d = Vector((r.choice((-1, 1)), 0, r.uniform(-.1, .5))).normalized()
        F.ruban([o, o + d * .0062], [.0007, .0004], [(128, 142, 94)] * 2)
    return pts[-1], (pts[-1] - pts[-2]).normalized()


def bouton(F, r, o, long_, larg, axe):
    """Bouton ovale et velu, penché."""
    s = axe.cross(Vector((0, -1, 0)))
    s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0))
    bord = []
    for i in range(21):
        a = i / 20 * 6.283
        bord.append(o + axe * (math.cos(a) * long_ / 2 + long_ / 2) + s * (math.sin(a) * larg / 2))
    F.eventail(o + axe * long_ / 2 + Vector((0, -larg * .4, 0)), (106, 126, 66), bord, [(56, 76, 40)] * 21)
    F.ruban([o, o + axe * long_], [.0012, .0012], [(190, 60, 40), (120, 140, 90)], face=Vector((0, -1, 0)))
    for i in range(40):
        k = r.randrange(0, 20)
        d = (bord[k] - (o + axe * long_ / 2)).normalized()
        F.ruban([bord[k], bord[k] + d * .005], [.0006, .0003], [(142, 154, 104)] * 2)


def capsule(F, r, o, long_, larg, axe):
    """Capsule en urne et sa couronne (fleur fanée)."""
    s = axe.cross(Vector((0, -1, 0)))
    s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0))
    gauche, droite = [], []
    for i in range(9):
        t = i / 8
        w = larg / 2 * (.35 + .65 * math.sin(math.pi * min(1.0, t * .62 + .06)) ** .7)
        gauche.append(o + axe * long_ * t - s * w)
        droite.append(o + axe * long_ * t + s * w)
    for i in range(8):
        F.poly([gauche[i], droite[i], droite[i + 1], gauche[i + 1]],
               [(66, 78, 44), (94, 106, 60), (104, 114, 66), (72, 84, 48)])
    haut_ = o + axe * long_
    bord = [haut_ + s * (math.cos(i / 24 * 6.283) * larg * .6) + axe * (math.sin(i / 24 * 6.283) * larg * .17 * (1.2 if i % 3 == 0 else .85))
            for i in range(25)]
    F.eventail(haut_ + Vector((0, -.001, larg * .04)), (142, 116, 104), bord, [(100, 82, 70)] * 25)


def coupe(F, r, o, haut, larg, ferme=.5):
    """Fleur mi-ouverte vue de côté : pétales froissés en coupe, pied arrondi."""
    for k, (dx, dy, e) in enumerate(((-.16, .004, .9), (.17, .002, .92), (0.0, -.003, 1.0))):
        rangs = []
        ph = r.uniform(0, 6.28)
        for rang, (t, le) in enumerate(((0.0, .16), (.34, .4), (1.0, .5))):
            ids = []
            for i in range(23):
                u = i / 22 * 2 - 1
                z = haut * e * (.88 + .12 * math.cos(u * 2.4) + .06 * math.sin(u * 11 + ph)) * (1 - .35 * abs(u) ** 5)
                x = larg * (dx * t + u * le * (1.0 - .3 * ferme * abs(u) * t))
                p = o + Vector((x, dy, z * t + haut * .09 * u * u * (1 - t)))
                c = (70, 8, 18) if rang == 0 else teinte(ROUGE, (.72 if rang == 1 else 1.04) + .1 * math.sin(u * 17 + ph) - .036 * k)
                ids.append(F.point(p, c))
            rangs.append(ids)
        for a_, b_ in zip(rangs, rangs[1:]):
            for i in range(22):
                F.f.append((a_[i], a_[i + 1], b_[i + 1], b_[i]))


def coquelicots(nom):
    infos = {'tiges': []}
    # deux touffes de tiges (30 cm sur 60) ; les fleurs sont posées au bout par les maillages
    for k in range(2):
        sc = scene_vide()
        r = random.Random(800 + k)
        F = Forme()
        bouts = []
        for i in range(3):
            x = (i - 1) * .034 + r.uniform(-.01, .01)
            az = 0.0 if x > 0 else math.pi
            haut = (.54, .4, .47)[(i + k) % 3] + r.uniform(-.03, .03)
            b, d = tige(F, r, (x, r.uniform(-.02, .02), -.005), az, haut, r.uniform(.02, .15), r.uniform(-.05, .16))
            bouts.append((round(b.x, 4), round(b.z, 4)))
        for i in range(9):
            feuille_lobee(F, r, (r.uniform(-.035, .035), r.uniform(-.03, .03), .0), r.choice((0.0, math.pi)) + r.uniform(-.6, .6),
                          r.uniform(.09, .17), teinte((70, 98, 50), r.uniform(.88, 1.16)))
        F.objet('tiges')
        rendre(sc, '%s/%s_tiges%d.png' % (OUT, nom, k), .30, .60, (384, 768))
        infos['tiges'].append(bouts)
    # fleurs vues de dessus : deux ouvertes, une fanée (12 cm)
    for nom_f, graine, fane in (('fleur0', 821, False), ('fleur1', 822, False), ('fanee', 823, True)):
        sc = scene_vide()
        r = random.Random(graine)
        F = Forme()
        rayon = .055
        a0 = r.uniform(0, 1.5)
        if not fane:
            col = ROUGE if graine == 821 else (196, 34, 12)
            for k in (0, 2):
                petale(F, r, (0, 0, 0), a0 + k * math.pi / 2, math.radians(r.uniform(66, 74)), rayon * r.uniform(.98, 1.06), col, .001 * k)
            for k in (1, 3):
                petale(F, r, (0, 0, 0), a0 + k * math.pi / 2, math.radians(r.uniform(56, 66)), rayon * r.uniform(.86, .96), teinte(col, 1.05), .005 + .001 * k)
            coeur(F, r, (0, 0, .016), rayon * .17)
        else:
            for k in (0, 1, 2):
                petale(F, r, (0, 0, -.004 * k), a0 + k * 2.3 + r.uniform(-.3, .3), math.radians(r.uniform(26, 40)),
                       rayon * r.uniform(.6, 1.0), (150, 44, 32), .001 * k, froisse=2.4)
            coeur(F, r, (0, 0, .016), rayon * .24, etamines=False)
        F.objet(nom_f)
        rendre(sc, '%s/%s_%s.png' % (OUT, nom, nom_f), .14, .14, (256, 256), dessus=True)
    # bouton penché, capsule et coupe, vus de côté (le pied de la tuile est le bout de la tige)
    for nom_f, graine in (('bouton', 831), ('capsule', 832), ('coupe', 833)):
        sc = scene_vide()
        r = random.Random(graine)
        F = Forme()
        if nom_f == 'bouton':
            crosse = [Vector((-.006, 0, 0)), Vector((-.005, 0, .034)), Vector((0, 0, .055)), Vector((.006, 0, .058)), Vector((.01, 0, .05))]
            F.ruban(crosse, [.0036] * 5, [(74, 98, 50)] * 5)
            bouton(F, r, crosse[-1], .034, .022, Vector((.22, 0, -1)).normalized())
        elif nom_f == 'capsule':
            F.ruban([Vector((0, 0, 0)), Vector((0, 0, .022))], [.004] * 2, [(82, 100, 56)] * 2)
            capsule(F, r, Vector((0, 0, .02)), .042, .028, Vector((0, 0, 1)))
        else:
            coupe(F, r, Vector((0, 0, .004)), .066, .051)
        F.objet(nom_f)
        rendre(sc, '%s/%s_%s.png' % (OUT, nom, nom_f), .07, .098, (160, 224))
    # touffe entière (loin et Low) : 60 cm sur 60
    sc = scene_vide()
    r = random.Random(840)
    F = Forme()
    for i in range(11):
        a = r.uniform(0, 6.28)
        d = r.uniform(0, .09)
        b, dr = tige(F, r, (d * math.cos(a), d * math.sin(a), 0), a, r.uniform(.3, .52), r.uniform(.05, .35), r.uniform(-.05, .25), larg=.0062)
        if i < 7:
            coupe(F, r, b - Vector((0, .004 * i, .012)), r.uniform(.05, .075), r.uniform(.085, .11), ferme=r.uniform(0, .4))
            coeur(F, r, (b.x, b.y - .02, b.z + .02), .008, etamines=False)
        else:
            bouton(F, r, b, .036, .024, Vector((math.cos(a) * .3, 0, -1)).normalized())
    for i in range(22):
        feuille_lobee(F, r, (r.uniform(-.09, .09), r.uniform(-.06, .06), 0), r.uniform(0, 6.28), r.uniform(.1, .18),
                      teinte((70, 98, 50), r.uniform(.88, 1.16)))
    F.objet('touffe')
    rendre(sc, '%s/%s_loin.png' % (OUT, nom), .60, .60, (384, 384))
    return infos


PLANTES = {'oyats': oyats, 'coquelicots': coquelicots}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    for nom in argv or list(PLANTES):
        infos = PLANTES[nom](nom)
        with open('%s/%s.json' % (OUT, nom), 'w') as f:
            json.dump(infos, f)
        print('RENDU', nom)


if __name__ == '__main__':
    main()
