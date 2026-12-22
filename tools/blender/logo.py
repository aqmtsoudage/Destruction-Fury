"""Logo « Destruction Fury » : lettres en tôle peinte, un choc dans le R de FURY.

FURY est dessiné ici (contours GL), DESTRUCTION part d'Anton (assets/fonts). Rendu Cycles à fond transparent,
puis liseré noir et ombre pour rester lisible sur tout fond.

Usage : python tools/blender/logo.py -- rendu [largeur]   (bpy, numpy, scipy) -> $DF_OUT/logo.png
        python tools/blender/logo.py -- image             (numpy, scipy, Pillow) ->
            docs/icons/logo.webp, assets/branding/logo.webp   logo seul
            docs/icons/art17.webp, assets/branding/art17.webp voiture nº 17 de docs/icons/cover.webp, sans plaque
            assets/branding/splash.png                        démarrage de Godot
TH : nombre de fils du rendu.
"""
import math, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.environ.get('DF_OUT', '.')
FONT = os.path.join(ROOT, 'assets/fonts/Anton-Regular.ttf')
A = sys.argv[sys.argv.index('--') + 1:]


def text(s,sp=1.0):
    c=bpy.data.curves.new('t','FONT');c.body=s;c.font=bpy.data.fonts.load(FONT,check_existing=True);c.extrude=.16;c.bevel_depth=.022;c.bevel_resolution=2;c.offset=-.018;c.space_character=sp;c.resolution_u=16
    o=bpy.data.objects.new('t',c);sc.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));bpy.data.objects.remove(o)
    v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);return me,v.reshape(-1,3)
GL={ # lettres de FURY, hauteur 1 ; contours extérieurs puis trous
'F':(.80,[[(0,0),(.31,0),(.31,.34),(.66,.34),(.72,.40),(.72,.60),(.31,.60),(.31,.745),(.80,.745),(.80,.93),(.73,1),(.07,1),(0,.93)]]),
'U':(.86,[[(.12,0),(.74,0),(.86,.12),(.86,1),(.55,1),(.55,.27),(.53,.25),(.33,.25),(.31,.27),(.31,1),(0,1),(0,.12)]]),
'R':(.88,[[(0,0),(.31,0),(.31,.33),(.40,.33),(.55,0),(.88,0),(.71,.365),(.84,.46),(.84,.89),(.73,1),(0,1)],[(.31,.555),(.31,.765),(.51,.765),(.54,.735),(.54,.585),(.51,.555)]]),
'Y':(.92,[[(.305,0),(.615,0),(.615,.36),(.92,1),(.60,1),(.46,.66),(.32,1),(0,1),(.305,.36)]])}
def fury(gap=.075):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=.16;c.bevel_depth=.018;c.bevel_resolution=2;c.offset=-.018;x=0
    for ch in 'FURY':
        w,ps=GL[ch]
        for p in ps:
            sp=c.splines.new('POLY');sp.points.add(len(p)-1);sp.use_cyclic_u=True
            for q,(a,b) in zip(sp.points,p):q.co=(a+x,b,0,1)
        x+=w+gap-(.05 if ch=='R' else 0)
    o=bpy.data.objects.new('t',c);sc.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));bpy.data.objects.remove(o)
    v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);return me,v.reshape(-1,3)
def fit(v,x0,x1,z0,z1,d):
    lo,hi=v.min(0),v.max(0);u=(v-lo)/(hi-lo);return np.stack([x0+u[:,0]*(x1-x0),(.5-u[:,2])*d,z0+u[:,1]*(z1-z0)],1)      # x, profondeur (avant = -y), hauteur
def dense(me,v,vox,name):
    me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.update();o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
    m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=vox;m.use_smooth_shade=True
    dg=bpy.context.evaluated_depsgraph_get();me2=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=me2;return o
def get(o):
    n=len(o.data.vertices);v=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',v);return v.reshape(-1,3).astype(np.float64)
def put(o,v):
    o.data.vertices.foreach_set('co',v.astype(np.float32).ravel());o.data.update()
def vor(p,n,lo,hi,seed,k=2):
    r=np.random.default_rng(seed);q=r.uniform(lo,hi,(n,p.shape[1]));d,i=cKDTree(q).query(p,k=k);return d,i,r.uniform(-1,1,n)
def crumple(v,amp,seed,cells=60):
    """tôle froissée : facettes inclinées raccordées par des plis vifs"""
    lo=v.min(0)-.2;hi=v.max(0)+.2;out=np.zeros(len(v))
    for n,a,s in((cells,1.,0),(cells*5,.38,1)):
        r=np.random.default_rng(seed+s);q=np.c_[r.uniform(lo[0],hi[0],n),r.uniform(lo[2],hi[2],n)];g=r.normal(0,1,(n,2));h=r.uniform(-1,1,n)
        cell=math.sqrt((hi[0]-lo[0])*(hi[2]-lo[2])/n);P=v[:,[0,2]];d,i=cKDTree(q).query(P,k=4)
        f=np.stack([h[i[:,j]]*.5+((P-q[i[:,j]])*g[i[:,j]]).sum(1)/cell*.8+d[:,j]/cell*1.1 for j in range(4)],1).min(1)     # enveloppe de plans : arêtes vives
        out+=a*(f-f.mean())*cell
    return out*amp
def shape(o,amp,seed,slant,cells=60,edge=.03,hit=None,rad=1.2,deep=.35,base=.22):
    v=get(o);c=crumple(v,amp,seed,cells);front=np.clip(.5-v[:,1]/.36,0,1);k=np.full(len(v),base)
    if hit:
        dx=v[:,0]-hit[0];dz=v[:,2]-hit[1];a=np.arctan2(dz,dx);r=np.random.default_rng(seed+40);ph=r.uniform(0,6.28,5)
        R=rad*(1+.16*sum(np.sin(a*n+p)/(n**.5) for n,p in zip((2,3,5,7,11),ph)));d=np.hypot(dx,dz)/R;w=np.exp(-d**2*1.6);k=k+w*1.1
        n=11;rayon=np.abs(((a*n/(2*np.pi)+.25*np.sin(d*5+ph[0]))%1)-.5)*2          # plis en étoile autour du choc
        c=c*k+w*deep*(1-.55*d)*(front*.75+.25)+w*np.clip(d,0,1)*.16*(rayon-.5)*front
        v[:,0]-=dx*w*.10;v[:,2]-=dz*w*.13-.03*w*np.sin(dx*6+1)
        v[:,1]+=c
    else:v[:,1]+=c*k
    for ax,s in((0,3),(2,4)):
        r=np.random.default_rng(seed+s);ph=r.uniform(0,6.28,8);fr=r.uniform(1.2,7,(8,2));v[:,ax]+=edge/2*sum(np.sin(v[:,0]*f[0]+v[:,2]*f[1]+p)/(1+.25*q) for q,(f,p) in enumerate(zip(fr,ph)))/1.6
    v[:,0]+=slant*v[:,2];put(o,v)
def mat(name,paint,wear=.5,rough=.38,metal=.15):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=N['Principled BSDF']
    def nd(t,**k):
        n=N.new(t)
        for a,x in k.items():setattr(n,a,x)
        return n
    tc=nd('ShaderNodeTexCoord');geo=nd('ShaderNodeNewGeometry')
    def noise(sc_,det,rg=.6):
        n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc_;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rg;L.new(tc.outputs['Object'],n.inputs['Vector']);return n.outputs[0]
    def math_(op,a,b_):
        n=nd('ShaderNodeMath',operation=op)
        for k,x in enumerate((a,b_)):
            if isinstance(x,(int,float)):n.inputs[k].default_value=x
            else:L.new(x,n.inputs[k])
        return n.outputs[0]
    def ramp(f,stops):
        n=nd('ShaderNodeValToRGB');e=n.color_ramp.elements
        while len(e)<len(stops):e.new(.5)
        for q,(p,c) in zip(e,stops):q.position=p;q.color=(*c,1) if len(c)==3 else c
        L.new(f,n.inputs[0]);return n.outputs[0]
    pt=ramp(geo.outputs['Pointiness'],[(.50,(0,0,0)),(.56,(1,1,1))]);big=noise(2.6,9,.68);fine=noise(22,8,.7)
    chip=math_('ADD',math_('MULTIPLY',pt,.42),math_('ADD',math_('MULTIPLY',big,.75),math_('MULTIPLY',fine,.35)))
    t=.86-.2*wear
    chipm=ramp(chip,[(t,(0,0,0)),(t+.018,(1,1,1))]);rim=ramp(chip,[(t-.035,(0,0,0)),(t-.01,(1,1,1))])
    dirt=ramp(noise(1.7,10,.7),[(.42,(0,0,0)),(.72,(1,1,1))])
    def mix(f,a,b_,mode='MIX'):
        n=nd('ShaderNodeMix',data_type='RGBA',blend_type=mode)
        if isinstance(f,float):n.inputs[0].default_value=f
        else:L.new(f,n.inputs[0])
        for k,x in((6,a),(7,b_)):
            if isinstance(x,tuple):n.inputs[k].default_value=(*x,1)
            else:L.new(x,n.inputs[k])
        return n.outputs[2]
    steel=ramp(noise(9,8),[(.35,(.05,.022,.012)),(.55,(.16,.06,.025)),(.68,(.34,.31,.29))])
    col=mix(math_('MULTIPLY',dirt,.45),paint,tuple(x*.38 for x in paint));col=mix(rim,col,tuple(x*.25 for x in paint));col=mix(chipm,col,steel)
    L.new(col,b.inputs['Base Color']);L.new(ramp(chipm,[(0,(metal,)*3),(1,(.75,)*3)]),b.inputs['Metallic'])
    L.new(ramp(noise(6,6),[(.3,(rough-.1,)*3),(.7,(rough+.2,)*3)]),b.inputs['Roughness'])
    bp=nd('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.012;L.new(math_('SUBTRACT',math_('MULTIPLY',fine,.35),chipm),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value=.25;b.inputs['Coat Roughness'].default_value=.2
    return m


def add(o,m):
    o.data.materials.clear();o.data.materials.append(m);o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));return o


ORANGE=(1.,.155,.002);CREME=(.93,.82,.60)


def rendu(W):
    global bpy,sc,cKDTree,Vector
    import bpy
    from mathutils import Vector
    from scipy.spatial import cKDTree
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;H=round(W*.62)
    me,v=text('DESTRUCTION',1.10);o=dense(me,fit(v,-2.72,2.86,1.02,1.80,.34),.0115,'d');shape(o,.16,5,.17,90,.012);add(o,mat('c',CREME,.30,.45,0.))
    me,v=fury();o=dense(me,fit(v,-2.86,2.86,-1.12,.86,.56),.0135,'f');shape(o,.22,11,.17,55,.018,(1.18,-.05),1.15,.42);add(o,mat('o',ORANGE,.42,.32,0.))
    def area(loc,size,e,col,tgt=(0,0,.2)):
        l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=size;l.color=col;o=bpy.data.objects.new('a',l);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
    area((-4,-5,5),1.6,620,(1,.86,.70));area((5,-3,3.5),.8,420,(1,.62,.32));area((0,-7,-2),4,90,(1,.8,.62));area((0,3,5),3,500,(1,.55,.25))
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.35,.25,.18,1);bg.inputs[1].default_value=.35
    cd=bpy.data.cameras.new('c');cam=bpy.data.objects.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam;cd.lens=70
    C=Vector((-.6,-14.2,-1.6));T=Vector((.06,0,.23));cam.location=C;cam.rotation_euler=(T-C).to_track_quat('-Z','Y').to_euler()
    sc.render.engine='CYCLES';sc.cycles.samples=96;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.render.film_transparent=True;sc.render.threads_mode='FIXED';sc.render.threads=int(os.environ.get('TH','4'))
    sc.render.resolution_x=W;sc.render.resolution_y=H;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=-.25
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath=os.path.join(OUT,'logo.png');bpy.ops.render.render(write_still=True)


def image():
    from PIL import Image, ImageEnhance, ImageFilter
    from scipy.ndimage import gaussian_filter
    # logo : rognage, liseré noir, ombre
    im = Image.open(os.path.join(OUT, 'logo.png')).convert('RGBA'); a = im.getchannel('A')
    im = ImageEnhance.Color(im).enhance(1.12); im.putalpha(a); im = im.crop(a.point(lambda v: 255 * (v > 12)).getbbox())
    p = 24; w = 1000 - 2 * p; im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    c = Image.new('RGBA', (1000, im.height + 2 * p)); c.paste(im, (p, p)); a = c.getchannel('A')
    o = a.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(1.6))
    s = a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(11)).point(lambda v: int(v * .7))
    b = Image.new('RGBA', c.size, (8, 6, 5, 255)); b.putalpha(Image.fromarray(np.maximum(np.asarray(o), np.asarray(s)))); b.alpha_composite(c)
    # voiture nº 17 : la plaque peinte dans l'image est remplacée par le ciel (équation de Laplace), avec son grain
    a = np.asarray(Image.open(os.path.join(ROOT, 'docs/icons/cover.webp')).convert('RGB')).astype(float); n = a.shape[0]; k = n / 500
    x0, x1, y0, y1 = [int(v * k) for v in (70, 430, 14, 137)]
    flou = lambda r: np.stack([gaussian_filter(a[..., q], r) for q in range(3)], -1)
    f = n // 128; g = flou(2)[f // 2::f, f // 2::f].copy(); m = np.zeros(g.shape[:2], bool); m[max(0, y0 // f - 1):y1 // f + 2, x0 // f - 1:x1 // f + 2] = True
    g[m] = g[~m][:200].mean(0)
    for _ in range(6000):
        q = np.pad(g, ((1, 1), (1, 1), (0, 0)), 'edge'); g[m] = ((q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4)[m]
    ciel = np.stack([np.asarray(Image.fromarray(g[..., q].astype(np.float32)).resize((n, n), Image.BICUBIC)) for q in range(3)], -1)
    M = np.zeros((n, n)); M[y0:y1, x0:x1] = 1; M = np.clip(gaussian_filter(M, 3 * k) * 2.2 - .1, 0, 1); M[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = 1
    grain = (a - flou(4))[:, :int(60 * k)]; grain = np.clip(np.tile(grain, (1, n // grain.shape[1] + 1, 1))[:n, :n], -4, 4)
    art = Image.fromarray(np.clip(a * (1 - M[..., None]) + (ciel + grain) * M[..., None], 0, 255).astype(np.uint8))
    for d in ('docs/icons', 'assets/branding'):
        b.save(os.path.join(ROOT, d, 'logo.webp'), quality=88, method=6); art.save(os.path.join(ROOT, d, 'art17.webp'), quality=86, method=6)
    sp = os.path.join(ROOT, 'assets/branding/splash.png'); z = Image.open(sp).size
    e = art.convert('RGBA'); l = b.resize((round(n * .62), round(n * .62 * b.height / b.width)), Image.LANCZOS); e.alpha_composite(l, ((n - l.width) // 2, round(n * .02)))
    e.convert('RGB').resize(z, Image.LANCZOS).quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(sp, optimize=True)
    print('logo', b.size, 'visuel', art.size, 'démarrage', z)


if __name__ == '__main__':
    if A[0] == 'rendu': rendu(int(A[1]) if len(A) > 1 else 1300)
    else: image()
