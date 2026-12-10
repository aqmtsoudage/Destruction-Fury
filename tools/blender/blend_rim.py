"""Blender: steel wheel face (dished disc with 6 cooling holes, beaded rim lip, hub cap, 5 lug nuts) -> beauty + normal, front ortho."""
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=64;sc.cycles.use_denoising=False
sc.render.resolution_x=sc.render.resolution_y=256;sc.render.film_transparent=False
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');ramp=nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'],sep.inputs[0]);nt.links.new(sep.outputs['Z'],ramp.inputs[0]);ramp.color_ramp.elements[0].color=(.08,.07,.06,1);ramp.color_ramp.elements[1].color=(1.3,1.3,1.35,1);nt.links.new(ramp.outputs[0],bg.inputs['Color'])
sun=bpy.data.lights.new('s','SUN');sun.energy=3;so=bpy.data.objects.new('s',sun);so.rotation_euler=(math.radians(60),0,math.radians(30));sc.collection.objects.link(so)
cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=1.0;cam=bpy.data.objects.new('c',cd);cam.location=(0,-3,0);cam.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(cam);sc.camera=cam
def mat(col,metal,rough):
    m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
steel=mat((.6,.6,.58),.9,.35);dark=mat((.03,.03,.03),0,.8);chrome=mat((.9,.9,.92),1,.12);nut=mat((.7,.7,.68),1,.25)
R=.5
# barrel (dark inside) and back plate
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,.4,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(dark)
# disc: dished cylinder with 6 oval holes
bpy.ops.mesh.primitive_cylinder_add(radius=R*.86,depth=.04,location=(0,.08,0),rotation=(math.pi/2,0,0),vertices=96);disc=bpy.context.object;disc.data.materials.append(steel)
for k in range(6):
    a=k/6*2*math.pi;bpy.ops.mesh.primitive_cylinder_add(radius=.075,depth=.3,location=(math.cos(a)*R*.55,.08,math.sin(a)*R*.55),rotation=(math.pi/2,0,0),vertices=32);h=bpy.context.object;h.scale=(1.35,1,.85);h.rotation_euler=(math.pi/2,-a,0)
    bo=disc.modifiers.new('b','BOOLEAN');bo.operation='DIFFERENCE';bo.object=h;h.hide_render=True
bv=disc.modifiers.new('bv','BEVEL');bv.width=.006;bv.segments=2
# dish: raised ring between holes and centre
bpy.ops.mesh.primitive_torus_add(major_radius=R*.33,minor_radius=.035,location=(0,.05,0),rotation=(math.pi/2,0,0),major_segments=64);bpy.context.object.data.materials.append(steel)
bpy.ops.mesh.primitive_torus_add(major_radius=R*.78,minor_radius=.03,location=(0,.06,0),rotation=(math.pi/2,0,0),major_segments=96);bpy.context.object.data.materials.append(steel)
# rim lip
bpy.ops.mesh.primitive_torus_add(major_radius=R*.95,minor_radius=.045,location=(0,0,0),rotation=(math.pi/2,0,0),major_segments=128);bpy.context.object.data.materials.append(chrome)
# hub cap and lug nuts
bpy.ops.mesh.primitive_uv_sphere_add(radius=.12,location=(0,.08,0));o=bpy.context.object;o.scale=(1,.45,1);o.data.materials.append(chrome)
for k in range(5):
    a=k/5*2*math.pi+.3;bpy.ops.mesh.primitive_cylinder_add(radius=.028,depth=.06,location=(math.cos(a)*.17,.04,math.sin(a)*.17),rotation=(math.pi/2,0,0),vertices=6);bpy.context.object.data.materials.append(nut)
sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='PNG';sc.render.filepath='/home/claude/tex/raw/rim_beauty.png';bpy.ops.render.render(write_still=True)
# normal pass
m=bpy.data.materials.new('n');m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');em=t.nodes.new('ShaderNodeEmission');g=t.nodes.new('ShaderNodeNewGeometry');vm=t.nodes.new('ShaderNodeVectorMath');vm.operation='MULTIPLY_ADD';vm.inputs[1].default_value=(.5,.5,.5);vm.inputs[2].default_value=(.5,.5,.5)
t.links.new(g.outputs['Normal'],vm.inputs[0]);t.links.new(vm.outputs[0],em.inputs['Color']);t.links.new(em.outputs[0],o.inputs['Surface'])
for ob in sc.objects:
    if ob.type=='MESH':ob.data.materials.clear();ob.data.materials.append(m)
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0;sc.cycles.samples=8
sc.view_settings.view_transform='Raw';sc.render.image_settings.color_depth='16';sc.render.filepath='/home/claude/tex/raw/rim_nrm.png';bpy.ops.render.render(write_still=True);print('DONE')
