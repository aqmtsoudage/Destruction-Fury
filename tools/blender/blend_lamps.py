"""Blender: head-lamp (chrome parabolic reflector, bulb, fluted lens) and tail-lamp (red lens with reflex cells over a chrome reflector) front renders."""
import bpy, math, bmesh
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=96;sc.cycles.use_denoising=False;sc.cycles.max_bounces=8;sc.cycles.transparent_max_bounces=8
    sc.render.resolution_x=sc.render.resolution_y=256;sc.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
    grad=nt.nodes.new('ShaderNodeTexGradient');tc=nt.nodes.new('ShaderNodeTexCoord');ramp=nt.nodes.new('ShaderNodeValToRGB')
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Generated'],sep.inputs[0]);mr=nt.nodes.new('ShaderNodeMapRange');nt.links.new(sep.outputs['Z'],mr.inputs['Value'])
    ramp.color_ramp.elements[0].color=(.05,.045,.04,1);ramp.color_ramp.elements[1].color=(1.6,1.6,1.7,1);nt.links.new(mr.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bg.inputs['Color'])
    cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=1.0;cam=bpy.data.objects.new('c',cd);cam.location=(0,-3,0);cam.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(cam);sc.camera=cam
    return sc
def mat(name,col,metal=0,rough=.4,emit=None,es=0,trans=0,ior=1.5):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    if trans:b.inputs['Transmission Weight'].default_value=trans;b.inputs['IOR'].default_value=ior
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
    return m
def reflector(r,depth,segs,m):
    """faceted paraboloid bowl opening towards -Y (camera)"""
    bm=bmesh.new();rings=10;verts=[]
    for i in range(rings+1):
        t=i/rings;rr=r*t;y=depth*t*t;row=[]
        for j in range(segs):
            a=j/segs*2*math.pi;row.append(bm.verts.new((rr*math.cos(a),-y+depth,rr*math.sin(a))))
        verts.append(row)
    for i in range(rings):
        for j in range(segs):
            a,b2,c,d=verts[i][j],verts[i][(j+1)%segs],verts[i+1][(j+1)%segs],verts[i+1][j];bm.faces.new((a,b2,c,d))
    me=bpy.data.meshes.new('r');bm.to_mesh(me);o=bpy.data.objects.new('r',me);bpy.context.scene.collection.objects.link(o);o.data.materials.append(m);return o
def head():
    sc=reset()
    reflector(.47,.42,28,mat('chrome',(.92,.92,.95),1,.08))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.06,location=(0,.24,0));bpy.context.object.data.materials.append(mat('bulb',(1,1,1),emit=(1,.93,.78),es=30))
    bpy.ops.mesh.primitive_cylinder_add(radius=.08,depth=.05,location=(0,.18,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(mat('cap',(.9,.9,.92),1,.2))
    # fluted lens: thin vertical glass ribs in front
    lm=mat('lens',(1,1,1),0,.05,trans=1,ior=1.45)
    for i in range(-9,10):
        bpy.ops.mesh.primitive_cylinder_add(radius=.03,depth=1.0,location=(i*.05,-.02,0),vertices=10);o=bpy.context.object;o.scale=(1,.35,1);o.data.materials.append(lm)
    bpy.ops.mesh.primitive_torus_add(major_radius=.485,minor_radius=.025,location=(0,-.03,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(mat('rim',(.85,.85,.88),1,.15))
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,.45,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(mat('back',(.02,.02,.02),0,.8))
    sc.render.filepath='/home/claude/tex/raw/lamp_head.png';bpy.ops.render.render(write_still=True)
def tail():
    sc=reset()
    reflector(.62,.3,24,mat('chrome',(.9,.9,.92),1,.18))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.07,location=(0,.18,0));bpy.context.object.data.materials.append(mat('bulb',(1,.3,.2),emit=(1,.25,.12),es=14))
    lm=mat('red',(.9,.06,.03),0,.12,trans=.85,ior=1.5)
    # reflex-reflector cells: grid of small pyramids on a red lens plate
    bpy.ops.mesh.primitive_plane_add(size=1.0,location=(0,-.04,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(lm)
    n=12
    for i in range(n):
        for j in range(n):
            x=-.5+(i+.5)/n;z=-.5+(j+.5)/n
            bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.06,depth=.03,location=(x,-.055,z),rotation=(math.pi/2,0,math.pi/4));bpy.context.object.data.materials.append(lm)
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,.4,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(mat('back',(.02,.01,.01),0,.8))
    sc.render.filepath='/home/claude/tex/raw/lamp_tail.png';bpy.ops.render.render(write_still=True)
head();tail();print('DONE')
