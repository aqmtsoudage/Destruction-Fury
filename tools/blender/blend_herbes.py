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


# ------------------------------------------------------------------ outils communs aux dix autres plantes

DEVANT = Vector((0, -1, 0))


class Planche:
    """Une plante : chaque tuile est une petite scène ; les dimensions (m) sont gardées pour les maillages."""

    def __init__(self, nom):
        self.nom, self.infos = nom, {'dim': {}}

    def tuile(self, t, larg, haut, graine, dessin, px=900, dessus=False):
        sc = scene_vide()
        F, r = Forme(), random.Random(graine)
        x = dessin(F, r)
        F.objet(t)
        k = px / max(larg, haut)
        rendre(sc, '%s/%s_%s.png' % (OUT, self.nom, t), larg, haut, (round(larg * k), round(haut * k)), dessus)
        self.infos['dim'][t] = (larg, haut)
        return x


def vers(az, th):
    return Vector((math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)))


def arc(base, az, th0, th1, long_, roulis=0.0, pas=40, exp=1.5):
    """Surface courbe : place(u, s) où s suit la feuille (0 à 1) et u s'en écarte (m). roulis : la tourne vers la caméra."""
    pts, cot = [], []
    p = Vector(base)
    for i in range(pas + 1):
        d = vers(az, th0 + (th1 - th0) * (i / pas) ** exp)
        c = Vector((-math.sin(az), math.cos(az), 0))
        pts.append(p.copy())
        cot.append((Matrix.Rotation(roulis, 3, d) @ c).normalized())
        p += d * (long_ / pas)

    def place(u, s):
        q = max(0.0, min(1.0, s)) * pas
        i = min(int(q), pas - 1)
        return pts[i].lerp(pts[i + 1], q - i) + cot[i].lerp(cot[i + 1], q - i) * u
    return place


def droit(long_, x0=0.0):
    """Feuille à plat, debout face à la caméra (tuile d'une feuille seule)."""
    return lambda u, s: Vector((x0 + u, 0, s * long_))


def lame(F, place, demi, col, n=40, m=8, trou=None):
    """Feuille pleine : demi(s) demi-largeur (m), col(u, s) couleur, trou(u, s) vrai là où elle est déchirée."""
    g = [[F.point(place((j / m * 2 - 1) * demi(i / n), i / n), col(j / m * 2 - 1, i / n)) for j in range(m + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(m):
            if not (trou and trou((j + .5) / m * 2 - 1, (i + .5) / n)):
                F.f.append((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]))


def ovale(F, o, d, long_, larg, c0, c1, face=DEVANT, n=6):
    """Petite feuille, pétale ou grain : ruban ovale."""
    pts = [o + d * (long_ * i / n) for i in range(n + 1)]
    F.ruban(pts, [larg * max(.06, math.sin(math.pi * min(.97, .06 + .9 * i / n)) ** .7) for i in range(n + 1)],
            [mel(c0, c1, i / n) for i in range(n + 1)], face=face)


def epillets(F, r, o, axe, long_, n, ecart, taille, col, serre=.5):
    """Panicule : épillets dressés le long d'un axe ; ecart est leur débord (m), plus fort au milieu."""
    for k in range(n):
        t = (k + r.random()) / n
        a = r.uniform(0, 6.283)
        h = Vector((math.cos(a), math.sin(a), 0))
        q = o + axe * (t * long_) + h * (ecart * r.random() * (1 - t) ** serre)
        ovale(F, q, (axe + h * .45).normalized(), taille * r.uniform(.7, 1.2), taille * .3, teinte(col, r.uniform(.78, .95)), teinte(col, r.uniform(.95, 1.18)), n=3)


def fil(F, r, base, az, penche, courbe, haut, larg, c0, c1, n=14):
    """Tige simple ; renvoie son bout et sa direction."""
    p = Vector(base)
    pts = []
    for i in range(n + 1):
        pts.append(p.copy())
        p += vers(az, penche + courbe * (i / n) ** 2) * (haut / n)
    F.ruban(pts, [larg * (1 - .35 * i / n) for i in range(n + 1)], [mel(c0, c1, i / n) for i in range(n + 1)], nervure=1.1)
    return pts[-1], (pts[-1] - pts[-2]).normalized()


def serre(r, etal):
    """Écart du pied : serré au milieu, aucun brin isolé au bord."""
    return max(-1.5, min(1.5, r.gauss(0, 1))) * etal * r.uniform(.85, 1)


def cote_az(r, large=.8):
    return r.choice((0.0, math.pi)) + r.uniform(-large, large)


# ------------------------------------------------------------------ herbes hautes

VERTES = [[(150, 146, 84), (84, 116, 46), (132, 138, 66)], [(140, 134, 78), (68, 102, 42), (112, 126, 58)],
          [(160, 146, 86), (106, 124, 54), (178, 160, 92)]]
PAILLES = [[(176, 142, 82), (206, 172, 104), (226, 198, 132)], [(160, 124, 70), (190, 154, 90), (212, 180, 116)],
           [(150, 138, 82), (184, 168, 98), (220, 194, 124)]]


def cassee(F, r, base, az, haut, col):
    """Tige sèche pliée net, dont le haut retombe."""
    p = Vector(base)
    c = haut * r.uniform(.4, .7)
    m = p + vers(az, r.uniform(.02, .2)) * c
    b = m + vers(az, r.uniform(1.5, 2.3)) * (haut - c) * .8
    F.ruban([p, p.lerp(m, .5), m, m.lerp(b, .5), b], [.0042, .004, .0036, .003, .001], [teinte(col, .85), col, teinte(col, .8), col, teinte(col, 1.1)])


def herbe(nom, pal, graine, seche):
    P = Planche(nom)
    epi_c = (206, 178, 116) if seche else (158, 148, 92)

    def touffe(F, r, nb, etal, haut, larg, epis, k):
        for i in range(nb):
            cols = pal[min(2, max(0, k + r.choice((-1, 0, 0, 1))))]
            o = (serre(r, etal), r.uniform(-.05, .05), -.01)
            court = r.random() < .6
            brin(F, r, o, cote_az(r, .9 if court else 1.4), r.uniform(.01, .2), r.uniform(.15, .8) if court else r.uniform(.9, 1.9),
                 haut * r.uniform(.5, 1.0), larg * r.uniform(.75, 1.25), cols)
        for i in range(epis):
            b, d = fil(F, r, (r.gauss(0, etal), 0, 0), cote_az(r), r.uniform(.01, .12), r.uniform(.02, .3), haut * r.uniform(.72, .9), .0034, pal[k][0], epi_c)
            epillets(F, r, b, d, haut * r.uniform(.13, .2), 60, .013, .013, teinte(epi_c, r.uniform(.9, 1.1)))
        if seche:
            for i in range(nb // 9):
                cassee(F, r, (r.gauss(0, etal), 0, 0), cote_az(r), haut * r.uniform(.5, .9), pal[k][1])
    for k in range(3):
        P.tuile('s%d' % k, .42, .86, graine + k, lambda F, r: touffe(F, r, 38, .032, .86, .0075, 1 if k == 2 else 0, k))
    P.tuile('epi', .42, .86, graine + 5, lambda F, r: touffe(F, r, 9, .028, .84, .006, 6, 0))
    for k in range(2):
        P.tuile('loin%d' % k, .96, .84, graine + 8 + k, lambda F, r: touffe(F, r, 210, .11, .76, .0105, 9, k), px=600)
    return P.infos


def herbe_haute(nom):
    return herbe(nom, VERTES, 200, False)


def herbe_seche(nom):
    return herbe(nom, PAILLES, 300, True)


# ------------------------------------------------------------------ blé mûr

def epi_ble(F, r, o, axe, az, long_, col):
    """Épi lourd qui se courbe : deux rangs de grains, un rang de face, barbes fines."""
    n = 11
    p = Vector(o)
    th = math.acos(max(-1, min(1, axe.z)))
    for i in range(n):
        d = vers(az, th + .05 * i)
        c = d.cross(DEVANT).normalized()
        w = .0105 * (1 - .45 * (i / n) ** 2)
        for sens in (-1, 1, 0):
            g = teinte(col, r.uniform(.84, 1.12) * (1.08 if sens == 0 else .94))
            e = (d + c * sens * .42).normalized()
            q = p + c * sens * w * .42 + DEVANT * (.004 if sens == 0 else 0)
            ovale(F, q, e, long_ / n * 1.9, w, teinte(g, .78), teinte(g, 1.1), n=4)
            if sens:
                F.ruban([q + e * .008, q + e * r.uniform(.045, .075)], [.0011, .0004], [teinte(col, 1.04), teinte(col, 1.2)])
        p += d * (long_ / n)


def ble(nom):
    P = Planche(nom)
    ors = [(212, 168, 88), (224, 184, 104), (196, 158, 84), (188, 168, 92)]

    def gerbe(F, r, nb, etal, k, gros=1.0):
        for i in range(nb):
            az = cote_az(r, 1.0)
            h = r.uniform(.66, .82)
            c = teinte(ors[min(3, max(0, k + r.choice((-1, 0, 0, 1))))], r.uniform(.92, 1.06))
            b, d = fil(F, r, (serre(r, etal), r.uniform(-.04, .04), 0), az, r.uniform(0, .07), r.uniform(.05, .55), h, .0042 * gros, teinte(c, .74), c)
            epi_ble(F, r, b, d, az, r.uniform(.075, .1), c)
            if r.random() < .8:
                brin(F, r, (serre(r, etal), 0, h * r.uniform(.05, .5)), cote_az(r, 1.2), r.uniform(.1, .5), r.uniform(1.2, 2.3), r.uniform(.16, .32),
                     .007 * gros, [teinte(c, .8), teinte(c, .92), teinte(c, 1.08)])
    for k in range(4):
        P.tuile('s%d' % k, .44, .94, 420 + k, lambda F, r: gerbe(F, r, 13, .05, k))
    for k in range(2):
        P.tuile('loin%d' % k, .76, .94, 430 + k, lambda F, r: gerbe(F, r, 46, .12, k, 1.5), px=640)
    return P.infos


# ------------------------------------------------------------------ roseaux

ROSEAU = [[(150, 138, 84), (88, 112, 56), (146, 142, 80)], [(160, 138, 82), (110, 124, 62), (188, 164, 98)]]


def quenouille(F, r, base, az, haut):
    b, d = fil(F, r, base, az, r.uniform(0, .05), r.uniform(0, .05), haut, .008, (128, 130, 74), (136, 128, 76))
    n = 14
    pts = [b + d * (.17 * i / n) for i in range(n + 1)]
    F.ruban(pts, [.027 * min(1.0, .5 + 3 * min(i, n - i) / n) for i in range(n + 1)], [teinte((92, 54, 28), r.uniform(.86, 1.12)) for _ in pts], nervure=1.3)
    for i in range(160):           # velours
        q = pts[0].lerp(pts[-1], r.random()) + Vector((r.uniform(-.0125, .0125), -.012, 0))
        F.ruban([q, q + Vector((0, 0, .006))], [.0016, .0008], [teinte((104, 62, 32), r.uniform(.7, 1.3))] * 2)
    F.ruban([pts[-1], pts[-1] + d * .03, pts[-1] + d * .13], [.006, .007, .001], [(150, 126, 76), (176, 148, 92), (190, 164, 108)])


def roseaux(nom):
    P = Planche(nom)

    def touffe(F, r, nb, etal, k, larg, q):
        for i in range(nb):
            plie = r.random() < .22
            brin(F, r, (serre(r, etal), r.uniform(-.05, .05), -.01), cote_az(r, 1.0), r.uniform(0, .1), r.uniform(.8, 1.7) if plie else r.uniform(.03, .3),
                 r.uniform(.95, 1.78), larg * r.uniform(.8, 1.2), ROSEAU[k if r.random() < .75 else 1 - k], n=20)
        for i in range(q):
            quenouille(F, r, (r.gauss(0, etal * .8), -.03, 0), cote_az(r), r.uniform(1.2, 1.5))
    for k in range(2):
        P.tuile('s%d' % k, .40, 1.80, 500 + k, lambda F, r: touffe(F, r, 17, .05, k, .02, 0), px=1040)
    P.tuile('epi', .40, 1.80, 505, lambda F, r: touffe(F, r, 5, .04, 0, .017, 2), px=1040)
    P.tuile('loin', .80, 1.80, 506, lambda F, r: touffe(F, r, 60, .13, 0, .025, 5), px=1040)
    return P.infos


# ------------------------------------------------------------------ pelouse courte

def trefle(F, r, base, az, haut, taille, face=DEVANT):
    """Feuille de trèfle : trois folioles en cœur, chevron pâle."""
    b, d = fil(F, r, base, az, r.uniform(.05, .5), .2, haut, .0016, (120, 132, 70), (86, 118, 52), n=6)
    u = face.cross(Vector((0, 0, 1)) if abs(face.z) < .9 else Vector((0, 1, 0))).normalized()
    v = face.cross(u).normalized()
    col = teinte((66, 108, 44), r.uniform(.86, 1.16))
    a0 = r.uniform(0, 6.28)
    for k in range(3):
        a = a0 + k * 2.094
        e, c = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        bord = [b + (e * (.5 + .5 * math.cos(q) - .13 * max(0, math.cos(q)) ** 12) + c * .5 * math.sin(q)) * taille for q in [i / 18 * 6.283 for i in range(19)]]
        F.eventail(b + e * taille * .5 + face * .0006, teinte(col, 1.5), bord, [teinte(col, 1.05 if abs(i - 9) > 5 else .84) for i in range(19)])


GAZON = [[(146, 146, 84), (82, 120, 44), (112, 140, 58)], [(150, 142, 82), (96, 128, 48), (146, 148, 72)], [(168, 148, 86), (168, 156, 84), (202, 180, 110)]]


def pelouse(nom):
    """Gazon fourni : une sous-couche de brins courts et serrés, les brins longs devant, du trèfle ; et la touffe pleine vue de dessus."""
    P = Planche(nom)

    def rang(F, r, k):
        sec = (.05, .1, .06, .2)[k]
        for i in range(760):
            fond = i < 420          # sous-couche, derrière
            cols = GAZON[2 if r.random() < sec * (.5 if fond else 1) else r.choice((0, 1))]
            u = r.uniform(-1, 1)
            x = .225 * u * (.72 + .28 * abs(u))
            bord = 1 - .72 * abs(u) ** 3          # bords effilés : aucune carte carrée au pied
            brin(F, r, (x, r.uniform(.01, .05) if fond else r.uniform(-.03, .01), -.006), cote_az(r, 1.3), r.uniform(.02, .4), r.uniform(.1, 1.0 if fond else 1.4),
                 (r.uniform(.035, .085) if fond else r.uniform(.07, .155)) * bord, r.uniform(.0032, .0052), [teinte(c, .88) for c in cols] if fond else cols, n=6)
        for i in range((7, 5, 34, 2)[k]):
            trefle(F, r, (r.uniform(-.2, .2), -.035, 0), cote_az(r), r.uniform(.03, .1), r.uniform(.009, .015), Vector((r.uniform(-.3, .3), -1, .4)).normalized())
        for i in range((0, 0, 4, 0)[k]):
            b, d = fil(F, r, (r.uniform(-.17, .17), -.037, 0), cote_az(r), .1, .1, r.uniform(.09, .125), .0016, (110, 126, 66), (120, 136, 76), n=6)
            for j in range(40):
                e = Vector((r.gauss(0, 1), -abs(r.gauss(0, 1)), r.gauss(.3, 1))).normalized()
                ovale(F, b + e * .003, e, .0065, .002, (196, 184, 160), (232, 228, 214), n=3)
    for k in range(4):
        P.tuile('s%d' % k, .50, .165, 600 + k, lambda F, r: rang(F, r, k), px=1024)

    def dessus(F, r, k):
        n = 2300
        for i in range(n):
            a, d = r.uniform(0, 6.283), .2 * r.random() ** .68
            cols = GAZON[2 if r.random() < .07 else r.choice((0, 1))]
            b, tour = a + r.gauss(0, .5 + 14 * max(0, .15 - d)), r.uniform(-.3, .3)
            f = .8 + .25 * i / n
            o, l = Vector((d * math.cos(a), d * math.sin(a), .03 * i / n)), r.uniform(.008, .0125)
            pts = [o + Vector((math.cos(b + tour * j), math.sin(b + tour * j), .2)) * (l * j) for j in range(5)]
            F.ruban(pts, [.0036, .0044, .0038, .0026, .0006],
                    [teinte(mel(cols[0], cols[1], .35 + j * .4) if j < 3 else mel(cols[1], cols[2], (j - 2) / 2.4), f) for j in range(5)], face=Vector((0, 0, 1)))
        for i in range((16, 60)[k]):
            a, d = r.uniform(0, 6.283), .2 * r.random() ** .5
            trefle(F, r, (d * math.cos(a), d * math.sin(a), .045), a, .015, r.uniform(.009, .015), Vector((0, 0, 1)))
    for k in range(2):
        P.tuile('dessus%d' % k, .50, .50, 610 + k, lambda F, r: dessus(F, r, k), px=768, dessus=True)
    return P.infos


# ------------------------------------------------------------------ maïs vert, maïs sec et chaume

def feuille_mais(F, r, place, larg, sec):
    """Feuille large et gondolée, nervure centrale claire ; sèche : brune, déchirée en lanières."""
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    vert, clair, pointe = ((168, 132, 78), (206, 176, 116), (140, 100, 58)) if sec else ((70, 104, 38), (152, 160, 92), (168, 148, 74))
    dech = [(r.uniform(.25, .9), r.choice((-1, 1)) * r.uniform(.15, .9), r.uniform(.08, .3)) for _ in range(9 if sec else 2)]

    def demi(s):
        return larg / 2 * min(1.0, .62 + 1.6 * s) * max(0.0, 1 - s ** 3.2) ** .9 * (1 + .05 * math.sin(s * 34 + ph[0])) + .0012

    def col(u, s):
        c = mel(vert, pointe, (s - .72) / .28 + .25 * abs(u) ** 3)
        c = mel((clair if sec else (122, 134, 66)), c, s * 7)
        if abs(u) < .13:
            return mel(clair, c, s * .7)
        t = .5 + .5 * math.sin(s * 13 + u * 3 + ph[1]) * math.sin(s * 29 + ph[2])
        c = mel(c, teinte(pointe, .9), (.5 if sec else .16) * t ** 3)
        return teinte(c, (1.0 + .07 * math.sin(u * 40)) * (1.07 if u > 0 else .94))

    def trou(u, s):
        # déchirures en fuseau le long des nervures, bord rongé
        for s0, u0, l in dech:
            t = (s - s0) / l
            if 0 < t < 1 and abs(u - u0 - .05 * math.sin(s * 60 + ph[2])) < (.15 if sec else .07) * math.sin(math.pi * t ** 1.6):
                return True
        ronge = max(0.0, math.sin(s * 31 + ph[3] + (2 if u > 0 else 0)) * .6 + math.sin(s * 83 + ph[2]) * .4 - (.1 if sec else .7))
        return s > .08 and abs(u) > 1 - ronge * (.55 if sec else .3)
    lame(F, place, demi, col, n=150, m=36, trou=trou)


def tige_mais(F, r, haut, sec, x0=0.0, y0=0.0, k=1.0):
    """Tige à nœuds, gaines, épi dans ses spathes et panicule."""
    c0, c1 = ((158, 122, 70), (196, 162, 100)) if sec else ((104, 116, 52), (122, 138, 64))
    n = 30
    pts = [Vector((x0 + .006 * math.sin(i * .5), y0, haut * i / n)) for i in range(n + 1)]
    F.ruban(pts, [k * (.032 - .017 * i / n) * (1.22 if i % 4 == 0 else 1) for i in range(n + 1)], [teinte(mel(c0, c1, i / n), .78 if i % 4 == 0 else 1) for i in range(n + 1)])
    # épi
    o, d = Vector((x0 + .016, y0 - .03, haut * .46)), Vector((.26, 0, 1)).normalized()
    sp = (206, 176, 118) if sec else (122, 144, 66)
    for i in range(5):
        e = (d + Vector((.07 * (i - 2), 0, 0))).normalized()
        ovale(F, o + DEVANT * .003 * (2 - abs(i - 2)), e, .25 * r.uniform(.88, 1.06), .05, teinte(sp, .88), teinte(sp, r.uniform(1.0, 1.16)), n=10)
    for i in range(36):
        q = o + d * .225 + Vector((r.uniform(-.008, .008), -.012, 0))
        a = r.uniform(-.9, .9)
        F.ruban([q, q + Vector((math.sin(a) * .03, 0, .03)), q + Vector((math.sin(a) * .05 + .01, 0, .004))], [.0022, .0018, .0008], [(128, 74, 38), (150, 92, 48), (104, 60, 34)])
    # panicule
    pc = (194, 158, 98) if sec else (196, 166, 92)
    for i in range(11):
        a = r.uniform(-.62, .62) if i else 0.0
        o = pts[-1] - Vector((0, 0, .05 * r.random()))
        b = [o + Vector((math.sin(a) * t + .25 * a * t * t, 0, math.cos(a) * t - .5 * abs(a) * t * t)) * .29 for t in [j / 9 for j in range(10)]]
        F.ruban(b, [.004] * 10, [pc] * 10)
        for j in range(26):
            q = b[1 + j % 8].lerp(b[2 + j % 8], r.random())
            e = ((b[-1] - b[0]).normalized() + Vector((r.uniform(-.8, .8), 0, r.uniform(-.5, .2)))).normalized()
            ovale(F, q, e, .017, .0055, teinte(pc, r.uniform(.76, .95)), teinte(pc, r.uniform(1, 1.16)), n=3)


def pied_mais(F, r, sec, haut):
    tige_mais(F, r, haut, sec, k=1.2)
    for i in range(11):
        z = haut * (.1 + .8 * i / 10)
        az = (0 if i % 2 else math.pi) + r.uniform(-.7, .7)
        l = r.uniform(.6, .82) * (1 - .35 * abs(i / 10 - .5))
        feuille_mais(F, r, arc((0, r.uniform(-.03, .03), z), az, r.uniform(.2, .5), r.uniform(2.3, 2.9) if sec else r.uniform(1.6, 2.3), l, roulis=r.choice((-1, 1)) * r.uniform(.6, 1.1)), .1, sec)


def mais(nom, sec=False):
    P = Planche(nom)
    g = 750 if sec else 700
    P.tuile('tige', .44, 2.30, g, lambda F, r: tige_mais(F, r, 2.02, sec), px=1040)
    for k in range(3):
        P.tuile('feuille%d' % k, .12, .84, g + 1 + k, lambda F, r: feuille_mais(F, r, droit(.84), .104, sec), px=1040)
    P.tuile('loin', 1.20, 2.30, g + 5, lambda F, r: pied_mais(F, r, sec, 2.0), px=1040)
    if sec:
        def chaume(F, r):
            for i in range(4):
                x, h = -.16 + .11 * i + r.uniform(-.02, .02), r.uniform(.17, .29)
                inc = r.uniform(-.2, .2)
                pts = [Vector((x + inc * t * h, 0, t * h)) for t in (0, .3, .34, .38, .7, 1)]
                c = teinte((196, 160, 98), r.uniform(.84, 1.08))
                F.ruban(pts, [.03, .026, .032, .026, .024, .023], [teinte(c, .74), c, teinte(c, .7), c, c, teinte(c, 1.16)])
                F.poly([pts[-1] + Vector((math.cos(a) * .0115, -.004, math.sin(a) * .005)) for a in [j * .785 for j in range(8)]], [(226, 204, 152)] * 8)
                for j in range(3):
                    feuille_mais(F, r, arc((x, -.01, h * r.uniform(.05, .8)), cote_az(r, .5), r.uniform(.3, .8), r.uniform(1.8, 2.8), r.uniform(.1, .24), roulis=r.uniform(.5, 1.1)), .034, True)
            for i in range(22):
                brin(F, r, (r.uniform(-.22, .22), -.02, 0), cote_az(r, .5), r.uniform(.7, 1.3), r.uniform(.1, .7), r.uniform(.05, .16), .006, PAILLES[1], n=5)
        P.tuile('chaume', .56, .32, 760, chaume, px=620)
    return P.infos


def mais_sec(nom):
    return mais(nom, True)


# ------------------------------------------------------------------ fleurs des champs

VERT_F = (86, 112, 54)


def marguerite(F, r, o, rayon, n=21):
    z = Vector((0, 0, 1))
    for i in range(n):
        a = i / n * 6.283 + r.uniform(-.07, .07)
        d = Vector((math.cos(a), math.sin(a), r.uniform(-.1, .12)))
        ovale(F, o + d * rayon * .2, d, rayon * r.uniform(.72, .84), rayon * .27, (206, 206, 190), teinte((238, 236, 226), r.uniform(.94, 1.02)), face=z)
    for i in range(190):
        q = math.sqrt((i + .5) / 190) * rayon * .29
        a = i * 2.39996
        p = o + Vector((q * math.cos(a), q * math.sin(a), .004 + .002 * (1 - q / rayon)))
        F.poly([p + Vector((math.cos(k * 1.047), math.sin(k * 1.047), 0)) * rayon * .022 for k in range(6)], [teinte((224, 166, 26), r.uniform(.78, 1.1))] * 6)


def bleuet(F, r, o, rayon):
    z = Vector((0, 0, 1))
    for i in range(10):
        a = i / 10 * 6.283 + r.uniform(-.12, .12)
        d = Vector((math.cos(a), math.sin(a), .15))
        c = teinte((52, 78, 196), r.uniform(.86, 1.16))
        F.ruban([o, o + d * rayon * .45], [rayon * .05, rayon * .12], [(92, 70, 160), c], face=z)
        for k in range(5):
            b = a + (k - 2) * .24
            e = Vector((math.cos(b), math.sin(b), .15))
            ovale(F, o + d * rayon * .4, e, rayon * r.uniform(.48, .62), rayon * .15, c, teinte(c, 1.24), face=z, n=4)
    for i in range(44):
        a, q = r.uniform(0, 6.283), rayon * .36 * math.sqrt(r.random())
        p = o + Vector((q * math.cos(a), q * math.sin(a), .006))
        ovale(F, p, Vector((math.cos(a), math.sin(a), .4)).normalized(), rayon * .16, rayon * .045, (78, 40, 122), (142, 86, 176), face=z, n=3)


def bouton_or(F, r, o, rayon):
    z = Vector((0, 0, 1))
    for i in range(5):
        a = i * 1.2566 + r.uniform(-.06, .06)
        d = Vector((math.cos(a), math.sin(a), .1))
        c = Vector((-math.sin(a), math.cos(a), 0))
        bord = [o + (d * (.5 + .5 * math.cos(q)) + c * .5 * math.sin(q)) * rayon + z * .0004 * i for q in [k / 20 * 6.283 for k in range(21)]]
        F.eventail(o + d * rayon * .55, (236, 192, 20), bord, [teinte((238, 196, 22), .82 + .2 * (1 + math.cos(k / 20 * 6.283)) / 2) for k in range(21)])
    for i in range(50):
        a, q = r.uniform(0, 6.283), rayon * .3 * math.sqrt(r.random())
        ovale(F, o + Vector((q * .6 * math.cos(a), q * .6 * math.sin(a), .004)), Vector((math.cos(a), math.sin(a), .5)).normalized(), rayon * .13, rayon * .05,
              (150, 150, 40), (212, 176, 40), face=z, n=3)


def fleur_cote(F, r, o, genre, t):
    """Fleur vue de côté, posée au bout de sa tige ; t : échelle."""
    x, h = Vector((1, 0, 0)), Vector((0, 0, 1))
    if genre == 'bleuet':
        for i in range(9):
            a = -1.15 + 2.3 * i / 8
            d = x * math.sin(a) + h * math.cos(a)
            for k in range(3):
                e = x * math.sin(a + (k - 1) * .2) + h * math.cos(a + (k - 1) * .2)
                ovale(F, o + h * .015 * t + d * .006 * t, e, .021 * t, .0055 * t, (66, 66, 176), teinte((60, 88, 206), r.uniform(.9, 1.2)), n=4)
        ovale(F, o + DEVANT * .004, h, .021 * t, .0125 * t, (62, 78, 44), (104, 116, 70), n=8)
        for i in range(24):
            q = o + h * r.uniform(.002, .017) * t + x * r.uniform(-.005, .005) * t + DEVANT * .006
            ovale(F, q, h, .004 * t, .0026 * t, (58, 58, 36), (130, 136, 88), n=3)
    elif genre == 'marguerite':
        for i in range(15):
            a = -1.5 + 3.0 * i / 14
            d = (x * math.sin(a) + h * (.3 * math.cos(a) + .12)).normalized()
            ovale(F, o + h * .008 * t + x * .004 * t * math.sin(a), d, .024 * t * (.45 + .55 * abs(math.sin(a))), .0075 * t, (196, 196, 180), (236, 234, 224), n=5)
        ovale(F, o + h * .009 * t + DEVANT * .002 - x * .008 * t, x, .016 * t, .009 * t, (206, 148, 22), (226, 170, 30), n=6)
        ovale(F, o + DEVANT * .004, h, .012 * t, .014 * t, (70, 92, 46), (96, 116, 60), n=5)
    else:
        for i in range(5):
            a = (i - 2) * .42
            ovale(F, o + h * .002 * t + DEVANT * .001 * (2 - abs(i - 2)), (x * math.sin(a) + h * math.cos(a)).normalized(), .021 * t, .013 * t, (196, 150, 18), teinte((240, 198, 26), r.uniform(.92, 1.04)), n=7)
        ovale(F, o + DEVANT * .004, h, .008 * t, .008 * t, (92, 110, 48), (128, 138, 58), n=4)


GENRES_F = ('marguerite', 'bleuet', 'bouton_or')


def fleurs_champs(nom):
    P = Planche(nom)

    def feuillage(F, r, nb, etal):
        for i in range(nb):
            brin(F, r, (r.gauss(0, etal), r.uniform(-.04, .04), -.005), cote_az(r, 1.3), r.uniform(.05, .5), r.uniform(.2, 1.4), r.uniform(.1, .34), r.uniform(.004, .007),
                 [teinte(c, r.uniform(.9, 1.1)) for c in VERTES[r.randrange(3)]], n=9)

    def tiges(F, r, k):
        bouts = []
        for i in range(4):
            x = (i - 1.5) * .03 + r.uniform(-.008, .008)
            az = 0.0 if x > 0 else math.pi
            b, d = fil(F, r, (x, r.uniform(-.02, .02), 0), az, r.uniform(.03, .2), r.uniform(-.05, .2), (.43, .35, .4, .3)[(i + k) % 4] + r.uniform(-.02, .02), .0034, (118, 112, 62), VERT_F)
            bouts.append((round(b.x, 4), round(b.z, 4)))
            for j in range(4):
                z = r.uniform(.05, .28)
                ovale(F, Vector((x + (b.x - x) * z / .4, -.005, z)), vers(cote_az(r, .4), r.uniform(.3, .9)), r.uniform(.04, .08), .007, VERT_F, teinte(VERT_F, 1.2))
        feuillage(F, r, 26, .03)
        return bouts
    P.infos['tiges'] = [P.tuile('tiges%d' % k, .30, .50, 900 + k, lambda F, r: tiges(F, r, k)) for k in range(2)]
    P.tuile('marguerite', .05, .05, 910, lambda F, r: marguerite(F, r, Vector((0, 0, 0)), .0245), px=256, dessus=True)
    P.tuile('bleuet', .05, .05, 911, lambda F, r: bleuet(F, r, Vector((0, 0, 0)), .0245), px=256, dessus=True)
    P.tuile('bouton_or', .05, .05, 912, lambda F, r: bouton_or(F, r, Vector((0, 0, 0)), .0245), px=256, dessus=True)
    for k, g in enumerate(GENRES_F):
        P.tuile('cote_' + g, .064, .05, 915 + k, lambda F, r: fleur_cote(F, r, Vector((0, 0, .002)), g, 1.0), px=256)

    def loin(F, r):
        feuillage(F, r, 130, .1)
        for i in range(17):
            b, d = fil(F, r, (r.gauss(0, .08), -.03, 0), cote_az(r), r.uniform(0, .2), r.uniform(0, .3), r.uniform(.26, .43), .005, VERT_F, VERT_F)
            fleur_cote(F, r, b + DEVANT * .05, GENRES_F[i % 3], 1.5)
    P.tuile('loin', .50, .50, 920, loin, px=560)
    return P.infos


# ------------------------------------------------------------------ fougères

def fronde(F, r, place, long_, roux):
    """Fronde deux fois divisée : rachis, pennes, folioles. roux : part de la fronde déjà brunie (pointes et bout)."""
    rach = [place(0, i / 24) for i in range(25)]
    F.ruban(rach, [.005 * (1 - .8 * i / 24) for i in range(25)], [mel((116, 84, 44), (104, 122, 52), i / 9) for i in range(25)])
    nb = 16
    for i in range(nb):
        s = .13 + .85 * i / nb
        l = long_ * .195 * min(1.0, .5 + (s - .1) * 2.6) * (1 - s) ** .85 * 1.3
        for sens in (-1, 1):
            vert = teinte((52, 88, 32), r.uniform(.88, 1.16))
            brun = max(0.0, roux * 1.5 - .5 + (s - .6) * 1.1) if r.random() < .8 else roux * .3
            n = max(4, int(l / .0115))
            for j in range(n):
                t = (j + .6) / n
                for c in (-1, 1):
                    u0 = sens * l * t
                    s0 = s + (.32 + .2 * t) * l * t / long_
                    lg = min(.0175, l * .36) * (1 - .75 * t) + .002
                    a, b = place(u0, s0), place(u0 + sens * lg * .35, s0 + c * lg / long_)
                    col = mel(vert, (150, 92, 42), brun + roux * .9 * max(0.0, t - .55) * 2)
                    ovale(F, a, (b - a).normalized(), lg, min(.0125, lg * .8), teinte(col, .9), teinte(col, 1.16), n=3)
            F.ruban([place(0, s), place(sens * l * .5, s + .21 * l / long_), place(sens * l, s + .52 * l / long_)], [.002, .0015, .0006], [teinte(vert, 1.25)] * 3)


def fougeres(nom):
    P = Planche(nom)
    for k, roux in enumerate((.04, .16, .34, .85)):
        P.tuile('fronde%d' % k, .30, .72, 1000 + k, lambda F, r: fronde(F, r, droit(.71), .71, roux))

    def couronne(F, r, k):
        for i in range(13):
            l = r.uniform(.5, .7)
            fronde(F, r, arc((0, 0, 0), i * 2.4 + r.uniform(-.3, .3), r.uniform(.1, .35), r.uniform(1.3, 1.9), l, roulis=r.uniform(-.5, .5)), l, r.choice((.05, .15, .15, .35)) + .2 * k)
    for k in range(2):
        P.tuile('loin%d' % k, 1.10, .62, 1010 + k, lambda F, r: couronne(F, r, k), px=560)
    return P.infos


# ------------------------------------------------------------------ mauvaises herbes : chardon, ortie, pissenlit

def feuille_epineuse(F, r, place, long_, larg, col, piquant=True):
    """Feuille découpée en lobes aigus (chardon), ou en dents tournées vers le pied (pissenlit)."""
    n = 7
    F.ruban([place(0, i / 12) for i in range(13)], [larg * .2 * (1 - .6 * i / 12) for i in range(13)], [teinte(col, 1.3)] * 13)
    for i in range(n):
        s = .12 + .8 * i / n
        w = larg / 2 * math.sin(math.pi * (.16 + .8 * s)) * r.uniform(.8, 1.15)
        for c in (-1, 1):
            av = .09 if piquant else -.06
            bord = [place(0, s - .05), place(c * w * .55, s - .03 + av * .3), place(c * w, s + av), place(c * w * .5, s + .07 + av * .3), place(0, s + .09)]
            F.eventail(place(c * w * .2, s + .02), teinte(col, 1.12), bord, [col, teinte(col, .94), (teinte((196, 190, 130), 1) if piquant else teinte(col, 1.1)), col, teinte(col, 1.05)])
            if piquant:
                F.ruban([place(c * w, s + av), place(c * w * 1.28, s + av * 1.35)], [.0016, .0004], [(206, 198, 144)] * 2)
    F.eventail(place(0, .9), col, [place(-larg * .2, .86), place(-larg * .1, .95), place(0, 1), place(larg * .1, .95), place(larg * .2, .86)], [teinte(col, 1.05)] * 5)


def feuille_ortie(F, r, place, larg, col):
    def demi(s):
        return larg / 2 * max(.03, math.sin(math.pi * min(1.0, s) ** .62)) * (1 + .2 * ((s * 11) % 1 - .5))

    def c(u, s):
        v = abs(((s * 7 - abs(u) * .9) % 1) - .5)
        return teinte(mel(col, teinte(col, 1.35), 1 - min(1.0, abs(u) * 7)), 1.14 - .3 * (v < .09))
    lame(F, place, demi, c, n=44, m=10)


CHARDON, ORTIE, PISSENLIT = (92, 116, 78), (58, 92, 38), (76, 116, 44)


def capitule(F, r, o, t):
    """Tête de chardon : boule hérissée et houppe mauve."""
    for i in range(70):
        a = r.uniform(-.62, .62)
        F.ruban([o + Vector((a * .012 * t, .002, .02 * t)), o + Vector((math.sin(a) * .03 * t, .002, (.022 + .027 * math.cos(a)) * t))], [.0018 * t, .0009 * t],
                [teinte((134, 52, 128), r.uniform(.8, 1.1)), teinte((184, 92, 176), r.uniform(.85, 1.12))])
    for i in range(60):
        a, h = r.uniform(-1, 1), r.random()
        w = .0135 * math.sin(math.pi * (.16 + .7 * h)) * t
        q = o + Vector((a * w, -.004, h * .025 * t))
        F.ruban([q, q + Vector((a * .006, -.001, .007)) * t], [.0034 * t, .0006], [teinte((84, 104, 62), r.uniform(.8, 1.15)), (186, 178, 128)])


def mauvaises_herbes(nom):
    P = Planche(nom)
    VZ = Vector((0, 0, 1))

    def chardon(F, r):
        for x, h, pen in ((0, .31, .03), (.01, .22, .5), (-.01, .25, -.38)):
            b, d = fil(F, r, (x * .5, 0, 0), 0.0, pen, -pen * .5, h, .0075, (116, 104, 70), (116, 136, 88))
            capitule(F, r, b - Vector((0, 0, .004)), 1.15)
            for i in range(6):
                t = .1 + .75 * i / 6
                l = r.uniform(.07, .12) * (1.25 - t)
                feuille_epineuse(F, r, arc(Vector((x * .5, -.004, 0)).lerp(b, t), (0 if i % 2 else math.pi) + r.uniform(-.5, .5), r.uniform(.5, .9), r.uniform(1.2, 1.9), l, roulis=r.choice((-1, 1)) * r.uniform(.7, 1.2)), l, l * .5, teinte(CHARDON, r.uniform(.86, 1.14)))
        for i in range(8):
            l = r.uniform(.1, .14)
            feuille_epineuse(F, r, arc((0, -.01, .004), cote_az(r, .7), r.uniform(.7, 1.1), r.uniform(1.4, 1.9), l, roulis=r.uniform(.4, 1.1)), l, .05, teinte(CHARDON, r.uniform(.8, 1.1)))

    def ortie(F, r):
        for x, h, pen in ((0, .36, .02), (.05, .3, .1), (-.045, .32, -.12), (.02, .22, .24)):
            b, d = fil(F, r, (x, r.uniform(-.02, .02), 0), 0.0, pen, -pen * .6, h, .0048, (112, 92, 58), (88, 112, 52))
            for i in range(7):
                t = .12 + .86 * i / 6.4
                for sens in (0, math.pi):
                    o = Vector((x, -.004 - .001 * i, 0)).lerp(b, min(1, t))
                    l = .07 * (1.12 - .72 * t) * r.uniform(.85, 1.15)
                    feuille_ortie(F, r, arc(o, sens + r.uniform(-.8, .8), r.uniform(.8, 1.2), r.uniform(1.7, 2.3), l, roulis=r.choice((-1, 1)) * r.uniform(.5, 1.0)), l * .62, teinte(ORTIE, r.uniform(.84, 1.2)))
                if 1 < i < 6:
                    for k in range(18):
                        q = o + Vector((r.choice((-1, 1)) * r.uniform(.002, .018), -.01, -r.uniform(0, .018)))
                        ovale(F, q, -VZ, .004, .003, (132, 138, 80), (152, 150, 92), n=3)

    def pissenlit(F, r):
        for i in range(17):
            l = r.uniform(.1, .17)
            feuille_epineuse(F, r, arc((r.uniform(-.012, .012), r.uniform(-.02, .0), 0), cote_az(r, 1.0), r.uniform(.3, .9), r.uniform(1.2, 1.9), l, roulis=r.choice((-1, 1)) * r.uniform(.4, 1.1)), l, .036, teinte(PISSENLIT, r.uniform(.84, 1.16)), False)
        for x, h, g in ((.02, .22, 0), (-.03, .26, 1), (.06, .16, 0), (-.06, .13, 0)):
            b, d = fil(F, r, (x * .3, -.02, 0), 0.0, x * 3, 0, h, .0042, (150, 128, 92), (136, 142, 88))
            if g:
                for k in range(190):
                    e = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
                    F.ruban([b, b + e * .021], [.0004, .0004], [(188, 182, 166)] * 2)
                    for m in range(5):
                        f = (e + Vector((r.gauss(0, .5), r.gauss(0, .5), r.gauss(0, .5)))).normalized()
                        F.ruban([b + e * .021, b + e * .021 + f * .006], [.0007, .0004], [(222, 220, 210)] * 2)
            else:
                for k in range(46):
                    a = r.uniform(-1.35, 1.35)
                    ovale(F, b + DEVANT * .002, Vector((math.sin(a), -.2, .55 * math.cos(a) + .18)).normalized(), .021 * r.uniform(.75, 1), .004, (204, 142, 12), teinte((244, 196, 22), r.uniform(.9, 1.04)), n=3)
                ovale(F, b - VZ * .008 + DEVANT * .005, VZ, .014, .011, (78, 100, 48), (104, 124, 58), n=5)
    for k, (t, f) in enumerate((('chardon', chardon), ('ortie', ortie), ('pissenlit', pissenlit))):
        P.tuile(t, .27, .40, 1100 + k, f, px=640)

    def rosette(F, r, k):
        for i in range((13, 14, 19)[k]):
            a = i * 2.39996 + r.uniform(-.2, .2)
            l = r.uniform(.09, .145) * (1 - .3 * i / 19)
            z = .003 * i
            o, d, c = Vector((0, 0, z)), Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            pl = lambda u, s, o=o, d=d, c=c, l=l: o + d * (.01 + s * l) + c * u + VZ * (.03 * s * (1 - s))
            if k == 1:
                feuille_ortie(F, r, lambda u, s, o=o, d=d, c=c, l=l: o + d * (.018 * (1 - i / 19) + s * l * .62) + c * u, l * .4, teinte(ORTIE, r.uniform(.84, 1.2)))
            else:
                feuille_epineuse(F, r, pl, l, .056 if k == 0 else .04, teinte(CHARDON if k == 0 else PISSENLIT, r.uniform(.84, 1.16)), k == 0)
        if k == 2:
            for x, y in ((.02, .015), (-.045, .03)):
                for j in range(70):
                    a = j * 2.39996
                    ovale(F, Vector((x, y, .1 + .0002 * (70 - j))), Vector((math.cos(a), math.sin(a), .1)), .019 * (.35 + .65 * (1 - j / 90)), .0036, (212, 148, 14), (246, 200, 26), face=VZ, n=3)
    for k, t in enumerate(('chardon', 'ortie', 'pissenlit')):
        P.tuile('ros_' + t, .30, .30, 1110 + k, lambda F, r: rosette(F, r, k), px=420, dessus=True)
    return P.infos


PLANTES = {'oyats': oyats, 'herbe_haute': herbe_haute, 'herbe_seche': herbe_seche, 'pelouse': pelouse, 'mais': mais, 'mais_sec': mais_sec,
           'ble': ble, 'coquelicots': coquelicots, 'fleurs_champs': fleurs_champs, 'roseaux': roseaux, 'fougeres': fougeres,
           'mauvaises_herbes': mauvaises_herbes}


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
