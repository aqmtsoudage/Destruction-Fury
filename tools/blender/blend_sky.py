"""Blender: equirectangular sky panoramas (golden-hour day with a cloud deck, and a starry night) for the game's sky dome.
Mapping used by the game: u = .5 + atan2(X, Y)/2pi with Blender X = game x, Blender Y = -game z; image top = zenith."""
import bpy, math, sys, os
from mathutils import Vector
OUT='/home/claude/tex/raw'; os.makedirs(OUT,exist_ok=True)
RX=int(os.environ.get('RX','2048')); SPP=int(os.environ.get('SPP','48'))
which=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['day','night']
AZ=math.atan2(-53,36)  # game SUNOFF (-53,73,-36) -> Blender (X=-53, Y=36)

def base(el_deg):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP
    try: sc.cycles.use_denoising=True
    except Exception: pass
    sc.render.resolution_x=RX;sc.render.resolution_y=RX//2;sc.render.resolution_percentage=100
    cd=bpy.data.cameras.new('c');cd.type='PANO';cd.panorama_type='EQUIRECTANGULAR';cd.clip_end=1e6
    cam=bpy.data.objects.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam;cam.rotation_euler=(math.pi/2,0,0);cam.location=(0,0,2)
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree
    sky=nt.nodes.new('ShaderNodeTexSky');sky.sky_type='MULTIPLE_SCATTERING';sky.sun_elevation=math.radians(el_deg);sky.sun_rotation=AZ
    sky.sun_disc=True;sky.sun_size=math.radians(1.2);sky.altitude=200;sky.air_density=1.2;sky.ozone_density=1.4
    bg=nt.nodes['Background'];return sc,nt,sky,bg

def sun_lamp(el_deg,strength,col):
    el=math.radians(el_deg);S=Vector((math.sin(AZ)*math.cos(el),math.cos(AZ)*math.cos(el),math.sin(el)))
    ld=bpy.data.lights.new('sun','SUN');ld.energy=strength;ld.color=col;ld.angle=math.radians(1)
    o=bpy.data.objects.new('sun',ld);o.rotation_euler=(-S).to_track_quat('-Z','Y').to_euler();bpy.context.scene.collection.objects.link(o)

def cloud_deck(z,size,scale,cover,seed,dens=1.0,tint=(1,1,1,1)):
    bpy.ops.mesh.primitive_plane_add(size=size,location=(0,0,z));o=bpy.context.object
    m=bpy.data.materials.new('cl');m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    out=t.nodes.new('ShaderNodeOutputMaterial');mix=t.nodes.new('ShaderNodeMixShader');tr=t.nodes.new('ShaderNodeBsdfTransparent')
    dif=t.nodes.new('ShaderNodeBsdfDiffuse');dif.inputs['Color'].default_value=tint;tl=t.nodes.new('ShaderNodeBsdfTranslucent');tl.inputs['Color'].default_value=(1,.97,.94,1)
    ad=t.nodes.new('ShaderNodeMixShader');ad.inputs[0].default_value=.35
    tc=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,scale,scale);mp.inputs['Location'].default_value=(seed,seed*1.7,0)
    n1=t.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=1.0;n1.inputs['Detail'].default_value=12;n1.inputs['Roughness'].default_value=.62
    n2=t.nodes.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=.25;n2.inputs['Detail'].default_value=3
    mm=t.nodes.new('ShaderNodeMath');mm.operation='MULTIPLY_ADD';mm.inputs[1].default_value=.55
    cr=t.nodes.new('ShaderNodeMapRange');cr.inputs['From Min'].default_value=1.05-cover;cr.inputs['From Max'].default_value=1.25-cover*.6;cr.inputs['To Max'].default_value=dens
    t.links.new(tc.outputs['Object'],mp.inputs['Vector']);t.links.new(mp.outputs[0],n1.inputs['Vector']);t.links.new(mp.outputs[0],n2.inputs['Vector'])
    t.links.new(n1.outputs['Fac'],mm.inputs[0]);t.links.new(n2.outputs['Fac'],mm.inputs[2]);t.links.new(mm.outputs[0],cr.inputs['Value'])
    t.links.new(dif.outputs[0],ad.inputs[1]);t.links.new(tl.outputs[0],ad.inputs[2])
    t.links.new(cr.outputs[0],mix.inputs[0]);t.links.new(tr.outputs[0],mix.inputs[1]);t.links.new(ad.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs[0])
    o.data.materials.append(m);o.visible_shadow=False

def save(sc,name,exposure,look='None'):
    sc.view_settings.view_transform='AgX'
    try: sc.view_settings.look=look
    except Exception as e: print('look',e)
    sc.view_settings.exposure=exposure
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='8';sc.render.filepath=f'{OUT}/sky_{name}.png'
    bpy.ops.render.render(write_still=True)

if 'day' in which:
    sc,nt,sky,bg=base(4.2)
    el=math.radians(4.2);S=(math.sin(AZ)*math.cos(el),math.cos(AZ)*math.cos(el),math.sin(el))
    N=lambda t:nt.nodes.new(t);L=nt.links.new
    tc=N('ShaderNodeTexCoord');sep=N('ShaderNodeSeparateXYZ');L(tc.outputs['Generated'],sep.inputs[0])
    zc=N('ShaderNodeMath');zc.operation='MAXIMUM';zc.inputs[1].default_value=.02;L(sep.outputs['Z'],zc.inputs[0])
    za=N('ShaderNodeMath');za.operation='ADD';za.inputs[1].default_value=.07;L(zc.outputs[0],za.inputs[0])
    du=N('ShaderNodeMath');du.operation='DIVIDE';L(sep.outputs['X'],du.inputs[0]);L(za.outputs[0],du.inputs[1])
    dv=N('ShaderNodeMath');dv.operation='DIVIDE';L(sep.outputs['Y'],dv.inputs[0]);L(za.outputs[0],dv.inputs[1])
    cb=N('ShaderNodeCombineXYZ');L(du.outputs[0],cb.inputs[0]);L(dv.outputs[0],cb.inputs[1])
    no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.35;no.inputs['Detail'].default_value=12;no.inputs['Roughness'].default_value=.6
    L(cb.outputs[0],no.inputs['Vector'])
    no2=N('ShaderNodeTexNoise');no2.inputs['Scale'].default_value=.35;no2.inputs['Detail'].default_value=2;L(cb.outputs[0],no2.inputs['Vector'])
    ad=N('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=.6;L(no.outputs['Fac'],ad.inputs[0]);L(no2.outputs['Fac'],ad.inputs[2])
    dn=N('ShaderNodeMapRange');dn.inputs['From Min'].default_value=.83;dn.inputs['From Max'].default_value=1.02;dn.interpolation_type='SMOOTHSTEP';L(ad.outputs[0],dn.inputs['Value'])
    hz=N('ShaderNodeMapRange');hz.inputs['From Min'].default_value=.01;hz.inputs['From Max'].default_value=.16;hz.interpolation_type='SMOOTHSTEP';L(sep.outputs['Z'],hz.inputs['Value'])
    dd=N('ShaderNodeMath');dd.operation='MULTIPLY';L(dn.outputs[0],dd.inputs[0]);L(hz.outputs[0],dd.inputs[1])
    dd2=N('ShaderNodeMath');dd2.operation='MULTIPLY';dd2.inputs[1].default_value=.92;L(dd.outputs[0],dd2.inputs[0])
    bw=N('ShaderNodeRGBToBW');L(sky.outputs[0],bw.inputs[0])
    dt=N('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';dt.inputs[1].default_value=S;L(tc.outputs['Generated'],dt.inputs[0])
    sf=N('ShaderNodeMapRange');sf.inputs['From Min'].default_value=.2;sf.inputs['From Max'].default_value=1.0;L(dt.outputs['Value'],sf.inputs['Value'])
    sp=N('ShaderNodeMath');sp.operation='POWER';sp.inputs[1].default_value=3;L(sf.outputs[0],sp.inputs[0])
    cmix=N('ShaderNodeMix');cmix.data_type='RGBA';cmix.inputs['A'].default_value=(1.0,.88,.86,1);cmix.inputs['B'].default_value=(2.6,1.25,.55,1);L(sp.outputs[0],cmix.inputs['Factor'])
    lum=N('ShaderNodeMath');lum.operation='MULTIPLY';lum.inputs[1].default_value=1.55;L(bw.outputs[0],lum.inputs[0])
    cc=N('ShaderNodeMix');cc.data_type='RGBA';cc.blend_type='MULTIPLY';cc.inputs['Factor'].default_value=1;L(cmix.outputs['Result'],cc.inputs['A'])
    lc=N('ShaderNodeCombineColor');L(lum.outputs[0],lc.inputs[0]);L(lum.outputs[0],lc.inputs[1]);L(lum.outputs[0],lc.inputs[2]);L(lc.outputs[0],cc.inputs['B'])
    fin=N('ShaderNodeMix');fin.data_type='RGBA';L(dd2.outputs[0],fin.inputs['Factor']);L(sky.outputs[0],fin.inputs['A']);L(cc.outputs['Result'],fin.inputs['B'])
    L(fin.outputs['Result'],bg.inputs[0]);bg.inputs['Strength'].default_value=1
    save(sc,'day',float(os.environ.get('EXD','-1.6')),'AgX - Punchy')
if 'night' in which:
    sc,nt,sky,bg=base(-11);bg.inputs['Strength'].default_value=1
    # stars: dense voronoi points + a faint milky way band
    add=nt.nodes.new('ShaderNodeAddShader');tc=nt.nodes.new('ShaderNodeTexCoord')
    vo=nt.nodes.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=420;vo.feature='F1'
    th=nt.nodes.new('ShaderNodeMapRange');th.inputs['From Min'].default_value=.06;th.inputs['From Max'].default_value=0.0;th.interpolation_type='SMOOTHSTEP'
    br=nt.nodes.new('ShaderNodeTexNoise');br.inputs['Scale'].default_value=160;mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY'
    pw=nt.nodes.new('ShaderNodeMath');pw.operation='POWER';pw.inputs[1].default_value=6
    st=nt.nodes.new('ShaderNodeEmission');st.inputs['Color'].default_value=(.85,.9,1,1)
    sm=nt.nodes.new('ShaderNodeMath');sm.operation='MULTIPLY';sm.inputs[1].default_value=9
    nt.links.new(tc.outputs['Generated'],vo.inputs['Vector']);nt.links.new(vo.outputs['Distance'],th.inputs['Value']);nt.links.new(tc.outputs['Generated'],br.inputs['Vector'])
    nt.links.new(br.outputs['Fac'],pw.inputs[0]);nt.links.new(th.outputs[0],mul.inputs[0]);nt.links.new(pw.outputs[0],mul.inputs[1]);nt.links.new(mul.outputs[0],sm.inputs[0]);nt.links.new(sm.outputs[0],st.inputs['Strength'])
    mw=nt.nodes.new('ShaderNodeTexNoise');mw.inputs['Scale'].default_value=3;mw.inputs['Detail'].default_value=10
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');bd=nt.nodes.new('ShaderNodeMath');bd.operation='ABSOLUTE'
    dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(.45,-.3,.84)
    band=nt.nodes.new('ShaderNodeMapRange');band.inputs['From Min'].default_value=.16;band.inputs['From Max'].default_value=0.0;band.interpolation_type='SMOOTHSTEP'
    mb=nt.nodes.new('ShaderNodeMath');mb.operation='MULTIPLY';me=nt.nodes.new('ShaderNodeEmission');me.inputs['Color'].default_value=(.55,.6,.8,1)
    mb2=nt.nodes.new('ShaderNodeMath');mb2.operation='MULTIPLY';mb2.inputs[1].default_value=.012
    nt.links.new(tc.outputs['Generated'],dot.inputs[0]);nt.links.new(dot.outputs['Value'],bd.inputs[0]);nt.links.new(bd.outputs[0],band.inputs['Value'])
    nt.links.new(tc.outputs['Generated'],mw.inputs['Vector']);nt.links.new(band.outputs[0],mb.inputs[0]);nt.links.new(mw.outputs['Fac'],mb.inputs[1]);nt.links.new(mb.outputs[0],mb2.inputs[0]);nt.links.new(mb2.outputs[0],me.inputs['Strength'])
    add2=nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(sky.outputs[0],bg.inputs[0]);nt.links.new(bg.outputs[0],add.inputs[0]);nt.links.new(st.outputs[0],add.inputs[1]);nt.links.new(add.outputs[0],add2.inputs[0]);nt.links.new(me.outputs[0],add2.inputs[1])
    nt.links.new(add2.outputs[0],nt.nodes['World Output'].inputs['Surface'])
    save(sc,'night',float(os.environ.get('EXN','1.6')),'AgX - Base Contrast')
print('SKY DONE')
