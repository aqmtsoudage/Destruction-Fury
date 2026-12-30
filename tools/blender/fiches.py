"""Blender : fiches des véhicules du menu (composition des planches Classics : avant, arrière, coque grise, peinture).
Construit chaque véhicule avec blend_cars.py et rend ses vues de studio sur fond transparent, avec l'ombre au sol,
dans sa couleur d'origine (clé « col » de TYPES, lue dans docs/index.html).

Usage : XQ=1 DF_TEX=docs/tex DF_OUT=<dossier hors dépôt> python3 tools/blender/fiches.py -- <id>[,<id>...]
        python3 tools/blender/fiches.py -- pack      (assemble tous les rendus présents dans DF_OUT)
Variables : SPP (échantillons, 20), DF_OUT (rendus PNG), VUES (vues à rendre, toutes par défaut ; av,ar,pav,par pour un
simple changement de couleur : pack garde alors les vues grises de la planche en place).
Sorties : DF_OUT/<id>_{av,ar,gav,gar,pav,par}.png, puis docs/fiches/<id>.webp (planche 1280 × 1280, fond transparent) et
docs/fiches/<id>_v.webp (vignette 320 × 200). Godot : tools/gen_fiches.gd convertit ces images en assets/ui/fiches/<id>.res."""
import os, re, sys, math
os.environ.setdefault('G1_MARS','1')               # g1 : optiques et feux du jeu au lieu de l'atelier gris
ICI=os.path.dirname(os.path.abspath(__file__));RACINE=os.path.dirname(os.path.dirname(ICI))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
OUT=os.environ.get('DF_OUT','/tmp/fiches')
# vue : azimut, élévation, focale, largeur, hauteur, peinture grise ; place sur la planche
VUES={'av':(0,5,85,640,480,0,(0,0)),'ar':(180,5,85,640,480,0,(640,0)),
      'gav':(38,14,70,640,400,1,(0,480)),'pav':(38,14,70,640,400,0,(640,480)),
      'gar':(142,14,70,640,400,1,(0,880)),'par':(142,14,70,640,400,0,(640,880))}
def origine(vid):
    """couleur d'origine du véhicule en linéaire : clé « col » de TYPES (docs/index.html), orange de la charte si elle manque"""
    h=open(os.path.join(RACINE,'docs','index.html'),encoding='utf8').read();h=h[h.index('const TYPES='):]
    m=re.search(r'^ ?%s:\{.*?\bcol:0x([0-9a-f]{6})'%vid,h,re.M);c=m[1] if m else 'ff6a13'
    lin=lambda v:v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return tuple(lin(int(c[i:i+2],16)/255) for i in (0,2,4))
GRIS=(.17,.175,.18)
FAIRE=os.environ.get('VUES',','.join(VUES)).split(',')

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
        for v,d in VUES.items():
            x,y=d[6];w,h=d[3:5]
            if os.path.exists(f'{OUT}/{vid}_{v}.png'):im.paste(fondu(Image.open(f'{OUT}/{vid}_{v}.png').convert('RGBA')),(x,y))
            else:im.paste(Image.open(f'{D}/{vid}.webp').convert('RGBA').crop((x,y,x+w,y+h)),(x,y))   # vue non refaite : celle de la planche
        im.save(f'{D}/{vid}.webp',quality=82,method=6,alpha_quality=80)
        fondu(Image.open(f'{OUT}/{vid}_pav.png').convert('RGBA')).resize((320,200),Image.LANCZOS).save(f'{D}/{vid}_v.webp',quality=82,method=6,alpha_quality=80)
        print(vid,os.path.getsize(f'{D}/{vid}.webp')//1024,'ko',os.path.getsize(f'{D}/{vid}_v.webp')//1024,'ko')

def rendre(vid,B):
    import bpy
    from mathutils import Vector
    B['WHICH'][:]=[vid];S=B['SPEC'](vid);sc,cam,_,_=B['build'](S);S.get('fichefix',lambda S:None)(S)      # fichefix : retouche de fiche propre au véhicule (hidfix n'agit qu'à l'export)
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.cycles.use_denoising=True
    sc.cycles.samples=int(os.environ.get('SPP','20'));sc.render.threads_mode='FIXED';sc.render.threads=int(os.environ.get('THREADS','4'))
    sc.render.use_persistent_data=True;sc.view_settings.exposure=-.3;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.05
    pl=bpy.data.objects['Plane'];pl.is_shadow_catcher=True
    so=bpy.data.lights['sun'];so.angle=math.radians(12);bpy.data.objects['sun'].rotation_euler=(math.radians(18),0,math.radians(35))   # soleil haut : l'ombre reste sous la caisse
    pts=[]                                          # enveloppe du véhicule, pour un cadrage qui remplit chaque vue
    brins=[o for o in sc.objects if o.type=='MESH' and o.name.split('.')[0]=='ant' and .15<max(o.dimensions)<=.4];z=[(o.matrix_world@Vector(c)).z for o in brins for c in o.bound_box];fouet=bool(z) and max(z)-min(z)>.4   # brins d'une antenne télescopique (g1) : un seul fouet, embout compris
    for o in sc.objects:
        if o.type!='MESH' or o is pl or o.hide_render:continue
        if o.name.split('.')[0]=='ant' and (max(o.dimensions)>.4 or fouet and sum((o.matrix_world@Vector(c)).z for c in o.bound_box)/8>min(z)+.05):o.hide_render=True;continue   # antenne fouet : elle ferait dézoomer toute la fiche
        pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
    lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);ctr=(lo+hi)/2
    peint=[m.node_tree.nodes['Principled BSDF'] for m in bpy.data.materials if m.name.split('.')[0]=='paint' and m.use_nodes]
    bande=[(b,tuple(b.inputs['Base Color'].default_value)) for b in (m.node_tree.nodes['Principled BSDF'] for m in bpy.data.materials if m.name.split('.')[0]=='paint_band' and m.use_nodes)]   # second ton d'origine (u7) : gris avec la coque
    mt=.2;PEINT=origine(vid)
    rampe=bpy.data.objects['strip'];xr=rampe.location.x;zr=rampe.location.z;dr=rampe.data.size/2
    def reflet_rampe(C,q,f,w,h):
        """décalage en long de la rampe du plafond pour qu'elle sorte du reflet du pare-brise (vue de face) : sinon la vitre entière devient un aplat gris"""
        dg=bpy.context.evaluated_depsgraph_get();X=[]
        for i in range(25):
            for j in range(25):
                u=(i/24-.5)+cam.data.shift_x;t=(j/24-.5)*h/w+cam.data.shift_y;d=(q@Vector((u/f,t/f,-1.))).normalized()
                ok,p,n,k,o,_m=sc.ray_cast(dg,C,d)
                if not ok or not o.data.materials:continue
                m=o.data.materials[min(o.data.polygons[k].material_index,len(o.data.materials)-1)] if k<len(o.data.polygons) else o.data.materials[0]
                if m is None or not m.name.startswith('glass') or p.z<ctr.z:continue
                r=d-2*d.dot(n)*n
                if r.z>.05:X.append((p+r*((zr-p.z)/r.z)).x)
        if len(X)<12:return 0.
        X.sort();a,b=X[len(X)//20],X[-1-len(X)//20]
        if b<xr-dr-.3 or a>xr+dr+.3:return 0.
        return min((a-dr-.6-xr,b+dr+.6-xr),key=abs)
    for b in peint:b.inputs['Metallic'].default_value=mt
    for v,(az,el,ln,w,h,gris,_) in VUES.items():
        if v not in FAIRE:continue
        for b in peint:b.inputs['Base Color'].default_value=(*(GRIS if gris else PEINT),1);b.inputs['Metallic'].default_value=0. if gris else mt
        for b,c in bande:b.inputs['Base Color'].default_value=(*GRIS,1) if gris else c;b.inputs['Metallic'].default_value=0. if gris else mt
        a,e=math.radians(az),math.radians(el);cam.data.type='PERSP';cam.data.lens=ln;cam.data.clip_end=400;cam.data.shift_x=cam.data.shift_y=0.
        sc.render.resolution_x=w;sc.render.resolution_y=h;f=ln/36
        dirv=Vector((math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)));q=(-dirv).to_track_quat('-Z','Y');qi=q.inverted()
        d=6.
        for _k in range(40):                        # distance la plus courte où tout tient dans la vue, avec une marge
            C=ctr+dirv*d;P=[qi@(p-C) for p in pts];X=[p.x/-p.z*f for p in P];Y=[p.y/-p.z*f for p in P]
            r=max((max(X)-min(X))/.93,(max(Y)-min(Y))/(.90*h/w));d*=1+(r-1)*.9
            if abs(r-1)<.002:break
        cam.location=C;cam.rotation_euler=q.to_euler();cam.data.shift_x=(max(X)+min(X))/2;cam.data.shift_y=(max(Y)+min(Y))/2+.0
        rampe.location.x=xr
        if v=='av':bpy.context.view_layer.update();rampe.location.x=xr+reflet_rampe(cam.location,q,f,w,h);print('RAMPE',vid,'%.2f'%(rampe.location.x-xr),flush=True)
        sc.render.filepath=f'{OUT}/{vid}_{v}.png';bpy.ops.render.render(write_still=True)
    print('FICHE',vid,'%.3f %.3f %.3f'%tuple(hi-lo),flush=True)

if args and args[0]=='pack':pack()
elif args:
    ids=args[0].split(',');sys.argv=[sys.argv[0],'--',ids[0]];os.makedirs(OUT,exist_ok=True)
    F=os.path.join(ICI,'blend_cars.py');B={'__name__':'blend_cars','__file__':F}
    exec(compile(open(F,encoding='utf8').read().split('\nfor vid in WHICH:')[0],F,'exec'),B)
    for vid in ids:rendre(vid,B)
