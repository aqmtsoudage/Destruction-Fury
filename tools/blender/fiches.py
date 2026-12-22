"""Blender : fiches des véhicules du menu (composition des planches Classics : avant, arrière, coque grise, peinture).
Construit chaque véhicule avec blend_cars.py et rend ses vues de studio sur fond transparent, avec l'ombre au sol.

Usage : XQ=1 DF_TEX=docs/tex DF_OUT=<dossier hors dépôt> python3 tools/blender/fiches.py -- <id>[,<id>...]
        python3 tools/blender/fiches.py -- pack      (assemble tous les rendus présents dans DF_OUT)
Variables : SPP (échantillons, 20), DF_OUT (rendus PNG).
Sorties : DF_OUT/<id>_{av,ar,gav,gar,pav,par}.png, puis docs/fiches/<id>.webp (planche 1280 × 1280, fond transparent) et
docs/fiches/<id>_v.webp (vignette 320 × 200). Godot : tools/gen_fiches.gd convertit ces images en assets/ui/fiches/<id>.res."""
import os, sys, math
os.environ.setdefault('G1_MARS','1')               # g1 : optiques et feux du jeu au lieu de l'atelier gris
ICI=os.path.dirname(os.path.abspath(__file__));RACINE=os.path.dirname(os.path.dirname(ICI))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
OUT=os.environ.get('DF_OUT','/tmp/fiches')
# vue : azimut, élévation, focale, largeur, hauteur, peinture grise ; place sur la planche
VUES={'av':(0,5,85,640,480,0,(0,0)),'ar':(180,5,85,640,480,0,(640,0)),
      'gav':(38,14,70,640,400,1,(0,480)),'pav':(38,14,70,640,400,0,(640,480)),
      'gar':(142,14,70,640,400,1,(0,880)),'par':(142,14,70,640,400,0,(640,880))}
ORANGE=(1.,.1441,.0065)   # #ff6a13, orange de la charte et peinture de départ du jeu
PROPRE={'d1':(.815,.838,.863),'u1':(.93,.56,.008)}   # couleur d'origine propre au véhicule (clé « col » de TYPES)
GRIS=(.17,.175,.18)

def fondu(im,n=60):
    """estompe l'ombre au sol sur les bords de la vue (le véhicule garde une marge plus large)"""
    import numpy as np
    from PIL import Image
    a=np.array(im).astype(np.float32);h,w=a.shape[:2];om=a[...,:3].max(2)<10;x=np.minimum(np.arange(w),np.arange(w)[::-1]);y=np.minimum(np.arange(h),np.arange(h)[::-1])
    f=lambda n:(lambda k:k*k*(3-2*k))(np.minimum.outer(np.clip(y/n,0,1),np.clip(x/n,0,1)))
    a[...,3]*=np.where(om,f(n),f(14));return Image.fromarray(a.round().astype(np.uint8),'RGBA')

def pack():
    from PIL import Image
    D=os.path.join(RACINE,'docs','fiches');os.makedirs(D,exist_ok=True)
    for f in sorted(os.listdir(OUT)):
        if not f.endswith('_av.png') or len(f)!=9:continue
        vid=f[:2];im=Image.new('RGBA',(1280,1280),(0,0,0,0))
        for v,d in VUES.items():im.paste(fondu(Image.open(f'{OUT}/{vid}_{v}.png').convert('RGBA')),d[6])
        im.save(f'{D}/{vid}.webp',quality=82,method=6,alpha_quality=80)
        fondu(Image.open(f'{OUT}/{vid}_pav.png').convert('RGBA')).resize((320,200),Image.LANCZOS).save(f'{D}/{vid}_v.webp',quality=82,method=6,alpha_quality=80)
        print(vid,os.path.getsize(f'{D}/{vid}.webp')//1024,'ko',os.path.getsize(f'{D}/{vid}_v.webp')//1024,'ko')

def rendre(vid,B):
    import bpy
    from mathutils import Vector
    B['WHICH'][:]=[vid];S=B['SPEC'](vid);sc,cam,_,_=B['build'](S)
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.cycles.use_denoising=True
    sc.cycles.samples=int(os.environ.get('SPP','20'));sc.render.threads_mode='FIXED';sc.render.threads=int(os.environ.get('THREADS','4'))
    sc.render.use_persistent_data=True;sc.view_settings.exposure=-.3;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.05
    pl=bpy.data.objects['Plane'];pl.is_shadow_catcher=True
    so=bpy.data.lights['sun'];so.angle=math.radians(12);bpy.data.objects['sun'].rotation_euler=(math.radians(18),0,math.radians(35))   # soleil haut : l'ombre reste sous la caisse
    pts=[]                                          # enveloppe du véhicule, pour un cadrage qui remplit chaque vue
    for o in sc.objects:
        if o.type!='MESH' or o is pl or o.hide_render:continue
        if o.name.split('.')[0]=='ant' and max(o.dimensions)>.4:o.hide_render=True;continue   # antenne fouet : elle ferait dézoomer toute la fiche
        pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
    lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);ctr=(lo+hi)/2
    peint=[m.node_tree.nodes['Principled BSDF'] for m in bpy.data.materials if m.name.split('.')[0]=='paint' and m.use_nodes]
    mt=.2
    for b in peint:b.inputs['Metallic'].default_value=mt
    for v,(az,el,ln,w,h,gris,_) in VUES.items():
        for b in peint:b.inputs['Base Color'].default_value=(*(GRIS if gris else PROPRE.get(vid,ORANGE)),1);b.inputs['Metallic'].default_value=0. if gris else mt
        a,e=math.radians(az),math.radians(el);cam.data.type='PERSP';cam.data.lens=ln;cam.data.clip_end=400;cam.data.shift_x=cam.data.shift_y=0.
        sc.render.resolution_x=w;sc.render.resolution_y=h;f=ln/36
        dirv=Vector((math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)));q=(-dirv).to_track_quat('-Z','Y');qi=q.inverted()
        d=6.
        for _k in range(40):                        # distance la plus courte où tout tient dans la vue, avec une marge
            C=ctr+dirv*d;P=[qi@(p-C) for p in pts];X=[p.x/-p.z*f for p in P];Y=[p.y/-p.z*f for p in P]
            r=max((max(X)-min(X))/.93,(max(Y)-min(Y))/(.90*h/w));d*=1+(r-1)*.9
            if abs(r-1)<.002:break
        cam.location=C;cam.rotation_euler=q.to_euler();cam.data.shift_x=(max(X)+min(X))/2;cam.data.shift_y=(max(Y)+min(Y))/2+.0
        sc.render.filepath=f'{OUT}/{vid}_{v}.png';bpy.ops.render.render(write_still=True)
    print('FICHE',vid,'%.3f %.3f %.3f'%tuple(hi-lo),flush=True)

if args and args[0]=='pack':pack()
elif args:
    ids=args[0].split(',');sys.argv=[sys.argv[0],'--',ids[0]];os.makedirs(OUT,exist_ok=True)
    F=os.path.join(ICI,'blend_cars.py');B={'__name__':'blend_cars','__file__':F}
    exec(compile(open(F,encoding='utf8').read().split('\nfor vid in WHICH:')[0],F,'exec'),B)
    for vid in ids:rendre(vid,B)
