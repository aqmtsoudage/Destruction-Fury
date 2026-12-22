"""Référence Blender des finitions de peinture : 7 finitions (Shop.FINISHES) sur les témoins ht, x3 et tr.
Vues q, s, rq et gros plan d'aile « gp » (reflet de l'horizon), plus l'« avant » (peinture de blend_cars.py, vues q et gp).
Éclairage partagé avec tools/regression/paint_check.gd et paint_check_web.js (témoin neutre, pas un étalonnage entre moteurs) :
ciel du jeu (cube assets/textures/sky/clear_env.jpg de gen_sky.py, remis en équirectangulaire) en Background avec MIS,
soleil dans la direction du jour du jeu (énergie Godot 1,6 × π), sans tonemap (vue Standard).
Réglages du bloc commun : seuil de bruit, OIDN avec Albédo + Normale (qualité High), Filter Glossy, albédo au plus 0,8.
Matériau de chaque finition : Principled complet (base, métal, rugosité, vernis et sa rugosité, relief du vernis en mètres
par Bump Distance, paillettes en cellules de 4 mm, second ton à l'angle rasant pour la nacre, le candy et le caméléon).
Usage : DF_OUT=/tmp/fin DF_TEX=$PWD/assets/textures blender -b -t 4 -P tools/regression/paint_finishes_blender.py -- [ids] [finitions] [vues]
  ids : ht,x3,tr par défaut ; finitions : 0..6 et « avant » ; vues : q,s,rq,gp.
Sorties : <DF_OUT>/<id>_<finition>_<vue>.png (640×360) et <id>_mask_<vue>.png (masque de la caisse, Workbench) ;
<DF_OUT>/sky_equirect.png (ciel remis en équirectangulaire). Lit les définitions du générateur sans lancer sa boucle finale.
"""
import sys, os, math
from pathlib import Path
import numpy as np
src = Path.cwd() / 'tools/blender/blend_cars.py'
ns = {'__file__': str(src), '__name__': '__main__'}
code = src.read_text().split('\nfor vid in WHICH:\n')[0]
exec(compile(code, str(src), 'exec'), ns)
bpy = ns['bpy']; Vector = ns['Vector']
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
IDS = (argv[0] if len(argv) > 0 and argv[0] else 'ht,x3,tr').split(',')
FINS = (argv[1] if len(argv) > 1 and argv[1] else '0,1,2,3,4,5,6,avant').split(',')
VIEWS = (argv[2] if len(argv) > 2 and argv[2] else 'q,s,rq,gp').split(',')
OUT = Path(os.environ['DF_OUT']); OUT.mkdir(parents=True, exist_ok=True)
RX, RY = 640, 360

# Finitions (mêmes valeurs que Shop.FINISHES et FIN du jeu web) : m, r, c, cr, fl, s, e ; peinture représentative.
FIN = [
    ('vernie', .35, .38, .85, .12, .14, 0., 1., 0xc2412d, 0),
    ('metallisee', .62, .3, 1., .07, .32, 0., 1., 0xd4a017, 0),
    ('nacree', .28, .3, 1., .07, .18, .6, 2.2, 0x5b2a86, 0x2a6ab0),
    ('candy', .7, .2, 1., .04, .22, .75, 1.4, 0xa8001c, 0x3a0010),
    ('satinee', .18, .56, .3, .5, 0., 0., 1., 0x8a4a2a, 0),
    ('mate', .04, .86, 0., .5, 0., 0., 1., 0x3a4a22, 0),
    ('cameleon', .55, .24, 1., .06, .26, 1., 1., 0xd2551e, 0x6a1a8c),
]
SUN_DIR_GAME = (-53., 73., -36.)   # vers le soleil, jour (weather.gd), repère du jeu (x, y haut, z avant)
SUN_E = 1.6                         # énergie Godot ; Blender : × π (même éclairement d'une surface blanche mate)


def lin(c):
    v = np.array([(c >> 16) & 255, (c >> 8) & 255, c & 255], np.float64) / 255.
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def sky_equirect(path, w=1024, h=512):
    """Cube 1536×256 (+X, −X, +Y, −Y, +Z, −Z, OpenGL, repère du jeu) → équirectangulaire Blender (sRGB 8 bits)."""
    src = bpy.data.images.load(str(Path.cwd() / 'assets/textures/sky/clear_env.jpg'))
    sw, sh = src.size
    im = np.array(src.pixels[:], np.float32).reshape(sh, sw, 4)[::-1, :, :3] * 255.   # pixels : de bas en haut
    bpy.data.images.remove(src)
    n = im.shape[0]
    faces = [im[:, k * n:(k + 1) * n] for k in range(6)]
    u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h
    U, V = np.meshgrid(u, v)
    phi = (U - .5) * 2 * np.pi; th = (.5 - V) * np.pi        # ligne 0 en haut de l'image
    bx = np.cos(th) * np.cos(phi); by = -np.cos(th) * np.sin(phi); bz = np.sin(th)   # convention de Cycles (vérifiée par un rendu)
    gx, gy, gz = by, bz, bx                                   # Blender (x avant, y gauche, z haut) → jeu
    ax, ay, az = np.abs(gx), np.abs(gy), np.abs(gz)
    out = np.zeros((h, w, 3), np.float32)
    sel = [(ax >= ay) & (ax >= az) & (gx > 0), (ax >= ay) & (ax >= az) & (gx <= 0)]
    sel += [(ay > ax) & (ay >= az) & (gy > 0), (ay > ax) & (ay >= az) & (gy <= 0)]
    sel += [(az > ax) & (az > ay) & (gz > 0), (az > ax) & (az > ay) & (gz <= 0)]
    st = [(-gz / ax, -gy / ax), (gz / ax, -gy / ax), (gx / ay, gz / ay), (gx / ay, -gz / ay), (gx / az, -gy / az), (-gx / az, -gy / az)]
    for k in range(6):
        m = sel[k]
        s, t = st[k][0][m], st[k][1][m]
        cx = np.clip((s + 1) * .5 * n - .5, 0, n - 1); cy = np.clip((t + 1) * .5 * n - .5, 0, n - 1)
        x0 = np.floor(cx).astype(int); y0 = np.floor(cy).astype(int); x1 = np.minimum(x0 + 1, n - 1); y1 = np.minimum(y0 + 1, n - 1)
        fx = (cx - x0)[:, None]; fy = (cy - y0)[:, None]; f = faces[k]
        out[m] = (f[y0, x0] * (1 - fx) + f[y0, x1] * fx) * (1 - fy) + (f[y1, x0] * (1 - fx) + f[y1, x1] * fx) * fy
    img = bpy.data.images.new('sky_equirect', w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(np.round(out), 0, 255) / 255.
    img.pixels[:] = px[::-1].ravel(); img.filepath_raw = str(path); img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)


def setup_light(sc):
    for obj in list(sc.objects):
        if obj.type == 'LIGHT' or obj.name == 'Plane':
            bpy.data.objects.remove(obj, do_unlink=True)
    w = sc.world; nt = w.node_tree
    for nd in list(nt.nodes):
        if nd.type not in ('BACKGROUND', 'OUTPUT_WORLD'):
            nt.nodes.remove(nd)
    bg = [nd for nd in nt.nodes if nd.type == 'BACKGROUND'][0]
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(OUT / 'sky_equirect.png'))
    env.image.colorspace_settings.name = 'sRGB'
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.
    w.cycles.sampling_method = 'AUTOMATIC'          # MIS du ciel
    gx, gy, gz = SUN_DIR_GAME; d = Vector((gz, gx, gy)).normalized()
    sun = bpy.data.lights.new('sun_jeu', 'SUN'); sun.energy = SUN_E * math.pi; sun.angle = math.radians(.53)
    so = bpy.data.objects.new('sun_jeu', sun); sc.collection.objects.link(so); so.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    c = sc.cycles
    c.samples = 512; c.use_adaptive_sampling = True; c.adaptive_threshold = .006; c.adaptive_min_samples = 64
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    try:
        c.denoising_quality = 'HIGH'
    except Exception:
        pass
    c.blur_glossy = .3; c.sample_clamp_indirect = 3.; c.max_bounces = 6
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.
    sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False


def fin_mat(k):
    """Principled complet d'une finition (valeurs du jeu) ; albédo au plus 0,8."""
    nm, m, r, c, cr, fl, s, e, col, t2 = FIN[k]
    mat = bpy.data.materials.new('fin_' + nm); nt = mat.node_tree; b = nt.nodes['Principled BSDF']
    base = np.minimum(lin(col), .8); tone = np.minimum(lin(t2), .8)
    b.inputs['Metallic'].default_value = m; b.inputs['Roughness'].default_value = r
    b.inputs['Coat Weight'].default_value = c; b.inputs['Coat Roughness'].default_value = cr; b.inputs['Coat IOR'].default_value = 1.5
    tc = nt.nodes.new('ShaderNodeTexCoord')
    # Relief du vernis (peau d'orange) : bruit submillimétrique, distance en mètres.
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 650; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Distance'].default_value = .00015; bm.inputs['Strength'].default_value = .18
    nt.links.new(nz.outputs['Fac'], bm.inputs['Height'])
    if c > 0:
        nt.links.new(bm.outputs['Normal'], b.inputs['Coat Normal'])
    # Paillettes : normale de la base inclinée au hasard par cellule de 4 mm (comme car_paint.gdshader).
    if fl > 0:
        vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 250; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
        sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (.5, .5, .5)
        sca = nt.nodes.new('ShaderNodeVectorMath'); sca.operation = 'SCALE'; sca.inputs['Scale'].default_value = fl
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'
        nrm = nt.nodes.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
        nt.links.new(vo.outputs['Color'], sub.inputs[0]); nt.links.new(sub.outputs[0], sca.inputs[0])
        nt.links.new(geo.outputs['Normal'], add.inputs[0]); nt.links.new(sca.outputs['Vector'], add.inputs[1]); nt.links.new(add.outputs[0], nrm.inputs[0])
        nt.links.new(nrm.outputs[0], b.inputs['Normal'])
    if s > 0 and t2:
        # Second ton à l'angle rasant : mix(base, ton2, s × (1 − |N·V|)^e).
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = e
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = s; mu.use_clamp = True
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs['A'].default_value = (*base, 1); mx.inputs['B'].default_value = (*tone, 1)
        nt.links.new(lw.outputs['Facing'], pw.inputs[0]); nt.links.new(pw.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], mx.inputs['Factor'])
        nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*base, 1)
    return mat


def avant_mat():
    """Peinture d'avant la refonte (paint_mat de blend_cars.py, réglages du témoin ht) dans la couleur de la Vernie."""
    m = ns['paint_mat'](tuple(np.minimum(lin(FIN[0][8]), .8)), True); m.name = 'avant'
    return m


def real(vid):
    """Cotes réelles (REAL de scripts/data/vehicle_types.gd) : L, W et haut ride + H + cabH ; le jeu les multiplie par SCALE."""
    import re
    s = (Path.cwd() / 'scripts/data/vehicle_types.gd').read_text()
    d = re.search(r'"%s": \{([^}]*)\}' % vid, s).group(1)
    g = lambda k: float(re.search(r'"%s": ([0-9.]+)' % k, d).group(1))
    return g('L'), g('W'), g('ride') + g('H') + g('cabH')


def view_cam(S, cam, vw):
    L, W, top = real(S['id'])
    if vw == 'gp':
        # Gros plan d'aile avant droite, caméra basse et longue focale : la ligne d'horizon se reflète sur le flanc.
        tgt = Vector((L * .3, -W * .47, top * .42)); a = math.radians(28); e = math.radians(3.); d = L * .95
        cam.data.lens = 24 / (2 * math.tan(math.radians(14)))
    else:
        az, el, dm = ns['VIEWDEF'][vw]; a = math.radians(az); e = math.radians(el); d = L * dm
        tgt = Vector((0, 0, top * .48)); cam.data.lens = 24 / (2 * math.tan(math.radians(16)))   # champ vertical 32°
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24
    cam.location = tgt + Vector((math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()


def paint_objs(sc, pm):
    return [o for o in sc.objects if o.type == 'MESH' and any(s.material == pm for s in o.material_slots)]


def render_mask(sc, cam, S, pm, vw):
    """Masque de la caisse peinte (blanc) : Workbench, couleurs à plat, rapide."""
    eng = sc.render.engine; sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.background_type = 'VIEWPORT'; sh.background_color = (0, 0, 0)
    keep = {}
    for m in bpy.data.materials:
        keep[m.name] = tuple(m.diffuse_color); m.diffuse_color = (1, 1, 1, 1) if m == pm else (0, 0, 0, 1)
    sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = str(OUT / f"{S['id']}_mask_{vw}.png"); bpy.ops.render.render(write_still=True)
    for m in bpy.data.materials:
        if m.name in keep:
            m.diffuse_color = keep[m.name]
    sc.render.engine = eng


if not (OUT / 'sky_equirect.png').exists():
    sky_equirect(OUT / 'sky_equirect.png')
for vid in IDS:
    S = ns['SPEC'](vid); sc, cam, tgt, dist = ns['build'](S)
    setup_light(sc)
    pm = [m for m in bpy.data.materials if m.name.startswith('paint')][0]
    objs = paint_objs(sc, pm)
    print('TEMOIN', vid, 'cotes', real(vid), 'objets peints', len(objs), flush=True)
    for vw in VIEWS:
        view_cam(S, cam, vw)
        if not (OUT / f'{vid}_mask_{vw}.png').exists():
            render_mask(sc, cam, S, pm, vw)
    cur = pm
    for f in FINS:
        if f == 'avant':
            new = avant_mat(); vws = [v for v in VIEWS if v in ('q', 'gp')]; tag = 'avant'
        else:
            new = fin_mat(int(f)); vws = VIEWS; tag = FIN[int(f)][0]
        for o in sc.objects:
            if o.type == 'MESH':
                for s in o.material_slots:
                    if s.material == cur:
                        s.material = new
        cur = new
        for vw in vws:
            view_cam(S, cam, vw)
            p = OUT / f'{vid}_{tag}_{vw}.png'
            if p.exists():
                continue
            sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
            print('RENDU', p.name, flush=True)
print('PAINT FINISHES BLENDER OK', flush=True)
