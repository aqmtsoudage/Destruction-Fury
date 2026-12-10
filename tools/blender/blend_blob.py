"""Blender: contact / ambient-occlusion shadow under a car (generic proportions), rendered top-down from the AO of the ground plane."""
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=96;sc.cycles.use_denoising=False
BW,BL=1.3,1.12   # blob plane = car width*1.3, length*1.12 ; car W=1, L=1 in these units (scaled later in game)
W,L=1.0,2.4      # use a typical car L/W ratio for the render, then stretch
sc.render.resolution_x=256;sc.render.resolution_y=int(256*L*BL/(W*BW))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(1,1,1,1);bg.inputs['Strength'].default_value=1
cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=L*BL;cam=bpy.data.objects.new('c',cd);cam.location=(0,0,3);sc.collection.objects.link(cam);sc.camera=cam
bpy.ops.mesh.primitive_plane_add(size=1);g=bpy.context.object;g.scale=(W*BW*1.2,L*BL*1.2,1)
m=bpy.data.materials.new('g');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');em=nt.nodes.new('ShaderNodeEmission');ao=nt.nodes.new('ShaderNodeAmbientOcclusion');ao.samples=64;ao.inputs['Distance'].default_value=.9
nt.links.new(ao.outputs['AO'],em.inputs['Color']);nt.links.new(em.outputs[0],o.inputs['Surface']);g.data.materials.append(m)
# body: ride height ~0.13 of width, rounded box; four wheels touching the ground
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,.16+.32));b=bpy.context.object;b.scale=(W*.98,L*.97,.64);bv=b.modifiers.new('b','BEVEL');bv.width=.08;bv.segments=4
for sx in(-1,1):
    for sz in(-1,1):
        bpy.ops.mesh.primitive_cylinder_add(radius=.2,depth=.2,location=(sx*W*.4,sz*L*.31,.2),rotation=(0,math.pi/2,0))
for ob in sc.objects:
    if ob.type=='MESH' and ob!=g: ob.visible_camera=False   # only the ground's AO is seen
sc.view_settings.view_transform='Raw';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='BW';sc.render.filepath='/home/claude/tex/raw/blob.png'
bpy.ops.render.render(write_still=True);print('DONE')
