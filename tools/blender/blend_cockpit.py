"""Blender 4.0+ : habitacle de stock-car pour la vue cockpit de Destruction Fury !

Construit un kit de pièces modulaires, cuit l'occlusion ambiante par sommet (Cycles, cuisson
« AO » vers l'attribut de couleur des sommets) dans une disposition de référence (une berline),
puis exporte assets/vehicles/cockpit/cockpit.glb, un nœud par pièce (et un fichier par planche de bord) :

  dash_car, dash_x4, dash_truck, dash_classic
               quatre tableaux de bord, un par famille : sport (voitures), aventure (4x4, SUV),
               utilitaire (camions, car) et rétro (Classics) ; interrupteurs et démarreur communs
  binnacle     casquette du combiné : compte-tours, compteur, température, essence, témoins
  needle       aiguille (pivot au centre du cadran, pointe vers +y)
  wheel_car    volant sport 3 branches (jante gainée, repère à midi, branches ajourées, moyeu)
  wheel_truck  grand volant de camion / car (bakélite, 4 branches)
  glove_*_L/R  origine sur la jante, cible relative Ouverture (une surface par gant)
  column       colonne de direction et commodos (dans le repère du volant, vers +z)
  sleeve       manche de combinaison plissée, bande cousue (longueur 1 suivant +z) : bras et avant-bras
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
Variables : OUT (dossier de sortie), SPP (échantillons de la cuisson, 64), DASH (planche montrée
par PREVIEW : car, x4, truck, classic), PREVIEW=1 (rendu de contrôle depuis l'œil du pilote dans PREVIEW_DIR/preview.png, à défaut OUT/preview.png : à ne pas commiter).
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
    'ck_bakelite': ((0.012, 0.012, 0.012), 0.0, 0.25), 'ck_panel': ((0.08, 0.075, 0.07), 0.0, 0.6),
    'ck_inlay': ((0.05, 0.03, 0.02), 0.0, 0.3), 'ck_face': ((0.4, 0.1, 0.03), 0.0, 0.3),
    'ck_stitch': ((0.3, 0.04, 0.03), 0.0, 0.8), 'ck_pipe': ((0.5, 0.45, 0.35), 0.0, 0.6),
    'ck_label_off': ((0.02, 0.05, 0.04), 0.0, 0.2), 'ck_stripe': ((0.6, 0.6, 0.6), 0.0, 0.8),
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
        if s.name.startswith('glove_') and closed_v:
            # Une seule couture UV par tube. Éviter les sommets dupliqués à chaque
            # changement de projection, y compris dans la cible de déformation.
            u = [0.0]
            for i in range(1, nu):
                u.append(u[-1] + sum((a.co-b.co).length for a, b in zip(vs[i], vs[i-1])) / nv)
            ring = vs[nu // 2]
            dv = sum((v.co-ring[j-1].co).length for j, v in enumerate(ring)) / nv
            for k, face in enumerate(fs):
                i, j = divmod(k, nv)
                # La correction des normales pourra retourner certaines faces.
                coords = [(u[i], j*dv), (u[i+1], j*dv), (u[i+1], (j+1)*dv), (u[i], (j+1)*dv)]
                s.uv[face] = dict(zip(face.verts, coords))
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
                uvs = s.uv[f]
                for l, uv in zip(f.loops, (uvs[v] for v in f.verts) if isinstance(uvs, dict) else uvs):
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
            me.set_sharp_from_angle(angle=math.radians(72 if s.name.startswith('glove_') else 42))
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


# ================================================================ tableaux de bord
# Quatre planches, une par famille de véhicules (le jeu n'en montre qu'une) : sport (voitures), aventure (4x4, SUV),
# utilitaire (camions, car), rétro (Classics). Repère commun : origine au bas du pare-brise (milieu), demi-largeur
# 0,75 m, profondeur 0,55 m vers -z. Les motifs lisibles depuis le siège font au moins 3 mm.
DASH_HW = 0.75
DASH_D = 0.55
# (y, z, matériau du segment qui part de ce point), contour fermé : dessus, face, dessous, tablier
UNDER = [(-0.33, -0.475, 'ck_plastic'), (-0.37, -0.41, 'ck_plastic'), (-0.42, -0.345, 'ck_plastic'), (-0.47, -0.285, 'ck_plastic'),
         (-0.52, -0.22, 'ck_plastic'), (-0.56, -0.12, 'ck_plastic'), (-0.56, 0.0, 'ck_plastic'), (-0.45, 0.04, 'ck_plastic'),
         (-0.25, 0.045, 'ck_plastic'), (-0.08, 0.04, 'ck_plastic')]
V, P, N, I, D, F = 'ck_vinyl', 'ck_plastic', 'ck_panel', 'ck_inlay', 'ck_dark', 'ck_face'
DASHES = {
    # casquette moussée en surplomb, bandeau de carbone en retrait, bourrelet bas gainé
    'car': [(-0.012, 0.03, V), (0.004, -0.02, V), (0.012, -0.10, V), (0.014, -0.20, V), (0.010, -0.30, V), (0.002, -0.38, V),
            (-0.010, -0.45, V), (-0.026, -0.50, V), (-0.046, -0.530, V), (-0.066, -0.538, V), (-0.082, -0.528, D), (-0.088, -0.506, I),
            (-0.152, -0.500, D), (-0.158, -0.520, N), (-0.174, -0.546, N), (-0.205, -0.556, N), (-0.245, -0.550, N), (-0.285, -0.525, P)] + UNDER,
    # étagère plate, rebord franc, grand panneau vertical boulonné
    'x4': [(-0.012, 0.03, V), (0.006, -0.02, V), (0.012, -0.10, V), (0.012, -0.24, V), (0.012, -0.38, V), (0.008, -0.45, V),
           (-0.004, -0.492, V), (-0.022, -0.510, V), (-0.046, -0.514, V), (-0.058, -0.504, D), (-0.062, -0.492, D), (-0.070, -0.520, N),
           (-0.080, -0.532, N), (-0.245, -0.546, N), (-0.258, -0.536, D), (-0.264, -0.505, P), (-0.30, -0.495, P)] + UNDER,
    # rebord de vide-poches en travers, brise de face haute et droite, tablette basse
    'truck': [(-0.012, 0.03, V), (0.004, -0.02, V), (0.008, -0.10, V), (0.008, -0.20, V), (0.008, -0.315, V), (0.026, -0.325, V),
              (0.029, -0.340, V), (0.022, -0.355, V), (0.006, -0.38, V), (-0.004, -0.43, V), (-0.024, -0.482, V), (-0.052, -0.510, V),
              (-0.082, -0.518, D), (-0.088, -0.500, N), (-0.285, -0.488, N), (-0.292, -0.520, P), (-0.312, -0.526, P)] + UNDER,
    # coussin mince à passepoil, tôle laquée couleur caisse, bandeau de noyer, bourrelet de genoux
    'classic': [(-0.012, 0.03, V), (0.006, -0.02, V), (0.014, -0.10, V), (0.015, -0.22, V), (0.012, -0.34, V), (0.003, -0.43, V),
                (-0.008, -0.475, V), (-0.022, -0.494, V), (-0.040, -0.494, V), (-0.052, -0.476, D), (-0.055, -0.458, F), (-0.078, -0.455, I),
                (-0.150, -0.452, F), (-0.196, -0.452, D), (-0.200, -0.470, V), (-0.214, -0.492, V), (-0.236, -0.498, V), (-0.258, -0.488, V),
                (-0.268, -0.462, P)] + UNDER,
}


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


def span(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def pz(x, z=-0.55):
    """Décalage en z de la face à cette abscisse (côté passager reculé)."""
    return dash_warp(x, 0.0, z)[2] - z


def rail(p, y, z, h, mat, x0=-0.735, x1=0.735, d=0.004, n=16):
    """Jonc horizontal (hauteur h, saillie d vers le pilote) qui suit la courbe de la planche."""
    prof = [(y + h / 2, z), (y + h / 2, z - d), (y - h / 2, z - d), (y - h / 2, z)]
    p.extrude(prof, span(x0, x1, n), lambda i: mat, warp=dash_warp)


def ribbon(p, pts, side, w=0.018, mat='ck_stitch'):
    """Ruban de couture posé sur la gaine : pts (points), side (direction de la largeur en chaque point).
    UV en mètres, u le long de la couture, v en travers (0 au milieu) : le jeu y dessine les points de fil."""
    L = 0.0
    prev = None
    for q, sd in zip(pts, side):
        q, sd = v3(q), v3(sd).normalized()
        cur = (p.bm.verts.new(q - sd * w / 2), p.bm.verts.new(q + sd * w / 2), q)
        if prev:
            l1 = L + (q - prev[2]).length
            f = p.bm.faces.new((prev[0], prev[1], cur[1], cur[0]))
            f.normal_update()
            uv = [(L, -w / 2), (L, w / 2), (l1, w / 2), (l1, -w / 2)]
            if f.normal.y < 0 or (abs(f.normal.y) < 0.2 and f.normal.z > 0):
                f.normal_flip()
                uv = [uv[0]] + uv[:0:-1]
            p.tag([f], mat)
            p.keep.add(f)
            # normal_flip inverse l'ordre des boucles : les UV suivent les sommets
            by = {prev[0]: (L, -w / 2), prev[1]: (L, w / 2), cur[1]: (l1, w / 2), cur[0]: (l1, -w / 2)}
            p.uv[f] = [by[l.vert] for l in f.loops]
            L = l1
        prev = cur


def prof_at(prof, z):
    """Hauteur du dessus de la planche à la profondeur z."""
    for a, b in zip(prof, prof[1:]):
        if b[1] <= z <= a[1]:
            return a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1])
    return prof[0][0]


def seam_x(p, prof, z, x0=-0.74, x1=0.74, n=36):
    """Couture en travers de la planche, à la profondeur z."""
    pts, side = [], []
    for x in span(x0, x1, n):
        a, b = dash_warp(x, prof_at(prof, z + 0.004), z + 0.004), dash_warp(x, prof_at(prof, z - 0.004), z - 0.004)
        pts.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.0012, (a[2] + b[2]) / 2))
        side.append((v3(b) - v3(a)))
    ribbon(p, pts, side)


def seam_z(p, prof, x, z0=0.0, z1=-0.47, n=12):
    """Couture du pare-brise vers le pilote, à l'abscisse x."""
    pts = [dash_warp(x, prof_at(prof, z) + 0.0012, z) for z in span(z0, z1, n)]
    ribbon(p, pts, [(1, 0, 0)] * len(pts))


def rvent(p, x, y, z, r=0.036, ring='ck_alu', seg=24):
    """Aérateur rond : bague, fond sombre, moyeu et ailettes."""
    z += pz(x)
    p.cyl((x, y, z), (x, y, z - 0.012), r, r * 0.94, 'ck_dark', seg=seg)
    p.torus((x, y, z - 0.011), r, 0.0042, ring, nu=seg, nv=4)
    for k in range(3):
        p.box((x, y, z - 0.0135), (r * 1.72, 0.0035, 0.004), 'ck_plastic', rot=rz(math.radians(60 * k)))
    p.cyl((x, y, z - 0.012), (x, y, z - 0.018), 0.008, 0.007, ring, seg=12)


def bvent(p, x, y, z, w=0.115, h=0.062, frame='ck_plastic', n=4):
    """Aérateur rectangulaire : cadre épais, fond sombre, lamelles et molette."""
    z += pz(x)
    p.box((x, y, z), (w, h, 0.008), 'ck_dark')
    for sx in (-1, 1):
        p.box((x + sx * (w / 2), y, z - 0.004), (0.009, h + 0.009, 0.016), frame, bev=0.003, seg=1)
        p.box((x, y + sx * (h / 2), z - 0.004), (w + 0.009, 0.009, 0.016), frame, bev=0.003, seg=1)
    for k in range(n):
        p.box((x, y - h / 2 + h * (k + 0.5) / n, z - 0.006), (w - 0.008, 0.004, 0.012), frame, rot=rx(math.radians(-18)))
    p.box((x, y, z - 0.012), (0.012, 0.012, 0.008), 'ck_alu', bev=0.002, seg=1)


def switches(p, y, z, plate='ck_alu'):
    """Panneau d'interrupteurs : plaque, 4 inverseurs (gauche -> droite vus du pilote), démarreur rouge, étiquettes."""
    p.box((0, y, z), (0.22, 0.09, 0.004), plate, bev=0.002, seg=1)
    for k in range(4):
        x = 0.075 - k * 0.04
        p.cyl((x, y + 0.01, z - 0.002), (x, y + 0.01, z - 0.014), 0.008, 0.007, 'ck_chrome', seg=8)
        p.cyl((x, y + 0.01, z - 0.012), (x, y + 0.024, z - 0.034), 0.0028, 0.0034, 'ck_chrome', seg=6)
        # étiquette (atlas : bande des étiquettes, 128 px par case)
        p.quad([(x + 0.016, y - 0.022, z - 0.0025), (x - 0.016, y - 0.022, z - 0.0025), (x - 0.016, y - 0.010, z - 0.0025), (x + 0.016, y - 0.010, z - 0.0025)],
               'ck_label', uv_rect=(k * 128 + 4, 964, k * 128 + 124, 1020))
    p.cyl((-0.095, y, z - 0.002), (-0.095, y, z - 0.010), 0.013, 0.013, 'ck_chrome', seg=14)
    p.cyl((-0.095, y, z - 0.008), (-0.095, y, z - 0.019), 0.0095, 0.0095, 'ck_red', seg=14)


def sticker(p, x, y, z):
    """Autocollant (cible de l'atlas : case 4 de la bande des étiquettes)."""
    p.quad([(x + 0.06, y - 0.015, z), (x - 0.06, y - 0.015, z), (x - 0.06, y + 0.015, z), (x + 0.06, y + 0.015, z)],
           'ck_label', uv_rect=(4 * 128 + 4, 964, 6 * 128 - 4, 1020))


def bolt(p, x, y, z, r=0.008):
    p.cyl((x, y, z), (x, y, z - 0.003), r * 1.45, r * 1.45, 'ck_dark', seg=12)
    p.cyl((x, y, z - 0.002), (x, y, z - 0.009), r, r * 0.9, 'ck_chrome', seg=6)


def dash_shell(name, nx=36):
    prof = DASHES[name]
    p = Part('dash_' + name)
    p.extrude([(y, z) for y, z, _ in prof], span(-DASH_HW, DASH_HW, nx), lambda i: prof[i][2] if i >= 0 else 'ck_plastic', warp=dash_warp)
    p.box((0, prof_at(prof, -0.045) + 0.001, -0.045), (1.1, 0.004, 0.018), 'ck_dark')   # désembuage
    return p, prof


def build_dash_car():
    p, prof = dash_shell('car')
    seam_x(p, prof, -0.435)
    for x in (-0.08, 0.60):
        seam_z(p, prof, x, z1=-0.424)
    rail(p, -0.0865, -0.506, 0.004, 'ck_alu')
    rail(p, -0.1535, -0.500, 0.004, 'ck_alu')
    for x in (-0.66, -0.045, 0.045, 0.66):
        rvent(p, x, -0.120, -0.500, r=0.029)
    # console inclinée : habillage lisse, joncs, interrupteurs et démarreur
    p.box((0, -0.35, -0.530), (0.29, 0.40, 0.08), 'ck_plastic', bev=0.014)
    p.box((0, -0.64, -0.40), (0.25, 0.18, 0.34), 'ck_plastic', bev=0.02)
    p.box((0, -0.225, -0.571), (0.23, 0.058, 0.004), 'ck_inlay', bev=0.002, seg=1)
    for sx in (-1, 1):
        p.box((sx * 0.139, -0.33, -0.566), (0.006, 0.32, 0.012), 'ck_alu', bev=0.002, seg=1)
        p.cyl((sx * 0.075, -0.225, -0.572), (sx * 0.075, -0.225, -0.592), 0.017, 0.015, 'ck_alu', seg=16)
    switches(p, -0.315, -0.573, 'ck_dark')
    # boîte à gants gainée : joint creux, tirette
    zg = -0.556 + pz(-0.44)
    p.box((-0.44, -0.207, zg + 0.004), (0.372, 0.094, 0.010), 'ck_dark')
    p.box((-0.44, -0.207, zg), (0.360, 0.082, 0.012), 'ck_panel', bev=0.006)
    p.box((-0.44, -0.176, zg - 0.008), (0.07, 0.012, 0.008), 'ck_alu', bev=0.003, seg=1)
    sticker(p, -0.53, -0.120, -0.5045 + pz(-0.53, -0.5))
    return p


def build_dash_x4():
    p, prof = dash_shell('x4')
    # tapis de caoutchouc nervuré sur l'étagère
    y = prof_at(prof, -0.25) + 0.002
    p.box((-0.30, y, -0.265), (0.62, 0.006, 0.235), 'ck_rubber', bev=0.003, seg=1)
    for k in range(9):
        p.box((-0.30, y + 0.005, -0.168 - k * 0.024), (0.59, 0.006, 0.010), 'ck_rubber')
    seam_x(p, prof, -0.468)
    # panneau boulonné : vis aux angles, nervures verticales côté conducteur
    for x in (-0.715, -0.185, 0.185, 0.715):
        for yb in (-0.092, -0.234):
            bolt(p, x, yb, -0.533 + pz(x) - (0.012 if yb < -0.2 else 0))
    for x in (-0.62, 0.62):
        bvent(p, x, -0.150, -0.537, w=0.105, h=0.080)
    # poignée de maintien passager, sur deux pattes
    for x in (-0.53, -0.25):
        p.box((x, -0.100, -0.556 + pz(x)), (0.036, 0.044, 0.050), 'ck_plastic', bev=0.006, seg=1)
        bolt(p, x, -0.100, -0.580 + pz(x), 0.006)
    p.sweep([(-0.56, -0.100, -0.604 + pz(-0.56)), (-0.39, -0.100, -0.604 + pz(-0.45)), (-0.22, -0.100, -0.604 + pz(-0.3))], 0.0125, 'ck_rubber', sides=10)
    # poche de toile sanglée
    zg = -0.545 + pz(-0.4)
    p.box((-0.39, -0.188, zg), (0.31, 0.094, 0.022), 'ck_fabric', bev=0.008)
    for x in (-0.49, -0.39, -0.29):
        p.box((x, -0.188, zg - 0.0125), (0.026, 0.098, 0.004), 'ck_webbing')
        p.box((x, -0.205, zg - 0.0155), (0.034, 0.018, 0.005), 'ck_plastic', bev=0.002, seg=1)
    # console carrée : aérateurs, interrupteurs, prise
    p.box((0, -0.34, -0.535), (0.31, 0.50, 0.08), 'ck_panel', bev=0.008, seg=1)
    p.box((0, -0.64, -0.40), (0.27, 0.18, 0.34), 'ck_plastic', bev=0.012, seg=1)
    for sx in (-1, 1):
        bvent(p, sx * 0.070, -0.150, -0.576, w=0.110, h=0.070)
        for yb in (-0.245, -0.395):
            bolt(p, sx * 0.138, yb, -0.575, 0.0055)
    switches(p, -0.320, -0.577, 'ck_alu')
    sticker(p, 0.0, -0.232, -0.5765)
    return p


def build_dash_truck():
    p, prof = dash_shell('truck')
    # vide-poches garni de moquette derrière le rebord
    p.box((-0.04, prof_at(prof, -0.2) + 0.001, -0.195), (1.22, 0.005, 0.215), 'ck_fabric')
    seam_x(p, prof, -0.455)
    rail(p, -0.0965, -0.500, 0.005, 'ck_dark', d=0.006)
    for x in (-0.655, 0.655):
        bvent(p, x, -0.170, -0.496, w=0.120, h=0.095, n=5)
    # façade passager : boîte à gants à charnière, poignée en creux, porte-documents
    zg = -0.494 + pz(-0.40)
    p.box((-0.40, -0.215, zg + 0.003), (0.352, 0.112, 0.008), 'ck_dark')
    p.box((-0.40, -0.215, zg - 0.001), (0.340, 0.100, 0.012), 'ck_panel', bev=0.004, seg=1)
    p.box((-0.40, -0.182, zg - 0.008), (0.095, 0.018, 0.006), 'ck_dark', bev=0.002, seg=1)
    p.box((-0.40, -0.130, zg - 0.002), (0.340, 0.030, 0.010), 'ck_dark')
    p.box((-0.40, -0.144, zg - 0.010), (0.340, 0.008, 0.010), 'ck_panel')
    # console large : aérateurs, autoradio, 7 interrupteurs à bascule, interrupteurs du circuit de course
    p.box((0, -0.36, -0.505), (0.40, 0.56, 0.08), 'ck_panel', bev=0.012, seg=1)
    p.box((0, -0.66, -0.40), (0.34, 0.18, 0.34), 'ck_plastic', bev=0.02)
    for sx in (-1, 1):
        bvent(p, sx * 0.092, -0.135, -0.546, w=0.150, h=0.062)
    p.box((0, -0.208, -0.546), (0.300, 0.050, 0.008), 'ck_dark', bev=0.002, seg=1)
    p.box((0.01, -0.204, -0.551), (0.130, 0.024, 0.003), 'ck_label_off')
    for sx in (-1, 1):
        p.cyl((sx * 0.122, -0.208, -0.550), (sx * 0.122, -0.208, -0.566), 0.014, 0.012, 'ck_plastic', seg=14)
    p.box((0, -0.262, -0.546), (0.300, 0.044, 0.006), 'ck_dark')
    for k in range(7):
        x = 0.123 - k * 0.041
        p.box((x, -0.262, -0.550), (0.030, 0.034, 0.010), 'ck_plastic', bev=0.002, seg=1, rot=rx(math.radians(10 if k % 3 else -10)))
        p.box((x, -0.254, -0.556), (0.010, 0.004, 0.002), 'ck_red' if k == 5 else 'ck_alu', rot=rx(math.radians(10 if k % 3 else -10)))
    switches(p, -0.345, -0.547, 'ck_alu')
    sticker(p, -0.40, -0.236, zg - 0.0078)
    return p


def build_dash_classic():
    p, prof = dash_shell('classic')
    # passepoil au bord du coussin et au bourrelet, joncs chromés autour du bandeau de noyer
    for y, z in ((-0.0315, -0.4955), (-0.247, -0.4955)):
        p.extrude([(y + 0.0042 * math.cos(a), z + 0.0042 * math.sin(a)) for a in [math.radians(60 * k) for k in range(6)]],
                  span(-0.74, 0.74, 20), lambda i: 'ck_pipe', warp=dash_warp)
    seam_x(p, prof, -0.415)
    rail(p, -0.079, -0.455, 0.005, 'ck_chrome')
    rail(p, -0.149, -0.452, 0.005, 'ck_chrome')
    for x in (-0.66, 0.66):
        rvent(p, x, -0.114, -0.455, r=0.029, ring='ck_chrome')
    # boîte à gants dans le bandeau : joint creux, cadre fin, bouton chromé
    zg = -0.4535 + pz(-0.40, -0.45)
    for (cx, cy, w, h) in ((-0.40, -0.0855, 0.34, 0.0028), (-0.40, -0.1425, 0.34, 0.0028), (-0.23, -0.114, 0.0028, 0.059), (-0.57, -0.114, 0.0028, 0.059)):
        p.box((cx, cy, -0.4545 + pz(cx, -0.45)), (w, h, 0.004), 'ck_dark')
    p.cyl((-0.40, -0.100, zg), (-0.40, -0.100, zg - 0.014), 0.009, 0.012, 'ck_chrome', seg=14)
    # poste à touches
    p.box((0, -0.114, -0.4535), (0.200, 0.060, 0.012), 'ck_chrome', bev=0.004, seg=1)
    p.box((0, -0.114, -0.4600), (0.188, 0.050, 0.004), 'ck_dark')
    p.box((0, -0.103, -0.4625), (0.098, 0.018, 0.003), 'ck_label_off')
    for k in range(5):
        p.box((0.040 - k * 0.020, -0.127, -0.466), (0.016, 0.011, 0.010), 'ck_chrome', bev=0.002, seg=1)
    for sx in (-1, 1):
        p.cyl((sx * 0.074, -0.114, -0.461), (sx * 0.074, -0.114, -0.480), 0.014, 0.012, 'ck_bakelite', seg=16)
        p.cyl((sx * 0.074, -0.114, -0.480), (sx * 0.074, -0.114, -0.483), 0.006, 0.006, 'ck_chrome', seg=10)
    # tirettes en bakélite sur la tôle laquée
    for k in range(5):
        x = 0.10 - k * 0.05
        p.cyl((x, -0.174, -0.452), (x, -0.174, -0.468), 0.004, 0.004, 'ck_chrome', seg=8)
        p.sphere((x, -0.174, -0.474), 0.0105, 'ck_bakelite', seg=10, rings=5)
        p.cyl((x, -0.174, -0.4515), (x, -0.174, -0.455), 0.011, 0.010, 'ck_chrome', seg=12)
    # tablette basse et circuit de course
    p.box((0, -0.36, -0.475), (0.26, 0.17, 0.05), 'ck_plastic', bev=0.012)
    switches(p, -0.345, -0.503, 'ck_alu')
    p.box((0, -0.64, -0.38), (0.22, 0.18, 0.30), 'ck_plastic', bev=0.02)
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
        p.torus((x, y, -0.006), r + 0.004, 0.0032, 'ck_chrome', nu=36, nv=5)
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


def build_glove(kind, side, opened=False):
    """Deux poses de même topologie. Origine du gant au centre du tube de jante."""
    w = WHEELS[kind]
    sign = 1 if side == 'L' else -1
    p = Part('glove_%s_%s' % (kind, side))
    leather = 'ck_glove'

    def point(x, y, z):
        return Vector((sign * x, y, z)) * 0.001

    # Dos bombé, talon de la paume et revers double. Sections en mm, suivant la longueur de la main.
    profile = [(-120, 45, -11, 37, 39), (-116, 45, -11, 39, 41), (-110, 44, -10, 39, 41),
               (-108, 44, -10, 35, 38), (-101, 43, -9, 36, 38), (-94, 43, -8, 32, 35),
               (-90, 42, -7, 34, 36), (-86, 41, -6, 31, 34), (-74, 39, -4, 30, 35),
               (-54, 34, -1, 28, 41), (-36, 31, 0, 25, 45), (-24, 33, 1, 21, 44),
               (-12, 35, 2, 16, 41), (-5, 33, 2, 10, 37)]
    rows = []
    for z, x, y, a, b in profile:
        rows.append([point(x + a * math.cos(t), y + b * math.sin(t), z + 2 * math.sin(2*t))
                     for t in (math.tau*j/16 for j in range(16))])
    vs, _ = p.grid(rows, leather, closed_v=True)
    for row in (vs[0], vs[-1]):
        p.tag([p.bm.faces.new(row)], leather)
    # Passepoil et nervures cousues sur le dos (une seule matière, ombres de contact cuites).
    for j in (2, 14):
        p.sweep([row[j] for row in rows[5:-1]], .00135, leather, sides=5)
    for j in (4, 12):
        p.sweep([row[j] for row in rows[7:11]], .00155, leather, sides=5)
    # Chaque phalange pivote à partir de la précédente. Les pulpes suivent la section ovale.
    for k, (y, width, end) in enumerate(((30, 10, 172), (10, 10.4, 186), (-10, 9.8, 174), (-28, 8.6, 144))):
        path = []
        radii = []
        for f, size in ((0, 1.15), (.18, 1.04), (.33, 1), (.39, 1.07), (.45, .94),
                        (.64, .89), (.71, .96), (.78, .86), (.93, .8), (.98, .62), (1, .32)):
            theta = math.radians(-26 + f * (end + 26))
            x = (w['r']*1000 + width) * math.cos(theta) - y*y/(2000*w['R'])
            z = (w['rz']*1000 + width) * math.sin(theta)
            if opened:
                # Déplier en gardant un léger crochet au bout et écarter les doigts.
                x = 25 + 28 * math.sin(f*2.7) - 7*f
                z = -13 + (end*.46)*f
            path.append(point(x, y * (1 + .21*f*opened), z))
            radii.append(width * size * .001)
        p.sweep(path, radii, leather, sides=8)
    # Éminence thénar et pouce opposable, dégagé côté pilote à l'ouverture.
    thumb = [(34, 1, -56), (21, 10, -48), (9, 21, -39), (-5, 30, -34),
             (-17, 34, -28), (-25, 34, -19), (-29, 33, -10), (-29, 32, -6)]
    p.sweep([point(x-17*f*f, y+14*f, z-30*f) for i, (x, y, z) in enumerate(thumb)
             for f in [i/7 if opened else 0]], [.021, .025, .022, .017, .014, .012, .010, .005], leather, sides=10)
    return p


def glove_object(kind, side, center, tilt):
    a = GRIP_A if side == 'L' else -GRIP_A
    offset = WHEELS[kind]['R'] * (1 if side == 'L' else -1)
    loc = center + tilt.to_3x3() @ rz(a).to_3x3() @ Vector((offset, 0, 0))
    glove = build_glove(kind, side).finish(loc, rot=tilt @ rz(a))
    target = build_glove(kind, side, True).finish(ao=False)
    glove.shape_key_add(name='Basis')
    key = glove.shape_key_add(name='Ouverture')
    assert len(key.data) == len(target.data.vertices)
    for v, dest in zip(target.data.vertices, key.data):
        dest.co = v.co
    bpy.data.objects.remove(target, do_unlink=True)
    return glove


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
    """Manche : plis au coude et au poignet, bande cousue sur le côté, bourrelet de poignet."""
    p = Part('sleeve')
    nu, nv = 18, 14
    rows = []
    for i in range(nu + 1):
        t = i / nu
        r = 0.041 + 0.008 * math.sin(math.pi * min(1.0, t * 1.15)) - 0.002 * t
        crease = math.exp(-((t - 0.08) / 0.10) ** 2) + 0.9 * math.exp(-((t - 0.88) / 0.11) ** 2) + 0.25
        row = []
        for j in range(nv):
            a = 2 * math.pi * j / nv
            k = 0.0030 * crease * math.sin(t * 44 + 1.4 * math.sin(a) + 0.8 * math.sin(2 * a + 1.0))
            k += 0.0016 * math.sin(3 * a + t * 9)
            row.append(((r + k) * math.cos(a), (r + k) * math.sin(a), t))
        rows.append(row)
    vs, fs = p.grid(rows, 'ck_suit', closed_v=True)
    # bande de tissu contrastée, face visible du siège (dessus, vers l'extérieur)
    for k, f in enumerate(fs):
        if k % nv in (3,):
            f.material_index = p.mi('ck_stripe')
    for row, flip in ((vs[0], False), (vs[-1], True)):
        p.tag([p.bm.faces.new(list(reversed(row)) if flip else row)], 'ck_suit')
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
    # Les quatre planches occupent la même place : chacune est cuite seule (voir la cuisson)
    for k, fn in (('car', build_dash_car), ('x4', build_dash_x4), ('truck', build_dash_truck), ('classic', build_dash_classic)):
        objs['dash_' + k] = fn().finish(COWL, scale=(0.78 / DASH_HW, 1.0, dash_sz))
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
        objs['glove_car_' + s] = glove_object('car', s, Wc, Rw)
    # Volant de camion et ses gants : à l'écart (cuisson isolée)
    off = Vector((3.0, 1.0, 0.0))
    objs['wheel_truck'] = build_wheel_truck().finish(off, rot=rx(math.radians(38)))
    for s in ('L', 'R'):
        objs['glove_truck_' + s] = glove_object('truck', s, off, rx(math.radians(38)))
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
    bake = [o for k, o in objs.items() if o.data.color_attributes.get('AO') and k not in ('sleeve', 'tube', 'pad', 'joint')]
    dashes = [o for o in bake if o.name.startswith('dash_')]
    for turn, dash in enumerate(dashes):
        for o in dashes:
            o.hide_render = o is not dash
        bpy.ops.object.select_all(action='DESELECT')
        for o in ([dash] if turn else [dash] + [o for o in bake if o not in dashes]):
            o.select_set(True)
        bpy.context.view_layer.objects.active = dash
        bpy.ops.object.bake(type='AO')
    show = os.environ.get('DASH', 'car')
    for o in dashes:
        o.hide_render = o.name != 'dash_' + show
    # léger relèvement : l'occlusion cuite reste douce, le moteur ajoute la sienne
    for o in bake:
        for d in o.data.color_attributes['AO'].data:
            a = d.color[0] ** 0.8
            if o in dashes:
                a = 0.32 + 0.68 * a      # façades à l'ombre de la casquette et du combiné : garder la matière lisible
            d.color = (a, a, a, 1.0)
        if o.name.startswith('glove_'):
            # Revers en cuir teinté et bord surpiqué. Garder la même surface jusque sur téléphone.
            for v, d in zip(o.data.vertices, o.data.color_attributes['AO'].data):
                z = -v.co.y
                if z < -0.084:
                    a = min(1.0, d.color[0] * (1.55 if -0.096 < z < -0.092 else 0.46))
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
    # --- export : un nœud par pièce (le jeu remplace transformations et matériaux) ; les planches de bord à part,
    # une par fichier : le jeu ne charge que celle du véhicule suivi
    for fn in ['cockpit'] + [k for k in objs if k.startswith('dash_')]:
        bpy.ops.object.select_all(action='DESELECT')
        for k, o in objs.items():
            o.hide_render = False
            o.select_set(k == fn if fn != 'cockpit' else not k.startswith('dash_'))
        path = os.path.join(OUT, fn + '.glb')
        kw = dict(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_morph=True, export_try_sparse_sk=False, export_yup=True,
                  export_texcoords=True, export_normals=True, export_materials='EXPORT', export_extras=False)
        try:
            bpy.ops.export_scene.gltf(export_colors=True, **kw)
        except TypeError:
            bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE', **kw)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs.values())
    print('COCKPIT', OUT, 'objets', len(objs), 'triangles', tris, flush=True)


main()
