"""Blender volumes: 4x4 flame atlas (variants x life stages, emission luminance) and 4x4 smoke puff atlas (shade + density)."""
import bpy, math, os, sys
OUT='/home/claude/tex/raw/fx'; os.makedirs(OUT,exist_ok=True)
RES=int(os.environ.get('RES','128')); SPP=int(os.environ.get('SPP','24'))

def scene(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=False
    sc.cycles.volume_step_rate=.6;sc.cycles.volume_max_steps=256;sc.cycles.max_bounces=2
    sc.render.resolution_x=sc.render.resolution_y=RES;sc.render.film_transparent=(kind=='smoke')
    cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=2.1;cam=bpy.data.objects.new('c',cd);cam.location=(0,-6,0);cam.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(cam);sc.camera=cam
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(.55,.58,.62,1) if kind=='smoke' else (0,0,0,1);bg.inputs['Strength'].default_value=.45 if kind=='smoke' else 0
    if kind=='smoke':
        ld=bpy.data.lights.new('s','SUN');ld.energy=4.5;o=bpy.data.objects.new('s',ld);o.rotation_euler=(math.radians(35),math.radians(-30),0);sc.collection.objects.link(o)
    bpy.ops.mesh.primitive_cube_add(size=2);dom=bpy.context.object
    m=bpy.data.materials.new('v');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=lambda k:t.nodes.new(k);L=t.links.new
    out=N('ShaderNodeOutputMaterial');pv=N('ShaderNodeVolumePrincipled');L(pv.outputs[0],out.inputs['Volume'])
    tc=N('ShaderNodeTexCoord');sep=N('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sep.inputs[0])
    P={}
    def val(name,v):
        n=N('ShaderNodeValue');n.outputs[0].default_value=v;P[name]=n;return n.outputs[0]
    def op(o,a,b=None):
        n=N('ShaderNodeMath');n.operation=o
        for i,x in enumerate([a,b]):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L(x,n.inputs[i])
        return n.outputs[0]
    zn=op('MULTIPLY',op('ADD',sep.outputs['Z'],1.0),.5)
    width=op('MULTIPLY',val('w0',.5),op('SUBTRACT',1.0,op('MULTIPLY',val('taper',.5),zn)))
    rx=op('DIVIDE',sep.outputs['X'],width);ry=op('DIVIDE',sep.outputs['Y'],width);rz=op('DIVIDE',op('SUBTRACT',sep.outputs['Z'],val('zc',0)),val('hz',.7))
    cb=N('ShaderNodeCombineXYZ');L(rx,cb.inputs[0]);L(ry,cb.inputs[1]);L(rz,cb.inputs[2])
    ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(cb.outputs[0],ln.inputs[0])
    fall=N('ShaderNodeMapRange');fall.interpolation_type='SMOOTHSTEP';fall.inputs['From Min'].default_value=1.0;fall.inputs['From Max'].default_value=.35;L(ln.outputs['Value'],fall.inputs['Value'])
    mp=N('ShaderNodeMapping');L(tc.outputs['Object'],mp.inputs['Vector']);P['map']=mp
    no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Detail'].default_value=7;no.inputs['Roughness'].default_value=.6;no.inputs['Distortion'].default_value=.35;P['noise']=no;L(mp.outputs[0],no.inputs['Vector'])
    th=N('ShaderNodeMapRange');th.inputs['To Min'].default_value=0;th.inputs['To Max'].default_value=1;P['th']=th;L(no.outputs['Fac'],th.inputs['Value'])
    d=op('MULTIPLY',th.outputs[0],fall.outputs[0])
    if kind=='fire':
        pv.inputs['Color'].default_value=(0,0,0,1);pv.inputs['Absorption Color'].default_value=(0,0,0,1)
        L(op('MULTIPLY',d,2.0),pv.inputs['Density']);e=op('MULTIPLY',op('POWER',d,1.7),val('ek',9.0));L(e,pv.inputs['Emission Strength']);pv.inputs['Emission Color'].default_value=(1,1,1,1)
    else:
        pv.inputs['Color'].default_value=(.78,.78,.8,1);L(op('MULTIPLY',d,14.0),pv.inputs['Density'])
    dom.data.materials.append(m)
    return sc,P

def render(sc,P,path,w0,taper,zc,hz,thr,scale,seed,ek=9.0):
    if 'ek' in P:P['ek'].outputs[0].default_value=ek
    P['w0'].outputs[0].default_value=w0;P['taper'].outputs[0].default_value=taper;P['zc'].outputs[0].default_value=zc;P['hz'].outputs[0].default_value=hz
    P['noise'].inputs['Scale'].default_value=scale;P['noise'].inputs['W'].default_value=seed
    P['map'].inputs['Location'].default_value=(seed*.37,seed*.71,-seed*.5)
    P['th'].inputs['From Min'].default_value=thr;P['th'].inputs['From Max'].default_value=thr+.22
    sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA' if sc.render.film_transparent else 'RGB'
    sc.render.filepath=path;bpy.ops.render.render(write_still=True)

STAGES=[(.5,.45,-.3,.62,.47,2.6),(.46,.7,-.08,.9,.47,2.9),(.42,.78,.12,.85,.48,3.3),(.34,.6,.3,.7,.5,3.8)]
EKS=[3.2,6.5,11,16]
which=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['fire','smoke']
if 'fire' in which:
    sc,P=scene('fire')
    for v in range(4):
        for s_,st in enumerate(STAGES):render(sc,P,f'{OUT}/fire_{v}_{s_}.png',*st,seed=1.7+v*2.3+s_*.31,ek=EKS[s_])
if 'smoke' in which:
    sc,P=scene('smoke')
    for i in range(16):render(sc,P,f'{OUT}/smoke_{i}.png',.72+.08*(i%3),.12,0,.72+.06*(i%2),.38+.02*(i%4),1.9+.25*(i%3),seed=3.1+i*1.9)
print('FX DONE')
