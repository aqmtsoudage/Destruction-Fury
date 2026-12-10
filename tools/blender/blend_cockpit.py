"""Blender 4.0+ : habitacle de stock-car pour la vue cockpit de Destruction Fury !

Construit un kit de pièces modulaires, cuit l'occlusion ambiante par sommet (Cycles, cuisson
« AO » vers l'attribut de couleur des sommets) dans une disposition de référence (une berline),
puis exporte assets/vehicles/cockpit/cockpit.glb, un nœud par pièce :

  dash         tableau de bord (dessus en vinyle grainé, face en plastique, console centrale,
               aérateurs, boîte à gants, plaque « autoradio supprimé », interrupteurs, démarreur)
  binnacle     casquette du combiné : compte-tours, compteur, température, essence, témoins
  needle       aiguille (pivot au centre du cadran, pointe vers +y)
  wheel_car    volant sport 3 branches (jante gainée, repère à midi, branches ajourées, moyeu)
  wheel_truck  grand volant de camion / car (bakélite, 4 branches)
  glove_*_L/R  gants qui tiennent la jante (dans le repère du volant)
  column       colonne de direction et commodos (dans le repère du volant, vers +z)
  sleeve       manche de combinaison (longueur 1 suivant +z) : bras et avant-bras
  seat         siège baquet, harnais 5 points, buste et jambes du pilote
  shifter      levier de vitesses et soufflet
  mirror       rétroviseur intérieur (fixation au pare-brise)
  visor        pare-soleil replié (charnière)
  tube, pad, joint   arceau-cage : tube (longueur 1 suivant +z), mousse, nœud soudé
  net          filet de fenêtre côté pilote (0,62 x 0,32 m)
  floor        plancher et tunnel (1 x 1 m)

Repère des pièces : celui du jeu (x à gauche, y en haut, z vers l'avant), converti pour Blender
en (x, -z, y) ; l'export glTF (+Y en haut) rend le repère du jeu. Les matériaux (ck_*) ne servent
qu'à nommer les surfaces : le jeu (scripts/vehicle/car_cockpit.gd) les remplace par les siens
(textures de assets/vehicles/cockpit, faites par tools/blender/post_cockpit.py).

Lancement : blender -b -P tools/blender/blend_cockpit.py
Variables : OUT (dossier de sortie), SPP (échantillons de la cuisson, 64), PREVIEW=1 (rendu
de contrôle depuis l'œil du pilote dans PREVIEW_DIR/preview.png, à défaut OUT/preview.png : à ne pas commiter).
Avec la version de Blender des distributions Linux, le module numpy (utilisé par l'export glTF)
peut manquer : PYTHONPATH=<dossier contenant numpy pour le Python de Blender>.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', os.path.normpath(os.path.join(HERE, '..', '..', 'assets', 'vehicles', 'cockpit')))
SPP = int(os.environ.get('SPP', '64'))
PREVIEW = os.environ.get('PREVIEW', '0') == '1'
os.makedirs(OUT, exist_ok=True)

# jeu (x, y, z) -> Blender (x, -z, y)
G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
ATLAS = 1024.0

# Couleurs de contrôle (rendu PREVIEW seulement) : (couleur, métal, rugosité)
MATS = {
    'ck_vinyl': ((0.035, 0.034, 0.033), 0.0, 0.7), 'ck_plastic': ((0.03, 0.03, 0.03), 0.0, 0.55),
    'ck_alu': ((0.6, 0.6, 0.62), 1.0, 0.35), 'ck_chrome': ((0.8, 0.8, 0.8), 1.0, 0.12),
    'ck_red': ((0.6, 0.03, 0.02), 0.0, 0.4), 'ck_leather': ((0.03, 0.03, 0.03), 0.0, 0.6),
    'ck_marker': ((0.8, 0.5, 0.02), 0.0, 0.6), 'ck_dark': ((0.006, 0.006, 0.006), 0.0, 0.8),
    'ck_gauge': ((0.02, 0.02, 0.02), 0.0, 0.4), 'ck_warn': ((0.02, 0.02, 0.02), 0.0, 0.4),
    'ck_label': ((0.6, 0.6, 0.6), 0.0, 0.5), 'ck_needle': ((0.9, 0.25, 0.02), 0.0, 0.4),
    'ck_fabric': ((0.03, 0.03, 0.035), 0.0, 0.9), 'ck_shell': ((0.02, 0.02, 0.022), 0.1, 0.35),
    'ck_webbing': ((0.45, 0.03, 0.03), 0.0, 0.8), 'ck_glove': ((0.03, 0.03, 0.03), 0.0, 0.55),
    'ck_suit': ((0.5, 0.12, 0.02), 0.0, 0.85), 'ck_cage': ((0.5, 0.5, 0.48), 0.6, 0.5),
    'ck_foam': ((0.015, 0.015, 0.015), 0.0, 0.95), 'ck_mirror': ((0.9, 0.9, 0.9), 1.0, 0.03),
    'ck_floor': ((0.05, 0.05, 0.05), 0.5, 0.6), 'ck_rubber': ((0.02, 0.02, 0.02), 0.0, 0.9),
    'ck_bakelite': ((0.012, 0.012, 0.012), 0.0, 0.25),
}


# ---------------------------------------------------------------- scène
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SPP
    w = bpy.data.worlds.new('monde')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.85, 0.9, 1.0)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    w.light_settings.distance = 0.22       # portée de l'occlusion cuite (m)
    return sc


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c, met, r = MATS.get(name, ((0.5, 0.5, 0.5), 0.0, 0.5))
    b.inputs['Base Color'].default_value = (*c, 1.0)
    b.inputs['Metallic'].default_value = met
    b.inputs['Roughness'].default_value = r
    return m


def v3(p):
    return Vector((float(p[0]), float(p[1]), float(p[2])))


def rot_to(axis):
    """Matrice qui amène +z sur axis."""
    a = v3(axis).normalized()
    return Vector((0, 0, 1)).rotation_difference(a).to_matrix().to_4x4()


# ---------------------------------------------------------------- construction (repère du jeu)
class Part:
    """Maillage en cours de construction (bmesh) dans le repère du jeu, avec ses matériaux."""

    def __init__(s, name):
        s.name = name
        s.bm = bmesh.new()
        s.mats = []
        s.uv = {}          # face -> [(u, v)...] (coordonnées d'atlas imposées)
        s.keep = set()     # faces orientées à la main (décors plats) : pas de recalcul des normales

    def mi(s, mat):
        if mat not in s.mats:
            s.mats.append(mat)
        return s.mats.index(mat)

    def faces_since(s, before):
        return [f for f in s.bm.faces if f not in before]

    def snap(s):
        return set(s.bm.faces)

    def tag(s, faces, mat):
        i = s.mi(mat)
        for f in faces:
            f.material_index = i
        return faces

    # --- primitives
    def box(s, c, size, mat, bev=0.0, seg=2, rot=None):
        b0 = s.snap()
        r = bmesh.ops.create_cube(s.bm, size=1.0)
        M = Matrix.Translation(v3(c)) @ (rot if rot is not None else Matrix.Identity(4)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.transform(s.bm, matrix=M, verts=r['verts'])
        if bev > 0.0:
            edges = list({e for v in r['verts'] for e in v.link_edges})
            bmesh.ops.bevel(s.bm, geom=edges, offset=bev, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        return s.tag(s.faces_since(b0), mat)

    def cyl(s, p0, p1, r0, r1, mat, seg=16, caps=True):
        p0 = v3(p0); p1 = v3(p1)
        d = p1 - p0
        b0 = s.snap()
        M = Matrix.Translation((p0 + p1) * 0.5) @ rot_to(d)
        bmesh.ops.create_cone(s.bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=d.length, matrix=M)
        return s.tag(s.faces_since(b0), mat)

    def sphere(s, c, r, mat, seg=16, rings=8, scale=(1, 1, 1), rot=None):
        b0 = s.snap()
        M = Matrix.Translation(v3(c)) @ (rot if rot is not None else Matrix.Identity(4)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        bmesh.ops.create_uvsphere(s.bm, u_segments=seg, v_segments=rings, radius=r, matrix=M)
        return s.tag(s.faces_since(b0), mat)

    def grid(s, pts, mat, closed_u=False, closed_v=False):
        """Surface en grille : pts[i][j] (i le long de u, j le long de v)."""
        nu = len(pts); nv = len(pts[0])
        vs = [[s.bm.verts.new(v3(p)) for p in row] for row in pts]
        fs = []
        for i in range(nu if closed_u else nu - 1):
            for j in range(nv if closed_v else nv - 1):
                i2 = (i + 1) % nu; j2 = (j + 1) % nv
                fs.append(s.bm.faces.new((vs[i][j], vs[i2][j], vs[i2][j2], vs[i][j2])))
        s.tag(fs, mat)
        return vs, fs

    def sweep(s, path, radius, mat, sides=10, caps=True, sec=None):
        """Tube le long d'un chemin (repères transportés). radius : nombre ou liste ; sec : (largeur, épaisseur)
        pour une sangle plate (la largeur suit la normale initiale)."""
        P = [v3(p) for p in path]
        n = len(P)
        T = []
        for i in range(n):
            t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
            T.append(t)
        ref = Vector((0, 1, 0)) if abs(T[0].y) < 0.9 else Vector((1, 0, 0))
        N = (ref - T[0] * ref.dot(T[0])).normalized()
        rings = []
        for i in range(n):
            if i > 0:
                N = (N - T[i] * N.dot(T[i])).normalized()
            Bv = T[i].cross(N)
            r = radius[i] if isinstance(radius, (list, tuple)) else radius
            ring = []
            if sec:
                w, h = sec
                for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    ring.append(P[i] + Bv * (a * w * 0.5) + N * (b * h * 0.5))
            else:
                for k in range(sides):
                    a = 2.0 * math.pi * k / sides
                    ring.append(P[i] + (N * math.cos(a) + Bv * math.sin(a)) * r)
            rings.append(ring)
        vs, fs = s.grid(rings, mat, closed_v=True)
        if caps:
            for row, flip in ((vs[0], True), (vs[-1], False)):
                f = s.bm.faces.new(list(reversed(row)) if flip else row)
                s.tag([f], mat)
                fs.append(f)
        return fs

    def torus(s, c, R, r, mat, a0=0.0, a1=2 * math.pi, nu=48, nv=10, rz=None, closed=True, mat_fn=None):
        """Tore dans le plan xy (axe z) ; rz : demi-épaisseur suivant z (section ovale)."""
        c = v3(c)
        rz = rz if rz is not None else r
        full = closed and abs(a1 - a0 - 2 * math.pi) < 1e-6
        cnt = nu if full else nu + 1
        pts = []
        for i in range(cnt):
            a = a0 + (a1 - a0) * i / nu
            ca, sa = math.cos(a), math.sin(a)
            row = []
            for j in range(nv):
                b = 2.0 * math.pi * j / nv
                rr = R + r * math.cos(b)
                row.append(c + Vector((rr * ca, rr * sa, rz * math.sin(b))))
            pts.append(row)
        vs, fs = s.grid(pts, mat, closed_u=full, closed_v=True)
        if mat_fn:
            for k, f in enumerate(fs):
                i = k // nv
                f.material_index = s.mi(mat_fn(a0 + (a1 - a0) * (i + 0.5) / nu))
        return fs

    def disc(s, c, r, normal, mat, seg=32, uv_rect=None):
        """Disque plat ; uv_rect = (x0, y0, x1, y1) en pixels d'atlas (image vers le bas)."""
        c = v3(c)
        R = rot_to(normal).to_3x3()
        vs = [s.bm.verts.new(c + R @ Vector((math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r, 0)))
              for k in range(seg)]
        f = s.bm.faces.new(vs)
        s.tag([f], mat)
        s.keep.add(f)
        if uv_rect:
            # cadran tourné vers -z : la gauche du pilote (+x) est la gauche de l'image
            x0, y0, x1, y1 = uv_rect
            uvs = []
            for v in vs:
                d = v.co - c
                u = (x0 + x1) * 0.5 - d.x / r * (x1 - x0) * 0.5
                vv = (y0 + y1) * 0.5 - d.y / r * (y1 - y0) * 0.5
                uvs.append((u / ATLAS, 1.0 - vv / ATLAS))
            s.uv[f] = uvs
        return [f]

    def quad(s, corners, mat, uv_rect=None):
        """Quadrilatère (4 coins dans l'ordre bas-gauche, bas-droite, haut-droite, haut-gauche vus du pilote)."""
        vs = [s.bm.verts.new(v3(p)) for p in corners]
        f = s.bm.faces.new(vs)
        s.tag([f], mat)
        s.keep.add(f)
        if uv_rect:
            x0, y0, x1, y1 = uv_rect
            s.uv[f] = [(x0 / ATLAS, 1 - y1 / ATLAS), (x1 / ATLAS, 1 - y1 / ATLAS), (x1 / ATLAS, 1 - y0 / ATLAS), (x0 / ATLAS, 1 - y0 / ATLAS)]
        return [f]

    def extrude(s, prof, xs, mat_fn, caps=True, warp=None):
        """Profil fermé (y, z) extrudé suivant x (stations xs) ; mat_fn(i) : matériau du segment i du profil ;
        warp(x, y, z) -> (x, y, z) déforme chaque sommet."""
        rows = []
        for x in xs:
            row = []
            for (y, z) in prof:
                p = (x, y, z) if warp is None else warp(x, y, z)
                row.append(p)
            rows.append(row)
        vs, fs = s.grid(rows, 'ck_plastic', closed_v=True)
        npf = len(prof)
        for k, f in enumerate(fs):
            f.material_index = s.mi(mat_fn(k % npf))
        if caps:
            for row, flip in ((vs[0], False), (vs[-1], True)):
                f = s.bm.faces.new(list(reversed(row)) if flip else row)
                f.material_index = s.mi(mat_fn(-1))
                fs.append(f)
        return fs

    # --- fin
    def finish(s, loc=(0, 0, 0), rot=None, scale=(1, 1, 1), recalc=True, ao=True):
        bm = s.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f not in s.keep])
        bm.normal_update()
        uvl = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            if f in s.uv:
                for l, uv in zip(f.loops, s.uv[f]):
                    l[uvl].uv = uv
                continue
            # projection sur la face la plus parallèle (coordonnées en mètres)
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            a, b = [i for i in range(3) if i != ax]
            sg = 1.0 if n[ax] >= 0 else -1.0
            for l in f.loops:
                co = l.vert.co
                l[uvl].uv = (co[a] * sg, co[b])
        bmesh.ops.transform(bm, matrix=G2B, verts=bm.verts)
        me = bpy.data.meshes.new(s.name)
        bm.to_mesh(me)
        bm.free()
        for m in s.mats:
            me.materials.append(material(m))
        for p in me.polygons:
            p.use_smooth = True
        if hasattr(me, 'use_auto_smooth'):
            me.use_auto_smooth = True
            me.auto_smooth_angle = math.radians(42)
        elif hasattr(me, 'set_sharp_from_angle'):
            me.set_sharp_from_angle(angle=math.radians(42))
        if ao:
            me.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT')
            me.color_attributes.active_color = me.color_attributes['AO']
            for d in me.color_attributes['AO'].data:
                d.color = (1.0, 1.0, 1.0, 1.0)
        o = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(o)
        place(o, loc, rot, scale)
        return o


def place(o, loc, rot=None, scale=(1, 1, 1)):
    """Place un objet dans la disposition de référence (repère du jeu)."""
    R = rot if rot is not None else Matrix.Identity(4)
    M = G2B @ Matrix.Translation(v3(loc)) @ R @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0)) @ G2B.inverted()
    o.matrix_world = M


def rx(a):
    return Matrix.Rotation(a, 4, 'X')


def ry(a):
    return Matrix.Rotation(a, 4, 'Y')


def rz(a):
    return Matrix.Rotation(a, 4, 'Z')


# ================================================================ tableau de bord
# Repère : origine au bas du pare-brise (milieu), demi-largeur 0,75 m, profondeur 0,55 m vers -z.
DASH_HW = 0.75
DASH_D = 0.55
DASH_PROF = [  # (y, z), contour fermé : dessus (du pare-brise vers le pilote), face, dessous, tablier
    (-0.012, 0.03), (0.004, -0.02), (0.012, -0.10), (0.014, -0.20), (0.011, -0.30), (0.004, -0.38),
    (-0.007, -0.445), (-0.022, -0.500), (-0.042, -0.530), (-0.068, -0.548),
    (-0.10, -0.554), (-0.16, -0.552), (-0.22, -0.546), (-0.265, -0.534),
    (-0.295, -0.515), (-0.33, -0.475), (-0.37, -0.41), (-0.42, -0.345), (-0.47, -0.285),
    (-0.52, -0.22), (-0.56, -0.12), (-0.56, 0.0), (-0.45, 0.04), (-0.25, 0.045), (-0.08, 0.04),
]
DASH_TOP = 10   # segments 0..9 : dessus en vinyle


def dash_warp(x, y, z):
    # Les coins avant reculent (pare-brise arrondi aux montants), le côté passager est un peu moins profond.
    u = min(1.0, abs(x) / DASH_HW)
    front = max(0.0, 1.0 + z / 0.25)          # 1 au pare-brise, 0 à 25 cm
    z2 = z - 0.16 * u ** 4 * front
    y2 = y - 0.03 * u ** 6 * front
    if x < -0.2 and z < -0.3:                 # côté passager (x < 0) : face reculée de 4 cm
        k = min(1.0, (-x - 0.2) / 0.25)
        z2 += 0.04 * k * min(1.0, (-z - 0.3) / 0.2)
    return (x, y2, z2)


def build_dash():
    p = Part('dash')
    xs = [-DASH_HW + 2 * DASH_HW * i / 40 for i in range(41)]
    p.extrude(DASH_PROF, xs, lambda i: 'ck_vinyl' if 0 <= i < DASH_TOP else 'ck_plastic', warp=dash_warp)
    # Fente de désembuage le long du pare-brise
    p.box((0, 0.0135, -0.045), (1.1, 0.004, 0.018), 'ck_dark')
    # Console centrale : bloc qui descend jusqu'au tunnel, en saillie de 3 cm
    p.box((0, -0.33, -0.535), (0.30, 0.46, 0.08), 'ck_plastic', bev=0.012)
    p.box((0, -0.64, -0.40), (0.26, 0.18, 0.34), 'ck_plastic', bev=0.02)
    # Aérateurs centraux : cadre + lamelles
    for sx in (-1, 1):
        cx = sx * 0.07
        p.box((cx, -0.135, -0.576), (0.115, 0.06, 0.006), 'ck_dark')
        for k in range(4):
            p.box((cx, -0.115 - k * 0.013, -0.58), (0.105, 0.004, 0.012), 'ck_plastic', rot=rx(math.radians(-15)))
    # Plaque « autoradio supprimé » (aluminium riveté)
    p.box((0, -0.215, -0.578), (0.19, 0.07, 0.004), 'ck_alu', bev=0.002, seg=1)
    for (a, b) in ((-0.085, -0.188), (0.085, -0.188), (-0.085, -0.242), (0.085, -0.242)):
        p.cyl((a, b, -0.58), (a, b, -0.583), 0.004, 0.003, 'ck_chrome', seg=8)
    # Panneau d'interrupteurs : plaque, 4 inverseurs (gauche -> droite vus du pilote), démarreur rouge, étiquettes
    p.box((0, -0.32, -0.578), (0.22, 0.09, 0.004), 'ck_alu', bev=0.002, seg=1)
    for k in range(4):
        x = 0.075 - k * 0.04
        p.cyl((x, -0.31, -0.58), (x, -0.31, -0.592), 0.008, 0.007, 'ck_chrome', seg=10)
        p.cyl((x, -0.31, -0.59), (x, -0.296, -0.612), 0.0025, 0.0022, 'ck_chrome', seg=6)
        p.sphere((x, -0.296, -0.612), 0.0035, 'ck_chrome', seg=8, rings=4)
        # étiquette (atlas : bande des étiquettes, 128 px par case)
        p.quad([(x + 0.016, -0.342, -0.5805), (x - 0.016, -0.342, -0.5805), (x - 0.016, -0.330, -0.5805), (x + 0.016, -0.330, -0.5805)],
               'ck_label', uv_rect=(k * 128 + 4, 964, k * 128 + 124, 1020))
    p.cyl((-0.095, -0.32, -0.58), (-0.095, -0.32, -0.588), 0.013, 0.013, 'ck_chrome', seg=16)
    p.cyl((-0.095, -0.32, -0.586), (-0.095, -0.32, -0.597), 0.0095, 0.0095, 'ck_red', seg=16)
    # Boîte à gants côté passager
    p.box((-0.42, -0.205, -0.548), (0.36, 0.12, 0.012), 'ck_plastic', bev=0.004)
    p.cyl((-0.42, -0.16, -0.552), (-0.42, -0.16, -0.558), 0.008, 0.008, 'ck_chrome', seg=10)
    # Aérateurs ronds aux extrémités
    for sx in (-1, 1):
        x = sx * 0.66
        p.cyl((x, -0.12, -0.545), (x, -0.12, -0.556), 0.04, 0.04, 'ck_plastic', seg=20)
        p.cyl((x, -0.12, -0.552), (x, -0.12, -0.5565), 0.03, 0.03, 'ck_dark', seg=20)
        for k in range(3):
            p.box((x, -0.12 + (k - 1) * 0.016, -0.558), (0.056, 0.003, 0.01), 'ck_plastic')
    # Autocollant (cible de l'atlas : case 4 de la bande des étiquettes)
    p.quad([(-0.30, -0.115, -0.5565), (-0.42, -0.115, -0.5565), (-0.42, -0.085, -0.5565), (-0.30, -0.085, -0.5565)],
           'ck_label', uv_rect=(4 * 128 + 4, 964, 6 * 128 - 4, 1020))
    return p


# ================================================================ combiné d'instruments
# Repère : origine au centre du combiné, cadrans dans le plan z = 0 tournés vers -z (le pilote).
DIALS = [  # (nom, x, y, rayon, rectangle d'atlas)
    ('tach', 0.064, 0.0, 0.054, (0, 0, 400, 400)),
    ('speed', -0.064, 0.0, 0.054, (400, 0, 800, 400)),
    ('temp', 0.156, -0.016, 0.027, (800, 0, 1000, 200)),
    ('fuel', -0.156, -0.016, 0.027, (800, 200, 1000, 400)),
]


def build_binnacle():
    p = Part('binnacle')
    # Fond et flancs
    p.box((0, -0.012, 0.07), (0.40, 0.184, 0.14), 'ck_plastic', bev=0.012)
    # Jupe qui descend dans le tableau de bord (cachée quand le combiné est bas)
    p.box((0, -0.40, 0.085), (0.34, 0.62, 0.10), 'ck_plastic', bev=0.01)
    # Casquette : profil (y, z) extrudé, coins arrondis par la déformation
    prof = [(0.076, 0.14), (0.094, 0.07), (0.098, 0.0), (0.093, -0.04), (0.083, -0.066), (0.066, -0.074),
            (0.061, -0.062), (0.076, -0.052), (0.084, -0.03), (0.086, 0.0), (0.082, 0.07), (0.064, 0.14)]

    def warp(x, y, z):
        u = abs(x) / 0.215
        return (x, y - 0.05 * u ** 6, z + 0.02 * u ** 4)
    xs = [-0.215 + 0.43 * i / 24 for i in range(25)]
    p.extrude(prof, xs, lambda i: 'ck_vinyl', warp=warp)
    # Joues latérales de la casquette
    for sx in (-1, 1):
        p.box((sx * 0.205, 0.035, 0.01), (0.012, 0.11, 0.15), 'ck_vinyl', bev=0.004)
    # Panneau noir des cadrans
    p.box((0, -0.012, -0.002), (0.385, 0.172, 0.004), 'ck_dark')
    # Cadrans, enjoliveurs et témoins
    for (nm, x, y, r, rect) in DIALS:
        p.disc((x, y, -0.0045), r, (0, 0, -1), 'ck_gauge', seg=40, uv_rect=rect)
        p.torus((x, y, -0.006), r + 0.004, 0.0032, 'ck_chrome', nu=40, nv=6)
    # Bande de 8 témoins sous les grands cadrans (atlas : rangée y 832..960, 128 px par témoin)
    w = 0.024
    for k in range(8):
        x1 = 0.096 - k * w
        x0 = x1 - w
        p.quad([(x1, -0.088, -0.0046), (x0, -0.088, -0.0046), (x0, -0.065, -0.0046), (x1, -0.065, -0.0046)],
               'ck_warn', uv_rect=(k * 128, 832, k * 128 + 128, 960))
    return p


def build_needle():
    p = Part('needle')
    # Aiguille effilée (dans le plan xy, pointe vers +y), légèrement devant le cadran (-z)
    pts = [(0.0021, -0.012), (0.0009, 0.047), (-0.0009, 0.047), (-0.0021, -0.012)]
    vs = [p.bm.verts.new((x, y, -0.006)) for (x, y) in pts]
    vb = [p.bm.verts.new((x, y, -0.004)) for (x, y) in pts]
    f = p.bm.faces.new(list(reversed(vs)))
    p.tag([f], 'ck_needle')
    for i in range(4):
        j = (i + 1) % 4
        p.tag([p.bm.faces.new((vs[i], vs[j], vb[j], vb[i]))], 'ck_needle')
    p.tag([p.bm.faces.new(vb)], 'ck_needle')
    p.cyl((0, 0, -0.0035), (0, 0, -0.0095), 0.0065, 0.0055, 'ck_dark', seg=16)
    return p


# ================================================================ volants
WHEELS = {
    # R jante, r section, branches (angles), enfoncement du moyeu, matériau de jante
    'car': dict(R=0.180, r=0.0155, rz=0.019, dish=0.03),
    'truck': dict(R=0.235, r=0.0135, rz=0.015, dish=0.07),
}
GRIP_A = math.radians(6.0)   # angle des mains depuis l'horizontale (9 h 15 - 3 h 15)


def build_wheel_car():
    w = WHEELS['car']
    p = Part('wheel_car')
    top = lambda a: 'ck_marker' if abs(((a - math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) < math.radians(5.5) else 'ck_leather'
    p.torus((0, 0, 0), w['R'], w['r'], 'ck_leather', nu=64, nv=12, rz=w['rz'], mat_fn=top)
    # Branches : plaques embouties (le moyeu est plus loin du pilote), deux trous (pastilles sombres)
    for a in (0.0, math.pi, -math.pi / 2):
        d = Vector((math.cos(a), math.sin(a), 0))
        n = Vector((-math.sin(a), math.cos(a), 0))
        rows = []
        for i in range(9):
            t = i / 8
            r = 0.030 + t * (w['R'] - 0.010 - 0.030)
            hw = 0.026 - 0.009 * t
            z = w['dish'] * (1 - t) ** 1.4 - 0.002
            rows.append([d * r + n * (-hw) + Vector((0, 0, z - 0.002)), d * r + n * hw + Vector((0, 0, z - 0.002)),
                         d * r + n * hw + Vector((0, 0, z + 0.002)), d * r + n * (-hw) + Vector((0, 0, z + 0.002))])
        vs, fs = p.grid(rows, 'ck_alu', closed_v=True)
        for row, flip in ((vs[0], True), (vs[-1], False)):
            p.tag([p.bm.faces.new(list(reversed(row)) if flip else row)], 'ck_alu')
        for t in (0.33, 0.62):
            r = 0.030 + t * (w['R'] - 0.040)
            z = w['dish'] * (1 - t) ** 1.4 - 0.0046
            # pastille inclinée comme la branche emboutie (normale de la surface z = f(r))
            dzdr = -1.4 * w['dish'] * (1 - t) ** 0.4 / (w['R'] - 0.040)
            nz = (d * dzdr + Vector((0, 0, -1))).normalized()
            p.disc(d * r + Vector((0, 0, z)), 0.0095 - 0.002 * t, nz, 'ck_dark', seg=16)
    # Moyeu, bouton de klaxon, logo, moyeu amovible
    dz = w['dish']
    p.cyl((0, 0, dz - 0.012), (0, 0, dz + 0.022), 0.042, 0.044, 'ck_plastic', seg=28)
    p.cyl((0, 0, dz - 0.022), (0, 0, dz - 0.010), 0.033, 0.035, 'ck_bakelite', seg=28)
    p.disc((0, 0, dz - 0.0225), 0.012, (0, 0, -1), 'ck_red', seg=20)
    p.cyl((0, 0, dz + 0.022), (0, 0, dz + 0.075), 0.027, 0.027, 'ck_alu', seg=20)
    return p


def build_wheel_truck():
    w = WHEELS['truck']
    p = Part('wheel_truck')
    p.torus((0, 0, 0), w['R'], w['r'], 'ck_bakelite', nu=72, nv=10, rz=w['rz'])
    dz = w['dish']
    for k in range(4):
        a = math.radians(35 + 90 * k) if k < 2 else math.radians(-35 - 90 * (k - 2))
        a = [math.radians(20), math.radians(160), math.radians(-60), math.radians(-120)][k]
        d = Vector((math.cos(a), math.sin(a), 0))
        p.sweep([d * 0.055 + Vector((0, 0, dz * 0.8)), d * 0.14 + Vector((0, 0, dz * 0.25)), d * (w['R'] - 0.006)], 0.0075, 'ck_bakelite', sides=8)
    p.cyl((0, 0, dz - 0.03), (0, 0, dz + 0.03), 0.055, 0.075, 'ck_bakelite', seg=28)
    p.cyl((0, 0, dz - 0.04), (0, 0, dz - 0.028), 0.04, 0.05, 'ck_plastic', seg=28)
    p.disc((0, 0, dz - 0.0405), 0.016, (0, 0, -1), 'ck_chrome', seg=20)
    return p


def build_glove(kind, side):
    """Gant (L : main gauche, à gauche du volant, côté +x) qui serre la jante. Repère du volant."""
    w = WHEELS[kind]
    R, r = w['R'], max(w['r'], w['rz'])
    th = GRIP_A if side == 'L' else math.pi - GRIP_A
    p = Part('glove_%s_%s' % (kind, side))
    c = Vector((math.cos(th) * R, math.sin(th) * R, 0))
    out = Vector((math.cos(th), math.sin(th), 0))           # vers l'extérieur de la jante
    t = Vector((-math.sin(th), math.cos(th), 0))             # le long de la jante (vers le haut à gauche)
    if side == 'R':
        t = -t
    ax = Vector((0, 0, 1))                                    # vers le tableau de bord
    rf = r + 0.0105                                           # rayon de l'axe des doigts autour de la jante
    # 4 doigts enroulés : de l'extérieur-côté pilote, par l'avant, jusqu'à l'intérieur
    for k in range(4):
        o = t * (0.026 - k * 0.0175)
        fr = 0.0098 - 0.0006 * abs(k - 1.5)
        path = []
        for i in range(9):
            phi = math.radians(-55 + (270 - 25 * (k == 3)) * i / 8)
            path.append(c + o + (out * math.cos(phi) + ax * math.sin(phi)) * rf)
        p.sweep(path, fr, 'ck_glove', sides=8)
    # Dos de la main, paume, pouce, manchette
    back = c + out * 0.030 - ax * 0.024 + t * 0.004
    M = Matrix((out, t, ax)).transposed().to_4x4()
    p.sphere(back, 1.0, 'ck_glove', seg=14, rings=8, scale=(0.027, 0.048, 0.030), rot=M)
    p.sphere(c - out * 0.004 - ax * 0.027 - t * 0.012, 1.0, 'ck_glove', seg=12, rings=6, scale=(0.022, 0.034, 0.016), rot=M)
    p.sweep([c + out * 0.018 - ax * 0.028 - t * 0.026, c - out * 0.010 - ax * 0.031 - t * 0.008, c - out * 0.024 - ax * 0.012 + t * 0.010],
            [0.011, 0.010, 0.009], 'ck_glove', sides=8)
    wrist = c + out * 0.052 - ax * 0.075 - t * 0.008
    p.sweep([back - ax * 0.01, wrist, wrist + (out * 0.012 - ax * 0.045)], [0.030, 0.034, 0.040], 'ck_glove', sides=12)
    return p, wrist


def build_column():
    p = Part('column')
    # Repère du volant : la colonne part du moyeu vers +z (dans le tableau de bord)
    p.cyl((0, -0.004, 0.10), (0, -0.02, 0.55), 0.045, 0.055, 'ck_plastic', seg=20)
    p.box((0, -0.03, 0.17), (0.11, 0.09, 0.14), 'ck_plastic', bev=0.02)
    for sx in (-1, 1):
        p.sweep([(sx * 0.05, -0.01, 0.13), (sx * 0.12, -0.005, 0.12), (sx * 0.15, 0.0, 0.112)], [0.006, 0.005, 0.005], 'ck_plastic', sides=8)
        p.sphere((sx * 0.152, 0.0, 0.112), 0.007, 'ck_plastic', seg=10, rings=6)
    p.cyl((-0.06, -0.035, 0.18), (-0.06, -0.035, 0.172), 0.012, 0.012, 'ck_chrome', seg=12)
    return p


def build_sleeve():
    p = Part('sleeve')
    rr = [0.040, 0.046, 0.048, 0.046, 0.043]
    path = [(0, 0, i / 4) for i in range(5)]
    p.sweep(path, rr, 'ck_suit', sides=12, caps=True)
    return p


# ================================================================ siège, harnais, pilote
def build_seat():
    p = Part('seat')
    rb = rx(math.radians(-14))   # dossier incliné vers l'arrière
    # assise et bourrelets de cuisses
    p.box((0, 0.03, 0.17), (0.38, 0.07, 0.42), 'ck_fabric', bev=0.025)
    for sx in (-1, 1):
        p.box((sx * 0.20, 0.07, 0.17), (0.06, 0.12, 0.42), 'ck_fabric', bev=0.025)
    # dossier, joues des côtes, des épaules et de la tête
    p.box((0, 0.45, -0.12), (0.40, 0.80, 0.06), 'ck_fabric', bev=0.025, rot=rb)
    p.box((0, 0.45, -0.16), (0.46, 0.84, 0.03), 'ck_shell', bev=0.012, rot=rb)
    for sx in (-1, 1):
        p.box((sx * 0.22, 0.30, -0.05), (0.05, 0.36, 0.20), 'ck_fabric', bev=0.02, rot=rb)
        p.box((sx * 0.235, 0.30, -0.08), (0.03, 0.40, 0.25), 'ck_shell', bev=0.01, rot=rb)
        p.box((sx * 0.21, 0.80, -0.14), (0.05, 0.14, 0.24), 'ck_fabric', bev=0.02, rot=rb)
    # pilote : buste, cuisses, jambes (combinaison)
    p.box((0, 0.40, 0.03), (0.38, 0.52, 0.22), 'ck_suit', bev=0.06, rot=rb)
    for sx in (-1, 1):
        p.sweep([(sx * 0.10, 0.12, 0.02), (sx * 0.12, 0.24, 0.46)], 0.075, 'ck_suit', sides=10)
        p.sweep([(sx * 0.12, 0.24, 0.46), (sx * 0.12, -0.18, 0.74)], [0.06, 0.05], 'ck_suit', sides=10)
        p.box((sx * 0.12, -0.21, 0.80), (0.10, 0.08, 0.22), 'ck_rubber', bev=0.02)
    # harnais 5 points : bretelles, ceinture, sangle d'entrejambe, boucle
    st = (0.048, 0.004)
    for sx in (-1, 1):
        p.sweep([(sx * 0.09, 0.80, -0.33), (sx * 0.10, 0.70, -0.05), (sx * 0.085, 0.60, 0.12), (sx * 0.05, 0.38, 0.165), (sx * 0.02, 0.21, 0.19)],
                0, 'ck_webbing', sec=st)
        p.sweep([(sx * 0.21, 0.06, -0.02), (sx * 0.17, 0.15, 0.13), (sx * 0.06, 0.19, 0.19)], 0, 'ck_webbing', sec=st)
    p.sweep([(0, 0.02, 0.30), (0, 0.12, 0.25), (0, 0.18, 0.2)], 0, 'ck_webbing', sec=st)
    p.cyl((0, 0.19, 0.195), (0, 0.19, 0.215), 0.035, 0.035, 'ck_chrome', seg=20)
    return p


def build_shifter():
    p = Part('shifter')
    p.cyl((0, 0, 0), (0, 0.07, 0), 0.065, 0.02, 'ck_rubber', seg=16)
    p.cyl((0, 0.05, 0), (0, 0.28, -0.04), 0.008, 0.007, 'ck_chrome', seg=10)
    p.sphere((0, 0.295, -0.043), 0.026, 'ck_bakelite', seg=16, rings=10, scale=(1, 0.85, 1))
    p.box((0, 0.004, 0), (0.18, 0.008, 0.22), 'ck_alu', bev=0.004)
    return p


# ================================================================ rétroviseur, pare-soleil
def build_mirror():
    p = Part('mirror')
    p.box((0, -0.004, 0.004), (0.035, 0.008, 0.05), 'ck_plastic', bev=0.003)
    p.cyl((0, -0.006, -0.004), (0, -0.045, -0.022), 0.006, 0.006, 'ck_plastic', seg=10)
    p.box((0, -0.072, -0.03), (0.25, 0.066, 0.032), 'ck_plastic', bev=0.012)
    p.quad([(0.115, -0.1, -0.0465), (-0.115, -0.1, -0.0465), (-0.115, -0.044, -0.0465), (0.115, -0.044, -0.0465)], 'ck_mirror')
    return p


def build_visor():
    p = Part('visor')
    p.box((0, -0.014, -0.085), (0.34, 0.016, 0.165), 'ck_vinyl', bev=0.007)
    p.cyl((0.17, -0.006, -0.003), (-0.14, -0.006, -0.003), 0.005, 0.005, 'ck_chrome', seg=8)
    p.box((0.17, -0.003, -0.003), (0.03, 0.006, 0.03), 'ck_plastic', bev=0.003)
    return p


# ================================================================ arceau, filet, plancher
def build_tube():
    p = Part('tube')
    p.cyl((0, 0, 0), (0, 0, 1), 0.022, 0.022, 'ck_cage', seg=14, caps=True)
    return p


def build_pad():
    p = Part('pad')
    p.cyl((0, 0, 0), (0, 0, 1), 0.041, 0.041, 'ck_foam', seg=12, caps=True)
    return p


def build_joint():
    p = Part('joint')
    b0 = p.snap()
    bmesh.ops.create_icosphere(p.bm, subdivisions=2, radius=0.029)
    p.tag(p.faces_since(b0), 'ck_cage')
    return p


def build_net():
    """Filet de fenêtre (plan x = 0) : de z = 0 (avant) à z = -0,62, de y = 0 à 0,32."""
    p = Part('net')
    L, H = 0.62, 0.32
    for k in range(11):
        z = -0.03 - k * (L - 0.06) / 10
        p.box((0, H * 0.5, z), (0.004, H - 0.02, 0.017), 'ck_webbing')
    for k in range(6):
        y = 0.03 + k * (H - 0.06) / 5
        p.box((0.001, y, -L * 0.5), (0.004, 0.017, L - 0.02), 'ck_webbing')
    for (y, z, sy, sz) in ((0.0, -L * 0.5, 0.03, L), (H, -L * 0.5, 0.03, L), (H * 0.5, 0.0, H, 0.03), (H * 0.5, -L, H, 0.03)):
        p.box((0.0, y, z), (0.007, sy, sz), 'ck_webbing', bev=0.003)
    p.cyl((0.004, 0.0, 0.02), (0.004, 0.0, -L - 0.02), 0.008, 0.008, 'ck_chrome', seg=8)
    return p


def build_floor():
    p = Part('floor')
    rows = []
    xs = [-0.5 + i / 20 for i in range(21)]
    for k in range(11):
        z = -0.5 + k / 10
        row = []
        for x in xs:
            u = abs(x) / 0.12
            y = 0.16 * (1 - min(1.0, u) ** 2) ** 0.5 if u < 1 else 0.0
            row.append((x, y, z))
        rows.append(row)
    p.grid(rows, 'ck_floor')
    return p


# ================================================================ disposition de référence et cuisson
def main():
    reset()
    E = Vector((0.34, 1.20, -0.28))             # œil du pilote (berline de référence)
    COWL = Vector((0.0, 0.99, 1.05))            # bas du pare-brise
    FLOOR = 0.24
    objs = {}
    dash_sz = (COWL.z - (E.z + 0.85)) / DASH_D
    objs['dash'] = build_dash().finish(COWL, scale=(0.78 / DASH_HW, 1.0, dash_sz))
    K = E + Vector((0, -0.30, 0.78))
    pitch = math.atan2(E.y - K.y, K.z - E.z)
    objs['binnacle'] = build_binnacle().finish(K, rot=rx(pitch))
    objs['needle'] = build_needle().finish(K + Vector((0.064, 0, -0.01)), rot=rx(pitch))
    tilt = math.radians(22)
    Wc = E + Vector((0, -0.32, 0.56))
    Rw = rx(tilt)                                 # haut du volant vers l'avant
    objs['wheel_car'] = build_wheel_car().finish(Wc, rot=Rw)
    objs['column'] = build_column().finish(Wc, rot=Rw)
    for s in ('L', 'R'):
        g, _ = build_glove('car', s)
        objs['glove_car_' + s] = g.finish(Wc, rot=Rw)
    # Volant de camion et ses gants : à l'écart (cuisson isolée)
    off = Vector((3.0, 1.0, 0.0))
    objs['wheel_truck'] = build_wheel_truck().finish(off, rot=rx(math.radians(38)))
    for s in ('L', 'R'):
        g, _ = build_glove('truck', s)
        objs['glove_truck_' + s] = g.finish(off, rot=rx(math.radians(38)))
    objs['seat'] = build_seat().finish(E + Vector((0, -0.80, -0.22)), ao=True)
    objs['shifter'] = build_shifter().finish(Vector((0.02, FLOOR + 0.16, E.z + 0.42)))
    objs['mirror'] = build_mirror().finish(Vector((0, 1.34, 0.66)))
    objs['visor'] = build_visor().finish(Vector((0.34, 1.38, 0.62)))
    objs['floor'] = build_floor().finish(Vector((0, FLOOR, 0.2)), scale=(1.56, 1.0, 1.9))
    objs['net'] = build_net().finish(Vector((0.86, 1.02, 0.3)))
    # Pièces répétées (arceau, manches) : pas de cuisson (occlusion neutre)
    objs['sleeve'] = build_sleeve().finish(Vector((-3, 0, 0)), ao=False)
    objs['tube'] = build_tube().finish(Vector((-3, 0, 1)), ao=False)
    objs['pad'] = build_pad().finish(Vector((-3, 0, 2.5)), ao=False)
    objs['joint'] = build_joint().finish(Vector((-3, 0, 4)), ao=False)
    # Bras du pilote dans la disposition (cuisson seulement) : de l'épaule au poignet
    tmp = []
    for s, sx in (('L', 1), ('R', -1)):
        sh = E + Vector((sx * 0.19, -0.25, -0.06))
        th = GRIP_A if s == 'L' else math.pi - GRIP_A
        wr = Wc + (Rw.to_3x3() @ Vector((math.cos(th) * 0.232, math.sin(th) * 0.18, -0.075)))
        el = (sh + wr) * 0.5 + Vector((sx * 0.08, -0.12, 0))
        for a, b in ((sh, el), (el, wr)):
            q = Part('tmp_arm')
            q.sweep([a, b], 0.046, 'ck_suit', sides=10)
            tmp.append(q.finish(ao=False))
    # Coque provisoire (occultants) : pare-brise, toit, portes, plancher
    occ = Part('tmp_occ')
    occ.box((0, 1.40, 0.0), (1.7, 0.03, 1.6), 'ck_dark')
    occ.box((0, 1.18, 0.86), (1.7, 0.02, 0.48), 'ck_dark', rot=rx(math.radians(-50)))
    for sx in (-1, 1):
        occ.box((sx * 0.84, 0.75, 0.0), (0.03, 1.0, 2.8), 'ck_dark')
    occ.box((0, FLOOR - 0.02, 0.0), (1.7, 0.03, 2.8), 'ck_dark')
    tmp.append(occ.finish(ao=False))

    # --- cuisson de l'occlusion ambiante dans l'attribut de couleur « AO »
    sc = bpy.context.scene
    sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.select_all(action='DESELECT')
    bake = [o for k, o in objs.items() if o.data.color_attributes.get('AO') and k not in ('sleeve', 'tube', 'pad', 'joint')]
    for o in bake:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bake[0]
    bpy.ops.object.bake(type='AO')
    # léger relèvement : l'occlusion cuite reste douce, le moteur ajoute la sienne
    for o in bake:
        for d in o.data.color_attributes['AO'].data:
            a = d.color[0] ** 0.8
            d.color = (a, a, a, 1.0)

    if PREVIEW:
        cam = bpy.data.cameras.new('cam')
        cam.lens_unit = 'FOV'
        cam.angle = math.radians(95)
        co = bpy.data.objects.new('cam', cam)
        sc.collection.objects.link(co)
        co.location = G2B @ E
        co.rotation_euler = (math.radians(85), 0, math.radians(180))
        sc.camera = co
        sc.render.resolution_x = 960
        sc.render.resolution_y = 540
        sc.cycles.samples = 24
        sc.cycles.use_denoising = False
        sun = bpy.data.lights.new('sun', 'SUN')
        sun.energy = 3.0
        so = bpy.data.objects.new('sun', sun)
        so.rotation_euler = (math.radians(40), 0, math.radians(30))
        sc.collection.objects.link(so)
        for o in tmp:
            if o.name.startswith('tmp_occ'):
                o.hide_render = True
        # vertex AO visible dans le rendu de contrôle
        for o in bake:
            for m in o.data.materials:
                if m and not m.get('ao'):
                    m['ao'] = 1
                    nt = m.node_tree
                    ca = nt.nodes.new('ShaderNodeVertexColor')
                    ca.layer_name = 'AO'
                    mix = nt.nodes.new('ShaderNodeMix')
                    mix.data_type = 'RGBA'
                    mix.blend_type = 'MULTIPLY'
                    mix.inputs[0].default_value = 1.0
                    b = nt.nodes['Principled BSDF']
                    mix.inputs[6].default_value = b.inputs['Base Color'].default_value
                    nt.links.new(ca.outputs['Color'], mix.inputs[7])
                    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        sc.render.filepath = os.path.join(OUT if os.environ.get('PREVIEW_DIR') is None else os.environ['PREVIEW_DIR'], 'preview.png')
        bpy.ops.render.render(write_still=True)

    for o in tmp:
        bpy.data.objects.remove(o, do_unlink=True)
    # --- export : un nœud par pièce (le jeu remplace transformations et matériaux)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs.values():
        o.select_set(True)
    path = os.path.join(OUT, 'cockpit.glb')
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_extras=False)
    try:
        bpy.ops.export_scene.gltf(export_colors=True, **kw)
    except TypeError:
        bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE', **kw)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values())
    print('COCKPIT', path, 'objets', len(objs), 'triangles', tris, flush=True)


main()
