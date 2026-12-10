"""Blender: (1) tyre texture strip (mud-terrain tread lugs + sidewall with raised lettering) -> albedo/normal/AO,
(2) tileable car wear atlas: R fine scratches (curve strokes), G pitted rust (periodic 4D noise + voronoi), B grime streaks."""
import bpy, math, os, sys, random
import numpy as np
OUT=os.environ.get('OUT','/home/claude/tex/raw/car'); os.makedirs(OUT,exist_ok=True)
which=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['tire','wear']
ONLY_SCR='scr' in which
which=[w for w in which if w!='scr']

def reset(rx,ry,ortho,spp=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=spp;sc.cycles.use_denoising=False;sc.cycles.max_bounces=1
    sc.render.resolution_x=rx;sc.render.resolution_y=ry;sc.render.resolution_percentage=100
    w=bpy.data.worlds.new('w');w.color=(0,0,0);sc.world=w
    cd=bpy.data.cameras.new('cam');cd.type='ORTHO';cd.ortho_scale=ortho;cd.clip_start=.001;cd.clip_end=10
    cam=bpy.data.objects.new('cam',cd);cam.location=(0,0,2);sc.collection.objects.link(cam);sc.camera=cam
    return sc

def pass_mats(zmin,zmax,aod):
    M={}
    for kind in ('alb','nrm','dat'):
        m=bpy.data.materials.new(kind);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links.new;N=nt.nodes.new
        o=N('ShaderNodeOutputMaterial');em=N('ShaderNodeEmission');L(em.outputs[0],o.inputs['Surface'])
        if kind=='alb':
            oi=N('ShaderNodeObjectInfo');L(oi.outputs['Color'],em.inputs['Color'])
        elif kind=='nrm':
            g=N('ShaderNodeNewGeometry');vm=N('ShaderNodeVectorMath');vm.operation='MULTIPLY_ADD';vm.inputs[1].default_value=(.5,.5,.5);vm.inputs[2].default_value=(.5,.5,.5)
            L(g.outputs['Normal'],vm.inputs[0]);L(vm.outputs[0],em.inputs['Color'])
        else:
            g=N('ShaderNodeNewGeometry');sp=N('ShaderNodeSeparateXYZ');mr=N('ShaderNodeMapRange');mr.inputs['From Min'].default_value=zmin;mr.inputs['From Max'].default_value=zmax
            ao=N('ShaderNodeAmbientOcclusion');ao.samples=12;ao.inputs['Distance'].default_value=aod;cc=N('ShaderNodeCombineColor')
            L(g.outputs['Position'],sp.inputs[0]);L(sp.outputs['Z'],mr.inputs['Value']);L(mr.outputs[0],cc.inputs[0]);L(ao.outputs['AO'],cc.inputs[1]);L(cc.outputs[0],em.inputs['Color'])
        M[kind]=m
    return M

def render_passes(sc,name,zmin,zmax,aod):
    M=pass_mats(zmin,zmax,aod)
    for kind,view,depth in (('alb','Standard','8'),('nrm','Raw','16'),('dat','Raw','16')):
        for ob in sc.objects:
            if ob.type in ('MESH','FONT','CURVE'):
                ob.data.materials.clear();ob.data.materials.append(M[kind])
        sc.view_settings.view_transform=view;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth=depth
        sc.render.filepath=f'{OUT}/{name}_{kind}.png';bpy.ops.render.render(write_still=True);print(name,kind,flush=True)

def rbox(name,sx,sy,sz,loc,col,bev=.004,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=(sx,sy,sz);o.rotation_euler=(0,0,rot)
    bpy.ops.object.transform_apply(scale=True,rotation=False,location=False)
    if bev>0:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;b.limit_method='ANGLE'
    o.color=(*col,1);return o

def make_tire():
    W,H=2.56,.32;TRX=int(os.environ.get('TRX','2048'));sc=reset(TRX,TRX//8,W,spp=int(os.environ.get('SPP','24')))
    rub=(.045,.043,.041);
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,0));p=bpy.context.object;p.scale=(W*1.2,H*1.4,1);p.color=(*rub,1)
    y0=-H/2;vy=lambda v:y0+v*H   # texture v -> plane y
    rnd=random.Random(7);N=40;pitch=W/N
    def rep(fn):
        for i in range(N+1):
            x=-W/2+i*pitch
            fn(x,i)
    # tread (v .3 .. .7): two staggered rows of big mud lugs + centre blocks, shoulder lugs running onto the sidewall
    def lug(x,i):
        sw=1 if i%2 else -1
        rbox('lA',pitch*.78,H*.17,.02,(x,vy(.5+.095*sw),0.01),(.05,.048,.046),.006,rot=.22*sw)
        rbox('lC',pitch*.42,H*.1,.018,(x+pitch*.5,vy(.5-.03*sw),0.009),(.05,.048,.046),.005)
        rbox('sh',pitch*.62,H*.13,.016,(x+pitch*.25*sw,vy(.655 if sw>0 else .345),0.008),(.05,.048,.046),.005)
        rbox('sw',pitch*.4,H*.07,.008,(x+pitch*.25*sw,vy(.745 if sw>0 else .255),0.004),(.05,.048,.046),.003)
    rep(lug)
    # sidewall ribs near the rim
    for v in (.965,.035,.93):
        rbox('rib',W*1.2,H*.012,.004,(0,vy(v),0.002),(.05,.048,.046),.0015)
    # raised lettering on the outer sidewall (v .78 .. .9)
    for k,txt in enumerate(['DESTRUCTION FURY','MUD-TERRAIN  33x12.50 R15','DESTRUCTION FURY','LOAD RANGE C  ·  M+S']):
        cu=bpy.data.curves.new('t','FONT');cu.body=txt;cu.size=H*.085;cu.extrude=.0016;cu.align_x='CENTER';cu.align_y='CENTER'
        o=bpy.data.objects.new('t',cu);sc.collection.objects.link(o);o.location=(-W/2+W*(k+.5)/4,vy(.85),.0016);o.color=(.07,.068,.065,1)
    render_passes(sc,'tire',-.002,.02,.02)

def emission_plane(sc,size):
    bpy.ops.mesh.primitive_plane_add(size=size);p=bpy.context.object;m=bpy.data.materials.new('e');m.use_nodes=True;p.data.materials.append(m);return p,m

def periodic_coords(nt,scale):
    """Texture coordinate u,v in [0,1] mapped on a 4D torus -> perfectly tileable noise"""
    N=nt.nodes.new;L=nt.links.new
    tc=N('ShaderNodeTexCoord');sp=N('ShaderNodeSeparateXYZ');L(tc.outputs['UV'],sp.inputs[0])
    def f(op,a,b=None):
        n=N('ShaderNodeMath');n.operation=op
        for i,x in enumerate([a,b]):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L(x,n.inputs[i])
        return n.outputs[0]
    au=f('MULTIPLY',sp.outputs['X'],2*math.pi);av=f('MULTIPLY',sp.outputs['Y'],2*math.pi)
    cx=f('MULTIPLY',f('COSINE',au),scale[0]);sx=f('MULTIPLY',f('SINE',au),scale[0]);cy=f('MULTIPLY',f('COSINE',av),scale[1]);sy=f('MULTIPLY',f('SINE',av),scale[1])
    cb=N('ShaderNodeCombineXYZ');L(cx,cb.inputs[0]);L(sx,cb.inputs[1]);L(cy,cb.inputs[2]);return cb.outputs[0],sy,f

def make_wear():
    R=1024
    # --- G: pitted rust + B: grime streaks (procedural, periodic) ---
    for name,build in ((() if ONLY_SCR else (('rust',0),('grime',1)))):
        sc=reset(R,R,1.0,spp=8);p,m=emission_plane(sc,1.0);nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new
        o=N('ShaderNodeOutputMaterial');em=N('ShaderNodeEmission');L(em.outputs[0],o.inputs['Surface'])
        if build==0:
            v,w,f=periodic_coords(nt,(1.1,1.1))
            n1=N('ShaderNodeTexNoise');n1.noise_dimensions='4D';n1.inputs['Scale'].default_value=1.4;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.62;L(v,n1.inputs['Vector']);L(w,n1.inputs['W'])
            vo=N('ShaderNodeTexVoronoi');vo.voronoi_dimensions='4D';vo.feature='F1';vo.inputs['Scale'].default_value=9;L(v,vo.inputs['Vector']);L(w,vo.inputs['W'])
            pits=f('POWER',f('SUBTRACT',1.0,vo.outputs['Distance']),6.0)
            mr=N('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.42;mr.inputs['From Max'].default_value=.66;L(n1.outputs['Fac'],mr.inputs['Value'])
            val=f('MAXIMUM',mr.outputs[0],f('MULTIPLY',pits,f('MULTIPLY',mr.outputs[0],1.6)))
        else:
            v,w,f=periodic_coords(nt,(3.2,.35))   # stretched: thin vertical streaks
            n1=N('ShaderNodeTexNoise');n1.noise_dimensions='4D';n1.inputs['Scale'].default_value=2.2;n1.inputs['Detail'].default_value=6;n1.inputs['Roughness'].default_value=.55;L(v,n1.inputs['Vector']);L(w,n1.inputs['W'])
            v2,w2,_=periodic_coords(nt,(1.3,1.3))
            n2=N('ShaderNodeTexNoise');n2.noise_dimensions='4D';n2.inputs['Scale'].default_value=1.6;n2.inputs['Detail'].default_value=5;L(v2,n2.inputs['Vector']);L(w2,n2.inputs['W'])
            mr=N('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.4;mr.inputs['From Max'].default_value=.72;L(n1.outputs['Fac'],mr.inputs['Value'])
            val=f('MULTIPLY',mr.outputs[0],f('ADD',.35,n2.outputs['Fac']))
        L(val,em.inputs['Strength']);em.inputs['Color'].default_value=(1,1,1,1)
        sc.view_settings.view_transform='Raw';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='BW';sc.render.image_settings.color_depth='16'
        sc.render.filepath=f'{OUT}/wear_{name}.png';bpy.ops.render.render(write_still=True);print('wear',name,flush=True)
    # --- R: scratches = thin curve strokes in clusters, duplicated across the tile edges ---
    sc=reset(R,R,1.0,spp=12);rnd=random.Random(11)
    pl,pm=emission_plane(sc,1.2);pm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0,0,0,1) if 'Principled BSDF' in pm.node_tree.nodes else None
    pl.location.z=-.01
    if 'Principled BSDF' in pm.node_tree.nodes:
        nb=pm.node_tree.nodes['Principled BSDF'];nb.inputs['Base Color'].default_value=(0,0,0,1);nb.inputs['Roughness'].default_value=1;nb.inputs['Specular IOR Level'].default_value=0
    sc.world.use_nodes=False;sc.world.color=(0,0,0)
    mat=bpy.data.materials.new('s');mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');em=nt.nodes.new('ShaderNodeEmission');nt.links.new(em.outputs[0],o.inputs['Surface'])
    oi=nt.nodes.new('ShaderNodeObjectInfo');sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(oi.outputs['Color'],sep.inputs[0]);nt.links.new(sep.outputs[0],em.inputs['Strength'])
    cnt=0
    for cl in range(26):
        cx,cy=rnd.random(),rnd.random();ang=rnd.uniform(-.5,.5)+(0 if rnd.random()<.7 else math.pi/2);ln=rnd.uniform(.08,.35);n=rnd.randint(3,14)
        for k in range(n):
            a=ang+rnd.gauss(0,.05);L0=ln*rnd.uniform(.4,1.1);ox=cx+rnd.gauss(0,.03);oy=cy+rnd.gauss(0,.03);bend=rnd.gauss(0,.02);th=rnd.uniform(.0006,.0018);br=rnd.uniform(.45,1)
            pts=[(ox+math.cos(a)*L0*t-math.sin(a)*bend*math.sin(t*math.pi),oy+math.sin(a)*L0*t+math.cos(a)*bend*math.sin(t*math.pi)) for t in np.linspace(0,1,8)]
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    xs=[p[0]+dx for p in pts];ys=[p[1]+dy for p in pts]
                    if max(xs)<0 or min(xs)>1 or max(ys)<0 or min(ys)>1:continue
                    cu=bpy.data.curves.new('c','CURVE');cu.dimensions='3D';cu.bevel_depth=th;cu.bevel_resolution=1
                    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
                    for i,(x,y) in enumerate(zip(xs,ys)):sp.points[i].co=(x-.5,y-.5,0,1);sp.points[i].radius=math.sin(i/(len(pts)-1)*math.pi)*.8+.2
                    ob=bpy.data.objects.new('c',cu);sc.collection.objects.link(ob);ob.data.materials.append(mat);ob.color=(br,0,0,1);cnt+=1
    sc.view_settings.view_transform='Raw';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='BW';sc.render.image_settings.color_depth='16'
    sc.render.filepath=f'{OUT}/wear_scratch.png';bpy.ops.render.render(write_still=True);print('wear scratch',cnt,flush=True)

for w in which:
    globals()['make_'+w]();print('DONE',w,flush=True)
