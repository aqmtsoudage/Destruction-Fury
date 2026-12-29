"""Blender : rangs de spectateurs assis dans leurs sièges (Stade, Stade XL, Clairière), en bandes à répéter.
Quatre bandes de 32 places (0,55 m par place, 17,6 m par bande, 2,20 m de haut, pieds en bas) : 30 personnes toutes
différentes (carrure, peau, coiffure, vêtement, geste) et 2 sièges vides (places 30 et 31, montrées à la place d'une
personne quand le réglage « Public » baisse). Couleurs réelles, éclairées par un ciel neutre : le jeu ajoute sa lumière.
Usage (module bpy, ou blender -b -P) : python3 tools/blender/blend_tribune.py -- OUT=<dossier> [RX=2048] [SPP=48] [GRAINE=7]
Sortie : OUT/tribune.png (RVBA, RX x RX/2), puis tools/blender/post_tribune.py. Aucune marque ni aucun texte."""
import sys, math, random
import numpy as np
import bpy
from mathutils import Vector

A = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
OUT = A['OUT']; RX = int(A.get('RX', 2048)); SPP = int(A.get('SPP', 48)); random.seed(int(A.get('GRAINE', 7)))
PAS, NB, HB, RANGS = .55, 32, 2.2, 4
R = random.random
def rr(a, b): return a + (b - a) * R()
def pk(l): return l[int(R() * len(l)) % len(l)]
def lin(h):
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)

V, F, C = [], [], []                      # sommets, facettes, couleur par facette
def add(v, f, col):
    k = len(V); V.extend(v)
    for i, q in enumerate(f): F.append(tuple(j + k for j in q)); C.append(col[i] if isinstance(col, list) else col)

def loft(secs, col, seg=14, cap=True):
    """Tube à sections elliptiques : (centre, demi-largeur, demi-profondeur, axe x) de bas en haut."""
    v, f, cc = [], [], []
    for c, a, b, ax in secs:
        ax = Vector(ax).normalized(); d = Vector((0, 1, 0)); d = (d - ax * d.dot(ax)).normalized()
        for i in range(seg):
            t = i / seg * 2 * math.pi; s, k = math.sin(t), math.cos(t)
            e = lambda u: math.copysign(abs(u) ** .82, u)
            v.append(tuple(Vector(c) + ax * (a * e(k)) + d * (b * e(s))))
    n = len(secs)
    for j in range(n - 1):
        for i in range(seg):
            f.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i)); cc.append(col[min(j, len(col) - 1)] if isinstance(col, list) else col)
    if cap:
        f.append(tuple(range(seg))[::-1]); cc.append(cc[0]); f.append(tuple((n - 1) * seg + i for i in range(seg))); cc.append(cc[-2])
    add(v, f, cc)

def tube(p, r, col, seg=9):
    """Membre : suite de points et de rayons, bouts arrondis."""
    p = [Vector(q) for q in p]; v, f, cc = [], [], []; pts = [(p[0] - (p[1] - p[0]).normalized() * r[0] * .7, r[0] * .45)]
    for q, k in zip(p, r): pts.append((q, k))
    pts.append((p[-1] + (p[-1] - p[-2]).normalized() * r[-1] * .7, r[-1] * .45)); n = len(pts)
    for j, (q, k) in enumerate(pts):
        a = pts[max(j - 1, 0)][0]; b = pts[min(j + 1, n - 1)][0]; d = (b - a).normalized(); u = d.orthogonal().normalized() if abs(d.z) > .98 else d.cross(Vector((0, 0, 1))).normalized(); w = d.cross(u)
        for i in range(seg):
            t = i / seg * 2 * math.pi; v.append(tuple(q + u * math.cos(t) * k + w * math.sin(t) * k))
    for j in range(n - 1):
        for i in range(seg):
            f.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i)); cc.append(col[min(max(j - 1, 0), len(col) - 1)] if isinstance(col, list) else col)
    f += [tuple(range(seg))[::-1], tuple((n - 1) * seg + i for i in range(seg))]; cc += [cc[0], cc[-1]]
    add(v, f, cc)

def ell(c, r, col, yaw=0, pit=0, cut=None, seg=16, rg=11):
    """Ellipsoïde tourné ; cut : garde seulement les facettes pour lesquelles cut(x, y, z) est vrai (repère de la tête)."""
    v, f = [], []; cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit); lo = []
    for j in range(rg + 1):
        a = -math.pi / 2 + math.pi * j / rg
        for i in range(seg):
            t = i / seg * 2 * math.pi; x, y, z = math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), math.sin(a); lo.append((x, y, z)); x *= r[0]; y *= r[1]; z *= r[2]
            y, z = y * cp - z * sp, y * sp + z * cp; x, y = x * cy - y * sy, x * sy + y * cy; v.append((c[0] + x, c[1] + y, c[2] + z))
    for j in range(rg):
        for i in range(seg):
            q = (j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i)
            if cut and not cut(*[sum(lo[k][m] for k in q) / 4 for m in range(3)]): continue
            f.append(q)
    add(v, f, col)

def box(c, s, col, rx=0):
    v = []; k, n = math.cos(rx), math.sin(rx)
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1): a, b = y * s[1] / 2, z * s[2] / 2; v.append((c[0] + x * s[0] / 2, c[1] + a * k - b * n, c[2] + a * n + b * k))
    add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col)

PEAU = [lin(h) for h in (0xe8b896, 0xdca27c, 0xd49a72, 0xc68a5e, 0xa8703f, 0x8a5a36, 0x6a4226, 0x4c2f1c, 0xefc6a8, 0xe0a688)]
CHEV = [lin(h) for h in (0x17120e, 0x241a13, 0x3a2719, 0x54381f, 0x7a5630, 0xa98450, 0xc9a873, 0x8f8b86, 0xcfccc6, 0x6b2f18)]
HAUT = [lin(h) for h in (0x1b1d22, 0x22262e, 0x2c3440, 0x3c4654, 0x23344f, 0x2f4f7c, 0x5d7ea6, 0x8fa5b8, 0xd8d6d0, 0xe9e7e2, 0xbdb8ae, 0x8b8880, 0x7a2320, 0xa8332a, 0xc8512c, 0xd98a2e, 0xc9a23a,
                        0x46583a, 0x2f4633, 0x6b7150, 0x574536, 0x7d6248, 0xa8947a, 0x5a3b52, 0x8d5f77, 0x2c6a6c, 0x1c1c1e, 0x3a3a3d)]
BAS = [lin(h) for h in (0x2b3a52, 0x3a4c68, 0x546a88, 0x1c1e23, 0x26282c, 0x8a7a60, 0x5e5648, 0x3d3d3b, 0x1f2836)]
SIEGE = [lin(h) for h in (0x35506e, 0x3b5876, 0x32496a, 0x48637e, 0x3a5470, 0x8b3a30, 0x9a978f)]
METAL = lin(0x6f7478)

def siege(x, z, plie):
    """Coque de plastique délavé sur pied tubulaire ; siège vide : assise relevée."""
    c = SIEGE[int(R() ** 1.6 * 5)] if R() > .07 else pk(SIEGE[5:]); k = rr(.8, 1.12); c = tuple(v * k for v in c); d = tuple(v * .72 for v in c)
    for j in range(5):                     # dossier légèrement creusé
        a = (j - 2) / 2; box((x + a * .175, .235 - .035 * a * a, z + .62), (.092, .022, .37 - .05 * a * a), c, -.14)
    if plie: box((x, .13, z + .56), (.41, .05, .36), d, -.12)
    else: box((x, .02, z + .42), (.42, .4, .035), c, .06)
    box((x, .2, z + .21), (.05, .05, .42), METAL); box((x + PAS / 2, .24, z + .4), (PAS * .98, .035, .035), METAL)

def mot(c):                                # motif du haut : uni, rayures, empiècement
    t = R()
    if t < .62: return [c]
    e = pk(HAUT)
    if t < .8: return [c, c, e, c, e, c, e, c, c]
    if t < .92: return [c, c, c, c, e, e, e, e, e]
    return [e, c, c, c, c, c, c, c, c]

def personne(x, z):
    fem = R() < .42; ech = rr(.92, 1.05) * (.95 if fem else 1) * (rr(.72, .84) if R() < .1 else 1); g = rr(.88, 1.12) * (.9 if fem else 1.03); peau = tuple(v * rr(.92, 1.05) for v in pk(PEAU)); ch = pk(CHEV); haut = mot(pk(HAUT)); bas = pk(BAS)
    debout = R() < .2; manche = R() < .45; yaw = max(-.75, min(.75, random.gauss(0, .3))); lean = rr(-.02, .16) if not debout else rr(-.03, .06); s = ech
    x += rr(-.025, .025); chau = lin(pk([0x1a1a1a, 0xd8d5ce, 0x4a3524, 0x7a2320])); y0 = .06 if debout else .1
    if debout:
        hz = z + .88 * s; P = lambda a, b, c: (x + a * s, y0 + b * s, z + c * s)
        for k in (-1, 1): e = rr(.0, .05); tube([P(k * .085 * g, 0, .9), P(k * (.1 + e), -.02, .48), P(k * (.1 + e), .02, .09)], [.085 * g * s, .06 * g * s, .045 * s], bas); ell(P(k * (.1 + e), -.05, .045), (.05 * s, .13 * s, .045 * s), chau)
    else:
        hz = z + .47; ec = rr(.07, .15)
        for k in (-1, 1):
            q = rr(-.03, .05); tube([(x + k * .085 * g * s, y0, hz), (x + k * ec * s, y0 - .42 * s, hz + .03), (x + k * (ec + q) * s, y0 - .4 * s, z + .1)], [.088 * g * s, .064 * g * s, .044 * s], bas); ell((x + k * (ec + q) * s, y0 - .47 * s, z + .045), (.048 * s, .125 * s, .045 * s), chau)
    # buste : hanches, taille, poitrine, épaules ; penché vers le terrain
    B = lambda h, a=0, b=0: (x + a * s + math.sin(yaw * .25) * h * .04, y0 - math.sin(lean) * h * s + b * s, hz + math.cos(lean) * h * s); ax = (math.cos(yaw * .4), math.sin(yaw * .4), rr(-.05, .05)); L = g * s
    w = [(.0, .158, .118), (.08, .152, .112), (.17, .143 if fem else .15, .102), (.27, .162, .115), (.36, .178, .122 if not fem else .13), (.43, .192, .108), (.485, .172, .09), (.52, .105, .07), (.55, .06, .055)]
    loft([(B(h), a * L, b * L, ax) for h, a, b in w], haut if len(haut) > 1 else haut[0])
    veste = not debout and R() < .25 or R() < .12
    if veste:
        c = pk(HAUT); X = Vector(ax)
        for k in (-1, 1): loft([(tuple(Vector(B(h)) + X * (k * .095 * L) + Vector((0, -.012, 0))), .078 * L, (.125 if h < .4 else .1) * L, ax) for h in (-.02, .15, .3, .42, .5)], c, 10)
        haut = [c]; manche = False
    # tête, tournée vers l'action ; cou, oreilles, nez, coiffure
    hp = Vector(B(.7)) + Vector((0, -.03 * s, 0)); pit = rr(-.1, .18); hr = .098 * (.95 + .05 * s); tube([B(.52), tuple(hp - Vector((0, 0, .06)))], [.05 * s, .048 * s], peau)
    ell(hp, (hr * .8, hr * .97, hr * 1.24), peau, yaw, pit); fx, fy = math.sin(yaw), -math.cos(yaw); fw = Vector((fx, fy, 0)); sd = Vector((-fy, fx, 0))
    ell(hp + fw * hr * .95 + Vector((0, 0, -.012)), (.013, .02, .02), tuple(v * .92 for v in peau), yaw, 0, None, 8, 6)
    for k in (-1, 1):
        ell(hp + sd * k * hr * .8, (.012, .022, .03), peau, yaw, 0, None, 8, 6); ell(hp + fw * hr * .87 + sd * k * .033 + Vector((0, 0, .018)), (.014, .012, .008), tuple(v * .22 for v in peau), yaw, 0, None, 8, 5)
    ell(hp + fw * hr * .86 + Vector((0, 0, -.052)), (.024, .012, .007), tuple(v * w for v, w in zip(peau, (.62, .42, .42))), yaw, 0, None, 8, 5)
    if not fem and R() < .35: ell(hp + fw * .012 - Vector((0, 0, .03)), (hr * .8, hr * .98, hr * 1.05), tuple(v * .8 + p * .12 for v, p in zip(ch, peau)), yaw, pit, lambda a, b, c: b < -.1 and c < -.28 and not (abs(a) < .22 and -.42 < c < -.3))
    t = R(); top = lambda a, b, c: c > .32 or (b > .05 and c > -.55)
    if t < .27:                            # casquette, bob ou bonnet
        c = pk(HAUT); ell(hp + Vector((0, 0, .025)), (hr * .9, hr * 1.07, hr * 1.16), c, yaw, pit, lambda a, b, d: d > .12); ell(hp, (hr * .86, hr * 1.03, hr * 1.22), ch, yaw, pit, lambda a, b, d: b > .15 and d > -.5 or abs(a) > .8 and d > -.1)
        if t < .2: ell(hp + fw * hr * 1.25 + Vector((0, 0, .043)), (hr * .72, hr * .72, .012), c, yaw, pit - .12, None, 14, 5)
        elif t < .24: ell(hp + Vector((0, 0, .04)), (hr * 1.55, hr * 1.7, .018), c, yaw, pit, None, 16, 5)
    elif fem:
        ell(hp + Vector((0, 0, .008)), (hr * .93, hr * 1.1, hr * 1.27), ch, yaw, pit, lambda a, b, c: c > .42 or b > -.12 and c > -.8)
        if R() < .7:
            q = rr(.12, .3)
            for k in (-1, 0, 1): tube([hp + sd * k * hr * .72 + fw * -.035 + Vector((0, 0, .02)), hp + sd * k * hr * .86 + fw * -.04 - Vector((0, 0, q * .6)), hp + sd * k * hr * .78 + fw * -.03 - Vector((0, 0, q))], [.042, .044, .024], ch, 8)
        else: ell(hp - fw * hr * .9 + Vector((0, 0, .08)), (.045, .045, .045), ch)
    elif R() < .88: ell(hp + Vector((0, 0, .008)), (hr * .89, hr * 1.06, hr * 1.25), ch, yaw, pit, top)
    if R() < .13:                          # lunettes de soleil
        for k in (-1, 1): ell(hp + fw * hr * .93 + sd * k * .034 + Vector((0, 0, .018)), (.027, .01, .019), (.012, .012, .014), yaw, 0, None, 8, 5)
    # bras : coude et main selon le geste
    def bras(k, el, ma, obj=None):
        e = Vector(B(.455, k * .19 * g)); q = e + Vector(el) * s; m = e + Vector(ma) * s; cm = haut[0]
        if manche: tube([e, e.lerp(q, .62)], [.056 * L, .054 * L], cm); tube([e.lerp(q, .5), q, m], [.042 * L, .038 * L, .027 * s], peau)
        else: tube([e, q, m], [.056 * L, .05 * L, .036 * s], cm)
        ell(m + (m - q).normalized() * .035, (.032 * s, .03 * s, .045 * s), peau, 0, 0, None, 9, 7)
        if obj: box(tuple(m + Vector((0, -.05, .05))), obj[0], obj[1])
    t = R(); tel = ((.075, .012, .145), (.02, .02, .025)); gob = ((.075, .075, .12), pk([lin(0xe6e2da), lin(0xb8392c), lin(0xd9b23a)]))
    if t < .1:                             # deux bras levés
        for k in (-1, 1): bras(k, (k * rr(.08, .16), -.06, rr(.16, .24)), (k * rr(.06, .2), -.08, rr(.46, .54)))
    elif t < .2:                           # un poing levé
        k = pk((-1, 1)); bras(k, (k * .13, -.07, .17), (k * rr(.02, .12), -.1, .48)); bras(-k, (-k * .08, -.06, -.26), (-k * .02, -.24, -.33))
    elif t < .32:                          # applaudit
        for k in (-1, 1): bras(k, (k * .07, -.13, -.23), (-k * .15, -.32, rr(-.1, -.06)))
    elif t < .42:                          # filme avec son téléphone
        for k in (-1, 1): bras(k, (k * .06, -.2, -.12), (-k * .13, -.33, .16), tel if k > 0 else None)
    elif t < .56:                          # tient un gobelet
        k = pk((-1, 1)); bras(k, (k * .08, -.08, -.26), (-k * .04, -.28, -.16), gob); bras(-k, (-k * .07, -.05, -.27), (0, -.27, -.36))
    elif t < .66 and not debout:           # bras croisés
        for k in (-1, 1): bras(k, (k * .06, -.08, -.25), (-k * .22, -.2, -.22))
    elif t < .78 and not debout:           # menton dans la main, coude sur le genou
        k = pk((-1, 1)); bras(k, (k * .02, -.27, -.27), (-k * .13, -.2, .08)); bras(-k, (-k * .05, -.12, -.27), (-k * .02, -.34, -.36))
    else:
        for k in (-1, 1): bras(k, (k * rr(.05, .1), rr(-.12, -.03), -.27), (k * rr(-.08, .02), rr(-.34, -.22), rr(-.42, -.34)) if not debout else (k * .06, -.08, -.52))
    if R() < .12:                          # écharpe
        c = pk(HAUT[12:17]); loft([(B(.5), .088 * L, .085 * L, ax), (B(.56), .08 * L, .08 * L, ax), (B(.6), .062 * L, .07 * L, ax)], c); tube([B(.52, .04, -.09), B(.3, .05, -.13), B(.14, .045, -.12)], [.03, .035, .03], c, 6)

for j in range(RANGS):
    for i in range(NB):
        x = (i + .5) * PAS; z = j * HB; vide = i >= 30; siege(x, z, vide)
        if not vide: personne(x, z)

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
me = bpy.data.meshes.new('t'); me.from_pydata(V, [], F); me.update(); ca = me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER')
col = np.repeat(np.array(C, np.float32), [len(f) for f in F], 0); ca.data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1), np.float32)], 1).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
o = bpy.data.objects.new('t', me); sc.collection.objects.link(o)
m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2; n = t.nodes.new('ShaderNodeVertexColor'); n.layer_name = 'c'
ns = t.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 9; ns.inputs['Detail'].default_value = 4; bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .03
t.links.new(ns.outputs['Fac'], bp.inputs['Height']); t.links.new(bp.outputs['Normal'], b.inputs['Normal']); t.links.new(n.outputs['Color'], b.inputs['Base Color']); me.materials.append(m)
# bords lissés des facettes plates : seulement les boîtes
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; T = w.node_tree; bg = T.nodes['Background']; tc = T.nodes.new('ShaderNodeTexCoord'); sp = T.nodes.new('ShaderNodeSeparateXYZ'); cr = T.nodes.new('ShaderNodeValToRGB')
T.links.new(tc.outputs['Generated'], sp.inputs[0]); mp = T.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = -1; T.links.new(sp.outputs['Z'], mp.inputs['Value']); T.links.new(mp.outputs[0], cr.inputs[0]); T.links.new(cr.outputs[0], bg.inputs[0])
cr.color_ramp.elements[0].color = (.16, .15, .14, 1); cr.color_ramp.elements[1].color = (1.25, 1.27, 1.3, 1); e = cr.color_ramp.elements.new(.5); e.color = (.62, .62, .62, 1)
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = NB * PAS; cam = bpy.data.objects.new('c', cd); cam.location = (NB * PAS / 2, -12, HB * RANGS / 2); cam.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; sc.render.film_transparent = True; sc.render.resolution_x = RX; sc.render.resolution_y = RX // 2
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = f'{OUT}/tribune.png'; bpy.ops.render.render(write_still=True)
print('FAIT tribune', len(F), 'facettes')
