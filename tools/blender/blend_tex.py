"""Blender (bpy) generator for tileable ground materials: grass, asphalt, mud, sand.
Each surface is a real 3D micro-scene (displaced soil + scattered blades / stones / straw),
rendered top-down orthographic with Cycles in three passes: albedo, world normal, data (roughness, height, AO).
Objects crossing the tile border are duplicated on the opposite side so the result tiles seamlessly."""
import bpy, numpy as np, math, os, sys, time
OUT = os.environ.get('OUT','/home/claude/tex/raw')
os.makedirs(OUT, exist_ok=True)
RES = int(os.environ.get('RES', '1008'))
SPP = int(os.environ.get('SPP', '12'))
which = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['grass', 'asphalt', 'mud', 'sand']

def fbm(N, beta, rng, lo=1.0):
    w = rng.standard_normal((N, N))
    F = np.fft.fft2(w)
    k = np.sqrt(np.fft.fftfreq(N)[:, None]**2 + np.fft.fftfreq(N)[None, :]**2)
    k[0, 0] = 1
    F = F / k**(beta/2)
    F[0, 0] = 0
    if lo > 1:  # remove the largest features
        F[k < lo/N] = 0
    h = np.real(np.fft.ifft2(F))
    return (h - h.mean()) / (h.std() + 1e-9)

def sample(field, u, v):
    """bilinear, periodic; u,v in tile units (any range)"""
    N = field.shape[0]
    x = (u % 1.0) * N; y = (v % 1.0) * N
    i = np.floor(x).astype(int); j = np.floor(y).astype(int); fx = x - i; fy = y - j
    i0 = i % N; j0 = j % N; i1 = (i+1) % N; j1 = (j+1) % N
    # field indexed [row=v, col=u]
    a = field[j0, i0]; b = field[j0, i1]; c = field[j1, i0]; d = field[j1, i1]
    return (a*(1-fx)+b*fx)*(1-fy) + (c*(1-fx)+d*fx)*fy

def reset(T):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SPP
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 1
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.threads_mode = 'AUTO'
    w = bpy.data.worlds.new('w'); w.color = (0, 0, 0); sc.world = w
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = T; cd.clip_start = .01; cd.clip_end = 10
    cam = bpy.data.objects.new('cam', cd); cam.location = (0, 0, 2); sc.collection.objects.link(cam); sc.camera = cam
    return sc

def mesh_obj(name, V, F, col, rough):
    me = bpy.data.meshes.new(name)
    V = np.ascontiguousarray(V, dtype=np.float32); F = np.ascontiguousarray(F, dtype=np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F)*3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), dtype=bool))
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    c4 = np.concatenate([np.asarray(col, np.float32), np.ones((len(V), 1), np.float32)], 1)
    ca.data.foreach_set('color', c4.ravel())
    ra = me.attributes.new('rough', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.asarray(rough, np.float32))
    me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob

def mats(zmin, zmax, aod):
    out = {}
    for kind in ('alb', 'nrm', 'dat'):
        m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
        nt.links.new(em.outputs[0], o.inputs['Surface'])
        if kind == 'alb':
            a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'
            nt.links.new(a.outputs['Color'], em.inputs['Color'])
        elif kind == 'nrm':
            g = nt.nodes.new('ShaderNodeNewGeometry')
            vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'
            vm.inputs[1].default_value = (.5, .5, .5); vm.inputs[2].default_value = (.5, .5, .5)
            nt.links.new(g.outputs['Normal'], vm.inputs[0]); nt.links.new(vm.outputs[0], em.inputs['Color'])
        else:
            a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'rough'
            g = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ')
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = zmin; mr.inputs['From Max'].default_value = zmax
            ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = aod
            cc = nt.nodes.new('ShaderNodeCombineColor')
            nt.links.new(g.outputs['Position'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
            nt.links.new(a.outputs['Fac'], cc.inputs[0]); nt.links.new(mr.outputs[0], cc.inputs[1]); nt.links.new(ao.outputs['AO'], cc.inputs[2])
            nt.links.new(cc.outputs[0], em.inputs['Color'])
        out[kind] = m
    return out

def render_all(name, zmin, zmax, aod):
    sc = bpy.context.scene; M = mats(zmin, zmax, aod)
    for kind, view, depth in (('alb', 'Standard', '8'), ('nrm', 'Raw', '16'), ('dat', 'Raw', '16')):
        for ob in sc.objects:
            if ob.type == 'MESH':
                ob.data.materials.clear(); ob.data.materials.append(M[kind])
        sc.view_settings.view_transform = view; sc.view_settings.look = 'None'
        sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = depth
        sc.render.filepath = f'{OUT}/{name}_{kind}.png'
        t = time.time(); bpy.ops.render.render(write_still=True); print(name, kind, round(time.time()-t, 1), 's', flush=True)

def ground(T, H, colfn, roughfn, n=384, margin=8):
    """displaced periodic plane slightly larger than the tile"""
    N = n + 2*margin; d = T/n
    xs = (np.arange(N+1) - margin)*d - T/2
    X, Y = np.meshgrid(xs, xs)
    u = (X + T/2)/T; v = (Y + T/2)/T
    Z = H(u, v)
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange((N+1)*(N+1)).reshape(N+1, N+1)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, :-1].ravel(); e = idx[1:, 1:].ravel()
    F = np.concatenate([np.stack([a, b, e], 1), np.stack([a, e, c], 1)])
    return mesh_obj('ground', V, F, colfn(u.ravel(), v.ravel(), Z.ravel()), roughfn(u.ravel(), v.ravel(), Z.ravel()))

ICO = {}
def ico(lv=2):
    if lv not in ICO:
        t = (1+5**.5)/2
        V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        V = [np.array(p)/np.linalg.norm(p) for p in V]
        for _ in range(lv):
            cache = {}; NF = []
            def mid(i, j):
                k = (min(i, j), max(i, j))
                if k not in cache:
                    p = V[i]+V[j]; V.append(p/np.linalg.norm(p)); cache[k] = len(V)-1
                return cache[k]
            for a, b, c in F:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a); NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            F = NF
        ICO[lv] = (np.array(V, np.float32), np.array(F, np.int32))
    return ICO[lv]

def rot(rng):
    q = rng.standard_normal(4); q /= np.linalg.norm(q); w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]], np.float32)

def wrap_copies(x, y, r, T):
    out = [(x, y)]
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            if dx == 0 and dy == 0: continue
            nx, ny = x+dx, y+dy
            if -T/2-r < nx < T/2+r and -T/2-r < ny < T/2+r: out.append((nx, ny))
    return out

def rocks(name, T, count, size, H, colfn, roughfn, rng, flat=(.45, .8), sink=.35, jitter=.28, lv=2):
    V0, F0 = ico(lv); Vs = []; Fs = []; Cs = []; Rs = []; off = 0
    for i in range(count):
        s = size(rng); x, y = rng.uniform(-T/2, T/2, 2)
        sc = np.array([s*rng.uniform(.7, 1.3), s*rng.uniform(.7, 1.3), s*rng.uniform(*flat)], np.float32)
        Rm = rot(rng)
        P = V0*(1+jitter*(rng.random((len(V0), 1)).astype(np.float32)-.5))
        P = (P*sc) @ Rm.T
        P[:, 2] = np.maximum(P[:, 2], P[:, 2]*.55)  # flattened worn top
        col = colfn(rng); rgh = roughfn(rng)
        z0 = H((x+T/2)/T, (y+T/2)/T) - s*flat[1]*sink
        for cx, cy in wrap_copies(x, y, s*1.6, T):
            Q = P + np.array([cx, cy, z0], np.float32)
            Vs.append(Q); Fs.append(F0+off); off += len(Q)
            shade = (1-.25*(1-(P[:, 2]-P[:, 2].min())/(np.ptp(P[:, 2])+1e-6)))[:, None]
            Cs.append(np.clip(col*shade*(.9+.2*rng.random((len(Q), 1))), 0, 1)); Rs.append(np.full(len(Q), rgh, np.float32))
    return mesh_obj(name, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs), np.concatenate(Rs))

def blades(name, T, count, H, rng, Lr=(.03, .08), Wr=(.0025, .0045), seg=4, palette=None):
    Vs = []; Fs = []; Cs = []; Rs = []; off = 0
    for i in range(count):
        x, y = rng.uniform(-T/2, T/2, 2); L = rng.uniform(*Lr); W = rng.uniform(*Wr)
        th = rng.uniform(0, 2*np.pi); lean = rng.uniform(.35, 1.25); curl = rng.uniform(.2, .9)
        d = np.array([np.cos(th), np.sin(th)]); side = np.array([-d[1], d[0]])
        base, tip = palette(rng)
        z0 = H((x+T/2)/T, (y+T/2)/T)
        pts = []; cols = []
        for k in range(seg+1):
            t = k/seg; a = lean + curl*t*t
            px = np.sin(a)*L*t; pz = np.cos(a)*L*t*.85
            w = W*(1-t*.92)
            for sgn in (-1, 1):
                pts.append((px*d[0]+sgn*w*side[0], px*d[1]+sgn*w*side[1], pz))
            c = base*(1-t)+tip*t; cols += [c, c]
        P = np.array(pts, np.float32); C = np.array(cols, np.float32)
        F = []
        for k in range(seg):
            a0 = 2*k; F += [(a0, a0+1, a0+3), (a0, a0+3, a0+2)]
        F = np.array(F, np.int32)
        for cx, cy in wrap_copies(x, y, L, T):
            Vs.append(P+np.array([cx, cy, z0], np.float32)); Fs.append(F+off); off += len(P); Cs.append(C); Rs.append(np.full(len(P), .62, np.float32))
    return mesh_obj(name, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs), np.concatenate(Rs))

def sticks(name, T, count, H, rng, Lr, R, colfn, rough):
    """straw / twigs: thin hexagonal prisms lying on the ground"""
    Vs = []; Fs = []; Cs = []; Rs = []; off = 0
    for i in range(count):
        x, y = rng.uniform(-T/2, T/2, 2); L = rng.uniform(*Lr); th = rng.uniform(0, np.pi)
        d = np.array([np.cos(th), np.sin(th), rng.uniform(-.08, .08)], np.float32); d /= np.linalg.norm(d)
        u = np.cross(d, [0, 0, 1]).astype(np.float32); u /= np.linalg.norm(u); w = np.cross(d, u)
        P = []
        for e in (-L/2, L/2):
            for k in range(6):
                a = k/6*2*np.pi; P.append(d*e + (u*np.cos(a)+w*np.sin(a))*R)
        P = np.array(P, np.float32); F = []
        for k in range(6):
            a, b = k, (k+1) % 6; F += [(a, b, 6+b), (a, 6+b, 6+a)]
        F = np.array(F, np.int32); col = colfn(rng)
        z0 = H((x+T/2)/T, (y+T/2)/T) + R*.4
        for cx, cy in wrap_copies(x, y, L/2, T):
            Vs.append(P+np.array([cx, cy, z0], np.float32)); Fs.append(F+off); off += len(P)
            Cs.append(np.tile(col, (len(P), 1)).astype(np.float32)); Rs.append(np.full(len(P), rough, np.float32))
    return mesh_obj(name, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs), np.concatenate(Rs))

def srgb2lin(c):
    c = np.asarray(c, np.float32); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)

# ---------------------------------------------------------------- surfaces
def make_grass():
    T = 1.0; rng = np.random.default_rng(11); reset(T)
    h1 = fbm(256, 3.2, rng); h2 = fbm(256, 2.0, rng)
    H = lambda u, v: sample(h1, u, v)*.004 + sample(h2, u, v)*.0012
    soil = lambda u, v, z: np.stack([.16+.04*sample(h2, u, v), .12+.03*sample(h2, u, v), .07+0*u], 1)
    ground(T, H, lambda u, v, z: np.clip(soil(u, v, z), 0, 1), lambda u, v, z: np.full(len(u), .9))
    pal_rng = np.random.default_rng(5); patch = fbm(64, 3.0, pal_rng)
    def pal(r):
        k = r.random()
        if k < .07: b, t = np.array([.20, .17, .07]), np.array([.55, .48, .22])      # dry straw blade
        elif k < .1: b, t = np.array([.10, .08, .04]), np.array([.24, .18, .09])     # dead
        else:
            g = r.uniform(.75, 1.15); b = np.array([.035, .075, .02])*g; t = np.array([.16, .30, .06])*g*r.uniform(.85, 1.2)
        return b.astype(np.float32), t.astype(np.float32)
    blades('blades', T, 16000, H, rng, palette=pal)
    # a few clover leaves and tiny stones
    rocks('pebbles', T, 60, lambda r: r.uniform(.003, .008), H, lambda r: np.array([.32, .29, .25])*r.uniform(.7, 1.2), lambda r: .7, rng)
    render_all('grass', -.01, .07, .02)

def make_asphalt():
    T = 1.0; rng = np.random.default_rng(23); reset(T)
    h1 = fbm(256, 2.6, rng); h2 = fbm(256, 1.4, rng)
    H = lambda u, v: sample(h1, u, v)*.0015 + sample(h2, u, v)*.0006
    ground(T, H, lambda u, v, z: np.stack([.035+.01*sample(h2, u, v)]*3, 1)*np.array([1, 1, 1.05]), lambda u, v, z: np.clip(.72+.08*sample(h2, u, v), 0, 1))
    def col(r):
        k = r.random()
        if k < .55: g = r.uniform(.16, .34); return np.array([g, g, g*1.04])
        if k < .8: g = r.uniform(.30, .52); return np.array([g, g*.97, g*.92])
        if k < .93: g = r.uniform(.08, .16); return np.array([g, g, g])
        return np.array([.42, .33, .26])*r.uniform(.8, 1.2)
    rocks('aggregate', T, 5200, lambda r: r.uniform(.0022, .0075)*(1.6 if r.random() < .08 else 1), H, col, lambda r: r.uniform(.45, .7), rng, flat=(.35, .6), sink=.55)
    rocks('fines', T, 9000, lambda r: r.uniform(.0008, .0018), H, col, lambda r: .7, rng, flat=(.4, .7), sink=.4, lv=1)
    render_all('asphalt', -.006, .006, .006)

def make_mud():
    T = 1.5; rng = np.random.default_rng(37); reset(T)
    h1 = fbm(256, 3.4, rng); h2 = fbm(256, 2.2, rng); h3 = fbm(256, 1.6, rng)
    clod = np.abs(fbm(256, 2.8, rng))
    H = lambda u, v: sample(h1, u, v)*.018 + sample(clod, u, v)*.008 + sample(h2, u, v)*.003 + sample(h3, u, v)*.0008
    def colf(u, v, z):
        wet = np.clip((-z+.004)/.02, 0, 1)
        base = np.stack([.20+.03*sample(h2, u, v), .14+.02*sample(h2, u, v), .085+0*u], 1)
        dry = np.clip(sample(h3, u, v)*.5+.5, 0, 1)[:, None]*np.clip(z/.02, 0, 1)[:, None]
        c = base*(1-.45*wet[:, None]) + np.array([.12, .09, .05])*dry*.6
        return np.clip(c, 0, 1)
    ground(T, H, colf, lambda u, v, z: np.clip(.85-.7*np.clip((-z+.002)/.012, 0, 1), .1, 1), n=448)
    rocks('stones', T, 260, lambda r: r.uniform(.004, .016), H, lambda r: np.array([.30, .26, .21])*r.uniform(.6, 1.2), lambda r: .55, rng, sink=.5)
    rocks('clods', T, 420, lambda r: r.uniform(.008, .03), H, lambda r: np.array([.19, .135, .08])*r.uniform(.75, 1.15), lambda r: r.uniform(.55, .9), rng, flat=(.35, .6), sink=.45, jitter=.6)
    sticks('straw', T, 90, H, rng, (.03, .12), .0012, lambda r: np.array([.62, .52, .26])*r.uniform(.7, 1.1), .6)
    render_all('mud', -.04, .045, .03)

def make_sand():
    T = 1.0; rng = np.random.default_rng(41); reset(T)
    h1 = fbm(256, 3.0, rng); h2 = fbm(512, .8, rng); warp = fbm(128, 3.5, rng)
    def H(u, v):
        ph = 2*np.pi*(3*u + 7*v) + sample(warp, u, v)*1.8
        rip = (np.sin(ph) + .35*np.sin(2*ph+1.3))*.0022
        return rip*np.clip(sample(h1, u, v)*.5+.8, 0, 1.2) + sample(h1, u, v)*.004 + sample(h2, u, v)*.00035
    def colf(u, v, z):
        g = sample(h2, u, v); c = np.stack([.62+.05*g, .50+.045*g, .34+.035*g], 1)
        c *= (1+np.clip(z/.004, -1, 1)*.06)[:, None]
        return np.clip(c, 0, 1)
    ground(T, H, colf, lambda u, v, z: np.full(len(u), .92), n=512)
    rocks('grains', T, 2600, lambda r: r.uniform(.0008, .0022), H, lambda r: (np.array([.7, .6, .45]) if r.random() < .6 else np.array([.3, .26, .22]))*r.uniform(.8, 1.15), lambda r: .7, rng, sink=.45, lv=1)
    rocks('pebbles', T, 70, lambda r: r.uniform(.003, .009), H, lambda r: np.array([.5, .44, .36])*r.uniform(.6, 1.2), lambda r: .55, rng)
    render_all('sand', -.012, .012, .008)

def make_sand_dome():
    """Sable du Dôme (« Pleins feux ») : tuile de 3 m (au lieu de 1 m), isotrope. Les rides de vent sont dessinées par
    le shader du sol (un seul vent pour toute l'arène) : ici, seulement de molles ondulations, des cuvettes de pas, le
    grain grossier et de rares gravillons. Usage : blender -b -P blend_tex.py -- sand_dome (RES=1008 pour le 2K,
    RES=2032 pour le 4K) ; sorties sand_dome_{alb,nrm,dat}.png dans OUT, assemblées par post_tex_dome.py."""
    T = 3.0; rng = np.random.default_rng(53); reset(T)
    h1 = fbm(256, 3.2, rng, lo=2.0); h2 = fbm(512, 1.2, rng); h3 = fbm(256, 2.4, rng); tone = fbm(128, 2.6, rng)
    # Cuvettes : petits creux ronds de 4 à 9 cm, périodiques (traces de pas et de gouttes d'arrosage).
    pk = [(rng.random(), rng.random(), rng.uniform(.012, .03), rng.uniform(.002, .005)) for _ in range(46)]
    def H(u, v):
        z = sample(h1, u, v)*.0045 + sample(h3, u*2, v*2)*.0012 + sample(h2, u*3, v*3)*.0004
        for cx, cy, r, d in pk:
            du = (u - cx + .5) % 1.0 - .5; dv = (v - cy + .5) % 1.0 - .5
            z = z - d*np.exp(-(du*du + dv*dv)/(r*r))
        return z
    def colf(u, v, z):
        g = sample(h2, u*3, v*3); t = sample(tone, u, v)
        c = np.stack([.63+.035*g+.03*t, .52+.03*g+.022*t, .37+.024*g+.012*t], 1)
        c *= (1+np.clip(z/.006, -1, 1)*.07)[:, None]
        return np.clip(c, 0, .8)
    ground(T, H, colf, lambda u, v, z: np.clip(.9 + sample(h2, u*3, v*3)*.03, 0, 1), n=512)
    quartz = lambda r: (np.array([.74, .66, .5]) if r.random() < .55 else (np.array([.8, .76, .68]) if r.random() < .5 else np.array([.34, .28, .22])))*r.uniform(.8, 1.1)
    rocks('grains', T, 11000, lambda r: r.uniform(.0022, .0052), H, quartz, lambda r: .62 if r.random() < .3 else .8, rng)
    rocks('gravel', T, 90, lambda r: r.uniform(.006, .013), H, lambda r: np.array([.52, .46, .38])*r.uniform(.6, 1.15), lambda r: .6, rng)
    render_all('sand_dome', -.02, .016, .012)

for w in which:
    t = time.time(); globals()['make_'+w](); print('DONE', w, round(time.time()-t, 1), flush=True)
