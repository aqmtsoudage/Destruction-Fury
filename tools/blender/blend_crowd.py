"""Blender: spectator sprite atlas, 4 standing poses (row 0) + 4 seated poses (row 1), each tile 64x128.
Pass 1: shading (white clay, soft key light), pass 2: masks (G shirt, B skin, R=0 trousers/hair) with alpha."""
import bpy, math
TW,TH=64,128
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=32;sc.cycles.use_denoising=False;sc.render.film_transparent=True
    sc.render.resolution_x=TW*4;sc.render.resolution_y=TH*2
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
    sun=bpy.data.lights.new('s','SUN');sun.energy=3.2;so=bpy.data.objects.new('s',sun);so.rotation_euler=(math.radians(55),math.radians(-25),math.radians(-20));sc.collection.objects.link(so)
    cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=4*.55;cam=bpy.data.objects.new('c',cd);cam.location=(0,-6,0);cam.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(cam);sc.camera=cam
    return sc
PARTS=[]
def part(kind,ob):ob['kind']=kind;PARTS.append(ob);return ob
def cyl(kind,p0,p1,r):
    import mathutils
    a=mathutils.Vector(p0);b=mathutils.Vector(p1);d=b-a;bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d.length,location=(a+b)/2,vertices=10)
    o=bpy.context.object;o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');bpy.ops.object.shade_smooth();return part(kind,o)
def sph(kind,p,r,sz=1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=p,segments=16,ring_count=10);o=bpy.context.object;o.scale=(1,sz,1.15 if kind=='skin' else 1);bpy.ops.object.shade_smooth();return part(kind,o)
def person(cx,cz,pose,seated):
    # tile centre x=cx, tile vertical span cz-.5..cz+.5 (1 m); feet at bottom
    base=cz-.5
    if seated:
        hip=base+.42;cyl('pants',(cx-.09,0,hip),(cx-.1,-.35,hip),.07);cyl('pants',(cx+.09,0,hip),(cx+.1,-.35,hip),.07)
        cyl('pants',(cx-.1,-.35,hip),(cx-.1,-.35,base+.02),.06);cyl('pants',(cx+.1,-.35,hip),(cx+.1,-.35,base+.02),.06)
    else:
        hip=base+.5;cyl('pants',(cx-.08,0,hip),(cx-.09,0,base+.02),.07);cyl('pants',(cx+.08,0,hip),(cx+.09,0,base+.02),.07)
    sh=hip+.36;cyl('shirt',(cx,0,hip),(cx,0,sh),.15).scale.x=1.0
    sph('skin',(cx,0,sh+.14),.1);sph('hair',(cx,.02,sh+.19),.095,.9)
    L=(cx-.17,0,sh-.02);R=(cx+.17,0,sh-.02)
    def arm(s,el,hand):cyl('shirt',s,el,.05);cyl('skin',el,hand,.04);sph('skin',hand,.045)
    if pose==0:arm(L,(cx-.25,0,sh+.2),(cx-.27,0,sh+.42));arm(R,(cx+.25,0,sh+.2),(cx+.27,0,sh+.42))       # both arms up
    elif pose==1:arm(L,(cx-.22,0,sh-.25),(cx-.2,-.05,sh-.45));arm(R,(cx+.3,0,sh+.12),(cx+.34,0,sh+.36))  # waving
    elif pose==2:arm(L,(cx-.2,-.08,sh-.24),(cx-.02,-.16,sh-.12));arm(R,(cx+.2,-.08,sh-.24),(cx+.02,-.16,sh-.12))  # clapping
    else:arm(L,(cx-.21,0,sh-.27),(cx-.21,-.04,sh-.5));arm(R,(cx+.21,0,sh-.27),(cx+.21,-.04,sh-.5))      # hands down
sc=scene()
S=.6
for row,seated in((0,False),(1,True)):
    for col in range(4):
        cx=-1.1+.275+col*.55;base=0.03 if row==0 else -1.07
        n0=len(PARTS);person(0,.5,col,seated)
        for o in PARTS[n0:]:
            o.location=(cx+o.location.x*S,o.location.y*S,base+o.location.z*S);o.scale=(o.scale.x*S,o.scale.y*S,o.scale.z*S)
# NB: camera ortho scale = width 2.2 m, height 1.1 m? -> set via aspect: res 256x256 -> vertical span 2.2 too
sc.render.resolution_y=TH*2;sc.render.resolution_x=TW*4
cam=sc.camera;cam.data.ortho_scale=2.2;cam.data.sensor_fit='HORIZONTAL'
# vertical: res 256x256 maps 2.2 m x 2.2 m; tiles are 0.55 x 1.1 -> rows centred at z=+.55 and -.55
for o in PARTS:
    pass
clay=bpy.data.materials.new('clay');clay.use_nodes=True;clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.8,.8,.8,1);clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8
for o in PARTS:o.data.materials.append(clay)
sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath='/home/claude/tex/raw/crowd_shade.png';bpy.ops.render.render(write_still=True)
em=bpy.data.materials.new('em');em.use_nodes=True;t=em.node_tree;t.nodes.clear();oo=t.nodes.new('ShaderNodeOutputMaterial');e=t.nodes.new('ShaderNodeEmission');oi=t.nodes.new('ShaderNodeObjectInfo');t.links.new(oi.outputs['Color'],e.inputs['Color']);t.links.new(e.outputs[0],oo.inputs['Surface'])
for o in PARTS:
    o.data.materials.clear();o.data.materials.append(em);k=o['kind'];o.color={'shirt':(0,1,0,1),'skin':(0,0,1,1),'pants':(0,0,0,1),'hair':(1,0,0,1)}[k]
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0;sc.cycles.samples=8;sc.view_settings.view_transform='Raw'
sc.render.filepath='/home/claude/tex/raw/crowd_mask.png';bpy.ops.render.render(write_still=True);print('DONE')
