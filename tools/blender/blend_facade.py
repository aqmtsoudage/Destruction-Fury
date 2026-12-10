"""Blender: house and apartment-block facades (white plaster so instance tints still apply): recessed windows with frames,
sills, shutters / balconies, door -> beauty (AO lit), normal, and a night emission mask for lit windows."""
import bpy, math, random
def run(name,W,H,floors,cols,door,shut,res,seed):
    bpy.ops.wm.read_factory_settings(use_empty=True);rnd=random.Random(seed)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=48;sc.cycles.use_denoising=False
    sc.render.resolution_x=res[0];sc.render.resolution_y=res[1]
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0
    sun=bpy.data.lights.new('s','SUN');sun.energy=1.4;so=bpy.data.objects.new('s',sun);so.rotation_euler=(math.radians(-50),math.radians(20),0);sc.collection.objects.link(so)
    cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=max(W,H);cam=bpy.data.objects.new('c',cd);cam.location=(0,-5,0);cam.rotation_euler=(math.pi/2,0,0);sc.collection.objects.link(cam);sc.camera=cam
    sc.render.pixel_aspect_x=1;sc.render.pixel_aspect_y=1
    def M(col,rough=.8,metal=0,emit=0):
        m=bpy.data.materials.new('m');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;m['emit']=emit;return m
    wall=M((.85,.85,.85),.9);frame=M((.92,.92,.9),.5);glass=M((.05,.07,.09),.08,.0);sill=M((.7,.7,.68),.7);shutC=M((.35,.42,.3) if shut else (.5,.5,.5),.7);dark=M((.04,.04,.04),.9);doorM=M((.25,.15,.08),.6)
    def box(sx,sy,sz,x,y,z,m):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.scale=(sx,sy,sz);o.data.materials.append(m);return o
    box(W*1.05,.2,H*1.05,0,.1,0,wall)            # wall surface at y=0
    box(W*1.05,.12,.25,0,-.06,H/2-.12,sill)      # cornice
    fh=(H-.5)/floors;lit=[]
    for f in range(floors):
        for c in range(cols):
            x=-W/2+(c+.5)*W/cols;z=-H/2+.25+f*fh+fh*.55
            if door and f==0 and c==cols//2:
                box(1.0,.3,2.1,x,.03,-H/2+1.05,doorM);box(1.15,.08,.08,x,-.02,-H/2+2.12,frame);continue
            ww,wh=min(1.1,W/cols*.5),fh*.5
            box(ww,.3,wh,x,.06,z,glass)                       # recessed pane
            lit.append(bpy.context.object)
            for dx in(-1,1):box(.07,.1,wh+.07,x+dx*ww/2,-.01,z,frame)
            for dz in(-1,1):box(ww+.07,.1,.07,x,-.01,z+dz*wh/2,frame)
            box(.05,.06,wh,x,0,z,frame)                       # mullion
            box(ww+.25,.18,.07,x,-.06,z-wh/2-.06,sill)
            if shut:
                for dx in(-1,1):box(ww*.5,.06,wh+.05,x+dx*(ww*.75+.04),-.04,z,shutC)
            elif f>0 and rnd.random()<.5:
                box(ww+.5,.7,.06,x,-.35,z-wh/2-.08,sill);[box(.03,.03,.5,x+t,-.68,z-wh/2+.17,dark) for t in(-ww/2-.2,0,ww/2+.2)];box(ww+.5,.03,.03,x,-.68,z-wh/2+.42,dark)
    sc.view_settings.view_transform='Standard';sc.render.image_settings.file_format='PNG';sc.render.filepath=f'/home/claude/tex/raw/fac_{name}_beauty.png';bpy.ops.render.render(write_still=True)
    # emission mask: lit windows (35%), everything else black
    em=bpy.data.materials.new('e');em.use_nodes=True;t=em.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');e=t.nodes.new('ShaderNodeEmission');oi=t.nodes.new('ShaderNodeObjectInfo');t.links.new(oi.outputs['Color'],e.inputs['Color']);t.links.new(e.outputs[0],o.inputs['Surface'])
    for ob in sc.objects:
        if ob.type=='MESH':ob.data.materials.clear();ob.data.materials.append(em);ob.color=(0,0,0,1)
    for g in lit:
        if rnd.random()<.35:g.color=(1,.82,.52,1) if rnd.random()<.5 else (1,.94,.78,1)
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0;sun.energy=0;sc.cycles.samples=4
    sc.render.filepath=f'/home/claude/tex/raw/fac_{name}_emit.png';bpy.ops.render.render(write_still=True);print('DONE',name,flush=True)
run('house',8,5,2,3,True,True,(256,160),5)
run('block',12,26,8,4,False,False,(256,554),9)
