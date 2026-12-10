"""Blender: tileable cast-concrete (albedo / normal / roughness-height-AO) and a 4x4 looping rain-ripple normal atlas."""
import sys, os
src = open('/home/claude/work/blend_tex.py').read().split('\nfor w in which:')[0]
exec(src)
import numpy as np, time, bpy

def conv_periodic(img, sigma):
    N = img.shape[0]; k = np.fft.fftfreq(N)
    G = np.exp(-2*(np.pi*sigma)**2*(k[:, None]**2 + k[None, :]**2))
    return np.real(np.fft.ifft2(np.fft.fft2(img)*G))

def make_concrete():
    T = 1.0; rng = np.random.default_rng(53); reset(T)
    h1 = fbm(256, 3.6, rng); h2 = fbm(512, 1.9, rng); st = fbm(128, 3.2, rng); st2 = fbm(256, 2.6, rng)
    N = 1024; pits = np.zeros((N, N))
    for cnt, sig, dep in ((1400, .9, .0016), (420, 1.8, .0026), (90, 3.2, .0034)):
        imp = np.zeros((N, N)); ix = rng.integers(0, N, cnt); iy = rng.integers(0, N, cnt)
        np.add.at(imp, (iy, ix), rng.uniform(.6, 1.2, cnt))
        c = conv_periodic(imp, sig); pits -= c/c.max()*dep
    H = lambda u, v: sample(h1, u, v)*.0011 + sample(h2, u, v)*.00018 + sample(pits, u, v)
    def colf(u, v, z):
        g = sample(h2, u, v); s = np.clip(sample(st, u, v)*.5+.1, 0, 1); s2 = np.clip(sample(st2, u, v)*.6-.3, 0, 1)
        base = np.stack([.47+.025*g, .465+.025*g, .45+.022*g], 1)
        base *= (1-.22*s)[:, None]; base = base*(1-.12*s2)[:, None] + np.array([.05, .035, .015])*s2[:, None]
        pit = np.clip(-sample(pits, u, v)/.0022, 0, 1)
        base *= (1-.45*pit)[:, None]
        return np.clip(base, 0, 1)
    ground(T, H, colf, lambda u, v, z: np.clip(.86-.1*np.clip(-sample(pits, u, v)/.002, 0, 1), 0, 1), n=480)
    def ac(r):
        k = r.random()
        if k < .6: g = r.uniform(.34, .5); return np.array([g, g*.98, g*.94])
        if k < .85: g = r.uniform(.5, .62); return np.array([g, g*.96, g*.9])
        return np.array([.36, .3, .25])*r.uniform(.8, 1.15)
    rocks('aggregate', T, 1100, lambda r: r.uniform(.0018, .0065), H, ac, lambda r: r.uniform(.5, .7), rng, flat=(.3, .5), sink=.78)
    render_all('concrete', -.0045, .003, .004)

def make_ripples():
    T = 1.0; rng = np.random.default_rng(61); FR = 16; ND = 46
    X = rng.random(ND); Y = rng.random(ND); T0 = rng.random(ND); A = rng.uniform(.6, 1.0, ND)
    c, lam, wid, tau = .22, .045, .03, .32
    def Hf(f):
        t = f/FR
        def H(u, v):
            h = np.zeros_like(u)
            for j in range(ND):
                a = (t - T0[j]) % 1.0
                dx = (u - X[j] + .5) % 1.0 - .5; dy = (v - Y[j] + .5) % 1.0 - .5; r = np.sqrt(dx*dx+dy*dy)
                front = c*a + .004; e = (r-front)/wid
                h += A[j]*np.exp(-a/tau)*np.sin(2*np.pi*(r-front)/lam)*np.exp(-e*e)*np.clip(r/.006, 0, 1)
            return h*.0022
        return H
    for f in range(FR):
        sc = reset(T); sc.render.resolution_x = sc.render.resolution_y = 128; sc.cycles.samples = 6
        ground(T, Hf(f), lambda u, v, z: np.full((len(u), 3), .5), lambda u, v, z: np.full(len(u), .1), n=256, margin=4)
        M = mats(-.003, .003, .002)
        for ob in sc.objects:
            if ob.type == 'MESH': ob.data.materials.clear(); ob.data.materials.append(M['nrm'])
        sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '16'
        sc.render.filepath = f'{OUT}/rip_{f:02d}.png'; bpy.ops.render.render(write_still=True); print('rip', f, flush=True)

for w in which:
    t = time.time(); globals()['make_'+w](); print('DONE', w, round(time.time()-t, 1), flush=True)
