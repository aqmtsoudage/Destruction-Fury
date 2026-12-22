"""Blender : texture de jante du jeu (docs/tex/rim_<style>.jpg) à partir de la jante modelée dans blend_cars.py.
Vue de face orthographique, bord de l'image au rayon de la jante (fond du cylindre des roues du jeu), éclairage de
révolution pour rester juste quand la roue tourne. Les vides sont presque noirs : car_metal.gdshader les perce.

Usage : DF_OUT=<dossier hors dépôt> python3 tools/blender/jante.py -- <id>
Variables : SPP (échantillons, 64), DF_OUT (rendu PNG).
Sorties : docs/tex/rim_<id>.jpg (web) et assets/textures/rim_<id>.jpg (Godot), 512 × 512, identiques.
Le véhicule doit avoir une fonction rim_<id> de même signature que rim_e3."""
import os, sys, math, shutil
ICI=os.path.dirname(os.path.abspath(__file__));RACINE=os.path.dirname(os.path.dirname(ICI))
vid=sys.argv[sys.argv.index('--')+1];OUT=os.environ.get('DF_OUT','/tmp/jantes');os.makedirs(OUT,exist_ok=True)
sys.argv=[sys.argv[0],'--',vid];F=os.path.join(ICI,'blend_cars.py');B={'__name__':'blend_cars','__file__':F}
exec(compile(open(F,encoding='utf8').read().split('\nfor vid in WHICH:')[0],F,'exec'),B)
import bpy
from PIL import Image

bpy.ops.wm.read_factory_settings(use_empty=True)
g=B['GAME'][vid];r0=g['wr']*B['RK'][vid]
B['rim_'+vid](0.,0.,g['wr'],g['ww'],-1,r0,B['M']('vide',(.002,.002,.002),0,.9))   # face extérieure vers -Y
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=int(os.environ.get('SPP','64'));sc.cycles.use_denoising=True
# ciel de révolution autour de l'axe de la roue : clair devant, sombre sur les côtés
w=sc.world=bpy.data.worlds.new('ciel');w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;n['Background'].inputs['Color'].default_value=(1,1,1,1)
tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');mr=n.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value=.1;mr.inputs['From Max'].default_value=-1.;mr.inputs['To Min'].default_value=.12;mr.inputs['To Max'].default_value=1.25
l.new(tc.outputs['Generated'],sp.inputs[0]);l.new(sp.outputs['Y'],mr.inputs['Value']);l.new(mr.outputs[0],n['Background'].inputs['Strength'])
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=2*r0;cam.location=(0,-2,g['wr']);cam.rotation_euler=(math.pi/2,0,0)
sc.render.resolution_x=sc.render.resolution_y=512;sc.view_settings.view_transform='Standard'
png=f'{OUT}/rim_{vid}.png';sc.render.filepath=png;bpy.ops.render.render(write_still=True)
web=os.path.join(RACINE,'docs','tex',f'rim_{vid}.jpg');Image.open(png).convert('RGB').save(web,quality=88)
shutil.copyfile(web,os.path.join(RACINE,'assets','textures',f'rim_{vid}.jpg'));print('JANTE',vid,os.path.getsize(web),'octets')
