"""Blender 5.3 : pilote commun à tous les véhicules de Destruction Fury !

Un seul pilote pour les deux jeux et toutes les qualités (878 triangles) : casque intégral à visière,
col montant jusqu'au casque, combinaison à liserés, harnais, gants, jambes. Le jeu le pose à la place du pilote
simplifié de chaque modèle (`suit`, `helmet`, visière) et le peint aux couleurs choisies : voir pilFit dans
docs/index.html et scripts/vehicle/car_pilot.gd.

Sorties : assets/vehicles/cockpit/pilote.glb et docs/veh/pilote.glb (le même fichier), un nœud par morceau :

  tete     casque : suit la tête relevée sur le modèle
  buste    torse, col, harnais : recule ou avance avec le dossier
  bras     bras et gants : les mains vont au volant du modèle
  jambes   jambes et bottes : les pieds vont au plancher du modèle

Repère : celui du jeu (x à gauche, y en haut, z vers l'avant), en mètres, origine au centre du casque.
Données par sommet, lues par les deux jeux :
  UV.x       rôle : 0 combinaison, 1 liseré, 2 casque, 3 noir mat (harnais, gants, bottes), 4 visière
  UV.y       motifs du casque où ce sommet prend la couleur du liseré : un bit par motif, divisé par 64
             (1 bande, 2 double bande, 3 damier, 4 bicolore, 5 rayons ; 0 : uni)
  couleur R  occlusion cuite (Cycles)
  couleur G  part du déplacement du morceau suivie par ce sommet (0 : à l'épaule, 1 : à la main, au pied, au bassin)

Lancement : blender -b -P tools/blender/blend_pilote.py
Variables : OUT (fichier de sortie, à la place des deux), SPP (échantillons de la cuisson, 128),
PREVIEW=<dossier> (planche de contrôle des 6 motifs, à ne pas commiter).
"""
import bpy, bmesh, math, os, shutil
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUTS = [os.environ['OUT']] if os.environ.get('OUT') else [
    os.path.join(ROOT, 'assets', 'vehicles', 'cockpit', 'pilote.glb'), os.path.join(ROOT, 'docs', 'veh', 'pilote.glb')]
SPP = int(os.environ.get('SPP', '128'))
PREVIEW = os.environ.get('PREVIEW', '')

SUIT, LINE, HELMET, DARK, VISOR = range(5)
MOTIFS = 6
# jeu (x, y, z) -> Blender (x, -z, y)
G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


class Part:
    """Morceau en construction, dans le repère du jeu. Chaque face porte son rôle et ses motifs, chaque sommet sa part."""

    def __init__(s, name):
        s.name = name
        s.bm = bmesh.new()
        s.role = {}
        s.w = {}

    def vert(s, p, w=0.0):
        v = s.bm.verts.new(Vector(p))
        s.w[v] = w
        return v

    def face(s, vs, role, mask=0):
        u = []
        for v in vs:
            if v not in u:
                u.append(v)
        if len(u) < 3:
            return
        s.role[s.bm.faces.new(u)] = (role, mask)

    def rings(s, rows, role, w, closed=True):
        """Anneaux successifs reliés entre eux. role(i, j) : rôle de la face ; w[i] : part de l'anneau i."""
        vs = [[s.vert(p, w[i]) for p in r] for i, r in enumerate(rows)]
        n = len(rows[0])
        for i in range(len(rows) - 1):
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                s.face((vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]), role(i, j) if callable(role) else role)
        return vs

    def tube(s, path, radii, sides, role, w):
        """Tube le long d'un chemin, repère transporté."""
        P = [Vector(p) for p in path]
        n = len(P)
        T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
        N = Vector((0, 1, 0))
        rows = []
        for i in range(n):
            N = (N - T[i] * N.dot(T[i])).normalized()
            B = T[i].cross(N)
            rows.append([P[i] + (N * math.cos(2 * math.pi * k / sides) + B * math.sin(2 * math.pi * k / sides)) * radii[i] for k in range(sides)])
        return s.rings(rows, role, w)

    def blob(s, c, r, seg, rings, role, w, rot=None, n=2.0):
        """Ellipsoïde de rayons r autour de c ; n > 2 : plus carré."""
        c = Vector(c)
        M = rot or Matrix.Identity(3)
        q = lambda v: math.copysign(abs(v) ** (2 / n), v)
        top = s.vert(c + M @ Vector((0, r[1], 0)), w)
        bot = s.vert(c - M @ Vector((0, r[1], 0)), w)
        rows = []
        for i in range(1, rings):
            a = math.pi * i / rings
            rows.append([c + M @ Vector((r[0] * q(math.sin(a)) * q(math.cos(2 * math.pi * (k + 0.5) / seg)), r[1] * q(math.cos(a)),
                                         r[2] * q(math.sin(a)) * q(math.sin(2 * math.pi * (k + 0.5) / seg)))) for k in range(seg)])
        vs = s.rings(rows, role, [w] * len(rows))
        for k in range(seg):
            s.face((top, vs[0][k], vs[0][(k + 1) % seg]), role)
            s.face((bot, vs[-1][(k + 1) % seg], vs[-1][k]), role)

    def finish(s, sharp=48.0):
        bm = s.bm
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            r, m = s.role[f]
            for l in f.loops:
                l[uv].uv = (r, 1.0 - m / 64.0)        # l'export glTF retourne V
        bm.verts.index_update()
        ws = [s.w[v] for v in bm.verts]
        bmesh.ops.transform(bm, matrix=G2B, verts=bm.verts)
        me = bpy.data.meshes.new(s.name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(sharp))
        me.materials.append(bpy.data.materials.get('pilote') or bpy.data.materials.new('pilote'))      # le jeu met la sienne
        me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
        me.color_attributes.active_color = me.color_attributes['AO']
        for d in me.color_attributes['AO'].data:
            d.color = (1.0, 1.0, 1.0, 1.0)
        o = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(o)
        return o, ws


# ---------------------------------------------------------------- casque
A = 0.128                                             # demi-largeur
COLS = [-0.84, -0.64, -0.40, -0.15, 0.15, 0.40, 0.64, 0.84]
# bandes du haut de la visière, par l'arrière, jusqu'à son bas : plus serrées sous la visière, pour la mentonnière
AROUND = [0.0, 0.078, 0.158, 0.238, 0.318, 0.398, 0.478, 0.558, 0.638, 0.722, 0.806, 0.884, 0.950, 1.0]
VIS = (-0.040, 0.030, 0.050)                          # visière : bas, bandeau pare-soleil, haut


def shell(x, th):
    """Point de la coque : x en part de la demi-largeur, th en degrés (0 devant, 90 dessus, 180 derrière)."""
    k = (1.0 - abs(x) ** 2.4) ** (1 / 2.1) if abs(x) < 1 else 0.0
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    u = (th + 180) % 360 - 180
    ry, rz, n = 0.137, 0.143 if c < 0 else 0.139, 2.0
    if -90 < u < -8:                                  # mentonnière : avancée et plus carrée, elle s'efface vers les côtés
        t = min(1.0, (-8 - u) / 20) * (1 - 0.45 * abs(x))
        rz, n = rz + 0.022 * t, 2.0 + 1.6 * t
    elif 188 < th < 256:                              # nuque rentrée
        rz *= 1.0 - 0.10 * (1.0 - ((th - 222) / 34) ** 2)
    r = k / ((abs(c) / rz) ** n + (abs(s) / ry) ** n) ** (1 / n)
    return Vector((x * A, max(r * s, -0.128), r * c))


def build_head():
    p = Part('tete')
    rows = []
    for j in range(len(AROUND) + 1):
        row = []
        for x in COLS:
            k = (1.0 - abs(x) ** 2.4) ** (1 / 2.1)
            at = lambda y: math.degrees(math.asin(max(-0.95, min(0.95, y / (k * 0.137)))))
            lo, mid, hi = at(VIS[0]), at(VIS[1]), at(VIS[2])
            row.append(shell(x, lo if j == 0 else mid if j == 1 else hi + (360 + lo - hi) * AROUND[j - 2]))
        rows.append(row)
    n = len(rows)
    vs = [[p.vert(q) for q in r] for r in rows]
    ear = [p.vert((sx * A, 0.004, -0.004)) for sx in (-1, 1)]

    def paint(j, c):
        """Rôle et motifs d'une face : bande j (0 visière, 1 bandeau, 2… vers l'arrière), colonne c (-1 et 7 : oreilles)."""
        if j == 0 and 0 <= c <= 6:
            return VISOR, 0
        if j == 1 and 0 <= c <= 6:
            return LINE, 0
        i = j - 2
        if i < 0:
            return HELMET, 0
        on = (0, 2 <= c <= 4, c in (2, 4), 1 <= c <= 5 and (i + c) % 2 == 0, i >= 6, i % 2 == 1)
        return HELMET, sum(1 << t for t in range(1, MOTIFS) if on[t])

    for j in range(n):
        k = (j + 1) % n
        for c in range(len(COLS) - 1):
            p.face((vs[j][c], vs[j][c + 1], vs[k][c + 1], vs[k][c]), *paint(j, c))
        p.face((ear[0], vs[j][0], vs[k][0]), *paint(j, -1))
        p.face((ear[1], vs[k][-1], vs[j][-1]), *paint(j, 7))
    return p


# ---------------------------------------------------------------- buste
SEG = 12
# hauteur, demi-largeur, demi-épaisseur, recul, part (du bassin au cou)
TORSO = [(-0.800, 0.160, 0.105, 0.015, 1.00), (-0.660, 0.152, 0.100, 0.000, 1.00), (-0.500, 0.166, 0.108, -0.020, 1.00),
         (-0.360, 0.186, 0.114, -0.045, 1.00), (-0.275, 0.192, 0.104, -0.062, 0.95), (-0.214, 0.162, 0.090, -0.064, 0.80),
         (-0.172, 0.100, 0.084, -0.046, 0.40)]


def section(y, hx, hz, cz, n=2.5):
    r = []
    for k in range(SEG):
        a = 2 * math.pi * (k + 0.5) / SEG
        c, s = math.cos(a), math.sin(a)
        r.append(Vector((hx * math.copysign(abs(c) ** (2 / n), c), y, cz + hz * math.copysign(abs(s) ** (2 / n), s))))
    return r


def front(x, y):
    """Devant du torse en (x, y) : le harnais y est posé."""
    for a, b in zip(TORSO, TORSO[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            hx, hz, cz = (a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
            return cz + hz * max(0.0, 1.0 - min(1.0, abs(x) / hx) ** 2.5) ** (1 / 2.5)
    return 0.0


def build_body():
    p = Part('buste')
    # épaulettes de la couleur du liseré
    p.rings([section(*t[:4]) for t in TORSO], lambda i, j: LINE if i == 4 else SUIT, [t[4] for t in TORSO])
    # col : monte jusque sous le casque, la tête ne flotte plus ; bord de la couleur du liseré
    col = [(-0.182, 0.102, 0.086, -0.048, 0.40), (-0.152, 0.088, 0.083, -0.030, 0.2), (-0.137, 0.084, 0.081, -0.022, 0.1), (-0.100, 0.078, 0.078, -0.014, 0.0)]
    p.rings([section(*t[:4], n=2.1) for t in col], lambda i, j: LINE if i == 2 else SUIT, [t[4] for t in col])
    # bretelles du harnais, de derrière l'épaule à la boucle
    for sx in (-1, 1):
        f = lambda x, y: ((x, y, front(x, y) + 0.009), 0.024)
        pts = [((0.100, -0.300, -0.158), 0.024), ((0.106, -0.214, -0.150), 0.024), ((0.110, -0.163, -0.066), 0.024),
               f(0.104, -0.216), f(0.094, -0.300), f(0.068, -0.430), f(0.028, -0.610)]
        rows = [[p.vert((sx * (q[0] + e * h), q[1], q[2]), 1.0) for e in (-1, 1)] for q, h in pts]
        for a, b in zip(rows, rows[1:]):
            q = (a[0], a[1], b[1], b[0])
            p.face(q if sx < 0 else tuple(reversed(q)), DARK)
    z = front(0.0, -0.625) + 0.012
    hub = p.vert((0, -0.625, z + 0.012), 1.0)
    rim = [p.vert((0.040 * math.cos(math.pi * k / 3), -0.625 + 0.040 * math.sin(math.pi * k / 3), z), 1.0) for k in range(6)]
    for k in range(6):
        p.face((hub, rim[k], rim[(k + 1) % 6]), DARK)
    return p


# ---------------------------------------------------------------- bras, gants, jambes
def build_arms():
    p = Part('bras')
    for sx in (-1, 1):
        path = [(0.150, -0.262, -0.062), (0.200, -0.312, -0.020), (0.226, -0.400, 0.070), (0.226, -0.452, 0.160), (0.200, -0.405, 0.275), (0.174, -0.346, 0.360)]
        w = [0.0, 0.05, 0.25, 0.45, 0.8, 1.0]
        # le liseré suit le côté extérieur de la manche
        p.tube([(sx * x, y, z) for x, y, z in path], [0.052, 0.057, 0.051, 0.046, 0.040, 0.033], 8,
               lambda i, j, k=(6 if sx > 0 else 1): LINE if j == k else SUIT, w)
        g = Matrix.Rotation(math.radians(24), 3, 'X') @ Matrix.Rotation(math.radians(-sx * 10), 3, 'Y')
        p.blob((sx * 0.168, -0.324, 0.402), (0.031, 0.046, 0.040), 8, 4, DARK, 1.0, g, 2.9)
    return p


def build_legs():
    p = Part('jambes')
    for sx in (-1, 1):
        path = [(0.088, -0.772, -0.010), (0.106, -0.708, 0.250), (0.112, -0.676, 0.400), (0.110, -0.735, 0.470), (0.098, -0.930, 0.530)]
        p.tube([(sx * x, y, z) for x, y, z in path], [0.078, 0.068, 0.061, 0.055, 0.044], 7,
               lambda i, j, k=(5 if sx > 0 else 1): LINE if j == k else SUIT, [0.0, 0.0, 0.0, 0.2, 1.0])
        # botte
        lo = [(sx * 0.098 + x, -0.990, z) for x in (-0.042, 0.042) for z in (0.478, 0.690)]
        hi = [(sx * 0.098 + x * 0.9, y, z) for x in (-0.042, 0.042) for y, z in ((-0.905, 0.488), (-0.945, 0.672))]
        v = [p.vert(q, 1.0) for q in lo + hi]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            p.face([v[i] for i in f], DARK)
    return p


# ---------------------------------------------------------------- cuisson, export
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SPP
    sc.world = bpy.data.worlds.new('monde')
    sc.world.light_settings.distance = 0.20           # portée de l'occlusion cuite (m)
    return sc


def main():
    sc = reset()
    objs = [b().finish() for b in (build_head, build_body, build_arms, build_legs)]
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.select_all(action='DESELECT')
    for o, _ in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0][0]
    bpy.ops.object.bake(type='AO')
    for o, ws in objs:
        for d, w in zip(o.data.color_attributes['AO'].data, ws):
            d.color = (0.25 + 0.75 * d.color[0] ** 0.8, w, 0.0, 1.0)      # occlusion adoucie : le jeu ajoute la sienne
    if PREVIEW:
        preview(sc, [o for o, _ in objs])
    os.makedirs(os.path.dirname(OUTS[0]), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o, _ in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUTS[0], export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_extras=False,
                              export_vertex_color='ACTIVE')
    for f in OUTS[1:]:
        shutil.copyfile(OUTS[0], f)
    tri = [sum(len(q.vertices) - 2 for q in o.data.polygons) for o, _ in objs]
    print('PILOTE', OUTS, 'triangles', dict(zip([o.name for o, _ in objs], tri)), sum(tri), 'octets', os.path.getsize(OUTS[0]), flush=True)


def preview(sc, objs):
    """Planche de contrôle : les 6 motifs, de trois quarts avant et arrière."""
    pal = {SUIT: (0.028, 0.158, 0.392), LINE: (0.839, 0.791, 0.686), HELMET: (1.0, 0.144, 0.0065), DARK: (0.015, 0.015, 0.016), VISOR: (0.006, 0.007, 0.009)}
    mats = {}
    for r, c in pal.items():
        m = mats[r] = bpy.data.materials.new('r%d' % r)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Roughness'].default_value = 0.2 if r in (HELMET, VISOR) else 0.85
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.66, 1)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(48), 0, math.radians(35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 70
    sc.render.resolution_x, sc.render.resolution_y = 330, 410
    sc.cycles.samples = 12
    keep = [[tuple(l.uv) for l in o.data.uv_layers[0].data] for o in objs]
    for o in objs:
        o.data.materials.clear()
        for r in range(5):
            o.data.materials.append(mats[r])
    os.makedirs(PREVIEW, exist_ok=True)
    for t in range(MOTIFS):
        for o, uv in zip(objs, keep):
            for q in o.data.polygons:
                r, v = uv[q.loop_start]
                r = int(round(r))
                m = int(round((1 - v) * 64))
                q.material_index = LINE if r == HELMET and m >> t & 1 else r
        for name, (px, py, pz), (tx, ty, tz) in (('av', (1.25, 0.25, 2.1), (0, -0.34, 0.12)), ('ar', (1.6, 0.5, -1.7), (0, -0.25, 0.0)), ('co', (-2.3, 0.05, 0.6), (0, -0.42, 0.18))):
            if name != 'av' and t % 2 == 0:
                continue
            cam.location = G2B @ Vector((px, py, pz))
            d = (G2B @ Vector((tx, ty, tz))) - cam.location
            cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(PREVIEW, '%s%d.png' % (name, t))
            bpy.ops.render.render(write_still=True)
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials['pilote'])
        for q in o.data.polygons:
            q.material_index = 0
    for ob in (sun, cam):
        bpy.data.objects.remove(ob, do_unlink=True)


main()
