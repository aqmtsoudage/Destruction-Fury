"""Sols vus de dessus, raccordables : gazon, enrobé, terre, sable (Blender, bpy).
Chaque sol est une vraie petite scène en volume (terrain bosselé, brins, granulats, mottes, paille), rendue à la verticale par
Cycles en trois passes : couleur, normale du monde, données (rugosité, hauteur, occlusion). Ce qui dépasse du carreau est répété
en face : aucun raccord visible.
Usage : OUT=<dossier des rendus> RES=2016 python3 tools/blender/blend_tex.py -- [grass asphalt mud sand]
Sorties : <sol>_{alb,nrm,dat}.png dans OUT, assemblées par tools/blender/post_tex.py."""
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

def wrap_copies(x, y, r, T):
    out = [(x, y)]
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            if dx == 0 and dy == 0: continue
            nx, ny = x+dx, y+dy
            if -T/2-r < nx < T/2+r and -T/2-r < ny < T/2+r: out.append((nx, ny))
    return out

# rot et rocks : utilisées par blend_more.py, qui charge ce fichier.
def rot(rng):
    q = rng.standard_normal(4); q /= np.linalg.norm(q); w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]], np.float32)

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
def lame(x, lo, hi):
    """passage adouci de 0 à 1 entre lo et hi (smoothstep)"""
    t = np.clip((x-lo)/(hi-lo), 0, 1); return t*t*(3-2*t)

def brins(name, T, H, x, y, L, W, th, lean, curl, base, tip, seg=4, rough=.6):
    """brins d'herbe d'un seul maillage : tous les tableaux ont une valeur par brin (x, y au pied, L longueur, W demi-largeur,
    th direction, lean inclinaison, curl courbure) ; ceux qui dépassent du carreau sont répétés en face"""
    X, Y, I = [], [], []; k0 = np.arange(len(x))
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            k = (np.abs(x+dx) < T/2+L) & (np.abs(y+dy) < T/2+L)
            X.append(x[k]+dx); Y.append(y[k]+dy); I.append(k0[k])
    X, Y, I = np.concatenate(X), np.concatenate(Y), np.concatenate(I)
    z0 = H((X+T/2)/T, (Y+T/2)/T); d = np.stack([np.cos(th), np.sin(th)], 1)[I]; L, W, lean, curl, base, tip = L[I], W[I], lean[I], curl[I], base[I], tip[I]
    n = len(X); V = np.empty((n, 2*(seg+1), 3), np.float32); C = np.empty_like(V)
    for k in range(seg+1):
        t = k/seg; a = lean + curl*t*t; px = np.sin(a)*L*t; pz = np.cos(a)*L*t*.85; w = W*(1-t**1.6*.94)*(.75+.25*min(t*4, 1))
        for j, sg in enumerate((-1, 1)):
            V[:, 2*k+j, 0] = X+px*d[:, 0]-sg*w*d[:, 1]; V[:, 2*k+j, 1] = Y+px*d[:, 1]+sg*w*d[:, 0]; V[:, 2*k+j, 2] = z0+pz
            C[:, 2*k+j] = (base*(1-t)+tip*t)*(.94 if sg < 0 else 1.06)
    f = np.array([q for k in range(seg) for q in ((2*k, 2*k+1, 2*k+3), (2*k, 2*k+3, 2*k+2))], np.int32)
    F = (f[None]+np.arange(n, dtype=np.int32)[:, None, None]*2*(seg+1)).reshape(-1, 3)
    return mesh_obj(name, V.reshape(-1, 3), F, np.clip(C.reshape(-1, 3), 0, 1), np.full(n*2*(seg+1), rough, np.float32))

def cailloux(name, T, H, x, y, s, col, rough, rng, flat=(.45, .8), sink=.35, jitter=.28, lv=1, cut=9., dirt=None):
    """pierres, mottes ou gravillons d'un seul maillage (une valeur par pierre) ; cut : hauteur où le dessus est usé (en rayons),
    dirt : couleur du pied, mêlée au flanc"""
    V0, F0 = ico(lv); X, Y, I = [], [], []; k0 = np.arange(len(x))
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            k = (np.abs(x+dx) < T/2+s*1.6) & (np.abs(y+dy) < T/2+s*1.6)
            X.append(x[k]+dx); Y.append(y[k]+dy); I.append(k0[k])
    X, Y, I = np.concatenate(X), np.concatenate(Y), np.concatenate(I); m = len(V0); n = len(x)
    q = rng.standard_normal((n, 4)); q /= np.linalg.norm(q, axis=1, keepdims=True); w, a, b, c = q.T
    R = np.stack([1-2*(b*b+c*c), 2*(a*b-c*w), 2*(a*c+b*w), 2*(a*b+c*w), 1-2*(a*a+c*c), 2*(b*c-a*w), 2*(a*c-b*w), 2*(b*c+a*w), 1-2*(a*a+b*b)], 1).reshape(n, 3, 3)
    P = V0[None]*(1+jitter*(rng.random((n, m, 1))-.5)); P = np.einsum('nij,nmj->nmi', R, P)      # tournée, puis aplatie : la pierre repose à plat
    P *= np.stack([rng.uniform(.75, 1.3, n), rng.uniform(.75, 1.3, n), rng.uniform(*flat, n)], 1)[:, None]
    P[:, :, 2] = np.minimum(P[:, :, 2], cut); P *= s[:, None, None]
    zt = P[:, :, 2]; h = (zt-zt.min(1, keepdims=True))/(np.ptp(zt, axis=1)[:, None]+1e-9)
    C = col[:, None]*(.74+.26*h[:, :, None])*(.9+.2*rng.random((n, m, 1)))
    if dirt is not None: C = C*lame(h, .25, .6)[:, :, None]+np.asarray(dirt)*(1-lame(h, .25, .6))[:, :, None]
    Q = P[I]; Q[:, :, 0] += X[:, None]; Q[:, :, 1] += Y[:, None]; Q[:, :, 2] += (H((X+T/2)/T, (Y+T/2)/T)+s[I]*(flat[1]*.5-sink))[:, None]
    F = (F0[None]+np.arange(len(X), dtype=np.int32)[:, None, None]*m).reshape(-1, 3)
    return mesh_obj(name, Q.reshape(-1, 3), F, np.clip(C[I].reshape(-1, 3), 0, 1), np.repeat(rough[I], m).astype(np.float32))

def make_grass():
    """gazon d'arène : touffes de 6 à 14 cm, brins courts entre elles, terre qui affleure par endroits, brins secs"""
    T = 1.5; rng = np.random.default_rng(11); reset(T); g = lambda *a: rng.uniform(*a)
    h1 = fbm(512, 3.2, rng); h2 = fbm(512, 2.0, rng); dens = fbm(256, 3.0, rng, lo=2.); hue = fbm(256, 2.6, rng, lo=2.)
    nt = 760; tx, ty = g(-T/2, T/2, nt), g(-T/2, T/2, nt); tr = g(.03, .075, nt); keep = sample(dens, tx/T+.5, ty/T+.5) > -1.05; tx, ty, tr = tx[keep], ty[keep], tr[keep]; nt = len(tx)
    # une petite butte sous chaque touffe : le volume qui se lit de loin
    N = 512; gy, gx = np.meshgrid((np.arange(N)+.5)/N, (np.arange(N)+.5)/N, indexing='ij'); mound = np.zeros((N, N))
    for x, y, r in zip(tx/T+.5, ty/T+.5, tr/T):
        k = int(r*N*2.6)+2; i = (np.arange(int(y*N)-k, int(y*N)+k)) % N; j = (np.arange(int(x*N)-k, int(x*N)+k)) % N; ii, jj = np.meshgrid(i, j, indexing='ij')
        du = (gx[ii, jj]-x+.5) % 1-.5; dv = (gy[ii, jj]-y+.5) % 1-.5; mound[ii, jj] = np.maximum(mound[ii, jj], np.exp(-(du*du+dv*dv)/(r*r))*r*T*.3)
    H = lambda u, v: sample(h1, u, v)*.006 + sample(h2, u, v)*.0014 + sample(mound, u-.5/N, v-.5/N)
    def soil(u, v, z):
        a = sample(h2, u, v); w = lame(sample(mound, u, v), .002, .012)[:, None]
        return np.clip(np.stack([.15+.035*a, .105+.026*a, .06+.012*a], 1)*(1-.45*w), 0, 1)
    ground(T, H, soil, lambda u, v, z: np.full(len(u), .92), n=768)
    def teinte(x, y, n):
        t = sample(hue, x/T+.5, y/T+.5)[:, None]; k = rng.random(n)[:, None]; v = rng.uniform(.72, 1.22, n)[:, None]
        b = np.array([.030, .058, .016])*v; e = np.array([.135, .235, .048])*v*rng.uniform(.8, 1.2, n)[:, None]
        e = e*np.where(t > 0, 1+t*np.array([.22, .06, -.05]), 1+t*np.array([.13, .11, .12]))            # touffes jaunies, touffes plus sombres
        sec = k < .07; mort = (k >= .07) & (k < .12)
        return np.where(sec, [.17, .14, .06], np.where(mort, [.09, .07, .035], b)), np.clip(np.where(sec, np.array([.50, .42, .20])*v, np.where(mort, np.array([.22, .165, .08])*v, e)), 0, 1)
    k = np.repeat(np.arange(nt), rng.integers(70, 130, nt)); n = len(k); a = g(0, 2*np.pi, n); r = tr[k]*np.sqrt(rng.random(n))
    x, y = tx[k]+np.cos(a)*r, ty[k]+np.sin(a)*r; L = g(.028, .062, n)*(tr[k]/.052)**.5; b, e = teinte(x, y, n)
    brins('touffes', T, H, x, y, L, g(.0011, .0024, n), a+g(-.7, .7, n), .18+.85*r/tr[k]*g(.6, 1.2, n), g(.2, 1.0, n), b, e)
    n = 52000; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); k = sample(dens, x/T+.5, y/T+.5) > g(-1.5, -.5, n); x, y = x[k], y[k]; n = len(x); b, e = teinte(x, y, n)
    brins('gazon', T, H, x, y, g(.014, .036, n), g(.0009, .002, n), g(0, 2*np.pi, n), g(.3, 1.25, n), g(.2, .9, n), b*.9, e*.92, seg=3)
    n = 1500; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n)                                                 # brins secs couchés
    brins('paille', T, H, x, y, g(.03, .075, n), g(.0008, .0016, n), g(0, 2*np.pi, n), g(1.25, 1.5, n), g(0, .15, n), np.tile([.40, .33, .16], (n, 1))*g(.7, 1.1, (n, 1)), np.tile([.56, .48, .25], (n, 1))*g(.7, 1.1, (n, 1)), seg=3)
    n = 260; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); cailloux('pierres', T, H, x, y, g(.002, .006, n), np.array([.30, .27, .23])*g(.6, 1.2, (n, 1)), np.full(n, .75), rng, dirt=[.12, .085, .05])
    render_all('grass', -.02, .075, .035)

def make_asphalt():
    """enrobé usé : granulats de 4 à 11 mm au dessus poli, presque à fleur d'un liant sombre, poussière dans les creux, granulats partis.
    Ni fissure ni reprise ici (elles se répéteraient tous les 1,5 m) : elles viennent de l'usure et du shader."""
    T = 1.5; rng = np.random.default_rng(23); reset(T); g = lambda *a: rng.uniform(*a)
    h1 = fbm(512, 3.0, rng, lo=2.); h2 = fbm(1024, 1.7, rng); h3 = fbm(512, 2.4, rng, lo=8.); use = fbm(256, 2.6, rng, lo=2.)
    H = lambda u, v: sample(h1, u, v)*.0020 + sample(h3, u, v)*.0009 + sample(h2, u, v)*.00035
    def liant(u, v, z):
        p = lame(sample(h2, u, v)*.7-sample(h3, u, v)*.6+sample(use, u, v)*.7, .1, 2.)[:, None]
        return np.clip(np.array([.034, .034, .036])*(1-p)+np.array([.088, .080, .069])*p, 0, 1)
    ground(T, H, liant, lambda u, v, z: np.clip(.86+.05*sample(h2, u, v), 0, 1), n=1280)
    def col(n):
        k = rng.random(n)[:, None]; v = rng.random((n, 1)); gris = np.array([1, .99, .97])
        return np.where(k < .55, gris*(.075+.06*v), np.where(k < .82, gris*(.12+.07*v), np.where(k < .95, gris*(.045+.035*v), np.where(k < .985, np.array([.17, .14, .113])*(.8+.4*v), gris*(.21+.09*v)))))
    def semis(nom, pas, lo, hi, trous, **kw):
        m = int(T/pas); i, j = np.meshgrid(np.arange(m), np.arange(m)); x = ((i.ravel()+g(-.1, 1.1, m*m))/m-.5)*T; y = ((j.ravel()+g(-.1, 1.1, m*m))/m-.5)*T
        u, v = x/T+.5, y/T+.5; k = rng.random(m*m) > trous+.35*lame(sample(use, u, v), .4, 1.8); x, y = x[k], y[k]; n = len(x)
        cailloux(nom, T, H, x, y, lo*(hi/lo)**rng.random(n), col(n), g(.5, .78, n), rng, **kw)
    semis('gros', .0118, .0030, .0060, .14, flat=(.5, .75), sink=.36, cut=.42, jitter=.6, dirt=[.040, .039, .037])
    semis('moyens', .0074, .0015, .0031, .18, flat=(.5, .8), sink=.30, cut=.5, jitter=.6, dirt=[.040, .039, .037])
    semis('fins', .0052, .0007, .0015, .3, flat=(.5, .9), sink=.16, lv=0)
    render_all('asphalt', -.008, .008, .006)

def make_mud():
    """terre de derby : retournée puis séchée, mottes de 4 mm à 5 cm, croûte claire sur les hauts, creux humides et lisses, cailloux, brins de paille"""
    T = 2.; rng = np.random.default_rng(37); reset(T); g = lambda *a: rng.uniform(*a)
    h1 = fbm(512, 3.4, rng, lo=2.); h2 = fbm(512, 2.3, rng, lo=6.); h3 = fbm(1024, 1.7, rng); br = np.abs(fbm(512, 2.9, rng, lo=4.)); sec = fbm(512, 2.4, rng, lo=2.)
    H = lambda u, v: sample(h1, u, v)*.011 + (.8-sample(br, u, v))*.0085 + sample(h2, u, v)*.0032 + sample(h3, u, v)*.0009
    def colf(u, v, z):
        w = lame(-z, .004, .022)[:, None]; s = np.clip(lame(z, -.004, .02)*.75+sample(sec, u, v)*.16, 0, 1)[:, None]; n = sample(h3, u, v)[:, None]
        c = np.array([.150, .100, .060])*(1-s)+np.array([.30, .222, .148])*s
        return np.clip(c*(1+.07*n)*(1-.42*w), 0, 1)
    ground(T, H, colf, lambda u, v, z: np.clip(.92-.62*lame(-z, .010, .024), .15, 1), n=1024)
    dc = lambda n: np.where(rng.random((n, 1)) < .55, np.array([.27, .20, .132]), np.array([.17, .117, .072]))*g(.75, 1.2, (n, 1))
    for nom, n, lo, hi, lv, jit in (('mottes', 210, .014, .034, 3, .34), ('motteaux', 2600, .005, .014, 2, .5), ('miettes', 30000, .0014, .005, 1, .5)):
        x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); k = sample(sec, x/T+.5, y/T+.5) > g(-1.6, .6, n); x, y = x[k], y[k]; n = len(x)
        s = lo*(hi/lo)**(rng.random(n)**2.2); cailloux(nom, T, H, x, y, s, dc(n), g(.82, .95, n), rng, flat=(.45, .75), sink=.3, jitter=jit, lv=lv)
    n = 420; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); cailloux('pierres', T, H, x, y, .003*5**(rng.random(n)**2), np.array([.27, .245, .21])*g(.55, 1.25, (n, 1)), g(.5, .7, n), rng, sink=.4, lv=2, dirt=[.16, .11, .07])
    sticks('paille', T, 110, H, rng, (.03, .11), .0011, lambda r: np.array([.52, .42, .22])*r.uniform(.7, 1.1), .65)
    render_all('mud', -.045, .055, .035)

def make_sand():
    """sable d'arène, sec : ondulations molles, creux de pas à demi comblés, petites mottes humides émiettées, grain grossier, graviers.
    Pas de rides de vent : les sols du Dôme et de Pacific Fury les dessinent eux-mêmes (un seul vent pour toute l'arène)."""
    T = 2.; rng = np.random.default_rng(41); reset(T); g = lambda *a: rng.uniform(*a)
    h1 = fbm(512, 3.3, rng, lo=2.); h2 = fbm(1024, 1.3, rng); h3 = fbm(512, 2.5, rng, lo=5.); tone = fbm(256, 2.6, rng, lo=2.)
    N = 1024; gy, gx = np.meshgrid((np.arange(N)+.5)/N, (np.arange(N)+.5)/N, indexing='ij'); pas = np.zeros((N, N))
    for _ in range(70):      # creux ovales de 5 à 13 cm, bourrelet au bord, adoucis par le vent
        x, y, a = rng.random(), rng.random(), g(0, np.pi); rx = g(.016, .036); ry = rx*g(.45, .9); dp = g(.006, .016)
        du = (gx-x+.5) % 1-.5; dv = (gy-y+.5) % 1-.5; r = np.hypot((du*np.cos(a)+dv*np.sin(a))/rx, (-du*np.sin(a)+dv*np.cos(a))/ry)
        pas += -dp*np.exp(-r**2.6)+dp*.42*np.exp(-((r-1.35)/.33)**2)
    H = lambda u, v: sample(h1, u, v)*.0062 + sample(h3, u, v)*.0019 + sample(h2, u, v)*.00045 + sample(pas, u-.5/N, v-.5/N)
    def colf(u, v, z):
        n = sample(h2, u, v)[:, None]; t = sample(tone, u, v)[:, None]; hu = lame(z, -.012, .006)[:, None]
        return np.clip((np.array([.44, .345, .225])*(1-hu)+np.array([.62, .505, .35])*hu)*(1+.05*n+.035*t), 0, .8)
    ground(T, H, colf, lambda u, v, z: np.clip(.92+sample(h2, u, v)*.02, 0, 1), n=1280)
    n = 46000; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); k = rng.random((n, 1))
    cailloux('grains', T, H, x, y, g(.0008, .0019, n), np.where(k < .5, [.68, .58, .42], np.where(k < .8, [.70, .62, .49], [.34, .275, .20]))*g(.8, 1.12, (n, 1)), np.where(k[:, 0] < .5, .8, .6), rng, sink=.3, lv=0)
    n = 5200; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); m = sample(tone, x/T+.5, y/T+.5) > g(-.6, 1.6, n); x, y = x[m], y[m]; n = len(x)
    cailloux('mottes', T, H, x, y, .0016*6.5**(rng.random(n)**2.4), np.array([.50, .395, .26])*g(.82, 1.12, (n, 1)), np.full(n, .93), rng, flat=(.45, .75), sink=.3, jitter=.5, lv=1)
    n = 170; x, y = g(-T/2, T/2, n), g(-T/2, T/2, n); cailloux('graviers', T, H, x, y, .0025*4**(rng.random(n)**2), np.array([.44, .385, .32])*g(.5, 1.2, (n, 1)), np.full(n, .6), rng, sink=.4, lv=2, dirt=[.5, .4, .27])
    render_all('sand', -.032, .024, .022)

for w in which:
    t = time.time(); globals()['make_'+w](); print('DONE', w, round(time.time()-t, 1), flush=True)
