"""Rendus q, s, rq du témoin ht sous éclairage nominal harmonisé.
DF_OUT=/tmp/temoin DF_TEX=$PWD/assets/textures blender -b -t 4 -P tools/regression/material_witness_blender.py
Lit les définitions du générateur sans lancer sa boucle finale. Ne publie aucun export.
"""
import sys, os, math
from pathlib import Path
src=Path.cwd()/'tools/blender/blend_cars.py'
ns={'__file__':str(src),'__name__':'__main__'}
code=src.read_text().split('\nfor vid in WHICH:\n')[0]
exec(compile(code,str(src),'exec'),ns)
bpy=ns['bpy'];Vector=ns['Vector'];S=ns['SPEC']('ht');sc,cam,tgt,dist=ns['build'](S)
for obj in list(sc.objects):
 if obj.type=='LIGHT':bpy.data.objects.remove(obj,do_unlink=True)
# Lumière directionnelle unique et ambiance blanche, paramètres nominaux partagés avec les deux moteurs.
world=sc.world;nt=world.node_tree;bg=nt.nodes.get('Background');
for link in list(bg.inputs['Color'].links):nt.links.remove(link)
bg.inputs['Color'].default_value=(1,1,1,1);bg.inputs['Strength'].default_value=.8
sun=bpy.data.lights.new('control_sun','SUN');sun.energy=1.5;sun.angle=.01;so=bpy.data.objects.new('control_sun',sun);sc.collection.objects.link(so);so.rotation_euler=(-Vector((.589,.412,.695))).to_track_quat('-Z','Y').to_euler()
sc.render.resolution_x=960;sc.render.resolution_y=540;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=24;cam.data.lens=24/(2*math.tan(math.pi/6));sc.cycles.samples=40
out=Path(os.environ['DF_OUT']);out.mkdir(parents=True,exist_ok=True)
for vw in ['q','s','rq']:
 az,el,dm=ns['VIEWDEF'][vw];d=S['L']*dm;a=math.radians(az);e=math.radians(el);c=Vector((0,0,.68));cam.location=c+Vector((math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)))*d;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(out/('ht_'+vw+'.png'));bpy.ops.render.render(write_still=True)
print('MATERIAL WITNESS OK', S['col'],flush=True)
