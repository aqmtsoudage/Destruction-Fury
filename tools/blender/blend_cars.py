"""Blender: véhicules originaux (sans marque) de « Destruction Fury ! » : carrosseries sculptées par sections (profil de côté à congés,
plan, section à bombé/rentrant, passages de roue construits dans la forme, joints de portes, vitres en retrait), détails modélisés
(optiques, calandres, pare-chocs enveloppants, rétroviseurs, poignées, plaques, échappements creux...), intérieur, roues, rendus d'essai
ou export vers le jeu (EXPORT=1) avec occlusion ambiante cuite par sommet.
Usage : [EXPORT=1] blender -b -P blend_cars.py -- <id>[,<id>...]     (variables : DF_OUT, DF_TEX, DF_VEXP, SPP, RX, AOK)
Vues photo : VIEWS=cam1 CAM_cam1="cx,cy,cz,tx,ty,tz,focale,largeur,hauteur[,roulis,shift_x,shift_y]" (fond transparent, sans sol)"""
import bpy, time, bmesh, math, sys, os, random
import numpy as np
from mathutils import Vector, Matrix, interpolate as mint
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('DF_OUT',HERE+'/drafts');TEX=os.environ.get('DF_TEX',HERE+'/tex');VEXP=os.environ.get('DF_VEXP',HERE+'/vexp')
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
WHICH=args[0].split(',') if args else ['rc']
SPP=int(os.environ.get('SPP','40'));RX=int(os.environ.get('RX','900'))
EXPORT=os.environ.get('EXPORT')=='1'
VOL=1.
XQX=os.environ.get('XQ')=='1'   # export haute définition (xHigh du jeu web)
QM=2 if XQX else 1                # multiplicateur de résolution des pièces rondes en XQ
XQS=int(os.environ.get('XQS','2'))  # niveaux de subdivision de la caisse en XQ

# ---------------------------------------------------------------- profils : congés (profil de côté) et interpolation monotone
def lerpf(keys):
    ks=sorted(keys);xs=np.array([k[0] for k in ks]);ys=np.array([k[1] for k in ks])
    return lambda u: float(np.interp(u,xs,ys))
def pchip(keys):
    """interpolation cubique monotone (Fritsch-Carlson) ; renvoie f(x) acceptant scalaires ou tableaux"""
    ks=sorted(keys);xs=np.array([float(k[0]) for k in ks]);ys=np.array([float(k[1]) for k in ks]);n=len(xs)
    if n==1:return lambda x:np.zeros_like(np.asarray(x,float))+ys[0]
    h=np.diff(xs);d=np.diff(ys)/h;m=np.zeros(n)
    for i in range(1,n-1):
        if d[i-1]*d[i]>0:
            w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1];m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    def endk(h0,h1,d0,d1):
        k=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if np.sign(k)!=np.sign(d0):k=0.
        elif np.sign(d0)!=np.sign(d1) and abs(k)>abs(3*d0):k=3*d0
        return k
    if n>2:m[0]=endk(h[0],h[1],d[0],d[1]);m[-1]=endk(h[-1],h[-2],d[-1],d[-2])
    else:m[0]=m[-1]=d[0]
    def f(x):
        x=np.clip(np.asarray(x,float),xs[0],xs[-1]);i=np.clip(np.searchsorted(xs,x)-1,0,n-2);t=(x-xs[i])/h[i]
        h00=2*t**3-3*t**2+1;h10=t**3-2*t**2+t;h01=-2*t**3+3*t**2;h11=t**3-t**2
        return h00*ys[i]+h10*h[i]*m[i]+h01*ys[i+1]+h11*h[i]*m[i+1]
    return f
def fillet(pts,step=8.):
    """pts [(x,z,r),...] polyligne avec rayon de congé r à chaque sommet intérieur -> (xs,zs) dense"""
    P=[np.array(p[:2],float) for p in pts];R=[(p[2] if len(p)>2 else 0.) for p in pts];out=[P[0]]
    for i in range(1,len(P)-1):
        a,b,c=P[i-1],P[i],P[i+1];r=R[i]
        if r<=1e-6:out.append(b);continue
        d1=a-b;d2=c-b;l1=np.linalg.norm(d1);l2=np.linalg.norm(d2);d1=d1/l1;d2=d2/l2
        ang=math.acos(float(np.clip(np.dot(d1,d2),-1,1)))
        if ang>math.pi-1e-3 or ang<1e-3:out.append(b);continue
        t=r/math.tan(ang/2);tm=.49*min(l1,l2)
        if t>tm:t=tm;r=t*math.tan(ang/2)
        bis=d1+d2;bis=bis/np.linalg.norm(bis);cen=b+bis*(r/math.sin(ang/2));v1=(b+d1*t)-cen;v2=(b+d2*t)-cen
        a1=math.atan2(v1[1],v1[0]);a2=math.atan2(v2[1],v2[0]);da=(a2-a1+math.pi)%(2*math.pi)-math.pi
        n=max(2,int(abs(math.degrees(da))/step))
        for k in range(n+1):
            aa=a1+da*k/n;out.append(cen+r*np.array([math.cos(aa),math.sin(aa)]))
    out.append(P[-1]);O=np.array(out);o=np.argsort(O[:,0],kind='stable');return O[o,0],O[o,1]
def fprof(pts):
    xs,zs=fillet(pts);return lambda x:np.interp(x,xs,zs)
def sstep(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)

# ---------------------------------------------------------------- scène (studio d'essai : ciel dégradé, bandes lumineuses qui révèlent les courbures)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=False;sc.cycles.max_bounces=4
    sc.cycles.sample_clamp_indirect=3.;sc.cycles.blur_glossy=.3
    sc.render.resolution_x=RX;sc.render.resolution_y=int(RX*.5625);sc.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');ramp=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],sep.inputs[0]);nt.links.new(sep.outputs['Z'],ramp.inputs[0])
    e=ramp.color_ramp.elements;e[0].position=.40;e[0].color=(.42,.42,.43,1);e[1].position=.85;e[1].color=(.35,.55,.95,1)
    nt.links.new(ramp.outputs['Color'],bg.inputs['Color']);bg.inputs['Strength'].default_value=1.
    if os.environ.get('ZEBRA'):                # ZEBRA=1 : ciel rayé (bandes noires et blanches dans le sens de la longueur) : les reflets révèlent les ruptures de courbure (avec ONLY=body)
        mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=55.;si=nt.nodes.new('ShaderNodeMath');si.operation='SINE';gt=nt.nodes.new('ShaderNodeMath');gt.operation='GREATER_THAN';gt.inputs[1].default_value=0.
        zr=nt.nodes.new('ShaderNodeValToRGB');zr.color_ramp.elements[0].color=(.015,.015,.015,1);zr.color_ramp.elements[1].color=(1,1,1,1)
        nt.links.new(sep.outputs['Y'],mu.inputs[0]);nt.links.new(mu.outputs[0],si.inputs[0]);nt.links.new(si.outputs[0],gt.inputs[0]);nt.links.new(gt.outputs[0],zr.inputs[0]);nt.links.new(zr.outputs['Color'],bg.inputs['Color'])
    sun=bpy.data.lights.new('sun','SUN');sun.energy=3.;sun.angle=math.radians(5);so=bpy.data.objects.new('sun',sun);so.rotation_euler=(math.radians(50),0,math.radians(35));sc.collection.objects.link(so)
    for nm,loc,rot,sz,en in(('fill',(-5,-5,6),(40,0,-40),(8,8),420),('strip',(0,0,6),(0,0,0),(1.6,9),500)):
        ar=bpy.data.lights.new(nm,'AREA');ar.energy=en
        if nm=='strip':ar.shape='RECTANGLE';ar.size=sz[0];ar.size_y=sz[1]
        else:ar.size=sz[0]
        ao=bpy.data.objects.new(nm,ar);ao.location=loc;ao.rotation_euler=tuple(math.radians(v) for v in rot);sc.collection.objects.link(ao)
    bpy.ops.mesh.primitive_plane_add(size=120);g=bpy.context.object;g.name='Plane';gm=bpy.data.materials.new('ground');gm.use_nodes=True;b=gm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(.3,.3,.3,1);b.inputs['Roughness'].default_value=.9;g.data.materials.append(gm)
    return sc

def M(name,col,metal=0.,rough=.5,coat=0.,emit=None,es=0.,alpha=1.,spec=None):
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    if coat:b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.04
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
    if spec is not None:b.inputs['Specular IOR Level'].default_value=spec
    if alpha<1.:b.inputs['Alpha'].default_value=alpha      # rendu seulement : l'export classe les matériaux « glass.* » dans le vitrage du jeu
    return m
def paint_mat(col):
    m=bpy.data.materials.new('paint');m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=.35;b.inputs['Roughness'].default_value=.32
    b.inputs['Coat Weight'].default_value=1.;b.inputs['Coat Roughness'].default_value=.03
    nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=900;bm=nt.nodes.new('ShaderNodeBump');bm.inputs['Strength'].default_value=.04
    nt.links.new(nz.outputs['Fac'],bm.inputs['Height']);nt.links.new(bm.outputs['Normal'],b.inputs['Normal']);return m
def img_mat(name,albedo,normal=None,rough=.8,metal=0.,ns=1.):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(albedo);nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    if normal:
        tn=nt.nodes.new('ShaderNodeTexImage');tn.image=bpy.data.images.load(normal);tn.image.colorspace_settings.name='Non-Color';nm=nt.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=ns
        nt.links.new(tn.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],b.inputs['Normal'])
    return m
def lamp_mat(name,img,es):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img)
    nt.links.new(t.outputs['Color'],b.inputs['Base Color']);nt.links.new(t.outputs['Color'],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=es;b.inputs['Roughness'].default_value=.08;b.inputs['Coat Weight'].default_value=1;return m
def boxuv(o,sub=None):
    """UV par face (0..1 sur chaque face) ; sub=(u0,v0,u1,v1) : n'utilise qu'une partie de la texture (optiques rectangulaires)"""
    me=o.data
    if not me.uv_layers:me.uv_layers.new()
    uv=me.uv_layers.active
    for p in me.polygons:
        n=p.normal;ax=max(range(3),key=lambda i:abs(n[i]));a,b=[i for i in range(3) if i!=ax]
        cs=[me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices];mn=[min(c[k] for c in cs) for k in(a,b)];mx=[max(c[k] for c in cs) for k in(a,b)]
        for li in p.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co;uu=(c[a]-mn[0])/max(1e-6,mx[0]-mn[0]);vv=(c[b]-mn[1])/max(1e-6,mx[1]-mn[1])
            if sub:uu=sub[0]+uu*(sub[2]-sub[0]);vv=sub[1]+vv*(sub[3]-sub[1])
            uv.data[li].uv=(uu,vv)
def link(o):bpy.context.scene.collection.objects.link(o);return o
def mesh_from(name,V,F,mats=None,fm=None,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(float(c) for c in v) for v in V],[],[tuple(int(i) for i in f) for f in F]);me.update()
    o=link(bpy.data.objects.new(name,me))
    if mats:
        for m in mats:me.materials.append(m)
        if fm is not None:
            for p,i in zip(me.polygons,fm):p.material_index=int(i)
    for p in me.polygons:p.use_smooth=smooth
    return o
def box(name,sx,sy,sz,loc,mat,bev=.01,rot=(0,0,0),seg=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot);o=bpy.context.object;o.name=name;o.scale=(sx,sy,sz);bpy.ops.object.transform_apply(scale=True,location=False,rotation=False)
    if name in('hl','tl','lamp'):boxuv(o)
    if bev>0:b=o.modifiers.new('b','BEVEL');b.width=min(bev,min(sx,sy,sz)*.45);b.segments=(seg*QM if seg else (2 if EXPORT and not XQX else 4 if XQX else 3));b.limit_method='ANGLE'
    o.data.materials.append(mat);bpy.ops.object.shade_smooth();return o
def cyl(name,r,depth,loc,rot,mat,v=32,bev=0.,seg=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=depth,location=loc,rotation=rot,vertices=int(v*QM));o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    if bev>0:b=o.modifiers.new('b','BEVEL');b.width=min(bev,r*.45,depth*.45);b.segments=(seg*QM if seg else (2 if EXPORT and not XQX else 4 if XQX else 3));b.limit_method='ANGLE'
    bpy.ops.object.shade_smooth();return o
def rod(name,a,b,r,mat,v=12):
    a=Vector(a);b=Vector(b);d=b-a;o=cyl(name,r,d.length,(a+b)/2,(0,0,0),mat,v);o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized());return o

# ---------------------------------------------------------------- carrosserie par sections
class Hull:
    """Caisse par sections successives le long de x (avant = +x), symétrique en y ; chaque section est un anneau fermé :
    plancher, passage de roue (paroi, plafond, lèvre), flanc bombé (rentrant en bas et vers l'épaule), ligne de ceinture, vitrage
    rentrant (tumblehome), arête de toit, toit bombé. Les passages de roue et les joints de portes sont dans la forme (pas de booléen).
    S['topx'] : [(x,z,r)] profil de côté du dessus (congés) ; S['beltx'], S['botx'], S['widx'] : [(x,v)] (cubique monotone)."""
    def __init__(s,S):
        s.S=S;L=S['L'];s.LL=S.get('loftL',L);s.xc=S.get('loftX',0.);s.xa=s.xc-s.LL/2;s.xb=s.xc+s.LL/2
        s.top=fprof(S['topx']);s.belt=pchip(S['beltx']);s.bot=pchip(S['botx']);s.wid=pchip(S['widx'])
        g=S.get
        s.tw=g('tw',.42);s.crown=g('crown',.04);s.bow=g('bow',.012)
        s.rwid=g('rwid',.075);s.gh0=g('gh0',.11);s.gh1=g('gh1',.20);s.ch=g('ch',.014);s.lipw=g('lipw',.018);s.flare=g('flare',.012);s.gdepth=g('gdepth',.007);s.ge=g('ge',.006)
        cm=g('hcam',.045);s.camf=(pchip(cm) if isinstance(cm,list) else (lambda x:cm))
        hg=g('hedge',-1.);s.hedgef=pchip(hg) if isinstance(hg,list) else None;s.hedge=-1. if isinstance(hg,list) else hg
        s.endF=g('endF',(.35,.72,.04));s.endR=g('endR',(.35,.72,.04));s.ddF=s.endF[2];s.ddR=s.endR[2]
        s.fkf=pchip(S['endFk']) if S.get('endFk') else None;s.rkf=pchip(S['endRk']) if S.get('endRk') else None   # courbes de rétrécissement en plan (x,k) relevées point par point, à la place de la formule
        s.x0=s.xa+s.ddR;s.x1=s.xb-s.ddF
        s.arches=S.get('arches',[]);s.inner=S.get('inner',.6);s.seams=[] if S.get('nogroove') else S.get('seamsx',[]);s.nt=g('nsub',0)   # nogroove : pas de rainure noire verticale aux joints (les joints de porte sont des rubans tirés du plan)
        mid=(s.x0+s.x1)/2;s.wcab=g('wcab',float(s.wid(S.get('roofx',mid))))
        s.sidex=S.get('sidex',[]);s.screenx=S.get('screenx',[]);s.gtop=S.get('gtop',9.);s.vinyl=S.get('vinyl');s.vinylg=S.get('vinylg',.6);s.vinylk=S.get('vinylk',10);s.dkz=S.get('dkz')   # (x_max, z_max) : au-dessus de z_max et pour x<x_max, les segments sombres du dessous restent couleur caisse (face arrière)
        f0=lambda v:(lambda x:v)
        mk=lambda k:(pchip(S[k]) if isinstance(S.get(k),list) else f0(float(S.get(k,0.))))
        s.ws=max(s.screenx,key=lambda r:r[1]) if (s.screenx and g('flatws',True)) else None;s.apw=g('apw',.05);s.gcow=g('gcow',.05)
        if s.ws:
            xs0=s.ws[0];s.wsz=float(s.top(xs0))-s.crown-.012-float(s.belt(xs0))
        s.hoodu=g('hoodu');s.hoodf=g('hoodf');s.wssw=pchip(S['wssw']) if S.get('wssw') else None;s.hcap=pchip(S['hcap']) if S.get('hcap') else None   # hcap : [(x,z)] plafond du gabarit capot (le dessus du capot / pied d'aile reste plat sous le pare-brise)   # wssw : [(y, x)] pied du pare-brise (le raccord vitrage -> capot recule vers les montants : courbe de dessus du plan coté)
        mkd=lambda k,v0:(pchip(S[k]) if isinstance(S.get(k),list) else f0(float(S.get(k,v0))))
        s.tuckf=mkd('tuck',.06);s.shlf=mkd('shl',.035);s.shf=list(S.get('shf',[]));s.nex=len(s.shf);s.zrisef=mkd('zrise',.035);s.efracf=mkd('efrac',.35);s.shpf=mkd('shp',1.8);s.dsillf=mkd('dsill',.03);s.roofwf=mkd('roofw',.82)
        s.crownx=pchip(S['crownx']) if S.get('crownx') else None;s.deckf=S.get('deckf');s.nosef=S.get('nosef')   # deckf(x,y) : correction de hauteur du dessus (pont arrière) relevée sur les contraintes du plan coté
        s.bellyf=mkd('belly',0.)   # belly : le fond plat entre les roues remonte de cette hauteur (les bas de caisse restent à botx)
        s.crz=pchip(S['crx']) if S.get('crx') else None;s.crd=mk('crd');s.lod=mk('lod');s.bulge=mk('bulge')
        gf=S.get('gfl');s.gfl=None   # gfl : [(x, y_ext, z_bas, y_int, z_haut, y_cadre, z_cadre)] vitrage latéral du plan coté (vue de dessus + profil) : la caisse passe par le bord bas, le bord haut du vitrage et le haut du cadre
        if gf:
            s.gfl=[pchip([(r[0],r[k]) for r in gf]) for k in range(1,7)];s.gfd=pchip([(r[0],r[1]) for r in S['gfd']]),pchip([(r[0],r[2]) for r in S['gfd']]);s.gfw=S.get('gfw',(-1.20,-1.107,.25,.40))   # gfd : [(x, décalage bas, décalage haut)] : le vitrage dépasse la caisse de l'épaisseur du joint
        s.ugm=g('ugm',(.5,.5));s.zsmin=g('zsmin',.2)   # hauteur minimale entre le dessous et l'épaule (tranches minces : lèvre de capot, pare-chocs arrière)
        s.tailz=S.get('tailz')   # facteur de largeur (x,z) : arrondi en plan des angles hauts de l'arrière
        s.endp=S.get('endpaint')   # (avant, arrière) en m : bandeau noir du bas de caisse peint (couleur carrosserie) près des extrémités, pour que les coins du nez et de la queue ne montrent pas de coins noirs en dents de scie
    # --- fonctions de forme
    def arch_h(s,x):
        h=0.
        for xa,R,zat in s.arches:
            d=(x-xa)/R
            if abs(d)<1:h=max(h,(zat-float(s.bot(xa)))*math.sqrt(1-d*d))
        return h
    def ks(s,x):
        k=1.
        L1,ke,dd=s.endF[:3];pw=s.endF[3] if len(s.endF)>3 else 2.3
        if x>s.x1-L1:t=(x-(s.x1-L1))/L1;k=min(k,ke+(1-ke)*(1-min(1,max(0,t))**pw)**(1/pw))
        L2,ke,dd=s.endR[:3];pw=s.endR[3] if len(s.endR)>3 else 2.3
        if x<s.x0+L2:t=((s.x0+L2)-x)/L2;k=min(k,ke+(1-ke)*(1-min(1,max(0,t))**pw)**(1/pw))
        if s.fkf is not None and x>s.x1-2.:k=min(k,float(s.fkf(x)))
        if s.rkf is not None and x<s.x0+2.:k=min(k,float(s.rkf(x)))
        return k
    def groove(s,x):
        v=0.
        for xs in s.seams:v=max(v,1-abs(x-xs)/s.ge)
        return max(v,0.)
    def gblend(s,x):
        return float(sstep((float(s.top(x))-float(s.belt(x))-s.gh0)/(s.gh1-s.gh0)))
    def glass_state(s,x):
        if s.S.get('noglass'):return False,False
        side=any(a<=x<=b for a,b in s.sidex);scr=any(a<=x<=b for a,b in s.screenx);return side,scr
    # --- demi-section (y,z) du bas au centre du toit, 14 points
    def half(s,x):
        zb=float(s.bot(x));zt=float(s.top(x));w=float(s.wid(x));cam=float(s.camf(x));ks=s.ks(x);gv=s.groove(x);g=s.gblend(x)
        wsf=s.ws is not None and x>s.ws[0]
        if wsf:g=max(g,1-float(sstep((x-s.ws[1])/s.gcow)))
        zsg=float(s.belt(x));zsh=min(zsg,zt-cam-float(s.zrisef(x)));zs=max(zsh+(zsg-zsh)*g,zb+s.zsmin);T=float(s.tuckf(x));Sh=float(s.shlf(x));tw=s.tw;shp=float(s.shpf(x))
        wgf=0.
        if s.gfl is not None:
            a0_,a1_,b0_,b1_=s.gfw;wgf=float(sstep((x-a0_)/(a1_-a0_))*(1-sstep((x-b0_)/(b1_-b0_))))
            if wgf>0:   # l'épaule est calée pour que l'angle bas du vitrage tombe sur la boucle du plan (vue de dessus)
                gt=[float(f_(x)) for f_ in s.gfl];mg=(gt[2]-gt[0])/(gt[3]-gt[1]);fd0=float(s.gfd[0](x));fd1=float(s.gfd[1](x));ysl_t=gt[0]+mg*((zs+.008)-gt[1])-fd0
                Sh=Sh+wgf*((w-float(s.dsillf(x))-ysl_t)-Sh)
        ha=s.arch_h(x);za=zb+ha;ch=s.ch;gd=s.gdepth*gv
        def yf(z):
            t=min(max((z-zb)/(zs-zb),0.),1.)
            return w-T*(1-t/tw)**2.2 if t<tw else w-Sh*((t-tw)/(1-tw))**shp
        af=float(sstep(ha/.06))*s.flare
        zl=za+ch;z5=zl+(zs-zl)*.34;z6=zl+(zs-zl)*.68
        if s.crz is not None:z6=min(max(float(s.crz(x)),zl+(zs-zl)*.45),zs-.03);z5=zl+(z6-zl)*.5
        cd=float(s.crd(x));ld=float(s.lod(x))
        y4=yf(zl)+af;lipy=y4-s.lipw;inner=min(s.inner,.75*lipy)
        lf=float(s.bellyf(x))
        P=[(0.,zb+lf),(inner,zb+lf),(inner,za),(lipy,za),(y4,zl),(yf(z5)+af*.4-gd+ld,z5),(yf(z6)+af*.08-gd+cd,z6)]
        y6=P[-1][0];o6=af*.08-gd+cd;o7=-gd*.4;y7=yf(zs)+o7
        for fq in s.shf:      # épaule (shf) : points ajoutés sur la courbe du flanc entre z6 et la ceinture ; poids 1-g : à l'arrière la caisse suit la courbe, sous le vitrage elle garde la corde d'origine (points alignés)
            zq=z6+(zs-z6)*fq;yq=yf(zq)+o6+(o7-o6)*fq;P.append((y6+(y7-y6)*fq+(yq-(y6+(y7-y6)*fq))*(1-g),zq))
        P.append((y7,zs))
        ysh=yf(zs);cr=float(s.crownx(x)) if s.crownx else s.crown      # crownx : bombé du pavillon variable le long de x
        # gabarit hayon/toit (g=1)
        ysill=ysh-float(s.dsillf(x));yr=min(float(s.roofwf(x))*min(w,s.wcab),ysill-.06);zr=max(zt-cr-.012,zs+.02)
        rw=s.rwid;bw_=s.bow
        if wsf:
            hf=min(1.,max(0.,(zr-zs)/max(s.wsz,.05)));y0=ysill-s.S.get('apy',.015);yr=min(yr,y0+(yr-y0)*hf) if hf<1 else yr;bw_*=hf
            rw=s.rwid+(s.apw-s.rwid)*float(sstep((x-s.ws[0])/.12))
        if wgf>0:yr=yr+wgf*(gt[4]-yr);zr=zr+wgf*(gt[5]-zr)
        fy_,fz_=s.ugm;ug=[(ysill,zs+.008),(ysill+(yr-ysill)*fy_+bw_,zs+(zr-zs)*fz_),(yr,zr),(yr-rw,zt-cr*((yr-rw)/yr)**2),(yr*.5,zt-cr*.25),(0.,zt)]   # ugm : position du point médian du vitrage (fractions de y et de z entre la ceinture et l'arête de toit)
        if wgf>0:ug[1]=(ug[1][0]+wgf*(gt[2]-fd1-ug[1][0]),ug[1][1]+wgf*(gt[3]-ug[1][1]))   # bord haut du vitrage
        if s.S.get('roofsec'):ug=ug[:2]+[(yr*a_,zr+(zt-zr)*b_) for a_,b_ in s.S['roofsec']]   # roofsec : galbe du pavillon [(y/yr, fraction de la hauteur du bombé)] (4 points, gouttière -> axe)
        # gabarit capot / coffre (g=0)
        zth=min(zt,float(s.hcap(x))) if (s.hcap is not None and x>.3) else zt      # dessus du gabarit capot (plafonné seulement devant x .30 : derrière, le gabarit sert au pont arrière)
        yh=ysh-.012;zhs=zth-cam
        hd=float(s.hedgef(x)) if s.hedgef is not None else s.hedge
        f1=.9 if hd<0 else min(.985,max(.74,1-hd/max(yh,.1)))
        bg_=float(s.bulge(x))
        ef=float(s.efracf(x));uh=[(ysh-.012,zs+ef*max(zhs-zs,.01)),(yh*f1,zth-cam*f1*f1),(yh*.68,zth-cam*.46),(yh*.46,zth-cam*.21+bg_*.12),(yh*.23,zth-cam*.05+bg_*.85),(0.,zth+bg_)]
        if s.hoodu:
            dn=s.S['L']/2-x;hf=s.hoodf or (lambda d,u:0.)
            zh=lambda u:zth-cam*u*u+bg_*float(np.interp(u,[0,.23,.46,.68,1],[1,.85,.12,0,0]))+hf(dn,u)
            uh=[(ysh-.012,zs+ef*max(zhs-zs,.01)+.6*hf(dn,1.)),(yh*f1,zh(f1))]+[(yh*u,zh(u)) for u in s.hoodu]
            nt=len(s.hoodu)-2;ya=ug[3][0]
            ug=ug[:4]+[(ya*(1-k/nt),zt-cr*(ya*(1-k/nt)/yr)**2) for k in range(1,nt+1)]
        for k_,(a,b) in enumerate(zip(uh,ug)):
            gk=max(float(s.gblend(x)),1-float(sstep((x-float(s.wssw(abs(b[0]))))/s.gcow))) if (wsf and s.wssw is not None) else g      # raccord par point : le pied du pare-brise recule vers les montants
            if wgf>0 and k_<3:gk=gk+wgf*(1-gk)   # angle bas du vitrage, bord haut du vitrage, haut du cadre : toujours le gabarit de la cabine
            P.append((a[0]+(b[0]-a[0])*gk,a[1]+(b[1]-a[1])*gk))
        P=np.array(P,float);P[:,0]*=ks
        if s.deckf is not None:
            for k in range(len(P)):
                if P[k,1]>zs-.14:P[k,1]+=s.deckf(x,P[k,0],float(P[k,1]-zs))
        if s.nosef is not None and s.hoodu:   # dessus du nez : les points du gabarit capot sont posés sur la surface lissée nosef(x,y) (fondu entre x .90 et 1.00)
            wn=float(sstep((x-.90)/.10))
            if wn>0:
                for k in range(len(P)-len(uh),len(P)):P[k,1]+=wn*(s.nosef(x,float(P[k,0]))-P[k,1])
        if s.tailz is not None:P[:,0]*=np.array([s.tailz(x,float(zz)) for zz in P[:,1]])
        return P,dict(g=g,ha=ha,gv=gv,zs=zs,ks=ks)
    # --- stations
    def stations(s):
        S=s.S;x0,x1=s.x0,s.x1;xs=np.linspace(x0,x1,2501)
        d2=lambda f:np.abs(np.gradient(np.gradient(f(xs),xs),xs))
        k=2.2 if XQX else 1.;rho=k/S.get('ds',.16)+k*(1.3*np.minimum(d2(s.top),14)+2.2*np.minimum(d2(s.wid),4)+.6*np.minimum(d2(s.belt),6))
        c=np.concatenate([[0],np.cumsum(.5*(rho[1:]+rho[:-1])*np.diff(xs))]);N=max(4,int(round(c[-1])))
        A=list(np.interp(np.linspace(0,c[-1],N+1),c,xs))
        F=[x0,x0+.012,x0+.032,x0+.06,x1,x1-.012,x1-.032,x1-.06]
        for xa,R,zat in s.arches:
            F+=[xa+R*math.sin(math.radians(t)) for t in(-84,-72,-60,-46,-32,-16,0,16,32,46,60,72,84)]+[xa-R-.012,xa+R+.012]
        for xs_ in s.seams:F+=[xs_-s.ge,xs_,xs_+s.ge]
        for a,b in s.sidex+s.screenx:F+=[a,b]
        if s.hoodu and s.ws:F+=list(np.arange(s.ws[1],x1,.045))
        F+=list(S.get('stx',[]))
        F=[f for f in F if x0-1e-9<=f<=x1+1e-9];F=sorted(set(round(f,5) for f in F))
        Fa=np.array(F);keep=[a for a in A if np.min(np.abs(Fa-a))>(.018 if XQX else .04)]
        return sorted(set(F+[round(a,5) for a in keep]))
    # --- maillage
    def build(s,mats):
        X=s.stations();rings=[];info=[]
        for x in X:
            P,inf=s.half(x);n=len(P);full=np.concatenate([P,P[-2:0:-1]*np.array([-1,1])]);rings.append(np.column_stack([np.full(len(full),x),full]));info.append(inf)
        n=len(P);rn=2*n-2;m=len(X);V=[];F=[];FM=[]
        for r in rings:V.append(r)
        nex=s.nex;n0=n-nex
        kmap=lambda k:k if k<=6 else (6 if k<=6+nex else k-nex)     # anneau à points d'épaule ajoutés : indice de segment ramené à l'anneau de base (matières, vitrage, vinyle)
        def segmat(i):
            x=(X[i]+X[i+1])/2;g=(info[i]['g']+info[i+1]['g'])/2;side,scr=s.glass_state(x);ar=(info[i]['ha']+info[i+1]['ha'])>.008;gv=max(info[i]['gv'],info[i+1]['gv'])
            out=[]
            for k in range(n0-1):
                if k==0:mm=2
                elif k in(1,2):mm=2
                elif k==3:mm=0 if ar else 2
                elif k in(4,5,6):mm=2 if (gv>.05) else 0
                elif k==7:mm=0
                elif k in(8,9):mm=1 if (side and g>.5) else ((2 if s.S.get('blackpillars') and g>.5 else 0))
                elif k==10:mm=0
                else:mm=1 if (scr and (g>.35 or (s.ws and s.ws[0]<x<s.ws[1]))) else 0
                if k<=3 and s.endp and (x>s.x1-s.endp[0] or x<s.x0+s.endp[1]):mm=0
                out.append(mm)
            return [out[kmap(k)] for k in range(n-1)]
        for i in range(m-1):
            sm=segmat(i)
            for j in range(rn):
                k=j if j<n-1 else rn-1-j
                a=i*rn+j;b=i*rn+(j+1)%rn;c=(i+1)*rn+(j+1)%rn;d=(i+1)*rn+j;F.append((a,d,c,b));mm=sm[k];k=kmap(k)
                if mm==0 and k>=s.vinylk and s.vinyl and s.vinyl[0]<=(X[i]+X[i+1])/2<=s.vinyl[1] and (info[i]['g']+info[i+1]['g'])/2>s.vinylg:mm=2
                if mm==2 and k<=6 and s.dkz and (X[i]+X[i+1])/2<s.dkz[0]:
                    zc=(rings[i][j][2]+rings[i][(j+1)%rn][2]+rings[i+1][j][2]+rings[i+1][(j+1)%rn][2])/4
                    if zc>s.dkz[1]:mm=0
                if mm==1 and k in(8,9) and s.gtop<9:
                    zc=(rings[i][j][2]+rings[i][(j+1)%rn][2]+rings[i+1][j][2]+rings[i+1][(j+1)%rn][2])/4
                    if zc-float(s.belt((X[i]+X[i+1])/2))>s.gtop:mm=0
                FM.append(mm)
        V=np.concatenate(V);base=V.copy()
        # dômes aux deux bouts (face avant et arrière légèrement convexes)
        def dome(ri,dd,sgn,ringidx0):
            ring=rings[ri];cen=ring[:,1:].mean(0);prev=ringidx0;res=[]
            for sk in(.62,.28):
                q=ring.copy();q[:,1:]=cen+(ring[:,1:]-cen)*sk;q[:,0]=ring[0,0]+sgn*dd*(1-sk*sk);res.append(q)
            tip=np.array([[ring[0,0]+sgn*dd,cen[0],cen[1]]]);return res,tip
        def dome_tab(ri,dd,sgn,tab):
            """dôme à anneaux tabulés (t, sy, dz bas, dz haut) : chaque anneau est l'anneau d'extrémité mis à l'échelle en largeur et ramené entre deux hauteurs relevées sur le plan"""
            ring=rings[ri];zlo0=ring[:,2].min();zhi0=ring[:,2].max();res=[]
            kd=int(s.S.get('domek',1))
            if kd>1:      # anneaux supplémentaires par interpolation cubique monotone du tableau (lignes de sommets plus lisses)
                ts=[0.]+[r_[0] for r_ in tab];fs=[pchip(list(zip(ts,[v0]+[r_[c_] for r_ in tab]))) for c_,v0 in ((1,1.),(2,0.),(3,0.))];tt=[]
                for a_,b_ in zip(ts[:-1],ts[1:]):
                    for j_ in range(kd):
                        t_=a_+(b_-a_)*j_/kd
                        if t_>0:tt.append(t_)
                tt.append(ts[-1]);tab=[(t_,float(fs[0](t_)),float(fs[1](t_)),float(fs[2](t_))) for t_ in tt]
            for t,sy,dl,dh in tab:
                q=ring.copy();q[:,1]=ring[:,1]*sy;zl=zlo0+dl;zh=zhi0+dh
                q[:,2]=zl+(ring[:,2]-zlo0)*(zh-zl)/max(zhi0-zlo0,1e-6);q[:,0]=ring[0,0]+sgn*dd*t;res.append(q)
            tip=np.array([[ring[0,0]+sgn*dd,0.,float(res[-1][:,2].mean())]]);return res,tip
        nv=len(V);add=[];
        for ri,dd,sgn in((m-1,s.ddF,1),(0,s.ddR,-1)):
            tb=s.S.get('domeR') if sgn<0 else s.S.get('domeF')
            res,tip=dome_tab(ri,dd,sgn,tb) if tb else dome(ri,dd,sgn,ri*rn);i0=ri*rn
            rr=[ri*rn+np.arange(rn)]
            for q in res:
                rr.append(nv+np.arange(rn));nv+=rn;add.append(q)
            tipi=nv;nv+=1;add.append(tip)
            zz=[rings[ri][:,2]]+[q[:,2] for q in res]
            for a_,b_,za,zb in zip(rr[:-1],rr[1:],zz[:-1],zz[1:]):
                for j in range(rn):
                    j2=(j+1)%rn
                    f=(a_[j],b_[j],b_[j2],a_[j2]) if sgn>0 else (a_[j],a_[j2],b_[j2],b_[j])
                    F.append(f);k=j if j<n-1 else rn-1-j;mq=2 if (k<=2 and not s.S.get('capfull')) else 0   # capfull : bouts peints jusqu'en bas (face plate d'autocar)
                    if mq==2 and s.dkz and sgn<0 and rings[ri][0][0]<s.dkz[0] and (za[j]+za[j2]+zb[j]+zb[j2])/4>s.dkz[1]:mq=0
                    FM.append(mq)
            for j in range(rn):
                j2=(j+1)%rn;F.append((rr[-1][j],tipi,rr[-1][j2]) if sgn>0 else (rr[-1][j],rr[-1][j2],tipi));FM.append(0)
        V=np.concatenate([V]+add)
        # soudure des sommets confondus (poches de roue repliées), faces dégénérées supprimées
        key=np.round(V/1e-5).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
        V2=V[first];F2=[];M2=[]
        for f,mm in zip(F,FM):
            g=[int(inv[v]) for v in f];h=[]
            for v in g:
                if not h or h[-1]!=v:h.append(v)
            if len(h)>1 and h[0]==h[-1]:h.pop()
            if len(h)<3 or len(set(h))<3:continue
            F2.append(tuple(h));M2.append(mm)
        o=mesh_from('body',V2,F2,mats,M2)
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        if s.S.get('ttz') is not None and len(mats)>3:      # caisse deux tons : coupe nette à z=ttz, peinture au-dessus (pavillon, vitrage) dans le matériau 3
            tz_=s.S['ttz'];bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,tz_),plane_no=(0,0,1))
            for f in bm.faces:
                if f.material_index==0 and f.calc_center_median().z>tz_:f.material_index=3
        # vitres en retrait avec joint noir
        gf=[f for f in bm.faces if f.material_index==1]
        if gf and s.S.get('inset',True):
            r=bmesh.ops.inset_region(bm,faces=gf,thickness=s.S.get('gthick',.02),depth=-s.S.get('gdepth_in',.012),use_boundary=True,use_even_offset=True)
            for f in r['faces']:f.material_index=2
        bm.to_mesh(o.data);bm.free();o.data.update()
        for p in o.data.polygons:p.use_smooth=True
        return o

def subdiv_body(o):
    """XQ : caisse lissée par subdivision (Catmull-Clark) ; arêtes vives conservées par plis (bords de vitres, arêtes > 55°, lèvres d'ailes)"""
    bm=bmesh.new();bm.from_mesh(o.data);cr=bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    for e in bm.edges:
        lf=e.link_faces
        if len(lf)!=2:e[cr]=1.;continue
        if lf[0].material_index!=lf[1].material_index:e[cr]=1.
        elif e.calc_face_angle(0)>math.radians(55):e[cr]=.85
    bm.to_mesh(o.data);bm.free()
    m=o.modifiers.new('sub','SUBSURF');m.levels=m.render_levels=XQS;m.quality=3;m.uv_smooth='NONE'
    bpy.context.view_layer.objects.active=o
    with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='sub')
    for p in o.data.polygons:p.use_smooth=True

# ---------------------------------------------------------------- roues (rendu d'essai seulement : le jeu ajoute les siennes)
def rim_r32(x,y,r,wd,side,r0,dark):
    """jante alliage 18 pouces à 15 branches fines droites, creux sombre, disque et étrier bleu derrière"""
    AL=M('alloy',(.72,.73,.75),1,.28);yf=y+side*(wd/2-.028);yb=y+side*(wd/2-.11)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    bpy.ops.mesh.primitive_torus_add(major_radius=r0*.965,minor_radius=.014,major_segments=48,minor_segments=8,location=(x,yf+side*.004,r),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='rimlip';o.data.materials.append(AL)
    for p in o.data.polygons:p.use_smooth=True
    cyl('disc',r0*.62,.02,(x,yb,r),(math.pi/2,0,0),M('brake',(.25,.25,.26),1,.4),40)
    box('caliper',.16,.05,.07,(x+r0*.42,yb+side*.02,r+r0*.25),M('calip',(.02,.08,.5),0,.4),.01,(0,-.55,0),seg=1)
    rh=r0*.20;ro=r0*.955
    for k in range(15):
        a=2*math.pi*k/15;rm=(rh+ro)/2;ln=ro-rh
        box('spoke',ln,.024,.030,(x+math.cos(a)*rm,yf-side*.004,r+math.sin(a)*rm),AL,.007,(0,-a,0),seg=1)
    cyl('hubc',r0*.235,.03,(x,yf,r),(math.pi/2,0,0),AL,32);cyl('cap',r0*.12,.036,(x,yf,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),24)
def rim_cay(x,y,r,wd,side,r0,dark):
    """jante 21 pouces noire satinée à cinq branches en Y qui se dédoublent en deux fines branches à arête usinée, lèvre argentée, disque et étrier noirs"""
    BA=M('alloyb',(.022,.023,.027),.9,.36);SI=M('alloys',(.70,.71,.73),1,.22);yf=y+side*(wd/2-.03);yb=y+side*(wd/2-.12)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    bpy.ops.mesh.primitive_torus_add(major_radius=r0*.965,minor_radius=.011,major_segments=48,minor_segments=8,location=(x,yf+side*.004,r),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='rimlip';o.data.materials.append(SI)
    for p in o.data.polygons:p.use_smooth=True
    cyl('disc',r0*.72,.03,(x,yb,r),(math.pi/2,0,0),M('brakec',(.30,.30,.31),.6,.45),40)
    box('caliper',.20,.06,.09,(x+r0*.48,yb+side*.025,r+r0*.30),M('calipk',(.03,.03,.035),0,.4),.012,(0,-.56,0),seg=1)
    rh=r0*.20;rm=r0*.52;ro=r0*.955
    def seg_(p1,p2,wid,dep,mat,off=0.):
        ln=math.hypot(p2[0]-p1[0],p2[1]-p1[1]);ang=math.atan2(p2[1]-p1[1],p2[0]-p1[0])
        box('spoke',ln,dep,wid,((p1[0]+p2[0])/2,yf-side*(.006+off),(p1[1]+p2[1])/2),mat,.003,(0,-ang,0),seg=1)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;P=lambda aa,rr:(x+math.cos(aa)*rr,r+math.sin(aa)*rr)
        seg_(P(a,rh),P(a,rm),.040,.046,BA)
        for sg in(-1,1):
            a2=a+sg*.20;seg_(P(a,rm),P(a2,ro),.026,.046,BA);seg_(P(a,rm),P(a2,ro),.006,.050,SI,-.002)
    cyl('hubc',r0*.24,.035,(x,yf,r),(math.pi/2,0,0),BA,32);cyl('cap',r0*.12,.04,(x,yf+side*.004,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),24)
def rim_jl(x,y,r,wd,side,r0,dark):
    """jante alliage 17 pouces du Wrangler Rubicon JL : cinq larges branches usinées qui s'évasent vers le bord, creux peints
    gris foncé, cinq écrous, cache-moyeu noir"""
    AL=M('alloyf',(.70,.71,.73),.35,.3);PK=M('pocket',(.045,.045,.05),0,.55);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.035,r),(math.pi/2,0,0),PK,48)
    lathe('rimlip',[(r0*.80,0),(r0*.985,0),(r0*.985,-side*.03),(r0*.80,-side*.03),(r0*.80,0)],AL,(x,yf+side*.006,r),'y',48)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;ca,sa=math.cos(a),math.sin(a)
        P=[];rr=[(r0*.26,.026),(r0*.55,.03),(r0*.72,.042),(r0*.84,.058)]
        for rad,hw in rr:P.append((rad,hw))
        for rad,hw in reversed(rr):P.append((rad,-hw))
        Q=[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in P]
        prism_y('spoke',Q,yf-side*.032,yf+side*.004,AL)
    cyl('hubc',r0*.33,.03,(x,yf-side*.004,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2+math.pi/5;cyl('lug',.011,.02,(x+math.cos(a)*r0*.21,yf+side*.008,r+math.sin(a)*r0*.21),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),10)
    cyl('cap',r0*.13,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),24)
def ring_prism_y(name,outer,inner,y0,y1,mat):
    """couronne prismatique : bande entre deux contours (x,z) de même nombre de points, extrudée en y de y0 à y1"""
    n=len(outer);V=[(x,y0,z) for x,z in outer]+[(x,y1,z) for x,z in outer]+[(x,y0,z) for x,z in inner]+[(x,y1,z) for x,z in inner];F=[]
    for i in range(n):
        j=(i+1)%n;F+=[(i,j,n+j,n+i),(2*n+j,2*n+i,3*n+i,3*n+j),(n+i,n+j,3*n+j,3*n+i),(i,2*n+i,2*n+j,j)]
    return solid(name,V,F,mat)
def rim_hl(x,y,r,wd,side,r0,dark):
    """jante alliage 17 pouces du Hilux restylé : face sombre à six poches hexagonales cerclées d'un liseré usiné bronze, bague de bord usinée,
    six écrous, cache-moyeu sans logo"""
    AL=M('alloyh',(.05,.05,.055),.5,.42);MC=M('alloym',(.58,.45,.31),.85,.3);PK=M('pockh',(.012,.012,.014),0,.6);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.035,r),(math.pi/2,0,0),PK,48)
    cyl('face',r0*.93,.012,(x,yf-side*.002,r),(math.pi/2,0,0),AL,48)
    lathe('rimlip',[(r0*.93,0),(r0*.985,0),(r0*.985,-side*.03),(r0*.93,-side*.03),(r0*.93,0)],MC,(x,yf+side*.006,r),'y',48)
    F0=rpoly([(.33,-.09),(.58,-.24),(.80,-.345),(.91,-.17),(.91,.17),(.80,.345),(.58,.24),(.33,.09)],.04,3);cc=np.mean(np.array(F0),0)
    G0=[tuple(cc+.72*(np.array(p)-cc)) for p in F0]
    for k in range(6):
        a=2*math.pi*k/6+math.pi/6;ca,sa=math.cos(a),math.sin(a)
        T=lambda P:[(x+r0*(ca*u-sa*v),r+r0*(sa*u+ca*v)) for u,v in P]
        ring_prism_y('spoke',T(F0),T(G0),yf-side*.01,yf+side*.008,MC)
        prism_y('pocket',T(G0),yf-side*.01,yf+side*.0035,PK)
    cyl('hubc',r0*.30,.03,(x,yf-side*.004,r),(math.pi/2,0,0),AL,32)
    for k in range(6):
        a=2*math.pi*k/6;cyl('lug',.011,.02,(x+math.cos(a)*r0*.17,yf+side*.008,r+math.sin(a)*r0*.17),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),10)
    cyl('cap',r0*.12,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),24)
def rim_rd(x,y,r,wd,side,r0,dark):
    """jante alliage 20 pouces du Defender L663 (finition SE) : cinq branches droites plates qui s'élargissent vers le bord, creux sombres,
    voile légèrement concave, cinq écrous, cache-moyeu"""
    AL=M('alloyr',(.66,.67,.69),.7,.28);PK=M('pocket',(.045,.045,.05),0,.55);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.04,r),(math.pi/2,0,0),PK,48)
    lathe('rimlip',[(r0*.86,0),(r0*.985,0),(r0*.985,-side*.025),(r0*.86,-side*.025),(r0*.86,0)],AL,(x,yf+side*.006,r),'y',48)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;ca,sa=math.cos(a),math.sin(a)
        rr=[(r0*.24,.028),(r0*.50,.026),(r0*.72,.036),(r0*.90,.056)];P=[(u,v) for u,v in rr]+[(u,-v) for u,v in reversed(rr)]
        Q=[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in P]
        prism_y('spoke',Q,yf-side*.036,yf+side*.002,AL)
    cyl('hubc',r0*.30,.03,(x,yf-side*.006,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2+math.pi/5;cyl('lug',.011,.02,(x+math.cos(a)*r0*.19,yf+side*.006,r+math.sin(a)*r0*.19),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),10)
    cyl('cap',r0*.11,.03,(x,yf+side*.005,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),24)
def rim_tg(x,y,r,wd,side,r0,dark):
    """jante alliage 20 pouces du Kodiaq II (plan coté et photos) : cinq branches vrillées dans le même sens, chacune fourchue en Y vers la jante,
    faces usinées argent, flancs anthracite en retrait, creux sombres, lèvre usinée, cinq écrous, cache-moyeu sans marque"""
    AL=M('alloyt',(.74,.75,.77),.8,.25);GM=M('gunt',(.10,.105,.11),.7,.38);PK=M('pockett',(.02,.02,.022),0,.6);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.045,r),(math.pi/2,0,0),PK,48)
    lathe('rimlip',[(r0*.91,0),(r0*.985,0),(r0*.985,-side*.026),(r0*.91,-side*.026),(r0*.91,0)],AL,(x,yf+side*.006,r),'y',48)
    def arm(a0,da,t0,t1,w0,w1,mat,y0,y1):
        ts=np.linspace(t0,t1,5);C=[(x+r0*(.24+.68*t)*math.cos(a0+side*(.42*t**1.3+da*max(0.,t-t0)/(1-t0))),r+r0*(.24+.68*t)*math.sin(a0+side*(.42*t**1.3+da*max(0.,t-t0)/(1-t0)))) for t in ts]
        Lf=[];Rt=[]
        for i,t in enumerate(ts):
            a_=C[max(i-1,0)];b_=C[min(i+1,len(C)-1)];tx,tz=b_[0]-a_[0],b_[1]-a_[1];ln=math.hypot(tx,tz);nx,nz=-tz/ln,tx/ln;hw=w0+(w1-w0)*(t-t0)/(t1-t0)
            Lf.append((C[i][0]-nx*hw,C[i][1]-nz*hw));Rt.append((C[i][0]+nx*hw,C[i][1]+nz*hw))
        prism_y('spoke',Lf+Rt[::-1],yf+side*y0,yf+side*y1,mat)
    for k in range(5):
        a0=2*math.pi*k/5+math.pi/2
        arm(a0,0.,0.,.46,.022,.026,AL,-.034,.003);arm(a0,0.,0.,.46,.028,.032,GM,-.036,-.004)          # tronc : face usinée sur flanc anthracite
        for da in(-.30,.30):arm(a0,da,.42,1.,.010,.013,AL,-.034,.003);arm(a0,da,.42,1.,.015,.018,GM,-.036,-.004)   # fourche en Y vers la jante
    cyl('hubc',r0*.27,.03,(x,yf-side*.006,r),(math.pi/2,0,0),GM,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;cyl('lug',.011,.02,(x+math.cos(a)*r0*.18,yf+side*.006,r+math.sin(a)*r0*.18),(math.pi/2,0,0),AL,10)
    cyl('cap',r0*.10,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capm',(.05,.05,.055),.6,.3),24)
def rim_rv(x,y,r,wd,side,r0,dark):
    """jante forgée 23 pouces de l'Urus : dix branches fines en flèche (alternance de branches longues), faces diamantées argent sur fond noir brillant,
    creux sombres, lèvre usinée, disque carbone-céramique et étrier noir derrière, cache-moyeu sans marque"""
    AL=M('alloyu',(.78,.79,.81),.9,.2);BK=M('rimblku',(.02,.02,.022),.5,.25);PK=M('pocketu',(.015,.015,.017),0,.6);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.05,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.72,.02,(x,yf-side*.085,r),(math.pi/2,0,0),M('brakeu',(.18,.18,.19),.6,.45),40)
    box('caliper',.20,.05,.12,(x-r0*.45,yf-side*.075,r+r0*.38),M('calipu',(.04,.04,.045),.3,.4),.012,(0,.7,0),seg=1)
    lathe('rimlip',[(r0*.93,0),(r0*.985,0),(r0*.985,-side*.022),(r0*.93,-side*.022),(r0*.93,0)],AL,(x,yf+side*.006,r),'y',48)
    for k in range(10):
        a0=2*math.pi*k/10+math.pi/2;ts=(0,.33,.66,1.)
        C=[(x+r0*(.25+.68*t)*math.cos(a0),r+r0*(.25+.68*t)*math.sin(a0)) for t in ts]
        Lf=[];Rt=[];Lm=[];Rm=[]
        for i,t in enumerate(ts):
            ca,sa=math.cos(a0),math.sin(a0);nx,nz=-sa,ca;hw=.012+.030*t**1.6;hm=.004+.026*max(0,t-.35)**1.2
            Lf.append((C[i][0]+nx*hw,C[i][1]+nz*hw));Rt.append((C[i][0]-nx*hw,C[i][1]-nz*hw))
            Lm.append((C[i][0]+nx*hm,C[i][1]+nz*hm));Rm.append((C[i][0]-nx*hm,C[i][1]-nz*hm))
        prism_y('spoke',Lf+Rt[::-1],yf-side*.04,yf+side*.0,BK)
        prism_y('spoke',Lm[1:]+Rm[1:][::-1],yf-side*.005,yf+side*.004,AL)                     # face diamantée en flèche vers le bord
    cyl('hubc',r0*.28,.03,(x,yf-side*.006,r),(math.pi/2,0,0),BK,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;cyl('lug',.011,.02,(x+math.cos(a)*r0*.19,yf+side*.006,r+math.sin(a)*r0*.19),(math.pi/2,0,0),AL,10)
    cyl('cap',r0*.11,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capm',(.05,.05,.055),.6,.3),24)
RIMMV=[
 [(-0.1849,0.4147),(-0.1763,0.4067),(-0.1656,0.4104),(-0.0865,0.5279),(-0.2669,0.7958),(-0.2785,0.8002),(-0.2894,0.7862)],
 [(0.2892,0.7862),(0.2783,0.8002),(0.2667,0.7958),(0.0863,0.5279),(0.1654,0.4104),(0.1761,0.4067),(0.1847,0.4147)],
 [(-0.2736,0.8865),(-0.0622,0.5703),(-0.0517,0.5623),(-0.0376,0.5610),(0.0451,0.5610),(0.0601,0.5681),(0.2734,0.8865),(0.1382,0.9173),(-0.0001,0.9276),(-0.1384,0.9173)],
 [(-0.0386,0.4968),(-0.0541,0.4880),(-0.1084,0.3018),(-0.1030,0.2808),(-0.0332,0.2262),(0.0364,0.2274),(0.1013,0.2793),(0.1083,0.2907),(0.0568,0.4830),(0.0476,0.4937),(0.0362,0.4969)],
 [(-0.4515,-0.0476),(-0.4413,-0.0419),(-0.4416,-0.0305),(-0.5288,0.0811),(-0.8392,-0.0077),(-0.8471,-0.0174),(-0.8372,-0.0321)],
 [(-0.6583,0.5180),(-0.6751,0.5119),(-0.6743,0.4993),(-0.4754,0.2452),(-0.3393,0.2842),(-0.3324,0.2933),(-0.3373,0.3039)],
 [(-0.9277,0.0138),(-0.5582,0.1186),(-0.5477,0.1301),(-0.5200,0.2155),(-0.5233,0.2353),(-0.7587,0.5340),(-0.8298,0.4150),(-0.8823,0.2866),(-0.9152,0.1519)],
 [(-0.4845,0.1168),(-0.4809,0.0995),(-0.3206,-0.0097),(-0.2990,-0.0111),(-0.2255,0.0384),(-0.2051,0.1050),(-0.2346,0.1830),(-0.2431,0.1929),(-0.4419,0.2033),(-0.4549,0.1979),(-0.4614,0.1880)],
 [(-0.0943,-0.4440),(-0.0966,-0.4325),(-0.1075,-0.4293),(-0.2405,-0.4778),(-0.2520,-0.8002),(-0.2452,-0.8109),(-0.2282,-0.8060)],
 [(-0.6962,-0.4660),(-0.6956,-0.4837),(-0.6837,-0.4870),(-0.3803,-0.3763),(-0.3752,-0.2347),(-0.3817,-0.2254),(-0.3933,-0.2268)],
 [(-0.2999,-0.8779),(-0.2854,-0.4941),(-0.2931,-0.4806),(-0.3656,-0.4279),(-0.3856,-0.4249),(-0.7424,-0.5564),(-0.6512,-0.6608),(-0.5454,-0.7504),(-0.4274,-0.8234)],
 [(-0.2608,-0.4245),(-0.2432,-0.4265),(-0.0898,-0.3078),(-0.0818,-0.2877),(-0.1062,-0.2025),(-0.1633,-0.1625),(-0.2465,-0.1664),(-0.2586,-0.1715),(-0.3300,-0.3573),(-0.3288,-0.3714),(-0.3215,-0.3806)],
 [(0.3931,-0.2268),(0.3815,-0.2254),(0.3750,-0.2347),(0.3801,-0.3763),(0.6835,-0.4870),(0.6954,-0.4837),(0.6960,-0.4660)],
 [(0.2280,-0.8060),(0.2450,-0.8109),(0.2518,-0.8002),(0.2403,-0.4778),(0.1073,-0.4293),(0.0964,-0.4325),(0.0941,-0.4440)],
 [(0.7422,-0.5564),(0.3817,-0.4239),(0.3664,-0.4271),(0.2940,-0.4797),(0.2848,-0.4981),(0.2997,-0.8779),(0.4272,-0.8234),(0.5451,-0.7504),(0.6509,-0.6608)],
 [(0.3229,-0.3795),(0.3304,-0.3631),(0.2649,-0.1806),(0.2482,-0.1667),(0.1597,-0.1635),(0.1040,-0.2055),(0.0821,-0.2856),(0.0831,-0.2989),(0.2378,-0.4242),(0.2515,-0.4274),(0.2626,-0.4233)],
 [(0.3371,0.3039),(0.3322,0.2933),(0.3391,0.2842),(0.4752,0.2452),(0.6741,0.4993),(0.6749,0.5119),(0.6581,0.5180)],
 [(0.8370,-0.0321),(0.8469,-0.0174),(0.8390,-0.0077),(0.5286,0.0811),(0.4414,-0.0305),(0.4411,-0.0419),(0.4513,-0.0476)],
 [(0.7584,0.5340),(0.5211,0.2321),(0.5194,0.2166),(0.5470,0.1315),(0.5614,0.1172),(0.9274,0.0139),(0.9150,0.1520),(0.8821,0.2867),(0.8296,0.4150)],
 [(0.4605,0.1898),(0.4473,0.2021),(0.2538,0.1962),(0.2352,0.1845),(0.2048,0.1014),(0.2275,0.0355),(0.2971,-0.0103),(0.3098,-0.0133),(0.4768,0.0952),(0.4842,0.1072),(0.4837,0.1190)],
 [(0.5452,0.7505),(0.4529,0.8095),(0.3543,0.8573),(0.2318,0.3776),(0.2393,0.3556),(0.2676,0.3358),(0.2865,0.3367),(0.7057,0.6019),(0.6298,0.6809)],
 [(-0.6300,0.6809),(-0.7059,0.6019),(-0.2867,0.3367),(-0.2678,0.3358),(-0.2395,0.3556),(-0.2320,0.3776),(-0.3545,0.8573),(-0.4531,0.8095),(-0.5454,0.7505)],
 [(0.9098,-0.1806),(0.9248,-0.0721),(0.4298,-0.1039),(0.4143,-0.1136),(0.4030,-0.1457),(0.4026,-0.1579),(0.4094,-0.1692),(0.7905,-0.4853),(0.8422,-0.3886),(0.8822,-0.2866)],
 [(0.1092,-0.9212),(0.2171,-0.9019),(0.0339,-0.4409),(0.0198,-0.4292),(-0.0141,-0.4284),(-0.0258,-0.4317),(-0.0344,-0.4418),(-0.2173,-0.9019),(-0.1094,-0.9211),(-0.0001,-0.9276)],
 [(-0.8424,-0.3886),(-0.7907,-0.4853),(-0.4089,-0.1685),(-0.4021,-0.1508),(-0.4123,-0.1177),(-0.4312,-0.1038),(-0.9250,-0.0721),(-0.9100,-0.1806),(-0.8824,-0.2866)],
]
RIMMU={   # branches de la jante (plan coté de profil, relevées de la roue arrière et de la roue avant), (dx,dz) depuis le moyeu, en m
 'r':[[(-0.0054,0.0530),(-0.0094,0.0559),(-0.0144,0.0659),(-0.0444,0.1871),(-0.0559,0.2409),(-0.0584,0.2584),(-0.0584,0.2684),(-0.0557,0.2734),(-0.0491,0.2764),(-0.0366,0.2765),(-0.0179,0.2724),(-0.0088,0.2671),(-0.0014,0.2571),(0.0030,0.2484),(0.0076,0.2321),(0.0102,0.2109),(0.0102,0.1709),(0.0065,0.0971),(0.0011,0.0621),(-0.0016,0.0555)],[(0.0284,0.0458),(0.0266,0.0484),(0.0265,0.0571),(0.0294,0.0671),(0.0682,0.1634),(0.0956,0.2259),(0.1056,0.2446),(0.1109,0.2514),(0.1171,0.2540),(0.1259,0.2512),(0.1371,0.2421),(0.1436,0.2346),(0.1486,0.2259),(0.1502,0.2184),(0.1501,0.2046),(0.1435,0.1834),(0.1349,0.1684),(0.1134,0.1368),(0.0702,0.0834),(0.0412,0.0521),(0.0334,0.0468)],[(-0.0341,0.0401),(-0.0404,0.0394),(-0.0516,0.0453),(-0.1772,0.1521),(-0.1959,0.1709),(-0.2031,0.1809),(-0.2046,0.1884),(-0.2016,0.1952),(-0.1916,0.2024),(-0.1754,0.2089),(-0.1629,0.2090),(-0.1466,0.2035),(-0.1363,0.1971),(-0.1186,0.1796),(-0.1054,0.1625),(-0.0639,0.1009),(-0.0382,0.0584),(-0.0336,0.0459)],[(0.0508,0.0196),(0.0507,0.0259),(0.0596,0.0349),(0.1946,0.1185),(0.2296,0.1361),(0.2421,0.1376),(0.2485,0.1334),(0.2539,0.1109),(0.2536,0.0959),(0.2511,0.0896),(0.2427,0.0784),(0.2284,0.0669),(0.1984,0.0531),(0.1309,0.0331),(0.0696,0.0191),(0.0546,0.0178)],[(-0.0511,0.0109),(-0.0529,0.0083),(-0.0604,0.0056),(-0.0704,0.0053),(-0.2404,0.0191),(-0.2629,0.0231),(-0.2729,0.0269),(-0.2768,0.0309),(-0.2771,0.0396),(-0.2706,0.0559),(-0.2647,0.0646),(-0.2579,0.0711),(-0.2391,0.0776),(-0.2191,0.0776),(-0.1891,0.0711),(-0.1279,0.0498),(-0.0629,0.0224),(-0.0541,0.0165)],[(0.2789,-0.0429),(0.2711,-0.0604),(0.2596,-0.0731),(0.2509,-0.0768),(0.2384,-0.0796),(0.2234,-0.0796),(0.1921,-0.0731),(0.1121,-0.0444),(0.0846,-0.0331),(0.0634,-0.0225),(0.0553,-0.0166),(0.0530,-0.0129),(0.0556,-0.0091),(0.0609,-0.0074),(0.0834,-0.0073),(0.1884,-0.0149),(0.2496,-0.0211),(0.2684,-0.0251),(0.2750,-0.0279),(0.2789,-0.0329)],[(-0.2468,-0.1341),(-0.2509,-0.1204),(-0.2519,-0.0979),(-0.2422,-0.0816),(-0.2254,-0.0676),(-0.2041,-0.0576),(-0.1754,-0.0477),(-0.1066,-0.0289),(-0.0604,-0.0199),(-0.0504,-0.0199),(-0.0478,-0.0216),(-0.0491,-0.0281),(-0.0579,-0.0369),(-0.2029,-0.1256),(-0.2254,-0.1368),(-0.2341,-0.1396),(-0.2416,-0.1393)],[(0.2052,-0.1954),(0.2009,-0.1994),(0.1846,-0.2081),(0.1759,-0.2109),(0.1684,-0.2110),(0.1509,-0.2063),(0.1334,-0.1947),(0.1084,-0.1657),(0.0719,-0.1116),(0.0420,-0.0641),(0.0356,-0.0491),(0.0359,-0.0433),(0.0434,-0.0426),(0.0537,-0.0479),(0.1684,-0.1448),(0.1902,-0.1654),(0.2034,-0.1800),(0.2076,-0.1891)],[(-0.1216,-0.2538),(-0.1316,-0.2472),(-0.1379,-0.2410),(-0.1468,-0.2266),(-0.1484,-0.2204),(-0.1484,-0.2091),(-0.1429,-0.1886),(-0.1355,-0.1741),(-0.1235,-0.1554),(-0.0634,-0.0791),(-0.0391,-0.0536),(-0.0316,-0.0482),(-0.0266,-0.0475),(-0.0248,-0.0504),(-0.0249,-0.0604),(-0.0289,-0.0729),(-0.0879,-0.2159),(-0.1014,-0.2429),(-0.1079,-0.2519),(-0.1129,-0.2546)],[(0.0496,-0.2784),(0.0409,-0.2784),(0.0209,-0.2743),(0.0109,-0.2684),(0.0044,-0.2604),(-0.0007,-0.2504),(-0.0059,-0.2329),(-0.0085,-0.2066),(-0.0060,-0.1229),(-0.0009,-0.0716),(0.0019,-0.0604),(0.0059,-0.0550),(0.0086,-0.0554),(0.0121,-0.0588),(0.0174,-0.0704),(0.0499,-0.2029),(0.0601,-0.2566),(0.0601,-0.2704),(0.0571,-0.2756)]],
 'f':[[(-0.0051,0.0530),(-0.0103,0.0571),(-0.0153,0.0684),(-0.0453,0.1896),(-0.0581,0.2521),(-0.0581,0.2696),(-0.0551,0.2739),(-0.0488,0.2764),(-0.0288,0.2751),(-0.0188,0.2724),(-0.0101,0.2677),(-0.0048,0.2621),(0.0015,0.2509),(0.0051,0.2421),(0.0079,0.2296),(0.0093,0.2171),(0.0093,0.1546),(0.0054,0.0896),(0.0014,0.0646),(-0.0024,0.0546)],[(0.0277,0.0459),(0.0260,0.0484),(0.0256,0.0546),(0.0284,0.0659),(0.0698,0.1684),(0.0940,0.2234),(0.1034,0.2421),(0.1100,0.2509),(0.1149,0.2539),(0.1237,0.2523),(0.1337,0.2452),(0.1405,0.2384),(0.1464,0.2296),(0.1489,0.2234),(0.1492,0.2021),(0.1433,0.1846),(0.1364,0.1709),(0.1137,0.1380),(0.0680,0.0809),(0.0399,0.0516),(0.0324,0.0462)],[(-0.0338,0.0420),(-0.0363,0.0404),(-0.0401,0.0406),(-0.0529,0.0471),(-0.1701,0.1466),(-0.1944,0.1696),(-0.2016,0.1784),(-0.2056,0.1859),(-0.2053,0.1909),(-0.2031,0.1946),(-0.1938,0.2011),(-0.1776,0.2086),(-0.1626,0.2090),(-0.1451,0.2024),(-0.1313,0.1927),(-0.1038,0.1600),(-0.0435,0.0684),(-0.0361,0.0534),(-0.0333,0.0446)],[(0.0499,0.0199),(0.0510,0.0271),(0.0574,0.0336),(0.1899,0.1160),(0.2237,0.1337),(0.2337,0.1374),(0.2424,0.1376),(0.2477,0.1334),(0.2529,0.1159),(0.2527,0.0946),(0.2464,0.0834),(0.2399,0.0759),(0.2262,0.0656),(0.2112,0.0581),(0.1787,0.0469),(0.1162,0.0294),(0.0887,0.0229),(0.0599,0.0179),(0.0537,0.0179)],[(-0.0521,0.0109),(-0.0538,0.0082),(-0.0601,0.0056),(-0.0738,0.0053),(-0.2326,0.0179),(-0.2688,0.0244),(-0.2742,0.0271),(-0.2776,0.0307),(-0.2781,0.0384),(-0.2765,0.0446),(-0.2691,0.0596),(-0.2588,0.0711),(-0.2388,0.0776),(-0.2188,0.0776),(-0.2038,0.0749),(-0.1738,0.0661),(-0.0851,0.0324),(-0.0601,0.0199),(-0.0533,0.0146)],[(0.2792,-0.0404),(0.2714,-0.0591),(0.2624,-0.0706),(0.2462,-0.0781),(0.2362,-0.0797),(0.2237,-0.0796),(0.2074,-0.0769),(0.1762,-0.0681),(0.1149,-0.0456),(0.0662,-0.0243),(0.0587,-0.0197),(0.0533,-0.0129),(0.0549,-0.0098),(0.0599,-0.0074),(0.0837,-0.0073),(0.2287,-0.0186),(0.2687,-0.0252),(0.2776,-0.0304),(0.2792,-0.0341)],[(-0.2466,-0.1354),(-0.2518,-0.1154),(-0.2515,-0.0954),(-0.2413,-0.0804),(-0.2238,-0.0665),(-0.2113,-0.0602),(-0.1751,-0.0477),(-0.1163,-0.0314),(-0.0701,-0.0211),(-0.0526,-0.0198),(-0.0487,-0.0216),(-0.0487,-0.0266),(-0.0551,-0.0344),(-0.1463,-0.0919),(-0.1988,-0.1231),(-0.2288,-0.1381),(-0.2401,-0.1396)],[(0.2055,-0.1941),(0.2003,-0.1991),(0.1899,-0.2056),(0.1737,-0.2110),(0.1649,-0.2109),(0.1487,-0.2055),(0.1349,-0.1959),(0.1137,-0.1732),(0.0722,-0.1129),(0.0423,-0.0654),(0.0359,-0.0516),(0.0349,-0.0440),(0.0374,-0.0424),(0.0437,-0.0427),(0.0549,-0.0491),(0.1549,-0.1336),(0.1793,-0.1554),(0.2024,-0.1791),(0.2067,-0.1866)],[(-0.1238,-0.2530),(-0.1350,-0.2441),(-0.1419,-0.2366),(-0.1478,-0.2254),(-0.1481,-0.2041),(-0.1429,-0.1879),(-0.1238,-0.1550),(-0.0631,-0.0779),(-0.0413,-0.0548),(-0.0326,-0.0488),(-0.0266,-0.0479),(-0.0249,-0.0504),(-0.0245,-0.0566),(-0.0273,-0.0679),(-0.0898,-0.2191),(-0.1011,-0.2416),(-0.1082,-0.2516),(-0.1126,-0.2546),(-0.1188,-0.2546)],[(0.0487,-0.2784),(0.0399,-0.2784),(0.0249,-0.2756),(0.0099,-0.2684),(0.0034,-0.2591),(-0.0028,-0.2466),(-0.0068,-0.2291),(-0.0082,-0.2179),(-0.0082,-0.1591),(-0.0056,-0.1091),(-0.0006,-0.0691),(0.0028,-0.0579),(0.0062,-0.0549),(0.0112,-0.0575),(0.0164,-0.0679),(0.0489,-0.2004),(0.0593,-0.2541),(0.0592,-0.2716),(0.0562,-0.2756)]]}
def rim_mu(x,y,r,wd,side,r0,dark,RM=None):
    """jante 21 pouces à dix lames en turbine (plan coté de profil, roue arrière et roue avant relevées séparément) : lames satinées en relief sur un fond sombre,
    lèvre fine, tambour sombre, disque de frein, moyeu et cache-moyeu sans marque"""
    AL=M('alloymu',(.34,.35,.37),.9,.26);PK=M('pocketmu',(.006,.006,.008),0,.8);BD=M('brakemu',(.22,.20,.19),.65,.45);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.965,.02,(x,yf-side*.05,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.7,.02,(x,yf-side*.09,r),(math.pi/2,0,0),BD,40)
    lathe('rimlip',[(r0*.87,0),(r0*.985,0),(r0*.985,-side*.02),(r0*.87,-side*.02),(r0*.87,0)],AL,(x,yf+side*.006,r),'y',48)
    for P in (RM or RIMMU)['r' if x<0 else 'f']:prism_y('rimblade',[(x+a,r+b) for a,b in P],yf-side*.035,yf+side*.004,AL)
    cyl('hubc',r0*.59,.03,(x,yf-side*.012,r),(math.pi/2,0,0),PK,40);cyl('cap',r0*.2,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capmu',(.04,.04,.045),.6,.3),24)
def rim_face(name,outer,holes,y0,y1,mat,smooth=False):
    """disque percé : contour extérieur et trous (x,z), extrudé en y de y0 à y1 ; triangulation de Delaunay contrainte (trous retirés par parité)"""
    from mathutils.geometry import delaunay_2d_cdt
    polys=[outer]+list(holes);V=[];E=[];off=[]
    for P in polys:
        n=len(P);off.append(len(V));V+=[Vector((p[0],p[1])) for p in P];E+=[(off[-1]+i,off[-1]+(i+1)%n) for i in range(n)]
    ov,oe,of,ovm,oem,ofm=delaunay_2d_cdt(V,E,[],0,1e-7)
    def inside(P,q):
        c=False;n=len(P)
        for i in range(n):
            a=P[i];b=P[(i+1)%n]
            if (a[1]>q[1])!=(b[1]>q[1]) and q[0]<(b[0]-a[0])*(q[1]-a[1])/(b[1]-a[1])+a[0]:c=not c
        return c
    T=[]
    for f in of:
        q=((ov[f[0]].x+ov[f[1]].x+ov[f[2]].x)/3,(ov[f[0]].y+ov[f[1]].y+ov[f[2]].y)/3)
        if inside(outer,q) and not any(inside(h,q) for h in holes):T.append(tuple(f))
    n=len(ov);Vv=[(v.x,y0,v.y) for v in ov]+[(v.x,y1,v.y) for v in ov];F=[]
    for f in T:
        a,b,c=f;ax,az=ov[a].x,ov[a].y;bx,bz=ov[b].x,ov[b].y;cx_,cz_=ov[c].x,ov[c].y
        if (bx-ax)*(cz_-az)-(bz-az)*(cx_-ax)<0:b,c=c,b           # même orientation (x,z) pour toutes
        F.append((a+n,b+n,c+n) if y1>y0 else (a+n,c+n,b+n));F.append((a,c,b) if y1>y0 else (a,b,c))
    # parois : arêtes de contour (arêtes présentes dans une seule face retenue)
    cnt={}
    for f in T:
        for i in range(3):
            e=(f[i],f[(i+1)%3]);k=tuple(sorted(e));cnt.setdefault(k,[]).append(e)
    for k,es in cnt.items():
        if len(es)==1:
            a,b=es[0];ax,az=ov[a].x,ov[a].y;bx,bz=ov[b].x,ov[b].y
            F.append((a,b,b+n,a+n) if y1>y0 else (a,a+n,b+n,b))
    return solid(name,Vv,F,mat,smooth)
def rim_mv(x,y,r,wd,side,r0,dark):
    """jante 19 pouces de la Mustang GT S650 (de série, Y à dix branches) : face anthracite satinée relevée sur le plan coté (vingt-cinq ouvertures : cinq
    grands vides et cinq paires de fentes, cinq poches autour du moyeu), lèvre fine, tambour profond sombre, disque ventilé et étrier rouge derrière les
    branches (roue avant : côté arrière de la voiture ; roue arrière : côté avant), cinq écrous chromés, cache-moyeu noir sans marque"""
    SB=M('rimsbm',(.052,.050,.054),.75,.34);SL=M('rimlipm',(.10,.10,.105),.85,.25);PK=M('pocketm',(.006,.006,.008),0,.8)
    BL=M('calipm',(.55,.015,.012),.1,.28);DS=M('brakem',(.30,.21,.16),.65,.5);NT=M('nutm',(.62,.62,.64),.9,.25);yf=y+side*(wd/2-.03);R=r0*.985
    lathe('barrel',[(R,side*.003),(R,-side*.14)],dark,(x,yf,r),'y',48)                                      # tambour ouvert
    cyl('pocket',R,.01,(x,yf-side*.14,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.84,.02,(x,yf-side*.108,r),(math.pi/2,0,0),DS,48)
    cyl('hat',r0*.40,.03,(x,yf-side*.088,r),(math.pi/2,0,0),M('hatm',(.03,.03,.035),.4,.5),32)
    t0=(math.pi-.17) if x>0 else .17;A=[];B=[]                                                               # étrier : secteur d'arc entre r0*.52 et r0*.84
    for i in range(9):
        t=t0-.62+1.24*i/8;A.append((x+r0*.52*math.cos(t),r+r0*.52*math.sin(t)));B.append((x+r0*.84*math.cos(t),r+r0*.84*math.sin(t)))
    prism_y('caliper',A+B[::-1],yf-side*.092,yf-side*.052,BL,True)
    prism_y('calipbr',[(x+r0*.60*math.cos(t0-.70),r+r0*.60*math.sin(t0-.70)),(x+r0*.80*math.cos(t0-.70),r+r0*.80*math.sin(t0-.70)),(x+r0*.80*math.cos(t0+.70),r+r0*.80*math.sin(t0+.70)),(x+r0*.60*math.cos(t0+.70),r+r0*.60*math.sin(t0+.70))],yf-side*.100,yf-side*.092,BL)
    lathe('rimlip',[(R*.94,0),(R,0),(R,-side*.022),(R*.94,-side*.022),(R*.94,0)],SL,(x,yf+side*.006,r),'y',48)
    outer=[(x+R*.94*math.cos(2*math.pi*k/72),r+R*.94*math.sin(2*math.pi*k/72)) for k in range(72)]
    holes=[[(x+R*u,r+R*v) for u,v in P] for P in RIMMV]
    rim_face('spoke',outer,holes,yf-side*.034,yf+side*.002,SB)                                               # face : disque percé par les ouvertures du plan
    cyl('hubc',R*.107,.03,(x,yf+side*.003,r),(math.pi/2,0,0),M('capmv',(.012,.012,.014),.5,.35),32,.004,1)
    for k in range(5):
        a=math.pi/2+2*math.pi*k/5;cyl('lug',.0105,.02,(x+R*.19*math.cos(a),yf+side*.011,r+R*.19*math.sin(a)),(math.pi/2,0,0),NT,10,.003,1)
def rim_sd(x,y,r,wd,side,r0,dark):
    """jante 20 pouces de la Hellcat (2015-2023) : cinq larges branches plates noir satiné qui s'élargissent vers le bord, creux sombres, lèvre fine,
    cinq écrous apparents, disque et gros étrier rouge derrière (avant : en arrière de l'axe, arrière : en avant), cache-moyeu sans marque"""
    AL=M('alloysd',(.035,.035,.04),.6,.4);PK=M('pocketsd',(.01,.01,.012),0,.6);RD=M('calipsd',(.55,.02,.02),.1,.38);yf=y+side*(wd/2-.03);fr=x>0
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.05,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.78,.022,(x,yf-side*.085,r),(math.pi/2,0,0),M('brakesd',(.2,.2,.21),.8,.4),40)
    cw,ch,dx=((.09,.22,-.19) if fr else (.08,.16,.19))
    box('caliper',cw,.05,ch,(x+dx,yf-side*.075,r+.015),RD,.012,seg=1)
    lathe('rimlip',[(r0*.93,0),(r0*.985,0),(r0*.985,-side*.022),(r0*.93,-side*.022),(r0*.93,0)],AL,(x,yf+side*.006,r),'y',48)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;ca,sa=math.cos(a),math.sin(a)
        rr=[(r0*.20,.030),(r0*.45,.038),(r0*.70,.048),(r0*.93,.058)];P=[(u,v) for u,v in rr]+[(u,-v) for u,v in reversed(rr)]
        prism_y('spoke',[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in P],yf-side*.036,yf+side*.002,AL)
    cyl('hubc',r0*.27,.03,(x,yf-side*.006,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2+math.pi/5;cyl('lug',.011,.02,(x+math.cos(a)*r0*.19,yf+side*.006,r+math.sin(a)*r0*.19),(math.pi/2,0,0),M('lugsd',(.5,.5,.52),.9,.3),10)
    cyl('cap',r0*.10,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capm',(.05,.05,.055),.6,.3),24)
def rim_sp(x,y,r,wd,side,r0,dark):
    """jante 18 pouces de l'A110 (2017-2022) : cinq branches doubles (deux fines branches qui s'écartent du moyeu), fond sombre, bords usinés clairs, lèvre fine,
    cinq écrous, disque percé et étrier bleu derrière (avant : en arrière de l'axe, arrière : en avant), cache-moyeu sans marque"""
    AL=M('alloysp',(.34,.35,.38),.9,.26);PK=M('pocketsp',(.012,.012,.014),0,.6);BL=M('calipsp',(.02,.18,.80),.1,.36);yf=y+side*(wd/2-.03);fr=x>0
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.05,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.80,.024,(x,yf-side*.085,r),(math.pi/2,0,0),M('brakesp',(.24,.24,.25),.85,.35),40)
    cw,ch,dx=((.10,.24,-.19) if fr else (.09,.17,.19))
    box('caliper',cw,.05,ch,(x+dx,yf-side*.075,r+.015),BL,.012,seg=1)
    lathe('rimlip',[(r0*.93,0),(r0*.985,0),(r0*.985,-side*.022),(r0*.93,-side*.022),(r0*.93,0)],AL,(x,yf+side*.006,r),'y',48)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;ca,sa=math.cos(a),math.sin(a)
        rr=[(r0*.20,.030),(r0*.45,.046),(r0*.70,.064),(r0*.94,.082)];P=[(u,v) for u,v in rr]+[(u,-v) for u,v in reversed(rr)]
        prism_y('spoke',[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in P],yf-side*.036,yf+side*.002,AL)
        rs=[(r0*.34,.011),(r0*.60,.020),(r0*.88,.034)];Q=[(u,v) for u,v in rs]+[(u,-v) for u,v in reversed(rs)]
        prism_y('slot',[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in Q],yf+side*.0005,yf+side*.0045,PK)
    cyl('hubc',r0*.25,.03,(x,yf-side*.006,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2+math.pi/5;cyl('lug',.011,.02,(x+math.cos(a)*r0*.18,yf+side*.006,r+math.sin(a)*r0*.18),(math.pi/2,0,0),M('lugsp',(.5,.5,.52),.9,.3),10)
    cyl('cap',r0*.09,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capsp',(.05,.05,.055),.6,.3),24)
def rim_rr(x,y,r,wd,side,r0,dark):
    """jante alliage 21 pouces du Range Rover L460 (finition SE) : dix branches fines droites, légèrement élargies vers le bord, argent brillant,
    creux sombres, lèvre usinée, cinq écrous, cache-moyeu sans marque"""
    AL=M('alloyrr',(.74,.75,.77),.85,.22);PK=M('pocketrr',(.03,.03,.034),0,.6);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.93,.02,(x,yf-side*.045,r),(math.pi/2,0,0),PK,48)
    lathe('rimlip',[(r0*.92,0),(r0*.985,0),(r0*.985,-side*.026),(r0*.92,-side*.026),(r0*.92,0)],AL,(x,yf+side*.006,r),'y',48)
    for k in range(10):
        a=2*math.pi*k/10+math.pi/2;ca,sa=math.cos(a),math.sin(a)
        rr_=[(r0*.27,.016),(r0*.55,.015),(r0*.80,.019),(r0*.93,.026)];P=[(u,v) for u,v in rr_]+[(u,-v) for u,v in reversed(rr_)]
        prism_y('spoke',[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in P],yf-side*.034,yf+side*.003,AL)
    cyl('hubc',r0*.30,.03,(x,yf-side*.006,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;cyl('lug',.011,.02,(x+math.cos(a)*r0*.19,yf+side*.006,r+math.sin(a)*r0*.19),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),10)
    cyl('cap',r0*.12,.03,(x,yf+side*.006,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),24)
def rim_mk(x,y,r,wd,side,r0,dark):
    """jante alliage 18 pouces du Bronco (finition Outer Banks) : six branches fines qui s'élargissent vers le moyeu, entre six creux triangulaires
    très sombres à liseré usiné, voile gris anthracite, anneau extérieur usiné, six écrous, cache-moyeu noir"""
    AL=M('alloym',(.72,.73,.75),.5,.3);GM=M('gunm',(.20,.21,.22),.8,.35);PK=M('pocket',(.02,.02,.025),0,.6);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('face',r0*.93,.024,(x,yf-side*.012,r),(math.pi/2,0,0),GM,48)                 # voile anthracite (face visible en yf)
    dl=math.radians(20.8);ra,rb=r0*.50,r0*.90                                        # creux : sommet côté moyeu, base sur l'anneau
    base=[(ra,0.)]+[(rb*math.cos(t),rb*math.sin(t)) for t in(-dl,-dl/3,dl/3,dl)]
    cu=sum(p[0] for p in base)/len(base)
    for k in range(6):
        a=math.pi/2+math.pi/6+k*math.pi/3;ca,sa=math.cos(a),math.sin(a)
        for sc,mat,yo in((1.10,AL,.003),(1.0,PK,.006)):                               # liseré usiné puis fond sombre par-dessus
            Pk=[(cu+(p[0]-cu)*sc,p[1]*sc) for p in base]
            prism_y('spoke',[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in Pk],yf-side*.004,yf+side*yo,mat)
    lathe('rimlip',[(r0*.90,0),(r0*.985,0),(r0*.985,-side*.03),(r0*.90,-side*.03),(r0*.90,0)],AL,(x,yf+side*.009,r),'y',48)
    cyl('hubc',r0*.26,.03,(x,yf-side*.004,r),(math.pi/2,0,0),GM,32)
    for k in range(6):
        a=math.pi/2+math.pi/6+k*math.pi/3;cyl('lug',.011,.02,(x+math.cos(a)*r0*.29,yf+side*.006,r+math.sin(a)*r0*.29),(math.pi/2,0,0),AL,10)
    cyl('cap',r0*.12,.03,(x,yf+side*.008,r),(math.pi/2,0,0),M('capm',(.05,.05,.055),.6,.3),24)
def spare_mk(S,m,xr,zs,ws=None,rs=None):
    """roue de secours de hayon : même roue que les autres (pneu + jante 'mk') couchée, axe selon x, face vers l'arrière ; xr = face arrière (bout de la voiture)"""
    rs=rs or S['wr']*.99;ws=ws or S['ww']*.9;b4=set(bpy.data.objects)
    wheel(0.,0.,rs,ws,1,m['RB'],m['DK'],m['DK'],RK['mk'],'mk')                    # roue construite à l'origine (centre z = rs, face vers +y), puis couchée et posée
    T=Matrix.Translation((xr+ws/2,0,zs))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation((0,0,-rs))
    for o in list(bpy.data.objects):
        if o in b4:continue
        o.matrix_world=T@o.matrix_world;o.name='spare' if o.name.startswith('tyre') else 'sparec'
RIMML=[(-0.0716,0.2496),(-0.0640,0.2566),(-0.0520,0.2446),(-0.0406,0.2302),(-0.0323,0.2296),(-0.0241,0.2297),(-0.0161,0.2308),(-0.0081,0.2313),(0.0000,0.2314),(0.0081,0.2313),(0.0161,0.2308),(0.0241,0.2297),(0.0323,0.2296),(0.0406,0.2302),(0.0520,0.2446),(0.0640,0.2566),(0.0716,0.2496),(0.0619,0.2160),(0.0436,0.1748),(0.0307,0.1443),(0.0228,0.1293),(0.0166,0.1181),(0.0117,0.1115),(0.0075,0.1075),(0.0037,0.1058),(0.0000,0.1054),(-0.0037,0.1058),(-0.0075,0.1075),(-0.0117,0.1115),(-0.0166,0.1181),(-0.0228,0.1293),(-0.0307,0.1443),(-0.0436,0.1748),(-0.0619,0.2160)]   # fenêtre de jante relevée sur le plan coté (une des dix, axe vertical, repère roue (avant, haut), m)
def rim_ml(x,y,r,wd,side,r0,dark):
    """jante AMG 20 pouces du G 63 : dix branches droites entre dix ouvertures relevées sur le plan coté (fenêtre du plan répétée tous les 36°), bord clair, cache-moyeu lisse
    sans marque, creux sombres sur disque percé et étrier rouge derrière"""
    AL=M('alloyg',(.72,.73,.75),.85,.25);PK=M('pocketg',(.05,.05,.055),.5,.4);yf=y+side*(wd/2-.03);sk=r0/.285
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.94,.02,(x,yf-side*.045,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.70,.022,(x,yf-side*.085,r),(math.pi/2,0,0),M('brake',(.25,.25,.26),1,.4),48)
    box('caliper',.16,.05,.14,(x+r0*.45,yf-side*.082,r+r0*.32),M('calipr',(.55,.02,.02),0,.4),.01,(0,-.6,0),seg=1)
    lathe('rimlip',[(r0*.95,0),(r0*.985,0),(r0*.985,-side*.026),(r0*.95,-side*.026),(r0*.95,0)],AL,(x,yf+side*.006,r),'y',48)
    R_=r0*.985*.99;outer=[(x+R_*math.cos(2*math.pi*k/96),r+R_*math.sin(2*math.pi*k/96)) for k in range(96)];holes=[]
    for k in range(10):
        a=math.radians(36*k+(0.4 if False else 0));c,s_=math.cos(a),math.sin(a)
        holes.append([(x+sk*(u*c-v*s_),r+sk*(u*s_+v*c)) for u,v in RIMML])
    rim_face('spoke',outer,holes,yf-side*.040,yf+side*.002,AL)       # face : disque percé par les dix ouvertures du plan
    cyl('hubc',.144*sk,.03,(x,yf-side*.004,r),(math.pi/2,0,0),AL,48)                                    # plateau de moyeu (cercle R .144 du plan)
    cyl('cap',.105*sk,.034,(x,yf+side*.004,r),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),48)         # cache-moyeu lisse (R .105), sans marque
    lathe('rimlip',[(.2466*sk,0),(.2466*sk,side*.004),(.2566*sk,side*.004),(.2566*sk,0),(.2466*sk,0)],AL,(x,yf+side*.002,r),'y',72)      # anneau du bord des ouvertures (plan : R .248)
    lathe('rimlip',[(.328,-side*.006),(.328,side*.004),(.342,side*.004),(.342,-side*.006),(.328,-side*.006)],dark,(x,y+side*(wd/2-.003),r),'y',72)   # protège-jante du pneu (plan : R .335)
RIMX5=[[(0.1059,-0.2429),(0.0995,-0.2435),(0.0945,-0.2407),(0.0737,-0.2118),(0.0691,-0.2026),(0.0662,-0.1927),(0.0569,-0.104),(0.0579,-0.0973),(0.0601,-0.0925),(0.0644,-0.088),(0.0707,-0.0853),(0.0771,-0.0851),(0.0853,-0.0874),(0.1649,-0.1233),(0.1739,-0.1302),(0.1798,-0.1365),(0.2009,-0.1666),(0.201,-0.1706),(0.199,-0.1751),(0.1843,-0.1905),(0.1653,-0.2072),(0.1395,-0.2253)],[(-0.1983,-0.1756),(-0.2008,-0.1704),(-0.1998,-0.1642),(-0.1787,-0.1354),(-0.17,-0.1271),(-0.1628,-0.1223),(-0.0818,-0.0862),(-0.0747,-0.0849),(-0.0694,-0.0855),(-0.0638,-0.0883),(-0.0597,-0.0927),(-0.0573,-0.0987),(-0.0567,-0.1067),(-0.0664,-0.1947),(-0.0734,-0.2116),(-0.0964,-0.2423),(-0.1016,-0.2438),(-0.106,-0.2428),(-0.1243,-0.2339),(-0.146,-0.221),(-0.1713,-0.2021)],[(0.0574,0.2589),(0.0637,0.2546),(0.0654,0.2486),(0.0651,0.2148),(0.0607,0.1965),(0.0148,0.117),(0.0094,0.112),(0.0046,0.1098),(-0.0006,0.1092),(-0.0068,0.1107),(-0.0127,0.1149),(-0.0167,0.1199),(-0.0606,0.1968),(-0.0649,0.2147),(-0.0646,0.2524),(-0.0615,0.2568),(-0.0577,0.2588),(-0.0368,0.2626),(-0.0117,0.2649),(0.0262,0.2639)],[(-0.0915,-0.0759),(-0.0778,-0.0696),(-0.0641,-0.0585),(-0.0496,-0.0398),(-0.0457,-0.0318),(-0.044,-0.0241),(-0.0457,-0.0128),(-0.0526,-0.0034),(-0.0644,0.0035),(-0.0853,0.0096),(-0.1044,0.0107),(-0.1179,0.0081),(-0.2542,-0.0362),(-0.2589,-0.0398),(-0.2607,-0.0442),(-0.2569,-0.0648),(-0.2477,-0.0938),(-0.2387,-0.1149),(-0.2356,-0.1185),(-0.2314,-0.1202),(-0.2255,-0.1195)],[(-0.2283,0.1346),(-0.2235,0.1388),(-0.2176,0.1394),(-0.184,0.1283),(-0.168,0.1184),(-0.1065,0.0502),(-0.1037,0.0445),(-0.1028,0.0383),(-0.1043,0.0321),(-0.1072,0.0277),(-0.113,0.0234),(-0.1214,0.0206),(-0.2082,0.003),(-0.2274,0.0055),(-0.2603,0.017),(-0.2628,0.0202),(-0.2638,0.0251),(-0.2598,0.0523),(-0.2554,0.0707),(-0.2427,0.1064)],[(0.2639,0.0256),(0.2622,0.0188),(0.2576,0.0152),(0.2227,0.0043),(0.2056,0.0032),(0.1163,0.0221),(0.1094,0.0258),(0.1061,0.0293),(0.1035,0.035),(0.1031,0.0401),(0.1053,0.0478),(0.1081,0.0522),(0.1684,0.1186),(0.176,0.1241),(0.1856,0.1288),(0.2207,0.1395),(0.2252,0.138),(0.2292,0.1335),(0.241,0.1106),(0.2483,0.0931),(0.2576,0.0629)],[(0.0453,-0.0146),(0.0445,-0.0263),(0.0505,-0.041),(0.0655,-0.0596),(0.0722,-0.0656),(0.083,-0.0724),(0.2272,-0.12),(0.2341,-0.1195),(0.2386,-0.1155),(0.2504,-0.0872),(0.2596,-0.0542),(0.2608,-0.0435),(0.2587,-0.0392),(0.2552,-0.0365),(0.1175,0.0083),(0.1066,0.0105),(0.0899,0.0103),(0.0651,0.0037),(0.053,-0.0033),(0.0478,-0.0091)],[(0.126,0.2333),(0.1193,0.2344),(0.1137,0.2313),(0.0288,0.1145),(0.0236,0.1055),(0.0178,0.0865),(0.0167,0.0724),(0.0173,0.0579),(0.0191,0.0508),(0.0224,0.0443),(0.026,0.0401),(0.0319,0.0362),(0.0431,0.0338),(0.058,0.0363),(0.079,0.0448),(0.0935,0.0554),(0.1004,0.0632),(0.1853,0.1805),(0.1861,0.1858),(0.1847,0.1899),(0.1767,0.1977),(0.1507,0.2182)],[(-0.1005,0.0637),(-0.0883,0.0511),(-0.0731,0.042),(-0.0542,0.0353),(-0.0457,0.0339),(-0.0378,0.0343),(-0.027,0.0391),(-0.0222,0.0443),(-0.0191,0.0503),(-0.0165,0.0637),(-0.0171,0.0829),(-0.0205,0.0984),(-0.0286,0.1146),(-0.1128,0.2305),(-0.1168,0.2337),(-0.1225,0.2345),(-0.141,0.2245),(-0.1658,0.2068),(-0.1841,0.1905),(-0.1859,0.1837),(-0.1844,0.1792)],[(0.0441,-0.1105),(0.0423,-0.0955),(0.0347,-0.0768),(0.0227,-0.0595),(0.0163,-0.0533),(0.0095,-0.0493),(0.0035,-0.0476),(-0.0027,-0.0475),(-0.0139,-0.0518),(-0.0238,-0.0611),(-0.0353,-0.0782),(-0.041,-0.0915),(-0.0439,-0.1079),(-0.0439,-0.2535),(-0.0423,-0.258),(-0.0382,-0.2617),(-0.0115,-0.2647),(0.0128,-0.2646),(0.0366,-0.2623),(0.0401,-0.2607),(0.043,-0.2572),(0.0442,-0.2515)]]      # ouvertures de la jante du plan coté (vue de profil, roue avant, centre en (1.592,.3765)) : dix vides, en mètres autour du moyeu
def rim_x5(x,y,r,wd,side,r0,dark):
    """jante forgée 21/22 pouces noir satiné du X5 M : cinq doubles branches fines qui s'écartent du moyeu vers le bord, creux sombres, lèvre noire brillante,
    grand disque et étrier rouge derrière, cache-moyeu noir sans marque"""
    AL=M('alloyx',(.030,.030,.034),.7,.30);PK=M('pocketx',(.012,.012,.014),.3,.5);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('pocket',r0*.94,.02,(x,yf-side*.045,r),(math.pi/2,0,0),PK,48)
    cyl('disc',r0*.70,.022,(x,yf-side*.085,r),(math.pi/2,0,0),M('brake',(.25,.25,.26),1,.4),48)
    box('caliper',.17,.05,.15,(x+r0*.45,yf-side*.082,r+r0*.32),M('calipx',(.55,.02,.02),0,.4),.01,(0,-.6,0),seg=1)
    lathe('rimlip',[(r0*.93,0),(r0*.985,0),(r0*.985,-side*.026),(r0*.93,-side*.026),(r0*.93,0)],AL,(x,yf+side*.006,r),'y',48)
    R_=r0*.985*.99;outer=[(x+R_*math.cos(2*math.pi*k/96),r+R_*math.sin(2*math.pi*k/96)) for k in range(96)]
    rim_face('spoke',outer,[[(x+u,r+v) for u,v in P] for P in RIMX5],yf-side*.040,yf+side*.002,AL)       # face : disque percé par les dix ouvertures du plan (cinq doubles branches)
    cyl('hubc',r0*.26,.03,(x,yf-side*.006,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2+math.pi/5;cyl('lug',.011,.02,(x+math.cos(a)*r0*.19,yf+side*.006,r+math.sin(a)*r0*.19),(math.pi/2,0,0),M('capm',(.12,.12,.13),.6,.3),10)
    cyl('cap',r0*.11,.03,(x,yf+side*.005,r),(math.pi/2,0,0),M('capx',(.02,.02,.022),.5,.4),24)
def rim_ax(x,y,r,wd,side,r0,dark):
    """jante alliage 16 pouces de l'AX : 6 doubles branches en V à faces usinées argent sur fond noir, lèvre noire, moyeu noir à 6 écrous"""
    AL=M('alloy',(.72,.73,.75),1,.28);BK=M('rimblk',(.018,.018,.02),.4,.42);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    bpy.ops.mesh.primitive_torus_add(major_radius=r0*.955,minor_radius=.016,major_segments=48,minor_segments=8,location=(x,yf+side*.004,r),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='rimlip';o.data.materials.append(BK)
    for p in o.data.polygons:p.use_smooth=True
    cyl('rimface',r0*.93,.02,(x,yf-side*.035,r),(math.pi/2,0,0),BK,40)
    rh=r0*.27;ro=r0*.93
    for k in range(6):
        a=2*math.pi*k/6+math.pi/12
        for da in(-.16,.16):
            p0=(math.cos(a)*rh,math.sin(a)*rh);p1=(math.cos(a+da)*ro,math.sin(a+da)*ro);ln=math.hypot(p1[0]-p0[0],p1[1]-p0[1]);an=math.atan2(p1[1]-p0[1],p1[0]-p0[0])
            cx,cz=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2
            box('spoke',ln,.034,.044,(x+cx,yf-side*.012,r+cz),BK,.008,(0,-an,0),seg=1)
            box('spoke',ln*.96,.008,.026,(x+cx,yf+side*.006,r+cz),AL,.003,(0,-an,0),seg=1)
    cyl('hubc',r0*.31,.04,(x,yf,r),(math.pi/2,0,0),BK,32);cyl('cap',r0*.13,.05,(x,yf,r),(math.pi/2,0,0),M('capm',(.03,.03,.032),.5,.35),24)
    for k in range(6):
        a=2*math.pi*k/6;cyl('nut',.011,.05,(x+math.cos(a)*r0*.21,yf+side*.004,r+math.sin(a)*r0*.21),(math.pi/2,0,0),AL,8)
def rim_rc(x,y,r,wd,side,r0,dark):
    """jante 20/21 pouces de la Carrera S (sans marque) : dix rayons fins en Y (tige qui se sépare en deux bras vers l'anneau extérieur, vingt attaches régulières),
    gris platine satiné, anneau et lèvre polie, fond de jante profond sombre, disque percé et étrier rouge visibles derrière les rayons, cinq écrous, cache-moyeu sans marque"""
    AL=M('alloyc',(.30,.31,.33),.75,.36);LP=M('liprc',(.80,.81,.83),.95,.14);PK=M('pocketc',(.012,.012,.014),0,.6);yf=y+side*(wd/2-.03);sg=-1. if x>0 else 1.
    cyl('barrel',r0*.985,wd*.5,(x,yf-side*.2,r),(math.pi/2,0,0),dark,48)                                                             # fond de jante profond (face externe 13 cm derrière la face des rayons)
    cyl('disc',r0*.72,.022,(x,yf-side*.085,r),(math.pi/2,0,0),M('brakec',(.58,.59,.61),.45,.38),48)
    cyl('discbell',r0*.30,.05,(x,yf-side*.10,r),(math.pi/2,0,0),PK,32)
    box('caliper',.10,.05,.20,(x+sg*r0*.50,yf-side*.078,r+r0*.04),M('calipc',(.62,.02,.02),0,.35),.012,(0,0,0),seg=1)
    lathe('rimlip',[(r0*.94,0),(r0*.985,0),(r0*.985,-side*.018),(r0*.94,-side*.018),(r0*.94,0)],LP,(x,yf+side*.006,r),'y',48)
    lathe('rimring',[(r0*.86,0),(r0*.94,0),(r0*.94,-side*.032),(r0*.86,-side*.032),(r0*.86,0)],AL,(x,yf+side*.002,r),'y',48)
    for k in range(10):
        a0=2*math.pi*k/10+math.pi/2;ca,sa=math.cos(a0),math.sin(a0)
        st=[(r0*.22,.014),(r0*.44,.0105),(r0*.64,.009)];P=[(u,v) for u,v in st]+[(u,-v) for u,v in reversed(st)]               # tige
        prism_y('spoke',[(x+ca*u-sa*v,r+sa*u+ca*v) for u,v in P],yf-side*.034,yf+side*.002,AL)
        for s2 in(-1,1):                                                                                                          # deux bras écartés de 10 degrés au bord
            C=[];ts=(0,.5,1.)
            for t in ts:
                rad=r0*(.60+.30*t);ang=a0+s2*math.radians(10)*t**1.1;C.append((x+rad*math.cos(ang),r+rad*math.sin(ang)))
            Lf=[];Rt=[]
            for i,t in enumerate(ts):
                a_=C[max(i-1,0)];b_=C[min(i+1,len(C)-1)];tx,tz=b_[0]-a_[0],b_[1]-a_[1];ln=math.hypot(tx,tz);nx,nz=-tz/ln,tx/ln;hw=.0085-.0025*t
                Lf.append((C[i][0]+nx*hw,C[i][1]+nz*hw));Rt.append((C[i][0]-nx*hw,C[i][1]-nz*hw))
            prism_y('spoke',Lf+Rt[::-1],yf-side*.034,yf+side*.002,AL)
    cyl('hubc',r0*.27,.03,(x,yf-side*.019,r),(math.pi/2,0,0),AL,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;cyl('lug',.010,.012,(x+math.cos(a)*r0*.215,yf-side*.002,r+math.sin(a)*r0*.215),(math.pi/2,0,0),LP,10)
    cyl('cap',r0*.115,.02,(x,yf-side*.004,r),(math.pi/2,0,0),M('capm',(.05,.05,.055),.6,.3),24)
def wheel(x,y,r,wd,side,TM,RM,dark,rk=.6,style=None,cf=1.,cr=None):
    seg=48;c=(cr or min(.08,r*.2))*cf;r0=r*rk;prof=[(r0,-wd/2,0)]      # cf : facteur du rayon d'épaule du pneu, cr : rayon d'épaule absolu (plan coté : épaule plus carrée)
    for i in range(6):a=-math.pi/2+i/5*math.pi/2;prof.append((r-c+math.cos(a)*c,-wd/2+c+math.sin(a)*c,.3*(i+1)/6))
    for i in range(6):a=i/5*math.pi/2;prof.append((r-c+math.cos(a)*c,wd/2-c+math.sin(a)*c,.65+.3*i/6))
    prof.append((r0,wd/2,1));V=[];F=[];UV=[]
    for i in range(seg+1):
        a=i/seg*2*math.pi
        for rho,yy,v in prof:V.append((x+math.cos(a)*rho,y+yy*side,r+math.sin(a)*rho));UV.append((i/seg,v))
    n=len(prof)
    for i in range(seg):
        for j in range(n-1):
            a=i*n+j;b=(i+1)*n+j;F.append((a,b,b+1,a+1) if side>0 else (a,a+1,b+1,b))
    me=bpy.data.meshes.new('tyre');me.from_pydata(V,[],F);uvl=me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth=True
        for li in p.loop_indices:uvl.data[li].uv=UV[me.loops[li].vertex_index]
    o=link(bpy.data.objects.new('tyre',me));me.materials.append(TM)
    if style=='r32':return rim_r32(x,y,r,wd,side,r0,dark)
    if style=='cay':return rim_cay(x,y,r,wd,side,r0,dark)
    if style=='jl':return rim_jl(x,y,r,wd,side,r0,dark)
    if style=='hl':return rim_hl(x,y,r,wd,side,r0,dark)
    if style=='rd':return rim_rd(x,y,r,wd,side,r0,dark)
    if style=='tg':return rim_tg(x,y,r,wd,side,r0,dark)
    if style=='rv':return rim_rv(x,y,r,wd,side,r0,dark)
    if style=='mv':return rim_mv(x,y,r,wd,side,r0,dark)
    if style=='mu':return rim_mu(x,y,r,wd,side,r0,dark)
    if style=='my':return rim_mu(x,y,r,wd,side,r0,dark,RIMMY)
    if style=='sd':return rim_sd(x,y,r,wd,side,r0,dark)
    if style=='sp':return rim_sp(x,y,r,wd,side,r0,dark)
    if style=='mk':return rim_mk(x,y,r,wd,side,r0,dark)
    if style=='dt':return rim_dt(x,y,r,wd,side,r0,dark)
    if style=='rr':return rim_rr(x,y,r,wd,side,r0,dark)
    if style=='ml':return rim_ml(x,y,r,wd,side,r0,dark)
    if style=='trk':return rim_trk(x,y,r,wd,side,r0,dark,abs(x)>0 and x<0)
    if style=='f6':return rim_trk(x,y,r,wd,side,r0,dark,x<0,n=10,alu=True)
    if style=='c10':return rim_trk(x,y,r,wd,side,r0,dark,x<0,n=10)
    if style=='x5':return rim_x5(x,y,r,wd,side,r0,dark)
    if style=='ax':return rim_ax(x,y,r,wd,side,r0,dark)
    if style=='rc':return rim_rc(x,y,r,wd,side,r0,dark)
    if style=='dp':return rim_dp(x,y,r,wd,side,r0,dark)
    if style=='ct':return rim_ct(x,y,r,wd,side,r0,dark)
    if style=='ik':return rim_ik(x,y,r,wd,side,r0,dark)
    bpy.ops.mesh.primitive_circle_add(vertices=40,radius=r0*1.0,fill_type='NGON',location=(x,y+side*(wd/2-.035),r),rotation=(-side*math.pi/2,0,0));d=bpy.context.object
    me=d.data;uvl=me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            co=me.vertices[me.loops[li].vertex_index].co;uvl.data[li].uv=(co.x/(2*r0)+.5,co.y/(2*r0)+.5)
    me.materials.append(RM);cyl('barrel',r0*.97,wd*.45,(x,y,r),(math.pi/2,0,0),dark,32)

GAME={'x4':dict(wb=2.73,cgF=0.423,wr=0.389,ww=0.265),'jp':dict(wb=2.46,cgF=0.4403,wr=0.415,ww=0.285),'rd':dict(wb=3.022,cgF=0.4494,wr=0.407,ww=0.255),'pk':dict(wb=3.085,cgF=0.4562,wr=0.388,ww=0.265),
 'rc':dict(wb=2.45,cgF=0.48,wr=0.355,ww=0.27),'sd':dict(wb=2.946,cgF=0.479,wr=0.364,ww=0.28),'ht':dict(wb=2.517,cgF=0.52,wr=0.318,ww=0.225),'wg':dict(wb=2.65,cgF=0.4443,wr=0.31,ww=0.185),
 'tr':dict(wb=3.8,cgF=.4145,wr=.394,ww=.245,dual=.285),'dp':dict(wb=4.3,cgF=0.4157,wr=0.527,ww=0.28,tandem=1,dual=.31),'tw':dict(wb=4.013,cgF=.397,wr=.527,ww=.28,dual=.33),'bs':dict(wb=4.6,cgF=.3152,wr=.453,ww=.21,dual=.27),
 'mv':dict(wb=2.719,cgF=0.4741,wr=0.343,ww=0.255),'ml':dict(wb=2.89,cgF=0.4709,wr=0.392,ww=0.275),'ct':dict(wb=4.41,cgF=.4643,wr=.527,ww=.28,tandem=1,dual=.31),
 'sp':dict(wb=2.419,cgF=0.513,wr=0.316,ww=0.22),'mk':dict(wb=2.949,cgF=0.4742,wr=0.407,ww=0.265),'mx':dict(wb=4.075,cgF=.3399,wr=.56,ww=.32,tandem=1,tsp=1.35,dual=.36),
 'cy':dict(wb=2.895,cgF=0.5,wr=0.377,ww=0.33),'rv':dict(wb=3.003,cgF=0.5018,wr=0.393,ww=0.30),'tg':dict(wb=2.791,cgF=0.4798,wr=0.359,ww=0.235),
 'x3':dict(wb=2.972,cgF=0.465,wr=0.3765,ww=0.285),'rr':dict(wb=2.997,cgF=0.4368,wr=0.408,ww=0.285),'dt':dict(wb=2.657,cgF=0.5053,wr=0.358,ww=0.215),
 'mu':dict(wb=2.962,cgF=0.4884,wr=0.351,ww=0.245),
 'my':dict(wb=2.902,cgF=0.4861,wr=0.3744,ww=0.26)}
TRSCAN=os.environ.get('TRSCAN')=='1'   # tr : configuration de la photo de profil (D 10, empattement 3,50 m, longueur 7,14 m) pour la planche de contrôle
if TRSCAN:GAME['tr']=dict(GAME['tr'],wb=3.5,cgF=round(1-(7.14/2-1.325)/3.5,4))
TWSCAN=os.environ.get('TWSCAN')=='1'   # tw : configuration de la photo de profil (F-650 cabine simple, empattement 260 po = 6,604 m, sans carrosserie de dépannage) pour la planche de contrôle
TW_L=6.29;TW_FO=.725
MXSCAN=os.environ.get('MXSCAN')=='1'   # mx : configuration des photos (C 8x4 : essieux 2,0 + 2,3 + 1,35 m, toupie 9 m³) pour les planches de contrôle
MX_L=8.18;MX_FO=1.40
if MXSCAN:GAME['mx']=dict(GAME['mx'],wb=4.975,ax2=2.0,cgF=round(1-((MX_L+.9)/2-MX_FO)/4.975,4))
if TWSCAN:GAME['tw']=dict(GAME['tw'],wb=6.604,cgF=round(1-((TW_L+6.604-4.013)/2-TW_FO)/6.604,4))
RK={'rc': 0.78, 'sp': 0.77, 'sd': 0.73, 'ht': 0.72, 'wg': 0.58, 'mv': 0.7, 'x4': 0.55, 'jp': 0.52, 'rd': 0.65, 'pk': 0.56, 'ml': 0.727, 'mk': 0.592, 'cy': 0.75, 'rv': 0.775, 'tg': 0.71, 'x3': 0.73, 'rr': 0.69, 'dt': 0.64, 'mu': 0.8333, 'my': 0.777, 'tr': 0.56, 'ct': 0.56, 'dp': 0.56, 'mx': 0.52, 'tw': 0.54, 'bs': 0.56}
def X(S,u):LL=S.get('loftL',S['L']);return S.get('loftX',0)-LL/2+u*LL
ux=X
def U(S,x):LL=S.get('loftL',S['L']);return (x-(S.get('loftX',0)-LL/2))/LL

# ---------------------------------------------------------------- assemblage d'un véhicule
def build(S):
    sc=reset();random.seed(3)
    L,W=S['L'],S['W'];G=GAME[S['id']]
    PA=paint_mat(S['col']);GL=M('glass',(.015,.02,.025),0,.03,coat=0);TR=M('trim',(.012,.012,.013),0,.55);CH=M('chrome',(.9,.9,.92),1,.08)
    LH=lamp_mat('lamp',f'{TEX}/lamp_head.jpg',1.2);LT=lamp_mat('tail',f'{TEX}/lamp_tail.jpg',.9);LO=M('ind',(1,.45,.05),0,.2,emit=(1,.45,.05),es=.6)
    DK=M('dark',(.02,.02,.02),0,.7);RB=M('rubber',(.03,.03,.03),0,.8)
    TM=img_mat('tyre',f'{TEX}/tire_a.jpg',f'{TEX}/tire_n.jpg',.9,0,1.2);RM=img_mat('rim',f'{TEX}/rim_a.jpg',f'{TEX}/rim_n.jpg',.35,.8,1.)
    _PLID[0]=S['id'];S['wb']=G['wb'];S['wr']=G['wr'];S['ww']=G['ww'];a=G['wb']*(1-G['cgF']);xf=a;xr=a-G['wb']
    ts=G.get('tsp',1.4)/2   # tsp : entraxe du tandem arrière (1,40 m par défaut) ; ax2 : second essieu directeur (scan 8x4)
    axles=[xf]+([xf-G['ax2']] if G.get('ax2') else [])+([xr+ts,xr-ts] if G.get('tandem') else [xr]);S['nf']=nf=2 if G.get('ax2') else 1;S['xr']=xr;S['xf']=xf;S['axles']=axles;wr=S['wr'];ww=S['ww'];hw=S['W']/2
    S['wy']=S.get('wy0') or hw-.42*ww      # wy0 : voie réelle du modèle copié (facultatif)
    if S.get('track'):   # voie réelle (m) : une valeur, ou (avant, arrière) ; le jeu prend la moyenne
        tk=S['track'];tk=tuple(tk) if isinstance(tk,(tuple,list)) else (tk,tk)
        S['wyA']=[v/2 for v in tk];S['wy']=sum(S['wyA'])/2
    S['inner']=S.get('inner0') or S['wy']-ww/2-.06
    if G.get('dual') and S.get('dualwell'):S['inner']=min((S['wyA'][min(k,1)] if S.get('wyA') else S['wy'])-(G['dual']/2 if k>0 else 0)-ww/2-.06 for k in range(len(axles)))   # roues jumelées : paroi intérieure des passages de roue derrière la roue intérieure
    tk=S['id'] in('tr','dp','tw','bs','ct','mx');S['arches']=[(x,wr+S.get('archgx',.075 if tk else .05),2*wr+S.get('archgz',.085 if tk else .05)) for x in axles]
    if S.get('archx'):S['arches']=[(x,wr+gx,2*wr+gz) for x,(gx,gz) in zip(axles,S['archx'])]   # passages de roue différents avant/arrière
    H=Hull(S);S['H']=H
    # fonctions en u (comme avant) pour l'intérieur, les métadonnées et les détails
    S['F']=dict(top=lambda u:float(H.top(X(S,u))),belt=lambda u:float(H.belt(X(S,u))),bot=lambda u:float(H.bot(X(S,u))),wid=lambda u:float(H.wid(X(S,u))))
    body=H.build([PA,GL,TR]+([M('box',S['col2'],0,.36,coat=.8)] if S.get('col2') else []));S['body']=body
    if S.get('hullfix'):S['hullfix'](body)      # retouche locale de la caisse (avant la subdivision)
    if XQX and XQS>0:subdiv_body(body)
    if not EXPORT:
        for k,x in enumerate(axles):
            wy=S['wyA'][0 if k<nf else 1] if S.get('wyA') else S['wy'];wd_=ww
            if S.get('wva'):wy,wd_=S['wva'][0 if k<nf else 1]      # wva : (voie/2, largeur du pneu) visuels par essieu, relevés sur le plan coté (le jeu garde wy et ww)
            for side in(1,-1):
                if G.get('dual') and k>=nf:
                    for o_ in(1,-1):wheel(x,side*(wy+o_*G['dual']/2),wr,wd_,side*o_ if o_<0 else side,TM,RM,DK,float(os.environ.get('RIMK') or RK[S['id']]),S.get('rim'),S.get('tyrec',1.),S.get('tcr'))
                else:wheel(x,side*wy,wr,wd_,side,TM,RM,DK,float(os.environ.get('RIMK') or RK[S['id']]),S.get('rim'),S.get('tyrec',1.),S.get('tcr'))
    mm=dict(PA=PA,GL=GL,TR=TR,CH=CH,LH=LH,LT=LT,LO=LO,DK=DK,RB=RB)
    for f in S.get('extras',[]):f(S,mm)
    finish(S,mm)
    cd=bpy.data.cameras.new('c');cd.lens=50;cam=link(bpy.data.objects.new('c',cd));sc.camera=cam
    dist=max(L,3.5)*1.45+2.2;ang=math.radians(S.get('cam',38))
    cam.location=(math.cos(ang)*dist,-math.sin(ang)*dist,S.get('camh',1.55));tgt=Vector((L*.03,0,S.get('tz',.7)))
    cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
    return sc,cam,tgt,dist

# ---------------------------------------------------------------- requêtes sur la caisse (lancer de rayons) : les détails épousent la forme
def rtop(S,x,y=0.,z0=6.):
    ok,loc,n,i=S['body'].ray_cast(Vector((x,y,z0)),Vector((0,0,-1)));return loc.z if ok else None
def rside(S,x,z,side=1,obj=None):
    ok,loc,n,i=(obj or S['body']).ray_cast(Vector((x,side*5,z)),Vector((0,-side,0)));return side*loc.y if ok else None
def rfront(S,y,z,fwd=1):
    ok,loc,n,i=S['body'].ray_cast(Vector((fwd*9,y,z)),Vector((-fwd,0,0)));return fwd*loc.x if ok else None

# ---------------------------------------------------------------- bibliothèque de détails (épousent la caisse par lancer de rayons)
def solid(name,V,F,mat,smooth=True):
    o=mesh_from(name,V,F,[mat] if mat else None,None,smooth)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free();o.data.update();return o
def sweep(name,P,N,prof,mat,caps=True,w=None):
    """balaye un profil fermé [(d,dz)] le long d'un chemin P (n,3) ; N (n,2) = normale sortante dans le plan xy ;
    w (n,) : facteur 0..1 de la saillie (d>0), à 0 le profil se cache à 4 mm sous la surface (extrémités fondues dans la caisse)"""
    P=np.asarray(P,float);N=np.asarray(N,float);n=len(P);M=len(prof);V=[]
    for i in range(n):
        for d,dz in prof:
            if w is not None and d>-.004:d=(d+.004)*w[i]-.004
            V.append((P[i,0]+N[i,0]*d,P[i,1]+N[i,1]*d,P[i,2]+dz))
    F=[]
    for i in range(n-1):
        for j in range(M):F.append((i*M+j,(i+1)*M+j,(i+1)*M+(j+1)%M,i*M+(j+1)%M))
    if caps:F.append(tuple(range(M-1,-1,-1)));F.append(tuple((n-1)*M+j for j in range(M)))
    return solid(name,V,F,mat)
def loft_rings(name,rings,mat,caps=True,smooth=True):
    R=[np.asarray(r,float) for r in rings];M=len(R[0]);V=np.concatenate(R);F=[]
    for i in range(len(R)-1):
        for j in range(M):F.append((i*M+j,(i+1)*M+j,(i+1)*M+(j+1)%M,i*M+(j+1)%M))
    if caps:F.append(tuple(range(M-1,-1,-1)));F.append(tuple((len(R)-1)*M+j for j in range(M)))
    return solid(name,V,F,mat,smooth)
def lathe(name,prof,mat,c,axis='x',seg=20,closed=None,yaw=0.):
    seg=int(seg*QM)
    """surface de révolution : prof [(rayon,décalage axial)] autour de l'axe passant par c ; ouverte -> normales orientées côté extérieur du 1er segment"""
    V=[];F=[];n=len(prof)
    for i in range(seg):
        ph=2*math.pi*i/seg;cs,sn=math.cos(ph),math.sin(ph)
        for r,a in prof:
            if axis=='x':V.append((c[0]+a,c[1]+r*cs,c[2]+r*sn))
            elif axis=='y':V.append((c[0]+r*cs,c[1]+a,c[2]+r*sn))
            else:V.append((c[0]+r*cs,c[1]+r*sn,c[2]+a))
    for i in range(seg):
        for j in range(n-1):F.append((i*n+j,((i+1)%seg)*n+j,((i+1)%seg)*n+j+1,i*n+j+1))
    if closed is None:closed=abs(prof[0][0]-prof[-1][0])<1e-9 and abs(prof[0][1]-prof[-1][1])<1e-9
    ry=math.radians(yaw);cy_,sy_=math.cos(ry),math.sin(ry);rot=lambda W:[(c[0]+(x-c[0])*cy_-(y-c[1])*sy_,c[1]+(x-c[0])*sy_+(y-c[1])*cy_,z) for x,y,z in W] if yaw else W   # yaw (degrés) : tout le solide pivote autour de la verticale passant par c
    if closed:return solid(name,rot(V),F,mat)
    # orientation : la normale de la 1re face doit s'éloigner de l'axe
    Vn=np.array(V);f=F[0];nn=np.cross(Vn[f[1]]-Vn[f[0]],Vn[f[2]]-Vn[f[1]]);cen=Vn[list(f)].mean(0);rad=cen-np.array(c,float)
    ax={'x':0,'y':1,'z':2}[axis];rad[ax]=0
    if np.dot(nn,rad)<0:F=[tuple(reversed(q)) for q in F]
    return mesh_from(name,rot(V),F,[mat] if mat else None,None,True)
def planuv(o,axis=0,sub=None):
    """projection plane le long de l'axe (UV 0..1 sur l'emprise) : disques d'optiques"""
    me=o.data
    if not me.uv_layers:me.uv_layers.new()
    uv=me.uv_layers.active;a,b=[i for i in range(3) if i!=axis];co=[v.co for v in me.vertices]
    mn=[min(c[k] for c in co) for k in(a,b)];mx=[max(c[k] for c in co) for k in(a,b)]
    for p in me.polygons:
        for li in p.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co;u=(c[a]-mn[0])/max(1e-6,mx[0]-mn[0]);v=(c[b]-mn[1])/max(1e-6,mx[1]-mn[1])
            if sub:u=sub[0]+u*(sub[2]-sub[0]);v=sub[1]+v*(sub[3]-sub[1])
            uv.data[li].uv=(u,v)
def lens_round(name,x,y,z,r,depth,mat,fwd=1,v=20):
    """disque d'optique d'axe x (face visible vers fwd) : UV planes pour la texture de phare ou de feu"""
    me=bpy.data.meshes.new(name);V=[];F=[];n=int(v*QM)
    for k in(0,1):
        for i in range(n):
            ph=2*math.pi*i/n;V.append((x-fwd*depth*k,y+r*math.cos(ph),z+r*math.sin(ph)))
    V.append((x,y,z));V.append((x-fwd*depth,y,z))
    for i in range(n):
        j=(i+1)%n;F.append((i,j,n+j,n+i));F.append((2*n,j,i) if fwd>0 else (2*n,i,j));F.append((2*n+1,n+i,n+j) if fwd>0 else (2*n+1,n+j,n+i))
    o=solid(name,V,F,mat);planuv(o,0);return o
def lens_rect(name,xs,y,z,w,h,depth,mat,fwd=1,sub=None,bev=.006,proud=.008):
    """optique rectangulaire (bloc mince) : face visible vers fwd, qui dépasse de proud de la surface xs ; UV 0..1"""
    o=box(name,depth,w,h,(xs+fwd*(proud-depth/2),y,z),mat,bev,seg=1);boxuv(o,sub);return o
def ring_tube(name,x,y,z,r,w,mat,fwd=1,seg=20,depth=.03):
    """bague d'optique : anneau de largeur w et de profondeur depth (axe x), ouverture r ; fwd = sens de la face"""
    prof=[(r+w,0),(r+w*.7,depth*.9),(r+w*.2,depth),(r-.002,depth*.9),(r-.002,-depth*.2),(r+w,-depth*.2)]
    return lathe(name,[(a,fwd*b) for a,b in prof]+[(prof[0][0],fwd*prof[0][1])],mat,(x,y,z),'x',seg)
def surf(S,y,z,fwd=1):
    """x réel de la face avant (fwd=1) ou arrière (fwd=-1) de la caisse en (y,z) ; None si rien"""
    x=rfront(S,y,z,fwd);return None if x is None else fwd*x
def flat_hw(S,z,fwd=1,drop=.03,step=.02):
    """demi-largeur de la partie plane de la face avant/arrière à la hauteur z (la surface ne recule pas de plus de drop)"""
    x0=surf(S,0,z,fwd);y=0.
    if x0 is None:return .5
    while y<S['W']/2:
        x=surf(S,y+step,z,fwd)
        if x is None or abs(x-x0)>drop:break
        y+=step
    return y
def face_z(S,y,fwd=1,drop=.03,step=.02):
    """plage de hauteurs (zlo,zhi) où la face avant/arrière est plane à l'abscisse latérale y"""
    zs=[];ps=[];z=.1
    while z<4.5:
        x=rfront(S,y,z,fwd)
        if x is not None:zs.append(z);ps.append(x)
        z+=step
    if not zs:return .3,1.
    pm=max(ps);mid=[i for i,p in enumerate(ps) if p>=pm-.006];i0=mid[len(mid)//2];lo=hi=i0
    while lo>0 and ps[lo-1]>=pm-drop and abs(zs[lo-1]-zs[lo]-(-step))<1e-6:lo-=1
    while hi<len(zs)-1 and ps[hi+1]>=pm-drop and abs(zs[hi+1]-zs[hi]-step)<1e-6:hi+=1
    return zs[lo],zs[hi]
def fit_lamp(S,y,z,hw,hh,fwd,ymin=0.,gap=.012):
    """cale une optique de demi-dimensions (hw,hh) centrée en (y,z) dans la partie plane de la face (hauteur et largeur) ;
    ymin = bord intérieur minimal (calandre). Retourne (y,z,hw)"""
    for _ in range(3):
        zlo,zhi=face_z(S,y,fwd)
        if zhi-zlo>2*hh+2*gap:z=min(max(z,zlo+hh+gap),zhi-hh-gap)
        else:z=(zlo+zhi)/2
        lim=min(flat_hw(S,z+d,fwd) for d in(-hh,0,hh))-gap
        if y+hw>lim:y=lim-hw
        if y-hw<ymin:
            y=ymin+hw
            if y+hw>lim:hw=max((lim-ymin)/2,.03);y=ymin+hw
    return y,z,hw
def fit_y(S,y,half,z,fwd):
    lim=flat_hw(S,z,fwd)-.012
    return min(y,max(half+.04,lim-half))
def lamp_round(S,m,y,z,r,fwd=1,rim=.02,depth=.04,name='lamp',mat=None,bez=None,pair=True,ymin=0.):
    """optique ronde dans sa bague (paire symétrique), calée dans la partie plane de la face"""
    y,z,hw=fit_lamp(S,y,z,r+rim,r+rim,fwd,ymin);r=min(r,hw-rim)
    for sd in((1,-1) if pair else (1,)):
        xs=surf(S,sd*y,z,fwd)
        if xs is None:continue
        ring_tube('bezel',xs+fwd*.006,sd*y,z,r,rim,bez or m['CH'],fwd,24,depth)
        lens_round(name,xs+fwd*.012,sd*y,z,r,.03,mat or m['LH'],fwd,24)
def lamp_rect(S,m,y,z,w,h,fwd=1,depth=.03,name='lamp',mat=None,rim=.014,pair=True,hous=None,sub=None,fit=True,ymin=0.):
    """optique rectangulaire dans un boîtier sombre (paire symétrique), calée dans la partie plane de la face"""
    if fit:
        y,z,hw=fit_lamp(S,y,z,w/2+rim,h/2+rim,fwd,ymin);w=min(w,2*(hw-rim))
    for sd in((1,-1) if pair else (1,)):
        xs=surf(S,sd*y,z,fwd)
        if xs is None:continue
        box('bezel',depth*1.5,w+2*rim,h+2*rim,(xs+fwd*(.004-depth*.75),sd*y,z),hous or m['TR'],.006,seg=1)
        lens_rect(name,xs,sd*y,z,w,h,depth,mat or (m['LH'] if fwd>0 else m['LT']),fwd,sub,.006,.01)
def exhaust(x,y,z,r,ln,mat,mat_in,fwd=-1,name='exh'):
    """tube d'échappement creux (surface de révolution ouverte au bout), axe x"""
    prof=[(r,0),(r,fwd*ln),(r*.78,fwd*ln),(r*.78,fwd*ln*.35)]
    return lathe(name,prof,mat,(x,y,z),'x',16)
def contour(S,z,end='f',off=.0,stop=None,n=26,phim=88,xc=.4):
    n=int(n*QM)
    """contour de la caisse à la hauteur z autour du bout avant ('f') ou arrière ('r') : points P (n,3) du côté -y au côté +y, normales N (n,2)"""
    L=S['L'];sg=1 if end=='f' else -1;Cx=sg*(L/2-xc);body=S['body'];pts=[]
    for k in range(n):
        ph=math.radians(-phim+2*phim*k/(n-1));d=Vector((sg*math.cos(ph),math.sin(ph),0))
        ok,loc,nor,i=body.ray_cast(Vector((Cx,0,z)),d)
        if ok:pts.append((loc.x,loc.y,d.x,d.y))
    stop=stop if stop is not None else sg*(L/2-.9)
    for sd in(-1,1):
        x=pts[0 if sd<0 else -1][0];line=[]
        while (x-stop)*sg>0.03 and len(line)<8:
            x-=sg*.045;y=rside(S,x,z,sd)
            if y is None:break
            line.append((x,sd*y,0,sd))
        if sd<0:pts=line[::-1]+pts
        else:pts=pts+line
    P=np.array([(p[0],p[1],z) for p in pts]);N=np.array([(p[2],p[3]) for p in pts],float);N/=np.maximum(1e-9,np.linalg.norm(N,axis=1,keepdims=True))
    for _ in range(2):N=(N+np.roll(N,1,0)*.5+np.roll(N,-1,0)*.5);N[0]=N[1];N[-1]=N[-2];N/=np.linalg.norm(N,axis=1,keepdims=True)
    P[:,:2]+=N*off;return P,N
def bumper_swept(S,name,z,prof,mat,end='f',stop=None,off=.0,taper=None,**kw):
    """pare-chocs enveloppant : profil balayé le long du contour du bout de la caisse, avec retours sur les flancs jusqu'à x=stop ;
    taper=(y0,y1) : saillie entière jusqu'à |y|=y0, ramenée à zéro en |y|=y1 (la pièce se fond dans la caisse au lieu de finir en aile)"""
    P,N=contour(S,z,end,off,stop,**kw)
    if taper:
        y0,y1=taper;t=np.clip((y1-np.abs(P[:,1]))/max(1e-6,y1-y0),0.,1.);return sweep(name,P,N,prof,mat,w=t*t*(3-2*t))
    return sweep(name,P,N,prof,mat)
def sharp_edges(o,ang=38.):
    """arêtes vives : les arêtes dont l'angle dièdre dépasse ang degrés ne sont plus lissées (pièces à arêtes franches : lames, rebords, becquets)"""
    bm=bmesh.new();bm.from_mesh(o.data)
    for e in bm.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(ang):e.smooth=False
    bm.to_mesh(o.data);bm.free();o.data.update();return o
def skin_loft(S,name,mat,prof,end='f',n=44,taper=None,ye=None,ang=38.,zmap=None):
    """pièce de pare-chocs conforme : profil fermé [(d,z)] (z absolu, d = saillie horizontale par rapport à la caisse à CETTE hauteur, d<-.004 = sous la peau)
    appliqué sur le contour de la caisse relevé à la hauteur de chaque sommet du profil (n lancers de rayons parallèles à l'axe, de y=-ye à y=+ye, plus serrés vers les bouts) ;
    taper=(y0,y1) : saillie entière jusqu'à |y|=y0, ramenée à zéro en |y|=y1 (la pièce se fond dans la caisse, sans aile ni marche) ;
    zmap(y,z) : hauteur réelle du sommet de profil de hauteur nominale z à l'abscisse latérale y (bord supérieur qui suit un dessin) ; le contour est relevé à cette hauteur-là"""
    sg=1 if end=='f' else -1;body=S['body'];n=int(n*QM)
    ye=ye or ((taper[1]+.04) if taper else .9);uu=np.linspace(-1,1,n);ys=ye*(.5*uu+.5*np.sin(uu*np.pi/2))     # échantillons plus serrés vers les bouts (angles)
    M=len(prof);C=[]
    for d0,z0 in prof:
        pts=[]
        for y in ys:
            za=float(zmap(float(y),z0)) if zmap else z0
            ok,loc,nor,i=body.ray_cast(Vector((sg*9.,float(y),za)),Vector((-sg,0,0)));pts.append((loc.x,float(y),za) if ok else None)
        xc=pts[n//2][0] if pts[n//2] is not None else None
        if xc is not None:pts=[p if (p is not None and abs(p[0]-xc)<.6) else None for p in pts]   # un rayon rasant qui rate l'angle et touche le flanc loin en avant n'est pas le contour du bouclier
        idx=[k for k,p in enumerate(pts) if p is not None]
        if len(idx)<3:return None
        for k in range(n):
            if pts[k] is None:pts[k]=pts[min(idx,key=lambda j:abs(j-k))]
        Q=np.array(pts,float);P=Q[:,:2];T=np.gradient(P,axis=0);N=np.stack([T[:,1],-T[:,0]],1)*sg;N/=np.maximum(1e-9,np.linalg.norm(N,axis=1,keepdims=True))
        for _ in range(2):N=N+np.roll(N,1,0)*.5+np.roll(N,-1,0)*.5;N[0]=N[1];N[-1]=N[-2];N/=np.maximum(1e-9,np.linalg.norm(N,axis=1,keepdims=True))
        C.append((Q,N))
    V=[]
    for i in range(n):
        for j,(d,z) in enumerate(prof):
            Q,N=C[j]
            if taper and d>-.004:
                t=min(1.,max(0.,(taper[1]-abs(Q[i,1]))/max(1e-6,taper[1]-taper[0])));d=(d+.004)*t*t*(3-2*t)-.004
            V.append((Q[i,0]+N[i,0]*d,Q[i,1]+N[i,1]*d,Q[i,2]))
    F=[]
    for i in range(n-1):
        for j in range(M):F.append((i*M+j,(i+1)*M+j,(i+1)*M+(j+1)%M,i*M+(j+1)%M))
    F.append(tuple(range(M-1,-1,-1)));F.append(tuple((n-1)*M+j for j in range(M)))
    o=solid(name,V,F,mat);return sharp_edges(o,ang) if ang else o
BLADE=[(-.012,-.058),(.03,-.062),(.05,-.046),(.056,-.01),(.056,.012),(.05,.046),(.03,.062),(-.012,.058)]
def plate(S,name,x,y,z,fwd=1,w=.36,h=.14,mat=None,frame=None):
    """plaque d'immatriculation (verticale, face vers fwd) sur un cadre noir"""
    o=box(name,.012,w+.02,h+.02,(x,y,z),frame,0,seg=1);o2=box(name,.014,w,h,(x+fwd*.002,y,z),mat,0,seg=1);return o,o2
def mirror_unit(S,m,x,yb,z,side,mat,sz=1.,gap=.05,bw=None,ch=None,ln=None,yo=None,ex=2.6,rg=None,yc0=None):
    """rétroviseur : coque lofée (rectangle arrondi), glace sombre côté conducteur (vers l'arrière), bras ; objets 'mir' et 'arm' par côté
    (bw, ch, ln : demi-largeur, demi-hauteur et longueur de la coque, yo : demi-largeur hors tout visée, le bras comble l'écart)"""
    b=bw or .085*sz;c=ch or .058*sz;d=ln or .095*sz
    if yo is not None:gap=max(0.,yo-2*b-yb)
    yc=yc0 if yc0 is not None else yb+gap+b;rings=[]
    for dx,sc in(rg or((0,.97),(.25,1.0),(.58,.92),(.86,.68),(1.0,.36))):
        r=[]
        for i in range(12):
            t=2*math.pi*i/12;ct,st=math.cos(t),math.sin(t);e=2/ex
            r.append((x+dx*d,side*(yc+b*sc*np.sign(ct)*abs(ct)**e),z+c*sc*np.sign(st)*abs(st)**e))
        rings.append(r)
    sh=loft_rings('mir',rings,mat);gl=box('mir',.01*sz,b*1.7,c*1.55,(x-.004*sz,side*yc,z),m['DK'],0,seg=1)
    arm=box('arm',(.3*d if ln else .05*sz),gap+b*.6,.02*sz,(x+(.3*d if ln else .05*sz)*.4,side*(yb+(gap+b*.6)/2-.01),z-c*.55),mat,.006,seg=1)
    return sh,gl,arm
def mirror_swept(S,m,side,mat,T,G,ex=2.6,n=24,proud=.003,name='mir'):
    """rétroviseur à coque balayée vers l'arrière : sections en rectangle arrondi dans des plans y=const.
    T = [(y,x arrière,x avant,z bas,z haut)] (relevé du plan coté, vues de dessus et arrière), G = [(y,z bas,z haut)] contour de la glace vue de l'arrière ;
    la glace est posée sur la face arrière inclinée de la coque (x(y,z) calculé sur les sections)"""
    ex=float(ex);e=2./ex;rings=[]
    for y,xr,xf,zb,zt in T:
        cx,hx,cz,hz=(xr+xf)/2,(xf-xr)/2,(zb+zt)/2,(zt-zb)/2;r=[]
        for i in range(n):
            t=2*math.pi*i/n;ct,st=math.cos(t),math.sin(t)
            r.append((cx+hx*np.sign(ct)*abs(ct)**e,side*y,cz+hz*np.sign(st)*abs(st)**e))
        rings.append(r)
    sh=loft_rings(name,rings,mat)
    Y=np.array([t[0] for t in T]);CX=np.array([(t[1]+t[2])/2 for t in T]);HX=np.array([(t[2]-t[1])/2 for t in T]);CZ=np.array([(t[3]+t[4])/2 for t in T]);HZ=np.array([(t[4]-t[3])/2 for t in T])
    def xrear(y,z):
        cx,hx,cz,hz=[float(np.interp(y,Y,A)) for A in(CX,HX,CZ,HZ)];u=min(abs(z-cz)/hz,.999)
        return cx-hx*(1-u**ex)**(1/ex)
    V=[];F=[];nz=9;G=sorted(G)
    for y,zl,zh in G:
        for k in range(nz):
            z=zl+(zh-zl)*k/(nz-1);V.append((xrear(y,z)-proud,side*y,z))
    for j in range(len(G)-1):
        for k in range(nz-1):F.append((j*nz+k,(j+1)*nz+k,(j+1)*nz+k+1,j*nz+k+1))
    Vn=np.array(V);f=F[0];nn=np.cross(Vn[f[1]]-Vn[f[0]],Vn[f[2]]-Vn[f[1]])
    if nn[0]>0:F=[tuple(q[::-1]) for q in F]
    gl=mesh_from(name,V,F,[m['DK']],None,True)
    return sh,gl
def mirror_foot(S,side,mat,x0,x1,R,ex=3.,n=20,name='arm'):
    """pied de rétroviseur : bloc à sections en rectangle arrondi (plans y=const) entre le flanc de la porte et la coque du rétroviseur ;
    R = [(y,z bas,z haut,fraction de la largeur en x)] du pied enfoncé dans la porte (plus bas, plus étroit : coins arrondis en vue de dessus) au bout enfoncé dans la coque"""
    cx,hx=(x0+x1)/2,(x1-x0)/2;e=2./ex;rings=[]
    for y,z0,z1,fx in R:
        cz,hz=(z0+z1)/2,(z1-z0)/2;r=[]
        for i in range(n):
            t=2*math.pi*i/n;ct,st=math.cos(t),math.sin(t)
            r.append((cx+hx*fx*np.sign(ct)*abs(ct)**e,side*y,cz+hz*np.sign(st)*abs(st)**e))
        rings.append(r)
    return loft_rings(name,rings,mat)
def mirror_sweep(S,m,side,mat,st,ex=2.2,n=16,gl=None):
    """rétroviseur lofté le long de y : st = [(y, xc, a, zc, c)] sections superelliptiques (demi-axes a en x et c en z, exposant 2/ex) dans les plans y = cte,
    relevées sur les silhouettes de face et de dessus du plan coté ; glace sombre sur l'arête arrière (gl = (y centre, demi-largeur, demi-hauteur, pente dx/dy de l'arête arrière))"""
    e=2/ex;rings=[]
    for y,xc,a,zc,c in st:
        r=[]
        for i in range(n):
            t=2*math.pi*i/n;ct,sn=math.cos(t),math.sin(t)
            r.append((xc+a*np.sign(ct)*abs(ct)**e,side*y,zc+c*np.sign(sn)*abs(sn)**e))
        rings.append(r)
    sh=loft_rings('mir',rings,mat)
    if gl:
        yg,wg,hg,sl=gl;k=np.interp(yg,[q[0] for q in st],list(range(len(st))));i0=int(min(max(math.floor(k),0),len(st)-2));f=k-i0
        xc=st[i0][1]+(st[i0+1][1]-st[i0][1])*f;a=st[i0][2]+(st[i0+1][2]-st[i0][2])*f;zc=st[i0][3]+(st[i0+1][3]-st[i0][3])*f
        box('mir',.008,2*wg,2*hg,(xc-a+.004,side*yg,zc),m['DK'],0,rot=(0,0,side*math.atan(-sl)),seg=1)
    return sh
def handle(S,x,z,side,mat,ln=.13):
    y=rside(S,x,z,side)
    if y is None:return None
    return box('hdl',ln,.016,.026,(x,side*(y+.006),z),mat,.008,seg=1)
def flap_fuel(S,x,z,side,mat,r=.05):
    y=rside(S,x,z,side)
    if y is None:return None
    return cyl('fuel',r,.012,(x,side*(y+.002),z),(math.pi/2,0,0),mat,16)
def wipers(S,m,n=2,xw=None,span=.4,zoff=.0):
    """essuie-glaces posés sur le pare-brise (lancers de rayons)"""
    scr=sorted(S['screens'],key=lambda ab:ab[0])[-1];xb=X(S,scr[1])-.07 if xw is None else xw
    for i in range(n):
        yy=(-.22+i*.44)*(1 if n>1 else 0)*span/.4 if n>1 else 0
        z=rtop(S,xb,yy);zz=rtop(S,xb-.2,yy)
        if z is None:continue
        ang=math.atan2(zz-z,-.2) if zz is not None else 0
        box('wiper',.012,span,.012,(xb,yy,z+.012),m['TR'],0,(0,-ang,0),seg=1)
def sweepf(name,P,A,B,prof,mat,caps=True):
    """balaye un profil fermé [(u,v)] le long de P (n,3) avec repère local (A,B) (n,3) : point = P + A*u + B*v"""
    P=np.asarray(P,float);A=np.asarray(A,float);B=np.asarray(B,float);n=len(P);M=len(prof);V=[]
    for i in range(n):
        for u,v in prof:V.append(tuple(P[i]+A[i]*u+B[i]*v))
    F=[]
    for i in range(n-1):
        for j in range(M):F.append((i*M+j,(i+1)*M+j,(i+1)*M+(j+1)%M,i*M+(j+1)%M))
    if caps:F.append(tuple(range(M-1,-1,-1)));F.append(tuple((n-1)*M+j for j in range(M)))
    return solid(name,V,F,mat)
FLARE=[(-.012,-.004),(.014,-.004),(.028,.012),(.028,.05),(.014,.066),(-.012,.064)]
def arch_trim(S,name,xa,side,mat,prof=None,sc=1.,n=22,a0=-4,a1=184,dz=0.,obj=None,zb=None,R=None,zat=None):
    n=int(n*QM)
    """moulure d'arche de roue : suit le contour elliptique du passage de roue (surface de l'objet obj, par défaut la caisse)"""
    ar=[a for a in S['arches'] if abs(a[0]-xa)<1e-6]
    R=R or ar[0][1];zat=zat or ar[0][2];zb=float(S['H'].bot(xa)) if zb is None else zb;h0=zat-zb
    P=[];A=[];B=[]
    for k in range(n+1):
        a=math.radians(a0+(a1-a0)*k/n);px=xa+R*math.cos(a);pz=zb+h0*math.sin(a)+dz
        y=rside(S,px,pz,side,obj)
        if y is None:continue
        P.append((px,side*y,pz));A.append((0,side,0));b=np.array([math.cos(a)/R,0,math.sin(a)/h0]);B.append(b/np.linalg.norm(b))
    if len(P)<4:return None
    pr=[(u*sc,v*sc) for u,v in (prof or FLARE)]
    return sweepf(name,P,A,B,pr,mat)
def ribbon(name,P,w,mat,dz=.004):
    """ruban fin (décalque) posé sur la caisse : P liste de (x,y,z) le long de l'axe, largeur w, nappe orientée vers le haut"""
    V=[];F=[]
    for p in P:V.append((p[0],p[1]-w/2,p[2]+dz));V.append((p[0],p[1]+w/2,p[2]+dz))
    for i in range(len(P)-1):a=i*2;F.append((a,a+2,a+3,a+1))
    return mesh_from(name,V,F,[mat],None,True)
def side_strip(S,name,x0,x1,z,h,side,mat,off=.004,step=.12,zs=None,zf=None):
    """bandeau vertical (baguette, liseré) posé sur le flanc : suit la surface par lancers de rayons"""
    xs=list(np.arange(x0,x1,step))+[x1];V=[];F=[];n=0
    for x in xs:
        col=[]
        zc_=zf(x) if zf else z
        for zz in (zc_-h/2,zc_,zc_+h/2):
            y=rside(S,x,zz,side)
            if y is None:col=None;break
            col.append((x,side*(y+off),zz))
        if col is None:continue
        V+=col;n+=1
    for i in range(n-1):
        for j in range(2):
            a=i*3+j;b=a+3;f=(a,b,b+1,a+1) if side<0 else (a,a+1,b+1,b);F.append(f)
    return mesh_from(name,V,F,[mat],None,True) if n>1 else None
def grille_box(S,m,z,w,h,n=6,vertical=False,frame=None,bars=None,fwd=1,y=0.,bg=None,dep=.03):
    """calandre : fond sombre, barres, cadre ; posée sur la face avant (ou arrière) de la caisse"""
    zlo,zhi=face_z(S,y,fwd)
    if zhi-zlo>h+.06:z=min(max(z,zlo+h/2+.03),zhi-h/2-.03)
    xs=surf(S,y,z,fwd)
    if xs is None:return None
    bg=bg or M('grillebg',(.008,.008,.008),0,.6);b=bars or m['CH']
    box('grille',dep,w,h,(xs+fwd*.002,y,z),bg,.006,seg=1)
    for i in range(n):
        if vertical:box('bar',dep*.85,.014,h*.9,(xs+fwd*.014,y-w/2+(i+.5)*w/n,z),b,0,seg=1)
        else:box('bar',dep*.85,w*.96,.014,(xs+fwd*.014,y,z-h/2+(i+.5)*h/n),b,0,seg=1)
    box('gframe',dep*1.15,w+.04,h+.04,(xs-fwd*.003,y,z),frame or m['CH'],.012,seg=1)
def spare(x,z,r,w,m,y=0.,name='spare'):
    cyl(name,r*.95,w*.85,(x,y,z),(0,math.pi/2,0),m['RB'],28,.04,2);cyl('sparec',r*.6,w*.9,(x-.01,y,z),(0,math.pi/2,0),m['CH'],24)
def antenna(S,m,x,y,z,ln=.75):
    rod('ant',(x,y,z-.01),(x-.12,y,z+ln),.005,m['TR'],6)
def mudflaps(S,m,x=None,sz=(.4,.45),zc=.4,dy=.22):
    for sd in(1,-1):box('flap',.02,sz[0],sz[1],((x if x is not None else S['axles'][-1]-S['wr']-.12),sd*(S['W']/2-dy),zc),m['TR'],.004,seg=1)
def beacon(S,m,x,y,z,col=(1,.45,.05),r=.07):
    cyl('beac',r,.12,(x,y,z+.06),(0,0,0),M('beac%.1f'%col[2],col,0,.2,emit=col,es=2.5),14,.01,1)
BLADE2=[(-.012,-.075),(.04,-.08),(.065,-.06),(.07,-.012),(.07,.012),(.065,.06),(.04,.08),(-.012,.075)]
PLAS=[(-.012,-.09),(.03,-.095),(.058,-.075),(.064,-.02),(.064,.04),(.05,.085),(.02,.09),(-.012,.088)]
PLAS_T=[(-.012,-.11),(.04,-.115),(.075,-.09),(.085,-.02),(.085,.05),(.07,.105),(.03,.112),(-.012,.11)]
def stripe_x(S,x0,x1,w,mat,y=0.,step=.1,dz=.003):
    P=[];x=x0
    while x<=x1+1e-6:
        z=rtop(S,x,y)
        if z is not None:P.append((x,y,z))
        x+=step
    return ribbon('stripe',P,w,mat,dz) if len(P)>1 else None
def ducktail(S,m,xa,xb,w,mat,lift=.075,th=.02,n=11):
    """becquet arrière profilé qui suit la courbure du coffre : de xa (raccord) à xb (bord de fuite, plus bas)"""
    rings=[]
    for i in range(n):
        y=-w/2+w*i/(n-1);za=rtop(S,xa,y);zb=rtop(S,xb,y)
        if za is None or zb is None:continue
        rings.append([(xa,y,za-.012),(xa,y,za+.002),(xb+.015,y,zb+lift),(xb,y,zb+lift-.004),(xb-.004,y,zb+lift-th-.004),(xb+.01,y,zb-.01)])
    return loft_rings('spoiler',rings,mat)
def scoop(S,m,x0,x1,w,h,y=0.,mat=None,name='scoop'):
    """prise d'air de capot : coque (face avant verticale en x1 qui baisse vers x0) + ouverture sombre"""
    mat=mat or m['PA'];xs=np.linspace(x0,x1,8);rings=[]
    for x in xs:
        t=(x-x0)/(x1-x0);hh=h*(t**.8)*(1-.12*(1-t));z0=rtop(S,x,y)
        if z0 is None:continue
        ww=w*(.55+.45*t**.7);r=[]
        for i in range(10):
            ph=math.pi*i/9;cy=y+ww/2*math.cos(ph);cz=z0-.012+(hh+.012)*max(0,math.sin(ph))**.6
            r.append((x,cy,cz))
        r.append((x,y-ww/2,z0-.012));rings.append(r[:-1]+[r[-1]])
    o=loft_rings(name,rings,mat,True)
    zf=rtop(S,x1,y);d=box(name,.03,w*.82,h*.78,(x1+.004,y,zf+h*.4),m['DK'],.01,seg=1)
    return o,d

def cut(o,cutter):
    b=o.modifiers.new('cut','BOOLEAN');b.operation='DIFFERENCE';b.object=cutter;b.solver='EXACT'
    bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='cut');bpy.data.objects.remove(cutter)

# ---------------------------------------------------------------- intérieur, échappements, rendu
EXH={'rc':('x',-2.33,.41,.33),'sd':('x',-2.55,.52,.30),'ht':('r',.42,.295,2),'wg':('r',-.55,.28,1),'x4':('r',.60,.46,1),'jp':('x',-1.85,-.50,.42),'rd':('x',-2.11,-.56,.34),'pk':('r',-.52,.43,1),
 'tr':('x',-.2,-.62,.55),'dp':('x',.36,-.78,.56),'tw':('x',-.62,-.80,.42),'bs':('r',.85,.38,1),'mv':('x',-2.55,.64,.31),'ml':('x',-.70,.88,.33),'ct':('x',.41,-.88,.64),'sp':('x',-2.12,0.,.318),'mk':('x',-2.12,.58,.36),'mx':('x',2.19,.55,3.30),
 'cy':('x',-2.53,.575,.305),'rv':('x',-2.60,.75,.405),'tg':('x',-2.45,-.45,.40),'x3':('x',-2.50,.40,.455),'rr':('x',-2.40,-.55,.40),'dt':('x',-2.10,-.55,.33),'mu':None,'my':None}
def interior(S,m):
    vid=S['id'];L=S['L'];F=S['F'];top=F['top'];belt=F['belt'];bot=F['bot'];wid=F['wid']
    LL=S.get('loftL',L);x0=S.get('loftX',0)-LL/2;xu=lambda x:min(1,max(0,(x-x0)/LL))
    scr=sorted(S.get('screens',[]),key=lambda ab:ab[0]);fr=scr[-1];xb=ux(S,fr[1])
    SEAT=M('seatm',(.05,.048,.046),0,.85);DASH=M('dashm',(.022,.022,.024),0,.55);SUIT=M('suit',(.55,.1,.04),0,.75);HELM=M('helmet',(.8,.79,.75),.1,.22,coat=.8)
    truck=vid in('tr','dp','tw','bs','ct','mx');xs=xb-(1.25 if not truck else 1.2 if vid=='bs' else 1.0);us=xu(xs);roof=top(us);hw=wid(us)*.98;floor=bot(us)+.1
    zh=min(roof-.36,floor+1.25) if vid=='bs' else roof-(.3 if truck else .2)
    yd=hw*.46;zsh=zh-.27;zhip=zh-.8;st=max(floor+.08,zhip-.04)
    xd=xb-(.40 if vid=='bs' else .28)+S.get('dashdx',0);box('dash',.5,2*hw*(.74 if vid=='bs' else S.get('dashw',.84)),.2,(xd,0,belt(xu(xd))-.07+S.get('dashdz',0)),DASH,.03,seg=1)   # dashdx/dashdz/dashw : tableau de bord réduit quand le bas de pare-brise est étroit (x3)
    for sd in(1,-1):
        box('seat',.48,.46,.12,(xs-.02,sd*yd,st-.06),SEAT,.03,seg=1);box('seat',.12,.46,.62,(xs-.28,sd*yd,st+.28),SEAT,.035,(0,math.radians(-14),0),seg=1)
    xr=xs-.95
    if not truck and ux(S,S['gh'][0])<xr-.3:
        box('seat',.45,2*hw*.78,.12,(xr,0,st-.04),SEAT,.03,seg=1);box('seat',.12,2*hw*.78,.55,(xr-.25,0,st+.26),SEAT,.035,(0,math.radians(-14),0),seg=1)
    xw=xs+.4;zw=zsh-.06
    bpy.ops.mesh.primitive_torus_add(major_radius=.17,minor_radius=.022,location=(xw,yd,zw),rotation=(0,math.radians(-63),0),major_segments=20,minor_segments=5);o=bpy.context.object;o.name='stw';o.data.materials.append(m['DK']);bpy.ops.object.shade_smooth()
    rod('stcol',(xw+.02,yd,zw-.02),(xd-.05,yd,belt(xu(xd))-.14),.025,m['DK'],8)
    box('drv',.24,.38,zsh-zhip+.12,(xs-.07,yd,(zsh+zhip)/2+.02),SUIT,.08,(0,math.radians(-12),0),seg=1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.14,location=(xs-.03,yd,zh),segments=14,ring_count=8);o=bpy.context.object;o.name='helm';o.data.materials.append(HELM);bpy.ops.object.shade_smooth()
    box('visor',.06,.2,.075,(xs+.095,yd,zh+.005),m['DK'],.02,seg=1)
    for s2 in(1,-1):
        rod('arm',(xs-.03,yd+s2*.18,zsh-.02),(xw-.04,yd+s2*.15,zw+.03),.045,SUIT,8)
        box('leg',.46,.13,.13,(xs+.2,yd+s2*.1,st+.06),SUIT,.03,seg=1);box('leg',.12,.12,max(.2,st-floor),(xs+.44,yd+s2*.1,(st+floor)/2),SUIT,.03,seg=1)
    if vid=='bs':
        x=xs-1.0
        while x>-L/2+1.1:
            for sd in(1,-1):box('seat',.1,hw*.78,.5,(x,sd*hw*.5,floor+.6),SEAT,.02,seg=1)
            x-=.85
def finish(S,m):
    interior(S,m)
    L=S['L'];W=S['W'];e=EXH[S['id']]
    if e is None:S['exh']=(-L/2-.1,.4,.32)
    elif e[0]=='x':S['exh']=(e[1],e[2],e[3])
    elif e[0]=='r':
        xe=S.get('exx',-L/2)   # bout de la caisse (sinon -L/2 : la roue de secours peut dépasser)
        for sd in((1,-1) if e[3]==2 else (1,)):exhaust(xe+.01,sd*e[1],e[2],S.get('exr',.042),S.get('exl',.17),m['CH'],m['DK'])
        S['exh']=(S.get('exhx',xe-.12),e[1],e[2])          # exhx : source de la fumée (facultatif)
    else:
        x=e[1]+.15;top=S['F']['top'](.5)+.45;cyl('stack',.075,top-1.0,(x,W/2+.08,(top+1.0)/2),(0,0,0),m['CH'],16);cyl('stackb',.03,.3,(x,W/2,1.4),(0,math.pi/2,0),m['CH'],8)
        S['exh']=(x,W/2+.08,top+.08)
    if S['id'] in():
        for sd in(1,-1):box('tl',.05,.3,.14,(-L/2+(.04 if S['id'] not in('tr','ct') else -.03),sd*(W/2-.28),1.15 if S['id']!='tr' else 1.25),m['LT'],.012,seg=1)

def idmap(sc):
    """vue d'identifiants (IDMAP=1) : chaque couple (objet, matériau) reçoit une émission unie de couleur unique (légende JSON couleur -> nom), pour comparer pièce par pièce aux lignes du plan coté"""
    import json
    if getattr(idmap,'done',False):return
    idmap.done=True;keys={};lin=lambda c:c/12.92 if c<=.04045 else((c+.055)/1.055)**2.4
    for ob in sc.objects:
        if ob.type!='MESH' or ob.name=='Plane':continue
        if ob.name.split('.')[0] in os.environ.get('IDHIDE','').split(','):ob.hide_render=True;continue      # IDHIDE=lens : écarte des objets transparents (verre de phare) pour voir les couches derrière
        for sl in ob.material_slots:
            key=ob.name.split('.')[0]+'|'+(sl.material.name.split('.')[0] if sl.material else '')
            if key not in keys:
                k=len(keys)+1;rgb=[20+36*d for d in(k%7,k//7%7,k//49%7)]
                mt=bpy.data.materials.new('id%d'%k);mt.use_nodes=True;nt=mt.node_tree
                for n in list(nt.nodes):nt.nodes.remove(n)
                em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(*[lin(c/255.) for c in rgb],1);em.inputs['Strength'].default_value=1.
                oo=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs[0],oo.inputs['Surface']);keys[key]=(mt,rgb)
            sl.material=keys[key][0]
    sc.cycles.filter_width=.01;sc.view_settings.look='None';sc.render.dither_intensity=0.
    os.makedirs(OUT,exist_ok=True);json.dump([[k,*v[1]] for k,v in keys.items()],open(f'{OUT}/idlegend.json','w'))
VIEWDEF={'q':(35,18,1.9),'s':(90,5,1.7),'f':(0,8,1.7),'r':(180,8,1.7),'rq':(145,18,1.9),'t':(90,80,1.6),'qh':(35,38,1.9),'sq':(35,6,1.7),'fq2':(-35,18,1.9),'rq2':(-145,18,1.9),'qc':(30,10,1.1)}
def render(sc,cam,tgt,dist,name,views=None,L=4.5,ctr=None):
    views=views or os.environ.get('VIEWS','q,s,rq').split(',');files=[]
    if os.environ.get('ONLY'):                 # ONLY=body,... : ne rend que ces objets (contrôle de la coque seule)
        for ob in sc.objects:
            if ob.type=='MESH' and ob.name!='Plane' and ob.name.split('.')[0] not in os.environ['ONLY'].split(','):ob.hide_render=True
    if os.environ.get('ZEBRA'):                # miroir presque parfait pour lire les bandes
        sc.cycles.blur_glossy=0.;sc.cycles.sample_clamp_indirect=0.
        for mt in bpy.data.materials:
            if mt.use_nodes and 'Principled BSDF' in mt.node_tree.nodes:
                pb=mt.node_tree.nodes['Principled BSDF'];pb.inputs['Roughness'].default_value=.02;pb.inputs['Metallic'].default_value=1.;pb.inputs['Base Color'].default_value=(.9,.9,.9,1)
                for nm_ in('Coat Weight','Clearcoat'):
                    if nm_ in pb.inputs:pb.inputs[nm_].default_value=0.
    cam.data.lens=50;c=Vector(ctr or (0,0,.65))
    S_L=L
    if os.environ.get('IDPASS'):   # passe d'identification des éléments (planches élément par élément) : une couleur unie par élément
        def em(nm,c):
            mt=bpy.data.materials.get('ID_'+nm) or bpy.data.materials.new('ID_'+nm);mt.use_nodes=True;nt=mt.node_tree;nt.nodes.clear()
            e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);e.inputs[1].default_value=1.;o_=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],o_.inputs[0]);return mt
        IDC={'glass':(0,0,1),'spoiler':(1,0,0),'lamp':(0,1,0),'tl':(1,1,0),'grille':(1,0,1),'intake':(0,1,1),'skid':(1,.5,0),'band':(.5,0,1),'plate':(0,.5,0),'mir':(.5,.25,0),'body':(.5,.5,.5),'dark':(.1,.1,.1),'blk':(.25,0,.25)}
        MT={k:em(k,v) for k,v in IDC.items()}
        for k in('body','blk'):   # faces vues par l'envers (intérieur de la caisse vu à travers une baie) : couleur vitrage
            nt=MT[k].node_tree;e0=[n for n in nt.nodes if n.type=='EMISSION'][0];out_=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
            e1=nt.nodes.new('ShaderNodeEmission');e1.inputs[0].default_value=(*IDC['glass'],1);g_=nt.nodes.new('ShaderNodeNewGeometry');mx=nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(g_.outputs['Backfacing'],mx.inputs[0]);nt.links.new(e0.outputs[0],mx.inputs[1]);nt.links.new(e1.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out_.inputs[0])
        for o in sc.objects:
            if o.type!='MESH':continue
            n=o.name.split('.')[0];mn=[ms.material.name if ms.material else '' for ms in o.material_slots]
            if n.startswith('glass'):k='glass'
            elif n=='spoiler':k='spoiler'
            elif n in('lamp','bezel'):k='lamp'
            elif n=='tl':k='tl' if not any(x.startswith('reflr') for x in mn) else 'body'
            elif n in('grille','gframe','gbar'):k='grille'
            elif n=='bumper':k='skid' if any(x.startswith('skidrr') for x in mn) else 'intake'
            elif n=='trim' and any(x.startswith('bandrr') for x in mn):k='band'
            elif n=='plate':k='plate'
            elif n in('mir','arm'):k='mir'
            elif n.split('_')[0] in('tyre','rim','hub','disc','barrel','face','spoke','nut','cap','caliper','Plane'):k='dark'
            else:k='body'
            if n=='Plane':o.hide_render=True;continue
            if k=='lamp' and n=='bezel':
                cx_=sum((o.matrix_world@v.co).x for v in o.data.vertices)/max(1,len(o.data.vertices));cz_=sum((o.matrix_world@v.co).z for v in o.data.vertices)/max(1,len(o.data.vertices))
                if not(cx_>S_L/2-.8 and cz_<1.2):k='blk'
            for ms in o.material_slots:
                kk=k
                if k=='body' and ms.material and ms.material.node_tree and 'Principled BSDF' in ms.material.node_tree.nodes:
                    bc=ms.material.node_tree.nodes['Principled BSDF'].inputs[0].default_value
                    if .3*bc[0]+.59*bc[1]+.11*bc[2]<.06:kk='blk'
                ms.material=MT[kk]
            if not o.material_slots:o.data.materials.append(MT[k])
        sc.render.filter_size=.01;sc.cycles.samples=1;sc.view_settings.view_transform='Standard';sc.cycles.use_denoising=False
    if os.environ.get('BBX'):   # contrôle : objets qui dépassent la longueur/largeur/hauteur hors tout
        bb=[]
        for o in sc.objects:
            if o.type!='MESH' or o.hide_render:continue
            vs=[o.matrix_world@v.co for v in o.data.vertices]
            if vs:bb.append((o.name,max(v.x for v in vs),min(v.x for v in vs),max(abs(v.y) for v in vs),max(v.z for v in vs)))
        if os.environ.get('BBP'):
            px,py,pz=[float(v) for v in os.environ['BBP'].split(',')]
            for o in sc.objects:
                if o.type!='MESH' or o.hide_render:continue
                vs=[o.matrix_world@v.co for v in o.data.vertices]
                if any(abs(v.x-px)<.06 and abs(v.y-py)<.06 and abs(v.z-pz)<.06 for v in vs):print('BBP',o.name,[ms.material.name for ms in o.material_slots if ms.material],len(vs),tuple(round(min(v[i] for v in vs),3) for i in range(3)),tuple(round(max(v[i] for v in vs),3) for i in range(3)),flush=True)
        for k,lab in((1,'+x'),(2,'-x'),(3,'|y|'),(4,'z')):
            print('BBX',lab,[(n,round(t[k],3)) for t in sorted(bb,key=lambda t:-t[k] if k!=2 else t[k])[:6] for n in [t[0]]],flush=True)
    for vw in views:
        if vw.startswith('cam'):
            cv=[float(v) for v in os.environ['CAM_'+vw].split(',')]+[0.]*3;cx,cy,cz,tx,ty,tz,ln,rx,ry,roll,shx,shy=cv[:12]   # options : roulis (degrés), décalage optique x et y (photo recadrée)
            cam.data.type='ORTHO' if ln<0 else 'PERSP'   # focale négative = vue orthographique (planches sur plan coté) : -ln = largeur de l'image en mètres
            if ln<0:cam.data.ortho_scale=-ln;ln=50.
            cam.data.lens=ln;cam.data.clip_end=max(cam.data.clip_end,4*math.dist((cx,cy,cz),(tx,ty,tz))+50);cam.location=(cx,cy,cz);q=(Vector((tx,ty,tz))-cam.location).to_track_quat('-Z','Y')
            if roll:
                from mathutils import Quaternion
                q=q@Quaternion((0,0,1),math.radians(-roll))
            cam.rotation_euler=q.to_euler();cam.data.shift_x=shx;cam.data.shift_y=shy
            sc.render.resolution_x=int(rx);sc.render.resolution_y=int(ry)
            # scan : fond transparent sans sol (contour net pour la superposition sur la photo)
            if os.environ.get('ORTHO')=='1':cam.data.type='ORTHO';cam.data.ortho_scale=int(rx)/float(os.environ.get('PPM','400'))   # ORTHO=1 : caméra strictement orthographique (PPM px/m), mêmes pixels que le plan coté
            else:cam.data.type='PERSP'
            idm=os.environ.get('IDMAP')=='1'
            if idm:idmap(sc)
            pl=bpy.data.objects.get('Plane')
            if pl:pl.hide_render=True
            sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA';sc.cycles.use_denoising=not idm and not os.environ.get('IDPASS')
            os.makedirs(OUT,exist_ok=True);sc.render.filepath=f'{OUT}/{name}_{vw}.png';bpy.ops.render.render(write_still=True);files.append(sc.render.filepath)
            if pl:pl.hide_render=False
            sc.render.film_transparent=False;sc.render.image_settings.color_mode='RGB';sc.cycles.use_denoising=False
            sc.render.resolution_x=RX;sc.render.resolution_y=int(RX*.5625);cam.data.type='PERSP';cam.data.lens=50;cam.data.shift_x=cam.data.shift_y=0.;continue
        az,el,dm=VIEWDEF[vw];d=max(L,3.6)*dm;a=math.radians(az);e=math.radians(el)
        cam.location=c+Vector((math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)))*d
        cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
        os.makedirs(OUT,exist_ok=True);sc.render.filepath=f'{OUT}/{name}_{vw}.png';bpy.ops.render.render(write_still=True);files.append(sc.render.filepath);print('rendered',name,vw,flush=True)
    return files

# ---------------------------------------------------------------- équipements par véhicule (détails modélisés qui épousent la caisse)
def mm_(m):
    if 'PL' not in m:m.update(PL=M('plate',(.82,.82,.78),0,.5),WH=M('stripe',(.92,.92,.9),0,.3,coat=1),RD=M('red',(.6,.02,.02),0,.3),LB=M('lbarm',(.9,.9,.9),0,.2,emit=(1,.95,.8),es=.8))
    return m
def cowl(S):return sorted(S['screenx'],key=lambda ab:ab[0])[-1][1]
def blt(S,x):return float(S['H'].belt(x))
def mirrors_all(S,m,x,z,mat=None,sz=1.,gap=.05):
    for sd in(1,-1):
        yb=rside(S,x,z-.03,sd) or S['W']/2*.9;mirror_unit(S,m,x,yb,z,sd,mat or m['PA'],sz,gap)
def handles_all(S,m,xs,z,mat=None,ln=.13):
    for x in xs:
        for sd in(1,-1):handle(S,x,z,sd,mat or m['CH'],ln)
def plate_rear(S,m,z,w=.36,h=.14,y=0.,fwd=-1,off=.004):
    xs=surf(S,y,z,fwd)
    if xs is not None:plate(S,'plate',xs+fwd*off,y,z,fwd,w,h,mm_(m)['PL'],m['TR'])
def flares_all(S,m,mat=None,which=None,sc=1.):
    for xa in (which or S['axles']):
        if not any(abs(a[0]-xa)<1e-6 for a in S['arches']):continue
        if not(S['H'].x0<xa<S['H'].x1):continue
        for sd in(1,-1):arch_trim(S,'flare',xa,sd,mat or m['TR'],None,sc)
def orient_faces(o,fn):
    """réoriente chaque face d'un objet pour que fn(centre, normale) soit positif (surfaces ouvertes à double face visible)"""
    me=o.data;bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
    bad=[f for f in bm.faces if fn(f.calc_center_median(),f.normal)<0]
    if bad:bmesh.ops.reverse_faces(bm,faces=bad)
    bm.to_mesh(me);bm.free();me.update();return o
def oval_tip(S,name,EXT,EXI,sd,dep,mat_rim,mat_dk,out_=.02,mid=.5):
    """sortie d'échappement ovale à tranche oblique : EXT et EXI = contours extérieur et intérieur relevés sur la photo de dos (d depuis le nez, |y|, z),
    côté gauche, miroir pour sd=-1 ; fût sombre sur dep vers l'avant, tranche polie, fond sombre"""
    L=S['L'];A=[(L/2-d-out_,sd*y,z) for d,y,z in EXT];B=[(L/2-d-out_,sd*y,z) for d,y,z in EXI];sh=lambda R:[(x+dep+out_,y,z) for x,y,z in R]
    B=[(a[0]+(b[0]-a[0])*mid,a[1]+(b[1]-a[1])*mid,a[2]+(b[2]-a[2])*mid) for a,b in zip(A,B)];n=len(A);cy=sum(p[1] for p in A)/n;cz=sum(p[2] for p in A)/n;out=[]
    out.append(orient_faces(loft_rings(name,[sh(A),A],mat_dk,caps=False),lambda c,nn:nn.y*(c.y-cy)+nn.z*(c.z-cz)))            # fût (côté extérieur)
    out.append(orient_faces(loft_rings(name,[A,B],mat_rim,caps=False),lambda c,nn:-nn.x))                                      # tranche polie
    out.append(orient_faces(loft_rings(name,[B,sh(B)],mat_dk,caps=False),lambda c,nn:-(nn.y*(c.y-cy)+nn.z*(c.z-cz))))      # paroi intérieure (face vers l'axe)
    V=sh(B)+[(sum(p[0] for p in sh(B))/n,cy,cz)];F=[(i,(i+1)%n,n) for i in range(n)]
    out.append(orient_faces(mesh_from(name,V,F,[mat_dk],None,True),lambda c,nn:-nn.x))                                          # fond
    return out
# PLC-BEGIN : courbes du plan coté (dimensions.com, 911 Carrera 992) recalées sur les cotes officielles, en mm : clé = vue (front, rear, top, side) + indice du dessin ; (a,b) = (y,z) en face/arrière, (x,y) en dessus, (x,z) en profil
PLC={
'front0':[0,895,-219,894,-389,892,-464,890,-612,883,-639,882,-654,883,-660,884,-664,886,-667,889,-669,892,-670,896,-671,900,-670,909,-666,921,-647,974,-612,1062,-598,1095,-588,1118,-577,1136,-572,1143,-567,1149,-562,1154,-556,1158,-548,1162,-539,1166,-527,1170,-513,1173,-479,1180,-430,1188,-380,1194,-308,1200,-233,1205,-183,1207,-142,1207,-132,1205,-129,1204,-127,1202,-125,1198,-118,1176,-115,1171,-112,1169,-107,1168,-101,1167,-66,1167,-53,1166,-49,1165,-46,1162,-35,1144,-33,1141,-30,1139,-24,1138,-16,1138,20,1138,28,1139,32,1141,36,1146,46,1162,48,1164,51,1166,56,1167,65,1167,103,1167,109,1168,113,1170,116,1172,118,1177,126,1201,127,1203,130,1205,134,1206,140,1207,164,1207,214,1206,294,1201,358,1196,416,1190,465,1183,507,1175,524,1171,536,1167,547,1163,556,1158,561,1154,566,1150,571,1145,576,1139,585,1123,596,1100,612,1062,652,962,666,921,670,909,671,900,670,895,669,891,667,888,664,886,659,884,654,883,639,882,604,883,464,890,389,892],
'front1':[-674,862,-578,869,-514,874,-451,877,-403,878,-359,879,-333,878,-316,876,-291,871,-278,870,25,870,279,870,291,871,314,875,326,877,346,878,370,879,427,878,489,875,565,870,674,862],
'front3':[-715,864,-680,958,-658,1016,-635,1071,-617,1113,-603,1141,-596,1152,-591,1160,-585,1167,-579,1173,-573,1178,-566,1182,-552,1189,-536,1194,-518,1199,-492,1204,-457,1210,-420,1216,-384,1220,-338,1225,-273,1230,-204,1233,-117,1235,0,1235,130,1234,204,1233,273,1230,338,1225,384,1220,420,1216,457,1210,492,1204,517,1199,536,1194,552,1189,565,1183,572,1179,578,1174,584,1169,590,1161,596,1153,602,1143,615,1116,635,1071,655,1023,679,962,715,864],
'front5':[-232,340,-218,247,218,247,231,340],
'front6':[-349,341,0,340,349,341],
'front7':[-338,232,338,232],
'front8':[-356,382,-342,290,-338,261,-337,245,-337,235,-340,228,-344,223,-348,220,-352,219,-361,217,-373,215,-410,215,-518,216,-766,221,-782,222,-788,224,-792,225,-796,228,-799,231,-801,235,-803,239,-805,247,-806,259,-805,300,-804,335,-802,370,-801,390,-798,407,-796,416,-794,424,-790,431,-787,436,-783,440,-777,443,-772,445,-764,446,-748,447,-723,447,-443,440,-412,437,-351,430,-330,428,-300,428,-159,427,81,427,290,427,315,428,353,430,412,437,443,440,735,447,750,447,762,446,771,445,778,442,783,439,788,434,792,428,795,420,798,406,801,387,803,368,804,335,806,264,805,249,803,239,801,234,799,231,796,228,792,225,788,224,782,222,765,221,518,216,411,215,373,215,361,217,352,219,348,220,344,223,342,225,339,228,337,235,337,246,338,266,342,295,356,382],
'front9':[-772,385,-422,383,0,382,422,383,772,385],
'front10':[933,673,933,689,931,705,926,721,920,735,913,748,904,760,893,772,880,784,859,800,830,820,804,835,782,846,762,854,743,860,724,864,704,865,687,864,670,861,654,857,635,850,618,841,601,831,586,819,568,803,548,783,527,760,505,733,484,706,466,681,448,655,398,576,384,556,378,549,372,545,365,542,357,540,344,540,-344,540,-357,540,-366,542,-372,545,-376,548,-381,553,-387,560,-400,580,-446,651,-463,677,-481,702,-502,730,-522,754,-542,777,-560,796,-575,810,-591,823,-607,834,-621,843,-637,851,-653,857,-671,861,-687,864,-697,865,-709,865,-729,863,-749,858,-772,850,-795,840,-820,826,-847,809,-872,791,-887,778,-900,765,-911,751,-919,739,-926,723,-930,708,-933,692,-933,673],
'front16':[776,307,378,302],
'front17':[777,267,375,261],
'front18':[774,348,382,342],
'front19':[386,382,378,299,376,272,375,251,376,242,378,235,380,231,385,229,391,227,400,227,432,226,631,231,725,234,748,236,761,238,766,239,770,241,772,244,774,247,776,251,777,256,777,270,775,333,772,382,771,395,769,403,765,408,761,411,756,413,746,414,713,415,608,413,532,410,518,410,509,408,506,406,504,403,502,400,501,396,500,383],
'front21':[573,694,574,704,575,714,578,725,583,739,588,748,596,761,603,769,614,780,626,790,635,796,643,800,656,805,665,808,678,812,692,814,706,815,719,814,733,812,747,809,756,806,769,801,781,794,793,786,801,780,811,770,817,762,825,751,830,740,835,729,838,716,840,704,840,694,840,683,838,671,835,658,830,647,825,636,817,625,811,617,801,607,793,601,781,593,769,586,756,581,747,578,733,575,719,573,706,572,692,573,678,575,665,579,656,582,643,587,635,591,626,597,614,607,603,618,596,626,588,639,583,648,578,663,575,673],
'front27':[-776,307,-378,302],
'front28':[-777,267,-375,261],
'front29':[-774,348,-382,342],
'front30':[-386,382,-378,299,-376,272,-375,251,-376,242,-378,235,-380,231,-385,229,-391,227,-400,227,-432,226,-631,231,-725,234,-748,236,-762,238,-766,239,-770,241,-772,244,-774,247,-776,251,-777,256,-777,270,-775,333,-772,382,-771,395,-769,403,-765,408,-761,411,-756,413,-746,414,-713,415,-608,413,-533,410,-518,410,-509,408,-506,406,-504,403,-502,400,-501,396,-500,383],
'front35':[319,858,303,810,293,773,284,736,276,698,269,661,265,623,262,585,261,559],
'front36':[862,558,765,554,643,552,519,552,381,553],
'front37':[617,694,617,700,618,707,620,714,624,723,631,735,635,740,642,748,648,752,656,758,664,762,672,766,681,768,689,770,698,771,707,772,716,771,724,770,740,766,749,762,755,759,764,754,769,750,776,743,781,738,787,730,790,724,793,717,795,709,796,701,797,694,796,686,795,678,793,671,790,663,787,657,781,649,776,644,769,637,764,633,755,628,749,625,740,621,724,617,716,616,707,615,698,616,689,617,681,619,672,621,664,625,656,629,648,635,642,639,635,647,631,652,624,664,620,673,618,680],
'rear0':[0,1203,154,1202,210,1200,266,1197,321,1192,380,1185,421,1178,438,1175,448,1171,456,1167,459,1165,461,1162,463,1154,464,1142,463,1119,460,1081,455,1045,453,1034,450,1026,446,1020,444,1017,441,1015,434,1013,420,1012,286,1019,183,1023,97,1025,16,1026,-80,1025,-165,1023,-269,1020,-400,1013,-423,1013,-434,1013,-441,1016,-444,1018,-447,1020,-450,1026,-452,1033,-455,1046,-460,1081,-463,1118,-464,1141,-463,1153,-461,1162,-459,1165,-456,1167,-448,1171,-438,1174,-421,1178,-380,1185,-321,1192,-266,1197,-210,1200],
'rear4':[0,460,276,460,283,460,288,458,293,455,305,446,308,445,313,444,372,443,596,444,693,443,738,442,766,441,792,438,812,435,820,433,826,430,831,427,835,424,839,420,842,415,845,408,847,400,850,386,853,371,856,346,857,328,858,309,859,293,858,280,857,271,854,264,852,262,850,260,843,257,834,256,808,257,751,259,663,261,546,263,368,264,351,265,339,267,325,272,297,284,286,288,272,292,258,294,238,295,190,295,0,296,-190,295,-237,295,-258,294,-273,292,-286,288,-297,284,-326,271,-339,267,-351,265,-367,264,-687,261,-740,260,-832,256,-842,257,-849,260,-852,262,-854,264,-857,271,-858,280,-859,293,-858,309,-857,328,-856,346,-853,371,-850,386,-847,399,-842,414,-839,419,-836,424,-832,427,-826,430,-820,433,-812,435,-794,438,-769,440,-739,442,-696,443,-598,444,-368,443,-312,444,-308,445,-305,446,-292,456,-288,458,-283,460],
'rear5':[738,792,737,772,736,758,734,749,731,744,727,740,721,737,713,736,701,735,385,745,234,746,0,747,-234,746,-385,745,-685,736,-709,736,-718,736,-724,738,-729,741,-732,745,-734,751,-736,761,-738,792],
'rear6':[933,764,843,778,752,790,660,800,614,804,545,809,476,812,385,814,0,815,-385,814,-476,812,-545,809,-614,804,-660,800,-752,790,-843,778,-933,764],
'rear7':[505,986,401,995,338,998,274,1002,210,1004,147,1006,83,1007,-62,1007,-125,1006,-189,1005,-253,1003,-316,1000,-380,996,-443,991,-505,986],
'rear8':[0,893,300,894,418,894,440,895,461,896,473,898,481,901,485,903,488,906,491,909,493,914,496,925,499,942,512,1046,520,1119,522,1136,521,1148,520,1157,517,1164,513,1171,505,1177,495,1182,480,1186,459,1191,432,1195,395,1200,357,1204,282,1211,245,1213,188,1216,94,1219,0,1220,-94,1219,-188,1216,-245,1213,-282,1211,-357,1204,-395,1200,-432,1195,-459,1190,-481,1186,-495,1182,-505,1177,-512,1171,-517,1164,-520,1158,-521,1150,-522,1139,-521,1124,-514,1059,-499,942,-496,925,-493,914,-491,910,-488,906,-485,903,-481,901,-473,898,-461,896,-441,895,-418,894],
'rear10':[-835,341,-833,361,-831,372,-829,377,-826,379,-820,381,-808,382,-753,384,-713,384,-704,383,-699,380,-696,377,-695,371,-695,362,-697,344],
'rear11':[-700,324,-706,289,-709,280,-712,275,-716,272,-722,271,-754,270,-817,269,-828,269,-834,272,-836,274,-838,276,-840,283,-840,297,-838,321],
'rear12':[-858,321,-644,325,-640,326,-637,328,-635,331,-634,335,-635,339,-637,342,-640,344,-644,345,-856,341],
'rear13':[-848,397,-640,402,-614,403,-604,404,-598,406,-592,408,-588,411,-583,415,-578,420,-572,426,-561,444],
'rear15':[-712,795,-696,812,-680,826,-663,839,-644,851,-614,866,-572,885,-536,900,-494,916],
'rear16':[-835,779,-832,736,-830,723,-828,715,-826,709,-821,705,-815,703,-807,701,-787,701,-570,711,-494,716,-489,716,-484,718,-481,720,-477,723,-470,731,-463,743],
'rear17':[-501,958,-374,966,-258,972,-144,976,-54,978],
'rear18':[-54,1007,-54,893],
'rear20':[-432,386,-442,386,-450,385,-466,381,-473,378,-479,375,-485,371,-490,367,-494,362,-497,357,-499,352,-500,347,-500,342,-499,336,-496,331,-493,327,-488,322,-483,318,-478,314,-471,311,-463,308,-455,306,-439,303,-422,304,-406,307,-392,312,-385,315,-379,320,-374,324,-370,329,-367,335,-365,341,-365,346,-366,352,-368,357,-371,363,-376,368,-382,373,-389,377,-397,380,-404,383,-414,385],
'rear21':[-432,399,-446,398,-458,396,-469,393,-480,388,-489,383,-497,377,-504,369,-509,361,-511,354,-512,349,-512,344,-512,337,-508,327,-502,319,-495,311,-486,305,-477,300,-461,295,-454,293,-443,292,-432,291,-424,292,-414,293,-406,294,-396,297,-388,300,-381,304,-374,308,-368,313,-363,319,-358,325,-356,330,-353,337,-353,341,-353,349,-353,354,-355,359,-359,366,-363,371,-368,377,-374,381,-381,386,-387,389,-396,393,-405,395,-414,397],
'rear24':[835,341,833,361,831,372,829,377,826,379,820,381,808,382,753,384,713,384,704,383,699,380,696,377,695,371,695,362,697,344],
'rear25':[700,324,706,289,709,280,712,275,716,272,722,271,754,270,817,269,828,269,834,272,836,274,838,276,840,283,840,297,838,321],
'rear26':[858,321,644,325,640,326,637,328,635,331,634,335,635,339,637,342,640,344,644,345,856,341],
'rear27':[848,397,640,402,614,403,604,404,598,406,592,408,588,411,583,415,578,420,572,426,561,444],
'rear29':[712,795,696,812,680,826,663,839,644,851,614,866,573,885,536,900,494,916],
'rear30':[835,779,832,736,831,723,828,715,826,709,821,705,815,703,807,701,787,701,570,711,494,716,489,716,484,718,481,720,477,723,470,731,464,743],
'rear31':[501,958,374,966,258,972,144,976,54,978],
'rear32':[54,1007,54,893],
'rear34':[432,386,442,386,450,385,466,381,473,378,479,375,485,371,490,367,494,362,497,357,499,352,500,347,500,342,499,336,496,331,493,327,488,322,483,318,478,314,471,311,463,308,455,306,439,303,423,304,406,307,392,312,385,315,379,320,374,324,370,329,367,335,365,341,365,346,366,352,368,357,371,363,376,368,383,373,389,377,397,380,404,383,414,385],
'rear35':[432,399,446,398,458,396,469,393,480,388,489,383,497,377,504,369,509,361,511,354,512,349,513,344,512,337,508,327,502,319,495,311,486,305,477,300,462,295,454,293,443,292,432,291,425,292,414,293,406,294,396,297,388,300,381,304,374,308,368,313,363,319,358,325,356,330,353,337,353,341,353,349,354,354,355,359,359,366,363,371,368,377,374,381,381,386,387,389,396,393,405,395,414,397],
'rear38':[232,340,231,335,229,331,225,328,220,326,-221,327,-225,328,-228,330,-231,334,-232,338,-232,422,-230,426,-228,430,-224,432,-219,433,221,433,225,432,228,429,231,425],
'rear39':[869,472,845,479,822,484,798,489,774,493,742,496,710,499,678,502,629,504,520,507,401,509,0,510,-401,509,-520,507,-629,504,-677,502,-710,499,-742,496,-774,493,-798,489,-822,484,-845,479,-869,472],
'rear40':[702,769,630,773,532,776,327,781,179,782,0,783,-179,782,-327,781,-532,776,-630,773,-702,769],
'rear41':[845,579,824,597,805,610,785,622,765,633,746,640,724,647,698,653,671,656,630,660,573,663,497,666,418,668,231,671,0,673,-258,671,-418,668,-497,666,-573,663,-626,660,-669,657,-698,653,-721,648,-743,642,-761,635,-781,625,-801,613,-823,597,-845,579],
'rear42':[-591,289,-575,349,-564,385,-559,397,-555,405,-551,411,-547,416,-542,419,-536,421,-530,423,-522,424,-494,425,-428,425],
'rear43':[-332,284,-321,295,-312,308,-305,322,-299,340,-295,357,-291,379,-288,407,-285,441],
'rear44':[-785,771,-785,749,-784,735,-782,730,-781,727,-779,725,-776,723,-767,721,-751,720,-723,720,-679,721],
'rear45':[591,289,575,349,564,385,559,397,555,405,552,411,547,416,542,419,536,421,530,423,522,424,494,425,428,425],
'rear46':[332,284,321,295,312,308,305,322,299,340,295,357,291,379,288,407,285,441],
'rear47':[785,771,785,749,784,735,783,730,781,727,779,725,776,723,767,721,751,720,723,720,679,721],
'side7':[269,874,-209,888,-436,896,-549,901,-660,907,-821,918,-924,926,-1022,936,-1061,942,-1076,946,-1089,949,-1099,953,-1108,957,-1114,962,-1119,967,-1122,973,-1122,979,-1122,982,-1120,987,-1115,995,-1106,1004,-1093,1013,-1078,1022,-1060,1031,-1039,1040,-1015,1050,-974,1064,-931,1078,-886,1093,-835,1108,-787,1121,-742,1133,-660,1153,-590,1167,-532,1177,-459,1186,-422,1190,-385,1194,-348,1196,-311,1198,-256,1199,-219,1199,-182,1198,-127,1195,-84,1191,-34,1185,10,1179,47,1171,86,1162,122,1151,153,1140,181,1128,214,1112,249,1093,291,1067,334,1040,377,1012,435,973,588,867],
'side11':[723,236,733,306,740,362,747,433,751,489,753,546,754,596,752,644,749,683,744,713,738,740,731,759,725,771,719,783,713,795,706,807,698,818,689,828,680,839,671,848,661,857,651,866],
'side13':[883,232,434,246,248,252,75,259,-39,266,-103,271,-128,274,-163,278,-189,283,-214,288,-236,294,-257,302,-277,311,-294,321,-314,334,-330,346,-348,363,-366,382,-382,401,-398,421,-412,441,-428,467,-444,494,-460,523,-470,546,-484,577,-493,601,-505,633,-512,657,-519,682,-523,699,-526,717,-529,735,-529,749,-529,764,-528,776,-526,791,-522,806,-516,822,-510,836,-502,850,-494,863,-482,879,-470,894,-455,912],
'side16':[1833,678,1899,648,1966,615,2031,581,2101,542,2108,540,2117,539,2159,538],
'side26':[963,847,1292,838,1391,834,1462,830,1527,826,1575,821,1618,814,1636,811,1653,806,1671,800,1688,793,1705,784,1723,774,1746,758,1769,741,1787,726,1804,710,1824,688,1839,670,1854,651,1866,633,1876,615,1884,597,1885,591,1886,586,1886,583,1885,580,1882,578,1877,578,1869,579,1860,582,1847,587,1834,592,1804,607,1768,628,1733,650,1699,674,1671,696,1650,714,1632,730,1617,747,1604,765,1594,782,1588,797,1586,803,1586,809,1586,815,1588,819],
'side27':[-299,690,-310,680,-319,673,-326,669,-334,667,-352,666,-379,666,-405,668,-422,670,-430,673,-436,676,-442,681,-447,687,-454,698,-460,711,-463,720,-463,727,-462,729,-461,731,-456,735,-449,737,-438,738,-325,734,-300,733,-286,731,-276,730,-268,727,-260,724,-254,721,-249,716,-243,710,-239,703,-238,697,-238,693,-241,691,-246,690,-255,689,-452,695],
'side144':[1742,552,1840,550,1929,549,2017,549,2086,550],
'side145':[1902,567,1930,563,1941,562,1949,562,1954,563,1958,565,1960,568,1961,572,1961,576,1959,580,1956,586,1951,592,1933,609,1908,631],
'side148':[1653,771,1663,757,1676,741,1691,727,1707,713,1725,698,1745,684,1770,670,1795,656],
'side149':[-673,294,-627,308,-589,318,-542,328,-504,335,-466,340,-421,345,-372,347,-324,349,-240,348,-117,346,10,343,140,339,400,329,526,323,685,315],
'side150':[-716,224,807,197],
'top1':[-2127,446,-2134,464,-2138,480,-2140,493,-2140,504,-2138,515,-2134,527,-2128,543,-2119,559,-2107,579,-2094,598,-2080,617,-2058,644,-2042,661,-2017,685,-1999,700,-1972,722,-1953,735,-1924,755,-1905,766,-1886,776,-1862,787,-1838,797,-1812,807,-1788,814,-1767,820,-1745,825,-1727,829,-1702,832,-1683,833,-1658,834,-1633,833,-1608,831,-1697,795,-1729,781,-1761,766,-1792,751,-1816,738,-1844,722,-1871,705,-1897,687,-1923,668,-1944,651,-1964,632,-1984,613,-2002,592,-2019,570,-2030,553,-2044,529,-2057,505,-2068,479,-2079,448,-2090,416,-2101,378,-2110,343,-2118,307,-2125,271,-2129,241,-2133,211,-2136,177,-2138,141,-2140,97,-2141,0,-2140,-97,-2138,-141,-2136,-177,-2133,-211,-2129,-241,-2125,-271,-2118,-307,-2110,-343,-2101,-378,-2090,-415,-2079,-448,-2068,-479,-2055,-508,-2043,-533,-2030,-553,-2019,-570,-2002,-592,-1984,-613,-1964,-632,-1944,-650,-1923,-668,-1897,-687,-1871,-705,-1844,-722,-1816,-738,-1792,-751,-1761,-766,-1729,-781,-1696,-795,-1608,-831,-1633,-833,-1658,-834,-1683,-833,-1702,-832,-1727,-829,-1745,-825,-1767,-820,-1788,-814,-1812,-807,-1838,-797,-1862,-787,-1886,-776,-1905,-765,-1924,-755,-1952,-736,-1971,-722,-1998,-701,-2016,-686,-2040,-662,-2056,-645,-2078,-619,-2092,-601,-2105,-582,-2118,-561,-2127,-544,-2134,-528,-2138,-515,-2140,-503,-2140,-492,-2138,-479,-2134,-464,-2127,-446],
'top2':[-1786,-753,-1805,-755,-1823,-755,-1842,-753,-1858,-749,-1875,-742,-1895,-732,-1915,-720,-1938,-705,-1965,-685,-1985,-667,-2010,-645,-2029,-625,-2047,-604,-2060,-586,-2071,-568,-2086,-543,-2099,-517,-2111,-491,-2121,-464,-2133,-429,-2141,-403,-2151,-368,-2157,-342,-2165,-306,-2171,-270,-2175,-242,-2179,-211,-2182,-169,-2184,-137,-2186,-95,-2188,0,-2186,95,-2184,137,-2182,169,-2179,211,-2175,242,-2171,270,-2165,306,-2157,342,-2149,377,-2139,412,-2130,438,-2119,471,-2107,498,-2095,525,-2085,545,-2070,571,-2057,590,-2044,607,-2025,629,-2007,648,-1982,670,-1961,687,-1934,707,-1912,722,-1892,734,-1874,743,-1858,749,-1842,753,-1823,755,-1805,755,-1786,753],
'top3':[-1514,0,-1513,125,-1512,188,-1509,252,-1505,299,-1501,330,-1497,360,-1492,389,-1488,406,-1484,419,-1479,429,-1474,437,-1467,442,-1462,446,-1455,448,-1447,450,-1436,452,-1410,455,-1368,458,-1240,464,-1086,468,-1002,469,-969,469,-945,467,-924,465,-905,462,-890,458,-878,453,-868,446,-861,438,-857,430,-854,418,-852,405,-851,385,-853,0,-851,-385,-852,-410,-854,-419,-856,-427,-859,-434,-863,-440,-867,-445,-873,-450,-884,-455,-897,-460,-915,-464,-935,-466,-953,-468,-986,-469,-1058,-469,-1240,-464,-1339,-460,-1382,-457,-1414,-455,-1441,-452,-1456,-448,-1462,-445,-1468,-442,-1474,-437,-1479,-429,-1484,-419,-1488,-406,-1492,-389,-1497,-360,-1501,-330,-1505,-299,-1509,-252,-1512,-188],
'top4':[-1545,-511,-1556,-445,-1565,-378,-1572,-310,-1577,-255,-1580,-205,-1583,-143,-1584,-80,-1585,0,-1584,80,-1583,143,-1580,205,-1577,255,-1572,311,-1565,378,-1556,445,-1545,511],
'top5':[-1928,0,-1927,50,-1926,101,-1923,151,-1920,189,-1915,240,-1910,277,-1905,316,-1898,352,-1892,380,-1885,407,-1876,431,-1869,449,-1860,464,-1851,475,-1842,483,-1830,490,-1821,493,-1812,496,-1789,500,-1761,503,-1719,505,-1602,508,-1156,521,-1031,524,-948,525,-915,524,-890,523,-869,520,-854,517,-843,513,-835,508,-830,503,-827,499,-821,489,-818,482,-816,474,-812,454,-810,432,-809,400,-810,217,-811,9,-811,-199,-809,-373,-810,-412,-810,-433,-812,-454,-815,-470,-819,-483,-824,-494,-830,-503,-836,-509,-845,-514,-858,-518,-875,-521,-895,-523,-927,-524,-964,-524,-1046,-523,-1227,-519,-1637,-508,-1729,-505,-1763,-503,-1793,-499,-1815,-495,-1825,-492,-1832,-489,-1842,-483,-1846,-480,-1852,-474,-1861,-463,-1869,-448,-1878,-427,-1886,-403,-1892,-379,-1899,-349,-1905,-312,-1911,-276,-1915,-240,-1920,-192,-1923,-144,-1926,-96],
'top6':[-536,596,-455,729,-483,764,-510,800,-524,820,-527,825,-528,829,-528,833,-526,837,-523,843,-518,849,-502,865,-477,888],
'top10':[772,702,851,694,930,684,1010,674,1089,662,1167,649,1245,635,1312,621,1377,606,1443,590,1541,564,1638,537,1736,508,1833,477,1960,435,2024,414,2049,404,2069,397,2083,390,2093,385,2100,380,2105,374,2109,366,2116,350,2121,332,2126,313,2131,287,2135,261,2140,229,2144,187,2147,156,2149,117,2151,78,2152,39,2153,0,2152,-39,2151,-78,2149,-117,2147,-156,2144,-187,2140,-229,2135,-261,2131,-287,2126,-313,2121,-332,2115,-351,2109,-366,2105,-374,2100,-380,2093,-385,2083,-390,2066,-398,2046,-405,1960,-435,1833,-477,1736,-508,1638,-537,1541,-564,1443,-590,1377,-606,1312,-621,1245,-635,1167,-649,1089,-662,1010,-674,930,-684,851,-694,772,-702],
'top12':[471,0,471,14,470,22,468,27,466,30,462,32,457,33,430,37,419,39,412,41,408,45,407,49,406,55,406,86,405,101,404,107,402,111,400,115,397,118,390,123,380,126,329,137,308,143,303,145,300,147,297,150,295,154,293,162,291,174,284,265,277,320,271,363,263,413,241,533,239,546,240,551,241,556,242,559,244,563,251,569,262,574,276,580,290,584,442,626,525,648,574,659,596,663,615,665,633,666,648,665,662,664,675,661,686,656,697,651,707,644,717,636,727,627,737,616,747,603,757,589,777,556,792,530,806,503,825,462,837,434,848,406,863,363,876,320,887,276,894,247,900,217,910,154,917,100,920,73,922,45,923,0,922,-45,920,-73,917,-100,910,-154,900,-217,894,-247,887,-276,876,-320,863,-363,848,-406,837,-434,825,-462,806,-503,792,-530,777,-556,757,-589,747,-603,737,-616,727,-627,717,-636,707,-644,697,-651,686,-656,675,-660,662,-664,648,-665,633,-666,615,-665,598,-663,576,-660,525,-648,442,-626,290,-584,275,-579,261,-574,251,-569,244,-563,242,-559,241,-556,240,-551,239,-546,241,-533,263,-413,271,-363,277,-320,284,-265,291,-174,293,-162,295,-154,297,-150,300,-147,303,-145,308,-143,329,-137,380,-126,390,-123,397,-118,400,-115,402,-111,404,-107,405,-101,406,-86,406,-55,407,-49,408,-45,412,-41,418,-39,431,-37,457,-33,462,-32,466,-30,468,-27,470,-22],
'top13':[263,0,263,111,262,165,260,216,257,254,255,282,250,316,240,381,230,431,210,527,207,543,206,556,206,566,207,573,210,580,213,584,217,588,228,596,244,603,264,610,287,616,705,732,723,717,741,701,757,685,774,668,789,651,804,634,819,616,832,598,858,560,882,521,903,480,922,439,939,396,947,374,961,330,973,285,981,251,986,229,993,186,999,132,1002,77,1004,11,1003,-55,1001,-110,995,-164,991,-197,988,-219,979,-262,967,-307,961,-330,947,-374,931,-417,913,-460,903,-480,882,-521,858,-560,832,-598,819,-616,804,-634,789,-651,774,-668,757,-685,741,-701,723,-717,705,-732,287,-616,264,-610,244,-603,227,-595,217,-588,213,-584,210,-580,207,-573,206,-566,206,-556,207,-543,210,-527,230,-431,240,-381,250,-316,255,-282,257,-254,260,-216,262,-165],
'top14':[-1794,-499,-1787,-539,-1784,-565,-1784,-585,-1785,-595,-1787,-603,-1789,-611,-1793,-620,-1804,-646,-1820,-675,-1846,-720],
'top18':[-1704,-46,-1704,-104,-1701,-162,-1698,-220,-1693,-278,-1686,-336,-1678,-393,-1669,-451,-1658,-508],
'top19':[-1927,-46,-1585,-46],
'top26':[-1794,499,-1787,539,-1784,565,-1784,585,-1785,595,-1787,603,-1789,611,-1793,621,-1804,646,-1820,675,-1846,721],
'top30':[-1704,46,-1704,104,-1701,162,-1698,220,-1693,278,-1686,336,-1678,393,-1669,451,-1658,508],
'top31':[-1927,46,-1585,46],
'top32':[-439,730,-520,596],
'top37':[1793,804,1773,814,1756,821,1735,828,1718,832,1698,835,1680,835,1665,834,1649,831,1633,826,1620,820,1607,811,1598,802,1591,792,1585,780,1582,771,1581,765,1580,751,1580,738,1583,721,1589,705,1596,688,1607,672,1618,657,1632,642,1646,629,1660,618,1678,606,1698,595,1718,587,1737,580,1754,576,1774,573,1791,572,1802,572,1813,573,1824,575,1833,578,1844,582,1853,586,1862,592,1867,596,1875,603,1879,608,1885,617,1888,623,1892,633,1894,639,1895,651,1896,659,1895,668,1894,679,1892,687,1888,698,1880,716,1875,725,1866,739,1853,755,1846,763,1835,774],
'top39':[-1608,-831,-1346,-932],
'top41':[-1993,-525,-1956,-538,-1917,-550,-1879,-561,-1840,-571,-1800,-581,-1748,-593,-1683,-607,-1637,-616,-1590,-625,-1519,-637,-1399,-656,-1278,-673,-1114,-693],
'top47':[-1608,831,-1346,932],
'top48':[612,799,725,804,838,807,951,808,1064,807,1177,803,1289,797,1395,789,1500,779],
'top49':[-1993,525,-1956,538,-1917,550,-1879,561,-1840,571,-1800,581,-1748,593,-1683,607,-1637,616,-1590,625,-1519,638,-1399,656,-1278,673,-1114,693],
'top50':[-811,909,-777,893,-750,881,-722,870,-701,862,-679,856,-657,850,-637,847,-614,844,-588,842,-552,842,-510,843,-467,844,-423,846,-366,850,-237,861],
'top51':[1612,918,1682,892,1735,871,1778,853,1820,832,1855,813,1869,803,1883,793,1906,775,1918,763,1926,755,1949,727,1958,714,1967,701,1975,687,1985,670,2003,631,2034,559,2057,498,2068,468,2078,437,2092,385],
'top52':[1843,567,1858,566,1875,567,1898,570,1909,573,1920,576,1935,583,1944,590,1948,594,1955,602,1958,607,1961,613,1964,621,1965,630,1966,638,1965,647,1963,656,1961,664,1958,673,1953,683,1948,692,1942,701,1934,711,1917,731,1895,751,1870,770,1842,790],
'top53':[1689,623,1704,625,1714,629,1719,631,1722,634,1728,640,1731,648,1734,658,1737,680,1739,704,1740,732,1740,760,1739,774,1737,787,1732,798,1729,803,1725,808,1720,812,1714,815,1704,820],
'top54':[1076,334,1208,317,1338,302,1421,293,1548,282,1674,272,1801,265,1927,259,2093,254],
# rr : plan coté the-blueprints (aperçu), repère du modèle, mm : profil (x,z), face et arrière (y,z), dessus (x,y)
'rr_side_vitre_av':[222,1728,206,1733,188,1735,133,1729,-138,1728,-156,1725,-165,1722,-172,1716,-177,1708,-181,1689,-175,1652,-89,1305,-82,1289,-71,1278,-45,1269,-17,1266,457,1255,476,1257,496,1263,521,1280,541,1300,549,1316,553,1335,565,1403,566,1422,559,1449,540,1484,527,1498,499,1523,375,1624,277,1698,261,1708,229,1724],
'rr_side_vitre_ar':[-363,1715,-379,1722,-397,1724,-668,1722,-734,1729,-762,1726,-799,1726,-855,1720,-874,1715,-882,1709,-889,1702,-898,1684,-900,1656,-894,1590,-889,1496,-879,1346,-873,1318,-861,1302,-853,1297,-834,1290,-807,1287,-639,1282,-500,1276,-351,1273,-332,1274,-314,1279,-306,1285,-301,1293,-299,1303,-299,1332,-344,1677,-348,1695,-357,1710],
'rr_side_custode_porte':[-940,1709,-961,1713,-1042,1711,-1056,1706,-1064,1693,-1076,1649,-1104,1559,-1111,1522,-1120,1448,-1140,1376,-1142,1347,-1140,1327,-1133,1309,-1126,1302,-1109,1294,-1091,1290,-960,1287,-940,1292,-930,1297,-923,1305,-918,1314,-914,1334,-914,1353,-919,1447,-919,1504,-922,1580,-931,1684,-936,1705],
'rr_side_custode':[-1247,1671,-1253,1676,-1261,1678,-1278,1679,-1534,1673,-1647,1662,-1662,1656,-1668,1651,-1678,1637,-1745,1491,-1812,1376,-1819,1358,-1821,1348,-1820,1338,-1816,1328,-1809,1320,-1799,1315,-1780,1311,-1760,1310,-1446,1310,-1426,1312,-1404,1321,-1386,1335,-1369,1361,-1250,1599,-1242,1617,-1238,1636,-1238,1646,-1243,1665],
'rr_front_parebrise':[-7,1277,-460,1280,-655,1287,-692,1290,-748,1304,-794,1307,-809,1310,-813,1313,-815,1319,-813,1334,-792,1395,-774,1429,-768,1447,-756,1502,-721,1609,-710,1635,-694,1669,-670,1709,-657,1723,-649,1728,-632,1734,-595,1738,-530,1740,-391,1744,-234,1743,-206,1742,-160,1736,-142,1735,-40,1742,34,1736,137,1734,165,1736,221,1743,361,1744,501,1742,613,1736,641,1732,649,1728,664,1717,685,1686,717,1618,810,1342,815,1326,813,1313,802,1308,748,1303,693,1289,656,1285,461,1281,378,1282,276,1279,1,1277],
'rr_front_phare_d':[-852,1055,-844,1056,-640,1046,-566,1044,-558,1042,-553,1038,-547,1024,-545,995,-547,967,-553,953,-558,948,-583,942,-779,941,-806,944,-827,953,-836,962,-839,969,-846,995,-853,1052],
'rr_front_phare_g':[853,1055,844,1056,687,1048,621,1043,602,1044,574,1050,565,1050,558,1047,553,1041,547,1025,545,995,547,967,553,953,558,949,583,943,667,938,723,946,742,947,797,938,815,938,830,945,839,959,846,995,853,1052],
'rr_front_calandre':[-7,826,-162,825,-293,829,-479,831,-494,832,-499,834,-503,838,-505,851,-495,897,-495,926,-492,984,-494,1031,-492,1046,-489,1051,-481,1055,-384,1053,-291,1055,475,1055,486,1054,489,1051,493,1039,494,974,503,917,505,879,505,844,499,834,494,832,479,831,1,826],
'rr_front_prise':[-7,428,-476,429,-763,433,-779,438,-796,447,-809,457,-813,462,-816,476,-819,552,-824,599,-823,616,-821,624,-813,635,-802,641,-788,642,-86,645,-21,643,53,645,802,641,813,636,818,630,824,616,827,599,822,494,819,468,811,455,797,444,780,436,754,432,478,429,339,428,283,432,173,428,1,428],
'rr_rear_lunette':[4,1299,149,1300,213,1308,260,1302,279,1301,548,1306,573,1310,578,1314,584,1327,587,1401,585,1514,583,1533,577,1550,561,1575,536,1606,521,1618,505,1623,440,1636,393,1642,56,1648,-215,1646,-393,1642,-440,1637,-505,1624,-521,1618,-529,1613,-542,1599,-561,1575,-572,1559,-581,1542,-591,1505,-592,1486,-590,1458,-590,1401,-585,1335,-582,1319,-578,1314,-573,1310,-548,1306,-353,1302,-4,1299],
'rr_rear_bandeau':[4,1116,46,1123,74,1125,418,1124,668,1121,687,1120,730,1110,736,1112,739,1115,741,1120,740,1135,729,1182,726,1186,717,1190,684,1192,268,1196,194,1196,120,1192,37,1196,-305,1196,-718,1191,-728,1188,-735,1170,-744,1127,-742,1115,-737,1112,-723,1113,-696,1119,-668,1121,-204,1125,-56,1124,-4,1116],
'rr_rear_feu_d':[741,1193,710,1191,705,1189,701,1185,697,1172,698,1135,712,1089,714,1061,714,921,710,837,702,790,703,768,706,765,711,763,729,765,737,768,744,791,749,818,751,883,748,1023,739,1163,742,1191],
'rr_rear_feu_g':[-740,1191,-717,1191,-705,1189,-701,1185,-697,1172,-698,1135,-714,1089,-717,1070,-717,846,-710,765,-718,762,-730,763,-739,766,-741,770,-748,800,-751,827,-751,1033,-741,1189],
'rr_top_toit_vitre':[187,-641,127,-639,-586,-638,-771,-632,-1151,-627,-1178,-627,-1202,-631,-1204,-630,-1206,-620,-1207,-594,-1208,-93,-1206,-28,-1207,37,-1208,353,-1207,594,-1205,626,-1202,631,-1169,627,-901,633,-808,632,-521,637,-206,639,25,639,90,642,164,640,178,639,185,636,195,548,201,418,201,-362,198,-427,202,-474,197,-548,187,-613,188,-639],
}
# PLC-END
# PLC-CY-BEGIN : courbes du plan coté (dimensions.com, Cayenne Coupé 9Y3) recalées sur les cotes officielles, en mm : clé = vue (side, front, rear, top) + indice du dessin dans sa vue ; (a,b) = (x,z) en profil, (y,z) en face et arrière, (x,y) en dessus
PLCC={'cy':{
'side3':[-2324,1120,-2310,1118,-2285,1116,-2250,1112,-2068,1095,-1950,1082,-1927,1080,-1914,1078,-1913,1077,-1911,1077,-1907,1074,-1907,1072,-1908,1072,-1908,1071,-1929,1050,-1934,1046,-1939,1043,-1945,1037,-1948,1035,-1949,1035,-1952,1032,-1953,1032,-1954,1031,-1956,1031,-1959,1029,-1962,1029,-1965,1028,-1972,1028,-1976,1027,-2004,1027,-2335,1032],
'side4':[68,985,1107,946],
'side5':[-930,1022,-179,994],
'side9':[-1868,1088,-1619,853],
'side10':[1946,664,1921,704,1893,741,1862,776,1828,808,1792,837,1754,863,1713,886,1671,906,1628,922,1583,935,1537,944,1490,950,1453,951,1416,951,1379,947,1342,942,1307,934,1271,923,1237,911,1203,896,1170,879,1138,860,1108,839,1066,805,1053,793,1029,769,996,730,966,688,957,673,949,658,946,654,944,649,941,644,939,639,936,635,934,630,931,625,927,615,924,610,919,597,916,591,916,589,912,580,912,578,911,578,911,576,910,576,910,575,908,572,902,566,896,563,894,563,892,562,428,577,0,592,-889,621,-890,622,-898,622,-898,623,-901,623,-902,624,-907,625,-910,627,-912,627,-927,638,-935,649,-938,656,-946,669,-949,676,-957,689,-978,720,-999,747,-1017,768,-1036,787,-1045,797,-1075,824,-1086,832,-1096,841,-1123,860,-1151,878,-1180,894,-1210,908,-1240,921,-1271,932,-1303,941,-1335,948,-1368,954,-1401,958,-1434,959,-1467,959,-1498,957,-1528,954,-1559,949,-1589,943,-1648,926,-1676,915,-1704,903,-1732,889,-1758,874,-1784,858,-1821,832,-1826,827,-1832,823,-1837,818,-1854,804,-1874,784,-1875,784,-1875,783,-1876,783,-1876,782,-1877,781,-1878,781,-1878,780,-1879,780,-1879,779,-1892,766,-1892,765,-1893,765,-1893,764,-1894,764,-1894,763,-1895,762,-1896,762,-1899,759,-1901,756,-1921,742,-1925,741,-1928,739,-1943,734,-1950,733,-1952,732,-1959,732,-1961,731,-1971,731,-1977,732,-2016,733,-2045,735,-2079,736,-2150,740,-2183,741,-2213,743,-2236,744,-2252,744,-2258,745],
'side27':[-281,1572,-181,1186],
'side28':[-416,1569,-368,1193],
'side29':[-230,281,-220,389,-216,443,-210,551,-208,606,-208,714,-210,769,-213,823,-217,877,-224,939,-226,948,-230,975,-234,992,-235,1001,-239,1019,-244,1036,-247,1049,-267,1114,-281,1152,-285,1165,-295,1190],
'side30':[-357,1571,-295,1190],
'side31':[-1064,1220,-1076,1353,-1077,1353,-1077,1361,-1076,1362,-1076,1369,-1075,1371,-1075,1374,-1074,1375,-1074,1378,-1073,1379,-1072,1384,-1070,1387,-1070,1389,-1069,1389,-1066,1397,-1057,1414,-1041,1448,-1023,1483],
'side32':[-1293,857,-1302,912,-1304,931,-1310,970,-1317,1027,-1320,1083,-1320,1101,-1319,1104,-1319,1113,-1318,1116,-1318,1119,-1317,1124,-1314,1131,-1313,1136,-1308,1147,-1302,1156,-1299,1159,-1290,1171,-1282,1179,-1279,1181,-1275,1186,-1260,1198,-1255,1203,-1250,1206,-1240,1214,-1219,1229],
'side33':[-1219,1229,-1092,1464],
'side34':[694,1147,813,1144,803,1156,801,1157,795,1163,793,1164,792,1166,741,1207,689,1246,676,1255,663,1265,637,1283,601,1307,583,1318,547,1342,529,1353,473,1386,417,1416,367,1440,334,1455,283,1476,266,1482,249,1489,214,1501,189,1509,163,1516,138,1524,60,1542,34,1547,-19,1555,-46,1559,-72,1561,-99,1564,-159,1568,-281,1572,-312,1572,-434,1568,-564,1558,-664,1548,-814,1527,-863,1518,-962,1498,-1011,1486,-1072,1470,-1084,1466,-1097,1463,-1161,1443,-1210,1426,-1236,1415,-1245,1412,-1299,1388,-1307,1385,-1320,1379,-1335,1371,-1345,1367,-1366,1357,-1375,1351,-1387,1345,-1391,1342,-1399,1338,-1406,1332,-1410,1330,-1420,1321,-1421,1319,-1426,1314,-1428,1310,-1430,1308,-1435,1298,-1435,1296,-1437,1293,-1437,1289,-1438,1287,-1438,1273,-1437,1272,-1436,1268,-1435,1267,-1433,1262,-1428,1257,-1424,1254,-1419,1252,-1417,1250,-1412,1249,-1404,1246,-1363,1240,-1356,1240,-1321,1236,-1217,1229,-1089,1222,-781,1208,-256,1187,229,1170,467,1161],
'side37':[489,1140,407,1144,-415,1174,-793,1189,-962,1196,-1221,1209,-1295,1214,-1303,1215,-1311,1215,-1336,1218,-1344,1218,-1393,1224,-1402,1226,-1406,1226,-1445,1235,-1449,1237,-1451,1237,-1455,1239,-1457,1239,-1469,1245,-1470,1246,-1471,1246,-1473,1248,-1476,1249,-1482,1255,-1482,1256,-1485,1260,-1485,1261,-1487,1264,-1487,1266,-1488,1268,-1488,1278,-1487,1280,-1487,1283,-1486,1284,-1484,1291,-1480,1298,-1476,1303,-1475,1306,-1467,1314,-1465,1317,-1458,1323,-1455,1327,-1443,1336,-1440,1339,-1424,1351,-1403,1363,-1387,1373,-1378,1377,-1361,1386,-1317,1406,-1276,1423,-1247,1434,-1176,1459,-1162,1463,-1148,1468,-1067,1492,-1026,1503,-985,1513,-903,1531,-861,1539,-819,1546,-778,1552,-736,1559,-612,1574,-572,1578,-451,1587,-410,1589,-288,1592,-207,1590,-167,1588,-110,1585,-15,1575,42,1566,86,1557,112,1551,164,1537,240,1513,265,1504,340,1474,400,1447,469,1411,554,1361,570,1351,584,1341,627,1314,655,1294,669,1285,711,1255,738,1235,757,1219,771,1209,784,1198,791,1193,797,1187,804,1182,816,1170,818,1169,825,1161,826,1159,830,1156,836,1145,838,1143,843,1133,843,1131,847,1122],
'side42':[859,268,862,295,866,352,869,382,881,564,884,643,884,667,885,692,885,841,882,923,881,932,881,942,880,951,879,980,874,1031,872,1043,872,1048,870,1056,870,1060,863,1089,861,1092,857,1104,847,1122],
'side97':[-1887,474,-1916,477,-1926,477,-1976,482,-1986,484,-2007,486,-2008,487,-2013,487,-2014,488,-2017,488,-2022,490,-2024,490,-2025,491,-2027,491,-2027,492,-2029,492,-2031,494,-2032,494,-2034,496,-2035,496,-2035,497,-2036,497,-2036,498,-2037,498,-2037,499,-2038,499,-2042,503,-2046,509,-2051,514,-2057,523,-2065,533,-2068,535,-2072,541,-2075,543,-2077,546,-2082,551,-2085,553,-2087,556,-2103,568,-2110,572,-2119,576,-2120,577,-2122,577,-2134,581,-2137,581,-2139,582,-2144,583,-2150,583,-2169,586,-2175,586,-2195,588,-2207,588,-2224,590,-2240,590,-2259,591,-2280,593,-2350,596,-2372,598,-2439,602,-2440,603,-2445,603,-2446,604,-2449,604,-2450,605,-2453,605,-2454,606,-2457,607,-2457,608,-2458,608,-2461,611,-2461,612,-2463,615,-2463,617,-2464,618,-2464,622,-2465,623,-2465,681,-2466,690,-2465,698,-2465,725,-2464,727,-2464,733,-2463,734,-2462,742,-2461,743,-2460,747,-2452,763,-2447,770,-2445,774,-2405,822,-2390,842,-2388,846,-2382,854,-2376,868,-2375,873,-2374,875,-2374,877,-2373,879,-2372,884,-2372,888,-2371,890,-2371,897,-2370,899,-2370,957,-2371,966,-2371,976,-2374,1005,-2374,1014],
'side98':[-1871,1077,-1877,1066,-1880,1062,-1886,1056,-1888,1053,-1896,1045,-1898,1042,-1904,1037,-1906,1034,-1915,1027,-1923,1019,-1939,1008,-1946,1004,-1958,1001,-1960,1000,-1965,1000,-1967,999,-2075,999,-2117,1000,-2245,1000,-2282,1001,-2341,1001,-2343,1002,-2351,1002,-2353,1003,-2357,1003,-2359,1004,-2361,1004,-2362,1005,-2364,1005,-2364,1006,-2366,1006,-2367,1007,-2368,1007,-2371,1010,-2372,1010,-2372,1011,-2374,1013,-2374,1014,-2377,1018,-2377,1020,-2378,1021,-2378,1024,-2379,1025,-2379,1029,-2380,1032,-2380,1046,-2381,1048,-2381,1074,-2380,1081,-2380,1095,-2379,1102,-2379,1109,-2375,1138,-2374,1139,-2374,1142,-2373,1143,-2372,1148,-2371,1148,-2371,1149,-2370,1150,-2370,1151,-2369,1151,-2369,1152,-2368,1152,-2365,1154,-2363,1154,-2363,1155,-2355,1155,-2355,1156,-2352,1156,-2351,1155,-2337,1155,-2336,1154,-2253,1146,-2100,1130,-2062,1125,-1994,1118,-1925,1109,-1918,1107,-1903,1105,-1902,1104,-1898,1104,-1886,1100,-1883,1100,-1883,1099,-1881,1099,-1880,1098,-1878,1098,-1876,1096,-1874,1096,-1874,1095,-1873,1095,-1869,1091,-1869,1090,-1868,1089,-1868,1082,-1869,1081,-1869,1079,-1870,1078,-1870,1077,-1871,1077],
'side99':[573,1126,579,1115,580,1111,586,1099,596,1081,597,1081,599,1076,600,1076,600,1075,602,1073,602,1072,603,1072,603,1071,604,1071,604,1070,606,1070,606,1069,608,1069,609,1068,612,1068,612,1067,616,1067,617,1066,625,1066,627,1065,664,1065,666,1066,671,1066,672,1067,676,1067,678,1068,684,1069,688,1071,690,1071,700,1077,702,1080,704,1081,704,1082,705,1082,705,1083,706,1083,706,1084,707,1084,707,1086,708,1087,708,1098,707,1099,705,1112,693,1150,690,1156,688,1162,682,1174],
'side100':[680,1166,678,1163,676,1158,670,1150,660,1143,649,1137,636,1133,633,1133,627,1131,609,1128,603,1128,585,1126,541,1126,536,1127,531,1127,507,1132,494,1137,487,1141,475,1151,470,1157,462,1171,458,1185,457,1193,457,1202,458,1213,459,1215,459,1218,461,1223,461,1226,467,1241,470,1245,472,1250,475,1254,479,1258,480,1260,482,1261,486,1265,492,1269,495,1270,498,1272,514,1277,521,1277,524,1278,538,1278,541,1277,548,1277,557,1275,561,1275,585,1269,590,1267,605,1263,620,1257,625,1254,632,1251,649,1241,661,1231,663,1228,671,1220,673,1217,677,1210,681,1200,683,1193,684,1183,683,1181,683,1175,680,1168,680,1166],
'side104':[-1193,1020,-1190,1015,-1184,1009,-1183,1007,-1174,1001,-1172,1000,-1170,1000,-1167,998,-1165,998,-1164,997,-1162,997,-1160,996,-1158,996,-1151,994,-1147,994,-1135,992,-1127,992,-1123,991,-1107,991,-1104,990,-1059,990,-1057,991,-1051,991,-1049,992,-1046,992,-1045,993,-1043,993,-1042,994,-1037,995,-1033,998,-1030,999,-1029,1001,-1022,1006,-1018,1012],
'side105':[-1190,1054,-1187,1057,-1184,1058,-1184,1059,-1182,1059,-1181,1060,-1179,1060,-1177,1061,-1173,1061,-1172,1062,-1162,1062,-1158,1063,-1125,1063,-1121,1062,-1098,1062,-1080,1060,-1061,1059,-1041,1056,-1039,1055,-1036,1055,-1034,1054,-1029,1053,-1019,1048,-1017,1046],
'side106':[-1229,1039,-1229,1034,-1228,1033,-1228,1031,-1227,1030,-1227,1029,-1226,1029,-1226,1028,-1224,1026,-1224,1025,-1223,1025,-1223,1024,-1222,1024,-1217,1021,-1213,1021,-1209,1020,-1198,1020,-1032,1012,-1002,1012,-1001,1013,-997,1013,-996,1014,-993,1014,-992,1015,-990,1015,-987,1017,-985,1017,-985,1018,-982,1019,-982,1020,-981,1020,-978,1023,-978,1024,-977,1025,-977,1030,-981,1036,-983,1036,-986,1039,-989,1040,-990,1041,-992,1041,-993,1042,-995,1042,-996,1043,-999,1044,-1003,1044,-1004,1045,-1008,1045,-1010,1046,-1020,1046,-1047,1048,-1067,1048,-1090,1049,-1114,1051,-1215,1055,-1216,1054,-1218,1054,-1219,1053,-1222,1052,-1223,1051,-1223,1050,-1224,1050,-1226,1048,-1226,1047,-1227,1047,-1227,1045,-1229,1042,-1229,1039],
'side107':[-144,969,-137,959,-127,952,-120,948,-118,948,-117,947,-111,946,-110,945,-106,945,-98,943,-94,943,-90,942,-82,942,-78,941,-66,941,-62,940,-42,940,-38,939,-25,939,-21,940,-7,940,-5,941,-1,941,1,942,4,942,10,944,19,949,23,952,28,959,31,961],
'side108':[-142,1004,-141,1004,-141,1005,-140,1005,-138,1007,-137,1007,-134,1009,-132,1009,-131,1010,-128,1010,-127,1011,-123,1011,-118,1012,-104,1012,-100,1013,-95,1013,-90,1012,-62,1012,-55,1011,-43,1011,-37,1010,-25,1010,-13,1008,-7,1008,8,1006,12,1004,15,1004,19,1002,22,1002,32,996],
'side109':[-180,988,-180,983,-179,982,-179,980,-178,979,-178,978,-177,978,-177,977,-175,975,-175,974,-174,974,-169,971,-167,971,-166,970,-149,970,17,962,27,962,31,961,40,961,41,962,49,962,50,963,54,963,55,964,60,965,61,966,66,968,66,969,69,970,69,971,72,975,72,979,71,980,70,983,69,983,64,988,62,988,60,990,58,990,57,991,51,993,49,993,43,995,36,995,36,996,18,996,-148,1004,-159,1004,-164,1005,-164,1004,-169,1004,-170,1003,-171,1003,-171,1002,-173,1002,-173,1001,-174,1001,-175,1000,-175,999,-176,999,-176,998,-177,998,-177,997,-178,996,-178,995,-179,995,-179,993,-180,992,-180,988],
'side110':[987,1144,1011,1133,1044,1121,1052,1119,1060,1116,1077,1112,1086,1111,1105,1107,1110,1107,1135,1104,1145,1104,1165,1102,1186,1101,1207,1101,1406,1092,1508,1083,1542,1079,1643,1065,1778,1041,1811,1034],
'side111':[2071,855,2041,865,2012,877,1998,884,1984,890,1942,913,1902,937,1897,941,1874,956,1869,960,1863,963,1847,975,1828,991,1826,992,1812,1006,1811,1008,1808,1011,1807,1014,1805,1017,1805,1020,1804,1022,1804,1024,1805,1025,1805,1028,1806,1028,1806,1030,1808,1032,1809,1032,1809,1033,1810,1033,1810,1034,1811,1034,1816,1037,1818,1037,1819,1038,1822,1038,1823,1039,1852,1039,1855,1038,1860,1038,1863,1037,1866,1037,1924,1025,1946,1020,1990,1008,2078,980,2121,964,2164,947,2185,937,2196,933,2217,922,2238,912,2279,888,2298,874,2308,867,2309,867,2313,863,2313,862,2314,862,2318,858,2318,857,2319,856,2319,854,2320,854,2320,848,2319,848,2319,847,2315,844,2313,844,2312,843,2309,843,2307,842,2302,842,2300,841,2248,841,2236,842,2224,842,2212,843,2152,845,2142,846,2130,846,2127,847,2118,847,2115,848,2106,848,2103,849,2088,851,2083,852,2074,855,2071,855],
'side112':[-2465,722,-2448,722,-2443,723,-2426,723,-2420,724,-2409,724,-2403,725,-2398,725,-2396,726,-2391,726,-2386,727,-2381,729,-2379,729,-2363,736,-2353,742,-2349,746,-2344,749,-2339,754,-2331,760,-2321,770,-2317,773,-2314,777,-2310,780,-2294,796,-2290,801,-2287,803,-2285,806,-2281,810,-2278,815,-2273,820,-2266,832,-2266,834,-2263,841,-2263,844,-2262,845,-2262,850,-2261,851,-2260,867,-2260,910,-2261,921,-2262,954,-2264,975,-2264,996,-2263,997,-2263,999,-2262,1000,-2262,1001,-2260,1003,-2260,1005,-2257,1008,-2257,1009,-2237,1033,-2237,1034,-2233,1041,-2233,1043,-2232,1044,-2232,1047,-2231,1048,-2231,1058,-2230,1064,-2230,1082,-2229,1088,-2229,1107,-2227,1127,-2226,1128,-2226,1131,-2225,1132,-2225,1134,-2223,1136,-2223,1137,-2220,1140,-2219,1140,-2219,1141,-2217,1143,-2215,1144,-2214,1146,-2190,1164,-2161,1182,-2151,1189,-2111,1213,-2083,1231],
'side113':[-2069,538,-2169,542,-2234,546,-2265,547,-2313,550,-2328,550,-2333,551,-2337,551,-2338,552,-2340,552,-2341,553,-2346,555,-2346,556,-2347,556,-2347,557,-2348,557,-2348,558,-2349,558,-2351,560,-2351,561,-2352,561,-2352,563,-2353,563,-2353,564,-2358,572,-2362,581,-2365,585,-2369,592,-2371,597,-2372,598],
'side114':[-1899,246,-1809,246],
'side118':[-2461,471,-2460,467,-2460,458,-2459,454,-2459,449,-2457,440,-2457,436,-2453,419,-2453,416,-2452,415,-2451,412,-2450,412,-2449,409,-2448,409,-2448,408,-2445,407,-2445,406,-2443,406,-2442,405,-2438,405,-2436,404,-2414,404],
'side119':[-2271,332,-2279,333,-2287,333,-2296,334,-2338,336,-2374,340,-2375,341,-2378,341,-2381,343,-2383,343,-2383,344,-2386,345,-2386,346,-2387,346,-2387,347,-2388,347,-2389,348,-2389,349,-2390,349,-2390,350,-2392,352,-2392,353,-2394,355,-2398,362,-2398,364,-2401,369,-2403,375,-2405,377,-2412,396,-2415,405,-2415,407,-2417,412,-2417,416,-2418,417,-2418,423,-2417,423,-2417,425,-2416,425,-2416,426,-2415,426,-2415,427,-2413,427,-2412,428,-2409,428,-2408,429,-2403,429,-2399,430,-2385,430,-2381,431,-2348,431],
'front3':[0,803,-621,805,-636,806,-698,807,-722,808,-745,808,-768,809,-843,809,-845,808,-851,808,-853,807,-859,807,-860,806,-863,806,-864,805,-869,804,-875,800,-876,800,-876,799,-877,799,-881,795,-881,794,-886,787,-886,785,-888,782,-888,780,-890,775,-892,763,-893,761,-893,758,-894,756,-894,751,-895,748,-896,740,-896,733,-898,719,-900,684,-901,678,-901,664,-902,659,-902,642,-903,637,-903,580,-902,577,-902,572,-901,570,-901,567,-897,557,-891,548,-889,546,-888,546,-884,542,-881,541,-879,539,-875,538,-868,535,-862,533,-860,533,-855,531,-852,531,-847,529,-778,519,-750,517,-736,515,-708,513,-695,513,-588,508,-471,506,-44,506,0,505,44,506,471,506,588,508,695,513,708,513,778,519,847,529,852,531,855,531,860,533,862,533,868,535,878,539,885,543,893,550,897,556,897,558,899,561,899,563,900,564,900,566,901,568,901,571,902,573,902,578,903,580,903,634,902,642,902,660,900,686,900,695,899,699,899,709,898,713,898,718,895,742,895,747,894,751,894,756,893,758,893,762,891,768,890,775,887,784,885,787,883,792,881,795,877,799,876,799,876,800,875,800,871,803,870,803,867,805,864,805,862,806,859,806,858,807,854,807,852,808,845,808,843,809,767,809,744,808,721,808,698,807,636,806,621,805,0,803],
'front4':[122,748,122,720],
'front5':[379,749,379,720],
'front6':[122,698,122,552],
'front7':[379,698,379,552],
'front8':[701,1152,671,1134,616,1092,589,1069,564,1045,540,1020,496,967,475,939,456,911,438,881,421,851],
'front9':[254,1170,238,1116,224,1062,212,1007,207,979,203,951,200,924,197,896,195,868,194,840],
'front10':[970,830,953,850,935,868,929,875,897,903],
'front14':[871,952,871,949,872,946,872,933,873,930,872,927,872,916,871,915,871,912,870,911,870,908,868,906,866,901,865,900,864,900,864,899,863,898,862,898,862,897,861,896,860,896,860,895,859,895,857,893,856,893,853,891,851,891,848,889,845,889,844,888,841,888,840,887,836,887,835,886,786,881,777,881,758,879,740,879,731,878,675,878,671,879,664,879,663,880,658,880,657,881,654,881,653,882,651,882,650,883,647,884,647,885,646,885,646,886,645,886,644,887,644,888,643,888,643,890,642,890,642,893,641,894,641,913,642,916,642,924,643,926,643,931,645,938,645,942,647,951,649,955,651,964,653,968,654,972,658,980,661,983,662,986,666,991,674,999,679,1003,685,1005,688,1007],
'front15':[804,940,804,936,802,934,801,931,800,930,799,930,798,929,798,928,797,928,792,925,790,925,789,924,740,924,737,926,735,926,729,930,729,931,726,935,726,938,725,938,725,968,726,969,726,972,734,980,736,980,737,981,740,982,743,982,743,983,786,983,787,982,790,982,791,981,793,981,794,980,797,979,797,978,798,978,801,975,801,974,802,974,802,973,803,972,803,970,804,970,804,940],
'front28':[858,1130,835,1189,798,1288,758,1391,709,1513,706,1518,704,1524,701,1529,699,1535,689,1557,683,1568,672,1591,668,1597,667,1600,665,1602,656,1616,649,1623,648,1625,633,1636,627,1639,625,1639,611,1645,608,1645,600,1648,597,1648,591,1650,583,1651,577,1653,567,1654,550,1658,527,1661,512,1662,492,1665,484,1665,410,1671,286,1675,243,1675,200,1676,36,1676,0,1677,-36,1676,-200,1676,-243,1675,-286,1675,-370,1673,-410,1671,-484,1665,-492,1665,-512,1662,-527,1661,-543,1659,-546,1658,-550,1658,-557,1656,-560,1656,-567,1654,-577,1653,-583,1651,-586,1651,-597,1648,-600,1648,-608,1645,-611,1645,-617,1642,-619,1642,-633,1636,-648,1625,-649,1623,-656,1616,-672,1591,-673,1588,-675,1585,-676,1582,-689,1557,-694,1546,-696,1540,-699,1535,-701,1529,-704,1524,-708,1513,-720,1486,-758,1391,-798,1288,-835,1189,-858,1130],
'front30':[-452,552,-541,553,-571,554,-602,554,-663,556,-693,558,-723,559,-783,563,-812,566,-817,567,-821,567,-826,568,-831,568,-835,569,-840,569,-849,571,-853,571,-869,574,-870,575,-875,576,-875,577,-877,577,-877,578,-879,578,-879,579,-880,579,-880,580,-881,580,-881,581,-882,581,-883,584,-884,584,-884,585,-885,586,-885,588,-886,589,-886,591,-887,592,-887,596,-888,598,-888,603,-889,606,-889,650,-888,659,-888,677,-882,732,-882,736,-881,738,-881,741,-879,747,-879,750,-877,754,-877,756,-876,757,-873,764,-870,768,-865,773,-858,777,-843,782,-840,782,-837,783,-830,783,-827,784,-814,784,-811,785,-801,785,-546,781,-273,779,149,779,289,780,427,780,562,782,828,784,831,783,835,783,838,782,842,782,847,781,856,778,864,774,865,772,867,771,872,766,876,759,876,757,878,753,878,751,879,749,879,747,882,737,882,733,884,723,884,715,885,712,885,705,888,676,888,665,889,659,889,607,888,604,888,597,887,596,887,592,886,591,886,588,885,587,884,584,882,582,882,581,881,581,881,580,880,580,880,579,879,579,879,578,878,578,875,576,873,576,872,575,870,575,869,574,866,574,864,573,856,572,855,571,851,571,841,569,742,560,731,560,662,556,584,554,379,552,-452,552],
'front32':[-452,638,452,638],
'front33':[452,617,-452,617],
'front34':[-452,720,452,720],
'front35':[452,698,-452,698],
'front36':[-809,1155,-689,1499,-683,1513,-683,1515,-677,1527,-677,1529,-673,1537,-671,1539,-669,1543,-660,1552,-652,1558,-651,1558,-646,1561,-641,1562,-640,1563,-637,1563,-631,1565,-627,1565,-625,1566,-621,1566,-619,1567,-615,1567,-611,1568,-606,1568,-601,1569,-596,1569,-580,1571,-570,1571,-565,1572,-556,1572,-511,1575,-373,1581,-136,1586,-90,1586,-44,1587,44,1587,90,1586,136,1586,373,1581,511,1575,556,1572,565,1572,582,1570,593,1570,604,1568,619,1567,621,1566,626,1566,628,1565,636,1564,638,1563,640,1563,641,1562,643,1562,644,1561,646,1561,647,1560,652,1558,657,1554,661,1552,662,1550,671,1540,674,1535,675,1532,678,1527,678,1525,680,1522,680,1520,681,1519,686,1504,695,1482,717,1417,745,1339,758,1299,772,1261,809,1155],
'front37':[509,884,441,883,279,883,189,882,-189,882,-279,883,-440,883,-509,884],
'front38':[924,1055,946,1019,958,993,964,975,964,973,967,963,967,959,968,957,968,950,969,948,969,937,970,934,970,837,969,805,969,771,968,737,967,648,966,626,966,596,965,580,965,548,964,532,964,515,961,465,957,434,953,417,953,414,949,403,949,400,946,395,943,387,940,384,939,381,938,381,934,377,933,377,933,376,932,375,931,375,928,373,926,373,923,371,921,371,911,368,908,368,906,367,875,365,857,365,837,364,640,364,636,365,623,365,621,366,616,366,614,367,608,367,606,368,604,368,603,369,601,369,600,370,595,371,592,373,590,373,578,381,570,389,568,390,555,405,530,427,513,436,507,438,485,443,477,443,472,444,-472,444,-477,443,-485,443,-507,438,-513,436,-530,427,-555,405,-568,390,-570,389,-572,386,-574,385,-578,381,-590,373,-591,373,-594,371,-596,371,-597,370,-602,369,-603,368,-608,368,-617,366,-621,366,-626,365,-635,365,-639,364,-849,364,-906,367,-908,368,-912,368,-914,369,-920,370,-925,372,-928,374,-930,374,-932,376,-933,376,-936,379,-937,379,-937,380,-943,387,-951,407,-951,410,-953,415,-953,418,-959,448,-961,464,-964,514,-964,531,-965,547,-965,580,-966,596,-966,626,-967,648,-968,737,-969,771,-969,804,-970,837,-970,932,-969,934,-969,948,-968,950,-968,957,-967,959,-967,963,-966,965,-964,975,-958,993,-955,1000,-946,1019,-924,1055],
'front39':[-876,1115,-857,1131,-846,1138,-830,1147,-824,1149,-819,1152,-808,1156,-802,1157,-797,1159,-760,1166,-754,1166,-743,1168,-737,1168,-724,1170,-717,1170,-704,1172,-697,1172,-678,1174,-672,1174,-619,1178,-564,1181,-394,1188,-337,1189,-279,1191,-165,1193,-109,1193,-54,1194,54,1194,109,1193,165,1193,279,1191,337,1189,394,1188,564,1181,619,1178,672,1174,678,1174,697,1172,704,1172,717,1170,724,1170,737,1168,743,1168,754,1166,760,1166,793,1160,798,1158,804,1157,826,1149,831,1146,837,1144,842,1141,847,1137,857,1131,876,1115],
'front40':[0,1471,-10,1471,-11,1472,-22,1472,-23,1473,-28,1474,-29,1475,-34,1477,-34,1478,-37,1480,-37,1481,-39,1483,-39,1484,-40,1484,-41,1485,-41,1486,-44,1490,-44,1491,-46,1493,-46,1494,-48,1496,-48,1497,-49,1497,-49,1498,-51,1500,-52,1500,-52,1501,-54,1501,-54,1502,-56,1502,-57,1503,-59,1503,-60,1504,-65,1504,-66,1505,-84,1505,-86,1506,-93,1507,-96,1508,-96,1509,-98,1509,-100,1511,-101,1511,-101,1512,-102,1512,-109,1519,-119,1531,-126,1541,-134,1550,-134,1551,-135,1551,-135,1552,-136,1552,-136,1553,-137,1553,-140,1555,-142,1555,-142,1556,-145,1556,-146,1557,-152,1557,-153,1558,-431,1550,-466,1548,-500,1547,-565,1543,-577,1543,-581,1542,-590,1542,-594,1541,-602,1541,-607,1540,-611,1540,-614,1539,-618,1539,-619,1538,-624,1538,-625,1537,-628,1537,-633,1535,-635,1535,-636,1534,-638,1534,-638,1533,-639,1533,-640,1532,-642,1532,-642,1531,-643,1531,-644,1530,-644,1529,-645,1529,-648,1526,-648,1525,-649,1525,-650,1522,-652,1520,-652,1518,-656,1511,-656,1509,-657,1508,-661,1495,-663,1492,-667,1477,-669,1474,-687,1417,-692,1399,-710,1344,-715,1325,-721,1307,-731,1273,-737,1251,-737,1248,-740,1239,-740,1236,-742,1230,-743,1221,-744,1221,-744,1212,-745,1211,-745,1210,-744,1210,-744,1205,-743,1204,-743,1203,-742,1203,-742,1202,-741,1201,-740,1201,-740,1200,-739,1200,-739,1199,-737,1199,-736,1198,-731,1198,-731,1197,-697,1197,-640,1201,-525,1207,-407,1211,-349,1214,-290,1215,-231,1217,-114,1219,-57,1219,0,1220,57,1219,114,1219,231,1217,290,1215,349,1214,408,1211,525,1207,640,1201,697,1197,731,1197,731,1198,736,1198,737,1199,740,1200,742,1202,742,1203,743,1203,743,1204,744,1205,744,1208,745,1209,745,1213,744,1214,744,1221,743,1222,743,1226,741,1232,741,1236,740,1238,738,1248,735,1257,733,1267,726,1288,720,1311,716,1322,713,1334,709,1345,695,1392,683,1427,664,1489,660,1498,657,1508,655,1511,654,1515,652,1518,652,1520,650,1522,649,1525,648,1525,648,1526,643,1531,642,1531,640,1533,638,1533,635,1535,633,1535,632,1536,629,1536,628,1537,625,1537,624,1538,620,1538,618,1539,614,1539,611,1540,603,1540,600,1541,592,1541,589,1542,479,1548,443,1549,406,1551,154,1558,153,1557,146,1557,145,1556,142,1556,142,1555,140,1555,139,1554,136,1553,136,1552,135,1552,135,1551,134,1551,134,1550,126,1541,117,1528,111,1522,109,1519,102,1512,101,1512,101,1511,100,1511,98,1509,93,1507,86,1506,84,1505,67,1505,66,1504,60,1504,59,1503,57,1503,56,1502,51,1500,51,1499,50,1499,50,1498,49,1498,49,1497,48,1497,48,1496,44,1491,42,1486,40,1484,39,1484,39,1483,37,1481,37,1480,36,1479,35,1479,34,1478,34,1477,33,1477,28,1474,23,1473,22,1472,12,1472,10,1471,0,1471],
'front41':[-639,205,639,205],
'front42':[-615,248,615,248],
'front43':[-539,363,539,363],
'front44':[-948,400,-948,389,-945,358,-943,347,-937,327,-929,308,-924,298,-911,282,-899,270,-893,265,-871,253,-856,247,-848,245,-841,242,-833,241,-825,239,-784,234,-776,234,-768,233,-758,233,-747,232,-638,232,-637,233,-632,233,-632,234,-627,235,-627,236,-626,236,-624,238,-623,238,-623,239,-622,239,-622,240,-621,240,-621,241,-620,241,-620,242,-619,242,-619,243,-617,245,-617,246,-616,246,-615,249,-614,249,-612,252,-611,255,-607,261,-597,279,-587,294,-579,308,-557,340,-543,359,-538,365,-535,367,-529,375,-520,384,-517,386,-513,391,-508,394,-507,396,-503,398,-501,400,-494,404,-492,406,-488,408,-486,408,-480,411,-478,411,-468,414,-461,414,-458,415,-450,415,-447,416,-367,416,-299,417,310,417,378,416,447,416,450,415,458,415,461,414,467,414,470,413,473,413,491,406,498,402,500,400,513,391,516,387,520,384,531,373,544,357,548,353,556,341,561,335,593,286,613,251,615,249,616,246,620,242,620,241,621,241,621,240,622,239,623,239,623,238,626,237,626,236,629,235,629,234,631,234,633,233,636,233,638,232,737,232,751,233,764,233,802,236,832,240,847,244,854,246,882,258,899,270,917,289,924,299,936,323,940,335,943,348,947,374,948,387,948,400],
'front45':[529,642,529,651,528,656,528,670,527,675,527,694,526,699],
'front46':[859,600,826,598,776,596,747,594,718,593,688,591,593,587,576,587,574,588,561,588,559,589,555,589,554,590,552,590,551,591,548,591,548,592,545,593,545,594,544,594,544,595,543,595,541,597,541,598,540,598,540,599,537,603,537,605,536,606,535,608,535,610,534,611,534,613,533,615,533,618,532,620],
'front47':[526,721,525,750],
'front48':[858,634,771,630,731,629,608,623,573,622,545,620,527,620,520,619,518,619,518,620,515,620,515,621,514,621,510,625,510,627,509,628,509,633,510,634,510,636,511,636,511,637,513,639,514,639,514,640,516,640,516,641,526,642,544,642,572,644,607,645,730,651,770,652,805,654,858,656],
'front49':[850,713,795,711,674,705,630,704,505,698,494,698,493,699,490,700,490,701,489,701,489,702,488,702,488,704,487,704,487,707,486,708,486,710,487,710,487,713,488,713,488,715,489,715,489,716,490,717,491,717,491,718,492,718,493,719,496,719,496,720,551,722,586,724,627,725,753,731,789,732,817,734,843,735],
'front50':[452,552,452,750],
'front54':[955,1126,943,1096,936,1080,933,1075,929,1065,928,1064,928,1063,927,1062,924,1055,922,1053,921,1050,920,1050,919,1049,918,1049,918,1048,917,1048,917,1049,915,1049,915,1050,909,1057,907,1061,901,1068,896,1076,894,1077,891,1082,888,1084,883,1091,881,1092,876,1098,876,1099,875,1099,875,1101,874,1101,874,1110,875,1111,875,1113,877,1119,879,1124,881,1126,884,1134,886,1136,888,1141,890,1143],
'front56':[925,1126,910,1126,909,1127,905,1127,904,1128,902,1128,902,1129,899,1130,894,1135,894,1136,892,1138,892,1139,888,1146,888,1148,887,1149,886,1154,884,1159,884,1161,882,1166,879,1181,878,1190,877,1193,877,1197,876,1200,875,1210,874,1213,874,1224,873,1227,873,1244,874,1247,874,1251,875,1253,875,1258,878,1264,878,1266,883,1273,887,1277,888,1277,891,1279,896,1281,898,1281,900,1282,903,1282,904,1283,908,1283,910,1284,917,1284,919,1285,952,1285,969,1283,977,1283,985,1281,1001,1279,1017,1275,1025,1272,1033,1270,1041,1267,1046,1264,1052,1262,1054,1260,1060,1258,1062,1256,1065,1255,1068,1253,1076,1247,1079,1244,1081,1243,1082,1241,1084,1240,1085,1238,1088,1235,1090,1231,1092,1229,1096,1219,1096,1216,1097,1213,1097,1202,1096,1200,1094,1190,1092,1186,1089,1181,1080,1170,1064,1157,1060,1155,1048,1147,1040,1143,1031,1140,1022,1136,1002,1131,974,1127,960,1127,953,1126,925,1126],
'front58':[831,474,831,450,829,442,829,438,828,434,826,431,825,427,822,421,820,419,818,415,806,404,797,400,795,400,790,398,786,398,781,397],
'front59':[569,446,569,447,568,447,568,448,567,448,567,450,566,450,565,455,566,456,566,457,567,457,567,458,568,458,568,459,570,459,570,460,573,460,574,461,586,461,688,467,724,468,793,472,847,474,863,475,868,476,883,476,885,475,890,475,891,474,894,473,894,472,895,472,896,471,896,470,897,470,897,469,898,469,898,467,899,467,899,465,900,465,900,462,901,460,901,453,900,452,900,448,899,447,899,445,897,439,896,438,896,436,895,435,894,432,891,428,891,426,888,423,888,422,886,420,886,419,885,419,881,414,874,409,862,404,859,404,857,403,847,401,842,401,840,400,805,398,789,398,737,396,669,396,654,395,632,395,631,396,622,396,621,397,618,397,617,398,615,398,615,399,614,399,613,400,611,400,611,401,610,401,608,403,607,403,607,404,606,404,601,409,599,412,586,425,580,432,578,436,569,446],
'front60':[509,885,509,883,508,882,508,879,507,878,507,873,506,872,506,869,507,868,507,864,508,864,508,862,509,861,509,860,510,860,510,859,511,858,512,858,512,857,521,854,526,854,527,853,540,853,542,852,621,852,633,853,656,853,668,854,690,854,701,855,738,856,750,857,763,857,835,863,838,864,843,864,845,865,850,865,855,866,857,867,860,867,869,870,870,871,872,871,873,872,876,873,878,875,881,876,887,882,888,884,891,886,892,889,895,894,896,900,897,901,897,903,898,905,898,910,899,912,899,924,900,927,900,932,899,935,899,945,895,973,889,993,883,1005,875,1017,860,1034,842,1046,817,1056,813,1057,808,1057,799,1059,772,1059,767,1058,755,1057,747,1055,724,1051,716,1048,701,1044,678,1035,647,1020,635,1013,602,989,571,962,552,943,543,933,521,906,520,903,513,893,511,888,509,885],
'rear3':[928,834,904,840,879,844,871,846,854,848,846,850,807,854,796,856,751,860,740,860,707,863,696,863,643,866,530,870,410,872,288,872,227,873,-227,873,-288,872,-410,872,-530,870,-643,866,-696,863,-707,863,-740,860,-751,860,-763,859,-796,856,-807,854,-846,850,-854,848,-871,846,-879,844,-904,840,-928,834],
'rear4':[833,1078,782,1081,721,1083,500,1086,53,1086,0,1087,-53,1086,-499,1086,-720,1083,-781,1081,-833,1078],
'rear5':[-469,324,469,324],
'rear6':[0,1313,249,1313,385,1311,463,1309,496,1307,524,1307,526,1308,531,1308,532,1309,534,1309,539,1311,540,1312,540,1313,541,1313,541,1314,542,1314,542,1315,543,1315,543,1317,544,1317,544,1319,545,1319,545,1321,546,1323,546,1328,547,1329,547,1339,548,1340,548,1376,547,1383,547,1405,545,1426,545,1437,544,1441,544,1448,540,1474,538,1478,538,1480,532,1492,525,1499,523,1500,520,1503,511,1508,507,1509,504,1511,480,1519,476,1519,455,1524,450,1524,440,1526,435,1526,410,1529,314,1532,279,1532,243,1533,-229,1533,-263,1532,-329,1532,-390,1530,-394,1529,-408,1529,-412,1528,-421,1528,-425,1527,-447,1525,-462,1522,-466,1522,-476,1520,-480,1518,-490,1516,-494,1514,-496,1514,-502,1511,-504,1511,-514,1506,-518,1503,-520,1503,-523,1500,-524,1500,-533,1491,-533,1490,-537,1483,-537,1481,-538,1480,-538,1478,-539,1477,-540,1471,-541,1470,-541,1466,-542,1464,-542,1459,-544,1447,-544,1441,-546,1422,-546,1410,-547,1404,-547,1382,-548,1377,-548,1340,-547,1336,-547,1328,-546,1327,-546,1323,-545,1322,-544,1317,-543,1316,-543,1315,-540,1312,-539,1312,-534,1309,-532,1309,-531,1308,-526,1308,-525,1307,-488,1307,-479,1308,-460,1308,-451,1309,-436,1309,-430,1310,-403,1311,-299,1312,-257,1313,0,1313],
'rear7':[-330,739,-581,739,-582,740,-595,740,-597,741,-601,741,-602,742,-605,742,-606,743,-609,743,-610,744,-612,744,-613,745,-617,746,-620,748,-623,749,-636,759,-653,780,-655,784,-658,788,-672,814,-678,826,-681,835,-685,843,-697,879,-707,924,-712,980,-712,991,-713,1003,-713,1048,-712,1059,-712,1081,-711,1088,-711,1110,-710,1118,-710,1125,-707,1150,-699,1181,-694,1192,-678,1218,-670,1226,-668,1229,-646,1250,-640,1254,-633,1260,-626,1264,-623,1267,-621,1267,-619,1269,-599,1277,-596,1277,-589,1280,-575,1283,-571,1283,-557,1286,-552,1286,-543,1288,-539,1288,-529,1290,-510,1291,-480,1294,-468,1294,-462,1295,-314,1299,314,1299,462,1295,468,1294,480,1294,486,1293,492,1293,498,1292,528,1290,539,1288,543,1288,552,1286,557,1286,571,1283,575,1283,588,1280,596,1277,599,1277,619,1269,619,1268,621,1268,621,1267,623,1267,623,1266,626,1265,626,1264,627,1264,630,1261,631,1261,633,1259,634,1259,637,1257,642,1252,653,1244,655,1241,658,1239,660,1236,663,1234,671,1226,681,1213,695,1190,696,1186,702,1172,705,1160,705,1157,707,1149,709,1134,709,1127,711,1104,711,1089,712,1081,712,1059,713,1048,713,1005,712,994,711,962,709,940,707,930,706,920,700,891,695,872,689,854,685,845,682,836,674,818,658,788,652,780,650,776,647,773,638,761,628,753,617,746,612,744,610,744,609,743,606,743,605,742,601,742,600,741,595,741,593,740,584,740,581,739,330,739],
'rear13':[0,1030,36,1029,242,1029,330,1030,422,1030,513,1029,679,1029,799,1027,835,1025,837,1024,845,1024,849,1023,856,1023,860,1022,871,1022,872,1021,875,1021,877,1022,885,1022,885,1023,888,1023,889,1024,892,1025,895,1027,896,1029,898,1030,904,1042,904,1045,905,1047,906,1052,906,1062,905,1065,905,1069,901,1081,889,1098,886,1100,881,1105,872,1111,852,1120,847,1121,843,1123,809,1130,779,1133,748,1134,738,1135,727,1135,717,1136,255,1136,129,1137,-129,1137,-255,1136,-716,1136,-725,1135,-745,1135,-755,1134,-765,1134,-821,1128,-834,1125,-840,1123,-846,1122,-864,1115,-878,1107,-883,1103,-889,1097,-892,1095,-897,1087,-899,1085,-901,1079,-903,1077,-903,1074,-905,1069,-905,1066,-906,1063,-906,1052,-905,1050,-904,1042,-901,1034,-898,1030,-892,1025,-888,1024,-888,1023,-885,1023,-884,1022,-860,1022,-847,1024,-838,1024,-835,1025,-799,1027,-680,1029,-601,1029,-513,1030,-241,1030,-160,1029,-35,1029,0,1030],
'rear14':[-476,598,-473,599,-467,599,-455,603,-447,608,-443,612,-443,613,-442,613,-442,614,-441,614,-433,624,-423,634,-412,647,-398,662,-345,722,-330,740,-328,742,-327,742,-327,743,-323,747,-322,747,-322,748,-321,749,-320,749,-318,751,-317,751,-317,752,-314,753,-312,755,-309,756,-306,758,-300,760,-298,760,-297,761,-294,761,-293,762,293,762,295,761,298,761,312,755,313,754,314,754,317,751,318,751,323,746,324,746,325,745,325,744,326,744,327,743,327,742,328,742,330,740,345,722,423,634,433,624,441,614,442,614,442,613,444,611,445,611,445,610,446,610,446,609,447,609,447,608,450,607,457,602,459,602,464,600,466,600,467,599,489,599,516,598,775,598,806,597,833,597,853,595,863,595,866,594,873,594,876,593,885,592,903,587,908,584,911,583,913,581,917,579,918,577,920,576,921,574,923,573,926,569,940,545,942,540,952,521,964,489,964,486,967,477,967,474,968,472,968,469,969,466,969,459,970,456,970,441,969,432,967,423,966,414,963,406,961,397,946,364,932,341,920,323,915,318,902,300,873,270,856,257,847,251,837,245,832,243,828,240,815,235,806,232,803,232,801,231,792,231,788,232,785,234,778,237,772,243,769,245,767,248,763,252,758,260,756,262,755,265,747,278,739,296,723,336,720,347,713,366,709,375,705,388,701,396,700,400,696,408,695,412,689,424,684,431,682,435,673,447,667,452,655,460,651,462,649,462,642,465,639,465,637,466,632,466,629,467,622,467,619,468,593,468,589,469,-589,469,-592,468,-619,468,-622,467,-629,467,-632,466,-637,466,-639,465,-642,465,-646,463,-651,462,-655,460,-667,452,-673,447,-678,441,-689,424,-695,412,-696,408,-700,400,-701,396,-705,388,-706,384,-710,375,-713,365,-741,291,-746,281,-756,264,-757,261,-759,259,-764,251,-768,246,-771,244,-777,238,-780,236,-781,236,-781,235,-783,235,-783,234,-785,234,-788,232,-791,232,-792,231,-802,231,-804,232,-810,233,-811,234,-813,234,-817,236,-819,236,-828,240,-845,249,-865,264,-869,268,-879,276,-888,285,-892,290,-901,299,-929,336,-936,347,-939,353,-943,358,-955,382,-957,388,-960,394,-964,407,-968,425,-969,438,-970,442,-970,458,-969,462,-969,466,-967,473,-967,477,-962,495,-960,499,-958,506,-954,516,-947,532,-944,537,-942,542,-927,567,-922,574,-919,576,-917,579,-910,583,-908,585,-901,588,-898,588,-886,592,-883,592,-880,593,-873,593,-863,595,-854,595,-850,596,-772,598,-494,598,-476,599,-476,598],
'rear15':[493,282,-493,282],
'rear16':[752,270,511,270,510,271,505,272,502,274,501,274,497,277,492,282,491,285,488,288,485,292,483,296,481,298,476,310,474,312,470,322,463,343,461,347,459,354,458,355,457,360,456,360,456,362,454,364,454,365,452,367,452,368,448,372,445,373,442,375,440,375,439,376,435,376,434,377,427,377,425,378,408,378,406,379,13,379,0,380,-13,379,-406,379,-408,378,-425,378,-427,377,-434,377,-435,376,-439,376,-440,375,-442,375,-445,373,-447,373,-453,367,-453,366,-456,362,-456,360,-458,357,-458,355,-459,355,-460,350,-463,343,-470,322,-473,315,-476,310,-481,298,-483,296,-485,292,-488,288,-491,285,-492,282,-497,277,-501,274,-502,274,-505,272,-507,272,-508,271,-510,271,-511,270,-752,270],
'rear17':[967,423,803,423,802,424,798,424,797,425,795,425,794,426,793,426,793,427,791,427,791,428,790,428,783,435,751,478,739,492,726,506,711,517,702,522,683,529,666,532,660,532,654,533,642,533,637,534,-637,534,-643,533,-654,533,-660,532,-666,532,-683,529,-694,525,-702,522,-711,517,-726,506,-751,478,-783,435,-787,432,-787,431,-790,428,-791,428,-791,427,-793,427,-793,426,-794,426,-795,425,-797,425,-798,424,-802,424,-803,423,-968,423],
'rear18':[785,234,-785,234],
'rear19':[233,726,238,726,241,724,243,724,244,723,244,722,245,722,247,720,247,719,248,719,249,718,249,716,250,716,250,714,251,714,251,706,252,702,252,675,251,664,251,613,249,611,248,608,244,604,241,603,241,602,238,602,238,601,-238,601,-238,602,-241,602,-241,603,-244,604,-249,609,-249,610,-250,611,-250,613,-251,614,-251,618,-252,618,-252,709,-251,709,-251,714,-250,715,-249,718,-248,718,-248,719,-244,723,-243,723,-243,724,-242,724,-241,725,-239,725,-238,726,233,726],
'rear30':[669,410,667,414,662,421,656,425,654,426,652,426,651,427,648,427,648,428,512,428,510,427,508,427,499,422,495,418,492,414,492,412,491,411,490,407,489,406,489,338,490,337,490,334,494,327,501,320,509,316,514,316,517,315,667,315,667,316,672,316,675,317,679,320,680,320,689,329,690,332,691,333,691,335,692,336,692,339,693,340,693,347,692,348,692,352,691,352,691,355,689,358,688,362,685,368,683,375,674,395,669,410],
'rear32':[308,469,308,379],
'rear33':[110,469,110,380],
'rear34':[933,558,655,558,655,559,652,559,651,560,649,560,645,563,644,563,642,565,641,565,641,566,635,573,631,580,622,593,620,598,619,598],
'top3':[1754,979,1784,971,1800,966,1849,954,1865,949,1881,945,1942,925,1944,925,1945,924,1947,924,1948,923,1950,922,1952,922,1953,921,1955,921,1956,920,1969,914,1973,911,1977,909,1980,906,1984,904,1991,898,2000,889,2003,885],
'top7':[-1847,896,-1815,908,-1804,911,-1737,935,-1713,945,-1710,947,-1697,953,-1679,965,-1675,967,-1674,969,-1668,973,-1667,975,-1665,976,-1660,983],
'top8':[1093,729,1205,715,1324,701,1506,677,1567,668,1627,660,1685,650,1742,641,1797,631,1827,625,1842,621,1873,615,1888,611,1904,608,2008,580,2066,562,2095,552,2152,530,2236,494,2291,468,2319,454],
'top9':[1226,253,1321,251,1519,245,1828,234,2035,224,2237,212,2335,205,2430,197],
'top10':[1961,720,1975,720,1996,722,2011,722,2018,723,2066,723,2068,722,2073,722,2074,721,2077,721,2078,720,2080,720,2085,718,2087,716,2088,716,2089,715,2089,714,2090,714,2093,711,2093,710,2097,707,2099,703,2105,695,2109,686,2112,681,2130,636,2138,611],
'top11':[1872,859,1958,859,1976,857,1977,856,1981,856,1985,854,1987,854,1993,850,1999,847,2000,845,2004,842,2008,836,2011,833,2025,808,2028,800,2032,793,2041,770,2045,762,2054,740],
'top12':[2314,-500,2315,-503,2315,-517,2314,-520,2314,-523,2309,-538,2307,-541,2306,-545,2304,-548,2303,-552,2294,-569,2290,-575,2287,-581,2279,-593,2276,-599,2268,-611,2263,-617,2251,-635,2187,-718,2178,-728,2154,-758,2145,-767,2111,-807,2104,-814,2092,-828,2080,-840,2075,-846,2072,-849,2070,-850,2069,-852,2064,-857,2062,-858,2057,-863,2055,-864,2054,-866,2048,-869,2047,-871,2029,-880,2024,-881,2019,-883,2016,-883,2014,-884,2011,-884,2009,-885,2004,-885,1968,-889,1940,-890,1931,-891,1904,-891,1895,-892,1892,-891,1875,-891,1872,-890,1867,-890,1860,-888,1857,-886,1855,-886,1849,-882,1845,-878,1842,-873,1841,-869,1840,-868,1840,-865,1839,-864,1839,-852,1840,-850,1840,-846,1845,-832,1848,-827,1850,-822,1855,-814,1857,-809,1864,-800,1870,-790,1887,-767,1914,-735,1949,-700,1965,-687,1981,-675,2011,-655,2018,-652,2029,-645,2110,-604,2128,-594,2146,-586,2178,-569,2211,-553,2226,-545,2263,-528,2302,-508,2306,-505,2309,-504,2318,-496,2319,-496,2320,-495,2320,-494,2321,-493,2322,-493,2323,-492,2323,-491,2328,-486,2328,-485,2333,-476,2338,-461,2340,-454,2340,-451,2343,-442,2343,-439,2351,-403,2355,-374,2360,-347,2374,-219,2380,-137,2384,-27,2384,27,2380,137,2374,219,2371,247,2360,347,2355,374,2351,403,2343,439,2343,442,2340,451,2340,454,2333,476,2332,477,2329,484,2324,490,2324,491,2322,493,2321,493,2314,500,2310,502,2309,504,2296,511,2294,513,2232,543,2216,550,2029,645,2018,652,2011,655,1981,675,1965,687,1949,700,1914,735,1901,750,1895,758,1891,762,1870,790,1864,800,1857,809,1855,814,1850,822,1849,825,1845,832,1840,846,1840,850,1839,852,1839,864,1840,865,1840,868,1841,869,1842,873,1843,874,1844,877,1849,882,1859,888,1861,888,1863,889,1873,891,1890,891,1893,892,1899,892,1908,891,1935,891,1944,890,1971,889,2008,885,2011,884,2015,884,2020,882,2022,882,2024,881,2027,881,2047,871,2048,869,2054,866,2055,864,2060,861,2061,859,2064,857,2066,854,2068,853,2096,824,2102,816,2109,809,2145,767,2154,758,2178,728,2187,718,2195,707,2211,687,2220,677,2227,666,2243,646,2251,635,2263,617,2268,611,2276,599,2279,593,2291,575,2292,572,2298,562,2301,555,2303,552,2304,548,2306,545,2307,541,2309,538,2314,523,2314,520,2315,517,2315,503,2314,500],
'top14':[997,798,1004,804,1026,820,1050,835,1083,851,1099,856,1119,861,1122,861,1130,863,1134,863,1138,864,1142,864,1162,867,1178,867,1182,868,1211,868,1367,865,1839,851],
'top15':[972,-813,333,-682,331,-682,330,-681,326,-681,324,-680,321,-680,320,-679,318,-679,317,-678,313,-678,312,-677,307,-676,306,-675,305,-675,304,-674,302,-674,300,-672,297,-671,290,-664,290,-663,289,-662,289,-660,288,-659,288,-655,287,-654,287,-648,290,-625,292,-617,296,-593,303,-562,312,-510,317,-463,318,-447,320,-432,328,-311,332,-186,332,-154,334,-60,334,60,333,91,332,186,328,311,320,432,318,447,314,494,312,510,303,562,296,593,295,601,290,625,287,648,287,654,288,655,288,659,289,660,289,662,290,663,291,666,299,672,304,674,307,676,309,676,310,677,313,677,313,678,317,678,318,679,320,679,321,680,324,680,326,681,330,681,331,682,333,682,345,685,573,731,653,748,806,779,925,804,972,813],
'top16':[80,422,80,430,79,432,79,435,78,438,73,450,71,452,67,459,53,471,46,474,41,477,38,477,37,478,34,478,32,479,26,479,25,480,-42,479,-115,479,-207,477,-531,473,-635,471,-800,469,-870,469,-870,468,-874,468,-889,464,-902,456,-908,451,-913,445,-920,432,-920,430,-921,427,-922,426,-922,422,-923,422,-923,415,-924,415,-924,-413,-923,-416,-923,-420,-919,-434,-911,-447,-906,-452,-904,-455,-892,-463,-875,-468,-871,-468,-867,-469,-801,-470,-728,-470,-636,-472,-313,-475,-209,-477,-44,-479,4,-479,22,-480,25,-480,25,-479,33,-479,34,-478,37,-478,40,-477,55,-470,56,-468,60,-466,69,-456,72,-450,74,-448,74,-446,76,-444,76,-442,77,-441,77,-439,78,-438,79,-435,79,-430,80,-430,80,422],
'top18':[-1665,-511,-1696,-511,-1712,-510,-1835,-510,-1851,-509,-1866,-509,-1869,-508,-1882,-508,-1885,-507,-1895,-507,-1898,-506,-1923,-503,-1942,-498,-1960,-492,-1963,-490,-1972,-486,-1984,-478,-2000,-463,-2002,-460,-2007,-455,-2012,-447,-2018,-439,-2020,-434,-2030,-415,-2034,-405,-2035,-400,-2037,-396,-2045,-370,-2055,-327,-2059,-300,-2061,-292,-2070,-219,-2072,-195,-2075,-171,-2076,-146,-2078,-122,-2081,-49,-2081,49,-2078,122,-2076,146,-2075,171,-2072,195,-2070,219,-2061,292,-2059,300,-2055,327,-2045,370,-2040,387,-2037,396,-2035,400,-2034,405,-2030,415,-2027,420,-2018,439,-2012,447,-2007,455,-1992,471,-1989,473,-1984,478,-1972,486,-1969,487,-1960,492,-1942,498,-1918,504,-1914,504,-1894,507,-1858,509,-1839,509,-1819,510,-1682,510,-1665,511],
'top19':[-2346,-687,-2330,-691,-2322,-692,-2314,-694,-2265,-700,-2257,-700,-2249,-701,-2214,-701,-2207,-700,-2194,-700,-2187,-699,-2180,-699,-2166,-697,-2160,-697,-2134,-693,-2128,-693,-2122,-691,-2103,-688,-2070,-678,-2067,-676,-2057,-672,-2051,-668,-2046,-666,-2037,-659,-2032,-656,-2028,-652,-2019,-645,-2007,-633,-2004,-628,-2000,-624,-2018,-590,-2026,-573,-2049,-519,-2068,-465,-2079,-428,-2091,-376,-2098,-342,-2108,-274,-2112,-240,-2115,-206,-2119,-137,-2121,-68,-2121,69,-2119,137,-2115,206,-2112,240,-2108,274,-2098,342,-2091,376,-2079,428,-2068,465,-2062,483,-2055,501,-2049,519,-2041,537,-2034,555,-2018,590,-2000,624,-2004,628,-2007,633,-2023,649,-2028,652,-2032,656,-2037,659,-2046,666,-2051,668,-2057,672,-2067,676,-2070,678,-2103,688,-2115,690,-2122,692,-2134,694,-2141,694,-2160,697,-2166,697,-2180,699,-2187,699,-2194,700,-2207,700,-2214,701,-2249,701,-2257,700,-2265,700,-2314,694,-2322,692,-2330,691,-2346,687],
'top20':[-1205,-628,-1210,-622,-1219,-613,-1231,-603,-1238,-599,-1242,-598,-1247,-595,-1250,-595,-1251,-594,-1253,-594,-1254,-593,-1256,-593,-1288,-584,-1300,-580,-1324,-574,-1347,-567,-1370,-559,-1393,-550,-1396,-548,-1403,-545,-1423,-532,-1437,-518,-1441,-512,-1444,-509,-1460,-483,-1472,-456,-1477,-443,-1486,-414,-1492,-385,-1498,-341,-1501,-313,-1505,-257,-1508,-171,-1508,-113,-1509,-84,-1509,84,-1508,113,-1508,171,-1505,257,-1501,313,-1498,341,-1492,385,-1486,414,-1482,428,-1472,456,-1460,483,-1443,511,-1439,515,-1438,517,-1436,518,-1435,520,-1424,531,-1411,540,-1393,550,-1386,553,-1382,554,-1364,562,-1342,568,-1331,572,-1275,587,-1256,593,-1253,593,-1250,595,-1245,596,-1244,597,-1238,599,-1231,603,-1219,613,-1210,622,-1205,628],
'top21':[-2200,0,-2199,32,-2199,63,-2197,126,-2193,190,-2190,221,-2182,284,-2177,315,-2165,377,-2156,413,-2152,425,-2142,461,-2137,472,-2133,484,-2118,518,-2107,538,-2094,557,-2074,581,-2062,592,-2052,600,-2034,612,-2026,616,-2022,617,-2013,621,-2008,622,-2003,624,-1993,626,-1987,626,-1982,627,-1971,627,-1966,628,-1484,628,-1482,627,-1463,627,-1460,626,-1454,626,-1452,625,-1449,625,-1445,623,-1442,623,-1429,617,-1421,611,-1412,602,-1408,596,-1405,593,-1401,586,-1400,582,-1396,575,-1395,570,-1393,566,-1391,557,-1389,552,-1387,543,-1387,539,-1384,525,-1382,510,-1382,502,-1380,486,-1379,462,-1378,455,-1378,439,-1377,431,-1376,391,-1376,268,-1375,219,-1375,-286,-1376,-333,-1376,-377,-1379,-474,-1381,-491,-1382,-508,-1384,-520,-1384,-525,-1387,-541,-1392,-563,-1394,-567,-1395,-572,-1406,-594,-1415,-606,-1417,-607,-1422,-612,-1426,-614,-1427,-616,-1437,-621,-1439,-621,-1443,-623,-1455,-626,-1459,-626,-1464,-627,-1481,-627,-1485,-628,-1971,-628,-1972,-627,-1984,-627,-1986,-626,-1990,-626,-1993,-625,-2002,-624,-2007,-622,-2010,-622,-2019,-619,-2036,-611,-2054,-599,-2070,-585,-2079,-576,-2083,-570,-2088,-565,-2097,-553,-2105,-541,-2119,-516,-2137,-474,-2153,-424,-2159,-399,-2163,-386,-2174,-331,-2184,-272,-2187,-242,-2191,-212,-2197,-121,-2200,-30,-2200,0],
'top22':[-2383,0,-2382,77,-2378,181,-2374,233,-2365,310,-2359,350,-2351,390,-2349,404,-2340,444,-2336,457,-2329,486,-2324,502,-2320,518,-2310,550,-2286,612,-2279,627,-2257,667,-2245,687,-2231,706,-2224,715,-2208,733,-2200,741,-2173,765,-2143,787,-2128,797,-2096,815,-2063,831,-2028,844,-2011,851,-1993,856,-1976,862,-1967,864,-1947,870,-1884,885,-1864,890,-1855,893,-1852,893,-1852,894,-1849,894,-1849,895,-1847,895,-1847,896,-1848,896,-1848,897,-1870,896,-1925,889,-1932,887,-1955,884,-1963,882,-1971,881,-2033,865,-2040,862,-2067,853,-2102,838,-2111,833,-2128,825,-2159,807,-2166,802,-2173,798,-2201,778,-2207,772,-2214,767,-2226,755,-2231,751,-2254,726,-2266,711,-2284,685,-2302,655,-2307,645,-2332,592,-2352,543,-2372,485,-2376,470,-2381,456,-2393,411,-2403,366,-2411,319,-2415,288,-2419,256,-2423,209,-2429,105,-2429,87,-2430,69,-2430,-69,-2429,-87,-2429,-105,-2425,-175,-2422,-225,-2420,-240,-2419,-256,-2411,-319,-2408,-335,-2406,-350,-2400,-381,-2396,-396,-2393,-411,-2385,-441,-2376,-470,-2372,-485,-2352,-543,-2346,-557,-2341,-571,-2336,-581,-2332,-592,-2327,-603,-2302,-655,-2274,-700,-2254,-726,-2236,-746,-2214,-767,-2207,-772,-2194,-783,-2159,-807,-2144,-815,-2128,-825,-2085,-845,-2058,-856,-2025,-867,-1979,-879,-1955,-883,-1948,-885,-1925,-888,-1917,-890,-1894,-893,-1878,-895,-1870,-895,-1855,-897,-1849,-897,-1849,-896,-1847,-896,-1847,-895,-1848,-895,-1849,-894,-1851,-894,-1851,-893,-1854,-893,-1854,-892,-1864,-890,-1874,-887,-1894,-883,-1915,-877,-1947,-870,-1967,-864,-1976,-862,-2011,-850,-2028,-844,-2079,-823,-2096,-815,-2128,-797,-2143,-787,-2173,-765,-2200,-741,-2224,-715,-2245,-686,-2263,-656,-2279,-627,-2286,-612,-2310,-550,-2320,-518,-2324,-502,-2329,-486,-2336,-457,-2340,-444,-2349,-404,-2351,-390,-2359,-350,-2365,-310,-2374,-233,-2378,-181,-2382,-77,-2383,0],
'top26':[288,659,170,644,50,634,-29,630,-234,628,-1480,628,-1530,627,-1532,626,-1536,626,-1538,625,-1540,625,-1542,624,-1552,622,-1555,620,-1559,619,-1562,617,-1566,616,-1569,614,-1580,609,-1594,600,-1618,581,-1621,577,-1629,570,-1643,552,-1652,537,-1661,520,-1667,503,-1670,497,-1672,489,-1675,481,-1679,465,-1682,457,-1684,448,-1685,440,-1691,415,-1692,407,-1700,364,-1701,353,-1706,318,-1711,261,-1715,175,-1715,131,-1716,108,-1716,-108,-1715,-131,-1715,-175,-1711,-261,-1707,-311,-1705,-324,-1704,-336,-1694,-399,-1687,-434,-1673,-487,-1664,-513,-1657,-528,-1639,-558,-1635,-562,-1629,-570,-1621,-577,-1618,-581,-1594,-600,-1580,-609,-1573,-612,-1566,-616,-1562,-617,-1559,-619,-1555,-620,-1552,-622,-1546,-623,-1536,-626,-1532,-626,-1530,-627,-1480,-628,-236,-628,-31,-630,50,-634,170,-644,288,-659],
'top36':[-1063,683,-1078,695,-1108,717,-1171,761,-1187,771,-1203,782,-1235,802,-1251,811,-1257,820,-1264,828,-1283,855,-1296,872,-1320,908,-1326,918,-1326,919,-1328,921,-1328,922,-1331,927,-1331,930,-1332,931,-1332,936,-1331,937,-1331,940,-1329,943,-1329,945,-1328,945,-1328,946,-1324,953,-1318,962,-1315,965,-1311,971,-1301,983],
'top37':[-350,680,-345,695,-334,724,-328,739,-315,768,-301,796,-293,810,-286,824,-269,851,-268,860,-260,885,-258,888,-245,915,-233,935,-212,966],
'top39':[676,895,674,893,664,888,657,887,655,886,645,884,639,884,634,883,628,883,622,882,610,882,604,881,587,881,582,880,557,880,553,881,543,881,539,882,536,882,535,883,533,883,532,884,527,885,520,890,515,895,513,898,513,900,511,902,509,907,507,910,505,917,503,920,500,931,495,944,486,974,465,1048,463,1058,460,1068,460,1071,459,1072,459,1086,460,1086,460,1088,461,1089,461,1090,467,1095,469,1095,469,1096,473,1096,474,1097,488,1097,490,1096,504,1094,530,1086,561,1071,577,1061,607,1040,616,1032,633,1015,641,1006,656,987,663,977,678,950,684,930,686,916,685,910,683,904,680,899,676,895],
'top42':[-292,681,-283,696,-275,711,-248,755,-238,769,-229,783,-199,825,-177,852],
'top43':[-406,680,-394,737,-370,822,-365,835,-361,849],
'top44':[790,836,743,838,690,839,570,843,506,844,375,848,92,853,-52,853,-109,852,-169,852,-552,845,-744,839,-945,831,-1144,819,-1274,809,-1336,803,-1352,802,-1401,796,-1417,793,-1450,789,-1532,774,-1534,773,-1537,773,-1546,770,-1549,770,-1560,765,-1559,765,-1557,763,-1556,763,-1549,759,-1531,752,-1528,752,-1515,747,-1453,732,-1370,716,-1329,710,-1308,706,-1288,703,-1267,701,-1202,692,-1176,690,-1163,688,-1123,685,-1034,683,-863,681,-772,681,-678,680,-395,680,-217,682,-45,686,-32,687,10,688,39,690,53,690,147,697,160,699,199,703,264,713,392,739,437,749,482,760,528,770,573,782,790,836],
}}
# PLC-CY-END
# PLC-TG-BEGIN : courbes du plan coté (the-blueprints.com, Škoda Kodiaq 2024 ; pas de plan dimensions.com pour ce modèle) recalées sur les cotes officielles, en mm : clé = vue + pièce ; (a,b) = (x,z) en profil, (y,z) en face et arrière, (x,y) en dessus
PLCC['tg']={
'side_vitre_av':[74,1164,572,1141,584,1141,590,1142,595,1144,688,1271,690,1277,686,1283,672,1296,625,1325,502,1399,467,1417,432,1434,402,1446,303,1482,262,1492,174,1511,4,1528,-131,1540,-142,1537,-145,1531,-145,1525,-144,1520,-44,1196,-38,1179,-31,1172,-25,1170],
'side_vitre_ar':[-312,1546,-751,1546,-898,1539,-903,1537,-906,1531,-911,1514,-912,1508,-912,1439,-894,1242,-888,1219,-885,1213,-880,1211,-751,1199,-294,1182,-265,1189,-258,1196,-256,1213,-268,1329,-293,1520,-298,1537,-301,1543,-306,1545],
'side_vitre_fixe':[-953,1398,-959,1439,-973,1468,-985,1485,-991,1487,-1009,1488,-1015,1486,-1022,1479,-1057,1381,-1097,1254,-1095,1248,-1091,1246,-1056,1239,-956,1240,-950,1241,-943,1248,-942,1254,-942,1260],
'side_custode':[-1638,1280,-1591,1274,-1361,1251,-1296,1245,-1284,1247,-1275,1254,-1269,1260,-1265,1265,-1212,1421,-1195,1479,-1194,1485,-1197,1491,-1202,1493,-1208,1494,-1373,1488,-1402,1481,-1414,1475,-1455,1452,-1514,1417,-1679,1319,-1699,1306,-1707,1300,-1707,1294,-1702,1292],
'side_dlo':[795,1028,807,1026,852,1026,869,1030,884,1033,889,1035,891,1037,897,1044,900,1052,902,1060,901,1066,900,1071,895,1079,881,1099,874,1112,870,1120,870,1125,870,1128,873,1132,878,1134,901,1140,910,1141,940,1141,945,1143,947,1144,949,1145,950,1147,950,1150,948,1154,944,1158,932,1166,911,1178,892,1192,876,1201,854,1220,835,1230,823,1238,807,1247,788,1261,770,1271,753,1284,738,1293,725,1300,715,1307,687,1324,659,1342,641,1352,624,1365,604,1376,579,1393,560,1403,530,1423,428,1474,400,1483,384,1491,365,1498,348,1504,327,1509,268,1528,253,1530,239,1533,221,1535,204,1539,189,1541,175,1544,166,1543,153,1537,148,1537,143,1539,128,1548,120,1551,102,1553,85,1557,37,1557,17,1562,11,1563,-31,1563,-37,1564,-52,1567,-61,1568,-145,1569,-150,1570,-165,1573,-171,1574,-261,1575,-269,1576,-281,1579,-290,1580,-680,1580,-689,1579,-703,1576,-712,1575,-868,1574,-876,1572,-887,1567,-892,1565,-897,1566,-908,1570,-913,1569,-915,1568,-923,1561,-928,1560,-933,1560,-943,1566,-952,1568,-1039,1569,-1051,1568,-1065,1564,-1071,1563,-1143,1563,-1149,1562,-1163,1559,-1172,1557,-1244,1557,-1250,1556,-1264,1553,-1270,1552,-1333,1551,-1339,1550,-1356,1546,-1389,1545,-1406,1541,-1412,1540,-1469,1540,-1478,1539,-1501,1533,-1506,1531,-1510,1527,-1512,1522,-1512,1517,-1509,1513,-1504,1507,-1503,1505,-1502,1503,-1503,1500,-1506,1497,-1508,1496,-1514,1495,-1518,1498,-1524,1504,-1528,1506,-1531,1507,-1536,1506,-1588,1476,-1615,1458,-1617,1454,-1618,1452,-1614,1440,-1616,1436,-1617,1434,-1619,1433,-1624,1434,-1632,1442,-1634,1443,-1637,1443,-1642,1443,-1646,1440,-1647,1438,-1647,1433,-1644,1423,-1645,1419,-1647,1417,-1649,1416,-1653,1417,-1661,1425,-1666,1427,-1668,1427,-1673,1426,-1691,1416,-1707,1408,-1742,1385,-1746,1382,-1747,1380,-1747,1377,-1746,1375,-1741,1370,-1738,1365,-1738,1363,-1739,1361,-1742,1358,-1747,1357,-1752,1358,-1755,1359,-1760,1365,-1764,1368,-1769,1368,-1774,1365,-1776,1362,-1776,1360,-1775,1358,-1768,1350,-1767,1345,-1768,1343,-1772,1339,-1791,1326,-1807,1318,-1814,1313,-1819,1312,-1824,1313,-1825,1315,-1826,1317,-1826,1319,-1825,1329,-1826,1331,-1827,1332,-1829,1332,-1834,1331,-1847,1325,-1851,1322,-1853,1319,-1854,1317,-1854,1315,-1851,1311,-1846,1305,-1844,1300,-1844,1298,-1845,1296,-1847,1295,-1852,1293,-1857,1294,-1860,1295,-1867,1303,-1872,1305,-1877,1305,-1894,1299,-1900,1297,-1906,1297,-1911,1298,-1923,1302,-1929,1303,-1953,1303,-1976,1308,-2003,1309,-2012,1310,-2017,1312,-2026,1315,-2030,1318,-2032,1320,-2033,1325,-2032,1328,-2030,1333,-2024,1340,-2014,1350,-2007,1356,-1992,1366,-1962,1395,-1942,1409,-1910,1440,-1888,1456,-1866,1477,-1855,1486,-1852,1490,-1852,1492,-1852,1494,-1853,1496,-1858,1498,-1878,1500,-1896,1504,-1919,1506,-1940,1510,-1975,1511,-1999,1516,-2005,1516,-2010,1516,-2015,1514,-2017,1513,-2018,1511,-2017,1509,-2016,1506,-2013,1503,-2008,1499,-1995,1491,-1992,1488,-1991,1485,-1991,1483,-1992,1477,-1996,1470,-2015,1447,-2054,1409,-2069,1391,-2079,1380,-2116,1325,-2140,1291,-2154,1272,-2158,1268,-2163,1265,-2202,1249,-2221,1241,-2226,1238,-2229,1235,-2229,1233,-2228,1232,-2226,1230,-2221,1229,-2206,1228,-2170,1228,-2161,1229,-2156,1231,-2149,1236,-2114,1269,-2099,1279,-2085,1291,-2080,1294,-2075,1296,-2069,1297,-2036,1297,-2030,1296,-2016,1293,-1995,1290,-1978,1286,-1951,1285,-1931,1280,-1904,1279,-1884,1275,-1866,1273,-1849,1269,-1825,1267,-1808,1263,-1775,1262,-1754,1257,-1731,1255,-1710,1251,-1692,1250,-1672,1246,-1651,1245,-1631,1240,-1607,1238,-1590,1234,-1554,1232,-1540,1229,-1522,1226,-1485,1217,-1452,1216,-1428,1211,-1387,1210,-1381,1209,-1369,1206,-1364,1205,-1295,1204,-1286,1203,-1268,1199,-1256,1199,-1251,1200,-1246,1202,-1243,1206,-1243,1212,-1245,1217,-1250,1224,-1258,1231,-1266,1240,-1271,1243,-1273,1243,-1279,1243,-1287,1241,-1296,1240,-1323,1239,-1332,1240,-1338,1240,-1355,1245,-1382,1245,-1405,1251,-1453,1251,-1473,1256,-1497,1258,-1515,1262,-1550,1263,-1559,1264,-1574,1268,-1607,1269,-1624,1273,-1639,1275,-1656,1279,-1686,1280,-1694,1281,-1711,1286,-1716,1288,-1719,1292,-1720,1297,-1718,1299,-1715,1303,-1700,1314,-1674,1328,-1656,1339,-1644,1347,-1628,1356,-1613,1365,-1569,1391,-1539,1410,-1520,1420,-1508,1429,-1492,1437,-1477,1447,-1461,1455,-1446,1465,-1406,1486,-1389,1491,-1381,1493,-1285,1494,-1276,1495,-1264,1498,-1256,1499,-1202,1499,-1196,1498,-1194,1497,-1190,1493,-1189,1490,-1188,1485,-1189,1476,-1202,1436,-1207,1416,-1214,1399,-1220,1382,-1225,1362,-1238,1323,-1249,1295,-1254,1277,-1258,1266,-1259,1261,-1259,1259,-1258,1257,-1256,1256,-1254,1255,-1240,1254,-1235,1252,-1233,1250,-1232,1248,-1230,1243,-1228,1228,-1226,1223,-1222,1218,-1216,1213,-1208,1204,-1204,1201,-1201,1200,-1189,1199,-1120,1199,-1111,1198,-1097,1194,-1088,1193,-995,1193,-987,1192,-972,1188,-963,1187,-861,1187,-855,1186,-841,1183,-835,1182,-751,1181,-742,1180,-734,1178,-728,1177,-722,1178,-711,1180,-705,1180,-688,1177,-682,1176,-625,1176,-608,1171,-599,1170,-455,1170,-446,1169,-435,1166,-426,1165,-345,1164,-339,1163,-325,1160,-319,1159,-223,1158,-217,1157,-203,1154,-197,1153,-65,1152,-56,1151,-44,1148,-38,1147,30,1147,48,1142,57,1141,158,1141,164,1140,182,1136,194,1135,299,1135,304,1134,316,1131,325,1130,403,1129,411,1128,423,1125,432,1124,585,1124,593,1122,608,1118,642,1107,659,1102,682,1100,706,1095,739,1095,745,1094,750,1091,757,1086,760,1082,762,1076,764,1056,766,1047,770,1039,771,1037,776,1034],
'side_barre':[-1602,1582,-1596,1582,-1591,1585,-1585,1586,-1502,1586,-1485,1592,-1449,1592,-1443,1593,-1437,1596,-1431,1597,-1373,1598,-1367,1599,-1361,1602,-1355,1603,-1296,1604,-1290,1605,-1284,1608,-1278,1609,-1208,1610,-1202,1612,-1196,1618,-1190,1620,-1184,1621,-1161,1621,-1143,1615,-1061,1615,-1056,1618,-1050,1629,-1044,1632,-1038,1633,-1015,1633,-1003,1632,-997,1630,-991,1624,-985,1621,-903,1621,-898,1624,-892,1630,-886,1632,-880,1631,-874,1628,-868,1627,-845,1627,-839,1628,-833,1631,-827,1632,-821,1631,-816,1628,-810,1627,-769,1627,-763,1629,-757,1635,-751,1638,-728,1638,-722,1635,-716,1630,-710,1629,-698,1632,-622,1632,-617,1631,-611,1628,-605,1627,-558,1627,-552,1628,-546,1631,-540,1632,-511,1632,-505,1631,-499,1628,-494,1627,-488,1629,-482,1635,-476,1638,-347,1638,-341,1635,-335,1629,-330,1627,-312,1625,-306,1622,-300,1621,-230,1621,-224,1624,-218,1630,-213,1632,-207,1632,-201,1630,-195,1624,-189,1621,-177,1619,-166,1615,-101,1615,-84,1621,-66,1620,-60,1618,-54,1612,-49,1610,-8,1609,-2,1608,4,1605,10,1604,57,1603,63,1602,69,1599,74,1598,104,1597,109,1596,115,1593,121,1592,150,1592,168,1586,186,1587,192,1589,197,1597,203,1598,244,1598,262,1592,273,1592,291,1593,295,1595,295,1601,279,1605,273,1608,268,1609,221,1609,215,1610,209,1613,203,1612,197,1604,191,1603,174,1604,168,1606,162,1612,156,1615,150,1615,145,1617,133,1625,127,1626,109,1627,104,1628,98,1631,92,1632,63,1633,57,1634,51,1637,45,1638,-25,1638,-43,1644,-183,1644,-207,1643,-218,1645,-224,1648,-230,1649,-300,1650,-306,1651,-312,1654,-318,1655,-751,1655,-757,1654,-769,1645,-780,1639,-786,1638,-792,1641,-798,1647,-816,1654,-821,1655,-892,1655,-898,1654,-903,1651,-909,1650,-1003,1649,-1009,1648,-1015,1645,-1026,1643,-1143,1644,-1161,1638,-1249,1638,-1255,1637,-1261,1634,-1266,1633,-1325,1632,-1331,1631,-1337,1628,-1343,1627,-1426,1626,-1431,1625,-1437,1622,-1443,1621,-1461,1621,-1467,1622,-1473,1625,-1479,1626,-1502,1626,-1508,1625,-1514,1622,-1520,1621,-1543,1620,-1549,1619,-1561,1611,-1579,1607,-1591,1599,-1599,1595,-1607,1589,-1606,1583],
'side_bas_noir':[-2377,673,-2369,684,-2366,687,-2363,690,-2356,691,-2331,688,-2302,687,-2279,683,-2247,681,-2222,677,-2192,675,-2103,660,-2074,657,-2041,649,-2012,646,-1971,637,-1945,634,-1912,626,-1887,623,-1882,621,-1874,617,-1856,604,-1850,600,-1843,598,-1836,599,-1807,609,-1801,613,-1797,617,-1794,622,-1791,630,-1780,663,-1769,682,-1760,702,-1749,720,-1742,742,-1738,753,-1732,763,-1713,788,-1703,798,-1679,819,-1655,835,-1629,851,-1593,867,-1580,871,-1558,877,-1491,889,-1456,890,-1428,895,-1410,896,-1389,895,-1367,891,-1355,890,-1275,889,-1229,883,-1194,874,-1152,866,-1144,864,-1121,854,-1097,846,-1072,834,-1055,824,-1046,817,-1006,782,-996,771,-965,728,-947,701,-938,686,-912,628,-901,595,-897,577,-893,536,-892,527,-890,522,-885,513,-874,502,-866,496,-858,493,-850,492,-841,491,-739,491,-727,490,-708,486,-696,486,-570,485,-559,484,-542,481,-530,480,-477,479,-446,476,-430,478,-421,478,-399,475,-388,474,-277,474,-265,473,-248,469,-240,468,-147,468,-136,467,-116,463,-107,462,-12,462,-3,461,22,457,58,456,70,456,81,452,98,443,105,441,111,442,116,443,138,453,146,455,152,455,160,454,177,452,186,451,276,450,287,449,304,446,315,445,420,445,432,444,451,440,466,439,595,439,606,438,623,435,635,434,715,433,724,432,744,429,752,428,875,427,887,427,912,422,948,422,962,424,972,427,977,430,981,433,985,439,989,450,998,494,1013,555,1032,609,1048,650,1065,686,1078,709,1087,724,1101,743,1110,755,1120,766,1133,778,1170,805,1182,812,1204,823,1251,841,1276,846,1297,852,1311,855,1353,856,1381,860,1395,860,1412,857,1420,856,1429,857,1448,860,1466,860,1494,856,1526,854,1546,851,1569,848,1602,841,1653,829,1700,811,1725,799,1734,792,1761,770,1776,756,1786,745,1793,736,1825,693,1836,676,1845,660,1859,630,1877,586,1883,569,1893,535,1896,520,1904,473,1909,422,1910,411,1912,406,1915,401,1920,396,1928,394,1936,393,2032,393,2040,392,2048,390,2053,386,2056,380,2060,351,2063,341,2067,335,2069,334,2074,332,2078,332,2083,334,2087,337,2091,341,2093,345,2095,351,2099,370,2101,378,2106,383,2110,385,2114,386,2142,382,2181,381,2189,380,2212,376,2247,375,2275,370,2329,370,2337,369,2342,368,2349,365,2352,359,2355,351,2358,335,2361,326],
'front_calandre':[270,681,264,679,252,679,-264,679,-270,681,-276,683,-282,684,-295,685,-301,686,-307,689,-313,690,-319,689,-325,686,-331,685,-337,685,-343,686,-349,689,-355,690,-380,691,-386,692,-392,695,-398,696,-428,697,-434,698,-440,700,-452,704,-459,706,-465,708,-477,708,-483,709,-495,715,-501,720,-507,726,-515,740,-518,751,-521,757,-524,768,-527,774,-530,786,-533,792,-536,803,-545,815,-546,821,-547,826,-548,832,-550,834,-556,839,-562,840,-580,841,-586,842,-588,844,-588,849,-579,861,-574,870,-568,878,-556,885,-550,887,-544,890,-541,896,-540,901,-537,907,-519,920,-513,921,-507,920,-501,917,-495,916,-489,917,-471,926,-465,927,-252,927,-106,927,-100,926,-82,917,-76,916,-70,916,76,916,82,917,100,926,106,927,112,927,459,927,465,927,471,926,489,917,495,916,501,917,507,920,513,921,519,920,538,907,540,901,541,896,544,890,550,887,556,885,568,878,574,870,579,861,588,849,588,844,586,842,580,841,562,840,556,839,548,832,545,815,536,803,533,792,530,786,527,774,524,768,521,757,518,751,515,740,509,728,504,722,495,715,483,709,477,708,465,708,459,706,452,704,440,700,434,698,428,697,398,696,392,695,386,692,380,691,355,690,349,689,343,686,337,685,331,685,325,686,319,689,313,690,307,689,301,686,295,685,282,684,276,683],
'front_phare':[756,860,750,858,744,858,653,858,647,858,641,860,635,862,629,864,525,864,519,865,513,868,495,871,489,874,483,875,471,876,465,877,459,881,448,890,439,896,437,901,440,904,446,908,459,912,471,917,477,918,489,916,501,916,507,917,513,920,519,921,531,922,537,923,544,926,556,929,562,932,568,933,580,933,586,935,592,937,598,939,604,939,610,941,616,943,622,944,635,945,641,946,659,955,665,956,683,957,689,958,695,961,708,964,714,966,720,968,738,968,744,969,750,972,768,975,774,978,786,981,793,984,805,986,811,987,823,985,829,983,835,979,843,971,855,948,856,942,857,930,858,925,861,919,862,913,862,884,862,878,859,873,853,870,835,869,829,868,823,865,817,864,768,864,762,862],
'front_feu_bas':[714,756,708,755,701,756,689,761,683,766,662,786,657,792,653,799,644,809,640,815,640,821,645,826,647,827,653,829,695,829,701,831,708,833,714,835,762,835,768,837,774,839,780,840,799,841,823,841,829,842,835,845,841,846,859,847,864,844,862,832,861,826,858,821,855,803,852,797,848,786,844,780,835,772,829,767,817,761,811,760,726,760,720,758],
'front_grille_basse':[349,397,343,396,331,396,-337,396,-343,396,-349,397,-355,400,-361,401,-367,402,-610,402,-616,402,-622,403,-629,406,-635,407,-653,408,-659,409,-665,412,-671,413,-726,413,-732,415,-738,417,-744,419,-762,419,-768,420,-774,423,-780,424,-793,425,-799,426,-805,429,-811,430,-823,431,-829,433,-832,439,-832,456,-832,526,-832,532,-829,537,-823,540,-817,540,-811,539,-808,537,-807,532,-808,520,-807,514,-806,508,-799,502,-786,498,-768,490,-756,487,-750,484,-738,481,-732,478,-726,477,-683,476,-677,475,-671,473,-665,471,-653,471,-641,471,-635,473,-610,484,-592,496,-586,503,-574,507,-556,521,-537,525,-531,527,-519,530,-501,539,-495,540,-471,540,-465,539,-459,536,-452,535,-446,536,-440,539,-434,540,-343,540,428,540,434,540,440,539,446,536,452,535,459,536,465,539,471,540,495,540,501,539,519,530,531,527,537,525,556,521,574,507,586,503,592,496,610,484,635,473,641,471,653,471,665,471,671,473,677,475,683,476,726,477,732,478,738,481,750,484,756,487,768,490,786,498,799,502,806,508,807,514,808,520,807,532,808,537,811,539,817,540,823,540,829,537,832,532,832,480,832,439,829,433,823,431,811,430,805,429,799,426,793,425,780,424,774,423,768,420,762,419,744,419,738,417,732,415,726,413,671,413,665,412,659,409,653,408,635,407,629,406,622,403,616,402,367,402,361,401,355,400],
'front_ouie':[799,426,793,425,786,425,781,428,778,433,777,439,777,480,778,485,779,491,786,498,799,502,800,503,806,508,807,514,807,526,806,532,803,537,802,543,802,612,801,618,800,624,797,630,796,636,796,682,797,688,800,693,802,699,805,705,811,707,823,707,829,705,835,699,841,693,844,688,846,682,855,664,856,659,857,624,858,618,861,612,862,607,862,532,863,526,864,520,867,514,868,508,868,474,867,468,864,462,862,451,859,445,853,441,847,438,835,435,829,432,823,431,811,430,805,429],
'front_bas':[871,269,859,269,780,269,774,270,768,273,762,274,756,273,750,270,744,269,738,269,544,269,537,269,531,272,522,283,513,290,507,292,501,292,-495,292,-507,292,-513,290,-522,283,-531,272,-537,269,-544,269,-738,269,-744,269,-750,270,-756,273,-762,274,-768,273,-774,270,-780,269,-865,269,-871,269,-877,272,-880,277,-881,295,-881,364,-880,370,-878,375,-871,378,-853,378,-671,378,-665,378,-659,376,-653,370,-647,368,-641,370,-635,376,-629,378,-616,378,-610,377,-604,374,-598,373,-562,373,-550,373,-544,374,-537,377,-531,378,-525,378,-519,377,-513,374,-507,373,-422,372,-416,371,-410,368,-404,367,-386,367,398,367,404,367,410,368,416,371,422,372,507,373,513,374,519,377,525,378,531,378,537,377,544,374,550,373,586,373,598,373,604,374,610,377,616,378,622,378,629,378,635,376,641,370,647,368,653,370,659,376,665,378,671,378,865,378,871,378,877,376,880,370,881,364,881,289,880,277,877,272],
'front_pare_brise':[677,1189,659,1187,161,1187,149,1189,143,1192,137,1193,-167,1193,-173,1192,-179,1189,-191,1187,-671,1188,-677,1189,-684,1196,-686,1202,-686,1208,-685,1213,-682,1219,-679,1237,-676,1242,-668,1265,-668,1271,-664,1283,-660,1300,-651,1317,-648,1329,-645,1335,-642,1352,-639,1358,-636,1369,-633,1375,-630,1393,-627,1398,-624,1410,-615,1427,-612,1445,-603,1456,-600,1462,-594,1468,-580,1475,-574,1476,-550,1477,-544,1479,-537,1484,-531,1484,-525,1479,-519,1477,-507,1477,-501,1478,-489,1486,-483,1488,-477,1488,-459,1482,-446,1482,-428,1488,-386,1488,-380,1489,-373,1492,-367,1493,-276,1493,-270,1492,-264,1487,-260,1479,-255,1473,-246,1465,-240,1461,-234,1459,-179,1459,-155,1451,-143,1443,-131,1440,-124,1437,-118,1436,118,1436,124,1437,131,1440,143,1443,155,1451,179,1459,234,1459,240,1461,246,1465,255,1473,260,1479,264,1487,270,1492,276,1493,367,1493,373,1492,380,1489,386,1488,477,1488,495,1482,544,1482,556,1486,562,1484,568,1473,574,1471,586,1470,592,1467,595,1462,595,1456,597,1450,602,1445,610,1439,613,1433,614,1421,615,1416,622,1404,629,1398,631,1393,633,1375,636,1369,639,1358,642,1352,645,1335,654,1317,658,1300,672,1260,676,1242,685,1225,688,1213,690,1208,690,1202,686,1196,683,1193],
'rear_lunette':[-489,1281,-483,1280,-471,1280,483,1280,489,1281,495,1284,507,1286,513,1287,515,1289,521,1294,527,1306,528,1312,528,1317,527,1323,524,1329,521,1346,518,1352,517,1358,516,1369,515,1375,512,1381,510,1387,510,1398,508,1404,500,1421,498,1427,498,1439,496,1445,489,1458,480,1468,472,1473,471,1475,459,1478,452,1481,446,1482,440,1482,-446,1482,-452,1481,-459,1478,-471,1475,-477,1470,-489,1458,-496,1445,-498,1439,-498,1427,-500,1421,-508,1404,-510,1398,-510,1387,-512,1381,-515,1375,-516,1369,-517,1358,-518,1352,-521,1346,-524,1329,-527,1323,-528,1317,-528,1312,-527,1306,-519,1293,-513,1287,-507,1286,-495,1284],
'rear_cadre_lunette':[-671,1246,-647,1245,659,1245,671,1246,677,1248,679,1254,678,1260,676,1265,674,1271,674,1277,674,1289,676,1294,678,1300,678,1306,676,1312,674,1317,674,1329,672,1335,670,1341,666,1358,664,1364,662,1369,662,1381,660,1387,658,1393,654,1410,651,1416,648,1433,645,1439,644,1445,643,1456,642,1462,639,1468,636,1485,633,1491,630,1502,625,1508,616,1516,610,1519,604,1518,592,1513,586,1511,580,1511,574,1513,568,1515,556,1518,550,1521,544,1522,513,1523,507,1524,501,1527,495,1528,404,1528,398,1529,392,1530,386,1532,380,1532,373,1530,367,1529,313,1528,307,1527,305,1525,301,1522,288,1511,282,1507,276,1506,270,1505,-270,1505,-276,1506,-282,1507,-288,1511,-301,1522,-307,1527,-313,1528,-319,1528,-367,1529,-373,1530,-380,1532,-386,1532,-392,1530,-398,1529,-404,1528,-495,1528,-501,1527,-507,1524,-513,1523,-544,1522,-550,1521,-556,1518,-568,1515,-574,1513,-580,1511,-586,1511,-592,1513,-604,1518,-610,1519,-616,1516,-625,1508,-629,1504,-630,1502,-633,1491,-636,1485,-639,1468,-642,1462,-643,1456,-644,1445,-645,1439,-648,1433,-651,1416,-654,1410,-658,1393,-660,1387,-662,1381,-662,1369,-664,1364,-666,1358,-670,1341,-672,1335,-674,1329,-674,1317,-676,1312,-678,1306,-678,1300,-676,1294,-674,1289,-674,1271,-676,1265,-678,1260,-679,1254,-677,1248],
'rear_feu':[-823,1032,-811,1031,-434,1032,-428,1033,-422,1037,-389,1069,-384,1075,-384,1081,-386,1082,-392,1083,-398,1083,-434,1084,-440,1085,-446,1088,-452,1089,-465,1089,-471,1088,-477,1085,-483,1084,-489,1084,-495,1085,-501,1088,-507,1089,-556,1090,-561,1092,-564,1098,-561,1104,-556,1106,-544,1107,-537,1108,-531,1111,-525,1112,-477,1113,-471,1114,-465,1116,-459,1118,-452,1118,-410,1118,-404,1120,-402,1121,-398,1125,-392,1133,-385,1138,-372,1156,-371,1161,-372,1167,-380,1174,-386,1176,-489,1176,-495,1177,-501,1180,-507,1181,-556,1182,-562,1183,-568,1185,-574,1185,-580,1183,-586,1182,-598,1182,-604,1183,-610,1186,-616,1187,-622,1186,-629,1183,-635,1182,-641,1182,-647,1183,-653,1186,-665,1189,-671,1192,-677,1193,-683,1192,-689,1189,-695,1188,-774,1187,-780,1186,-786,1181,-791,1173,-800,1161,-812,1138,-815,1127,-818,1121,-822,1109,-830,1092,-832,1086,-832,1081,-832,1040,-829,1034],
'rear_barre':[-313,1045,-307,1044,-270,1043,270,1043,301,1043,307,1044,313,1045,319,1050,320,1052,323,1063,319,1068,313,1064,307,1057,301,1054,295,1055,289,1057,282,1069,276,1071,270,1072,-270,1072,-276,1071,-282,1069,-288,1058,-295,1055,-301,1054,-307,1057,-313,1064,-319,1068,-323,1063,-321,1057,-320,1052],
'rear_stop':[-276,1518,-270,1517,-9,1517,270,1517,276,1518,278,1520,276,1522,258,1522,21,1522,15,1522,9,1527,3,1522,-3,1522,-9,1527,-15,1522,-21,1522,-270,1522,-276,1522,-278,1520],
'rear_bas_noir':[-871,338,-853,338,859,338,871,338,878,341,880,347,881,352,880,653,879,659,874,664,865,671,853,675,847,677,841,679,829,679,823,681,820,682,817,683,811,684,786,685,780,686,774,689,768,690,744,691,738,692,732,695,726,696,708,697,695,698,683,697,671,697,665,698,647,705,641,710,635,708,629,704,622,702,604,702,216,702,210,702,203,704,197,706,191,706,185,704,179,702,173,702,-173,702,-179,702,-185,704,-191,706,-197,706,-203,704,-210,702,-216,702,-616,702,-622,702,-629,704,-635,708,-641,710,-647,705,-665,698,-671,697,-683,697,-695,698,-708,697,-726,696,-732,695,-738,692,-744,691,-768,690,-774,689,-780,686,-786,685,-811,684,-817,683,-823,681,-829,679,-841,679,-847,677,-853,675,-865,671,-867,670,-874,664,-878,660,-879,659,-880,653,-881,352,-880,347,-878,341],
'rear_skid':[-641,612,-635,611,-629,612,-622,614,-604,617,-598,620,-592,621,-586,621,580,621,592,621,598,620,604,617,622,614,629,612,635,611,641,612,643,612,641,613,637,618,631,624,622,631,614,636,604,644,598,648,592,650,495,650,489,652,483,654,477,656,471,656,-471,656,-477,656,-483,654,-489,652,-495,650,-586,650,-592,650,-598,648,-604,644,-614,636,-622,631,-629,627,-637,618,-641,613,-643,612],
'rear_catadioptre':[-744,611,-738,610,-732,611,-726,615,-720,616,-708,616,-702,618,-698,624,-700,630,-701,631,-708,631,-714,628,-720,625,-726,624,-738,627,-744,627,-750,625,-752,624,-752,618],
'side_feu':[-2339,1028,-2333,1026,-2321,1023,-2309,1025,-2298,1026,-2050,1026,-2044,1025,-2032,1023,-2021,1025,-2009,1024,-2003,1026,-1981,1046,-1962,1056,-1946,1069,-1936,1075,-1922,1086,-1913,1092,-1897,1106,-1891,1111,-1885,1114,-1879,1118,-1870,1127,-1864,1133,-1865,1138,-1870,1144,-1888,1161,-1897,1169,-1909,1174,-1920,1177,-1926,1180,-1932,1181,-1938,1181,-1944,1180,-1950,1177,-1956,1176,-1968,1176,-1973,1177,-1979,1180,-1985,1181,-2050,1182,-2056,1181,-2062,1180,-2068,1177,-2074,1176,-2097,1176,-2103,1176,-2109,1177,-2115,1180,-2121,1181,-2186,1182,-2191,1181,-2197,1180,-2203,1177,-2209,1176,-2221,1176,-2227,1174,-2233,1172,-2239,1170,-2244,1170,-2256,1172,-2262,1170,-2268,1166,-2274,1165,-2280,1166,-2286,1168,-2292,1170,-2298,1170,-2303,1168,-2315,1162,-2321,1155,-2329,1150,-2333,1146,-2334,1144,-2336,1138,-2335,1133,-2327,1127,-2321,1115,-2303,1103,-2298,1101,-2262,1100,-2257,1098,-2254,1092,-2257,1086,-2262,1084,-2268,1082,-2274,1079,-2280,1078,-2286,1078,-2321,1077,-2327,1076,-2333,1072,-2340,1063,-2346,1052,-2347,1046,-2346,1040,-2343,1034],
'side_catadioptre':[-2150,582,-2144,581,-2138,582,-2135,584,-2136,589,-2144,596,-2156,602,-2168,605,-2174,608,-2180,609,-2197,610,-2203,611,-2209,614,-2215,615,-2239,616,-2244,617,-2250,620,-2256,621,-2268,621,-2273,618,-2274,612,-2270,607,-2268,605,-2256,600,-2250,598,-2227,598,-2221,596,-2215,594,-2197,591,-2191,588,-2186,587,-2162,586,-2156,585],
'side_poignee_av':[-90,1003,-86,994,-74,987,-55,980,-31,975,-3,972,28,971,58,972,86,975,110,980,129,987,141,994,145,1003,141,1011,129,1018,110,1025,86,1030,58,1033,28,1034,-3,1033,-31,1030,-55,1025,-74,1018,-86,1011],
'side_poignee_ar':[-1143,1052,-1139,1043,-1128,1036,-1109,1029,-1085,1024,-1057,1021,-1026,1020,-996,1021,-968,1024,-944,1029,-925,1036,-913,1043,-909,1052,-913,1060,-925,1068,-944,1074,-968,1079,-996,1082,-1026,1083,-1057,1082,-1085,1079,-1109,1074,-1128,1068,-1139,1060],
'side_joint_av':[982,1173,988,1136,994,1087,997,1037,999,988,1000,938,1000,876,997,664,995,627,992,590,988,553,984,528,979,504,973,479,969,467,964,456,958,445],
'side_joint_b':[-130,1150,-127,1067,-122,984,-116,901,-99,700,-93,617,-89,534,-89,486,-89,451],
'side_joint_ar':[-1214,1179,-1197,1028,-1191,986,-1187,959,-1178,918,-1172,891,-1159,852,-1149,826,-1138,801,-1125,777,-1110,753,-1086,720,-1069,698,-1051,677,-985,605,-966,584,-949,562,-933,540,-920,516,-908,491,-904,478,-900,465,-897,451],
'side_pli_bas':[953,560,864,565,730,569,596,571,328,572,194,574,61,577,-28,580,-162,588,-295,599,-563,624,-607,629,-652,635,-696,642,-740,650,-783,661,-826,673,-867,688,-909,704,-949,723,-989,744,-1028,765,-1143,834,-1182,855,-1222,875,-1264,891,-1306,906,-1349,918,-1392,928,-1436,937,-1481,943,-1525,948,-1570,951,-1614,953],
'top_pare_brise':[947,-698,953,-700,964,-700,970,-698,976,-695,988,-692,994,-688,1013,-667,1022,-642,1030,-624,1033,-606,1036,-600,1039,-581,1042,-575,1045,-563,1048,-557,1049,-551,1049,-539,1061,-509,1061,-496,1065,-484,1068,-460,1071,-454,1074,-430,1077,-424,1078,-418,1079,-399,1080,-393,1083,-387,1086,-375,1089,-369,1090,-363,1090,-345,1096,-326,1096,-284,1102,-266,1102,-223,1103,-217,1106,-211,1107,-205,1108,-162,1109,-156,1112,-150,1113,-144,1114,26,1113,38,1110,44,1099,50,1096,56,1096,80,1099,87,1110,93,1111,99,1108,111,1107,208,1106,214,1103,220,1102,226,1102,269,1096,287,1096,329,1090,348,1090,366,1089,372,1086,378,1083,390,1080,396,1079,402,1078,421,1077,427,1074,433,1071,457,1068,463,1065,487,1061,500,1061,512,1059,518,1051,536,1048,554,1045,560,1042,578,1039,585,1036,603,1033,609,1030,627,1022,639,1018,657,1013,670,996,688,970,701,964,703,953,703,929,695,923,692,917,691,906,691,900,689,894,686,876,684,871,683,865,680,859,679,841,678,835,677,830,674,800,671,795,668,783,665,777,662,759,660,754,659,748,656,742,655,724,654,718,653,713,650,695,648,689,647,683,644,654,641,648,638,642,636,631,636,595,624,578,624,572,622,560,617,549,609,541,597,540,591,540,566,541,560,544,554,547,542,556,530,559,512,562,506,565,493,569,481,569,469,575,451,575,433,579,421,582,408,585,402,586,396,587,305,588,299,591,293,594,281,601,273,625,261,636,258,660,246,666,240,673,226,674,220,675,190,676,184,679,178,682,165,687,159,697,153,704,147,708,141,714,129,715,123,715,-126,714,-132,709,-138,697,-150,687,-156,682,-162,679,-181,676,-187,675,-193,674,-223,673,-229,660,-244,654,-249,642,-252,625,-261,613,-264,601,-270,594,-278,591,-290,588,-296,587,-302,586,-393,585,-399,582,-405,579,-418,575,-430,575,-454,571,-466,562,-503,559,-509,556,-527,541,-557,540,-563,540,-594,542,-600,546,-606,554,-613,566,-617,584,-625,590,-627,607,-627,625,-633,642,-633,648,-635,654,-638,660,-639,672,-639,683,-644,713,-647,718,-650,736,-653,742,-656,759,-659,765,-662,771,-663,789,-664,795,-665,800,-668,824,-671,830,-674,835,-675,853,-676,859,-677,865,-680,888,-683,894,-686,906,-689,917,-694,935,-694],
'top_toit_av':[-236,-358,-230,-360,191,-360,197,-358,203,-355,215,-352,222,-345,225,-339,234,-326,235,-320,235,317,234,323,228,336,221,348,209,355,197,361,191,363,-230,363,-236,361,-250,354,-254,351,-262,342,-266,336,-270,317,-274,305,-274,-162,-268,-181,-268,-326,-266,-333,-254,-351],
'top_toit_ar':[-798,-358,-792,-360,-441,-360,-435,-358,-421,-351,-417,-348,-409,-339,-405,-333,-403,-326,-403,244,-399,257,-399,263,-403,275,-403,329,-405,336,-409,342,-417,351,-423,355,-435,361,-441,363,-453,363,-704,363,-710,362,-716,360,-722,348,-728,345,-739,345,-745,347,-751,352,-757,360,-763,362,-786,363,-792,361,-816,349,-824,342,-828,336,-830,329,-830,-326,-828,-333,-824,-339,-816,-348,-812,-351],
'top_lunette':[-2180,-522,-2174,-524,-2138,-524,-2127,-519,-2109,-516,-2103,-513,-2091,-510,-2085,-507,-2074,-504,-2067,-496,-2065,-490,-2067,-484,-2075,-472,-2084,-454,-2093,-442,-2099,-430,-2104,-411,-2112,-387,-2112,-375,-2114,-369,-2122,-351,-2123,-345,-2123,-333,-2122,-326,-2114,-308,-2112,-302,-2112,-181,-2118,-162,-2118,-120,-2119,-114,-2122,-108,-2123,-102,-2124,-11,-2125,-5,-2128,2,-2130,14,-2128,26,-2125,32,-2124,38,-2123,105,-2122,111,-2119,117,-2118,123,-2118,165,-2112,184,-2112,305,-2114,311,-2122,329,-2123,336,-2123,348,-2122,354,-2114,372,-2112,378,-2112,390,-2104,414,-2096,433,-2092,445,-2084,457,-2075,475,-2065,487,-2061,493,-2062,500,-2068,504,-2074,507,-2091,510,-2097,513,-2109,515,-2115,516,-2121,519,-2133,522,-2138,525,-2144,527,-2174,527,-2180,525,-2186,521,-2199,506,-2210,481,-2212,475,-2212,463,-2216,451,-2220,433,-2224,421,-2224,402,-2225,396,-2228,390,-2229,384,-2230,360,-2231,354,-2234,348,-2237,329,-2240,323,-2241,317,-2242,244,-2243,238,-2246,232,-2247,226,-2248,123,-2249,117,-2252,111,-2253,105,-2253,-29,-2252,-35,-2249,-41,-2248,-47,-2247,-126,-2246,-132,-2243,-138,-2242,-144,-2242,-156,-2243,-162,-2246,-169,-2247,-175,-2247,-223,-2246,-229,-2243,-235,-2242,-241,-2241,-314,-2240,-320,-2237,-326,-2234,-351,-2231,-357,-2230,-363,-2229,-381,-2228,-387,-2225,-393,-2224,-399,-2224,-418,-2220,-430,-2216,-448,-2212,-460,-2212,-472,-2210,-478,-2197,-505,-2186,-518],
'top_barre':[-1602,521,-1461,521,-1455,522,-1449,525,-1443,527,-1190,527,-1173,533,-1149,533,-1138,529,-1132,529,-1102,539,-851,539,-833,545,-581,545,-564,551,-447,551,-441,553,-435,556,-429,557,-423,557,-417,556,-412,553,-406,551,-376,551,-365,556,-359,557,-294,557,-283,562,-277,563,-265,563,-259,562,-254,559,-248,558,-242,559,-236,562,-230,563,-218,563,-213,562,-207,559,-195,557,-183,559,-177,562,-172,563,-154,563,-148,562,-142,559,-136,557,-101,557,-95,559,-90,562,-84,563,-31,564,-25,565,-19,568,-13,569,197,570,203,571,209,574,214,578,215,585,211,591,209,592,203,593,197,593,191,592,186,589,180,588,-90,588,-101,586,-107,583,-113,582,-406,581,-412,580,-417,577,-423,576,-593,575,-599,574,-605,571,-617,569,-892,569,-898,567,-909,559,-915,557,-1138,557,-1143,556,-1149,553,-1155,551,-1384,551,-1396,547,-1402,546,-1408,547,-1414,549,-1420,549,-1431,545,-1591,545,-1596,543,-1602,539,-1605,536,-1609,530,-1607,524],
}
# PLC-TG-END
# PLC-ML-BEGIN : courbes du plan coté (Getoutlines, AMG G 63 2018, raster) recalées sur les cotes officielles, en mm : clé = vue (side, front, rear, top) + indice du dessin dans sa vue (>= 1000 : boucle fermée = région blanche du dessin) ; (a,b) = (x,z) en profil, (y,z) en face et arrière, (x,y) en dessus
PLCC['ml']={
'side2':[-1224,1945,-1108,1945],
'side3':[-1808,1864,-1833,1864,-1838,1868,-1858,1868,-1863,1873,-1878,1873,-1883,1878,-1897,1878,-1902,1883,-1907,1883,-1912,1888,-1922,1888,-1927,1892,-1947,1892],
'side4':[491,1873,477,1873,472,1878,308,1878],
'side5':[390,1859,506,1859,510,1854],
'side6':[361,1859,-1739,1859],
'side7':[361,1844,241,1844,236,1849,231,1849],
'side8':[-1734,1849,-24,1849],
'side9':[-1932,1844,-1932,1820,-1937,1816,-1937,1792,-1942,1787,-1942,1768,-1947,1763,-1947,1739,-1952,1734,-1952,1710,-1957,1706,-1957,1682,-1962,1677,-1962,1658,-1967,1653,-1967,1629,-1972,1624,-1972,1600,-1977,1595,-1977,1571,-1982,1567,-1982,1547,-1986,1543,-1986,1528,-1991,1523,-1991,1495,-1996,1490,-1996,1476,-2001,1471,-2001,1447,-2006,1442,-2006,1418,-2011,1413,-2011,1394,-2016,1389,-2016,1365,-2021,1361,-2021,1337,-2026,1332,-2026,1313,-2031,1308,-2031,1284,-2036,1279,-2036,1255,-2041,1250,-2041,1226,-2046,1222,-2046,1202,-2051,1198,-2051,1188],
'side11':[-1739,1835,-24,1835],
'side12':[814,675,814,599,809,594,809,580,804,575,804,565,799,561,795,556,785,546,770,546,766,541,-111,541,-116,546,-130,546,-135,551,-140,551,-145,556,-145,561,-150,565,-150,570,-154,575,-154,580,-159,584,-159,613,-164,618,-164,1773,-159,1777,-159,1792,-150,1801,-150,1806,-140,1816,-135,1820,342,1820,347,1816,428,1816],
'side13':[-1055,1155,-1055,996,-1050,992,-1050,968,-1045,963,-1045,958,-1041,953,-1041,949,-1031,939,-1031,934,-1021,925,-1021,920,-1012,910,-1012,905,-1007,901,-1007,896,-997,886,-997,881,-992,877,-988,872,-988,867,-978,858,-978,848,-968,838,-968,834,-959,824,-959,819,-949,810,-949,805,-939,795,-939,790,-935,786,-935,781,-925,771,-925,767,-915,757,-915,752,-911,747,-906,743,-906,738,-901,733,-901,728,-891,719,-891,714,-882,704,-882,699,-877,695,-877,690,-867,680,-867,675,-862,671,-858,666,-858,661,-853,656,-853,652,-848,647,-848,642,-838,632,-838,628,-829,618,-829,613,-824,608,-824,604,-814,594,-814,589,-790,565,-790,561,-785,556,-781,556,-776,551,-771,551,-766,546,-752,546,-747,541,-260,541,-256,546,-246,546,-227,565,-227,575,-222,580,-222,594,-217,599,-217,1773,-222,1777,-222,1787,-227,1792,-227,1797,-241,1811,-246,1811,-251,1816,-260,1816,-265,1820,-959,1820,-964,1816,-968,1816,-983,1801,-988,1801,-1002,1787,-1002,1782,-1007,1777,-1007,1763,-1012,1758,-1012,1749,-1017,1744,-1017,1710,-1021,1706,-1021,1653,-1026,1648,-1026,1586,-1031,1581,-1031,1523,-1036,1519,-1036,1485,-1041,1480,-1041,1418,-1045,1413,-1045,1332,-1050,1327,-1050,1188],
'side15':[467,1801,472,1801,477,1797,481,1797,491,1787,496,1787,530,1753,530,1749,534,1744,544,1734,544,1729,549,1725,549,1720,559,1710,559,1706,568,1696,568,1691,573,1686,573,1682,583,1672,583,1667,587,1662,592,1658,592,1653,597,1648,597,1643,607,1634,607,1629,611,1624,611,1619,621,1610,621,1605,626,1600,626,1595,636,1586,636,1581,640,1576,640,1571,650,1562,650,1557,655,1552,655,1547,660,1543,664,1538,664,1533,669,1528,669,1523,679,1514,679,1509,684,1504,684,1500,693,1490],
'side17':[491,1729,472,1749,467,1749,462,1753,453,1763,443,1763,438,1768,428,1768,424,1773,390,1773,385,1777,-24,1777,-29,1773,-53,1773,-58,1768,-63,1768,-72,1758,-82,1749,-97,1734,-97,1729,-101,1725,-101,1686,-97,1682,-97,1672,-101,1667,-101,1629,-97,1624,-97,1614,-101,1610,-101,1586,-97,1581,-101,1576,-101,1557,-97,1552,-101,1547,-101,1538,-97,1533,-97,1528,-101,1523,-101,1485,-97,1480,-97,1332,-92,1327,-92,1317,-87,1313,-87,1303,-82,1298,-82,1294,-72,1284,-68,1279,-63,1279,-58,1274,-48,1274,-44,1270,539,1270],
'side18':[-284,1308,-284,1313,-280,1317,-280,1332,-275,1337,-275,1710,-280,1715,-280,1725,-284,1729,-284,1734,-294,1744,-294,1749,-299,1753,-304,1753,-313,1763,-318,1763,-328,1773,-347,1773,-352,1777,-867,1777,-872,1773,-891,1773,-896,1768,-901,1768,-906,1763,-911,1763,-915,1758,-930,1744,-930,1739,-939,1729,-939,1715,-949,1706,-949,1591,-954,1586,-954,1432,-959,1428,-959,1317,-954,1313,-954,1303,-949,1298,-949,1294,-939,1284,-935,1284,-925,1274,-911,1274,-906,1270,-342,1270,-337,1274,-318,1274,-308,1284,-304,1284,-294,1294,-289,1298,-289,1303],
'side19':[-1744,1773,-1209,1773],
'side23':[-2001,1341,-2001,1317,-1991,1308,-1972,1308,-1962,1317,-1962,1332,-1957,1337,-1957,1361,-1952,1365,-1952,1385,-1947,1389,-1947,1413,-1942,1418,-1942,1442,-1937,1447,-1937,1466,-1932,1471,-1932,1485,-1927,1490,-1927,1519,-1922,1523,-1922,1543,-1917,1547,-1917,1567,-1912,1571,-1912,1595,-1907,1600,-1907,1619,-1902,1624,-1902,1648,-1897,1653,-1897,1672,-1893,1677,-1893,1696,-1888,1701,-1888,1720],
'side28':[-1113,1691,-1113,1643,-1118,1638,-1118,1600,-1123,1595,-1123,1571,-1127,1567,-1127,1519,-1132,1514,-1132,1476,-1137,1471,-1137,1447,-1142,1442,-1142,1385,-1147,1380,-1147,1351,-1151,1346,-1151,1337],
'side31':[-294,1682,-294,1586,-299,1581,-299,1351,-304,1346],
'side32':[-308,1682,-308,1586],
'side35':[655,1447,655,1456,645,1466,645,1471,640,1476,640,1480,631,1490,631,1495,621,1504,621,1509,616,1514,616,1519,611,1523,607,1528,607,1533,602,1538,602,1543,592,1552,592,1557,587,1562,587,1567,583,1571,583,1576,573,1586,573,1591,568,1595,568,1600,559,1610],
'side43':[-313,1495,-313,1394],
'side46':[-1224,1332,-1224,1341,-1219,1346,-1219,1370,-1214,1375,-1214,1408,-1209,1413,-1209,1452,-1204,1456,-1204,1485],
'side53':[727,1365,722,1365,717,1370,708,1370,703,1375,689,1375,684,1380,664,1380,660,1385,621,1385],
'side56':[664,1346,645,1346,640,1351,592,1351,587,1356,568,1356],
'side57':[761,1317,756,1322,713,1322,708,1327,655,1327,650,1332,578,1332,573,1337,568,1337],
'side60':[814,1188,814,1270,809,1274,809,1284,804,1289,804,1298,799,1303,799,1308,795,1313,795,1317],
'side65':[-1838,1274,-1233,1274],
'side69':[2115,1164,2105,1164,2100,1169,2061,1169,2056,1174,2021,1174,2016,1179,1982,1179,1977,1183,1942,1183,1937,1188,1897,1188,1893,1193,1848,1193,1843,1198,1804,1198,1799,1202,1754,1202,1749,1207,1700,1207,1695,1212,1650,1212,1645,1217,1586,1217,1581,1222,1522,1222,1517,1226,1454,1226,1450,1231,1387,1231,1382,1236,1315,1236,1310,1241,1228,1241,1223,1246,1146,1246],
'side70':[770,1250,770,1246,766,1241,766,1231,761,1226,761,1222,751,1212,751,1202,746,1198,742,1193,626,1193,621,1198,621,1236,631,1246,640,1246,645,1250],
'side71':[1922,1145,1907,1145,1902,1150,1858,1150,1853,1155,1799,1155,1794,1159,1744,1159,1739,1164,1675,1164,1670,1169,1611,1169,1606,1174,1541,1174,1536,1179,1474,1179,1469,1183,1426,1183,1421,1188,1329,1188,1324,1193,1281,1193,1276,1198,1194,1198,1189,1202,1122,1202,1117,1207,1031,1207,1026,1212,949,1212,944,1217,934,1217],
'side72':[1893,1126,1853,1126,1848,1131,1744,1131,1739,1135,1690,1135,1685,1140,1606,1140,1601,1145,1527,1145,1522,1150,1450,1150,1445,1155,1368,1155,1363,1159,1291,1159,1286,1164,1209,1164,1204,1169,1127,1169,1122,1174,1045,1174,1040,1179,963,1179,958,1183,934,1183],
'side73':[1883,1092,1863,1092,1858,1097,1823,1097,1818,1102,1779,1102,1774,1107,1729,1107,1724,1111,1680,1111,1675,1116,1630,1116,1625,1121,1566,1121,1561,1126,1532,1126,1527,1131,1450,1131,1445,1135,1411,1135,1406,1140,1344,1140,1339,1145,1281,1145,1276,1150,1209,1150,1204,1155,1132,1155,1127,1159,1055,1159,1050,1164,978,1164,973,1169,939,1169],
'side75':[799,1174,-154,1174],
'side76':[-1036,1174,-236,1174],
'side77':[-2036,1174,-1070,1174],
'side81':[1108,838,1103,843,1103,848,1098,853,1098,858,1088,867,1088,872,1084,877,1084,881,1079,886,1079,891,1069,901,1069,905,1064,910,1064,915,1055,925,1055,929,1050,934,1050,939,1045,944,1045,949,1040,953,1040,958,1031,968,1031,973,1026,977,1026,982,1021,987,1021,992,1011,1001,1011,1006,1006,1011,1006,1016,997,1025,997,1030,992,1035,992,1040,987,1044,987,1049,982,1054,982,1059,978,1064,973,1068,973,1073,963,1083,963,1088,958,1092,958,1097,953,1102,953,1107,944,1116,944,1121,939,1126,939,1131,934,1135,934,1140,925,1150,925,1155],
'side83':[2090,1126,2100,1126,2105,1121,2150,1121,2155,1116,2189,1116,2194,1111,2204,1111],
'side90':[2056,733,2056,910,2061,915,2061,1054],
'side91':[814,824,814,1044],
'side92':[2199,1035,2224,1035,2229,1030,2258,1030,2263,1025,2268,1025,2278,1016,2293,1001,2293,963,2298,958,2298,939],
'side93':[2125,1040,2125,953,2130,949,2130,805],
'side94':[2199,829,2204,834,2204,838,2209,843,2209,853,2214,858,2214,877,2219,881,2219,958,2214,963,2214,982,2209,987,2209,996,2204,1001,2204,1006,2199,1011,2199,1016,2194,1020],
'side95':[1982,1016,1088,1016],
'side97':[756,1016,38,1016],
'side99':[-858,1016,-275,1016],
'side101':[-1996,1016,-1123,1016],
'side102':[-82,1011,0,1011,5,1006,5,1001,0,996,-82,996],
'side103':[-978,1011,-896,1011,-891,1006,-891,1001,-896,996,-978,996],
'side104':[1982,992,1093,992],
'side106':[756,992,38,992],
'side107':[-106,987,9,987],
'side108':[-858,992,-275,992],
'side109':[-886,987,-1002,987],
'side110':[-1123,992,-1991,992],
'side113':[1986,738,1982,743,1982,747,1977,752,1977,757,1967,767,1967,771,1957,781,1957,786,1947,795,1947,800,1942,805,1942,810,1932,819,1932,824,1922,834,1922,838,1912,848,1912,853,1902,862,1902,867,1893,877,1888,881,1868,901,1858,910,1853,910,1843,920,1838,920,1833,925,1828,925,1823,929,1818,929,1813,934,1808,934,1804,939,1789,939,1784,944,1769,944,1764,949,1749,949,1744,953,1621,953,1616,958,1421,958,1416,953,1320,953,1315,949,1286,949,1281,944,1267,944,1262,939,1252,939,1247,934,1238,934,1233,929,1228,929,1223,925,1218,925,1214,920,1209,920,1194,905,1189,905,1170,886,1170,881,1165,877,1161,872,1151,862,1146,858,1146,853,1132,838,1132,834],
'side114':[-814,527,-819,532,-819,537,-824,541,-824,546,-829,551,-829,556,-834,561,-834,565,-838,570,-838,575,-843,580,-843,584,-853,594,-853,599,-858,604,-858,608,-862,613,-862,618,-867,623,-867,628,-877,637,-877,642,-882,647,-882,652,-886,656,-886,661,-896,671,-896,675,-901,680,-901,685,-911,695,-911,699,-915,704,-915,709,-925,719,-925,723,-930,728,-930,733,-939,743,-939,747,-954,762,-954,767,-964,776,-964,781,-968,786,-978,795,-978,800,-983,805,-983,810,-988,814,-988,819,-992,824,-1002,834,-1002,838,-1017,853,-1021,858,-1031,867,-1031,872,-1041,881,-1045,886,-1060,901,-1065,905,-1079,920,-1089,920,-1094,925,-1098,925,-1103,929,-1108,929,-1113,934,-1118,934,-1123,939,-1132,939,-1137,944,-1156,944,-1161,949,-1175,949,-1180,953,-1185,949,-1195,949,-1200,953,-1281,953,-1286,958,-1462,958,-1467,953,-1576,953,-1581,949,-1606,949,-1611,944,-1625,944,-1630,939,-1645,939,-1650,934,-1655,934,-1660,929,-1670,929,-1680,920,-1685,920,-1695,910,-1700,910,-1710,901,-1719,891,-1749,862,-1749,858,-1754,853,-1754,848,-1764,838,-1764,834,-1774,824,-1774,819,-1779,814,-1779,810,-1789,800,-1789,795,-1794,790,-1794,786,-1804,776,-1808,771,-1808,762,-1818,752,-1818,747,-1828,738,-1828,733,-1833,728,-1833,723,-1843,714,-1843,709,-1853,699],
'side118':[1942,738,1942,743,1932,752,1932,757,1922,767,1922,771,1917,776,1917,781,1907,790,1907,795,1897,805,1897,810,1888,819,1888,824,1878,834,1878,838,1858,858,1858,862,1843,877,1838,877,1833,881,1823,891,1818,891,1808,901,1804,901,1799,905,1789,905,1784,910,1779,910,1774,915,1764,915,1759,920,1744,920,1739,925,1710,925,1705,929,1576,929,1571,934,1445,934,1440,929,1329,929,1324,925,1291,925,1286,920,1271,920,1267,915,1257,915,1252,910,1247,910,1242,905,1233,905,1223,896,1218,896,1214,891,1204,881,1199,881,1194,877,1189,872,1189,867,1185,862,1180,858,1165,843,1165,838,1151,824,1151,819,1141,810,1141,805,1137,800,1127,790,1122,786,1122,781,1112,771,1112,767,1103,757,1103,752,1093,743,1093,738,1084,728,1084,723,1074,714,1074,709,1064,699,1064,695,1055,685,1055,680,1050,675,1050,671,1040,661,1040,656,1035,652,1035,647,1026,637,1026,632,1021,628,1021,623,1016,618,1016,613,1006,604,1006,599,1002,594,1002,589,997,584,997,580,987,570,987,565,982,561,982,556,978,551,978,546,973,541,973,537,968,532],
'side119':[-1808,699,-1799,709,-1799,714,-1789,723,-1789,728,-1784,733,-1784,738,-1779,743,-1779,747,-1769,757,-1769,762,-1764,767,-1764,771,-1754,781,-1754,786,-1749,790,-1749,795,-1739,805,-1739,810,-1729,819,-1729,824,-1719,834,-1719,838,-1710,848,-1710,853,-1705,858,-1700,862,-1685,877,-1680,877,-1675,881,-1660,896,-1655,896,-1650,901,-1645,901,-1640,905,-1635,905,-1630,910,-1625,910,-1621,915,-1606,915,-1601,920,-1586,920,-1581,925,-1551,925,-1546,929,-1423,929,-1418,934,-1310,934,-1306,929,-1200,929,-1195,925,-1166,925,-1161,920,-1147,920,-1142,915,-1132,915,-1127,910,-1118,910,-1113,905,-1103,905,-1098,901,-1089,891,-1084,891,-1070,877],
'side121':[1754,814,1744,824,1744,829,1734,838,1719,853,1715,858,1705,867,1700,867,1695,872,1690,872,1685,877,1665,877,1660,881,1640,881,1635,886,1625,886,1621,891,1606,891],
'side122':[1324,877,1329,877,1334,881,1358,881,1363,886,1387,886,1392,891,1397,891,1401,886,1411,877,1416,877,1426,867,1430,862,1435,862,1440,858],
'side127':[1112,695,1122,704,1122,709,1132,719,1137,723,1141,728,1146,728,1170,752,1180,752,1189,762,1199,771,1204,771,1214,781,1218,786,1223,790,1223,795,1233,805,1233,810,1238,814,1242,819,1242,824,1262,843,1267,843,1271,848,1281,858,1286,858,1291,862,1295,867,1305,867],
'side131':[-1700,728,-1690,728,-1685,733,-1685,738,-1675,747,-1655,767,-1650,771,-1640,781,-1635,781,-1625,790,-1621,790,-1606,805,-1601,805,-1591,814,-1586,814,-1581,819,-1576,819,-1571,824,-1561,824,-1556,829,-1541,829,-1536,834,-1527,834,-1522,838,-1502,838,-1497,843,-1433,843,-1428,848,-1310,848,-1306,843,-1248,843,-1243,838,-1219,838,-1214,834,-1200,834,-1195,829,-1185,829,-1180,824,-1175,824,-1171,819,-1161,819,-1151,810,-1147,810,-1137,800,-1132,800,-1123,790,-1118,790,-1113,786,-1050,723,-1045,719,-1041,714,-1041,709,-1031,699,-1026,695],
'side135':[1329,829,1315,829,1310,824,1305,824,1300,819,1300,814,1295,810,1291,805,1291,795,1281,786,1281,781,1276,776,1276,771,1271,767,1271,762,1267,757,1267,752,1257,743,1257,738,1252,733,1252,728],
'side138':[823,805,828,805,833,810,1088,810],
'side139':[-154,810,799,810],
'side140':[-231,810,-829,810],
'side141':[1769,800,1774,795,1779,795,1789,786,1828,747,1833,743,1848,728,1848,723,1858,714,1858,709,1863,704],
'side142':[944,527,949,532,949,537,953,541,953,546,958,551,958,556,963,561,963,565,968,570,968,575,973,580,973,584,978,589,978,594,982,599,982,604,992,613,992,618,997,623,997,628,1002,632,1002,637,1006,642,1006,647,1016,656,1016,661,1021,666,1021,671,1026,675,1026,680,1035,690,1035,695,1040,699,1040,704,1050,714,1050,719,1055,723,1059,728,1059,733,1064,738,1064,743,1074,752,1074,757,1084,767,1084,771,1093,781,1093,786,1103,795],
'side144':[2145,786,2155,786,2160,781,2174,781,2179,776,2184,776,2189,771,2209,771,2214,767,2224,767,2229,762,2244,762,2249,757,2263,757,2268,752,2288,752],
'side152':[2278,709,2234,709,2229,714,2105,714,2100,719,2095,719],
'side159':[-1833,690,-2051,690],
'side161':[1878,685,1888,675,1888,671,1897,661,1897,656,1902,652,1902,647,1907,642,1907,637,1917,628,1917,618,1922,613,1922,608,1927,604,1927,599,1932,594,1932,589,1937,584,1937,575,1942,570,1942,565,1947,561,1947,556,1952,551,1952,537,1957,532,1957,527,1962,522,1962,508,1967,503,1967,493,1972,489,1972,479,1977,474,1977,465],
'side164':[-1828,675,-1833,671,-1843,661,-1848,661,-1853,656,-1858,656,-1863,652,-1878,652,-1883,647,-2100,647],
'side165':[2407,647,2402,652,2313,652,2308,656,2155,656,2150,661,2145,656,2140,656],
'side166':[2001,661,2090,661],
'side171':[2085,493,2085,517,2090,522,2090,565,2095,570,2095,604,2100,608,2100,628,2105,632,2105,647],
'side175':[-1823,479,-1823,484,-1818,489,-1818,503,-1813,508,-1813,517,-1808,522,-1808,527,-1804,532,-1804,541,-1799,546,-1799,551,-1794,556,-1794,561,-1789,565,-1789,575,-1784,580,-1784,584,-1779,589,-1779,594,-1774,599,-1774,604,-1764,613,-1764,618,-1759,623,-1759,628,-1754,632,-1754,637,-1749,642,-1749,647],
'side178':[-2115,632,-2110,628,-2110,532],
'side193':[2367,565,2239,565],
'side199':[2219,527,2224,522,2308,522],
'side205':[-1848,474,-1878,503,-1888,503,-1893,508,-1972,508,-1977,513,-2056,513,-2061,517,-2095,517],
'side212':[-785,513,920,513],
'side226':[2071,479,2046,479,2041,484,2036,484,2031,479,2006,479,1996,469,1991,465],
'side228':[905,479,828,479,823,484,819,484,814,479,751,479,746,484,737,484,732,479,713,479,708,484,693,484,689,479,616,479,611,484,607,484,602,479,592,479,587,484,583,479,559,479,554,484,549,479,506,479,501,484,496,479,424,479,419,484,414,479,400,479,395,484,390,484,385,479,-15,479,-19,484,-24,484,-29,479,-72,479,-77,484,-106,484,-111,479,-154,479,-159,484,-178,484,-183,479,-222,479,-227,484,-231,479,-241,479,-246,484,-251,479,-434,479,-439,484,-443,479,-612,479,-617,484,-622,484,-626,479,-655,479,-660,484,-689,484,-694,479,-703,479,-708,484,-713,479,-737,479,-742,484,-747,484,-752,479,-771,479],
'side232':[2085,465,2085,460,2090,455,2090,446,2095,441,2095,426,2100,422,2100,412,2105,407,2105,398,2110,393],
'side234':[891,455,-756,455],
'side238':[-1902,388,-1897,383,-1878,383,-1873,378,-1838,378,-1833,374,-1818,374,-1813,378,-1799,393,-1799,398,-1789,407,-1789,422,-1794,426,-1804,436,-1808,441,-1818,450],
'side239':[-1843,450,-1848,450,-1853,446,-1858,446,-1863,441,-1868,441,-1873,436,-1878,436,-1883,431,-1888,431,-1893,426,-1897,426,-1902,422,-1912,412,-1912,407],
'side246':[2194,431,2268,431,2273,426,2323,426],
'side247':[2090,378,2061,378,2056,374,2051,374,2046,378,2036,378,2026,388,2026,417,2016,426,2011,426,2001,436,1996,436],
'side249':[-747,431,886,431],
'side255':[-2026,422,-2016,422,-2011,417,-2001,417,-1996,412,-1991,412,-1986,407,-1972,407,-1967,402,-1957,402,-1952,398,-1937,398,-1932,393,-1927,393],
'side257':[-737,412,872,412],
'side261':[886,398,876,388,872,393,-728,393],
'side262':[-771,355,-944,355,-949,359,-949,364,-944,369,-944,374,-939,378,-935,383],
'side272':[717,369,-357,369,-361,364,-366,364],
'side1018':[611,1428,602,1428,597,1423,587,1423,568,1413,544,1389,544,1385,534,1375,534,1346,515,1341,506,1332,486,1332,453,1356,438,1361,438,1380,481,1461,481,1471,467,1485,457,1485,443,1471,438,1456,428,1447,400,1389,400,1380,390,1370,351,1289,-29,1289,-48,1298,-58,1308,-58,1351,-63,1356,-63,1485,-68,1490,-68,1576,-72,1581,-72,1691,-68,1696,-68,1710,-53,1725,-44,1725,-24,1734,400,1734,404,1729,433,1725,443,1720,443,1706,438,1701,438,1672,453,1662,462,1662,467,1667,481,1667,486,1662,510,1614,520,1605,525,1591,549,1557,559,1533,568,1523,583,1490,592,1480,597,1466,611,1447],
'side1019':[-342,1725,-342,1706,-371,1677,-381,1658,-381,1648,-390,1634,-390,1614,-400,1595,-400,1557,-390,1543,-390,1523,-414,1523,-424,1509,-424,1495,-419,1490,-419,1456,-414,1452,-414,1442,-410,1432,-390,1413,-390,1399,-386,1394,-381,1370,-371,1356,-366,1337,-357,1327,-357,1317,-347,1308,-347,1294,-357,1289,-891,1289,-896,1294,-911,1294,-920,1303,-920,1432,-915,1437,-915,1600,-911,1605,-911,1653,-915,1658,-915,1672,-911,1677,-911,1701,-891,1725,-882,1729,-867,1729,-862,1734,-376,1734,-371,1729],
'side1022':[-1190,1710,-1190,1653,-1195,1648,-1195,1610,-1200,1605,-1200,1562,-1204,1557,-1204,1519,-1209,1514,-1209,1500,-1238,1485,-1248,1485,-1257,1476,-1262,1476,-1277,1456,-1277,1447,-1272,1442,-1272,1428,-1277,1418,-1267,1399,-1267,1385,-1248,1346,-1243,1317,-1853,1317,-1868,1327,-1868,1385,-1863,1389,-1858,1428,-1853,1432,-1853,1456,-1848,1461,-1848,1485,-1843,1490,-1843,1509,-1838,1514,-1833,1567,-1828,1571,-1828,1591,-1823,1595,-1823,1614,-1818,1619,-1818,1643,-1813,1648,-1813,1667,-1804,1682,-1804,1696,-1789,1715,-1195,1715],
'front1':[415,1955,415,1950,410,1945,-250,1945,-255,1940,-274,1940,-279,1945,-284,1940,-424,1940],
'front2':[725,1878,720,1883,453,1883,449,1888,284,1888,279,1883,259,1883,255,1888,250,1883,211,1883,206,1888,-153,1888,-158,1883,-439,1883,-444,1878,-584,1878,-589,1873,-725,1873,-730,1868],
'front3':[376,1868,371,1868,366,1864,313,1864,308,1868,303,1864,211,1864],
'front4':[458,1868,463,1864,589,1864],
'front5':[-463,1859,-652,1859],
'front7':[-196,1859,2,1859],
'front11':[211,1854,371,1854],
'front12':[458,1849,507,1849,512,1854,516,1849,526,1849,531,1854,584,1854],
'front13':[-463,1844,-652,1844],
'front14':[-415,1840,-419,1835,-492,1835,-497,1830,-657,1830],
'front18':[-710,1825,-715,1820,-725,1820,-735,1811,-740,1811,-749,1801,-749,1797,-759,1787,-759,1782,-764,1777,-764,1773,-769,1768,-769,1734,-773,1729,-773,1706,-778,1701,-778,1667,-783,1662,-783,1648,-788,1643,-788,1605,-793,1600,-793,1581,-798,1576,-798,1533,-803,1528,-803,1509,-807,1504,-807,1476,-812,1471,-812,1437,-817,1432,-817,1413,-822,1408,-822,1370,-827,1365,-827,1341,-832,1337,-832,1294,-836,1289,-836,1260,-841,1255,-841,1241],
'front90':[1064,1337,1055,1337,1050,1332,1001,1332,997,1327,929,1327,924,1322,919,1322,914,1317,924,1308,938,1308,943,1303,953,1303,958,1298,977,1298],
'front91':[-982,1284,-967,1284,-963,1289,-953,1289,-948,1294,-933,1294,-929,1298,-919,1298,-914,1303,-914,1308,-919,1313,-948,1313,-953,1317,-1026,1317,-1030,1322,-1064,1322],
'front96':[449,1284,395,1284,390,1289,386,1284,172,1284,167,1289,-153,1289,-158,1284,-381,1284,-386,1279,-449,1279],
'front97':[531,1279,536,1284,710,1284,715,1279,740,1279],
'front98':[-735,1270,-715,1270,-710,1274,-565,1274,-560,1279,-536,1279,-531,1274],
'front99':[836,1241,832,1241,822,1250,817,1250,807,1260,803,1260,793,1270,788,1270,783,1274,778,1274,773,1279,764,1279,759,1274],
'front107':[478,1116,492,1116,502,1126,521,1126,526,1131,536,1131,541,1135,550,1135,555,1140,565,1140,570,1145,584,1145,589,1150,599,1150,604,1155,613,1155,618,1159,628,1159,633,1164,647,1164,652,1169,662,1169,667,1174,676,1174,681,1179,696,1179,701,1183,710,1183,715,1188,730,1188,735,1193,740,1193,744,1198,764,1198,769,1202,773,1202,778,1207,793,1207,798,1212,807,1212,812,1217,822,1217,827,1222,836,1222],
'front109':[-832,1207,-817,1207,-812,1202,-803,1202,-798,1198,-783,1198,-778,1193,-769,1193,-764,1188,-749,1188,-744,1183,-735,1183,-730,1179,-715,1179,-710,1174,-696,1174,-691,1169,-681,1169,-676,1164,-662,1164,-657,1159,-647,1159,-643,1155,-628,1155,-623,1150,-613,1150,-609,1145,-594,1145,-589,1140,-579,1140,-575,1135,-560,1135,-555,1131,-541,1131,-536,1126,-526,1126,-521,1121,-507,1121,-502,1116,-497,1116,-492,1111,-482,1111],
'front111':[-27,1188,-177,1188,-182,1183,-298,1183],
'front112':[36,1188,182,1188,187,1183,230,1183,235,1188,255,1188,259,1183,298,1183],
'front113':[-841,1179,-827,1179,-822,1174,-812,1174,-807,1169,-788,1169,-783,1164,-769,1164,-764,1159,-754,1159],
'front114':[-303,1155,-153,1155,-148,1159,-143,1155,-104,1155,-99,1159,-27,1159],
'front115':[36,1159,303,1159],
'front116':[337,1159,429,1159],
'front117':[-327,1155,-424,1155],
'front118':[817,1088,822,1092,832,1102,836,1107,846,1116,846,1121,856,1131,856,1135,866,1145,870,1150,870,1155],
'front119':[-866,1145,-866,1140,-856,1131,-856,1126,-841,1111,-841,1107,-832,1097,-812,1078],
'front120':[667,1140,652,1140,647,1135,633,1135,628,1131,613,1131,609,1126,594,1126,589,1121,579,1121,575,1116,560,1116,555,1111,546,1111,541,1107,526,1107,521,1102,507,1102,502,1097,492,1097,487,1092],
'front121':[-657,1131,-638,1131,-633,1126,-623,1126,-618,1121,-604,1121,-599,1116,-584,1116,-579,1111,-560,1111,-555,1107,-550,1107,-546,1102,-526,1102,-521,1097,-512,1097],
'front122':[449,1111,-279,1111,-284,1107,-449,1107],
'front123':[681,1111,701,1111,706,1107,764,1107],
'front125':[458,1092,371,1092,366,1088,-390,1088,-395,1083,-458,1083],
'front127':[-512,1083,-584,1083,-589,1078,-657,1078],
'front128':[638,1088,507,1088,502,1083],
'front129':[769,1083,749,1083,744,1088,686,1088],
'front130':[807,1064,807,1059,812,1054,812,1025,817,1020,817,867,822,862,822,853,817,848,817,767,812,762,812,747],
'front131':[-803,1054,-807,1049,-807,1016,-812,1011,-812,968,-817,963,-812,958,-812,786,-807,781,-807,738],
'front132':[434,1054,308,1054,303,1049,-434,1049],
'front133':[497,757,507,757,512,762,560,762,565,767,618,767,623,771,652,771,657,776,686,776,691,781,715,781,720,786,740,786,744,790,764,790,769,795,773,795,783,805,783,810,788,814,788,843,793,848,793,973,788,977,788,1020,783,1025,783,1040,778,1044,778,1049,773,1054,769,1054,764,1059,594,1059,589,1054,565,1054,560,1059,531,1059,526,1054,468,1054],
'front134':[-463,1049,-759,1049,-764,1044,-769,1044,-773,1040,-773,1035,-778,1030,-778,1016,-783,1011,-783,968,-788,963,-788,858,-783,853,-783,810,-778,805,-778,800,-769,790,-764,786,-754,786,-749,781,-725,781,-720,776,-710,776,-706,771,-667,771,-662,767,-643,767,-638,762,-579,762,-575,757,-541,757,-536,752,-487,752],
'front136':[-502,829,-502,834,-497,838,-497,858,-492,862,-492,891,-487,896,-487,910,-492,915,-492,925,-487,929,-487,987,-492,992,-492,1001,-497,1006,-497,1011,-502,1016,-507,1016,-512,1020,-516,1020,-521,1025,-526,1025,-531,1030,-609,1030,-613,1035],
'front139':[613,1040,570,1040,565,1035,531,1035,526,1030,521,1030,512,1020,502,1011,502,1006,497,1001,497,996,492,992,492,939,497,934,497,920,492,915,492,905,497,901,497,872,502,867,502,853,507,848,507,838,512,834,512,829],
'front140':[754,853,754,886,759,891,759,901,754,905,759,910,759,920,754,925,754,1001,749,1006,749,1020,735,1035,730,1035,725,1040,662,1040],
'front154':[643,958,691,958,701,949,701,934,706,929,706,920,701,915,701,905,696,901,657,901,652,896,589,896,579,905,579,910,575,915,575,939,579,944,579,949,589,958,613,958],
'front155':[-691,939,-696,934,-696,905,-691,901,-691,896,-686,891,-647,891,-643,886,-579,886,-575,891,-575,896,-570,901,-570,939,-579,949,-599,949],
'front158':[628,910,609,910,604,915,604,934,609,939,613,939,618,944,667,944,676,934,676,920,672,915,633,915],
'front159':[967,925,938,925,933,929,914,929,909,934,895,934,890,939],
'front160':[-623,934,-662,934,-667,929,-667,910,-662,905,-604,905,-599,910,-599,929,-604,934,-618,934],
'front161':[-885,925,-895,925,-900,920,-924,920,-929,915,-948,915,-953,910,-963,910],
'front162':[851,747,851,776,856,781,856,814,861,819,861,853,866,858,866,891,870,896,870,925],
'front163':[-841,738,-841,747,-846,752,-846,767,-851,771,-851,810,-856,814,-856,843,-861,848,-861,886,-866,891,-866,915],
'front164':[958,752,958,786,963,790,963,829,967,834,967,867,972,872,972,905],
'front165':[-963,886,-963,829,-958,824,-958,795,-953,790,-953,747,-948,743,-948,738],
'front170':[-521,805,-526,800,-628,800,-633,805,-676,805,-681,810,-710,810,-715,814,-725,814,-735,824],
'front171':[740,829,735,824,725,824,720,819,696,819,691,814,652,814,647,810,594,810,589,805,560,805,555,810,536,810],
'front173':[65,781,-61,781],
'front174':[463,757,386,757,381,752,-36,752],
'front175':[-458,752,-356,752,-352,747,-221,747,-216,752,-211,747,-167,747,-162,752,-138,752],
'front176':[-322,738,-327,738,-332,733,-371,733,-376,738,-381,733,-395,733,-400,728,-405,728],
'front183':[497,719,550,719,555,723,735,723,740,728,803,728],
'front185':[-793,719,-730,719,-725,714,-492,714],
'front186':[90,714,119,714,124,719,192,719],
'front187':[221,719,303,719],
'front189':[938,647,938,666,933,671,933,680,929,685,929,695,919,704,914,704,904,714,900,714,895,719,885,719],
'front190':[-929,632,-929,661,-924,666,-924,671,-919,675,-919,680,-900,699,-895,699,-890,704,-885,704,-880,709],
'front192':[-293,714,-206,714],
'front193':[-80,714,-177,714],
'front194':[65,714,-56,714],
'front196':[856,695,851,699,497,699],
'front197':[-482,690,-487,695,-516,695,-521,690,-541,690,-546,695,-550,695,-555,690,-841,690,-846,685],
'front199':[240,690,-225,690],
'front202':[-279,675,-284,675,-289,680,-293,675,-376,675],
'front203':[289,680,390,680],
'front204':[502,680,507,685,851,685],
'front205':[880,685,890,685,904,671,904,661,909,656,909,628,914,623,914,589],
'front207':[-870,675,-875,675,-880,671,-885,671,-890,666,-890,661,-895,656,-895,652,-900,647,-900,632,-904,628,-904,580,-909,575,-909,570,-904,565,-904,508,-900,503,-900,489,-895,484,-895,474,-890,469,-890,465,-885,460,-885,450,-880,446],
'front208':[-487,675,-841,675],
'front209':[390,656,386,656,381,661,279,661],
'front211':[497,661,861,661],
'front213':[-851,652,-550,652,-546,656,-492,656],
'front215':[-269,656,-376,656],
'front216':[482,652,482,637,487,632,487,513,482,508,405,508,400,513,400,647],
'front217':[-478,637,-478,513,-468,503,-395,503,-390,508,-390,642],
'front218':[856,632,866,623,866,618,870,613,870,580,875,575,875,479,866,469,866,465,856,455,851,455,841,446,832,446,827,441,589,441,584,446,579,446,575,450,570,450,555,465,550,465,526,489,516,498,512,503,512,508],
'front219':[-841,628,-856,613,-856,604,-861,599,-861,570,-866,565,-866,479,-861,474,-861,469,-856,465,-856,460,-846,450,-836,441,-832,441,-827,436,-822,436,-817,431,-579,431,-575,436,-570,436,-565,441,-560,441,-550,450,-546,455,-541,455,-531,465,-526,469,-507,489,-502,493],
'front220':[948,623,948,613,943,608,943,565,938,561,938,537],
'front223':[754,575,657,575],
'front224':[788,537,827,537,832,541,832,551,827,556,827,570,817,580,778,580],
'front225':[-773,527,-817,527,-822,532,-822,537,-817,541,-817,561,-807,570,-764,570],
'front226':[-744,570,-652,570],
'front228':[759,537,628,537,623,532,594,532],
'front229':[-744,527,-599,527,-594,522,-555,522,-550,527,-521,527],
'front230':[-293,484,-332,484,-337,489,-352,489,-361,498,-361,503,-366,508,-366,532],
'front231':[376,522,376,503,366,493,356,493,352,489,206,489,201,484,-124,484],
'front232':[-124,474,347,474,352,479,478,479,482,474,502,474,507,469,516,469,521,465,526,465,531,460],
'front233':[-521,455,-512,455,-507,460,-502,460,-497,465,-487,465,-482,469,-468,469,-463,474,-293,474],
'front236':[575,398,575,402,560,417,555,417,541,431,536,431,531,436,526,436,521,441,512,441,507,446,-51,446,-56,441,-80,441,-85,446,-95,446,-99,441,-482,441,-487,436,-502,436,-507,431,-516,431,-531,417,-536,417,-546,407,-550,402,-555,402,-560,398,-560,393,-565,388,-565,383],
'front237':[560,393,555,398,550,398,541,407,536,407,521,422,516,422,512,426,502,426,497,431,221,431,216,426,206,426,201,431,187,431,182,426,-478,426,-482,422,-492,422,-497,417,-507,417,-521,402,-526,402,-531,398,-546,383,-550,378],
'front238':[-395,378,-390,383,-390,398,-395,402,-429,402,-434,398,-434,378],
'front240':[-7,378,-17,388,-17,398,-7,407,22,407,32,398,32,393,17,378],
'front241':[129,383,124,388,124,398,129,402,133,407,162,407,172,398,172,388],
'front243':[405,383,405,402,410,407,444,407,449,402,449,388,444,383],
'front249':[560,355,521,355,516,359,482,359,478,364,444,364],
'front1012':[-735,1739,-735,1715,-740,1710,-740,1686,-744,1682,-744,1653,-749,1648,-749,1614,-754,1610,-754,1576,-759,1571,-759,1533,-764,1528,-764,1490,-769,1485,-769,1447,-773,1442,-773,1365,-769,1361,-769,1351,-754,1337,-744,1337,-740,1332,-628,1332,-623,1327,-541,1327,-536,1332,-531,1327,-507,1327,-502,1332,-279,1332,-279,1346,-298,1346,-303,1351,-322,1351,-327,1356,-492,1356,-497,1351,-701,1351,-706,1356,-701,1361,-701,1375,-735,1394,-749,1413,-749,1423,-754,1428,-754,1447,-749,1452,-749,1495,-744,1500,-740,1576,-735,1581,-735,1610,-730,1614,-730,1648,-725,1653,-720,1706,-715,1710,-715,1725,-706,1739,-706,1749,-696,1753,-696,1758,-686,1768,-667,1777,-657,1777,-652,1782,-618,1782,-613,1787,-458,1787,-453,1792,-114,1792,-104,1782,-99,1706,-95,1696,-75,1682,85,1682,109,1706,109,1782,129,1797,555,1797,560,1792,647,1792,652,1787,672,1787,691,1777,710,1758,720,1739,720,1729,725,1725,725,1706,730,1701,730,1682,735,1677,735,1648,740,1643,740,1614,744,1610,744,1576,749,1571,749,1552,754,1547,759,1466,764,1461,764,1432,759,1428,759,1418,735,1394,725,1389,715,1389,710,1385,672,1385,672,1370,725,1370,735,1361,730,1356,662,1356,657,1361,662,1365,662,1380,395,1380,395,1365,473,1361,478,1356,507,1356,512,1351,555,1351,565,1346,570,1337,720,1337,725,1341,759,1341,783,1365,783,1452,778,1456,778,1500,773,1504,769,1581,764,1586,764,1605,759,1610,759,1643,754,1648,754,1672,749,1677,749,1710,744,1715,744,1739,740,1744,735,1777,715,1801,701,1801,696,1806,604,1806,599,1811,-167,1811,-172,1806,-468,1806,-473,1801,-652,1801,-657,1797,-696,1797,-701,1792,-710,1792,-720,1782,-720,1773,-730,1758,-730,1744],
'front1057':[919,1322,1001,1322,1001,1337,972,1337,967,1341,977,1351,997,1361,1006,1361,1011,1365,1021,1365,1040,1375,1055,1375,1064,1385,1064,1404,1045,1408,1040,1413,1001,1418,997,1423,963,1423,958,1428,933,1428,929,1432,914,1432,914,1394,919,1389],
'front1073':[1089,1327,1040,1327,1035,1322,972,1322,967,1317,929,1317,929,1303,943,1303,963,1294,992,1289,1001,1284,1011,1274,1011,1270,1030,1270,1035,1274,1064,1274,1074,1279,1089,1298],
'front1108':[473,1083,473,1078,463,1068,463,1049,507,1049,512,1054,516,1049,531,1049,536,1054,769,1054,778,1049,793,1030,793,1001,798,996,798,939,803,934,803,867,798,862,798,819,793,814,793,805,778,790,759,786,754,781,735,781,730,776,710,776,706,771,681,771,676,767,618,762,613,757,560,757,555,752,492,752,492,719,497,714,550,714,555,719,740,719,744,723,812,723,817,728,817,786,822,790,822,1016,817,1020,817,1049,812,1054,812,1064,798,1073,730,1073,725,1078,560,1078,555,1083,512,1083,507,1088,487,1088,482,1083],
'rear1':[-524,1916,-418,1916,-413,1912,-374,1912,-369,1916,-364,1916,-360,1912,-297,1912],
'rear4':[495,1907,442,1907,437,1912,432,1907,418,1907,413,1912,408,1907,384,1907,379,1912,249,1912],
'rear8':[253,1897,495,1897],
'rear9':[-297,1902,-519,1902],
'rear10':[-519,1888,46,1888],
'rear12':[770,1835,756,1835,746,1844,731,1859,727,1864,722,1864,717,1868,707,1868,702,1873,698,1873,693,1878,673,1878,669,1883,558,1883],
'rear13':[176,1883,538,1883],
'rear14':[572,1274,572,1365,567,1370,567,1500,562,1504,562,1614,558,1619,558,1773,553,1777,553,1835,548,1840,548,1849,553,1854,553,1868],
'rear15':[-533,1873,-533,1797,-538,1792,-538,1686,-543,1682,-543,1624,-548,1619,-548,1509,-553,1504,-553,1413,-558,1408,-558,1317,-562,1313,-562,1198],
'rear19':[-234,1279,-456,1279,-461,1284,-471,1284,-480,1294,-490,1303,-490,1313,-495,1317,-495,1533,-490,1538,-490,1667,-485,1672,-485,1739,-480,1744,-480,1763,-476,1768,-456,1787,-364,1787,-360,1792,-263,1792],
'rear47':[-147,1107,-147,1092,-142,1088,-142,1073,-138,1068,-138,1064,-133,1059,-133,1049,-128,1044,-128,1040,-123,1035,-123,1030,-118,1025,-118,1020,-113,1016,-113,1011,-104,1001,-104,996,-99,992,-89,982,-89,977,-84,973,-80,968,-65,953,-60,949,-56,944,-41,929,-36,925,-31,925,-27,920,-17,910,-12,910,-2,901,7,901,12,896,17,896,27,886,36,886,41,881,46,881,51,877,60,877,65,872,84,872,89,867,104,867,109,862,210,862,215,867,234,867,239,872,253,872,258,877,263,877,268,881,273,881,278,886,287,886,292,891,297,891,302,896,307,896,311,901,316,901,321,905,326,905,336,915,340,915,350,925,355,929,369,944,374,944,389,958,393,963,393,968,408,982,408,987,418,996,422,1001,422,1006,432,1016,437,1020,437,1025,442,1030,442,1035,447,1040,447,1049,451,1054,451,1059,456,1064,456,1073,461,1078,461,1088,466,1092,466,1111,471,1116,471,1131,476,1135,476,1217,471,1222,471,1231,466,1236,466,1260,461,1265,461,1274,456,1279,456,1289,451,1294,451,1298,447,1303,447,1313,437,1322,437,1327,432,1332,432,1337,422,1346,422,1351,418,1356,418,1361,413,1365,403,1375,403,1380,393,1389,389,1394,379,1404,374,1408,364,1418,360,1423,355,1423,340,1437,336,1437,326,1447,321,1447,311,1456,307,1456,302,1461,297,1461,292,1466,287,1466,282,1471,273,1471,268,1476,263,1476,258,1480,244,1480,239,1485,229,1485,224,1490,196,1490,191,1495,118,1495,113,1490,94,1490,89,1485,75,1485,70,1480,56,1480,51,1476,46,1476,41,1471,31,1471,22,1461,12,1461,2,1452,-2,1452,-12,1442,-17,1442,-27,1432,-31,1432,-36,1428,-75,1389,-80,1385,-84,1380,-94,1370,-94,1365,-104,1356,-104,1351,-109,1346,-109,1341,-118,1332,-118,1327,-123,1322,-123,1317,-128,1313,-128,1308,-133,1303,-133,1294,-138,1289,-138,1284,-142,1279,-142,1265,-147,1260,-147,1255],
'rear53':[809,1413,809,1408,813,1404,813,1375,818,1370,818,1341,823,1337,823,1317,833,1308,833,1303,838,1298,838,1270,842,1265,847,1265],
'rear62':[582,1260,611,1260,620,1250,625,1246,625,1207,616,1198,577,1198],
'rear64':[152,1241,-133,1241],
'rear67':[-244,1179,-543,1179,-548,1183],
'rear68':[-582,1183,-857,1183],
'rear69':[582,1174,862,1174],
'rear70':[-567,704,-567,958,-562,963,-562,973,-567,977,-567,987,-562,992,-567,996,-567,1006,-562,1011,-562,1169],
'rear71':[572,1159,572,929],
'rear74':[133,1116,7,1116,2,1121,-12,1121,-17,1116,-46,1116,-51,1121,-133,1121],
'rear75':[-311,1020,-311,1068,-321,1078,-529,1078,-538,1068,-538,1020,-543,1016,-543,996,-538,992,-538,977,-543,973,-543,968,-538,963,-538,953,-533,949,-529,949,-524,944,-505,944,-500,949,-495,944,-326,944,-321,949,-316,949,-311,953,-311,1016],
'rear76':[-447,1044,-437,1054,-432,1054,-427,1059,-393,1059,-389,1054,-384,1054,-379,1049,-374,1049,-369,1044],
'rear77':[-350,1025,-326,1025,-321,1020,-321,1001,-326,996,-350,996],
'rear79':[-485,1030,-519,1030,-524,1025,-524,1001,-519,996,-485,996],
'rear81':[-369,982,-379,973,-384,973,-389,968,-432,968,-437,973,-442,973,-447,977,-451,982],
'rear82':[-871,714,-871,767,-876,771,-876,858,-881,862,-881,925,-886,929,-886,934,-891,939],
'rear83':[891,925,891,891,886,886,886,819,881,814,881,743,876,738,876,699],
'rear84':[625,867,625,901,620,905,611,915,582,915],
'rear86':[572,699,572,834],
'rear89':[-669,829,-587,829],
'rear90':[51,786,51,781,41,771,36,767,27,757,22,757,17,752,-17,752,-22,757,-27,757,-31,762,-46,776,-46,819],
'rear97':[-799,771,-799,786,-794,790,-616,790,-606,781,-606,767,-611,762,-794,762,-799,767],
'rear98':[635,757,649,757,654,752,794,752,804,762,804,771,794,781,620,781,616,776,616,762,620,757,630,757],
'rear99':[-886,695,-896,695,-900,699,-944,699,-949,704,-949,709,-953,714,-953,723,-958,728,-958,738],
'rear100':[958,719,958,709,953,704,953,695,944,685,891,685],
'rear101':[495,690,350,690],
'rear102':[287,690,94,690,89,695,-287,695],
'rear103':[-350,695,-495,695],
'rear104':[-828,690,-582,690],
'rear105':[823,680,659,680,654,685,587,685],
'rear108':[949,661,949,618,944,613,944,594,939,589,939,580],
'rear109':[229,656,-12,656,-17,661,-224,661],
'rear110':[-485,656,-847,656,-852,661,-862,661],
'rear111':[-871,537,-876,541,-876,551,-881,556,-881,575,-886,580,-886,608,-891,613,-891,656,-886,661],
'rear112':[862,652,852,652,847,647,756,647,751,652,746,652,741,647,727,647,722,652,717,647,698,647,693,652,485,652],
'rear113':[398,652,398,508,403,503,456,503],
'rear115':[268,608,268,546,263,541,263,537,253,527,-94,527,-99,532,-104,527,-113,527,-118,532,-123,527,-147,527,-152,532,-258,532,-268,541,-268,647,-263,652],
'rear118':[876,527,876,532,881,537,881,551,886,556,886,570,891,575,891,613,896,618,896,642,891,647],
'rear119':[-244,647,-249,642,-249,551,-244,546,-41,546,-36,541,-17,541,-12,546,-7,546,-2,541,244,541,253,551,253,608],
'rear121':[-471,642,-471,546],
'rear122':[-698,618,-582,618,-572,628,-572,632,-582,642,-780,642,-785,637,-785,623,-780,618,-702,618],
'rear123':[673,632,780,632,785,628,789,623,789,618,780,608,582,608,577,613,577,628,582,632,669,632],
'rear124':[471,637,471,541],
'rear130':[485,527,702,527,707,522,717,522,722,527,741,527,746,522,842,522,847,517,857,517],
'rear133':[-857,527,-852,532,-485,532],
'rear136':[-485,508,-645,508,-649,503,-659,503,-664,498,-669,498,-673,493,-678,489,-693,474,-693,469,-698,465],
'rear137':[-862,513,-862,508,-847,493,-847,489,-828,469,-823,469,-818,465,-813,465,-809,460,-804,460,-799,455,-780,455,-775,450,-727,450],
'rear139':[698,455,688,465,688,469,673,484,669,489,664,489,654,498,606,498,601,503,485,503],
'rear141':[-273,503,75,503,80,498,278,498],
'rear142':[89,441,89,446,84,450,80,455,70,465,65,469,56,479,51,479,46,484,-51,484,-65,469,-70,465,-75,465,-89,450,-89,441],
'rear143':[307,450,654,450,659,446,673,446,678,441,688,441],
'rear144':[-307,450,-311,450,-316,455,-669,455,-673,450,-678,450,-683,446,-693,446],
'rear147':[-413,422,-418,426,-422,431,-432,441,-567,441,-582,426,-587,422,-591,417,-606,402,-606,398,-611,393],
'rear148':[297,426,302,422,360,422,369,431,374,431,379,436,403,436,408,431,432,431,437,436,456,436,461,431,548,431,553,426,558,426,582,402,587,398,591,393,601,383,601,378],
'rear159':[-355,393,-350,393,-345,388,46,388,51,383,56,383,60,388,84,388,89,383,442,383],
'rear161':[191,364,196,359,297,359],
'rear162':[-171,364,-307,364],
'rear166':[596,316,572,316,567,321,553,321,548,326,524,326,519,331,480,331,476,335,451,335,442,345,374,345,369,340,282,340,278,335,157,335,152,331,128,331,123,335],
'rear1008':[490,1753,490,1720,495,1715,495,1591,500,1586,500,1375,485,1375,461,1408,461,1413,447,1428,447,1466,451,1471,451,1519,447,1523,447,1715,442,1725,418,1744,220,1744,215,1749,-413,1749,-418,1744,-427,1744,-442,1720,-442,1562,-447,1557,-447,1346,-442,1337,-422,1317,-364,1317,-360,1313,-215,1313,-215,1294,-224,1274,-461,1274,-466,1279,-476,1279,-495,1298,-495,1308,-500,1313,-500,1519,-495,1523,-495,1662,-490,1667,-490,1729,-485,1734,-485,1758,-480,1768,-466,1777,-447,1777,-442,1782,-220,1782,-215,1787,-46,1787,-41,1782,94,1782,99,1787,268,1787,273,1782,408,1782,413,1777,466,1777,476,1773],
'top1':[587,-1069,592,-1069,597,-1064,607,-1064,611,-1060,621,-1060,636,-1045,640,-1040,645,-1040,655,-1030,660,-1026,664,-1021,684,-1001,684,-997,693,-987,693,-982,698,-977,698,-972,708,-963,708,-958,713,-953,713,-943,717,-938,717,-929],
'top7':[785,-929,819,-929,823,-933,828,-929,838,-929,843,-933,848,-929,857,-929,862,-933,886,-933,891,-929,900,-929,905,-933,910,-933],
'top12':[785,-914,900,-914,905,-919,910,-919],
'top14':[751,-914,674,-914,669,-909,655,-909],
'top16':[139,-909,332,-909],
'top17':[-241,-909,-130,-909],
'top27':[-280,-900,-492,-900],
'top28':[-597,-904,-516,-904],
'top41':[-150,-885,-68,-885,-63,-880,419,-880,424,-875,607,-875],
'top43':[-862,-885,-1036,-885],
'top44':[-1306,-885,-1286,-885,-1281,-880,-1277,-885,-1070,-885],
'top45':[-1334,-880,-1457,-880,-1462,-875,-1635,-875,-1640,-870,-1650,-870,-1655,-875,-1670,-875],
'top47':[1680,-870,1719,-870,1724,-866,1774,-866],
'top53':[-1719,-870,-1759,-870,-1764,-866,-1848,-866,-1853,-861,-1897,-861,-1902,-856,-1932,-856,-1937,-851,-1962,-851,-1967,-846,-1977,-846],
'top54':[-1957,-870,-1967,-870,-1972,-866,-1996,-866,-2001,-861,-2026,-861,-2031,-856,-2051,-856,-2056,-851,-2066,-851,-2071,-846,-2076,-846,-2080,-841,-2080,-836,-2090,-827,-2090,-817,-2095,-812,-2095,-807,-2100,-803,-2100,-793,-2105,-788,-2105,-773,-2110,-769,-2110,-749,-2115,-744,-2115,-725],
'top55':[419,-861,621,-861],
'top59':[-1922,-822,-1922,-832,-1917,-836,-1902,-836,-1897,-841,-1858,-841,-1853,-846,-1744,-846,-1739,-851,-1586,-851,-1581,-856,-1408,-856,-1403,-861,-1161,-861,-1156,-856,-1151,-856,-1147,-851,-1142,-851,-1127,-836,-1127,-832,-1123,-827,-1123,-822,-1108,-807,-1108,-803],
'top62':[-328,-856,-694,-856],
'top64':[-906,-856,-795,-856],
'top66':[867,-841,862,-841,857,-836,838,-836,833,-832,819,-832,814,-827,799,-827,795,-822,780,-822,775,-817,756,-817,751,-812,746,-812,742,-807,717,-807,713,-803,703,-803,698,-798,684,-798,679,-793,669,-793,664,-788,650,-788,645,-783,626,-783,621,-778,611,-778,607,-773,592,-773,587,-769,578,-769,573,-764],
'top68':[-1209,-841,-1171,-841,-1166,-836,-1161,-836,-1156,-832,-1151,-832,-1147,-827,-1132,-812,-1132,-807,-1127,-803],
'top69':[-1853,-827,-1695,-827,-1690,-832,-1596,-832,-1591,-836,-1363,-836,-1359,-841,-1233,-841,-1228,-836],
'top70':[2150,-832,2160,-822,2160,-817,2165,-812,2165,-807,2169,-803,2169,-798,2179,-788,2179,-783,2184,-778,2184,-773,2189,-769,2189,-764,2199,-754,2199,-749,2204,-744,2204,-740,2209,-735,2209,-730,2214,-725,2214,-720,2224,-710,2224,-706,2229,-701,2229,-696,2239,-686,2239,-676,2249,-667,2249,-662,2254,-657,2254,-652,2258,-647,2263,-643,2263,-633,2273,-623,2273,-613,2283,-604,2283,-599,2288,-594,2288,-589,2293,-584,2293,-579,2298,-575,2298,-570,2308,-560,2308,-550,2318,-541,2318,-536,2323,-531,2323,-521,2333,-512,2333,-502,2338,-497,2338,-492],
'top75':[-2100,-725,-2100,-735,-2095,-740,-2095,-749,-2090,-754,-2090,-764,-2085,-769,-2085,-773,-2080,-778,-2080,-783,-2076,-788,-2041,-822,-2036,-822,-2031,-827,-2026,-827,-2021,-832,-2016,-832,-2011,-836,-2006,-836],
'top93':[2021,-783,1937,-783],
'top98':[891,-356,891,-565,886,-570,886,-720,881,-725,881,-773],
'top101':[-1982,-565,-1982,-613,-1977,-618,-1977,-672,-1972,-676,-1972,-691,-1967,-696,-1967,-701,-1962,-706,-1962,-710,-1957,-715,-1957,-720,-1937,-740,-1932,-744,-1927,-744,-1922,-749,-1917,-749,-1912,-754,-1907,-754,-1902,-759,-1893,-759,-1888,-764,-1873,-764,-1868,-769,-1828,-769,-1823,-773,-1769,-773],
'top103':[925,-555,925,-764],
'top111':[823,-565,823,-643,819,-647,819,-691,814,-696,814,-720,809,-725,809,-730,804,-735,804,-740,799,-744,790,-754],
'top114':[-1769,-749,-1789,-749,-1794,-744,-1828,-744,-1833,-740,-1863,-740,-1868,-735,-1883,-735,-1888,-730,-1893,-730,-1897,-725,-1902,-725,-1907,-720,-1912,-720,-1922,-710,-1927,-706,-1942,-691,-1942,-681,-1947,-676,-1947,-647,-1952,-643,-1952,-570,-1957,-565],
'top115':[2080,-740,2080,-735,2085,-730,2085,-720,2090,-715,2090,-710,2095,-706,2095,-696,2100,-691,2100,-681,2105,-676,2105,-672,2110,-667,2110,-652,2120,-643,2120,-628,2125,-623,2125,-618,2130,-613,2130,-609,2135,-604,2135,-594,2140,-589,2140,-579,2145,-575,2145,-570,2150,-565,2150,-555,2155,-550,2155,-541,2160,-536,2160,-531,2165,-526,2165,-521,2169,-516],
'top127':[-1349,691,-1359,691,-1363,686,-1566,686,-1571,681,-1601,681,-1606,686,-1616,686,-1621,681,-1744,681,-1749,676,-1784,676,-1789,672,-1823,672,-1828,667,-1848,667,-1853,662,-1863,662,-1868,657,-1873,657,-1883,647,-1888,643,-1897,633,-1897,628,-1902,623,-1902,609,-1907,604,-1907,555,-1912,550,-1912,502,-1917,497,-1917,487,-1912,482,-1912,458,-1917,453,-1917,269,-1922,264,-1922,-250,-1917,-255,-1917,-458,-1912,-463,-1912,-550,-1907,-555,-1907,-604,-1902,-609,-1902,-623,-1897,-628,-1897,-633,-1893,-638,-1893,-643,-1883,-652,-1878,-652,-1868,-662,-1863,-662,-1858,-667,-1843,-667,-1838,-672,-1823,-672,-1818,-676,-1789,-676,-1784,-681,-1700,-681,-1695,-686,-1522,-686,-1517,-691,-1349,-691],
'top150':[862,-512,857,-516,857,-521,852,-526,852,-604],
'top151':[838,-604,838,-575,843,-570,843,-521],
'top164':[722,-550,809,-550],
'top169':[944,-546,958,-546,963,-541,987,-541,992,-536,1011,-536,1016,-531,1050,-531,1055,-526,1079,-526,1084,-521,1093,-521],
'top174':[823,-536,823,-492,828,-487,828,-395,833,-390,833,-264],
'top175':[708,-264,708,-536],
'top176':[660,-264,660,-536],
'top177':[-1957,531,-1957,434,-1962,429,-1962,-429,-1957,-434,-1957,-536],
'top195':[2169,492,2174,492,2179,487,2184,487,2194,478,2219,453,2219,444,2224,439,2224,434,2229,429,2229,386,2234,381,2234,318,2239,313,2239,298,2234,293,2234,284,2239,279,2239,-284,2234,-289,2234,-298,2239,-303,2239,-327,2234,-332,2234,-386,2229,-390,2229,-429,2224,-434,2224,-449,2219,-453,2209,-463,2209,-468,2189,-487,2184,-487,2179,-492,2174,-492],
'top203':[-2189,-497,-2194,-492,-2194,-473,-2199,-468,-2199,-419,-2194,-415,-2194,-356,-2189,-352],
'top213':[-2174,-487,-2174,-361],
'top232':[-2095,-424,-2095,-390,-2100,-386,-2100,-182],
'top236':[2397,-386,2402,-381,2402,-143,2407,-138,2407,138,2402,143,2402,376,2397,381],
'top237':[2347,386,2347,356,2352,352,2352,177,2357,172,2357,-177,2352,-182,2352,-352,2347,-356,2347,-386],
'top239':[2313,-65,2313,-80,2308,-85,2308,-264,2303,-269,2303,-352,2298,-356,2298,-366],
'top254':[1122,-129,1122,-264,1117,-269,1117,-274,1108,-284,1098,-293,1074,-293,1069,-298,1035,-298,1031,-303,982,-303,978,-298,968,-289,968,289,978,298,1035,298,1040,293,1074,293,1079,289,1103,289,1122,269,1122,-124],
'top257':[2179,-289,2179,-162,2184,-158,2179,-153,2179,-104,2184,-99,2184,95,2179,99,2179,167,2184,172,2179,177,2179,289],
'top258':[2125,-293,2125,-289,2130,-284,2130,-221,2135,-216,2135,-90,2140,-85,2140,-36],
'top263':[982,264,982,-269],
'top264':[867,-148,867,-269],
'top269':[1093,-250,1064,-250,1059,-255,1021,-255,1016,-259,992,-259],
'top270':[722,-250,819,-250],
'top277':[785,754,790,749,795,749,799,744,799,740,809,730,809,725,814,720,814,691,819,686,819,647,823,643,823,526,828,521,823,516,823,487,828,482,828,386,833,381,833,-235],
'top281':[-2130,-225,-2130,-41,-2135,-36,-2135,-27],
'top286':[1088,-192,1069,-192,1064,-196,1011,-196,1006,-201,992,-201],
'top288':[-2194,-206,-2194,536,-2189,541,-2184,541,-2169,526,-2160,516,-2160,507,-2155,502,-2155,-192,-2165,-201],
'top289':[-2397,512,-2397,-206],
'top292':[1093,-177,1084,-177,1079,-182,1016,-182,1011,-187,992,-187],
'top307':[-2090,-158,-2090,-148,-2085,-143,-2085,-80,-2080,-75,-2080,-12],
'top315':[708,-124,698,-114,698,-109,693,-104,693,381,698,386,698,400,693,405,693,429,698,434,698,439,693,444,693,458,698,463,698,468,693,473,693,482,698,487,698,492,693,497,693,526,698,531,698,550,708,560],
'top318':[722,-119,722,-114,727,-109,727,463,732,468,732,541,727,546,727,560],
'top328':[891,322,891,313,896,308,896,269,891,264,891,255,896,250,896,129,900,124,900,-95],
'top336':[1093,-80,1031,-80,1026,-85,992,-85],
'top343':[992,-70,1045,-70,1050,-65,1093,-65],
'top345':[1093,-51,1084,-51,1079,-56,992,-56],
'top347':[1093,-36,992,-36],
'top349':[1093,-22,992,-22],
'top351':[1093,-7,1088,-12,992,-12],
'top355':[1093,2,1002,2,997,7,992,7],
'top357':[1108,7,1108,255],
'top361':[1093,22,992,22],
'top362':[-2085,138,-2085,80,-2080,75,-2080,17],
'top363':[2140,32,2140,85,2135,90,2135,211,2130,216,2130,284,2125,289],
'top364':[1093,36,992,36],
'top366':[1093,46,1069,46,1064,51,992,51],
'top370':[-2135,51,-2135,104,-2130,109,-2130,138,-2125,143,-2125,153],
'top371':[1093,61,1040,61,1035,65,992,65],
'top373':[1093,80,992,80],
'top374':[862,80,862,162,867,167,867,211,862,216,862,284],
'top375':[848,80,848,284],
'top383':[655,109,655,492,650,497,650,521,655,526,650,531,650,560],
'top394':[997,153,1026,153,1031,148,1093,148],
'top399':[992,167,1021,167,1026,162,1088,162,1093,158],
'top404':[992,182,1016,182,1021,177,1079,177,1084,172,1093,172],
'top418':[992,225,1026,225,1031,221,1074,221,1079,216,1093,216],
'top441':[-2130,492,-2130,269],
'top453':[939,769,958,769,963,764,982,764,987,759,1006,759,1011,754,1031,754,1035,749,1059,749,1064,744,1074,744,1079,740,1103,740,1108,735,1122,735,1127,730,1146,730,1151,725,1165,725,1170,720,1194,720,1199,715,1214,715,1218,710,1238,710,1242,706,1257,706,1262,701,1281,701,1286,696,1305,696,1310,691,1324,691,1329,686,1339,686,1344,681,1363,681,1368,676,1382,676,1387,672,1401,672,1406,667,1421,667,1426,662,1440,662,1445,657,1459,657,1464,652,1478,652,1483,647,1498,647,1503,643,1512,643,1517,638,1536,638,1541,633,1556,633,1561,628,1571,628,1576,623,1591,623,1596,618,1606,618,1611,613,1625,613,1630,609,1640,609,1645,604,1655,604,1660,599,1675,599,1680,594,1690,594,1695,589,1710,589,1715,584,1729,584,1734,579,1744,579,1749,575,1759,575,1764,570,1779,570,1784,565,1789,565,1794,560,1808,560,1813,555,1823,555,1828,550,1838,550,1843,546,1853,546,1858,541,1868,541,1873,536,1883,536,1888,531,1902,531,1907,526,1917,526,1922,521,1927,521,1932,516,1942,516,1947,512,1962,512,1967,507,1972,507,1977,502,1986,502,1991,497,1996,497,2001,492,2011,492,2016,487,2026,487,2031,482,2041,482,2046,478,2056,478,2061,473,2066,473,2071,468,2076,468,2080,463,2090,463,2095,458,2100,458,2105,453,2115,453,2120,449,2125,449,2130,444,2140,444,2165,419,2165,410,2169,405,2169,366,2174,361,2174,322,2179,318,2179,308],
'top454':[1233,487,1252,487,1257,482,1276,482,1281,478,1305,478,1310,473,1334,473,1339,468,1358,468,1363,463,1387,463,1392,458,1416,458,1421,453,1445,453,1450,449,1459,449,1464,444,1498,444,1503,439,1512,439,1517,434,1546,434,1551,429,1566,429,1571,424,1591,424,1596,419,1621,419,1625,415,1645,415,1650,410,1675,410,1680,405,1700,405,1705,400,1724,400,1729,395,1749,395,1754,390,1769,390,1774,386,1804,386,1808,381,1813,381,1818,376,1843,376,1848,371,1863,371,1868,366,1888,366,1893,361,1907,361,1912,356,1932,356,1937,352,1952,352,1957,347,1972,347,1977,342,1991,342,1996,337,2006,337,2011,332,2026,332,2031,327,2046,327,2051,322,2061,322,2066,318,2085,318,2090,313,2095,313,2100,308],
'top463':[2105,327,2095,327,2090,332,2080,332,2076,337,2066,337,2061,342,2051,342,2046,347,2036,347,2031,352,2016,352,2011,356,2001,356,1996,361,1982,361,1977,366,1962,366,1957,371,1952,371,1947,376,1927,376,1922,381,1912,381,1907,386,1883,386,1878,390,1868,390,1863,395,1843,395,1838,400,1823,400,1818,405,1799,405,1794,410,1774,410,1769,415,1754,415,1749,419,1724,419,1719,424,1700,424,1695,429,1670,429,1665,434,1645,434,1640,439,1625,439,1621,444,1586,444,1581,449,1566,449,1561,453,1536,453,1532,458,1507,458,1503,463,1478,463,1474,468,1445,468,1440,473,1416,473,1411,478,1382,478,1377,482,1348,482,1344,487,1320,487,1315,492,1286,492,1281,497,1267,497,1262,502,1238,502],
'top486':[2362,395,2397,395,2407,405,2407,410,2402,415,2402,458,2397,463,2397,468],
'top488':[862,415,862,478,857,482,857,604,852,609,852,686,848,691,848,740,843,744,843,754,838,759,838,764,823,778,761,778,756,773,732,773,727,769,708,769,703,764,689,764,684,759,664,759,660,754,650,754,645,749,626,749,621,744,616,744,611,740,597,740,592,735,583,735,578,730,573,730,568,725],
'top503':[2387,492,2387,502,2377,512,2377,516,2372,521,2372,526,2367,531,2367,536,2357,546,2357,550,2352,555,2352,560,2347,565,2347,570,2343,575,2338,579,2338,584,2328,594,2328,599,2323,604,2323,609,2313,618,2313,623,2303,633,2303,638,2293,647,2293,652,2288,657],
'top504':[2150,832,2155,827,2155,822,2165,812,2165,807,2169,803,2169,798,2174,793,2174,788,2184,778,2184,773,2189,769,2189,764,2194,759,2194,754,2204,744,2204,740,2209,735,2209,730,2214,725,2214,720,2219,715,2219,710,2229,701,2229,696,2234,691,2234,686,2239,681,2239,676,2249,667,2249,662,2254,657,2254,652,2258,647,2258,643,2263,638,2263,633,2268,628,2268,623,2278,613,2278,609,2283,604,2283,599,2288,594,2288,589,2293,584,2293,579,2298,575,2298,570,2303,565,2303,560,2308,555,2308,550,2313,546,2313,541,2318,536,2318,531,2323,526,2323,521,2328,516,2328,512,2333,507,2333,502,2338,497,2338,492],
'top507':[1098,817,1103,817,1108,812,1132,812,1137,807,1141,807,1146,803,1165,803,1170,798,1185,798,1189,793,1209,793,1214,788,1228,788,1233,783,1247,783,1252,778,1267,778,1271,773,1286,773,1291,769,1305,769,1310,764,1324,764,1329,759,1344,759,1348,754,1363,754,1368,749,1377,749,1382,744,1397,744,1401,740,1416,740,1421,735,1430,735,1435,730,1454,730,1459,725,1469,725,1474,720,1483,720,1488,715,1503,715,1507,710,1522,710,1527,706,1541,706,1546,701,1556,701,1561,696,1576,696,1581,691,1591,691,1596,686,1611,686,1616,681,1625,681,1630,676,1645,676,1650,672,1660,672,1665,667,1675,667,1680,662,1695,662,1700,657,1710,657,1715,652,1724,652,1729,647,1739,647,1744,643,1759,643,1764,638,1774,638,1779,633,1789,633,1794,628,1804,628,1808,623,1818,623,1823,618,1833,618,1838,613,1848,613,1853,609,1863,609,1868,604,1878,604,1883,599,1893,599,1897,594,1907,594,1912,589,1922,589,1927,584,1937,584,1942,579,1947,579,1952,575,1962,575,1967,570,1977,570,1982,565,1991,565,1996,560,2001,560,2006,555,2016,555,2021,550,2031,550,2036,546,2046,546,2051,541,2056,541,2061,536,2071,536,2076,531,2080,531,2085,526,2095,526,2100,521,2105,521,2110,516,2120,516,2125,512,2135,512,2140,507,2145,507],
'top512':[2165,516,2165,526,2160,531,2160,536,2155,541,2155,550,2150,555,2150,560,2145,565,2145,575,2140,579,2140,589,2135,594,2135,599,2130,604,2130,613,2125,618,2125,623,2120,628,2120,638,2115,643,2115,652,2110,657,2110,667,2105,672,2105,676,2100,681,2100,691,2095,696,2095,701,2090,706,2090,715,2085,720,2085,730,2080,735,2080,740],
'top513':[1098,516,1093,521,1069,521,1064,526,1035,526,1031,531,1006,531,1002,536,968,536,963,541,939,541],
'top532':[-1957,560,-1957,565,-1952,570,-1952,643,-1947,647,-1947,676,-1942,681,-1942,686,-1937,691,-1937,696,-1927,706,-1917,715,-1912,715,-1907,720,-1902,720,-1897,725,-1888,725,-1883,730,-1868,730,-1863,735,-1848,735,-1843,740,-1769,740],
'top533':[-1982,560,-1982,613,-1977,618,-1977,667,-1972,672,-1972,691,-1967,696,-1967,701,-1962,706,-1962,710,-1952,720,-1952,725,-1942,735,-1937,735,-1922,749,-1912,749,-1907,754,-1897,754,-1893,759,-1873,759,-1868,764,-1838,764,-1833,769,-1769,769],
'top536':[925,759,925,579],
'top537':[886,579,886,725,881,730,881,764],
'top554':[1902,783,1897,783,1893,778,1893,725,1897,720,1897,672,1902,667],
'top563':[722,696,804,696],
'top567':[-2100,725,-2100,735,-2095,740,-2095,749,-2090,754,-2090,764,-2085,769,-2085,773,-2076,783,-2076,788,-2046,817,-2041,817,-2031,827,-2021,827,-2016,832,-2011,832,-2006,836],
'top568':[-2115,725,-2115,744,-2110,749,-2110,769,-2105,773,-2105,788,-2100,793,-2100,803,-2095,807,-2095,817,-2090,822,-2090,827,-2080,836,-2071,846,-2061,846,-2056,851,-2046,851,-2041,856,-2001,856,-1996,861,-1977,861,-1972,866,-1952,866,-1947,870,-1942,870],
'top570':[867,836,857,836,852,832,833,832,828,827,814,827,809,822,795,822,790,817,775,817,770,812,751,812,746,807,732,807,727,803,717,803,713,798,693,798,689,793,679,793,674,788,664,788,660,783,640,783,636,778,621,778,616,773,607,773,602,769,587,769,583,764,573,764,568,759,563,759,559,764,559,778,563,783,573,793,583,793],
'top573':[-1996,812,-1996,807,-1991,803,-1982,793,-1977,793,-1962,778,-1957,778,-1942,764,-1937,764,-1932,759,-1927,759],
'top577':[1927,783,1982,783,1986,778,2016,778],
'top580':[925,788,925,832,920,836,920,846,925,851,953,851],
'top586':[925,875,939,875,944,870,1055,870,1059,866,1064,866,1069,870,1103,870,1108,866,1315,866,1320,861,1411,861,1416,856,1616,856,1621,851,1625,856,1635,856,1640,851,1690,851,1695,846,1769,846,1774,841,1818,841,1823,836,1858,836,1863,832,1893,832,1897,827,1922,827,1927,822,1952,822,1957,817,1977,817,1982,812,1991,812,1996,807,2021,807,2026,803,2031,803,2036,798,2046,798],
'top590':[-1922,817,-1922,827,-1917,832,-1907,832,-1902,836,-1858,836,-1853,841,-1754,841,-1749,846,-1581,846,-1576,851,-1482,851,-1477,856,-1452,856,-1447,851,-1443,856,-1151,856,-1147,851,-1132,836,-1127,832,-1127,827,-1123,822,-1113,812,-1113,807,-1103,798],
'top602':[496,841,650,841,655,836],
'top605':[611,856,496,856],
'top607':[154,851,9,851],
'top608':[-328,851,-771,851],
'top609':[-1893,856,-1883,856,-1878,861,-1868,861,-1863,856,-1858,861,-1813,861,-1808,866,-1700,866,-1695,870,-1675,870,-1670,866,-1665,870,-1546,870,-1541,875,-1310,875,-1306,880,-1070,880],
'top612':[1715,866,1665,866,1660,870,1650,870,1645,866,1640,870,1532,870,1527,875,1344,875,1339,880,1228,880],
'top613':[-150,875,607,875],
'top614':[-227,875,-241,875,-246,880,-1036,880],
'top616':[1199,880,1151,880,1146,885,1074,885],
'top627':[-1378,890,-1204,890,-1200,895,-1118,895],
'top630':[655,904,660,909,703,909,708,914,717,914,722,909,732,909,737,914,751,914],
'top631':[433,900,554,900],
'top632':[144,904,414,904],
'top633':[-135,909,-140,909,-145,904,-150,909,-246,909],
'top634':[-275,909,-280,909,-284,904,-289,909,-342,909,-347,904,-366,904,-371,909,-434,909,-439,904,-443,904,-448,909,-487,909],
'top635':[-1123,909,-1127,904,-1132,904,-1137,909,-1147,909,-1151,904,-1156,904,-1161,909,-1180,909,-1185,904,-1378,904],
'top641':[722,929,717,933,717,943,713,948,713,953,708,958,708,963,698,972,698,977,693,982,693,987,689,992,679,1001,679,1006,664,1021,660,1026,655,1030,640,1045,636,1045,621,1060,616,1060,611,1064,607,1064,602,1069,592,1069,587,1074,583,1074],
'top1492':[713,919,713,943,679,1006,636,1050,631,1050,616,1064,583,1079,573,1089,573,1094,559,1094,559,1079,592,1016,592,1006,607,982,607,972,616,958,616,948,636,909,650,909,655,914,684,914,689,919],
'top1495':[766,919,766,943,742,992,698,1040,693,1040,674,1060,636,1079,626,1079,611,1089,592,1089,592,1074,616,1064,631,1050,636,1050,689,992,693,977,703,967,713,948,717,919],
}
# PLC-ML-END
_PLID=['']       # identifiant du véhicule en cours de construction (build) : PL lit le bloc de courbes de ce véhicule (PLCC), sinon PLC
def PL(k):
    """courbe du plan coté (m) : tableau (n,2)"""
    return np.array(PLCC.get(_PLID[0],PLC)[k],float).reshape(-1,2)/1000.
def halfc(P,sg=1,ax=1):
    """moitié (sg*coordonnée ax >= 0) d'une courbe fermée symétrique : polyligne entre les deux traversées de l'axe"""
    P=[tuple(q) for q in P];n=len(P);cr=[]
    for i in range(n):
        a,b=P[i],P[(i+1)%n]
        if (a[ax]<0)!=(b[ax]<0) and a[ax]!=b[ax]:
            t=-a[ax]/(b[ax]-a[ax]);c=[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];c[ax]=0.;cr.append((i,tuple(c)))
    (i0,c0),(i1,c1)=cr[:2]
    A=[c0]+P[i0+1:i1+1]+[c1];B=[c1]+P[i1+1:]+P[:i0+1]+[c0]
    return A if sum(sg*q[ax] for q in A)>0 else B
def xofy(T,y):
    """abscisse x de la courbe T [(x,y)] (monotone en y, y>0) à l'ordonnée y"""
    T=T[T[:,1]>=-1e-9];o=np.argsort(T[:,1]);return float(np.interp(y,T[o,1],T[o,0]))
def parc(T,p0,p1,closed=False):
    """arc de la courbe T [(a,b)] entre les points les plus proches de p0 et p1 (le plus court si la courbe est fermée)"""
    T=np.asarray(T,float);n=len(T);i=int(np.argmin(np.hypot(*(T-np.array(p0)).T)));j=int(np.argmin(np.hypot(*(T-np.array(p1)).T)))
    if not closed:return T[i:j+1] if i<=j else T[j:i+1][::-1]
    f=[T[(i+k)%n] for k in range((j-i)%n+1)];g=[T[(i-k)%n] for k in range((i-j)%n+1)]
    return np.array(f if len(f)<=len(g) else g)
def bof(T,a):
    """ordonnée b de la courbe T [(a,b)] (monotone en a pour a>0) à l'abscisse a"""
    T=np.asarray(T,float);T=T[T[:,0]>=-1e-9];o=np.argsort(T[:,0]);return float(np.interp(a,T[o,0],T[o,1]))
def _xing(P,ax,a,closed=True):
    """valeurs de l'autre coordonnée aux traversées de la polyligne P par la droite coord[ax] = a"""
    P=np.asarray(P,float);Q=np.vstack([P,P[:1]]) if closed else P;o=1-ax;r=[]
    for p,q in zip(Q[:-1],Q[1:]):
        if (p[ax]-a)*(q[ax]-a)<=0 and p[ax]!=q[ax]:r.append(p[o]+(q[o]-p[o])*(a-p[ax])/(q[ax]-p[ax]))
    return r
def mirsec(T,F,n=12,e0=.006):
    """sections de rétroviseur dans des plans y = cte d'après les boucles du plan : T = (x,y) vue de dessus, F = (y,z) vue de face (ou d'arrière) ;
    rend [(y, xc, a, zc, c)] pour mirror_sweep et la glace (y, demi-largeur, demi-hauteur, pente de l'arête arrière)"""
    y0=max(T[:,1].min(),F[:,0].min())+e0;y1=min(T[:,1].max(),F[:,0].max())-e0;st=[]
    for u in np.linspace(0,1,n):
        y=y0+(y1-y0)*u;xs=_xing(T,1,y);zs=_xing(F,0,y)
        if len(xs)<2 or len(zs)<2:continue
        st.append((float(y),(min(xs)+max(xs))/2,(max(xs)-min(xs))/2,(min(zs)+max(zs))/2,(max(zs)-min(zs))/2))
    ym=(y0+y1)/2;k=len(st)//2;sl=(st[k+1][1]-st[k+1][2]-(st[k-1][1]-st[k-1][2]))/(st[k+1][0]-st[k-1][0])
    return st,(ym,.36*(y1-y0),.34*st[k][4]*2/2,sl)
def _hp(P,a,b,ref):
    """polygone P [(u,v)] coupé par le demi-plan de la droite (a,b) qui contient ref (Sutherland-Hodgman)"""
    a=np.array(a,float);b=np.array(b,float);nr=np.array((-(b-a)[1],(b-a)[0]))
    if (np.array(ref,float)-a).dot(nr)<0:nr=-nr
    f=lambda p:(np.array(p,float)-a).dot(nr);out=[];n=len(P)
    for i in range(n):
        p,q=np.array(P[i],float),np.array(P[(i+1)%n],float);fp,fq=f(p),f(q)
        if fp>=0:out.append((float(p[0]),float(p[1])))
        if (fp>=0)!=(fq>=0):t=fp/(fp-fq);out.append((float(p[0]+(q[0]-p[0])*t),float(p[1]+(q[1]-p[1])*t)))
    return out
def _thin(P,step=.004):
    """supprime les points confondus d'une polyligne"""
    o=[tuple(P[0])]
    for p in P[1:]:
        if math.hypot(p[0]-o[-1][0],p[1]-o[-1][1])>step:o.append(tuple(p))
    return o
def _band(a,b,w):
    """quadrilatère (rectangle de largeur w) autour du segment a-b"""
    a=np.array(a,float);b=np.array(b,float);t=(b-a)/np.linalg.norm(b-a);n=np.array((-t[1],t[0]))*w/2
    return [tuple(a-n),tuple(a+n),tuple(b+n),tuple(b-n)]
def lamp3d(F,T,Sd,n=72,it=120):
    """contour 3D d'un phare : amorce = ellipse de la vue de face F [(y,z)] et ellipse de la vue de dessus T [(x,y)], appariées par l'ordonnée y (branche haute de la face <-> x arrière du dessus) ;
    puis compromis des trois vues (la boucle du profil Sd [(x,z)] est plus épaisse que la projection de l'amorce de 8 mm en moyenne, jusqu'à 2 cm) : chaque point est tiré vers le point le plus proche
    de chacune des trois courbes, moitié-moitié sur chaque axe, répartition régulière le long du contour ; n points, fermé"""
    F=np.asarray(F,float);T=np.asarray(T,float);Sd=np.asarray(Sd,float);yc=.5*(F[:,0].min()+F[:,0].max());A=.5*(F[:,0].max()-F[:,0].min());ty=.5*(T[:,1].min()+T[:,1].max());At=.5*(T[:,1].max()-T[:,1].min())
    def cr(C,col,val,vcol):
        r=[];m=len(C)
        for i in range(m):
            p,q=C[i],C[(i+1)%m]
            if (p[col]-val)*(q[col]-val)<0:
                t=(val-p[col])/(q[col]-p[col]);r.append(float(p[vcol]+t*(q[vcol]-p[vcol])))
        return sorted(r)
    out=[]
    for k in range(n):
        t=2*math.pi*k/n;y=yc+A*math.cos(t)*.998;yt=ty+(y-yc)*At/A;z=cr(F,0,y,1);x=cr(T,1,yt,0)
        if len(z)<2 or len(x)<2:continue
        up=math.sin(t)>=0;out.append((x[0] if up else x[-1],y,z[-1] if up else z[0]))
    P=np.array(out);n=len(P)
    def near(C,p):
        a=C;b=np.roll(C,-1,axis=0);ab=b-a;t=np.clip(((p-a)*ab).sum(1)/np.maximum((ab*ab).sum(1),1e-12),0,1);q=a+ab*t[:,None];return q[int(np.argmin(((q-p)**2).sum(1)))]
    views=((F,(1,2)),(T,(0,1)),(Sd,(0,2)))
    for itn in range(it):
        st=np.zeros_like(P)
        for C,(a,b) in views:
            for k in range(n):
                q=near(C,P[k,[a,b]]);st[k,a]+=q[0]-P[k,a];st[k,b]+=q[1]-P[k,b]
        P=P+st*.5
        if itn%6==5:       # répartition régulière (longueur d'arc)
            Pc=np.vstack([P,P[:1]]);ln=np.linalg.norm(np.diff(Pc,axis=0),axis=1);sl=np.concatenate([[0],np.cumsum(ln)]);tt=sl[-1]*np.arange(n)/n
            P=np.array([[np.interp(t_,sl,Pc[:,c]) for c in range(3)] for t_ in tt])
    return P
def _cross(C,col,val,vcol):
    """valeurs de la coordonnée vcol aux traversées de la courbe fermée C [(a,b)] par la droite coordonnée col = val (triées)"""
    r=[];m=len(C)
    for i in range(m):
        p,q=C[i],C[(i+1)%m]
        if (p[col]-val)*(q[col]-val)<0:
            t=(val-p[col])/(q[col]-p[col]);r.append(float(p[vcol]+t*(q[vcol]-p[vcol])))
    return sorted(r)
def rc_x(S,m):
    """911 Carrera (992), sans marque : phares ovales posés sur la pente des ailes (verre bombé transparent sur fond noir, module à anneau clair, anneau de feu de jour,
    quatre points lumineux), capot avant en cuvette entre les ailes (joint de capot et d'aile relevés sur le plan coté), pare-brise posé sur le dessus lissé de la caisse,
    bouclier sans calandre à trois entrées d'air (latérales à lame et bandeau lumineux, centrale basse), lèvre basse ; vitrages au contour relevé
    (custode effilée, montant B noir), poignées affleurantes, rétroviseurs sur bras ; arrière : lunette, grille moteur à lamelles verticales
    avec le feu stop central, bandeau de feux pleine largeur à filet rouge et blocs d'angle fumés, pare-chocs noir à creux de plaque,
    catadioptres, évents d'angle à ailettes et deux sorties ovales"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    GB=M('grillebg',(.008,.008,.008),0,.6);PB=M('pianob',(.01,.01,.011),0,.12,coat=1.);BK=M('bumpblk',(.025,.025,.028),0,.55);CHS=M('chromes',(.62,.63,.65),1.,.18)
    GRF=M('framegr',(.20,.205,.21),.6,.4);SLT=M('louvsil',(.50,.51,.54),.9,.3);EXD=M('exhdark',(.022,.022,.025),.85,.35)
    LHM=M('lampur',(.010,.014,.05),0.,.12,coat=.7,emit=(.25,.4,1.),es=.02,spec=.3);SM=M('seamrc',(.035,.012,.012),0,.5);DRS=M('drs',(.9,.92,1.),0,.2,emit=(.9,.95,1.),es=.5);DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6);AMB=M('amber',(.30,.07,.025),0,.3,emit=(1.,.22,.03),es=.10,spec=.2)
    TS=M('tlsmoke',(.020,.004,.005),0,.22,coat=.6,emit=(1.,.03,.02),es=.006,spec=.25);TLN=M('tlline',(.8,.02,.02),0,.3,emit=(1.,.03,.02),es=1.0);RFL=M('refl',(.45,.02,.02),0,.3,emit=(1,.05,.02),es=.15)
    BRL=M('brakel',(.9,.04,.03),0,.2,emit=(1,.06,.04),es=.8);PRJ=M('projrc',(.008,.010,.024),0,.22,coat=.35,emit=(.5,.6,1.),es=.01);BKR=M('bumprear',(.05,.052,.058),0,.6);FIN=M('finrc',(.09,.09,.10),.2,.5)
    # ================= vitrages (contours du plan coté : vitrage latéral en vue de côté #6, pare-brise en vue de face #0, lunette en vue de dos #0 ; d depuis le nez) =================
    DG=[(1.7695,0.8816),(1.8695,0.8846),(1.997,0.889),(2.472,0.903),(2.692,0.911),(2.77,1.165),(2.704,1.173),(2.629,1.18),(2.553,1.183),(2.493,1.184),(2.421,1.182),(2.35,1.177),(2.291,1.17),(2.232,1.16),(2.19,1.15),(2.147,1.138),(2.11,1.125),(2.075,1.11),(2.035,1.089),(1.986,1.061),(1.937,1.03),(1.861,0.98),(1.8095,0.947),(1.7695,0.92)]   # pointe avant prolongée sous le rétroviseur (boucle de la vue de dessus du plan)
    QG=[(2.71,0.912),(2.867,0.919),(3.03,0.929),(3.185,0.941),(3.282,0.951),(3.323,0.958),(3.351,0.966),(3.355,0.969),(3.359,0.973),(3.36,0.977),(3.361,0.982),(3.36,0.987),(3.358,0.99),(3.349,0.997),(3.332,1.008),(3.308,1.019),(3.247,1.043),(3.157,1.073),(3.056,1.103),(2.966,1.126),(2.876,1.146),(2.786,1.162)]
    side_glass(S,'glassd',GL,DG,r=.004,bez=GB,bw=.012)
    side_glass(S,'glassd',GL,QG,r=.004,bez=GB,bw=.012)
    side_glass(S,'trim',PB,[(2.786,1.162),(2.769,1.165),(2.691,.911),(2.709,.912)],r=.002,proud=.0055)                                                              # montant B noir (entre les deux traits du plan)
    GW=gsurf(S,.15,1.05,-.82,.82,rad=0,sg=1.)                                                      # pare-brise : posé sur le dessus lissé de la caisse (le pied de montant est irrégulier)
    W12=[tuple(q) for q in PL('top12')];W13=[tuple(q) for q in PL('top13')];F0=PL('front0')                                 # verre (vue de dessus #12, de face #0) et bandeau noir qui l'entoure (#13, #3) : contours du plan coté, y compris l'encoche du module de caméra
    YB=np.linspace(0.,.66,34);XB=np.array([max(_cross(W12,1,y+1e-4,0)) for y in YB]);ZB=np.array([min(_cross(F0,0,y+1e-4,1)) for y in YB])         # pied du verre : x (dessus) et z (face) par ordonnée
    def GWL0(x,y):                                                                                                                  # surface du vitrage : dessus lissé de la caisse, relevé au pied du verre (le verre déborde du capot : joint de 2 cm au m
        z=GW(x,y);ya=abs(y);xb=float(np.interp(ya,YB,XB));d=(float(np.interp(ya,YB,ZB))-(GW(xb,y)+.0022))*(1-float(sstep((ya-.60)/.07)))   # le relevé s'éteint sur la pente du montant A (|y| > .60) : les courbes du plan s'arrêtent à .66
        if d<=0:return z
        t=x-xb;k=max(0.,1-abs(t)/(.20 if t<0 else .09));return z+d*k*k*(3-2*k)
    GWL=lambda x,y:max(GWL0(x,y),(lambda z_:-9. if z_ is None else z_)(rtop(S,x,y)))                                                 # jamais sous la caisse brute (le flou lisse les crêtes du montant A)
    wspatch(S,'glassw',GB,W13,GWL,.0012)
    wspatch(S,'glassw',GL,W12,GWL,.0022)
    GZ=lambda x,y:(lambda z:0. if z is None else z)(rtop(S,x,y))                                                         # hauteur de la caisse au-dessus de (x,y) (lancer de rayon vertical)
    R3=[tuple(q) for q in PL('top3')]                                                                                       # lunette arrière : contour du plan coté en vue de dessus (#3), posé sur la caisse par projection verticale
    wspatch(S,'glassr',GB,poly_grow(R3,.004),GZ,.0022)
    wspatch(S,'glassr',GL,R3,GZ,.0042)
    wipers(S,m,2,X_(1.52),.55)
    # ================= lignes d'ouvrants =================
    seam_top(S,[(1.487,0.702),(1.384,0.691),(1.282,0.678),(1.179,0.663),(1.077,0.646),(0.976,0.627),(0.875,0.604),(0.774,0.579),(0.675,0.552),(0.575,0.523),(0.476,0.493),(0.378,0.461),(0.28,0.429),(0.183,0.393),(0.133,0.309),(0.117,0.207),(0.109,0.103),(0.107,0.0)],w=.0045,mat=SM,step=.02,off=.005,sm=5)                                                                       # capot avant (joints d'ailes et bord avant)
    CRL=M('creaserc',(.16,.012,.015),0,.3,coat=1.)                                                                                                                      # filet de pli de carrosserie (plus fin que les joints)
    T54=PL('top54');F35=PL('front35');o35=np.argsort(F35[:,1]);xa_,xb_=T54[:,0].min(),T54[:,0].max();za_,zb_=F35[:,1].min(),F35[:,1].max()
    CRS=[(L/2-x,.5*(yt+float(np.interp(za_+(xb_-x)/(xb_-xa_)*(zb_-za_),F35[o35,1],F35[o35,0])))) for x,yt in T54]                  # pli du capot : y moyen des deux vues (dessus #54, face #35 : les extrémités se rejoignent, l'écart des vues atteint 1,5 cm au pare-brise)
    seam_top(S,CRS,w=.003,mat=CRL,step=.02,off=.004,sm=3,name='crease');seam_top(S,[(L/2-x,y) for x,y in PL('top48')],w=.003,mat=CRL,step=.02,off=.004,sm=3,name='crease')   # pli du capot (#54/#46) et crête d'aile (#48/#40)
    seam_top(S,[(L/2-x,y) for x,y in PL('top50')],w=.003,mat=CRL,step=.02,off=.004,sm=3,name='crease')   # pli d'épaule de la porte (vue de dessus #50/#42)
    seam_top(S,[(L/2-x,y) for x,y in PL('top51') if y<=.65],w=.0045,mat=SM,step=.02,off=.002,sm=3,name='seam51')                                                                    # joint aile / bouclier, partie posée sur le dessus (plan coté : vue de dessus #51, z .552 en face #36 et en profil #144)
    seam_face(S,[(.862,.558),(.794,.555),(.656,.552)],1,w=.0045,mat=SM,step=.02,off=.005,sm=2);seam_face(S,[(-.862,.558),(-.794,.555),(-.656,.552)],1,w=.0045,mat=SM,step=.02,off=.005,sm=2)   # prolongé sur le coin de l'aile (vue de face #36)
    seam_side(S,[(.30,.552),(.40,.5515),(.5175,.55)],w=.0045,mat=SM,sm=2)                                                                                                  # joint aile / bouclier : prolongé jusqu'à la lèvre de passage de roue (plan coté, vue de côté : trait de x 1,742 à 2,086)
    D_=lambda C:[(L/2-float(x),float(z)) for x,z in C]                                                                                                                     # courbe du plan (x,z) -> (d depuis le nez, z)
    seam_side(S,D_(PL('side11')),w=.0045,mat=SM,sm=2);seam_side(S,D_(PL('side13')),w=.0045,mat=SM,sm=2)                                                           # joints de porte : avant (#11), arrière et bas (#13)
    seam_side(S,D_(PL('side149')),w=.003,mat=CRL,sm=2)                                                                                                                      # pli supérieur de la jupe latérale (#149)
    S7=PL('side7');seam_side(S,D_(S7[S7[:,0]>.395]),w=.0045,mat=SM,sm=2)                                                                                                  # bord inférieur du montant A, du coin du vitrage au pied du rétroviseur (#7)
    # ================= flancs =================
    side_glass(S,'amb',AMB,[(0.533,0.627),(0.736,0.642),(0.742,0.617),(0.539,0.595)],r=.004,proud=.004)                                                                       # clignotant latéral d'aile
    H27=PL('side27');HDO=D_(H27[:37]);HDI=D_(np.vstack([H27[37:38],H27[13:37]]))                                          # poignée du plan (#27) : creux complet (boucle) et poignée (partie haute de la boucle, au-dessus de la corde)
    side_glass(S,'hdl',BK,HDO,r=.004,proud=.0025)                                                                         # creux de poignée (#27)
    side_glass(S,'hdl',PA,inset_poly(HDI,.004),r=.004,proud=.0045)                                                        # poignée affleurante couleur caisse (au-dessus de la corde du dessin)
    MIRT=[(.822,.372,.497,.872,.972),(.835,.359,.502,.862,.982),(.850,.350,.497,.858,.989),(.870,.337,.487,.857,.991),(.890,.325,.474,.856,.991),(.910,.312,.461,.856,.990),(.930,.300,.446,.857,.988),(.950,.287,.429,.859,.985),(.965,.278,.413,.862,.981),(.978,.270,.396,.868,.977),(.990,.265,.375,.877,.972),(.998,.264,.354,.888,.967),(1.004,.274,.323,.900,.961),(1.0085,.285,.305,.914,.951),(1.0108,.292,.298,.926,.943)]
    MIRG=[(.838,.900,.950),(.842,.883,.969),(.855,.873,.975),(.8675,.871,.977),(.880,.871,.977),(.8925,.870,.977),(.905,.871,.976),(.9175,.871,.975),(.930,.872,.974),(.9425,.873,.972),(.955,.875,.969),(.9675,.879,.966),(.980,.888,.961),(.987,.897,.952)]
    for sd in(1,-1):
        side_strip(S,'trim',-.716,.807,.21,.012,sd,SLT,.004,.08,zf=lambda x:.224+(x+.716)*(.197-.224)/1.523)                 # lame de bas de caisse argent : suit la ligne inférieure de jupe du plan (#150, de z .224 à l'arrière à .197 à l'avant)
        mirror_swept(S,m,sd,PA,MIRT,MIRG)                                                                                  # rétroviseur balayé vers l'arrière (sections relevées sur le plan coté : dessus + arrière)
        mirror_foot(S,sd,PA,.397,.521,[(.770,.81,.83,.80),(.790,.80,.84,.88),(.800,.798,.893,.96),(.812,.798,.893,.995),(.848,.798,.893,1.),(.875,.798,.893,1.)])                                                    # pied du rétroviseur : boucle en U du plan (vue de dessus #22/#34, profil #5 : x .397-.521, y .798-.848, z .798-.893)
    RR=[(1.26+.103*math.cos(math.radians(t)),.79+.057*math.sin(math.radians(t))) for t in range(0,360,12)]                # trappe de carburant ronde (aile avant droite) : ovale vu de profil, relevé sur la photo de profil (centre x 1,00, z .79, diamètre .21 m)
    seam_side(S,RR,w=.0035,mat=SM,closed=True,sides=(-1,))
    # ================= face avant (cam2 : relevés en 3D sur la photo de face, d depuis le nez) =================
    fx=lambda y,z:surf(S,y,z,1) or X_(.05)
    # ================= phares : contour 3D relevé sur l'ellipse de la vue de face (#21) et l'ellipse de la vue de dessus (#37), appariées par l'ordonnée ; plan moyen du contour = repère du phare (inclinaison ET lacet) ;
    # toutes les couches sont posées dans ce repère (ellipses concentriques, module = cercle #37 de la vue de face) et projetées sur l'aile le long de la normale du plan =================
    _s26=PL('side26');Lo=lamp3d(PL('front21'),PL('top37'),_s26[_s26[:,0]>=1.575]);Lm=Lo.mean(0);nl=np.linalg.svd(Lo-Lm)[2][2]
    if nl[0]<0:nl=-nl
    LC=Vector(Lm);LPT=math.degrees(math.asin(nl[2]));LYW=math.degrees(math.atan2(nl[1],nl[0]))
    _fr=cframe(S,0,0,LYW,LPT,org=LC);LE1,LE2=_fr[2],_fr[3]                           # axes du phare : travers (e1) et pente (e2)
    uv3=lambda P3:[(float((Vector(q)-LC).dot(LE1)),float((Vector(q)-LC).dot(LE2))) for q in P3]
    Q0=uv3(Lo)                                                                        # contour du phare dans son plan
    M37=[(LC.x-(nl[1]*(y-LC.y)+nl[2]*(z-LC.z))/nl[0],float(y),float(z)) for y,z in PL('front37')]       # cercle du module (#37, vue de face) : point du plan du phare ayant la même vue de face
    Q37=uv3(M37)
    DRR=M('drlring',(.85,.88,.95),0,.2,emit=(.9,.95,1.),es=.7);HDK=M('lampref',(.17,.17,.19),.8,.40);HFL=M('lampfl',(.62,.63,.66),1.,.16);LNS=M('glass.lens',(.03,.04,.05),0,.02,coat=1.,alpha=.10,spec=.5)
    LU=max(abs(q[0]) for q in Q0);LVV=max(abs(q[1]) for q in Q0)
    ins=lambda Q,d:inset_poly(Q,d)                                                    # décalage vers l'intérieur (contour convexe)
    def lampn(name,mat,Q,proud,depth=.02,dome=0.):
        return cpatch(S,name,mat,0,0,1.,1.,1,LYW,proud,depth,poly=Q,nr=len(Q),keepv=True,snorm=True,org=LC,dome=dome,pitch=LPT)
    def lampns(name,mat,P,w,proud):
        for sd in(1,-1):cstrip(S,name,mat,0,0,LYW*sd,LPT,[(sd*u,v) for u,v in P],w,proud,both=True,fwd=1,org=Vector((LC.x,sd*LC.y,LC.z)))
    lampn('bezel',GB,Q0,.0022)                                                         # entourage noir : contour exact du plan (#21 / #37 dessus / #26 profil)
    lampn('lamp',GB,ins(Q0,.004),.0032)                                                # fond du phare
    lampn('lamp',HDK,ins(Q0,.012),.0042)                                               # réflecteur
    lampn('lamp',GB,poly_grow(Q37,.012),.0052)                                         # logement sombre du module
    lampns('bezel',DRR,ins(Q0,.015)+ins(Q0,.015)[:1],.0026,.0066)                      # anneau de feu de jour
    for k in range(4):
        vv=-(.150+.012*k);hw=(LU-.014)*math.sqrt(max(0.,1-(vv/(LVV-.02))**2))
        lampns('lamp',HFL,[(hw*t,vv) for t in(-1,-.5,0,.5,1)],.0032,.0062)             # réflecteur cannelé, bas du phare
    lampn('lamp',PRJ,Q37,.0085)                                                        # cuvette du projecteur : cercle #37 du plan
    lampns('bezel',CHS,poly_grow(Q37,.006)+poly_grow(Q37,.006)[:1],.005,.0092)         # anneau de la cuvette
    q37c=np.mean(Q37,axis=0);MQ=lambda sc:[(float(q37c[0]+(q[0]-q37c[0])*sc),float(q37c[1]+(q[1]-q37c[1])*sc)) for q in Q37]
    lampn('lamp',CHS,MQ(.34),.0096)                                                    # collerette du module projecteur
    lampn('lamp',PRJ,MQ(.28),.0105)                                                    # lentille du module projecteur
    for du,dv in((LU-.026,0.),(-(LU-.026),0.),(0.,LVV-.042),(0.,-(LVV-.042))):
        cpatch(S,'lamp',DRL,0,0,.015,.015,1,LYW,.0092,.006,pw=2,org=LC+LE1*du+LE2*dv,pitch=LPT)   # quatre points lumineux
    lampn('lens',LNS,ins(Q0,.001),.006,depth=.008,dome=.016)                          # verre bombé transparent
    # face avant : relevés sur la vue de face du plan coté (#8 bas noir, #19/#30 entrées d'air latérales et lames #16-#18/#27-#29, #5 entrée centrale, #9/#6/#7 arêtes du bouclier) ; projection le long de x
    YF=lambda T:[(0.,float(a),float(b)) for a,b in T]
    ypatch(S,'bumper',BK,YF(PL('front8')),.004,1,h=.014,pair=False)                                              # bas noir du bouclier (#8)
    ypatch(S,'grille',GB,YF(PL('front19')),.0065,1,h=.01)                                                         # entrées d'air latérales (#19, fermées par l'arête #9)
    ypatch(S,'grille',GB,YF(PL('front5')),.0065,1,h=.01,pair=False)                                               # entrée d'air centrale basse (#5, fermée par l'arête #6)
    for k in('front16','front17','front18'):                                                                      # lames des entrées latérales
        T=[tuple(q) for q in PL(k)]
        for sg in(1,-1):ystrip(S,'bar',GRF,[(0.,sg*a,b) for a,b in T],.008,.009,1,h=.01,pair=False)
    for k in('front6','front7'):seam_face(S,[tuple(q) for q in PL(k)],1,w=.0035,mat=FIN,step=.02,off=.0065,sm=1)   # arêtes horizontales du bouclier (#6, #7)
    T9=PL('front9');ystrip(S,'seam',FIN,[(0.,float(a),float(b)) for a,b in [(.35,bof(T9,.35)),*[q for q in T9 if q[0]>.35]]],.0035,.0085,1,h=.01)   # arête #9 : au-delà du bas noir central (le bord du bas noir en tient lieu), sur les prises latérales
    bumper_swept(S,'bumper',.185,[(-.012,-.028),(.030,-.030),(.042,-.020),(.044,.012),(.030,.028),(-.012,.026)],PA,'f',stop=X_(.55),off=-.004)   # lèvre basse
    # ================= arrière (cam3 : relevés en 3D sur la photo de dos, d depuis l'arrière) =================
    # ================= capot moteur : joint (#5 dessus), grille à lamelles (#4 avant, #30 arrière), fente du feu stop central (#31/#19) ; tout posé par projection verticale =================
    T4=PL('top4');T30=PL('top30');yl=np.linspace(.054,.508,24)
    LV=[(xofy(T4,y),float(y)) for y in yl]+[(xofy(T30,y),float(y)) for y in yl[::-1]]                                   # demi-grille y>0 : bord avant (#4) puis bord arrière (#30)
    for sd in(1,-1):wspatch(S,'louv',GB,[(x,sd*y) for x,y in LV],GZ,.004)
    for y in(.088,.135,.179,.225,.269,.316,.363,.410,.460):                                                                 # 18 lamelles longitudinales
        seam_top(S,[(L/2-xofy(T4,y)+.004,y),(L/2-xofy(T30,y)-.004,y)],w=.0065,mat=SLT,off=.0062,step=.02,name='louv')
    wspatch(S,'louv',GB,[(-1.585,-.05),(-1.585,.05),(-1.927,.05),(-1.927,-.05)],GZ,.0045)                                # fente du feu stop central (arêtes de la fente : plan coté, y +-.046 en dessus, +-.054 à l'arrière : compromis +-.05)
    for sd in(1,-1):wspatch(S,'brk',BRL,[(-1.585,sd*.011),(-1.585,sd*.05),(-1.927,sd*.05),(-1.927,sd*.011)],GZ,.0075)    # deux barres du feu stop
    seam_top(S,[(L/2-x,y) for x,y in halfc(PL('top5'),1,1)],w=.0045,mat=SM,off=.0045,step=.02,sm=3)                          # capot moteur : contour fermé du plan (#5)
    seam_top(S,[(L/2-x,y) for x,y in PL('top26')],w=.0045,mat=SM,off=.0045,step=.02,sm=3)                                    # joint capot moteur / aile arrière (#26)
    # ================= arrière : relevés sur la vue de dos du plan coté (#6 haut du boîtier de feux, #5 bas et crochets, #40 bandeau, #30 blocs d'angle, #47 liseré, #4 bas noir, #27 catadioptres,
    # #24+#25 évents et #26 lame, #38 plaque, #35/#34 sorties, #39/#41 plis, #29/#15 coins de capot, #42-#46 vasques) ; pièces plaquées sur la caisse par projection le long de x =================
    YZ=lambda T:[(0.,float(a),float(b)) for a,b in T]
    T5,T6,T40,T30,T47,T4=[PL('rear%d'%k) for k in(5,6,40,30,47,4)]
    HOU=[tuple(q) for q in T5]+[tuple(q) for q in T6[::-1] if abs(q[0])<T5[0][0]-.0005]              # boîtier du bandeau : bas (#5, crochets compris) et ligne haute (#6)
    ypatch(S,'tl',GB,YZ(HOU),.003,-1,h=.012,pair=False)
    T5l=np.array([q for q in T5 if abs(q[0])<=.7016]);BAR=[tuple(q) for q in T40]+[tuple(q) for q in T5l[::-1]]   # bandeau lumineux : bord haut (#40), bord bas (#5)
    ypatch(S,'tl',TS,YZ(BAR),.0075,-1,h=.012,pair=False)
    za=np.linspace(-.69,.69,41)
    ystrip(S,'tl',TLN,[(0.,float(a),.5*(bof(T40,abs(a))+bof(T5l,abs(a)))) for a in za],.005,.0095,-1,h=.01,pair=False)    # filet rouge au milieu du bandeau
    POD=[tuple(q) for q in T30]+[tuple(q) for q in T5[::-1] if q[0]>=.7005]+[(.752,.79)]               # blocs d'angle fumés : contour #30, bas du bandeau et crochet (#5), ligne haute (#6)
    ypatch(S,'tlp',GB,YZ(POD),.003,-1,h=.01)
    ypatch(S,'tlp',TS,YZ(POD),.0075,-1,h=.01)
    ystrip(S,'tlp',TLN,YZ(T47),.0035,.0095,-1,h=.01)                                                       # liseré intérieur du bloc (#47)
    ypatch(S,'bumpr',BKR,YZ(T4),.004,-1,h=.014,pair=False)                                                 # bas de pare-chocs noir : contour fermé #4
    ypatch(S,'refl',RFL,YZ([tuple(q) for q in parc(T4,(.561,.444),(.848,.397),True)]+[tuple(q) for q in PL('rear27')]),.0065,-1,h=.008)   # catadioptres : angle haut du bas noir, bord bas #27
    ypatch(S,'vent',GB,YZ(list(PL('rear24'))+list(PL('rear25'))),.0065,-1,h=.008)                          # évents d'angle (#24 haut, #25 bas)
    ypatch(S,'fin',FIN,YZ(PL('rear26')),.0085,-1,h=.006)                                                   # lame horizontale (#26)
    T38=PL('rear38')
    ypatch(S,'plate',BK,YZ(poly_grow([tuple(q) for q in T38],.0035)),.0075,-1,h=.01,pair=False)            # creux de plaque (#38) : cadre noir et plaque
    ypatch(S,'plate',m['PL'],YZ(T38),.0095,-1,h=.01,pair=False)
    for k in('rear39','rear41'):seam_face(S,[tuple(q) for q in PL(k)],-1,w=.0032,mat=SM,step=.02,off=.003,sm=2)     # plis de la caisse (#39, #41), arêtes de coin de capot (#29, #15)
    seam_face(S,[tuple(q) for q in T6 if q[0]>=.735],-1,w=.0032,mat=SM,step=.02,off=.003,sm=2);seam_face(S,[tuple(q) for q in T6[::-1] if q[0]<=-.735],-1,w=.0032,mat=SM,step=.02,off=.003,sm=2)   # prolongement de la ligne haute (#6) vers les flancs
    for k in('rear42','rear45','rear43','rear46'):seam_face(S,[tuple(q) for q in PL(k)],-1,w=.0035,mat=FIN,step=.02,off=.0065,sm=1)       # arêtes des vasques d'échappement (#42-#46)
    z39=lambda y:bof(PL('rear39'),y)
    for yy in(.313,.673):cpatch(S,'bumpr',BK,yy,z39(yy)-.021,.026,.026,-1,0,.004,.01,pw=2)                    # capteurs de recul
    cpatch(S,'bumper',BK,.30,.462,.026,.026,1,0,.004,.01,pw=2)                                              # capteurs de stationnement avant
    ex,ei=PL('rear35'),PL('rear34');ec=(ex.min(0)+ex.max(0))/2;era=(ex.max(0)-ex.min(0))/2;ira=(ei.max(0)-ei.min(0))/2;th=np.linspace(0,2*math.pi,36,endpoint=False)
    dpl=lambda y,z:L/2+2.1977+.011-.346*(y-ec[0])+.204*(z-ec[1])                                                # plan de la tranche, relevé sur l'ovale du profil (#35) : sorties évasées vers l'extérieur
    EXT=[(dpl(ec[0]+era[0]*math.cos(t),ec[1]+era[1]*math.sin(t)),ec[0]+era[0]*math.cos(t),ec[1]+era[1]*math.sin(t)) for t in th]
    EXI=[(dpl(ec[0]+ira[0]*math.cos(t),ec[1]+ira[1]*math.sin(t)),ec[0]+ira[0]*math.cos(t),ec[1]+ira[1]*math.sin(t)) for t in th]
    for sd in(1,-1):oval_tip(S,'exh',EXT,EXI,sd,.07,CHS,EXD,out_=0.,mid=1.)
    ypatch(S,'exh',EXD,YZ(ei),.0072,-1,h=.008)                                                              # fond sombre de la sortie (le bas noir passe devant le fût)
def sd_x(S,m):
    """Challenger SRT Hellcat (2015-2023, caisse étroite), sans marque : vitrages au contour relevé (custode en pointe, montant B noir), lignes de portes,
    de capot et de malle, deux bossages de capot à extracteurs, poignée, trappe ronde, rétroviseurs ; face avant : lèvre de capot en surplomb,
    grande ouverture noire pleine largeur à quatre phares ronds à anneau lumineux en retrait (prise d'air côté conducteur), menton et bouclier
    couleur caisse à grande prise d'air basse, lame noire ; arrière : bandeau de feux pleine largeur, becquet de malle, creux de plaque,
    diffuseur noir à deux sorties ovales, catadioptres"""
    mm_(m);L=S['L'];HW=S['W']/2;xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL']
    GB=M('grillebg',(.008,.008,.008),0,.6);PB=M('pianob',(.01,.01,.011),0,.12,coat=1.);BK=M('bumpblk',(.025,.025,.028),0,.55);MSH=M('meshsd',(.016,.016,.018),.3,.5)
    # ================= vitrages (profil : contours relevés sur le dessin coté ; face et dos : contours de pare-brise et de lunette) =================
    D1=[(2.965,1.315),(2.80,1.318),(2.60,1.313),(2.45,1.301),(2.35,1.287),(2.28,1.268),(2.214,1.243),(2.157,1.214),(2.0,1.10),(1.875,1.012),(1.85,.995),(2.18,.993),(2.6,.999),(3.0,1.007)]
    side_glass(S,'glassd',GL,D1,r=[.006,0,0,0,0,0,0,0,.01,.012,.012,0,0,.006],bez=GB,bw=.012)
    Q1=[(3.012,1.313),(3.10,1.306),(3.17,1.296),(3.243,1.278),(3.314,1.237),(3.40,1.166),(3.445,1.118),(3.30,1.086),(3.20,1.064),(3.035,1.03)]
    side_glass(S,'glassd',GL,Q1,r=[.006,0,0,0,0,0,.012,0,0,.008],bez=GB,bw=.012)
    side_glass(S,'trim',PB,[(2.968,1.316),(3.012,1.314),(3.035,1.03),(2.995,1.007)],r=.004,proud=.005)                 # montant B laqué noir
    HS=[(0,1.338),(.12,1.338),(.2,1.335),(.3,1.33),(.4,1.322),(.47,1.312),(.52,1.295),(.555,1.27),(.585,1.235),(.62,1.17),(.66,1.10),(.69,1.04),(.70,1.012),(.6,1.02),(.4,1.028),(.2,1.036)]
    WS=[(1.9,y,z) for y,z in HS+[(0,1.045)]+[(-y,z) for y,z in HS[::-1][:-1]]]
    lamp3c(S,'glassw',GB,WS,0.,proud=.0025,depth=.012,grow=.02)
    lamp3c(S,'glassw',GL,WS,0.,proud=.0045,depth=.012)
    HR=[(0,1.352),(.3,1.347),(.5,1.343),(.6,1.332),(.66,1.31),(.70,1.26),(.73,1.20),(.745,1.165),(.70,1.152),(.5,1.158),(.3,1.162)]
    GR=[(1.1,y,z) for y,z in HR+[(0,1.165)]+[(-y,z) for y,z in HR[::-1][:-1]]]
    lamp3c(S,'glassr',GB,GR,0.,proud=.0025,depth=.012,grow=.02,fwd=-1)
    lamp3c(S,'glassr',GL,GR,0.,proud=.0045,depth=.012,fwd=-1)
    wipers(S,m,2,X_(1.62),.55)
    # ================= lignes d'ouvrants =================
    seam_top(S,[(.145,0),(.17,.2),(.21,.5),(.27,.75),(.29,.82)])                                                        # bord avant du capot
    seam_top(S,[(.29,.77),(.6,.775),(.9,.775),(1.3,.79),(1.45,.78)])                                                     # joint capot / ailes
    seam_top(S,[(4.78,.71),(4.6,.727),(4.4,.742),(4.25,.746),(4.10,.742)])                                                # joint de malle (de chaque côté)
    for sd in(1,-1):
        seam_side(S,[(1.77,.973),(1.69,.91),(1.66,.86),(1.645,.8),(1.632,.72),(1.635,.6),(1.645,.5),(1.665,.4),(1.69,.32),(1.70,.27)],sides=(sd,))      # avant de la porte
        seam_side(S,[(3.036,1.0),(3.06,.914),(3.068,.82),(3.066,.73),(3.058,.64),(3.04,.55),(3.018,.46),(3.0,.37),(2.985,.29)],sides=(sd,))              # arrière de la porte
        seam_side(S,[(1.70,.285),(2.3,.286),(2.99,.288)],sides=(sd,))                                                                                 # bas de porte
        seam_side(S,[(4.78,1.0),(4.77,.9),(4.74,.8),(4.69,.72),(4.64,.66),(4.55,.62),(4.4,.61),(4.27,.61)],sides=(sd,))                                  # bouclier arrière
        seam_side(S,[(.2875,.831),(.30,.80),(.319,.775),(.345,.74),(.375,.70),(.395,.65),(.41,.60),(.42,.575),(.4375,.5625),(.47,.55),(.50,.544),(.55,.55)],sides=(sd,))   # bouclier avant / aile
        seam_side(S,[(4.85,.924),(4.6,.923),(4.3,.922),(4.0,.920),(3.8,.916),(3.65,.911),(3.5,.904),(3.4,.896),(3.31,.886),(3.23,.872),(3.17,.861),(3.10,.848),(3.05,.84),(2.9,.837),(2.6,.836),(2.2,.833),(1.7,.828),(1.35,.822),(1.0,.817),(.75,.808),(.5,.796),(.35,.782),(.25,.770)],w=.004,sides=(sd,))   # ligne de caractère du flanc
        side_strip(S,'trim',X_(3.45),X_(1.55),.235,.08,sd,BK,.008,.08)                                                                                # bas de caisse noir
    # ================= flancs =================
    REF=M('reflsd',(.45,.02,.02),0,.3,emit=(1,.05,.02),es=.15);AMB=M('ambsd',(.30,.07,.025),0,.3,emit=(1.,.22,.03),es=.10,spec=.2)
    side_glass(S,'refl',REF,[(4.46,.57),(4.65,.572),(4.652,.526),(4.46,.524)],r=.008,proud=.003)                      # catadioptre latéral arrière
    side_glass(S,'refl',AMB,[(.335,.482),(.52,.482),(.52,.445),(.335,.445)],r=.008,proud=.003)                          # catadioptre latéral avant
    for sd in(1,-1):
        yb=rside(S,X_(2.12),1.04,sd) or HW*.93
        mirror_unit(S,m,X_(2.18),yb,1.05,sd,PA,1.,.03,bw=.07,ch=.064,ln=.18,yo=1.09)
    handles_all(S,m,[X_(2.905)],.925,PA,ln=.17)
    CIR=[(3.96+.062*math.cos(2*math.pi*k/20),1.04+.062*math.sin(2*math.pi*k/20)) for k in range(20)]
    seam_side(S,CIR,w=.004,closed=True,sides=(1,))                                                                      # trappe de carburant ronde (côté conducteur)
    z=rtop(S,X_(3.46),0)
    if z:box('ant',.13,.03,.04,(X_(3.46),0,z+.012),PA,.02,seg=2)
    # ================= capot : extracteurs de chaleur =================
    tpatch(S,'louvre',GB,X_(.39),X_(.285),.14,.49)
    for k in range(3):tpatch(S,'louvre',BK,X_(.37-.03*k)-.006,X_(.37-.03*k)+.006,.14,.49,proud=.007,nx=1,ny=3)
    # ================= face avant : lèvre de capot en surplomb, ouverture noire en retrait, menton et bouclier couleur caisse, lame noire =================
    xw=surf(S,0,.5,1) or X_(.19);HAL=M('halosd',(.9,.93,1.),0,.15,emit=(1,1,1),es=1.4)
    for sd in(1,-1):                                                                                                    # quatre phares ronds à anneau lumineux, dans des boîtiers noirs
        for y in(.575,.746):
            xs=surf(S,sd*y,.70,1)
            if xs is None:continue
            ring_tube('bezel',xs+.004,sd*y,.70,.058,.022,GB,1,28,.03)
            ring_tube('halo',xs+.012,sd*y,.70,.044,.011,HAL,1,28,.012)
            if sd>0 and y<.6:lens_round('grille',xs+.012,sd*y,.70,.041,.03,MSH,1,24)                                       # prise d'air du phare côté conducteur
            else:lens_round('lamp',xs+.012,sd*y,.70,.041,.03,m['LH'],1,24)
    for z in(.635,.675,.715,.755):box('grille',.014,.98,.016,(xw+.012,0,z),MSH,.004,seg=1)                           # calandre pleine largeur (barrettes)
    for y in(-.49,.49):box('gframe',.018,.014,.15,(xw+.012,y,.695),MSH,.004,seg=1)
    CHP=[(.006,0),(.006,.10),(.016,.262),(.036,.38),(.056,.479),(.076,.567),(.096,.645),(.116,.715),(.136,.772),(.156,.817),(.176,.846),(.196,.862),(.23,.874),(.27,.88)]     # menton : couleur caisse, avance jusqu'au nez
    prism_z('bumper',[(X_(d),y) for d,y in CHP]+[(X_(d),-y) for d,y in CHP[::-1][:-1]],.43,.60,PA,False,.02)
    LFP=[(.16,0),(.16,.50),(.165,.60),(.18,.70),(.20,.78),(.23,.835),(.27,.845)]                                         # bouclier bas, en retrait du menton
    LFB=prism_z('bumper',[(X_(d),y) for d,y in LFP]+[(X_(d),-y) for d,y in LFP[::-1][:-1]],.25,.43,PA,False,.012)
    LO=[(-.64,.425),(.64,.425),(.55,.27),(-.55,.27)]                                                                      # grande prise d'air basse (entre deux montants obliques) et ouïes latérales
    cpatch(S,'grille',MSH,0,.3475,1.28,.155,1,0,.004,.02,poly=[(y/1.28,(z-.3475)/.155) for y,z in LO],nr=44,pair=False,keepv=True,obj=LFB)
    SO=[(.67,.42),(.78,.41),(.76,.33),(.70,.27),(.60,.27)]
    cpatch(S,'grille',MSH,.69,.3475,.18,.155,1,0,.004,.02,poly=[((y-.69)/.18,(z-.3475)/.155) for y,z in SO],nr=30,keepv=True,obj=LFB)
    SPP=[(.004,0),(.004,.10),(.014,.262),(.034,.38),(.054,.479),(.074,.567),(.094,.645),(.114,.715),(.134,.772),(.154,.817),(.174,.846),(.194,.862),(.24,.877),(.30,.882),(.42,.865),(.52,.80),(.58,.68)]          # lame noire
    prism_z('bumper',[(X_(d),y) for d,y in SPP]+[(X_(d),-y) for d,y in SPP[::-1][:-1]],.20,.245,BK,False,.012)
    # ================= arrière : bandeau de feux pleine largeur, becquet de malle, plaque, diffuseur noir, deux sorties ovales =================
    TS=M('tlsmoke',(.020,.004,.005),0,.06,coat=1.,emit=(1.,.03,.02),es=.006,spec=.25)
    BH=[(0,.953),(.64,.953),(.72,.948),(.78,.93),(.815,.90),(.83,.87),(.825,.84),(.80,.82),(.72,.815),(.64,.815)]
    BD=[(.15,y,z) for y,z in BH+[(0,.815)]+[(-y,z) for y,z in BH[::-1][:-1]]]
    lamp3c(S,'tl',GB,BD,0.,proud=.003,depth=.02,grow=.012,fwd=-1)
    lamp3c(S,'tl',TS,BD,0.,proud=.0055,depth=.02,fwd=-1)
    cpatch(S,'tl',m['LT'],.47,.887,.50,.05,-1,0,.009,.02,pw=10,sub=(.05,.4,.95,.6))                                       # filet lumineux de chaque côté
    SP=[(4.74,1.05),(4.74,1.074),(4.80,1.088),(4.84,1.103),(4.877,1.117),(4.892,1.108),(4.887,1.09),(4.857,1.045)]
    prism_y('spoiler',[(X_(d),z) for d,z in SP],-.78,.78,PA)                                                           # becquet de malle
    seam_face(S,[(-.255,.54),(-.205,.655),(.205,.655),(.255,.54)],-1)                                                  # creux de plaque
    plate_rear(S,m,.532,.305,.152)
    cpatch(S,'refl',REF,.525,.50,.23,.03,-1,0,.004,.01,pw=8)                                                           # catadioptres arrière
    def oval_tube(x0,x1,y,z,a,b):
        n=20;ell=lambda x,aa,bb:[(x,y+aa*math.cos(2*math.pi*k/n),z+bb*math.sin(2*math.pi*k/n)) for k in range(n)]
        loft_rings('exh',[ell(x1,a,b),ell(x0,a,b),ell(x0,a-.007,b-.007)],m['CH'],caps=False)
        loft_rings('exh',[ell(x0,a-.007,b-.007),ell(x1,a-.007,b-.007)],m['DK'],caps=False)
    for sd in(1,-1):oval_tube(X_(4.915),X_(4.80),sd*.52,.325,.05,.032)
def ht_x(S,m):
    """Golf IV R32 : vitrages rapportés au contour exact (montants à la bonne épaisseur), optiques ovales à deux projecteurs, calandre à trois
    lames couleur caisse, bouclier R32 à trois entrées d'air, lignes d'ouvrants, baguettes et jupes, feux fumés, deux sorties, antenne"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL']
    # --- vitrages
    cpatch(S,'glassw',GL,0,0,1.36,.70,1,0,.004,.012,pw=9,taper=.18,pitch=61,xtop=X_(1.59),pair=False,bez=GB,bw=.02,nr=72)
    cpatch(S,'glassr',GL,0,0,1.02,.40,-1,0,.004,.012,pw=7,taper=.06,pitch=34,xtop=X_(3.89),pair=False,bez=GB,bw=.02,nr=72)
    side_glass(S,'glassd',GL,[(1.50,.905),(2.50,.91),(2.50,1.295),(2.18,1.28),(1.93,1.245),(1.80,1.21)],r=.035,bez=GB,bw=.014)
    side_glass(S,'glassq',GL,[(2.63,.91),(3.43,.918),(3.45,.97),(3.33,1.15),(3.16,1.275),(2.63,1.295)],r=.05,bez=GB,bw=.014)
    side_glass(S,'trim',m['TR'],[(1.40,.905),(1.52,.905),(1.56,.95),(1.49,.985)],r=.01,proud=.006)
    # --- face avant
    cpatch(S,'bumper',PA,0,.39,1.22,.385,1,0,.004,.02,pw=10,pair=False)
    HP=[(-.5,0),(-.45,.20),(-.32,.34),(-.1,.45),(.2,.5),(.38,.42),(.47,.25),(.5,0),(.47,-.25),(.38,-.42),(.2,-.5),(-.1,-.47),(-.32,-.38),(-.45,-.22)]
    LG=M('lgl',(.62,.63,.65),1,.22)
    cpatch(S,'bezel',LG,.582,.668,.40,.172,1,22,.008,.03,poly=HP,pitch=14,bez=GB,bw=.008,nr=64)
    cpatch(S,'lamp',m['LH'],.69,.668,.116,.116,1,26,.014,.03,pw=2.,pitch=14,sub=(.02,.02,.98,.98),bez=GB,bw=.006)
    cpatch(S,'lamp',m['LH'],.50,.666,.092,.092,1,16,.014,.03,pw=2.,pitch=14,sub=(.02,.02,.98,.98),bez=GB,bw=.006)
    cpatch(S,'ind',m['LO'],.592,.655,.055,.055,1,20,.014,.01,pw=2.,pitch=14)
    cpatch(S,'grille',GB,0,.665,.75,.105,1,0,.012,.04,pw=8,pair=False,pitch=14)
    for z,h in((.697,.012),(.666,.02),(.634,.012)):cpatch(S,'bar',PA,0,z,.74,h,1,0,.022,.01,pw=8,pair=False,pitch=14)
    cpatch(S,'plate',m['PL'],0,.455,.52,.11,1,0,.016,.01,pw=14,pair=False)
    cpatch(S,'grille',GB,0,.30,.655,.165,1,0,.014,.05,poly=rpoly([(-.5,.5),(.5,.5),(.5,-.15),(.43,-.5),(-.43,-.5),(-.5,-.15)],.06),pair=False)
    cpatch(S,'grille',GB,.535,.30,.29,.165,1,16,.014,.05,poly=rpoly([(-.5,.5),(.5,.5),(.40,-.3),(.25,-.5),(-.5,-.5)],.06))
    seam_face(S,[(-.78,.585),(-.39,.59),(0,.592),(.39,.59),(.78,.585)],1)
    seam_face(S,[(-.40,.722),(0,.727),(.40,.722)],1)
    seam_top(S,[(.14,.40),(.30,.47),(.60,.56),(.95,.645),(1.24,.70)])
    # --- flancs
    seam_side(S,[(.16,.585),(.62,.585)])
    seam_side(S,[(3.655,.60),(4.07,.655)])
    cpatch(S,'ind',m['LO'],0,.75,.055,.028,1,90,.006,.01,pw=3,xat=X_(1.22))
    for sd in(1,-1):
        side_strip(S,'trim',X_(3.03),X_(1.36),.52,.04,sd,PA,.010)
        side_strip(S,'trim',X_(.50),X_(.13),.50,.04,sd,PA,.010)
        side_strip(S,'trim',X_(4.08),X_(3.77),.50,.04,sd,PA,.010)
        side_strip(S,'trim',xr+wr+.07,xf-wr-.07,.205,.10,sd,PA,.014)
    mirrors_all(S,m,X_(1.60),.965,PA)
    cpatch(S,'trim',GB,0,.785,.17,.05,1,90,.004,.01,pw=4,xat=X_(2.42))
    handles_all(S,m,[X_(2.42)],.79,PA,ln=.13)
    flap_fuel(S,X_(3.60),.82,-1,PA,r=.075)
    # --- arrière
    cpatch(S,'bumpr',PA,0,.44,1.20,.36,-1,0,.004,.02,pw=10,pair=False)
    cpatch(S,'tl',m['LT'],.725,.775,.29,.22,-1,14,.010,.02,poly=rpoly([(-.5,-.5),(-.44,.25),(-.34,.5),(.5,.5),(.5,-.5)],.03),sub=(.05,.2,.95,.8))
    cpatch(S,'bezel',GB,.735,.795,.25,.05,-1,14,.016,.01,pw=8)
    cpatch(S,'bezel',GB,.64,.70,.07,.05,-1,14,.016,.01,pw=8)
    side_glass(S,'tl',m['LT'],[(3.93,.885),(4.10,.885),(4.125,.665),(3.99,.665)],r=.02,proud=.008)
    seam_face(S,[(-.565,1.0),(-.565,.67),(-.52,.652),(.52,.652),(.565,.67),(.565,1.0)],-1)
    plate_rear(S,m,.745,.52,.11)
    xs=surf(S,0,.83,-1)
    if xs:box('handle',.03,.20,.03,(xs-.012,0,.83),m['TR'],.008,seg=1)
    cpatch(S,'tl',m['LT'],0,0,.24,.018,-1,0,.010,.01,pw=8,pitch=34,xtop=X_(3.80),pair=False)
    xs=surf(S,0,1.04,-1)
    if xs:rod('wip',(xs-.02,.02,1.02),(xs-.05,.34,1.08),.008,m['TR'],6)
    cpatch(S,'diff',GB,0,.275,.60,.07,-1,0,.014,.03,pw=6,pair=False)
    cpatch(S,'diff',GB,.42,.295,.16,.12,-1,0,.014,.03,pw=3)
    z=rtop(S,X_(3.74),0)
    if z:box('spoiler',.13,1.04,.024,(X_(3.775),0,z-.022),PA,.008,(0,math.radians(-11),0),seg=1)
    z=rtop(S,X_(3.55),0)
    if z:rod('ant',(X_(3.55),0,z-.01),(X_(3.55)-.17,0,z+.36),.005,m['TR'],6)
    wipers(S,m)
VBUMP=[(-.012,-.085),(.07,-.09),(.10,-.07),(.108,-.02),(.108,.03),(.10,.07),(.06,.085),(-.012,.08)]
def wg_x(S,m):
    """Volvo 240 break : gros pare-chocs noirs enveloppants, calandre droite noire à barre diagonale, grands phares rectangulaires et
    clignotants d'angle orange, antibrouillards sous le pare-chocs, baguettes de flanc, bas de caisse noirs, feux arrière verticaux"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.475,VBUMP,m['TR'],'f',stop=xf+wr+.10)
    bumper_swept(S,'bumpr',.50,VBUMP,m['TR'],'r',stop=xr-wr-.10)
    xs=surf(S,0,.475,1)
    if xs:plate(S,'plate',xs+.112,0,.47,1,.50,.11,m['PL'],m['TR'])
    # face avant
    cpatch(S,'grille',GB,0,.655,.66,.19,1,0,.014,.04,pw=14,pair=False,bez=m['TR'],bw=.018)
    for i in range(9):cpatch(S,'bar',m['TR'],-.28+i*.07,.655,.010,.17,1,0,.02,.01,pw=8,pair=False)
    cpatch(S,'bar',m['CH'],0,.655,.64,.022,1,0,.03,.01,pw=8,pair=False,slant=.27)
    cpatch(S,'lamp',m['LH'],.535,.655,.33,.185,1,0,.014,.03,pw=14,sub=(.22,.34,.78,.66),bez=m['CH'],bw=.012)
    cpatch(S,'ind',m['LO'],.745,.615,.085,.10,1,20,.014,.02,pw=10)
    cpatch(S,'lens',m['LH'],.745,.705,.085,.075,1,20,.014,.02,pw=10)
    cpatch(S,'ind',m['LO'],0,.615,.10,.10,1,90,.012,.02,pw=10,xat=X_(.19))
    cpatch(S,'lens',m['LH'],0,.705,.10,.075,1,90,.012,.02,pw=10,xat=X_(.19))
    cpatch(S,'lip',GB,0,.345,1.52,.09,1,0,.02,.03,pw=10,pair=False)
    cpatch(S,'lamp',m['LH'],.50,.345,.15,.065,1,0,.03,.02,pw=12,sub=(.25,.4,.75,.6),bez=m['TR'],bw=.01)
    # flancs
    zr=lambda x:.69+(.80-.69)*(L/2-.11-x)/4.58+.035
    for sd in(1,-1):
        side_strip(S,'trim',X_(4.58),X_(.24),.72,.035,sd,m['TR'],.008,zf=zr)
        side_strip(S,'trim',xr+wr+.09,xf-wr-.09,.31,.10,sd,m['TR'],.006)
        side_strip(S,'trim',X_(4.55),xr-wr-.09,.33,.08,sd,m['TR'],.006)
    cpatch(S,'ind',m['LO'],0,.655,.075,.035,1,90,.008,.01,pw=8,xat=X_(1.50))
    window_trim(S,m,0,m['TR'])
    x=cowl(S)-.20;mirrors_all(S,m,x,blt(S,x)+.07,m['TR'],1.05)
    handles_all(S,m,[X_(2.39),X_(3.20)],.835,m['TR'],ln=.12)
    flap_fuel(S,X_(4.12),.78,-1,m['PA'],r=.055)
    antenna(S,m,X_(4.36),-.60,1.44,.85)
    # arrière
    cpatch(S,'tl',m['LT'],.735,.745,.15,.30,-1,0,.012,.02,pw=14,sub=(.05,.1,.95,.9))
    cpatch(S,'ind',m['LO'],.735,.91,.15,.05,-1,0,.012,.02,pw=14)
    cpatch(S,'tl',m['LT'],0,.76,.09,.33,-1,90,.010,.02,pw=12,xat=X_(4.645))
    plate_rear(S,m,.72,.50,.11)
    xs=surf(S,0,.84,-1)
    if xs:box('handle',.03,.22,.035,(xs-.012,0,.84),m['TR'],.008,seg=1)
    xs=surf(S,0,1.02,-1)
    if xs:rod('wip',(xs-.02,.05,1.0),(xs-.05,.42,1.07),.008,m['TR'],6)
    wipers(S,m,2,None,.42)
LCB=[(-.012,-.145),(.115,-.15),(.14,-.13),(.145,-.08),(.145,.11),(.135,.14),(.105,.15),(-.012,.15)]
LCBR=[(-.012,-.11),(.06,-.115),(.08,-.095),(.085,-.06),(.085,.08),(.075,.105),(.05,.115),(-.012,.115)]
def x4_x(S,m):
    """Land Cruiser 76 (2023, AX) : vitrages au contour relevé, bandeau noir des optiques (phares ronds dans des boîtiers carrés, calandre
    à mailles en losange entre deux montants gris), bandeau à trois fentes, gros pare-chocs noirs à marche, clignotants d'angle, élargisseurs,
    snorkel, rétroviseurs à bras, gouttières, portes arrière battantes asymétriques à charnières apparentes, roue de secours sur la grande
    porte, feux arrière dans le pare-chocs, marchepieds, bavettes"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL']
    BP=M('bumpg',(.03,.031,.033),0,.6);GR=M('gplast',(.07,.072,.075),0,.55)
    # --- vitrages
    cpatch(S,'glassw',GL,0,0,1.42,.52,1,0,.004,.012,pw=10,taper=.03,pitch=27,xtop=X_(1.65),pair=False,bez=GB,bw=.025,nr=72)
    side_glass(S,'glassd',GL,[(1.605,1.315),(2.475,1.315),(2.475,1.79),(1.815,1.79)],r=.03,bez=GB,bw=.014)
    side_glass(S,'glassd',GL,[(2.565,1.32),(3.475,1.32),(3.475,1.79),(2.565,1.79)],r=.03,bez=GB,bw=.014)
    side_glass(S,'glassq',GL,[(3.525,1.33),(4.37,1.33),(4.25,1.79),(3.525,1.79)],r=.06,bez=GB,bw=.014)
    side_glass(S,'trim',GB,[(2.475,1.31),(2.565,1.31),(2.565,1.80),(2.475,1.80)],r=.01,proud=.005)
    for y,w in((.49,.62),(-.34,.88)):
        cpatch(S,'glassr',GL,y,1.595,w,.49,-1,0,.004,.012,poly=rpoly([(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)],.07),pair=False,bez=GB,bw=.02,nr=48)
    # --- face avant : bandeau noir pleine largeur, phares ronds, calandre à losanges, montants gris, casquette
    cpatch(S,'bezel',GB,0,.995,1.62,.29,1,0,.010,.03,pw=12,pair=False)
    cpatch(S,'grille',GB,0,1.0,1.04,.235,1,0,.018,.04,pw=14,pair=False)
    zc,hz,dy=1.0,.11,.12;xs=surf(S,0,zc,1)   # mailles en losange : diagonales continues découpées au cadre de la calandre
    if xs:
        for sg in(1,-1):
            for k in range(-6,7):
                ya,yb_=k*.12-dy,k*.12+dy;t0=max(0.,(-.5-ya)/(yb_-ya));t1=min(1.,(.5-ya)/(yb_-ya))
                if t1-t0<.1:continue
                z=lambda t:zc+sg*hz*(2*t-1)
                rod('bar',(xs+.022,ya+(yb_-ya)*t0,z(t0)),(xs+.022,ya+(yb_-ya)*t1,z(t1)),.006,GR,6)
    cpatch(S,'bar',GR,.56,.99,.05,.255,1,0,.026,.02,pw=8)
    cpatch(S,'bezel',GB,.68,.985,.25,.255,1,0,.014,.02,pw=7)
    lamp_round(S,m,.68,.98,.095,rim=.018,bez=m['CH'])
    for sd in(1,-1):   # boîtier carré profond autour du phare (le phare est en retrait)
        xs=surf(S,sd*.68,.98,1)
        if xs is None:continue
        xc=xs+.022
        for dz in(.13,-.13):box('bezel',.044,.28,.022,(xc,sd*.68,.98+dz),GB,.006,seg=1)
        for dy in(.13,-.13):box('bezel',.044,.022,.24,(xc,sd*(.68+dy),.98),GB,.006,seg=1)
    z0=rtop(S,X_(.53),0);z1=rtop(S,X_(.64),0)
    if z0 and z1:box('scoop',.02,.30,(z1-z0)*.6,(X_(.58)+.006,0,(z0+z1)/2),GB,.003,seg=1)
    cpatch(S,'gframe',GB,0,1.148,1.04,.03,1,0,.014,.02,pw=10,pair=False)
    for y,w in((0,.31),(.335,.30)):cpatch(S,'grille',GB,y,.825,w,.035,1,0,.006,.02,pw=10,pair=(y>0))
    cpatch(S,'ind',m['LO'],0,1.025,.15,.085,1,90,.026,.02,pw=6,xat=2.17)
    # --- pare-chocs avant noir à marche striée, fente basse, plaque
    xb=(surf(S,0,.65,1) or X_(.11))
    o=bumper_swept(S,'bumper',.65,LCB,BP,'f',stop=X_(.30));o.scale.y=.935/(.895+.145)   # retours latéraux dans la largeur hors tout (1,87 m)
    for k in range(8):box('bumper',.008,1.30,.006,(xb+.014+k*.016,0,.802),BP,.002,seg=1)
    xb+=.145
    box('grille',.02,1.10,.03,(xb-.004,0,.66),GB,.004,seg=1)
    plate(S,'plate',xb+.004,0,.575,1,.33,.165,m['PL'],m['TR'])
    for sd in(1,-1):box('grille',.03,.06,.09,(xb-.03,sd*.86,.65),GB,.006,seg=1)
    # --- arrière : portes battantes asymétriques (petite à gauche, grande à droite), charnières, poignée, plaque, roue de secours
    seam_face(S,[(.125,.74),(.125,1.885)],-1)
    seam_face(S,[(-.82,1.885),(.82,1.885)],-1)
    for sd in(1,-1):seam_face(S,[(sd*.835,.74),(sd*.835,1.885)],-1)
    for y in(.80,-.80):
        for z in(1.62,.98):
            xs=surf(S,y,z,-1)
            if xs:box('hinge',.035,.06,.12,(xs-.012,y,z),GB,.008,seg=1)
    xs=surf(S,.40,1.25,-1)
    if xs:box('handle',.03,.15,.035,(xs-.014,.40,1.25),m['CH'],.008,seg=1)
    plate_rear(S,m,.90,.33,.165,y=.46)
    xs=surf(S,.46,1.02,-1)
    if xs:box('bezel',.03,.36,.05,(xs-.012,.46,1.02),GB,.008,seg=1)
    xs=surf(S,-.36,1.03,-1)
    if xs:
        xc=xs-.19-S['ww']/2
        cyl('spare',wr*.97,S['ww']*.9,(xc,-.36,1.03),(0,math.pi/2,0),m['RB'],28,.04,2)
        cyl('sparec',wr*.62,S['ww']*.95,(xc-.005,-.36,1.03),(0,math.pi/2,0),GB,24,.02,2)
        box('sparec',.19,.22,.22,(xs-.095,-.36,1.03),GB,.02,seg=1)
    z=rtop(S,-1.76,0)
    if z:
        box('tl',.10,.62,.05,(-1.77,0,z+.005),GB,.01,seg=1);box('tl',.012,.56,.03,(-1.821,0,z+.005),m['LT'],0)
    # --- pare-chocs arrière noir, feux dans les coins (orange à l'extérieur, rouge, recul blanc)
    o=bumper_swept(S,'bumpr',.63,LCBR,BP,'r',stop=-1.62,xc=.6);o.scale.y=.935/(.895+.085)
    xb=(surf(S,0,.70,-1) or X_(4.445))-.085
    for sd in(1,-1):
        box('bezel',.02,.40,.13,(xb+.004,sd*.67,.625),GB,.006,seg=1)
        box('ind',.02,.10,.09,(xb-.003,sd*.80,.625),m['LO'],0)
        box('tl',.02,.16,.09,(xb-.003,sd*.67,.625),m['LT'],0)
        box('rev',.02,.07,.09,(xb-.003,sd*.555,.625),m['LH'],0)
    box('bumpr',.03,.60,.05,(xb-.004,0,.55),GB,.006,seg=1)
    # --- flancs
    flares_all(S,m,BP,sc=1.5)
    for sd in(1,-1):
        box('step',1.77,.15,.035,(.21,sd*.86,.49),GB,.01,seg=1);box('step',1.77,.012,.03,(.21,sd*.937,.49),m['CH'],.004,seg=1)
        y=rside(S,-.7,1.80,sd)
        if y:box('drip',2.40,.02,.018,(-.58,sd*(y+.012),1.845),PA,.006,seg=1)
        y=rside(S,.76,1.55,sd)
        if y:rod('drip',(.885,sd*(y+.01),1.29),(.632,sd*(y+.01),1.845),.009,PA,8)
        # rétroviseur à bras
        x=.79;yb=rside(S,.80,1.28,sd) or .87
        box('arm',.10,.02,.06,(x,sd*(yb+.006),1.27),GB,.008,seg=1)
        rod('arm',(x,sd*(yb+.01),1.28),(x-.01,sd*(yb+.15),1.34),.013,GB,8)
        box('mir',.075,.16,.24,(x-.02,sd*(yb+.18),1.40),GB,.03,seg=2);box('mir',.01,.13,.20,(x-.062,sd*(yb+.18),1.40),m['DK'],0)
    cpatch(S,'ind',m['LO'],0,.99,.06,.03,1,90,.008,.01,pw=4,xat=1.19)
    handles_all(S,m,[.14,-.825],1.125,m['CH'],ln=.15)
    cpatch(S,'louvre',GB,0,1.17,.22,.065,1,90,.006,.02,pw=10,xat=-1.615)
    flap_fuel(S,-1.55,1.0,-1,PA,r=.08)
    seam_top(S,[(.10,.80),(1.47,.80)]);seam_top(S,[(1.47,0),(1.47,.80)])
    # --- snorkel (côté droit) : conduit sur l'aile puis le long du montant de pare-brise, tête tournée vers l'avant
    ya=(rside(S,.76,1.60,-1) or .82)+.05;yf_=(rside(S,1.05,1.15,-1) or .895)+.045
    P=[(1.14,yf_,1.02),(1.0,yf_,1.24),(.90,ya+.02,1.34),(.64,ya,1.88)]
    for a,b in zip(P[:-1],P[1:]):rod('snork',(a[0],-a[1],a[2]),(b[0],-b[1],b[2]),.045,m['DK'],12)
    for p in P[1:-1]:bpy.ops.mesh.primitive_uv_sphere_add(radius=.045,location=(p[0],-p[1],p[2]),segments=10,ring_count=5);o=bpy.context.object;o.name='snork';o.data.materials.append(m['DK'])
    box('snorkh',.18,.11,.13,(.68,-ya,1.93),m['DK'],.03,seg=2)
    wipers(S,m,2,None,.45)
    mudflaps(S,m,xf-wr-.06,sz=(.30,.34),zc=.42,dy=.17)
    mudflaps(S,m,xr-wr-.08,sz=(.30,.36),zc=.40,dy=.17)
def _resamp(pts,n):
    P=np.array(pts,float);sl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);t=np.linspace(0,sl[-1],n)
    return np.stack([np.interp(t,sl,P[:,0]),np.interp(t,sl,P[:,1])],1)
def flare_jl(S,name,outer,inner,mat,yo=None,yb=.80,n=26,th=.022):
    """élargisseur d'aile (Wrangler) : bande entre le bord haut outer et le bord de passage inner [(d,z)] (de l'avant vers l'arrière),
    dessus en pente douce du flanc (yb) jusqu'à la face extérieure (yo), lèvre arrondie ; les deux côtés"""
    L=S['L'];yo=yo or S['W']/2;O=_resamp(outer,n);I=_resamp(inner,n)
    for sd in(1,-1):
        rings=[]
        for o,p in zip(O,I):
            e=o-p;e=e/max(1e-9,np.linalg.norm(e))
            sec=[(o,yb),(o+e*.004,yo-.03),(o-e*.012,yo-.002),(p+e*.012,yo-.002),(p+e*.002,yo-.022),(p+e*.03,yb-.02)]
            rings.append([(L/2-q[0],sd*y,q[1]) for q,y in sec])
        loft_rings(name,rings,mat)
def prism_z(name,poly,z0,z1,mat,smooth=False,bev=.012):
    """prisme : polygone (x,y) extrudé en z de z0 à z1"""
    n=len(poly);V=[(x,y,z0) for x,y in poly]+[(x,y,z1) for x,y in poly];F=[]
    for i in range(n):j=(i+1)%n;F.append((i,j,n+j,n+i))
    F.append(tuple(range(n-1,-1,-1)));F.append(tuple(n+i for i in range(n)))
    o=solid(name,V,F,mat,smooth)
    if bev>0:
        bv=o.modifiers.new('bev','BEVEL');bv.width=bev;bv.segments=2;bv.limit_method='ANGLE'
        bpy.context.view_layer.objects.active=o
        with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='bev')
    return o
def prism_x(name,poly,x0,x1,mat,smooth=False,bev=.008):
    """prisme : polygone (y,z) extrudé en x de x0 (arrière) à x1 (face avant), arêtes adoucies de bev"""
    n=len(poly);V=[(x0,y,z) for y,z in poly]+[(x1,y,z) for y,z in poly];F=[]
    for i in range(n):j=(i+1)%n;F.append((i,j,n+j,n+i))
    F.append(tuple(range(n-1,-1,-1)));F.append(tuple(n+i for i in range(n)))
    o=solid(name,V,F,mat,smooth)
    if bev>0:
        bv=o.modifiers.new('bev','BEVEL');bv.width=bev;bv.segments=2;bv.limit_method='ANGLE'
        bpy.context.view_layer.objects.active=o
        with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='bev')
    return o
def jp_x(S,m):
    """Wrangler Rubicon JL (2018-2023), sans marque : élargisseurs hauts relevés sur photo, calandre à sept fentes verticales entre
    deux phares ronds, pare-chocs acier à embouts biseautés, crochets rouges et antibrouillards, charnières de portes apparentes,
    hardtop noir, pare-brise plat à cadre couleur caisse, bas de caisse (rock rails), arceau, roue de secours sur le hayon,
    feux arrière carrés en saillie, échappement à droite sous le pare-chocs"""
    mm_(m);L=S['L'];W=S['W'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    FL=M('flarem',(.035,.035,.037),0,.75);GM=M('gunm',(.22,.22,.23),.8,.35);HW=W/2
    up=lambda P:[(d,z+.03*min(1,max(0,(z-.6)/.3))) for d,z in P]
    # --- élargisseurs (avant relevé de 3 cm sur la planche c2)
    flare_jl(S,'flare',up([(.378,1.030),(.50,1.07),(.661,1.091),(.90,1.085),(1.091,1.065),(1.194,.979),(1.298,.910),(1.471,.592)]),
                       up([(.378,.927),(.50,.975),(.610,1.004),(.919,1.013),(1.05,.985),(1.126,.927),(1.213,.772),(1.298,.592)]),FL,yb=.78)
    flare_jl(S,'flare',[(2.635,.622),(2.738,.897),(2.858,1.008),(3.031,1.075),(3.323,1.075),(3.461,1.017),(3.599,.863),(3.702,.725)],
                       [(2.790,.743),(2.928,.914),(3.151,.966),(3.409,.897),(3.529,.743),(3.650,.656)],FL,yb=.78)
    for sd in(1,-1):
        box('ind',.05,.012,.022,(X_(1.13),sd*(HW-.004),1.005),m['LO'],.004,seg=1)            # feu de position latéral sur l'élargisseur
        box('ind',.012,.16,.03,(X_(.381),sd*.80,.985),m['LO'],.004,seg=1)                    # clignotant en bout d'élargisseur
    # --- face avant : calandre à sept fentes, phares ronds
    for i in range(-3,4):cpatch(S,'grille',GB,i*.108,.968,.078,.333,1,0,.006,.03,pw=10,pair=False,bez=GM,bw=.009)
    cpatch(S,'lamp',m['LH'],.465,1.03,.17,.17,1,0,.012,.03,pw=2,sub=(.02,.02,.98,.98),bez=GM,bw=.016)
    seam_face(S,[(-.60,1.165),(0,1.168),(.60,1.165)],1)
    # --- pare-chocs avant acier : barre centrale, embouts biseautés, crochets rouges, antibrouillards
    Q=[(.02,.56),(.09,.76),(.20,.90),(.30,.925),(.36,.86),(.36,-.86),(.30,-.925),(.20,-.90),(.09,-.76),(.02,-.56)]
    prism_z('bumper',[(X_(d),y) for d,y in Q],.552,.752,TR)
    for sd in(1,-1):
        box('bumper',.05,.022,.075,(X_(.02)+.02,sd*.38,.655),m['RD'],.008,seg=1);box('bumper',.05,.022,.075,(X_(.02)+.02,sd*.44,.655),m['RD'],.008,seg=1)
        rod('bumper',(X_(.02)+.045,sd*.375,.655),(X_(.02)+.045,sd*.445,.655),.012,m['RD'],8)
        lens_round('lamp',X_(.135)+.01,sd*.80,.652,.042,.02,m['LH'],1,16);ring_tube('bezel',X_(.135)+.006,sd*.80,.652,.042,.012,GM,1,16,.02)
    box('bumper',.30,1.0,.04,(X_(.25),0,.52),TR,.01,seg=1)                                   # tôle de protection sous la barre
    # --- capot : lignes d'ouvrant, aérations, verrous
    seam_side(S,[(.42,1.088),(.504,1.094),(1.392,1.141)])
    for sd in(1,-1):
        cpatch(S,'grille',GB,sd*.33,0,.07,.28,1,0,.006,.02,pw=6,pitch=89,xtop=X_(1.02),pair=False,bez=TR,bw=.012)
        y=rside(S,X_(1.40),1.17,sd)
        if y:box('trim',.05,.03,.07,(X_(1.40),sd*(y+.012),1.17),TR,.008,seg=1)
    # --- montants, vitrages (hardtop noir : blackpillars + vinyl ; montants de pare-brise couleur caisse)
    side_glass(S,'trim',PA,[(1.645,1.29),(1.70,1.29),(1.975,1.775),(1.93,1.775)],r=.01,proud=.003)
    side_glass(S,'glassd',GL,[(1.846,1.285),(2.002,1.693),(2.515,1.693),(2.515,1.302)],r=.03,bez=GB,bw=.012)
    side_glass(S,'glassq',GL,[(2.69,1.328),(2.69,1.72),(3.62,1.72),(3.655,1.62),(3.655,1.328)],r=.04,bez=GB,bw=.012)
    cpatch(S,'glassw',GL,0,0,1.40,.44,1,0,.004,.012,pw=10,pitch=33,xtop=X_(1.81),pair=False,bez=GB,bw=.02,nr=72)
    cpatch(S,'glassr',GL,0,1.51,1.29,.44,-1,0,.004,.012,pw=10,pair=False,bez=GB,bw=.016,nr=72)
    wipers(S,m,2,X_(1.62),.52)
    # --- flancs : charnières, poignée, rétroviseur, aération d'aile, trappe, antenne, bas de caisse
    for z in(1.113,.819):
        for sd in(1,-1):
            y=rside(S,X_(1.754),z,sd)
            if y:box('trim',.09,.024,.06,(X_(1.754),sd*(y+.010),z),TR,.008,seg=1);cyl('trim',.012,.075,(X_(1.754)+.045,sd*(y+.016),z),(0,0,0),TR,8)
    handles_all(S,m,[X_(2.415)],1.106,TR,ln=.20)
    x=X_(1.936)
    for sd in(1,-1):
        yb=rside(S,X_(1.86),1.30,sd) or .82;mirror_unit(S,m,x,yb,1.377,sd,TR,1.6,.03)
    cpatch(S,'grille',GB,0,.99,.13,.12,1,90,.006,.02,poly=rpoly([(-.5,-.5),(.5,-.15),(.5,.5),(-.35,.5)],.02),xat=X_(1.253))
    flap_fuel(S,X_(3.647),1.077,1,TR,r=.08)
    antenna(S,m,X_(1.36),-.80,1.16,.80)
    for sd in(1,-1):
        box('step',1.25,.11,.12,(X_(1.955),sd*.815,.50),TR,.035,seg=3)
        for d in(1.50,2.40):box('step',.08,.10,.06,(X_(d),sd*.72,.54),TR,.01,seg=1)
    # --- arceau (visible par les vitres)
    for sd in(1,-1):
        rod('rollbar',(X_(2.60),sd*.72,1.05),(X_(2.62),sd*.66,1.74),.035,m['DK'],10)
        rod('rollbar',(X_(2.62),sd*.64,1.75),(X_(3.55),sd*.64,1.72),.035,m['DK'],10)
        rod('rollbar',(X_(3.55),sd*.66,1.72),(X_(3.65),sd*.72,1.10),.035,m['DK'],10)
    rod('rollbar',(X_(2.62),-.66,1.74),(X_(2.62),.66,1.74),.035,m['DK'],10)
    # --- arrière : feux carrés en saillie, hayon, pare-chocs, catadioptres, plaque, troisième feu, roue de secours, échappement
    for sd in(1,-1):
        box('bezel',.10,.20,.23,(X_(3.85),sd*.737,1.056),TR,.012,seg=1)
        lens_rect('tl',X_(3.90),sd*.737,1.056,.17,.20,.02,m['LT'],-1,(.05,.1,.95,.9),.006,.004)
    seam_face(S,[(.63,1.20),(.63,.68),(-.63,.68),(-.63,1.20)],-1)
    for z in(1.12,.78):
        xs=surf(S,-.66,z,-1)
        if xs:box('trim',.04,.09,.07,(xs-.015,-.66,z),TR,.008,seg=1)
    Q=[(3.80,.90),(3.88,.926),(3.968,.88),(3.968,-.88),(3.88,-.926),(3.80,-.90)]
    prism_z('bumpr',[(X_(d),y) for d,y in Q],.515,.745,TR)
    for sd in(1,-1):lens_rect('tl',X_(3.968),sd*.73,.625,.12,.09,.02,m['LT'],-1,(.05,.1,.95,.9),.004,.004)
    plate(S,'plate',X_(3.955)-.006,.42,.455,-1,.50,.11,m['PL'],TR)
    xs=X_(4.08);zs=1.10
    rs=S['wr']*.99;ws=S['ww']*.85;AL=M('alloyf',(.70,.71,.73),.35,.3);xb=xs-ws/2
    cyl('spare',rs,ws,(xs,0,zs),(0,math.pi/2,0),m['RB'],28,.04,2)
    cyl('sparec',.21,.02,(xb-.002,0,zs),(0,math.pi/2,0),M('pocket',(.045,.045,.05),0,.55),28)
    lathe('sparec',[(.17,0),(.214,0),(.214,.03),(.17,.03),(.17,0)],AL,(xb-.008,0,zs),'x',28)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2;ca,sa=math.cos(a),math.sin(a)
        rr=[(.056,.026),(.12,.03),(.155,.042),(.18,.058)];P=[(u,v) for u,v in rr]+[(u,-v) for u,v in reversed(rr)]
        V=[(xb-.006-e,ca*u-sa*v,zs+sa*u+ca*v) for e in(0,.03) for u,v in P];n=len(P)
        F=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n-1,-1,-1)),tuple(n+i for i in range(n))]
        solid('sparec',[(x,y,z) for x,y,z in V],F,AL,False)
    cyl('sparec',.07,.03,(xb-.012,0,zs),(0,math.pi/2,0),AL,20);cyl('sparec',.028,.035,(xb-.016,0,zs),(0,math.pi/2,0),M('capm',(.12,.12,.13),.6,.3),16)
    box('bumpr',.12,.30,.10,(X_(3.92),0,zs),TR,.01,seg=1)                                  # support de roue
    box('bumpr',.03,.05,.10,(X_(3.99),0,zs+.40),TR,.006,seg=1);lens_rect('tl',X_(4.01),0,zs+.455,.16,.035,.02,m['LT'],-1,None,.004,.004)
    exhaust(X_(3.78),-.50,.42,.035,.17,m['CH'],m['DK'])
RDB=[(-.012,-.20),(.022,-.205),(.036,-.185),(.040,-.12),(.040,.16),(.034,.19),(.016,.20),(-.012,.198)]
def rd_x(S,m):
    """Defender 110 (L663, 2020-2024), sans marque : vitrages relevés sur photo (montants noirs, montant de pare-brise couleur caisse), custode
    pleine (panneau couleur caisse coupé par la porte arrière), vitres alpines de pavillon, toit noir et barres basses, phares ronds à anneau de
    jour dans des boîtiers carrés, calandre noire en bandeau, bouclier à sabot alu et entrées latérales, ouïes de capot et d'aile, habillages noirs
    des passages de roue et des bas de caisse, poignées affleurantes, porte arrière latérale avec roue de secours, feux arrière carrés verticaux"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    FL=M('flarem',(.035,.035,.037),0,.75);AL=M('alu',(.62,.63,.64),.6,.35);DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6)
    # --- vitrages au contour exact (planche cam1), montant de pare-brise couleur caisse
    cpatch(S,'glassw',GL,0,0,1.46,.62,1,0,.004,.012,pw=10,pitch=46,xtop=X_(1.66),pair=False,bez=GB,bw=.022,nr=72)
    side_glass(S,'trim',PA,[(1.43,1.33),(1.585,1.33),(1.955,1.762),(1.85,1.762)],r=.012,proud=.003)
    side_glass(S,'glassd',GL,[(1.70,1.335),(2.50,1.335),(2.525,1.715),(1.99,1.715)],r=.03,bez=GB,bw=.012)
    side_glass(S,'glassd',GL,[(2.635,1.335),(3.255,1.335),(3.25,1.72),(2.635,1.72)],r=.03,bez=GB,bw=.012)
    side_glass(S,'glassq',GL,[(3.965,1.355),(4.465,1.355),(4.455,1.718),(3.965,1.718)],r=.035,bez=GB,bw=.012)
    side_glass(S,'trim',PA,[(3.51,1.372),(3.69,1.372),(3.69,1.716),(3.51,1.716)],r=.008,proud=.007)       # custode pleine (partie porte)
    side_glass(S,'trim',PA,[(3.705,1.372),(3.965,1.372),(3.965,1.716),(3.705,1.716)],r=.008,proud=.007)   # custode pleine (partie caisse)
    side_glass(S,'glassa',GL,[(3.30,1.842),(4.15,1.842),(4.15,1.868),(3.30,1.868)],r=.008,bez=GB,bw=.006)   # vitre alpine de pavillon
    wipers(S,m,2,X_(1.47),.56)
    # --- lignes d'ouvrants
    seam_top(S,[(.06,.62),(.10,.80),(.30,.86),(.98,.875),(1.40,.885)])                                # capot coquille
    seam_side(S,[(3.705,1.74),(3.70,1.30),(3.684,1.05),(3.645,.965),(3.60,.925)])                  # porte arrière (contourne l'arche)
    seam_face(S,[(-.79,.84),(-.79,1.79),(.79,1.79),(.79,.84),(-.79,.84)],-1)                        # porte arrière latérale
    # --- face avant : phares ronds à anneau de jour dans des boîtiers carrés, calandre en bandeau
    HB=rpoly([(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)],.2)
    cpatch(S,'bezel',GB,.80,.955,.38,.235,1,40,.010,.03,poly=HB,nr=48)                          # boîtier qui s'enroule sur l'angle
    cpatch(S,'lamp',m['LH'],.745,.955,.165,.165,1,22,.022,.03,pw=2,sub=(.02,.02,.98,.98),bez=DRL,bw=.018)   # projecteur rond et anneau de jour
    cpatch(S,'ind',m['LO'],.90,.90,.07,.03,1,50,.016,.01,pw=6)
    cpatch(S,'grille',GB,0,1.005,.82,.075,1,0,.010,.03,pw=10,pair=False,bez=TR,bw=.008)
    cpatch(S,'bar',AL,0,1.005,.78,.012,1,0,.016,.01,pw=8,pair=False)
    cpatch(S,'grille',GB,0,.905,.80,.026,1,0,.008,.02,pw=10,pair=False)
    # bouclier : partie basse noire en volume, sabot alu, entrées d'air et antibrouillards
    bp=bumper_swept(S,'bumper',.60,RDB,FL,'f',stop=X_(.40))
    cpatch(S,'grille',GB,0,.695,.90,.11,1,0,.008,.03,pw=10,pair=False,obj=bp)
    for i in range(3):cpatch(S,'bar',FL,0,.665+i*.03,.88,.008,1,0,.012,.01,pw=8,pair=False,obj=bp)
    cpatch(S,'skid',AL,0,.505,1.10,.20,1,0,.006,.02,pw=8,pair=False,obj=bp)
    cpatch(S,'grille',GB,0,.475,.80,.07,1,0,.012,.02,pw=8,pair=False,obj=bp)
    cpatch(S,'grille',GB,.70,.66,.22,.10,1,8,.008,.02,pw=8,obj=bp,bez=AL,bw=.012)
    cpatch(S,'lamp',m['LH'],.72,.66,.07,.035,1,8,.014,.02,pw=6,obj=bp,sub=(.25,.4,.75,.6))
    cpatch(S,'plate',m['PL'],0,.56,.52,.11,1,0,.014,.01,pw=14,pair=False,obj=bp)
    # --- capot : plateau central (hood_rd), ouïes de capot ; ouïe d'aile
    for sd in(1,-1):
        tpatch(S,'grille',GB,X_(1.30),X_(1.05),sd*.56,sd*.78,proud=.004,nx=5,ny=3,pair=False)
    side_glass(S,'vent',GB,[(1.321,1.193),(1.471,1.192),(1.464,.803),(1.345,.854)],r=.03,proud=.004,bez=TR,bw=.012)
    for k in range(6):side_glass(S,'vent',TR,[(1.33,1.15-k*.055),(1.46,1.15-k*.055),(1.46,1.162-k*.055),(1.33,1.162-k*.055)],r=.002,proud=.009)
    # --- habillages noirs : passages de roue, bas de caisse, coins de boucliers
    for xa in S['axles']:
        for sd in(1,-1):arch_trim(S,'flare',xa,sd,FL,[(-.012,-.004),(.018,-.004),(.034,.014),(.034,.07),(.018,.086),(-.012,.084)],1.,n=24,a0=-2,a1=182)
    for sd in(1,-1):
        side_strip(S,'trim',X_(3.38),X_(1.25),.45,.36,sd,FL,.012,.08)
        side_strip(S,'trim',X_(4.60),X_(4.33),.62,.30,sd,FL,.012,.06)
    # --- rétroviseurs noirs, poignées affleurantes couleur caisse, trappe à carburant
    for sd in(1,-1):
        yb=rside(S,X_(1.92),1.36,sd) or HW*.97;mirror_unit(S,m,X_(1.94),yb,1.43,sd,TR,1.85,.03)
    handles_all(S,m,[X_(2.41),X_(3.37)],1.122,PA,ln=.24)
    y=rside(S,X_(4.20),1.13,-1)
    if y:box('fuel',.15,.01,.13,(X_(4.20),-(y+.003),1.13),PA,.02,seg=2)
    # --- pavillon : barres de toit basses, antenne requin
    roof_rail(S,m,X_(4.42),X_(2.12),.80,TR,r=.016,lift=.026)
    z=rtop(S,X_(4.30),0)
    if z:box('ant',.17,.05,.075,(X_(4.30),0,z+.03),TR,.025,seg=2)
    # --- arrière : vitre de porte, montants noirs et feux carrés verticaux, pare-chocs à sabot, roue de secours
    cpatch(S,'glassr',GL,0,1.56,1.30,.40,-1,0,.004,.012,pw=10,pair=False,bez=GB,bw=.018,nr=72)
    cpatch(S,'trim',TR,.875,1.30,.10,.98,-1,25,.004,.012,pw=10)
    for sd in(1,-1):
        for z,h in((1.15,.11),(1.015,.11)):
            xs=surf(S,sd*.86,z,-1)
            if xs is not None:lens_rect('tl',xs,sd*.86,z,.08,h,.02,m['LT'],-1,(.05,.1,.95,.9),.004,.008)
        xs=surf(S,sd*.80,.905,-1)
        if xs is not None:lens_rect('ind',xs,sd*.80,.905,.04,.04,.02,m['LO'],-1,None,.003,.006)
    bq=bumper_swept(S,'bumpr',.66,RDB,FL,'r',stop=X_(4.32))
    cpatch(S,'skid',AL,0,.66,1.05,.17,-1,0,.006,.02,pw=8,pair=False,obj=bq)
    cpatch(S,'plate',m['PL'],0,.68,.52,.11,-1,0,.012,.01,pw=14,pair=False,obj=bq)
    cpatch(S,'tl',m['LT'],.74,.61,.12,.025,-1,15,.012,.01,pw=8,obj=bq)
    xs=surf(S,0,1.10,-1);zs=1.10
    if xs is not None:
        rs=S['wr']*.99;ws=S['ww']*.9;xb=xs-.07-ws
        box('sparec',.10,.22,.12,(xs-.05,0,zs),TR,.01,seg=1)                                       # support sur la porte
        cyl('spare',rs,ws,(xb+ws/2,0,zs),(0,math.pi/2,0),m['RB'],28,.04,2)
        cyl('sparec',rs*.64,.02,(xb-.002,0,zs),(0,math.pi/2,0),M('pocket',(.045,.045,.05),0,.55),28)
        lathe('sparec',[(rs*.58,0),(rs*.655,0),(rs*.655,.03),(rs*.58,.03),(rs*.58,0)],AL,(xb-.008,0,zs),'x',28)
        for k in range(5):
            a=2*math.pi*k/5+math.pi/2;ca,sa=math.cos(a),math.sin(a)
            rr=[(.05,.024),(.11,.022),(.18,.03),(.245,.045)];P=[(u,v) for u,v in rr]+[(u,-v) for u,v in reversed(rr)]
            V=[(xb-.006-e,ca*u-sa*v,zs+sa*u+ca*v) for e in(0,.03) for u,v in P];n=len(P)
            F=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n-1,-1,-1)),tuple(n+i for i in range(n))]
            solid('sparec',V,F,AL,False)
        cyl('sparec',.065,.03,(xb-.012,0,zs),(0,math.pi/2,0),AL,20);cyl('sparec',.03,.035,(xb-.016,0,zs),(0,math.pi/2,0),M('capm',(.12,.12,.13),.6,.3),16)
    xs=surf(S,0,1.70,-1)
    if xs is not None:lens_rect('tl',xs,0,1.80,.20,.018,.02,m['LT'],-1,None,.004,.006)          # troisième feu stop
    exhaust(X_(4.60),-.56,.34,.035,.10,m['CH'],m['DK'])
def pk_bed(S,m,d0=3.45,d1=5.14,zt=1.385,zf=.905,zu=.85,yo=.905,yi=.765,ypk=.66,ywi=.555):
    """benne du Hilux : coque en U lofée d'un seul tenant (flancs à rail arrondi, tête de benne, hayon, plancher, caissons de passages de roue,
    passage de roue arrière construit dans la forme, arrière arrondi en plan) ; objet 'body' (déformable). d0/d1 : tête et hayon (distance au nez),
    zt rail, zf plancher, yo/yi demi-largeurs extérieure/intérieure, ypk/ywi : paroi du passage de roue / du caisson"""
    L=S['L'];X_=lambda d:L/2-d;da=L/2-S['xr'];Ra,zat=S['arches'][-1][1],S['arches'][-1][2];PA,DK=m['PA'],m['DK']
    zl0=lambda d:.50+.10*float(sstep((d-3.62)/.95));zla=zl0(da);re_=.03;Rw,rmp,hw=.53,.12,.19;Lr,ke=.13,.86
    rnd=lambda s_:re_*(1-math.sqrt(max(0.,1-((re_-s_)/re_)**2))) if s_<re_ else 0.
    def ring(d,c):
        t=(d-da)/Ra;zc=zl0(d)
        if abs(t)<1:zc=max(zc,zla+(zat-zla)*math.sqrt(1-t*t))
        ha=zc-zl0(d);yb=(yo-.045)-((yo-.045)-ypk)*float(sstep(ha/.03));ztd=zt-rnd(d-d0)-rnd(d1-d)
        k=1. if d<=d1-Lr else ke+(1-ke)*(1-((d-(d1-Lr))/Lr)**2)**.5
        def yw(z):
            q=min(max((z-zc)/(ztd-zc),0.),1.);return yo-.03*(1-q)**2.2-.04*max(0.,(q-.8)/.2)**1.8
        zwt=zf+hw*float(sstep((Rw-abs(d-da))/rmp))
        P=[(0.,zu),(yb,zu),(yb,zc),(yb+(yo-.03-yb)*.6,zc)]
        for q in(0,.12,.3,.5,.72,.9):z=zc+q*(ztd-zc);P.append((yw(z),z))
        P+=[(yo-.058,ztd-.014),(yo-.078,ztd),(yi+.03,ztd),(yi+.01,ztd-.014*(1-c))]
        for y_,z_ in((yi,zwt),(ywi,zwt),(ywi,zf),(0.,zf)):P.append((y_,z_+c*(ztd-z_)))
        return [(y*k,z) for y,z in P]
    D=set()
    def add(*v):
        for d in v:
            if d0-1e-9<=d<=d1+1e-9:D.add(round(float(d),5))
    add(d0,d0+.003,d0+.009,d0+.018,d0+.03,d0+.09,d0+.0915,d1,d1-.003,d1-.009,d1-.018,d1-.03,d1-.0745,d1-.0755)
    add(*np.arange(d0+.14,d1-.10,.07 if not XQX else .045))
    add(*[da+Ra*math.sin(math.radians(t)) for t in(-84,-72,-60,-46,-32,-16,0,16,32,46,60,72,84)])
    add(da-Ra-.012,da+Ra+.012,da-Ra+.005,da+Ra-.005)
    for sg in(-1,1):add(da+sg*(Rw-rmp),da+sg*Rw)
    ds=sorted(D);cf=lambda d:1. if (d<=d0+.0905 or d>=d1-.0746) else 0.;R=[];CC=[]
    for d in ds:
        c=cf(d);P=ring(d,c);full=P+[(-y,z) for y,z in P[16:0:-1]];R.append([(X_(d),y,z) for y,z in full]);CC.append(c)
    M_=len(R[0]);V=np.array(R,float).reshape(-1,3);key=np.round(V/1e-5).astype(np.int64);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=np.asarray(inv).ravel();V2=V[first]
    def clean(f):
        g=[int(inv[v]) for v in f];h=[]
        for v in g:
            if not h or h[-1]!=v:h.append(v)
        if len(h)>1 and h[0]==h[-1]:h.pop()
        return h if len(h)>=3 and len(set(h))>=3 else None
    F=[];FM=[]
    for i in range(len(ds)-1):
        for j in range(M_):
            f=clean((i*M_+j,i*M_+(j+1)%M_,(i+1)*M_+(j+1)%M_,(i+1)*M_+j))
            if f is None:continue
            jj=j if j<=16 else 33-j;F.append(f);FM.append(0 if (3<=jj<=12) or (jj>=13 and CC[i]==1 and CC[i+1]==1) else 1)
    for i in(0,len(ds)-1):
        f=clean([i*M_+j for j in range(M_)])
        if f:F.append(f);FM.append(0)
    o=mesh_from('body',V2,F,[PA,DK],FM)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    es=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(50)]
    bmesh.ops.split_edges(bm,edges=es);bm.to_mesh(o.data);bm.free();o.data.update()
    for p in o.data.polygons:p.use_smooth=True
    if XQX and XQS>0:subdiv_body(o)
    return o
def pk_front(S,m):
    """face avant du Hilux restylé (sans marque) : pare-buffle en plastique anthracite (deux montants épais à liseré argent, bloc central), calandre
    hexagonale à barre chromée et lames, bandeau, fente et entrée d'air basse, sabot argent à plaque, lèvre de capot noire, antibrouillards dans les
    angles de la caisse et phares fins. Mesures en d depuis le nez (X_(d) = L/2-d), la caisse s'arrête à d=.20 ; plans relevés sur la photo 151 (centre : médaillon d=.09, plaque d=.07)"""
    L=S['L'];X_=lambda d:L/2-d;TR=m['TR'];CH=m['CH'];GB=M('grillebg',(.008,.008,.008),0,.6);SV=M('skidm',(.56,.57,.59),.6,.4);SK=M('skidf',(.105,.110,.125),.35,.5)
    BB=M('bullbar',(.04,.041,.047),0,.85)
    dU,dG,dB,dS,dL,dP=.092,.130,.124,.068,.085,.000    # faces avant : montants, bloc central, inserts de calandre, sabot, lèvre de capot, lèvre basse du sabot
    yi,yo=.470,.565                                 # montants : bord intérieur et extérieur
    def symp(h):return list(h)+[(-y,z) for y,z in h[::-1] if abs(y)>1e-9]
    def ell(name,cy,cz,a,b,d0,d1,mat,n=40,bev=.004):return prism_x(name,[(cy+a*math.cos(2*math.pi*i/n),cz+b*math.sin(2*math.pi*i/n)) for i in range(n)],X_(d0),X_(d1),mat,bev=bev)
    # -- pare-buffle : deux montants verticaux (plan en x,y), liseré argent sur l'arête extérieure, bloc central
    for sd in(1,-1):
        pl=[(X_(d),sd*y) for d,y in((.32,yi-.005),(dU+.006,yi),(dU,yi+.010),(dU,yo-.016),(dU+.008,yo-.004),(dU+.024,yo),(.21,yo+.07),(.32,yo+.07))]
        prism_z('bumper',pl,.455,1.04,BB,bev=.010)
    prism_x('bumper',symp([(0,1.04),(yo,1.04),(yo,.455),(0,.455)]),X_(.24),X_(dG),BB,bev=.008)
    # -- lèvre de capot noire
    prism_x('hlip',symp([(0,1.088),(.57,1.088),(.57,1.038),(0,1.038)]),X_(.24),X_(dL),BB,bev=.012)
    # nez de capot (couleur caisse) entre la lèvre et la face de caisse, dessus relevé sur la caisse
    ob=S['body'];ys=[-.60+.15*i for i in range(9)];zt=[]
    for y in ys:
        h=ob.ray_cast(Vector((X_(.215),y,3.)),Vector((0,0,-1)));zt.append(h[1].z if h[0] else 1.09)
    rg=[]
    for dd,dz in((.215,0.),(dL+.004,-.017)):
        rg.append([(X_(dd),y,z+dz) for y,z in zip(ys,zt)]+[(X_(dd),ys[-1],1.03),(X_(dd),ys[0],1.03)])
    loft_rings('hoodnose',rg,m['PA'])
    # -- calandre haute : ouverture hexagonale noire, cinq lames, barre chromée à bouts biseautés, médaillon ovale sans marque
    up=rpoly(symp([(0,1.015),(.375,1.015),(.430,.955),(.430,.885),(.414,.865),(0,.865)]),.012,3)
    prism_x('grille',up,X_(.24),X_(dB),GB,bev=.004)
    for z in(.885,.912,.939,.966,.993):
        hw=.375+(.430-.375)*min(1,max(0,(1.015-z)/.06))-.012
        prism_x('bar',[(-hw,z-.005),(hw,z-.005),(hw,z+.005),(-hw,z+.005)],X_(dB+.01),X_(dB-.012),BB,bev=.002)
    prism_x('gframe',[(-.375,1.044),(.375,1.044),(.456,.952),(.432,.932),(.368,1.018),(-.368,1.018),(-.432,.932),(-.456,.952)],X_(.24),X_(dB-.006),CH,bev=.004)
    ell('gframe',0,.972,.106,.074,dB+.01,dB-.026,CH);ell('grille',0,.972,.090,.058,dB+.01,dB-.032,GB,bev=.003)
    # -- fente sous la calandre, entrée d'air basse à lames
    prism_x('grille',rpoly([(-.38,.828),(.38,.828),(.38,.800),(-.38,.800)],.008,3),X_(.24),X_(dB),GB,bev=.003)
    lo=rpoly([(-.46,.778),(.46,.778),(.472,.672),(-.472,.672)],.02,3)
    prism_x('grille',lo,X_(.24),X_(dB),GB,bev=.004)
    for z in(.690,.715,.740,.765):
        hw=.46+(.472-.46)*(.778-z)/.106-.012
        prism_x('bar',[(-hw,z-.005),(hw,z-.005),(hw,z+.005),(-hw,z+.005)],X_(dB+.01),X_(dB-.012),BB,bev=.002)
    # -- sabot argent à ailes relevées, prises d'air, plaque
    sk=rpoly(symp([(0,.655),(.34,.655),(.41,.662),(.47,.745),(.47,.50),(.44,.43),(0,.43)]),.02,3)
    prism_x('skid',sk,X_(.20),X_(dS),SK,bev=.010)
    prism_x('skid',rpoly(symp([(0,.52),(.43,.52),(.46,.45),(.44,.43),(0,.43)]),.012,3),X_(.20),X_(dP),SK,bev=.008)       # lèvre basse en avant de la plaque
    for sd in(1,-1):prism_x('bezel',rpoly([(sd*.25,.62),(sd*.43,.62),(sd*.43,.53),(sd*.25,.53)],.012,3),X_(.20),X_(dS-.004),GB,bev=.003)
    plate(S,'plate',X_(dS)+.004,0,.588,1,.372,.134,m['PL'],TR)
    # -- antibrouillards : alvéole noire à liseré charbon dans l'angle de la caisse, petit phare rond
    cpatch(S,'bezel',GB,.815,.700,.21,.115,1,60,.010,.03,pw=5,bez=BB,bw=.012,snorm=True)
    cpatch(S,'lamp',m['LH'],.815,.708,.05,.05,1,60,.016,.02,pw=2,sub=(.02,.02,.98,.98),snorm=True)
    # -- phares fins : boîtier noir, lentille gris-bleu, bande diurne, projecteur, clignotant (contour relevé sur la photo 151, points (d,y,z) de la caisse)
    LENS=M('lenshl',(.17,.20,.25),0,.10)
    def hfit(yaw,pit,y,z,pts):
        a=math.radians(yaw);pc=math.radians(pit);d=Vector((math.cos(a)*math.cos(pc),math.sin(a)*math.cos(pc),math.sin(pc))).normalized()
        e1=Vector((0,0,1)).cross(d).normalized();e2=d.cross(e1).normalized();e2=e2 if e2.z>0 else -e2
        h=S['body'].ray_cast(Vector((9,y,z)),Vector((-1,0,0)));Pc=h[1]
        return [((Vector((X_(dd),yy,zz))-Pc).dot(e1),(Vector((X_(dd),yy,zz))-Pc).dot(e2)) for dd,yy,zz in pts]
    def hstrip(yaw,pit,y,z,A,B,w):
        (ua,va),(ub,vb)=hfit(yaw,pit,y,z,[A,B]);du,dv=ub-ua,vb-va;n=math.hypot(du,dv);nu,nv=-dv/n*w/2,du/n*w/2
        return [(ua+nu,va+nv),(ub+nu,vb+nv),(ub-nu,vb-nv),(ua-nu,va-nv)]
    def band(P,w):          # ruban de largeur w le long d'une polyligne (u,v), côté haut
        Q=[];R=[]
        for i,(u,v) in enumerate(P):
            a=P[max(i-1,0)];b=P[min(i+1,len(P)-1)];tu,tv=b[0]-a[0],b[1]-a[1];n=math.hypot(tu,tv) or 1.;nu,nv=-tv/n,tu/n
            if nv<0:nu,nv=-nu,-nv
            Q.append((u,v));R.append((u+nu*w,v+nv*w))
        return Q+R[::-1]
    def offs(P,m_):         # contour décalé vers l'extérieur de m_
        A=sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)));sg=1 if A>0 else -1;O=[]
        for i,(u,v) in enumerate(P):
            a=P[i-1];b=P[(i+1)%len(P)];tu,tv=b[0]-a[0],b[1]-a[1];n=math.hypot(tu,tv) or 1.;O.append((u+sg*tv/n*m_,v-sg*tu/n*m_))
        return O
    LB=[(.226,.592,.988),(.228,.632,.978),(.290,.745,.960),(.375,.800,.960),(.527,.859,.964),(.572,.871,.978)]
    LO_=[(.612,.875,1.002),(.645,.871,1.053),(.690,.852,1.092)]
    LT=[(.661,.833,1.121),(.589,.813,1.116),(.512,.775,1.110),(.432,.742,1.102),(.352,.710,1.092),(.273,.678,1.078),(.236,.640,1.066),(.228,.598,1.058)]
    YC,ZC=.74,1.03;yaw,pit=55.,30.
    HP=rpoly(hfit(yaw,pit,YC,ZC,LB+LO_+LT),.014,3)
    cpatch(S,'bezel',GB,YC,ZC,1,1,1,yaw,.010,.02,pitch=pit,poly=offs(HP,.012),nr=72,snorm=True)
    cpatch(S,'lens',LENS,YC,ZC,1,1,1,yaw,.016,.02,pitch=pit,poly=HP,nr=96,snorm=True)
    cstrip(S,'bezel',GB,YC,ZC,yaw,pit,hfit(yaw,pit,YC,ZC,LB[1:]),.022,.024)                                                        # menton noir
    cstrip(S,'bezel',GB,YC,ZC,yaw,pit,hfit(yaw,pit,YC,ZC,LT[::-1]),-.012,.024)                                                    # sourcil
    cstrip(S,'lamp',m['LH'],YC,ZC,yaw,pit,hfit(yaw,pit,YC,ZC,[(.234,.630,1.017),(.290,.705,1.023),(.350,.778,1.028)]),.016,.026,both=True,uvsub=(.44,.643,.52,.654))
    yw,pt=70.,10.
    cpatch(S,'bezel',GB,.835,1.030,.235,.100,1,yw,.019,.02,pitch=pt,pw=2.8,snorm=True)                                              # fond du projecteur
    cpatch(S,'bezel',CH,.829,1.022,.074,.074,1,yw,.025,.02,pitch=pt,pw=2,snorm=True)
    cpatch(S,'bezel',GB,.829,1.022,.058,.058,1,yw,.029,.02,pitch=pt,pw=2,snorm=True)
    cpatch(S,'lamp',m['LH'],.829,1.022,.044,.044,1,yw,.033,.02,pitch=pt,pw=2,sub=(.02,.02,.98,.98),snorm=True)
    cpatch(S,'bezel',GB,.870,1.036,.09,.07,1,yw,.026,.02,pitch=pt,pw=2.4,snorm=True)
    cpatch(S,'ind',m['LO'],.861,.982,.075,.018,1,yw,.026,.01,pitch=pt,pw=8,snorm=True)
def pk_x(S,m):
    """Hilux double cabine (restylée 2020-2024), sans marque : calandre trapézoïdale à cadre chrome, phares fins, capot à bossage, pare-chocs à
    antibrouillards, élargisseurs, cabine 4 portes (montants noirs, vitrages au contour relevé sur photo), séparation cabine/benne, benne en coque
    (ranchers, hayon à poignée centrale), feux arrière verticaux, pare-chocs arrière acier à marchepied, attelage, marchepieds latéraux, jantes tout-terrain"""
    mm_(m);L=S['L'];W=S['W'];xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];TR=m['TR'];DK=m['DK'];CH=m['CH'];GL=m['GL'];HW=W/2
    GB=M('grillebg',(.008,.008,.008),0,.6);FL=M('flarem',(.035,.035,.037),0,.75);SV=M('skidm',(.56,.57,.59),.6,.4)
    cab=S['body'];bed=pk_bed(S,m)
    # --- vitrages (contours relevés sur la photo de profil) et montants noirs
    cpatch(S,'glassw',GL,0,0,1.36,.78,1,0,.004,.012,pw=10,taper=.12,pitch=59,xtop=X_(1.635),pair=False,bez=GB,bw=.02,nr=72)
    side_glass(S,'glassd',GL,[(1.572,1.35),(1.61,1.40),(1.66,1.46),(1.736,1.524),(1.83,1.595),(1.92,1.655),(2.06,1.70),(2.15,1.72),(2.298,1.718),(2.286,1.309)],r=.025,bez=GB,bw=.012)
    side_glass(S,'glassd',GL,[(2.523,1.329),(2.48,1.734),(2.985,1.737),(2.955,1.358)],r=.025,bez=GB,bw=.012)
    side_glass(S,'glassq',GL,[(2.985,1.36),(3.0,1.737),(3.04,1.74),(3.12,1.66),(3.175,1.58),(3.14,1.46),(3.105,1.372)],r=.02,bez=GB,bw=.010)
    cpatch(S,'glassr',GL,0,1.575,1.08,.33,-1,0,.004,.012,pw=10,pair=False,bez=GB,bw=.016,nr=72)
    wipers(S,m,2,X_(1.36),.55)
    # --- face avant : pare-buffle en plastique, calandre, sabot, antibrouillards, phares
    pk_front(S,m)
    # --- capot : lignes d'ouvrant
    seam_top(S,[(.30,.60),(.60,.76),(1.00,.81),(1.40,.80)])
    # --- flancs : portes, poignées chromées, rétroviseurs, antenne
    seam_side(S,[(1.335,.56),(1.364,.768),(1.443,1.259),(1.455,1.32)]);seam_side(S,[(1.335,.56),(2.515,.56)]);seam_side(S,[(2.515,.56),(2.501,.70),(2.434,1.316)])
    seam_side(S,[(2.515,.56),(3.37,.56)]);seam_side(S,[(3.37,.56),(3.37,1.33)])
    handles_all(S,m,[X_(2.30),X_(3.18)],1.17,CH,ln=.20)
    for sd in(1,-1):
        yb=rside(S,X_(1.82),1.33,sd) or .85
        rings=[]
        for dx,sy,sz in((0,.62,.62),(.22,.92,.92),(.50,1.,1.),(.80,.92,.9),(1.,.62,.68)):
            r_=[]
            for i in range(12):
                t=2*math.pi*i/12;ct,st=math.cos(t),math.sin(t);r_.append((X_(1.82)+dx*.28,sd*(yb+.04+.09+.09*sy*np.sign(ct)*abs(ct)**.8),1.36+.07*sz*np.sign(st)*abs(st)**.8))
            rings.append(r_)
        loft_rings('mir',rings,CH)
        box('mir',.01,.15,.10,(X_(1.82)-.004,sd*(yb+.13),1.36),DK,0,seg=1)
        box('arm',.09,.10,.02,(X_(1.80),sd*(yb+.045),1.30),TR,.006,seg=1)
    rtz=rtop(S,X_(2.05),.42)
    if rtz:antenna(S,m,X_(2.05),.42,rtz,.27)
    # --- élargisseurs d'ailes (bande noire sur le contour des passages de roue)
    def fl(dc,R,zb,zat_,w0,w1,f0=.10,f1=.90,n=24):
        h=zat_-zb;I=[];O=[]
        for k in range(n+1):
            ph=math.pi*(f0+(f1-f0)*k/n);cx,sx=math.cos(ph),math.sin(ph);p=(dc-R*cx,zb+h*sx);nn=np.array((-cx/R,sx/h));nn=nn/np.linalg.norm(nn);w=w0+(w1-w0)*sx
            I.append(p);O.append((p[0]+nn[0]*w,p[1]+nn[1]*w))
        return O,I
    da_f=L/2-xf;da_r=L/2-xr
    O,I=fl(da_f,S['arches'][0][1],float(S['H'].bot(xf)),S['arches'][0][2],.02,.05);flare_jl(S,'flare',O,I,FL,yo=HW,yb=.885)
    S['body']=bed;zbr=.546
    O,I=fl(da_r,S['arches'][1][1],zbr,S['arches'][1][2],.02,.05);flare_jl(S,'flare',O,I,FL,yo=HW,yb=.885);S['body']=cab
    for sd in(1,-1):
        box('ind',.05,.012,.022,(X_(da_f),sd*(HW-.004),S['arches'][0][2]+.06),m['LO'],.004,seg=1)   # répétiteur sur l'élargisseur
        for d in(1.50,3.36):box('step',.10,.08,.06,(X_(d),sd*.74,.36),TR,.01,seg=1)
        box('step',1.96,.12,.10,(X_(2.44),sd*.82,.395),TR,.03,seg=3)                              # marchepied latéral
    # --- séparation cabine / benne et benne : trappe, ranchers, crochets, hayon, feux, pare-chocs, attelage
    box('trim',.035,1.74,.78,(X_(3.435),0,.99),DK,.004,seg=1)
    S['body']=bed
    seam_side(S,rpoly([(3.62,1.02),(3.88,1.02),(3.88,1.20),(3.62,1.20)],.03),closed=True,sides=(1,))
    for sd in(1,-1):
        for d in(3.60,5.03):box('trim',.05,.055,.010,(X_(d),sd*.815,1.384),DK,.004,seg=1)
        for d in(3.75,4.95):box('trim',.03,.02,.05,(X_(d),sd*.752,1.20),DK,.006,seg=1)
    seam_face(S,[(.70,1.33),(.70,.80),(-.70,.80),(-.70,1.33)],-1)
    cpatch(S,'handle',TR,0,1.20,.52,.30,-1,0,.012,.03,pw=6,pair=False,poly=rpoly([(-.5,.5),(.5,.5),(.45,0),(.36,-.5),(-.36,-.5),(-.45,0)],.06))
    cpatch(S,'tl',m['LT'],0,1.335,.44,.022,-1,0,.016,.01,pw=8,pair=False)
    cpatch(S,'tl',m['LT'],.80,1.055,.20,.37,-1,24,.014,.02,poly=rpoly([(-.38,.5),(.5,.5),(.5,-.18),(.18,-.5),(-.5,-.30)],.05),sub=(.05,.1,.95,.9),bez=GB,bw=.008)
    side_glass(S,'tl',m['LT'],[(4.99,1.23),(5.12,1.23),(5.12,.89),(4.93,.89)],r=.02,proud=.008)
    S['body']=cab
    zb_,zt_=.56,.80                                                           # pare-chocs : deux blocs d'angle et un caisson central en retrait (plaque)
    HB=[(4.93,.905),(5.05,.917),(5.13,.905),(5.17,.865),(5.185,.80),(5.185,.52),(5.165,.46),(5.11,.40),(5.04,.36)]
    Q=HB+[(d,-y) for d,y in HB[::-1]]
    prism_z('bumpr',[(X_(d),y) for d,y in Q],zb_,zt_,SV)
    for sd in(1,-1):box('bumpr',.13,.50,.012,(X_(5.115),sd*.66,zt_+.004),TR,.004,seg=1)   # tablettes antidérapantes des blocs d'angle
    box('bumpr',.15,.76,.012,(X_(5.115),0,.575),TR,.004,seg=1)                         # marchepied central
    plate(S,'plate',X_(5.04)-.004,0,.66,-1,.372,.134,m['PL'],TR)
    box('bumpr',.44,.09,.07,(X_(5.09),0,.46),TR,.01,seg=1)                          # attelage : tube récepteur (jusqu'à la longueur hors tout), tige et boule
    cyl('bumpr',.014,.07,(X_(5.275),0,.53),(0,0,0),CH,12);cyl('bumpr',.027,.05,(X_(5.275),0,.575),(0,0,0),CH,16)
    mudflaps(S,m,xr-wr-.035,(.30,.38),.38,.195)
# ---------------------------------------------------------------- camions et autocar
def prism_y(name,poly,y0,y1,mat,smooth=False):
    """prisme : polygone (x,z) extrudé en y de y0 à y1"""
    n=len(poly);V=[(x,y0,z) for x,z in poly]+[(x,y1,z) for x,z in poly];F=[]
    for i in range(n):j=(i+1)%n;F.append((i,j,n+j,n+i))
    F.append(tuple(range(n-1,-1,-1)));F.append(tuple(n+i for i in range(n)))
    return solid(name,V,F,mat,smooth)
def mudguard(S,m,x,sd,w=None,th=.035,a0=8,a1=172):
    R=S['wr']+.07;w=w or S['ww']+.16;P=[];A=[];B=[]
    for k in range(14):
        a=math.radians(a0+(a1-a0)*k/13);P.append((x+R*math.cos(a),sd*S['wy'],S['wr']+R*math.sin(a)));A.append((0,1,0));B.append((math.cos(a),0,math.sin(a)))
    return sweepf('guard',P,A,B,[(-w/2,0),(w/2,0),(w/2,th),(-w/2,th)],m['DK'])
def chassis(S,m,x0,x1,z):
    for sd in(1,-1):box('rail',x1-x0,.12,.25,((x0+x1)/2,sd*.45,z),m['DK'],.01,seg=1)
    for x in S['axles'][1:]:
        for sd in(1,-1):mudguard(S,m,x,sd)
def cargo_box(S,m,x0,x1,z0,z1,mat,ribs=True):
    W=S['W']+.06;box('cargo',x1-x0,W,z1-z0,((x0+x1)/2,0,(z0+z1)/2),mat,.05,seg=2)
    if ribs:
        for k in range(int((x1-x0)/.6)):box('rib',.05,W+.02,z1-z0-.1,(x0+.3+k*.6,0,(z0+z1)/2),mat,.01,seg=1)
def truck_front(S,m,zl,zg,zb,bump_mat,grille_frame=None,wx=3.0):
    """face avant de camion : optiques, calandre, pare-chocs enveloppant, essuie-glaces, rétroviseurs"""
    lamp_rect(S,m,.85,zl,.30,.18,1,.03,'lamp',m['LH'],.012)
    grille_box(S,m,zg,1.3,.30,n=4,frame=grille_frame or m['TR'],bars=grille_frame or m['TR'])
    bumper_swept(S,'bumper',zb,PLAS_T,bump_mat,'f',stop=wx)
def big_mirrors(S,m,x,z,mat,sz=1.9):
    for sd in(1,-1):
        yb=rside(S,x,z-.1,sd) or S['W']/2;mirror_unit(S,m,x,yb,z,sd,mat,sz,.12)
def rim_trk(x,y,r,wd,side,r0,dark,rear=False,n=6,alu=False):
    """jante de porteur : voile embouti (acier gris 17,5 pouces, 6 goujons, 6 trous ovales d'aération) ou, avec alu=True, jante aluminium polie
    22,5 pouces à 10 goujons et 10 trous de préhension ; moyeu (avant : cache bombé ; arrière : flasque de pont saillant)"""
    ST=M('alupol',(.80,.81,.82),1.,.12) if alu else M('steelw',(.50,.51,.52),.55,.38);NU=M('nutw',(.62,.62,.6),1,.3);yf=y+side*(wd/2-.02)
    cyl('barrel',r0*.98,wd*.62,(x,y,r),(math.pi/2,0,0),dark,48)
    bpy.ops.mesh.primitive_torus_add(major_radius=r0*.975,minor_radius=.012 if not alu else .016,major_segments=48,minor_segments=8,location=(x,yf,r),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='rimlip';o.data.materials.append(ST)
    for p in o.data.polygons:p.use_smooth=True
    if alu:lathe('disc',[(r0*.95,0),(r0*.88,-side*.008),(r0*.74,-side*.030),(r0*.60,-side*.050),(r0*.46,-side*.060),(r0*.36,-side*.050),(r0*.30,-side*.020),(0,-side*.016)],ST,(x,yf,r),'y',48)
    else:lathe('disc',[(r0*.93,0),(r0*.80,-side*.012),(r0*.62,-side*.030),(r0*.50,-side*.034),(r0*.36,-side*.022),(r0*.30,-side*.006),(0,-side*.004)],ST,(x,yf,r),'y',40)
    rh,dh=(.026,.052) if alu else (.034,.031)
    for k in range(n):
        a=2*math.pi*(k+.5)/n;cyl('hole',rh,.012,(x+math.cos(a)*r0*.66,yf-side*dh,r+math.sin(a)*r0*.66),(math.pi/2,0,0),dark,16)
        a=2*math.pi*k/n;rn=r0*(.42 if alu else .40);cyl('nut',.016,.03,(x+math.cos(a)*rn,yf+side*(.006 if not alu else -.008),r+math.sin(a)*rn),(math.pi/2,0,0),NU,6)
    if rear:cyl('hub',r0*.27,.07,(x,yf+side*(.03 if not alu else 0.),r),(math.pi/2,0,0),M('hubr',(.06,.06,.065),.5,.5),24)
    else:lathe('hubc',[(r0*.30,0),(r0*.28,.03),(r0*.18,.06),(0,.07)],NU,(x,yf,r),'y',32) if side>0 else lathe('hubc',[(r0*.30,0),(r0*.28,-.03),(r0*.18,-.06),(0,-.07)],NU,(x,yf,r),'y',32)
def tr_box(S,m,d0,d1,z0,z1,W):
    """caisse fourgon : panneaux sandwich blancs, profilés alu d'angle, longerons de plancher, porte latérale (droite), traverses"""
    L=S['L'];X_=lambda d:L/2-d;hw=W/2;BX=M('box',(.74,.75,.745),0,.32,coat=.4);AL=M('alu',(.62,.64,.66),1.,.32);RB=m['RB'];DK=m['DK']
    x0,x1=X_(d1),X_(d0);box('cargo',x1-x0-.02,W-.03,z1-z0-.03,((x0+x1)/2,0,(z0+z1)/2+.005),BX,.012,seg=2)
    for sy in(1,-1):
        for sz in(1,0):                                               # profilés longitudinaux haut et bas
            z=z1-.03 if sz else z0+.06;h=.06 if sz else .12
            box('cargo',x1-x0,.05,h,((x0+x1)/2,sy*(hw-.012),z),AL,.008,seg=1)
        for x in(x0+.03,x1-.03):box('cargo',.06,.06,z1-z0,(x,sy*(hw-.01),(z0+z1)/2),AL,.008,seg=1)   # montants d'angle
    for x in(x0+.03,x1-.03):box('cargo',.06,W-.06,.06,(x,0,z1-.03),AL,.008,seg=1)
    k=0
    for x in np.arange(x0+.35,x1-.2,.42):                            # traverses de plancher sous la caisse
        box('cross',.08,W-.12,.08,(x,0,z0-.035),DK,.01,seg=1);k+=1
    # porte latérale droite (côté trottoir, -y) avec joint, charnières et crémone
    pd0,pd1=S['sdoor'];pz0,pz1=z0+.15,z1-.33
    side_glass(S,'trim',RB,[(pd0,pz0),(pd0,pz1),(pd1,pz1),(pd1,pz0)],r=.015,proud=.002,bez=None,depth=.004) if False else None
    for d in(pd0,pd1):box('cargo',.016,.01,pz1-pz0,(X_(d),-(hw+.003),(pz0+pz1)/2),RB,.003,seg=1)
    for z in(pz0,pz1):box('cargo',pd1-pd0,.01,.016,(X_((pd0+pd1)/2),-(hw+.003),z),RB,.003,seg=1)
    for z in(pz0+.22,(pz0+pz1)/2,pz1-.22):box('cargo',.07,.03,.12,(X_(pd1)+.01,-(hw+.012),z),AL,.006,seg=1)
    xc=X_(pd0+.16);rod('crem',(xc,-(hw+.022),pz0+.02),(xc,-(hw+.022),pz1-.02),.012,AL,10)
    box('crem',.05,.03,.18,(xc,-(hw+.03),pz0+.62),AL,.01,seg=1)
    return x0,x1
def tr_rear(S,m,z0,z1,W):
    """face arrière : portique alu, seuil anthracite, deux portes battantes (joints noirs, 3 charnières par vantail côté extérieur,
    2 crémones par vantail près du centre avec gâches haut et bas et poignées basses), feux de gabarit, bandes rétroréfléchissantes,
    feux arrière verticaux et plaque sous la caisse, hayon élévateur replié (plateau alu strié, bras, vérins)"""
    L=S['L'];xb=-L/2;hw=W/2;AL=M('alu',(.62,.64,.66),1.,.32);BX=M('box',(.74,.75,.745),0,.32,coat=.4);RB=m['RB'];DK=m['DK']
    AN=M('anthr',(.040,.042,.046),0,.55);GV=M('galva',(.55,.56,.57),.9,.4);RD=M('refl_r',(.55,.02,.02),0,.35);YL=M('refl_y',(.85,.55,.02),0,.35)
    fw=.075
    for sy in(1,-1):box('cargo',.07,fw,z1-z0,(xb+.03,sy*(hw-fw/2),(z0+z1)/2),AL,.01,seg=1)
    box('cargo',.07,W,.11,(xb+.03,0,z1-.055),AL,.01,seg=1);box('cargo',.09,W,.15,(xb+.04,0,z0+.06),AN,.01,seg=1)
    dz0,dz1=z0+.13,z1-.11;yi=hw-fw;H=dz1-dz0
    for sy in(1,-1):
        yc=sy*yi/2
        box('cargo',.04,yi-.012,H,(xb+.005,yc,(dz0+dz1)/2),BX,.006,seg=1)
        for z in(dz0+.006,dz1-.006):box('cargo',.012,yi-.01,.02,(xb-.017,yc,z),RB,.004,seg=1)
        for y in(sy*.012,sy*(yi-.006)):box('cargo',.012,.02,H,(xb-.017,y,(dz0+dz1)/2),RB,.004,seg=1)
        for t in(.12,.50,.88):                                          # charnières
            z=dz0+t*H;box('cargo',.025,.16,.07,(xb-.027,sy*(yi-.075),z),GV,.008,seg=1);cyl('cargo',.018,.10,(xb-.04,sy*(hw-.03),z),(0,0,0),GV,10)
        for f in(.32,.46):                                              # crémones
            yy=sy*f*yi;rod('crem',(xb-.035,yy,dz0-.06),(xb-.035,yy,dz1+.06),.013,GV,10)
            for z in(dz0-.07,dz1+.07):box('crem',.05,.055,.055,(xb-.03,yy,z),GV,.008,seg=1)
            for z in(dz0+H*.33,dz0+H*.66):box('crem',.03,.045,.035,(xb-.03,yy,z),GV,.006,seg=1)
            zp=dz0+.10;box('crem',.04,.05,.06,(xb-.04,yy,zp),GV,.008,seg=1);box('crem',.03,.22,.035,(xb-.06,yy+sy*.11,zp),GV,.008,seg=1)
        for k in range(7):                                              # bande rétroréfléchissante verticale (rouge/jaune) au bord extérieur
            z=dz0+.40+k*.08;box('trim',.004,.10,.08,(xb-.0205,sy*(yi-.10),z),RD if k%2==0 else YL,0,seg=1)
    box('cargo',.012,.06,H,(xb-.02,0,(dz0+dz1)/2),AL,.004,seg=1)
    for sy in(1,-1):box('lamp',.03,.09,.04,(xb-.015,sy*(hw-.08),z1-.035),m['LT'],.008,seg=1)
    # sous la caisse : console feux, feux arrière verticaux, plaque, hayon élévateur replié
    zb=.66;box('lift',.08,2.06,.09,(xb+.09,0,zb+.12),DK,.01,seg=1)
    for sy in(1,-1):
        box('lift',.10,.17,.36,(xb+.08,sy*1.00,zb),DK,.012,seg=1)
        box('lamp',.03,.11,.30,(xb+.025,sy*1.00,zb),m['LT'],.008,seg=1)
        box('lift',.06,.06,.50,(xb+.30,sy*.70,.60),DK,.01,(0,math.radians(35),0),seg=1)
        cyl('lift',.035,.50,(xb+.55,sy*.45,.66),(0,math.radians(62),0),GV,12)
    box('lift',.06,.60,.14,(xb+.06,0,zb),DK,.01,seg=1);plate(S,'plate',xb+.025,0,zb,-1,.52,.11,mm_(m)['PL'],m['TR'])
    box('lift',.95,2.30,.06,(xb+.50,0,.50),AL,.012,seg=1)                        # plateau replié sous la caisse
    box('lift',.05,2.30,.30,(xb+.03,0,.38),AL,.012,seg=1)                        # bord du plateau vu de l'arrière
    for k in range(10):box('lift',.008,.012,.28,(xb+.003,-1.08+k*.24,.38),GV,0,seg=1)
    for sy in(1,-1):box('lift',.06,.08,.34,(xb+.05,sy*1.12,.40),GV,.01,seg=1)
def tr_x(S,m):
    """Renault Trucks D 12 « LOW » 4x2 (2013-2023), cabine courte 2,1 m, sans marque : face plate à calandre à chevrons, pare-brise
    presque droit, pare-chocs anthracite enveloppant à blocs optiques d'angle (deux projecteurs ronds, feu de jour), marchepieds
    devant la roue, déflecteur de pavillon et déflecteurs latéraux, rétroviseurs sur bras tubulaires, caisse fourgon à portes
    battantes et hayon élévateur replié, roues arrière jumelées (profil relevé sur photo à caméra reconstituée)"""
    mm_(m);L=S['L'];W=S['W'];X_=lambda d:L/2-d;xf,xr,wr=S['xf'],S['xr'],S['wr'];PA=m['PA'];GL=m['GL'];TR=m['TR'];DK=m['DK']
    AN=M('anthr',(.040,.042,.046),0,.55);GB=M('grillebg',(.008,.008,.008),0,.6);GP=M('grillep',(.06,.062,.066),.3,.45)
    DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6);CHR=M('reflc',(.75,.76,.78),1.,.15);AL=M('alu',(.62,.64,.66),1.,.32);GV=M('galva',(.55,.56,.57),.9,.4)
    BX=M('box',(.74,.75,.745),0,.32,coat=.4)
    dbox=S['dbox'];zb0,zb1=1.00,3.45
    # --- châssis : longerons, traverses, essieux, pont, transmission, réservoirs, batterie, silencieux, protections latérales
    for sy in(1,-1):box('rail',X_(.55)-(-L/2+.35),.08,.23,((X_(.55)+(-L/2+.35))/2,sy*.43,.80),DK,.008,seg=1)
    for x in np.arange(-L/2+.6,X_(.8),.9):box('rail',.08,.86,.16,(x,0,.80),DK,.008,seg=1)
    box('rail',.12,1.7,.10,(xf,0,wr+.02),DK,.02,seg=1)
    box('rail',.22,1.5,.22,(xr,0,wr),DK,.03,seg=1);bpy.ops.mesh.primitive_uv_sphere_add(radius=.21,location=(xr,0,wr),segments=20,ring_count=10);o=bpy.context.object;o.name='rail';o.data.materials.append(DK)
    rod('rail',(xr+.2,0,wr+.05),(X_(1.45),0,.62),.05,GV,10)
    box('fuelt',.85,.42,.42,(X_(2.15)-.42,.78,.62),AL,.06,seg=3);cyl('fuelt',.06,.04,(X_(2.15)-.15,.78,.85),(0,0,0),DK,16)
    box('fuelt',.32,.35,.36,(X_(2.15)-1.1,.80,.64),M('adbl',(.85,.86,.88),0,.5),.04,seg=2)
    box('batt',.55,.36,.38,(X_(2.15)-.30,-.80,.66),DK,.03,seg=2);box('batt',.57,.02,.40,(X_(2.15)-.30,-.99,.66),AN,.01,seg=1)
    cyl('exh',.17,.55,(X_(1.85),-.62,.62),(0,math.pi/2,0),M('silenc',(.30,.30,.31),.8,.5),20)
    exhaust(X_(1.85)-.28,-.62,.55,.045,.25,m['CH'],DK,-1)
    for sy in(1,-1):
        for z in(.36,.62):box('rail',(X_(2.10))-(xr+.62),.025,.10,((X_(2.10)+xr+.62)/2,sy*1.17,z),AL,.006,seg=1)
        for x in(X_(2.20),(X_(2.10)+xr+.62)/2,xr+.70):box('rail',.05,.25,.34,(x,sy*1.06,.49),DK,.006,seg=1)
        for x in(xr,):
            mudguard(S,m,x,sy,w=.62,th=.03,a0=20,a1=160)
            box('flap',.02,.62,.42,(x-wr-.16,sy*.90,.42),TR,.004,seg=1)
    # --- caisse fourgon
    tr_box(S,m,dbox,L,zb0,zb1,W);tr_rear(S,m,zb0,zb1,W)
    # --- dessous de cabine : passages de roue avant anthracite, marchepieds devant la roue, jupe arrière de cabine
    daf=L/2-xf
    for sy in(1,-1):
        R=wr+.10;P=[];A=[];B=[]
        for k in range(16):
            a=math.radians(-8+196*k/15);P.append((xf+R*math.cos(a),sy*.955,wr+.03+R*math.sin(a)));A.append((0,1,0));B.append((math.cos(a),0,math.sin(a)))
        sweepf('guard',P,A,B,[(-.11,0),(.11,0),(.11,.07),(-.11,.07)],AN)
        prism_y('step',[(X_(.32),.93),(X_(.32),.40),(X_(.40),.33),(xf+R+.04,.33),(xf+R+.04,.93)],sy*.96,sy*1.06,AN)
        for z in(.44,.70):box('step',.42,.20,.035,(X_(.65),sy*.96,z),GB,.006,seg=1)
        prism_y('step',[(X_(1.42),.93),(X_(1.42),.72),(X_(1.69),.72),(X_(1.69),.93)],sy*.96,sy*1.05,AN)
    # --- pare-chocs avant anthracite enveloppant (z .36-.93) : poutre, retours sur les côtés, alvéoles d'optiques, grilles basses
    fd=lambda y:float(np.interp(abs(y),[0,.80,.90,.97,1.03],[.01,.015,.04,.12,.34]))
    Y=[1.03,.99,.92,.80,.4,0];Ys=Y+[-y for y in Y[::-1][1:]]
    prism_z('bumper',[(X_(fd(y)),y) for y in Ys]+[(X_(.36),-1.03),(X_(.36),1.03)],.44,.80,AN)
    prism_z('bumper',[(X_(fd(y)+.05),y*.985) for y in Ys]+[(X_(.36),-1.01),(X_(.36),1.01)],.80,.93,AN)
    prism_z('bumper',[(X_(fd(y)+.025),y*.97) for y in Ys]+[(X_(.36),-1.0),(X_(.36),1.0)],.36,.44,AN)
    for sy in(1,-1):
        # bloc optique d'angle : boîtier sombre, deux projecteurs ronds à réflecteur chromé, feu de jour à LED, clignotant, antibrouillard
        box('bumper',.05,.38,.30,(X_(.045),sy*.80,.635),GB,.04,seg=2)
        for y,z,r in((.915,.69,.050),(.765,.672,.066)):
            ring_tube('bumper',X_(.022),sy*y,z,r,.018,CHR,1,24,.022);lens_round('lamp',X_(.018),sy*y,z,r+.002,.02,m['LH'],1,24)
        for k in range(6):                                                         # feu de jour à LED : arc sous les projecteurs
            y=.66+k*.05;z=.545+.04*(k/5)**2;box('lamp',.02,.054,.022,(X_(.022),sy*y,z),DRL,.006,(math.radians(sy*(3+12*k/5)),0,0),seg=1)
        box('lamp',.02,.05,.05,(X_(fd(1.0)+.004),sy*1.005,.70),m['LO'],.008,(0,0,math.radians(sy*50)),seg=1)
        box('bumper',.03,.20,.09,(X_(fd(.84)+.02),sy*.84,.41),GB,.01,seg=1)
        box('lamp',.02,.12,.055,(X_(fd(.84)+.003),sy*.84,.41),M('fogl',(.82,.82,.78),0,.2,emit=(1,.95,.85),es=.3),.008,seg=1)
    box('bumper',.03,.62,.13,(X_(.002),0,.565),GB,.01,seg=1)                         # grille basse centrale
    for k in range(5):box('bar',.02,.60,.012,(X_(-.006),0,.515+k*.025),GP,.003,seg=1)
    for k in range(9):box('bar',.02,.012,.12,(X_(-.006),-.28+k*.07,.565),GP,.003,seg=1)
    box('bumper',.03,.40,.07,(X_(.052),0,.86),GB,.01,seg=1)                          # ouïe haute du pare-chocs
    for k in range(3):box('bar',.02,.38,.01,(X_(.044),0,.84+k*.02),GP,.003,seg=1)
    box('bumper',.02,.05,.05,(X_(-.008),.32,.45),GV,.008,seg=1)                     # axe de remorquage
    plate(S,'plate',X_(.0)+.012,0,.41,1,.52,.11,m['PL'],TR)
    # --- face de cabine : calandre à chevrons (z .93-1.23, y ±.58), lames d'angle, bandeau sous pare-brise
    xg=surf(S,0,1.08,1) or X_(.09)
    box('grille',.06,1.16,.31,(xg-.012,0,1.08),AN,.04,seg=2);box('grille',.04,1.06,.23,(xg+.004,0,1.085),GB,.02,seg=1)
    for i in range(3):                                               # trois rangées de lames en chevron (V vers le centre)
        z=1.165-i*.075
        for sy in(1,-1):
            ang=math.atan2(.045,.44);box('bar',.035,.46,.03,(xg+.03,sy*.27,z-.022),GP,.008,(sy*ang,0,0),seg=1)
        box('bar',.035,.10,.03,(xg+.03,0,z-.046),GP,.008,seg=1)
        for y in(-.42,-.21,.21,.42):box('bar',.03,.022,.05,(xg+.026,y,z-.06+abs(y)*.1),GP,.006,seg=1)
    for sy in(1,-1):
        seam_face(S,[(sy*.975,1.62),(sy*.965,1.40),(sy*.94,1.18),(sy*.90,1.02),(sy*.85,.96)],1,.026,GB)
    cpatch(S,'trim',GB,0,1.735,1.90,.07,1,0,.008,.01,pw=12,pair=False)
    # --- vitrages : pare-brise (bas z 1.78 large 1.89, haut z 2.48 large 1.71), vitres de portes à fenêtre basse avant
    cpatch(S,'glassw',GL,0,2.13,1.88,.70,1,0,.004,.012,pw=9,pair=False,taper=.09,bez=GB,bw=.03,nr=72)
    side_glass(S,'glassd',GL,[(1.31,1.77),(1.31,2.43),(0.50,2.43),(0.34,2.20),(0.30,1.60),(0.38,1.50),(0.72,1.62),(0.86,1.77)],r=[.04,.05,.05,.12,.06,.05,.06,.04],bez=GB,bw=.022)
    seam_side(S,[(.30,2.52),(.29,2.0),(.29,1.30),(.31,.96)],w=.008)
    seam_side(S,[(1.40,2.52),(1.40,1.40),(1.40,.96)],w=.008)
    seam_side(S,[(.31,.96),(1.40,.96)],w=.008)
    for sy in(1,-1):
        y=rside(S,X_(1.20),1.40,sy)
        if y:box('hdl',.20,.03,.055,(X_(1.20),sy*(y+.003),1.40),GB,.008,seg=1);box('hdl',.16,.025,.025,(X_(1.20),sy*(y+.014),1.40),AN,.006,seg=1)
        y=rside(S,X_(.62),1.05,sy)
        if y:box('lamp',.06,.02,.035,(X_(.62),sy*(y+.004),1.05),m['LO'],.006,seg=1)
        # bras de rétroviseurs tubulaires (haut du montant de pare-brise), rétroviseur principal haut et grand-angle dessous
        a0=(X_(.38),sy*1.0,2.56);a1=(X_(.24),sy*1.34,2.56);a2=(X_(.24),sy*1.34,1.68)
        rod('arm',a0,a1,.016,DK,10);rod('arm',a1,a2,.016,DK,10);rod('arm',(X_(.36),sy*1.04,1.70),a2,.016,DK,10)
        box('mir',.09,.19,.24,(X_(.26),sy*1.36,2.34),DK,.03,seg=2);box('mir',.01,.16,.20,(X_(.31),sy*1.36,2.34),M('mirg',(.6,.62,.64),1.,.05),0,seg=1)
        box('mir',.09,.21,.40,(X_(.26),sy*1.37,1.94),DK,.03,seg=2);box('mir',.01,.18,.36,(X_(.31),sy*1.37,1.94),M('mirg',(.6,.62,.64),1.,.05),0,seg=1)
        # déflecteurs latéraux d'arrière de cabine
        if not TRSCAN:box('deflector',X_(1.62)-X_(1.86),.03,1.55,((X_(1.62)+X_(1.86))/2,sy*1.035,1.82),PA,.012,seg=1)
    box('mir',.16,.14,.10,(X_(.16),-.62,2.56),DK,.03,seg=2)                          # rétroviseur d'accostage avant (côté droit)
    rod('arm',(X_(.25),-.62,2.62),(X_(.16),-.62,2.58),.012,DK,8)
    wipers(S,m,2,X_(.13),.62)
    # --- déflecteur de pavillon (rampe vers le haut de la caisse, joues latérales)
    rings=[]
    for d,zt,hw in((.42,2.67,.82),(.62,2.86,.86),(.92,3.07,.90),(1.25,3.26,.94),(1.55,3.38,.97),(1.76,3.43,.99)):
        zr=2.60;rings.append([(X_(d),-hw,zr),(X_(d),-hw,zt-.12),(X_(d),-hw*.86,zt-.015),(X_(d),0,zt+.012),(X_(d),hw*.86,zt-.015),(X_(d),hw,zt-.12),(X_(d),hw,zr)])
    if not TRSCAN:loft_rings('deflector',rings,PA)
    for x in(X_(.9),X_(1.5)):box('beac',.04,.6,.02,(x,0,2.66),DK,0,seg=1) if False else None
def W_(S):return S['W']
def rim_dp(x,y,r,wd,side,r0,dark):
    """jante acier 22,5 x 8,25 à dix goujons (ISO) : voile peint argent percé de dix trous d'aération, bride, moyeu à dix écrous ;
    roue avant : moyeu bombé saillant ; roues arrière (jumelage extérieur) : voile très creusé"""
    front=x>0;ST=M('steelw',(.66,.66,.64),.45,.38);PK=M('pocket',(.02,.02,.025),0,.6);NU=M('nutm',(.55,.55,.55),.8,.3)
    yf=y+side*(wd/2-.012);dish=.03 if front else .10;yd=yf-side*dish
    cyl('barrel',r0*.985,wd*.45,(x,y-side*wd*.25,r),(math.pi/2,0,0),dark,40)
    lathe('rimlip',[(r0*.84,-side*.004),(r0*1.0,-side*.004),(r0*1.0,side*.010),(r0*.93,side*.012),(r0*.84,-side*.004)],ST,(x,yf,r),'y',48)   # bride
    lathe('rimlip',[(r0*.86,0),(r0*.70,-side*dish*.8),(r0*.66,-side*dish),(r0*.60,-side*dish),(r0*.60,-side*(dish+.01)),(r0*.86,-side*.01),(r0*.86,0)],ST,(x,yf,r),'y',48)  # cuvette du voile
    cyl('face',r0*.62,.016,(x,yd-side*.004,r),(math.pi/2,0,0),ST,48)                                                   # voile plat
    for k in range(10):                                                                                                # trous d'aération
        a=2*math.pi*k/10+math.pi/10;rr=r0*.47
        P=[(x+math.cos(a)*rr+math.cos(t)*r0*.085*math.cos(a)-math.sin(t)*r0*.055*math.sin(a),r+math.sin(a)*rr+math.cos(t)*r0*.085*math.sin(a)+math.sin(t)*r0*.055*math.cos(a)) for t in np.linspace(0,2*math.pi,16,endpoint=False)]
        prism_y('face',P,yd-side*.010,yd+side*.0075,PK)
    cyl('hubc',r0*.30,.03,(x,yd+side*.012,r),(math.pi/2,0,0),ST,32)
    for k in range(10):
        a=2*math.pi*k/10;cyl('lug',.014,.035,(x+math.cos(a)*r0*.585*.5,yd+side*.022,r+math.sin(a)*r0*.585*.5),(math.pi/2,0,0),NU,6)
    if front:lathe('cap',[(r0*.20,0),(r0*.19,side*.05),(r0*.12,side*.075),(0,side*.08)],M('capm',(.35,.35,.36),.7,.3),(x,yd+side*.02,r),'y',24)
    else:cyl('cap',r0*.15,.05,(x,yd+side*.03,r),(math.pi/2,0,0),M('capm',(.35,.35,.36),.7,.3),24)
def dp_x(S,m):
    """Fuso Fighter FN2428 6x4 benne (cabine courte avancée, sans marque) : vitrages, ouvrants et accessoires relevés sur le plan coté
    Fuso NZ (FN2428 K, 1:50) et photos calibrées ; face avant : calandre alvéolée en relief, optiques d'angle sous grilles de protection,
    pare-soleil, pare-chocs de chantier en acier avec marches et crochets ; châssis (longerons, réservoir, batterie, coffre, échappement,
    protections latérales) ; vérin télescopique frontal ; benne acier (plancher, ridelles à lisses, tablier relevé avec auvent, porte
    arrière à charnières hautes, renforts et verrous) ; feux arrière protégés, barre anti-encastrement, crochet d'attelage, plaque, bavettes"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR'];DK=m['DK'];GB=M('grillebg',(.008,.008,.008),0,.6)
    ST=M('steelb',(.30,.31,.31),.6,.45);BD=M('bodyst',(.40,.41,.41),.55,.5);BR=M('bodyrl',(.33,.33,.33),.6,.45);CHS=M('chassis',(.035,.035,.035),.3,.6)
    PL=M('blk',(.025,.025,.027),0,.55);GY=M('greytrim',(.45,.46,.47),.1,.5)
    xf,wr=S['xf'],S['wr'];ax=S['axles'];wyF,wyR=S['wyA']
    # ================= cabine : vitrages au contour relevé (plan coté), montants noirs
    cpatch(S,'glassw',GL,0,2.19,2.22,.66,1,0,.004,.012,pw=9,taper=.07,pitch=18,pair=False,bez=GB,bw=.035,nr=72)          # pare-brise
    side_glass(S,'glassd',GL,[(.36,1.80),(1.22,1.96),(1.25,2.50),(.465,2.50)],r=[.05,.04,.06,.10],bez=GB,bw=.016)
    side_glass(S,'glassq',GL,[(1.47,1.88),(1.70,1.99),(1.70,2.50),(1.47,2.50)],r=.04,bez=GB,bw=.014)
    Q=rpoly([(.34,1.59),(1.20,1.79),(.72,1.255),(.35,1.258)],[.04,.05,.06,.04]);ds=[q[0] for q in Q];zs=[q[1] for q in Q]
    dc=(min(ds)+max(ds))/2;zc=(min(zs)+max(zs))/2;w=max(ds)-min(ds);h=max(zs)-min(zs)
    cpatch(S,'glassd',GL,0,zc,w,h,1,90,.004,.012,poly=[((d-dc)/w,(z-zc)/h) for d,z in Q],xat=X_(dc),bez=GB,bw=.016,nr=60,pair=False)   # vitre basse de porte (côté gauche)
    cpatch(S,'glassr',GL,0,2.22,.95,.34,-1,0,.004,.012,pw=8,pair=False,bez=GB,bw=.02)                                    # lunette de cabine
    # lignes d'ouvrants : porte (suit le montant, contourne le passage de roue), panneau de marche
    seam_side(S,[(1.333,2.60),(.48,2.60),(.40,2.42),(.34,1.65),(.336,1.03),(.69,1.03),(.82,1.23),(1.08,1.29),(1.333,1.29),(1.333,2.60)])
    seam_side(S,[(1.92,1.30),(1.40,1.30)])
    # poignée de porte, poignée de maintien, feu de gabarit latéral orange
    for sd in(1,-1):
        y=rside(S,X_(1.15),1.71,sd)
        if y:box('hdl',.16,.03,.035,(X_(1.15),sd*(y+.01),1.71),PL,.01,seg=1)
        y=rside(S,X_(1.40),1.9,sd)
        if y:rod('hdl',(X_(1.40),sd*(y+.04),1.55),(X_(1.40),sd*(y+.04),2.25),.016,GY,8)
    cpatch(S,'ind',m['LO'],0,1.14,.17,.055,1,90,.010,.02,pw=6,xat=X_(.455))
    # arceau noir arrière du passage de roue (pièce plastique) et panneau gris de marche avant la roue
    for sd in(1,-1):
        P=[];A=[];B=[]
        for k in range(12):
            a=math.radians(8+62*k/11);P.append((xf-.52*math.cos(a),sd*(HW+.005),.517+.70*math.sin(a)));A.append((0,sd,0));B.append((-math.cos(a),0,math.sin(a)))
        sweepf('trim',P,A,B,[(-.012,0),(.012,0),(.012,.07),(-.012,.07)],PL)
    side_glass(S,'trim',GY,[(.33,1.0),(.66,1.0),(.74,1.12),(.33,1.12)],r=.02,proud=.008)
    # ================= face avant : panneau, calandre alvéolée en relief, optiques d'angle sous grilles
    cpatch(S,'grille',GB,0,1.175,1.76,.26,1,0,.006,.05,pw=10,taper=-.06,pair=False)                                   # fond de calandre
    hexgrid(S,'grille',M('grillehx',(.03,.03,.032),.2,.45),-.82,.82,1.07,1.28,.085,.012,.045)
    band_s(S,'gframe',[(-.86,1.29),(.86,1.29)],.028,PL,.02,.03)                                                       # cadre de calandre
    band_s(S,'gframe',[(-.86,1.06),(.86,1.06)],.024,PL,.02,.03)
    for sd in(1,-1):band_s(S,'gframe',[(sd*.88,1.06),(sd*.89,1.29)],.028,PL,.02,.03)
    cpatch(S,'bar',GY,0,1.175,.30,.014,1,0,.020,.01,pw=8,pair=False)                                                    # traverse centrale sans logo
    cpatch(S,'trim',GB,0,1.79,2.28,.06,1,0,.006,.02,pw=10,pair=False)                                                  # bas de baie noir
    cpatch(S,'bezel',GB,1.07,1.21,.30,.36,1,20,.008,.03,pw=8)                                                          # boîtiers des optiques d'angle
    cpatch(S,'lamp',m['LH'],1.07,1.15,.24,.17,1,20,.014,.03,pw=7,sub=(.08,.15,.92,.85))
    cpatch(S,'ind',m['LO'],1.08,1.31,.24,.07,1,20,.016,.02,pw=7)
    # grilles de protection des optiques (cadre et barreaux)
    for sd in(1,-1):
        xs=surf(S,sd*1.07,1.20,1)
        if xs is None:continue
        x0=xs+.05;y0=sd*.935;y1=sd*1.19
        for z in(1.03,1.37):rod('gframe',(x0,y0,z),(x0-.03,y1,z),.010,ST,8)
        for t in np.linspace(0,1,6):
            y=y0+(y1-y0)*t;rod('gframe',(x0-.03*t,y,1.03),(x0-.03*t,y,1.37),.006,ST,6)
        for z in(1.03,1.37):
            rod('gframe',(x0,y0,z),(x0-.06,y0,z),.010,ST,6);rod('gframe',(x0-.03,y1,z),(x0-.09,y1,z),.010,ST,6)
    # pare-soleil extérieur et feux de gabarit, antenne
    VZ=[(X_(.66),2.68),(X_(.30),2.60),(X_(.27),2.565),(X_(.31),2.57),(X_(.62),2.645),(X_(.70),2.66)]
    prism_y('deflector',VZ,-1.16,1.16,PA)
    for sd in(1,-1):box('ind',.03,.09,.035,(X_(.29),sd*.95,2.575),m['LO'],.006,seg=1)
    z=rtop(S,X_(1.6),-.95)
    if z:rod('ant',(X_(1.6),-.95,z),(X_(1.6),-.95,z+.32),.005,TR,6)
    # rétroviseurs : grand miroir sur bras tubulaire, miroir grand-angle au-dessus, miroir d'accostage (côté gauche)
    for sd in(1,-1):
        xa=X_(.47);yb=rside(S,xa,2.50,sd) or HW
        rod('arm',(xa,sd*(yb-.01),2.56),(xa+.02,sd*(yb+.17),2.58),.014,PL,8);rod('arm',(xa+.02,sd*(yb+.17),2.58),(xa+.02,sd*(yb+.17),1.98),.014,PL,8)
        rod('arm',(xa,sd*(yb-.01),2.00),(xa+.02,sd*(yb+.17),1.98),.014,PL,8)
        box('mir',.09,.19,.42,(xa+.04,sd*(yb+.19),2.24),PL,.03,(0,0,sd*math.radians(-8)),seg=2)
        box('mir',.012,.16,.38,(xa-.01,sd*(yb+.19),2.24),DK,0,(0,0,sd*math.radians(-8)),seg=1)
        box('mir',.08,.17,.15,(xa+.04,sd*(yb+.18),2.44),PL,.025,(0,0,sd*math.radians(-8)),seg=2)
    xs=surf(S,.9,2.50,1)
    if xs:rod('arm',(xs,.9,2.55),(xs+.10,.9,2.58),.012,PL,8);box('mir',.14,.16,.06,(xs+.14,.9,2.55),PL,.025,(0,math.radians(30),0),seg=2)
    # essuie-glaces au repos sur le bas du pare-brise
    for y0 in(-.80,.08):
        xs=surf(S,y0+.36,1.90,1)
        if xs:box('wiper',.02,.78,.02,(xs+.02,y0+.36,1.90),DK,0,(math.radians(-4),0,0),seg=1)
    # entrée d'air de cabine (tube noir) au dos de la cabine, côté droit
    xs=X_(1.98)
    cyl('snork',.075,1.25,(xs,-1.02,1.90),(0,0,0),PL,16);box('snorkh',.16,.22,.16,(xs+.02,-1.02,2.58),PL,.04,seg=2)
    # ================= pare-chocs de chantier en acier (volume), marches d'accès, antibrouillards, crochets, poutre anti-encastrement
    fd=lambda y:float(np.interp(abs(y),[0,.80,1.0,1.10,1.17,1.21],[0,.010,.025,.06,.13,.30]))
    yy=[1.21,1.17,1.10,1.0,.80,.40,0];Y_=yy+[-y for y in yy[::-1][1:]]
    prism_z('bumper',[(X_(fd(y)),y) for y in Y_]+[(X_(.34),-1.21),(X_(.34),1.21)],.58,.95,ST)
    prism_z('bumper',[(X_(fd(y)+.02),y*.985) for y in Y_]+[(X_(.30),-1.19),(X_(.30),1.19)],.50,.58,PL)              # lèvre basse noire
    prism_z('bumper',[(X_(fd(y)-.004),y*.995) for y in Y_]+[(X_(.20),-1.2),(X_(.20),1.2)],.935,.955,PL)               # joint haut
    for sd in(1,-1):
        box('bumper',.04,.36,.11,(X_(.012),sd*.62,.86),PL,.015,seg=1)                                                    # ouïes
        lens_round('lamp',X_(.008),sd*.88,.70,.055,.03,m['LH'],1,20);cyl('bumper',.07,.03,(X_(.018),sd*.88,.70),(0,math.pi/2,0),PL,20)
        box('towf',.10,.05,.07,(X_(-.01),sd*.32,.545),ST,.01,seg=1);rod('towf',(X_(-.05),sd*.32,.52),(X_(-.05),sd*.32,.59),.022,ST,8)   # crochets
        # marches : haute dans l'angle de cabine, basse sous le pare-chocs (marchepieds striés sur consoles)
        for zt,d0,d1,yo in((.82,.30,.68,1.18),(.48,.28,.64,1.15)):
            box('step',d1-d0,.25,.035,(X_((d0+d1)/2),sd*(yo-.12),zt),ST,.006,seg=1)
            for k in range(5):box('step',d1-d0-.02,.012,.008,(X_((d0+d1)/2),sd*(yo-.22+k*.05),zt+.02),GY,0,seg=1)
            box('step',.03,.03,zt-.40 if zt<.6 else .35,(X_(d0+.02),sd*(yo-.03),zt-(.06 if zt<.6 else .17)),PL,.005,seg=1)
            box('step',.03,.03,zt-.40 if zt<.6 else .35,(X_(d1-.02),sd*(yo-.03),zt-(.06 if zt<.6 else .17)),PL,.005,seg=1)
    plate(S,'plate',X_(-.002),0,.80,1,.36,.12,m['PL'],PL)
    box('fup',.10,2.0,.12,(X_(.26),0,.52),CHS,.01,seg=1)
    # ================= châssis : longerons, traverses, réservoir (gauche), batterie, coffre, échappement (droite), protections latérales
    for sd in(1,-1):
        box('rail',X_(.30)-X_(7.42),.09,.28,((X_(.30)+X_(7.42))/2,sd*.38,.90),CHS,.008,seg=1)
    for d in(.6,2.1,3.3,4.6,5.55,6.6,7.38):box('xmem',.10,.68,.20,(X_(d),0,.90),CHS,.008,seg=1)
    # réservoir 200 L acier (côté gauche), sangles, bouchon
    xa,xb=X_(3.45),X_(2.55);yt0,yt1,zt0,zt1=.47,1.0,.50,1.0
    box('fuelt',xb-xa,yt1-yt0,zt1-zt0,((xa+xb)/2,(yt0+yt1)/2,(zt0+zt1)/2),M('tankm',(.55,.56,.57),.7,.35),.06,seg=3)
    for d in(2.75,3.25):box('fuelt',.05,yt1-yt0+.02,zt1-zt0+.02,(X_(d),(yt0+yt1)/2,(zt0+zt1)/2),CHS,.005,seg=1)
    cyl('fuelt',.05,.04,(X_(2.70),.92,zt1+.02),(0,0,0),CHS,16)
    box('batt',.30,.46,.34,(X_(2.33),.72,.78),PL,.02,seg=1);box('batt',.32,.48,.03,(X_(2.33),.72,.965),CHS,.005,seg=1)
    box('toolbox',.60,.42,.36,(X_(3.95),.78,.80),M('toolm',(.62,.63,.64),.75,.3),.012,seg=2)
    box('toolbox',.08,.012,.05,(X_(3.95),.995,.90),CHS,.003,seg=1)
    # côté droit : silencieux de dépollution, réservoir d'additif, réservoirs d'air, sortie d'échappement
    cyl('dpf',.22,.95,(X_(2.85),-.75,.70),(0,math.pi/2,0),M('dpfm',(.62,.60,.56),.8,.35),24)
    box('adb',.34,.30,.38,(X_(3.62),-.75,.78),PL,.04,seg=2)
    for d in(4.05,):cyl('airt',.11,.70,(X_(d),-.70,.72),(0,math.pi/2,0),CHS,18)
    exhaust(X_(3.33),-.78,.56,.05,.18,m['CH'],DK,-1)
    for sd in(1,-1):                                                                                                # protections latérales
        for z in(.50,.78):box('guard',X_(2.0)-X_(4.28),.04,.08,((X_(2.0)+X_(4.28))/2,sd*1.10,z),CHS,.008,seg=1)
        for d in(2.15,3.55,4.15):box('guard',.04,.66,.04,(X_(d),sd*.78,.78),CHS,.005,seg=1);box('guard',.04,.04,.32,(X_(d),sd*1.10,.64),CHS,.005,seg=1)
    # garde-boue plats des essieux arrière et bavettes
    for x in ax[1:]:
        for sd in(1,-1):
            P=[];A=[];B=[];R=wr+.06
            for k in range(14):
                a=math.radians(20+140*k/13);P.append((x+R*math.cos(a),sd*wyR,wr+R*math.sin(a)));A.append((0,1,0));B.append((math.cos(a),0,math.sin(a)))
            sweepf('guard',P,A,B,[(-.32,0),(.32,0),(.32,.02),(-.32,.02)],PL)
    for sd in(1,-1):
        box('flap',.012,.52,.78,(ax[-1]-wr-.12,sd*.95,.63),RB_(m),0,seg=1)
        box('flap',.012,.34,.60,(X_(1.93),sd*1.03,.66),RB_(m),0,seg=1)
    # ================= vérin télescopique frontal entre cabine et tablier
    cyl('ram',.12,.30,(X_(2.27),0,1.18),(0,0,0),CHS,20);cyl('ram',.10,1.05,(X_(2.27),0,1.82),(0,0,0),M('rammt',(.75,.76,.78),.9,.2),20)
    cyl('ram',.085,.30,(X_(2.27),0,2.45),(0,0,0),M('rammt',(.75,.76,.78),.9,.2),20);box('ram',.16,.30,.10,(X_(2.29),0,1.07),CHS,.01,seg=1)
    # ================= benne acier : faux-châssis, plancher, ridelles à lisses haute et basse, montants, tablier relevé et auvent
    B0,B1=2.45,7.25;bx0,bx1=X_(B1),X_(B0);zf=1.16;zt=2.14;yb=1.205
    for sd in(1,-1):box('sub',bx1-bx0,.10,.12,((bx0+bx1)/2,sd*.38,1.10),CHS,.008,seg=1)
    for k in range(9):box('xmem',.08,2.40,.10,(bx0+.25+k*(bx1-bx0-.5)/8,0,zf+.03),CHS,.006,seg=1)
    box('bedf',bx1-bx0,2*yb,.04,((bx0+bx1)/2,0,zf+.08),BD,.01,seg=1)
    for sd in(1,-1):
        box('beds',bx1-bx0,.03,zt-zf-.10,((bx0+bx1)/2,sd*yb,(zf+zt-.10)/2+.04),BD,.006,seg=1)
        box('bedr',bx1-bx0+.02,.08,.10,((bx0+bx1)/2,sd*(yb+.015),zt-.05),BR,.012,seg=1)                             # lisse haute
        box('bedr',bx1-bx0+.02,.07,.12,((bx0+bx1)/2,sd*(yb+.02),zf+.10),BR,.012,seg=1)                              # lisse basse
        for d in(B0+.04,B1-.05):box('bedr',.09,.08,zt-zf+.06,(X_(d),sd*(yb+.02),(zf+zt)/2-.02),BR,.01,seg=1)          # montants d'angle
        for d in np.linspace(B0+.9,B1-.9,4):box('bedr',.05,.03,zt-zf-.22,(X_(d),sd*(yb+.025),(zf+zt)/2+.02),BR,.006,seg=1)   # raidisseurs
    # tablier relevé incliné vers l'avant, auvent de protection de cabine, joues latérales, lumières
    zh=2.86;H0=[(X_(B0),zf+.04),(X_(B0),zt),(X_(2.36),zh),(X_(2.42),zh),(X_(B0+.06),zt),(X_(B0+.06),zf+.04)]
    prism_y('bedfr',H0,-yb-.03,yb+.03,BD)
    prism_y('canopy',[(X_(2.24),zh-.02),(X_(2.80),zh-.02),(X_(2.80),zh+.04),(X_(2.24),zh+.03)],-yb-.03,yb+.03,BR)
    for sd in(1,-1):
        prism_y('bedfr',[(X_(B0),zt),(X_(2.36),zh),(X_(2.80),zh),(X_(2.92),zt)],sd*(yb+.03)-.02,sd*(yb+.03)+.02,BR)
    for sd in(1,-1):box('bedw',.02,.34,.16,(X_(2.39)+.012,sd*.55,2.62),GB,.01,(0,math.radians(-13),0),seg=1)
    # charge de gravier
    GR=M('gravel',(.22,.2,.17),0,.95);rings=[]
    for i in range(9):
        t=i/8;x=bx0+.25+t*(bx1-bx0-.6);pk=1.75+.35*math.sin(math.pi*min(1,t*1.1))**.8
        rings.append([(x,-1.15,zf+.12),(x,-.95,pk*.93),(x,-.4,pk),(x,.4,pk),(x,.95,pk*.93),(x,1.15,zf+.12)])
    loft_rings('gravel',rings,GR)
    # ================= porte arrière (charnières hautes, renforts verticaux, lisses, verrous), seuil lourd
    xr0=X_(B1)
    box('gate',.05,2*yb-.06,zt-1.32-.10,(xr0-.03,0,(1.32+zt-.10)/2),BD,.008,seg=1)
    box('gate',.10,2*yb-.04,.11,(xr0-.05,0,zt-.05),BR,.012,seg=1)                                                       # traverse haute
    box('gate',.09,2*yb-.04,.12,(xr0-.05,0,1.38),BR,.012,seg=1)                                                         # traverse basse
    for y in(-.365,.365):box('gate',.08,.09,zt-1.44-.11,(xr0-.06,y,(1.44+zt-.11)/2),BR,.008,seg=1)                    # renforts verticaux
    box('sill',.16,2*yb+.08,.19,(xr0-.04,0,1.135),BR,.015,seg=1)                             # seuil lourd
    box('sill',.12,2*yb,.09,(xr0-.03,0,1.275),BR,.01,seg=1)
    for sd in(1,-1):
        cyl('hinge',.035,.14,(xr0-.08,sd*(yb+.04),zt-.03),(math.pi/2,0,0),BR,12)                                        # charnières hautes
        box('latch',.06,.07,.16,(xr0-.08,sd*.47,1.27),BR,.01,seg=1);rod('latch',(xr0-.08,sd*.47,1.20),(xr0-.12,sd*.47,1.16),.016,BR,6)   # verrous
    rod('latch',(xr0-.10,-.47,1.30),(xr0-.10,.47,1.30),.018,BR,8)
    # ================= arrière du châssis : feux protégés, barre anti-encastrement, crochet, plaque
    for sd in(1,-1):
        box('tlb',.10,.38,.16,(xr0+.02,sd*.86,.96),PL,.01,seg=1)
        lens_rect('tl',xr0-.03,sd*.86,.96,.32,.11,.02,m['LT'],-1,None,.004,.005)
        for y in np.linspace(.69,1.03,5):rod('tlg',(xr0-.09,sd*y,.88),(xr0-.09,sd*y,1.04),.006,ST,6)            # grille de feu
        for z in(.88,1.04):rod('tlg',(xr0-.09,sd*.67,z),(xr0-.09,sd*1.05,z),.009,ST,6)
        for y in(.67,1.05):
            for z in(.88,1.04):rod('tlg',(xr0-.09,sd*y,z),(xr0-.01,sd*y,z),.009,ST,6)
    xu=X_(7.47)
    box('bumpr',.10,2.20,.12,(xu,0,.53),ST,.012,seg=1)
    for sd in(1,-1):box('bumpr',.04,.008,.08,(xu-.051,sd*.95,.53),M('refl',(.8,.05,.02),0,.3),0,seg=1)
    for sd in(1,-1):box('bumpr',.10,.10,.40,(X_(7.43),sd*.42,.78),ST,.01,seg=1)
    box('hitch',.14,.20,.16,(X_(7.46),0,.80),CHS,.012,seg=1);cyl('hitch',.025,.26,(X_(7.49),0,.80),(0,0,0),m['CH'],10)
    box('hitch',.06,.10,.04,(X_(7.50),0,.90),CHS,.006,seg=1)
    box('plate',.02,.34,.04,(X_(7.40),0,1.06),PL,.004,seg=1)
    plate(S,'plate',X_(7.405),0,.70,-1,.36,.12,m['PL'],PL);box('plate',.04,.08,.05,(X_(7.40),0,.79),M('platel',(.9,.9,.85),0,.2,emit=(1,1,.9),es=.6),.006,seg=1)
def RB_(m):return m.get('RB') or M('rubber',(.03,.03,.03),0,.8)
def tw_hood(S,m):
    """capot basculant F-650 (capot et ailes d'une pièce) : sections relevées sur photo (caméra reconstituée) ; flancs d'ailes verticaux,
    épaule arrondie de grand rayon, dessus de capot montant vers la baie de pare-brise, bossage central à arêtes vives, coins avant
    arrondis en plan, face avant plane (porte-phares), passages de roue en arc, intérieur sombre (moteur, passages de roue)"""
    L=S['L'];X_=lambda d:L/2-d;xf,wr=S['xf'],S['wr'];PA=m['PA'];DK=m['DK'];da=L/2-xf;RA=.64;ZA=.50
    top=lambda d:float(np.interp(d,[.10,.125,.20,.30,.70,1.22,1.26],[1.455,1.49,1.535,1.56,1.665,1.757,1.765]))
    sh=lambda d:float(np.interp(d,[.10,.125,.20,.50,.97,1.26],[1.27,1.30,1.35,1.44,1.52,1.58]))     # naissance de l'épaule (pli lumineux de l'aile)
    wd=lambda d:float(np.interp(d,[.10,.11,.125,.15,.19,.25,.35,.60,1.10,1.26],[.97,1.00,1.07,1.12,1.165,1.20,1.218,1.228,1.222,1.205]))
    def zb(d):
        dd=abs(d-da);return max(.845,ZA+math.sqrt(RA*RA-dd*dd)) if dd<RA else .845
    def ring(d,k=1.):
        w=wd(d)*k;zt=top(d);zs=sh(d);rz=zt-.012-zs;rx=min(.34,w-.45);b=zb(d);H=[]
        H.append((w-.03,b));H.append((w,b+.03))
        for i in range(9):a=math.pi/2*i/8;H.append((w-rx+rx*math.cos(a),zs+rz*math.sin(a)))      # flanc vertical puis épaule
        dz=.020*_rmp(d,.13,.30)*(1-_rmp(d,1.05,1.22))
        H+=[(.60,zt-.004),(.47,zt),(.425,zt+dz*.15),(.405,zt+dz*.85),(.38,zt+dz),(.20,zt+dz+.004)]
        P=[(0.,b)]+H[:1]+H[1:]+[(0.,zt+dz+.006)]
        full=P+[(-y,z) for y,z in P[::-1][1:-1]]
        return [(X_(d),y,z) for y,z in full]
    ds=[.10,.11,.118,.13,.15,.18]+list(np.arange(.20,1.27,.035))+[1.26]
    R=[ring(.098,.965)]+[ring(d) for d in ds[1:]]
    o=loft_rings('hood',R,PA,caps=False,smooth=True)
    for r,nm in((R[0],'hood'),(R[-1],'hood')):solid(nm,[tuple(p) for p in r],[tuple(range(len(r)))],PA,False)
    box('hood',X_(.14)-X_(1.24),1.86,.62,((X_(.14)+X_(1.24))/2,0,1.10),DK,.02,seg=1)              # intérieur sombre (moteur, passages de roue)
    S['tw_arch']=(RA,ZA);return R
def tw_x(S,m):
    """Ford F-650 Super Duty cabine simple 158 po (2017-2021) en dépanneuse intégrée 12 t, sans marque : capot basculant avec ailes,
    grande calandre chromée en relief (cadre, deux barres verticales, trois ouvertures à nid d'abeille profondes), phares verticaux dans les ailes,
    pare-chocs acier chromé en volume à trois ouvertures, crochets de remorquage, cabine (pare-brise, vitres de portes, rétroviseurs de remorquage,
    marchepieds, poignées, feux de gabarit), rampe de gyrophares sur le toit, châssis visible, carrosserie de dépannage (coffres latéraux, ridelles,
    garde-corps), grue (tourelle, deux treuils, flèche télescopique, vérin, câbles, moufles et crochets), lève-roues replié avec fourches,
    feux, gyrophares et leviers de commande arrière, plaque, roues avant simples et arrière jumelées (alu 22,5 po), garde-boue et bavettes"""
    mm_(m);L=S['L'];W=S['W'];X_=lambda d:L/2-d;xf,xr,wr=S['xf'],S['xr'],S['wr'];PA=m['PA'];GL=m['GL'];TR=m['TR'];DK=m['DK'];CH=m['CH']
    tw_hood(S,m)
    GB=M('grillebg',(.008,.008,.008),0,.6);HX=M('honey',(.006,.006,.007),0,.7);HB_=M('honeyb',(.16,.16,.17),.8,.35);AL=M('dplate',(.62,.63,.65),1.,.42);GV=M('galva',(.55,.56,.57),.9,.4)
    BM=M('boomc',(.10,.11,.12),.3,.45);CB=M('cable',(.05,.05,.05),.6,.5);YK=M('knob',(.85,.62,.04),0,.4);AN=M('anthr',(.040,.042,.046),0,.55)
    CHR=M('reflc',(.75,.76,.78),1.,.15);AMB=M('amberl',(1.,.45,.03),0,.15,emit=(1,.42,.02),es=1.2);RV=M('revl',(.9,.9,.88),0,.15)
    # ================= châssis : longerons, essieux, pont, réservoir et coffre à batteries avec marchepieds, silencieux
    for sy in(1,-1):box('rail',X_(.30)-(-L/2+.40),.09,.26,((X_(.30)+(-L/2+.40))/2,sy*.44,.80),DK,.008,seg=1)
    for x in np.arange(-L/2+.6,X_(.5),.85):box('rail',.08,.88,.16,(x,0,.80),DK,.008,seg=1)
    box('rail',.14,1.70,.12,(xf,0,wr+.03),DK,.02,seg=1)
    box('rail',.22,1.50,.20,(xr,0,wr),DK,.03,seg=1);bpy.ops.mesh.primitive_uv_sphere_add(radius=.22,location=(xr,0,wr),segments=20,ring_count=10);o=bpy.context.object;o.name='rail';o.data.materials.append(DK)
    rod('rail',(xr+.2,0,wr+.04),(X_(1.40),0,.66),.05,GV,10)
    for sy in(1,-1):
        for k in range(3):box('rail',.9-.1*k,.08,.025,(xr,sy*.44,wr+.18+.03*k),DK,.004,seg=1)      # lames de ressort
    # réservoir (gauche) et coffre à batteries (droite) sous la porte, avec deux marches antidérapantes
    cyl('fuelt',.25,.95,(X_(1.95),.80,.60),(0,math.pi/2,0),AL,28,.03,2)
    for x in(X_(1.60),X_(2.30)):box('fuelt',.05,.30,.56,(x,.80,.60),DK,.006,seg=1)
    box('batt',.95,.42,.44,(X_(1.95),-.80,.60),DK,.03,seg=2)
    for sy in(1,-1):
        box('step',.72,.24,.035,(X_(1.95),sy*.98,.60),AL,.006,seg=1)
        for d in(1.62,2.28):box('step',.04,.26,.22,(X_(d),sy*.97,.50),DK,.006,seg=1)
        box('step',.70,.24,.035,(X_(1.95),sy*.98,.40),AL,.006,seg=1)
    cyl('exh',.15,.55,(X_(2.05),-.62,.48),(0,math.pi/2,0),M('silenc',(.30,.30,.31),.8,.5),20)
    rod('exh',(X_(2.32),-.62,.48),(X_(2.75),-.80,.42),.045,CH,12)
    # ================= pare-chocs avant : acier chromé épais, retours, trois ouvertures, plaque, crochets de remorquage
    zb0,zb1=.48,.84;HB=[(1.13,.20),(1.17,.15),(1.175,.06),(1.15,.012),(.9,.002),(0,0.)];Q=[(y,d) for y,d in HB]+[(-y,d) for y,d in HB[::-1][1:]]
    prism_z('bumper',[(X_(d+.005),y) for y,d in Q]+[(X_(.22),-1.13),(X_(.22),1.13)],zb0,zb1,CHR,bev=.02)
    box('bumper',.05,2.26,.04,(X_(.05),0,zb0+.005),AN,.006,seg=1)
    box('bumper',.04,2.24,.012,(X_(-.002),0,zb1-.03),M('bumpl',(.62,.63,.65),1.,.2),.004,seg=1)            # pli haut du pare-chocs
    for y0,y1 in((-.87,-.48),(-.35,.35),(.48,.87)):
        box('bumper',.06,y1-y0,.13,(X_(-.008),(y0+y1)/2,.645),GB,.015,seg=2)
        box('bumper',.03,y1-y0-.04,.09,(X_(.06),(y0+y1)/2,.645),DK,.01,seg=1)
    box('bumper',.05,.13,.09,(X_(-.012),0,.645),GV,.008,seg=1)
    for y in(-.46,-.38,.38,.46):cyl('bumper',.012,.012,(X_(-.008),y,.79),(0,math.pi/2,0),GV,10)
    plate(S,'plate',X_(-.006),0,.47,1,.52,.11,m['PL'],TR)
    for sy in(1,-1):                                                                     # crochets de remorquage sous le pare-chocs
        P=[(X_(.12),sy*.60,.47),(X_(-.03),sy*.60,.47),(X_(-.07),sy*.60,.42),(X_(-.05),sy*.60,.37),(X_(-.01),sy*.60,.38)]
        for a,b in zip(P[:-1],P[1:]):rod('bumper',a,b,.022,M('hookr',(.55,.04,.03),.3,.4),10)
    # ================= calandre : cadre chromé massif en relief (bandeau haut cintré lisse, montants, traverse basse), deux barres verticales,
    # trois ouvertures profondes (centrale large, latérales étroites à feu LED) à grille nid d'abeille
    xg=X_(0.);zg0,zg1=.84,1.49;gw=.80
    box('grille',.03,2*gw-.04,zg1-zg0-.06,(xg-.092,0,(zg0+zg1)/2),GB,.01,seg=1)
    for sy in(1,-1):box('grille',.10,.02,zg1-zg0-.06,(xg-.05,sy*(gw-.03),(zg0+zg1)/2),GB,.004,seg=1)
    rings=[]
    for k in range(17):                                                              # bandeau haut cintré (lisse, sans inscription)
        yc=-gw+2*gw*k/16;zt_=zg1+.035*(1-(yc/gw)**2);zb_=1.355
        rings.append([(xg-.17,yc,zb_),(xg-.01,yc,zb_),(xg,yc,zb_+.02),(xg,yc,zt_-.03),(xg-.02,yc,zt_),(xg-.17,yc,zt_+.01)])
    loft_rings('grille',rings,CHR,smooth=True)
    box('grille',.09,2*gw,.075,(xg-.035,0,zg0+.035),CHR,.025,seg=2)
    for sy in(1,-1):
        box('grille',.10,.11,zg1-zg0,(xg-.04,sy*(gw-.055),(zg0+zg1)/2),CHR,.03,seg=2)
        box('grille',.09,.075,1.365-zg0-.05,(xg-.035,sy*.53,(1.365+zg0+.05)/2),CHR,.025,seg=2)
        box('grille',.02,.18,.42,(xg-.072,sy*.655,1.14),HX,.004,seg=1)
        for k in range(13):box('bar',.01,.16,.008,(xg-.062,sy*.655,.94+k*.033),HB_,0,seg=1)
        for k in range(5):box('bar',.01,.008,.40,(xg-.063,sy*(.585+k*.035),1.14),HB_,0,seg=1)
        box('lamp',.02,.11,.025,(xg-.055,sy*.655,.985),M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6),.006,seg=1)
    box('grille',.02,.94,.46,(xg-.072,0,1.125),HX,.004,seg=1)
    for k in range(15):box('bar',.01,.94,.008,(xg-.062,0,.91+k*.031),HB_,0,seg=1)
    for k in range(24):box('bar',.01,.008,.46,(xg-.063,-.46+k*.04,1.125),HB_,0,seg=1)
    box('grille',.10,2*gw,.10,(xg-.13,0,1.41),PA,.02,seg=1)
    # ================= phares verticaux dans les ailes (boîtier chromé, feu de croisement en haut à clignotant orange, projecteur rond en bas)
    for sy in(1,-1):
        yl=.88;xs_=X_(.10)
        box('lamp',.03,.21,.32,(xs_-.005,sy*yl,1.10),GB,.02,seg=2);box('lamp',.03,.19,.30,(xs_+.004,sy*yl,1.10),CHR,.015,seg=2)
        box('lamp',.02,.17,.11,(xs_+.016,sy*yl,1.18),m['LH'],.01,seg=1);box('lamp',.02,.05,.04,(xs_+.02,sy*(yl+.06),1.215),m['LO'],.004,seg=1)
        box('lamp',.02,.17,.13,(xs_+.016,sy*yl,1.03),m['LH'],.01,seg=1)
        for dy in(-.045,.045):ring_tube('lamp',xs_+.02,sy*(yl+dy),1.03,.035,.008,CHR,1,20,.015)
        box('lamp',.05,.012,.025,(X_(.32),sy*1.219,1.25),m['LO'],.005,seg=1)
    # ================= capot et ailes : arête d'épaule, joint de basculement, ouïes
    seam_top(S,[(.05,.56),(.10,.62)],w=.006) if False else None
    for sy in(1,-1):
        box('vent',.18,.012,.05,(X_(1.02),sy*1.226,1.36),GB,.004,seg=1)
    # passages de roue avant : élargisseur et bavette arrière d'aile (jusqu'à .43)
    for sy in(1,-1):
        Ra,Za=S['tw_arch'];a0=math.degrees(math.asin((.86-Za)/Ra));Pk=[(xf-Ra*math.cos(math.radians(a_)),Za+Ra*math.sin(math.radians(a_))) for a_ in np.linspace(a0,-5,8)]
        Pk=Pk+[(X_(1.40),.45),(X_(1.33),.88),(xf-Ra*math.cos(math.radians(a0)),.88)]
        prism_y('flap',Pk if sy>0 else Pk,sy*1.06,sy*1.215,PA)
        box('flap',.02,.14,.35,(X_(1.39),sy*1.13,.45),TR,.004,seg=1)
    # ================= vitrages, montants, ouvrants, poignées
    cpatch(S,'glassw',GL,0,0,1.80,.78,1,0,.004,.012,pw=10,taper=.07,pitch=56,xtop=X_(1.625),pair=False,bez=GB,bw=.03,nr=72)
    side_glass(S,'glassd',GL,[(1.57,1.645),(1.86,1.705),(2.355,1.72),(2.36,2.17),(1.99,2.21),(1.73,1.98)],r=[.03,.08,.03,.05,.05,.03],bez=GB,bw=.016)
    cpatch(S,'glassr',GL,0,1.97,1.30,.36,-1,0,.004,.012,pw=10,pair=False,bez=GB,bw=.02,nr=72)
    seam_side(S,[(1.30,.84),(1.30,1.68)],w=.007);seam_side(S,[(2.53,.84),(2.53,2.15)],w=.007);seam_side(S,[(1.30,.845),(2.53,.845)],w=.007)
    handles_all(S,m,[X_(2.35)],1.21,CH,ln=.18)
    wipers(S,m,2,X_(1.37),.70)
    for sy in(1,-1):
        # rétroviseurs de remorquage : bras tubulaires sur la porte, grand miroir et grand-angle
        a0=(X_(1.40),sy*1.03,2.10);a1=(X_(1.49),sy*1.24,2.10);a2=(X_(1.49),sy*1.24,1.66);a3=(X_(1.40),sy*1.03,1.70)
        rod('arm',a0,a1,.014,DK,10);rod('arm',a1,a2,.014,DK,10);rod('arm',a2,a3,.014,DK,10)
        box('mir',.10,.24,.36,(X_(1.49),sy*1.34,1.97),DK,.04,seg=2);box('mir',.05,.25,.37,(X_(1.52),sy*1.34,1.97),CH,.05,seg=3)
        box('mir',.01,.21,.32,(X_(1.437),sy*1.34,1.97),M('mirg',(.6,.62,.64),1.,.05),0,seg=1)
        box('mir',.09,.22,.15,(X_(1.49),sy*1.34,1.71),DK,.035,seg=2);box('mir',.01,.19,.12,(X_(1.442),sy*1.34,1.71),M('mirg',(.6,.62,.64),1.,.05),0,seg=1)
    # feux de gabarit du pavillon (5) et rampe de gyrophares
    for k in range(5):box('lamp',.05,.09,.035,(X_(1.99),-.40+k*.20,2.265),m['LO'],.01,seg=1)
    zr=2.27;xb=X_(2.30)
    for sy in(1,-1):box('lightbar',.10,.06,.05,(xb,sy*.55,zr+.02),DK,.006,seg=1)
    box('lightbar',.30,1.50,.035,(xb,0,zr+.055),DK,.01,seg=1)
    for k in range(6):
        y=-.62+k*.248;box('beac',.26,.22,.09,(xb,y,zr+.12),AMB if k in(0,2,3,5) else M('beacc',(.85,.87,.9),0,.1,emit=(1,1,1),es=.6),.03,seg=2)
    box('lightbar',.30,1.50,.02,(xb,0,zr+.175),DK,.006,seg=1)
    if TWSCAN:return
    # ================= carrosserie de dépannage : coffres latéraux en un seul caisson avec passage de roue, plateau, ridelles, garde-corps
    xb1=X_(2.66)-.07;xb0=xr-1.25;zt=1.35;R=.66;hw=W/2-.006
    P=[(xb1,.68),(xr+R,.68)]
    for k in range(1,16):a=math.pi*k/16;P.append((xr+R*math.cos(a),wr+.02+R*math.sin(a)*(1 if a>.3 and a<math.pi-.3 else 1)))
    P+=[(xr-R,.68),(xb0+.02,.68),(xb0+.02,zt),(xb1,zt)]
    for sy in(1,-1):
        prism_y('body',P,sy*.98,sy*hw,PA)
        Pf=[];A=[];B=[]
        for k in range(17):
            a=math.pi*k/16;Pf.append((xr+(R+.03)*math.cos(a),sy*(hw-.06),wr+.02+(R+.03)*math.sin(a)));A.append((0,1,0));B.append((math.cos(a),0,math.sin(a)))
        sweepf('guard',Pf,A,B,[(-.07,0),(.08,0),(.08,.05),(-.07,.05)],AN)
        # portes de coffres (deux en avant de la roue, une en arrière), joints, serrures à palette chromées
        for x0,x1,z0 in((xr+.74,(xr+.74+xb1)/2-.02,.76),((xr+.74+xb1)/2+.02,xb1-.05,.76),(xb0+.08,xr-.72,.72)):
            box('tool',x1-x0,.012,zt-.08-z0,((x0+x1)/2,sy*(hw+.004),(zt-.08+z0)/2),PA,.006,seg=1)
            for xx in(x0,x1):box('tool',.012,.01,zt-.08-z0,(xx,sy*(hw+.010),(zt-.08+z0)/2),GB,.002,seg=1)
            for zz in(z0,zt-.08):box('tool',x1-x0,.01,.012,((x0+x1)/2,sy*(hw+.010),zz),GB,.002,seg=1)
            box('tool',.10,.025,.06,((x0+x1)/2,sy*(hw+.018),zt-.20),CH,.008,seg=1)
        box('body',xb1-xb0,.10,.02,((xb0+xb1)/2,sy*(hw-.05),zt+.01),AL,.004,seg=1)              # dessus de coffre en tôle larmée
        # ridelles (lisse basse sur tout le plateau) et feux de position latéraux
        for x in np.arange(xb0+.10,xb1,.55):box('rail',.04,.04,.16,(x,sy*(hw-.06),zt+.09),GV,.006,seg=1)
        rod('rail',(xb0+.08,sy*(hw-.06),zt+.17),(xb1-.04,sy*(hw-.06),zt+.17),.022,GV,10)
        for x in(xb0+.15,xr+.10,xb1-.15):box('lamp',.05,.012,.03,(x,sy*(hw+.008),zt-.04),m['LO'] if x>xr else m['LT'],.004,seg=1)
    box('body',xb1-xb0-.04,1.96,.10,((xb0+xb1)/2,0,zt-.04),AL,.01,seg=1)                         # plateau central en tôle larmée
    box('body',xb1-xb0-.14,.70,.45,((xb0+.12+xb1)/2,0,1.10),DK,.01,seg=1)                                  # tunnel du lève-roues
    # garde-corps / portique avant (protection de cabine) avec gyrophares et projecteurs de travail
    xp=xb1-.06
    for sy in(1,-1):
        box('boombase',.10,.10,1.05,(xp,sy*1.00,zt+.52),BM,.012,seg=1)
        box('lamp',.06,.12,.10,(xp-.06,sy*.85,2.32),CH,.01,seg=1);box('lamp',.01,.10,.08,(xp-.09,sy*.85,2.32),m['LH'],.004,seg=1)
    for z in(1.78,2.36):box('boombase',.10,2.10,.10,(xp,0,z),BM,.012,seg=1)
    for k in range(7):box('boombase',.03,.03,.58,(xp,-.75+k*.25,2.07),BM,.004,seg=1)
    for sy in(1,-1):beacon(S,m,xp,sy*.70,2.41,r=.075)
    # ================= grue : tourelle, deux treuils, flèche télescopique, vérin, câbles, moufles et crochets
    xt0,xt1=xr+.35,xr+1.35;zb=1.98
    prism_y('boombase',[(xt0,zt),(xt1,zt),(xt1,1.72),(xt1-.20,zb-.05),(xt0+.25,zb-.05),(xt0,1.62)],-.24,.24,BM)
    xw=xr+.95
    for sy in(1,-1):
        cyl('winch',.15,.28,(xw,sy*.42,1.70),(math.pi/2,0,0),M('drum',(.20,.21,.22),.6,.4),24)
        for o in(-.15,.15):cyl('winch',.21,.03,(xw,sy*(.42+o),1.70),(math.pi/2,0,0),BM,24)
        cyl('winch',.08,.16,(xw,sy*.66,1.70),(math.pi/2,0,0),GV,16)                                 # moteur hydraulique
        box('winch',.50,.06,.40,(xw,sy*.26,1.58),BM,.01,seg=1)
        cyl('winch',.155,.20,(xw,sy*.42,1.70),(math.pi/2,0,0),CB,24)                                # câble enroulé
    xp0=xt1-.10;xh=xb0+.02;zh=zb+.10
    box('boom',xp0-(xr-.75),.30,.30,((xp0+xr-.75)/2,0,zb),BM,.02,seg=2)                             # flèche (caisson extérieur)
    box('boom',(xr-.60)-(xh+.18),.24,.24,(((xr-.60)+(xh+.18))/2,0,zb+.02),GV,.015,seg=2)            # élément télescopique
    prism_y('boom',[(xh-.10,zh-.28),(xh+.30,zh-.18),(xh+.30,zh+.17),(xh-.05,zh+.20),(xh-.18,zh+.05)],-.17,.17,BM)   # tête de flèche
    for sy in(1,-1):
        cyl('boom',.13,.05,(xh,sy*.10,zh-.02),(math.pi/2,0,0),GV,24)                                # poulies
        rod('cable',(xw-.15,sy*.42,1.84),(xp0-.2,sy*.10,zb+.16),.008,CB,6)
        rod('cable',(xp0-.2,sy*.10,zb+.16),(xh+.05,sy*.10,zh+.11),.008,CB,6)
        rod('cable',(xh-.12,sy*.10,zh-.06),(xh-.12,sy*.10,1.55),.008,CB,6)
        box('hook',.09,.05,.14,(xh-.12,sy*.10,1.50),YK,.015,seg=1)
        bpy.ops.mesh.primitive_torus_add(major_radius=.06,minor_radius=.016,major_segments=20,minor_segments=8,location=(xh-.12,sy*.10,1.37),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='hook';o.data.materials.append(GV)
    rod('boom',(xr+.10,0,zt+.02),(xr-.48,0,zb-.12),.075,BM,16);rod('boom',(xr-.20,0,zb-.10+(-.20-.10)*0),(xr-.48,0,zb-.12),.045,CHR,12)   # vérin de levage
    rod('boom',(xr+.10,0,zt+.02),(xr-.24,0,zb-.13),.075,BM,16);rod('boom',(xr-.24,0,zb-.13),(xr-.50,0,zb-.15),.045,CHR,12)
    # ================= face arrière : panneau, tôle larmée d'angle, feux, gyrophares, leviers de commande, anneaux, plaque
    xe=xb0+.02
    prism_y('bumpr',[(xe,.56),(xe+.10,.56),(xe+.10,zt),(xe,zt)],-.975,-.30,PA);prism_y('bumpr',[(xe,.56),(xe+.10,.56),(xe+.10,zt),(xe,zt)],.30,.975,PA)
    for sy in(1,-1):box('bumpr',.012,hw-.975,zt-.70,(xe-.006,sy*(hw+.975)/2,(zt+.70)/2),PA,.004,seg=1)
    prism_y('bumpr',[(xe,.86),(xe+.10,.86),(xe+.10,zt),(xe,zt)],-.30,.30,PA)                          # panneau arrière (encoche centrale du lève-roues)
    box('bumpr',.06,W-.02,.10,(xe-.02,0,.61),PA,.012,seg=1)
    for sy in(1,-1):
        box('bumpr',.02,.62,.24,(xe-.065,sy*.88,.76),AL,.004,seg=1)
        lr=box('lamp',.025,.20,.085,(xe-.012,sy*.98,.95),m['LT'],.02,seg=2);box('lamp',.025,.16,.07,(xe-.012,sy*.73,.95),RV,.02,seg=2)
        box('lamp',.02,.12,.04,(xe-.07,sy*.60,.66),m['LT'],.006,seg=1)
        for k in range(6):
            x=xe+.12+(k%2)*.08;y=sy*(.70+.07*k);rod('lever',(x,y,zt+.01),(x-.03,y,zt+.20),.010,GV,8)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.022,location=(x-.03,y,zt+.21),segments=10,ring_count=6);o=bpy.context.object;o.name='lever';o.data.materials.append(YK)
        box('bumpr',.10,.12,.18,(xe-.06,sy*.28,.80),GV,.012,seg=1)                                   # pattes d'arrimage
        bpy.ops.mesh.primitive_torus_add(major_radius=.045,minor_radius=.012,major_segments=16,minor_segments=6,location=(xe-.12,sy*.28,.74),rotation=(0,math.pi/2,0));o=bpy.context.object;o.name='bumpr';o.data.materials.append(GV)
        box('beac',.06,.06,.12,(xe+.05,sy*1.10,zt+.07),DK,.008,seg=1);beacon(S,m,xe+.05,sy*1.10,zt+.13,r=.06)
        box('flap',.02,.56,.50,(xr-R-.04,sy*.92,.40),TR,.004,seg=1)                                  # bavettes
    plate(S,'plate',xe-.09,.48,.80,-1,.30,.15,m['PL'],TR)
    # ================= lève-roues replié : bras sous le tunnel, tête basculante, traverse basse, fourches en L repliées sur la traverse, chaînes
    zl=.50;xl=xe-.20
    box('lift',xe-(xr+.30),.26,.18,((xe+xr+.30)/2,0,zl),BM,.015,seg=2)
    box('lift',.30,.24,.22,(xe-.08,0,zl),BM,.02,seg=2)
    box('lift',.16,1.86,.15,(xl,0,zl),BM,.02,seg=2)
    for sy in(1,-1):
        box('lift',.12,.12,.22,(xl,sy*.98,zl+.02),BM,.012,seg=1)
        box('lamp',.02,.05,.05,(xl-.07,sy*.98,zl+.06),m['LO'],.006,seg=1)
        box('lift',.10,.56,.09,(xl,sy*.55,zl+.13),GV,.01,seg=1)                                      # fourche en L repliée : bras couché sur la traverse
        box('lift',.10,.09,.30,(xl,sy*.31,zl+.30),GV,.01,seg=1)                                      # griffe relevée
        box('lift',.06,.07,.08,(xl-.05,sy*.80,zl+.21),GV,.008,seg=1)                                 # goupille de blocage
        for k in range(5):
            bpy.ops.mesh.primitive_torus_add(major_radius=.02,minor_radius=.006,major_segments=10,minor_segments=4,location=(xe-.09,sy*.16,zl+.30-k*.035),rotation=(0,math.pi/2 if k%2 else 0,0));o=bpy.context.object;o.name='lift';o.data.materials.append(GV)

def rim_ik(x,y,r,wd,side,r0,dark):
    """jante acier 20 pouces d'autocar des années 1960 et enjoliveur chromé : couronne à 24 fentes rayonnantes, dôme central"""
    ST=M('steelik',(.55,.55,.52),.5,.4);CHI=M('chromeik',(.80,.80,.80),1,.12);yf=y+side*(wd/2-.015)
    cyl('barrel',r0*.98,wd*.62,(x,y,r),(math.pi/2,0,0),dark,48)
    bpy.ops.mesh.primitive_torus_add(major_radius=r0*.975,minor_radius=.012,major_segments=48,minor_segments=8,location=(x,yf,r),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='rimlip';o.data.materials.append(ST)
    for p in o.data.polygons:p.use_smooth=True
    sg=side
    lathe('disc',[(r0*.95,0),(r0*.90,sg*.010),(r0*.80,sg*.030),(r0*.52,sg*.045),(r0*.44,sg*.050),(r0*.36,sg*.072),(r0*.22,sg*.098),(r0*.08,sg*.108),(0,sg*.110)],CHI,(x,yf-sg*.03,r),'y',48)
    for k in range(24):                                   # fentes de la couronne
        a=2*math.pi*k/24;rm=r0*.67;yy=yf-sg*.03+sg*.040
        box('hole',.022,.012,r0*.20,(x+math.cos(a)*rm,yy,r+math.sin(a)*rm),dark,0,(0,-a+math.pi/2,0),seg=1)
def bs_x(S,m):
    """Ikarus 311.24 (1963-1972), sans marque : face plate à calandre chromée en relief (cadre, sept lames, quatre montants) entre deux
    nacelles chromées (phare rond et feu orange), panneau de visite à ouïe, pare-chocs blanc enveloppant à tampons, pare-brise en deux
    parties sous la girouette, essuie-glaces suspendus, rétroviseurs ronds sur bras ; flancs à baguettes chromées, vitres à joint noir
    et coins arrondis, porte passagers à quatre vantaux (flanc droit), porte conducteur (flanc gauche), soutes à bagages, galerie de toit ;
    arrière à lunette en deux parties, échelle d'accès, support de plaque chromé éclairé, feux ronds, trappe, pare-chocs blanc"""
    mm_(m);L=S['L'];W=S['W'];X_=lambda d:L/2-d;xf,xr,wr=S['xf'],S['xr'],S['wr'];PA=m['PA'];GL=m['GL'];TR=m['TR'];CH=m['CH'];DK=m['DK']
    GB=M('grillebg',(.008,.008,.008),0,.6);RBK=M('rubber',(.025,.025,.025),0,.75);WHP=M('bumpw',(.74,.72,.64),0,.35,coat=.6)
    CR=M('box',S['col2'],0,.36,coat=.8);CHR=M('chrome',(.9,.9,.92),1,.08);RK_=M('rackm',(.74,.72,.62),0,.4)
    SIGN=M('signm',(.78,.78,.74),0,.4,emit=(1,.97,.9),es=.08);SEAL=M('sealr',(.22,.03,.03),0,.6)
    R,Lf=-1,1                                               # flanc droit (porte, -y), flanc gauche (conducteur, +y)
    # ---------------- face avant
    xs=lambda y,z:surf(S,y,z,1)
    # pare-chocs blanc enveloppant (z .46-.78) : poutre à arête centrale, retours sur les flancs jusqu'à d=.62, tampons caoutchouc
    PRB=[(-.012,-.165),(.055,-.165),(.072,-.15),(.08,-.11),(.082,.10),(.075,.145),(.055,.165),(-.012,.165)]
    bumper_swept(S,'bumper',.62,PRB,WHP,'f',stop=X_(.40),off=.08,xc=1.2)
    for sd in(1,-1):
        x=xs(sd*.72,.62);box('bumper',.07,.20,.08,(X_(.01),sd*.72,.585),RBK,.02,seg=2)
    plate(S,'plate',X_(.0)+.006,.16,.585,1,.52,.11,m['PL'],TR)
    # nacelles d'optiques chromées (y ±.677, z .71-1.29) : phare rond (z 1.112) et feu orange (z .895)
    for sd in(1,-1):
        y=sd*.677;xb=xs(y,1.0) or X_(.25)
        rings=[]
        for dz in np.linspace(-.305,.305,15):                 # nacelle ovale (superellipse), bombée vers l'avant
            e=max(0.,1-abs(dz/.31)**2.6)**(1/2.6);hw=.148*e+.004;fx=.11*e**.6
            ring=[(xb-.03,y-hw,1.0+dz)]+[(xb+fx*math.sin(t)**.7,y-hw*math.cos(t),1.0+dz) for t in np.linspace(.35,math.pi-.35,9)]+[(xb-.03,y+hw,1.0+dz)]
            rings.append(ring)
        loft_rings('gframe',rings,CHR)
        ring_tube('bezel',xb+.122,y,1.112,.083,.018,CHR,1,28,.03);lens_round('lamp',xb+.128,y,1.112,.084,.03,m['LH'],1,28)
        ring_tube('bezel',xb+.118,y,.895,.066,.014,CHR,1,24,.025);lens_round('lamp',xb+.124,y,.895,.067,.025,m['LO'],1,24)
    # calandre en relief : cadre chromé (y ±.575, z .68-1.30), fond sombre en retrait, sept lames horizontales, quatre montants, sourcil chromé
    xg=xs(0,1.0) or X_(.22)
    box('gframe',.06,1.15,.07,(xg+.03,0,1.27),CHR,.02,seg=3)                     # sourcil haut reliant les nacelles
    box('gframe',.05,1.08,.05,(xg+.025,0,.705),CHR,.015,seg=2)                   # traverse basse
    for sd in(1,-1):box('gframe',.06,.06,.60,(xg+.03,sd*.545,.985),CHR,.018,seg=2)
    box('grille',.02,1.04,.48,(xg-.035,0,1.0),GB,0,seg=1)                         # fond sombre (profondeur 6 cm)
    for k in range(7):box('bar',.05,1.02,.022,(xg+.005,0,.835+k*.063),CHR,.008,seg=2)
    for y in(-.34,-.12,.12,.34):box('bar',.045,.026,.50,(xg,y,1.0),CHR,.008,seg=2)
    # panneau de visite (y ±.34, z 1.27-1.57) légèrement en saillie, ouïe horizontale chromée
    for sd in(1,-1):seam_face(S,[(sd*.34,1.275),(sd*.34,1.56)],1,.008,GB)
    seam_face(S,[(-.34,1.275),(.34,1.275)],1,.008,GB);seam_face(S,[(-.34,1.56),(.34,1.56)],1,.008,GB)
    xp=xs(0,1.33) or xg;box('grille',.02,.52,.04,(xp-.004,0,1.335),GB,0,seg=1);box('gframe',.03,.56,.012,(xp+.008,0,1.36),CHR,.004,seg=1);box('gframe',.03,.56,.010,(xp+.008,0,1.31),CHR,.004,seg=1)
    # clignotants ronds orange aux coins (z 1.45), baguette chromée sous le pare-brise (z 1.585), poignées de maintien
    for sd in(1,-1):
        y=sd*1.0;x=xs(y,1.45)
        if x:ring_tube('bezel',x+.004,y,1.45,.045,.012,CHR,1,20,.02);lens_round('lamp',x+.008,y,1.45,.046,.02,m['LO'],1,20)
        y=sd*.45;x=xs(y,1.655)
        if x:
            for dy in(-.07,.07):rod('hdl',(x,y+dy,1.655),(x+.035,y+dy,1.655),.008,CHR,8)
            rod('hdl',(x+.035,y-.075,1.655),(x+.035,y+.075,1.655),.009,CHR,8)
    TRIMP=[(-.004,-.012),(.008,-.011),(.012,0),(.008,.011),(-.004,.012)]
    bumper_swept(S,'trim',1.60,TRIMP,CHR,'f',stop=X_(.50),off=.0,xc=1.0)
    # pare-brise en deux parties (y .045-.95, z 1.67-2.22), montant central couleur caisse, girouette au-dessus, essuie-glaces suspendus
    for sd in(1,-1):
        side_=(sd,)
        cpatch(S,'glassw',GL,.497,1.945,.905,.55,1,0,.003,.012,pw=7,bez=GB,bw=.014,nr=64,sides=side_)
    cpatch(S,'bezel',GB,0,2.395,.90,.24,1,0,.006,.02,pw=10,pair=False)
    cpatch(S,'sign',SIGN,0,2.395,.82,.17,1,0,.010,.02,pw=10,pair=False)
    for y in(-.55,.42):
        x=xs(y,2.24)
        if x:
            cyl('wiper',.018,.03,(x+.012,y,2.245),(0,math.pi/2,0),DK,12)
            a=math.radians(-28 if y<0 else 30);p0=Vector((x+.022,y,2.245));p1=p0+Vector((0,math.sin(a)*.42,-math.cos(a)*.42))
            rod('wiper',p0,p1,.007,DK,6);box('wiper',.012,.012,.40,(float(p1.x)+.004,float(p1.y),float(p1.z)+.18),TR,0,(math.radians(-math.degrees(a)),0,0),seg=1)
    # rétroviseurs ronds sur bras chromés (pris au coin du pavillon), feux de gabarit orange aux coins du pavillon
    for sd in(1,-1):
        y0=rside(S,X_(.50),2.36,sd) or 1.12
        a0=(X_(.50),sd*(y0+.005),2.36);a1=(X_(.38),sd*1.30,2.38);a2=(X_(.36),sd*1.33,2.30)
        rod('arm',a0,a1,.012,CHR,10);rod('arm',a1,a2,.012,CHR,10)
        lathe('mir',[(0,-.03),(.055,-.028),(.075,-.012),(.08,0),(.075,.008)],DK,(X_(.36),sd*1.33,2.22),'x',24)
        cyl('mir',.07,.006,(X_(.36)-.012,sd*1.33,2.22),(0,math.pi/2,0),M('mirg',(.6,.62,.64),1.,.05),24)
        y=rside(S,X_(.55),2.42,sd)
        if y:box('lamp',.06,.025,.035,(X_(.55),sd*(y+.008),2.42),m['LO'],.008,seg=1)
    # ---------------- flancs : vitres au contour relevé (d depuis le nez, z), joint noir, coins arrondis
    WR=[(1.15,1.87),(2.88,4.04),(4.16,5.06),(5.18,6.41),(6.54,7.41)]
    WLf=[(.97,1.72),(1.82,2.78),(2.88,4.04),(4.16,5.06),(5.18,6.41),(6.54,7.41)]
    for sides,lst in(((R,),WR),((Lf,),WLf)):
        for a,b in lst:
            side_glass(S,'glassd',GL,[(a,1.71),(b,1.71),(b,2.25),(a,2.25)],r=.08,bez=CHR,bw=.028,sides=sides)
            side_glass(S,'trim',CHR,[(a+.02,1.845),(b-.02,1.845),(b-.02,1.855),(a+.02,1.855)],r=.003,proud=.009,sides=sides)   # traverse de la vitre coulissante
    for sd in(R,Lf):
        side_glass(S,'glassd',GL,[(.42,1.66),(1.06,1.69),(1.06,2.24),(.50,2.24)],r=[.06,.06,.07,.16],bez=CHR,bw=.028,sides=(sd,))   # vitre avant (porte conducteur à gauche)
        side_glass(S,'glassq',GL,[(7.53,1.71),(7.89,1.71),(7.97,2.10),(7.92,2.24),(7.53,2.25)],r=[.06,.10,.12,.08,.06],bez=CHR,bw=.028,sides=(sd,))   # vitre de custode arrière
    # porte passagers (flanc droit, d 2.29-2.95, z .42-2.25) : quatre vantaux pliants à hautes vitres, joints rouges, mains courantes
    seam_side(S,[(2.01,2.26),(2.01,.42)],.012,GB,sides=(R,));seam_side(S,[(2.71,2.26),(2.71,.42)],.012,GB,sides=(R,));seam_side(S,[(2.01,2.26),(2.71,2.26)],.012,GB,sides=(R,))
    for k in range(4):
        a=2.03+k*.165;b=a+.165
        side_glass(S,'glassd',GL,[(a+.03,1.40),(b-.03,1.40),(b-.03,2.18),(a+.03,2.18)],r=.06,bez=GB,bw=.012,sides=(R,))
        if k in(1,3):seam_side(S,[(a,2.24),(a,.44)],.016,SEAL,sides=(R,))
        if k==2:seam_side(S,[(a,2.24),(a,.44)],.010,GB,sides=(R,))
    for d in(2.10,2.64):
        y=rside(S,X_(d),1.2,R)
        if y:rod('hdl',(X_(d),-(y+.03),.95),(X_(d),-(y+.03),1.70),.011,M('brass',(.55,.42,.16),1.,.3),10)
    box('step',.66,.20,.04,(X_(2.36),-(W/2-.08),.40),CHR,.01,seg=1)
    # porte conducteur (flanc gauche, d .55-1.32) : joints, poignée
    seam_side(S,[(1.09,2.27),(1.09,.44)],.010,GB,sides=(Lf,));seam_side(S,[(.40,.44),(1.09,.44)],.010,GB,sides=(Lf,));seam_side(S,[(.40,2.20),(.40,.44)],.010,GB,sides=(Lf,))
    handle(S,X_(.98),1.45,Lf,CHR,.12)
    # baguettes chromées : ceinture (z 1.645), basse (z 1.03, interrompue par la porte), gouttière de pavillon (z 2.31)
    for sd in(R,Lf):
        side_strip(S,'trim',X_(8.10),X_(.50),1.645,.022,sd,CHR,.006,.10)
        if sd==R:side_strip(S,'trim',X_(8.15),X_(2.73),1.03,.020,sd,CHR,.006,.10);side_strip(S,'trim',X_(1.99),X_(.30),1.03,.020,sd,CHR,.006,.10)
        else:side_strip(S,'trim',X_(8.15),X_(.30),1.03,.020,sd,CHR,.006,.10)
        side_strip(S,'trim',X_(7.88),X_(.55),2.315,.018,sd,CHR,.008,.10)
        # clignotant latéral, feu de gabarit arrière
        y=rside(S,X_(1.18),1.40,sd)
        if y:cyl('lamp',.032,.02,(X_(1.18),sd*(y+.01),1.40),(math.pi/2,0,0),m['LO'],16)
        y=rside(S,X_(7.96),2.40,sd)
        if y:cyl('lamp',.03,.02,(X_(7.96),sd*(y+.008),2.40),(math.pi/2,0,0),M('redm',(.6,.03,.02),0,.3,emit=(1,.1,.05),es=.3),16)
    # soutes à bagages (gauche : trois portillons, le premier à ouïes ; droite : un portillon) et trappe à carburant (droite)
    for sides,lst in(((Lf,),[(1.74,2.73),(2.83,3.94),(4.04,4.96)]),((R,),[(4.04,4.96)])):
        for a,b in lst:
            seam_side(S,[(a,.50),(b,.50),(b,.96),(a,.96)],.010,GB,closed=True,sides=sides)
            for d in(a+.10,b-.10):
                y=rside(S,X_(d),.53,sides[0])
                if y:cyl('hdl',.012,.012,(X_(d),sides[0]*(y+.004),.53),(math.pi/2,0,0),CHR,10)
    for k in range(5):
        for d0 in(1.96,2.16):side_glass(S,'trim',GB,[(d0,.80-k*.035),(d0+.10,.80-k*.035),(d0+.10,.815-k*.035),(d0,.815-k*.035)],r=.004,proud=.003,sides=(Lf,))
    side_glass(S,'trim',TR,[(3.23,.61),(3.35,.61),(3.35,.70),(3.23,.70)],r=.02,proud=.004,sides=(R,))
    # garde-boue noirs derrière les roues
    for x in(xf,xr):
        for sd in(1,-1):box('flap',.015,.30 if x==xr else .22,.36,(x-wr-.10,sd*(S['wyA'][0 if x==xf else 1]+(.0 if x==xf else .06)),.30),RBK,.004,seg=1)
    # ---------------- pavillon : galerie tubulaire (d 2.20-7.98) : longerons bas et hauts sur montants, extrémité avant recourbée en patin, lattes ; trappes
    def zt(d,y):return rtop(S,X_(d),y) or 2.80
    yr=.95;dA,dB=1.90,7.80;hz=.31;posts=list(np.arange(dB,2.3,-.72));zu=lambda d:zt(d,yr)+hz
    for sd in(1,-1):
        Pl=[(X_(d),sd*yr,zt(d,yr)+.08) for d in np.arange(dA+.15,dB+.01,.30)]
        for a_,b_ in zip(Pl[:-1],Pl[1:]):rod('rr',a_,b_,.013,RK_,8)
        arc=[(X_(dA+.38-.38*math.sin(t)),sd*yr,zt(dA+.38-.38*math.sin(t),yr)+.02+(zu(dA+.38)-zt(dA+.38,yr)-.02)*math.cos(t)) for t in np.linspace(0,math.pi/2,7)]
        Pu=[(X_(d),sd*yr,zu(d)) for d in list(np.arange(dB,dA+.38,-.30))]+arc
        for a_,b_ in zip(Pu[:-1],Pu[1:]):rod('rr',a_,b_,.015,RK_,8)
        for d in posts:rod('foot',(X_(d),sd*yr,zt(d,yr)-.01),(X_(d),sd*yr,zu(d)),.014,RK_,8)
        rod('foot',(X_(dA+.15),sd*yr,zt(dA+.15,yr)-.01),(X_(dA+.15),sd*yr,zt(dA+.15,yr)+.09),.014,RK_,8)
    for d in np.arange(dB,dA+.2,-.45):                     # traverses : suivent le bombé du pavillon
        P=[(X_(d),y,zt(d,abs(y))+(.08 if abs(y)>.9 else .06)) for y in(-yr,-.45,0,.45,yr)]
        for a_,b_ in zip(P[:-1],P[1:]):rod('rr',a_,b_,.011,RK_,8)
    rod('rr',(X_(dB),-yr,zu(dB)),(X_(dB),yr,zu(dB)),.015,RK_,8)
    for y in(-.45,.45):
        P=[(X_(d),y,zt(d,y)+.075) for d in np.arange(dA+.25,dB+.01,.45)]
        for a_,b_ in zip(P[:-1],P[1:]):rod('rr',a_,b_,.011,RK_,8)
    for d,ln in((1.30,.95),(2.80,.85)):box('ac',ln,.62,.05,(X_(d),0,zt(d,0)+.015),CR,.02,seg=2)
    # ---------------- arrière
    xs_=lambda y,z:surf(S,y,z,-1)
    for sd in(1,-1):
        cpatch(S,'glassr',GL,.49,1.965,.86,.47,-1,0,.004,.012,pw=7,bez=GB,bw=.022,nr=64,sides=(sd,))
    bumper_swept(S,'trim',1.645,TRIMP,CHR,'r',stop=X_(8.10),off=.0,xc=1.0)
    for sd in(1,-1):                                         # feux ronds : orange (z 1.06) et rouge (z .90) aux coins ; feu de recul blanc
        y=sd*.97
        for z,mt in((1.06,m['LO']),(.90,m['LT'])):
            x=xs_(y,z)
            if x:ring_tube('bezel',x-.004,y,z,.052,.014,CHR,-1,22,.025);lens_round('tl' if mt is m['LT'] else 'lamp2',x-.008,y,z,.053,.025,mt,-1,22)
    x=xs_(.78,.83)
    if x:ring_tube('bezel',x-.004,.78,.83,.048,.012,CHR,-1,20,.02);lens_round('rlamp2',x-.008,.78,.83,.049,.02,M('revl',(.85,.85,.82),0,.2,emit=(1,1,.95),es=.15),-1,20)
    # trappe arrière (y ±.56, z .67-1.08) et poignée
    seam_face(S,[(-.60,.68),(.60,.68),(.60,1.07),(-.60,1.07),(-.60,.68)],-1,.010,GB)
    x=xs_(0,.95)
    if x:box('hdl',.025,.14,.03,(x-.012,0,.95),CHR,.008,seg=1)
    # support de plaque chromé en U à capot d'éclairage, plaque à deux lignes (y +.20, z 1.28)
    yp=.04;x=xs_(yp,1.28) or X_(8.40)
    P=[];A=[];B=[]
    for k in range(13):
        t=math.pi*k/12;P.append((x-.03,yp+.27*math.cos(t),1.39-.17*math.sin(t)));A.append((1,0,0));B.append((0,math.cos(t),-math.sin(t)))
    sweepf('trim',P,A,B,[(-.03,-.012),(.03,-.012),(.03,.012),(-.03,.012)],CHR)
    box('trim',.10,.40,.04,(x-.05,yp,1.40),CHR,.015,seg=2)
    plate(S,'plate',x-.02,yp,1.27,-1,.34,.20,m['PL'],TR)
    # échelle d'accès (y +.20) : montants qui suivent la face arrière puis l'arrondi du pavillon jusqu'à la galerie, barreaux
    for oy in(-.16,.16):
        pts=[]
        for z in np.arange(1.42,2.33,.06):
            xx=xs_(yp+oy,z)
            if xx is None:break
            pts.append((xx-.10,yp+oy,z))
        pts+=[(X_(d),yp+oy,zt(d,yp+oy)+.09) for d in(8.30,8.20,8.10,8.0)]+[(X_(dB),yp+oy,max(zu(dB),zt(dB,yp+oy)+.10))]
        for a,b in zip(pts[:-1],pts[1:]):rod('ladder',a,b,.014,RK_,8)
        rod('ladder',pts[0],(pts[0][0]+.08,pts[0][1],pts[0][2]-.02),.012,RK_,8)
    for z in np.arange(1.50,2.55,.24):
        xx=xs_(yp,z)
        if xx:rod('ladder',(xx-.10,yp-.16,z),(xx-.10,yp+.16,z),.011,RK_,8)
    # pare-chocs arrière blanc enveloppant (z .44-.69), tampons, catadioptres, crochet
    bumper_swept(S,'bumpr',.565,[(-.012,-.125),(.045,-.12),(.065,-.08),(.07,0),(.065,.08),(.045,.12),(-.012,.125)],WHP,'r',stop=X_(7.85),off=.08,xc=1.2)
    for sd in(1,-1):
        box('bumpr',.07,.20,.07,(X_(8.535),sd*.62,.565),RBK,.02,seg=2)
        cyl('tl',.03,.012,(X_(8.545),sd*.98,.56),(0,math.pi/2,0),m['LT'],16)
    box('bumpr',.10,.05,.08,(X_(8.56),0,.40),DK,.01,seg=1)
def mv_x(S,m):
    """Mustang GT (S650, 2024), sans marque : contours relevés sur le plan coté (profil, face, arrière, dessus) puis recoupés avec les photos de la GT ;
    vitrages, montant B, lignes d'ouvrants, rétroviseurs, face avant (nez de requin, calandre, optiques à trois cellules, prises d'air, lame) et
    arrière (feux à trois barres, becquet de malle, creux de plaque, jupe noire, quatre sorties d'échappement, diffuseur)"""
    mm_(m);L=S['L'];HW=S['W']/2;xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL']
    yp=lambda *a,**k:ypatch(*a,**{'nmin':.18,**k})                                                      # pièces plaquées : un appui rasant (angle, montant) est refusé, la pièce s'arrête net
    GB=M('grillebg',(.008,.008,.008),0,.85);PB=M('pianob',(.005,.005,.006),0,.05,coat=1.);BK=M('bumpblk',(.03,.03,.033),0,.8);GM=M('grillemesh',(.05,.05,.056),.7,.3)
    if not EXPORT:                                                                                 # rendu : vernis net, verre teinté, pneus de route (le jeu garde ses propres matières)
        pb=PA.node_tree.nodes['Principled BSDF'];pb.inputs['Roughness'].default_value=.26;pb.inputs['Metallic'].default_value=.5;pb.inputs['Coat Roughness'].default_value=.012
        for nd in PA.node_tree.nodes:
            if nd.bl_idname=='ShaderNodeBump':nd.inputs['Strength'].default_value=.015
        gb=GL.node_tree.nodes['Principled BSDF'];gb.inputs['Base Color'].default_value=(.011,.016,.019,1);gb.inputs['Roughness'].default_value=.02;gb.inputs['Coat Weight'].default_value=.55;gb.inputs['Coat Roughness'].default_value=.0
        TY=M('tyrempv',(.017,.017,.019),0,.74);tb=TY.node_tree.nodes['Principled BSDF'];nz=TY.node_tree.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=420;bp=TY.node_tree.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.12
        TY.node_tree.links.new(nz.outputs['Fac'],bp.inputs['Height']);TY.node_tree.links.new(bp.outputs['Normal'],tb.inputs['Normal'])
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and ob.name.split('.')[0]=='tyre':ob.data.materials.clear();ob.data.materials.append(TY)
    # ================= vitrages : contours du plan coté (vitre de porte, montant B, custode, pare-brise, lunette) =================
    side_glass(S,'glassd',GL,[(1.865,0.992),(1.983,1.068),(2.083,1.127),(2.170,1.173),(2.254,1.211),(2.325,1.238),(2.398,1.260),(2.474,1.276),(2.566,1.287),(2.673,1.292),(2.779,1.290),(2.886,1.282),(3.031,1.264),(3.118,1.249),(3.031,0.999),(2.975,0.996),(2.680,0.991),(2.162,0.989)],r=.005,bez=GB,bw=.012)
    side_glass(S,'glassd',GL,[(3.143,1.245),(3.180,1.238),(3.328,1.207),(3.561,1.147),(3.575,1.142),(3.579,1.137),(3.562,1.104),(3.550,1.089),(3.530,1.076),(3.500,1.065),(3.435,1.051),(3.307,1.029),(3.203,1.014),(3.096,1.003),(3.059,1.001)],r=.005,bez=GB,bw=.012)
    side_glass(S,'trim',PB,[(3.029,0.993),(3.120,1.255),(3.145,1.250),(3.057,0.995)],r=.002,proud=.005)                                         # montant B laqué noir
    yring(S,'glassw',GB,[(2.000,-0.213,1.034),(2.000,-0.662,1.020),(2.000,-0.662,1.024),(2.000,-0.662,1.029),(2.000,-0.662,1.037),(2.000,-0.662,1.058),(2.000,-0.662,1.092),(2.000,-0.632,1.224),(2.000,-0.611,1.260),(2.000,-0.601,1.268),(2.000,-0.589,1.273),(2.000,-0.526,1.284),(2.000,-0.393,1.295),(2.000,-0.234,1.304),(2.000,-0.149,1.306),(2.000,0.153,1.306),(2.000,0.272,1.302),(2.000,0.469,1.289),(2.000,0.558,1.280),(2.000,0.583,1.275),(2.000,0.599,1.269),(2.000,0.609,1.262),(2.000,0.620,1.246),(2.000,0.657,1.167),(2.000,0.662,1.064),(2.000,0.662,1.041),(2.000,0.662,1.028),(2.000,0.662,1.022),(2.000,0.662,1.020),(2.000,0.213,1.034)],.014,.0030,1,.01,False,.003,.05,True)                          # joint de pare-brise (liseré, rien sous le bord bas caché par le capot)
    yp(S,'glassw',GL,[(2.000,-0.213,1.034),(2.000,-0.662,1.020),(2.000,-0.662,1.024),(2.000,-0.662,1.029),(2.000,-0.662,1.037),(2.000,-0.662,1.058),(2.000,-0.662,1.092),(2.000,-0.632,1.224),(2.000,-0.611,1.260),(2.000,-0.601,1.268),(2.000,-0.589,1.273),(2.000,-0.526,1.284),(2.000,-0.393,1.295),(2.000,-0.234,1.304),(2.000,-0.149,1.306),(2.000,0.153,1.306),(2.000,0.272,1.302),(2.000,0.469,1.289),(2.000,0.558,1.280),(2.000,0.583,1.275),(2.000,0.599,1.269),(2.000,0.609,1.262),(2.000,0.620,1.246),(2.000,0.657,1.167),(2.000,0.662,1.064),(2.000,0.662,1.041),(2.000,0.662,1.028),(2.000,0.662,1.022),(2.000,0.662,1.020),(2.000,0.213,1.034)],.0055,1,.03,False,nmin=.08)
    yring(S,'glassr',GB,[(1.400,-0.000,1.112),(1.400,0.223,1.108),(1.400,0.439,1.098),(1.400,0.468,1.100),(1.400,0.481,1.107),(1.400,0.486,1.123),(1.400,0.487,1.194),(1.400,0.485,1.227),(1.400,0.480,1.239),(1.400,0.471,1.247),(1.400,0.457,1.253),(1.400,0.434,1.257),(1.400,0.374,1.263),(1.400,0.187,1.272),(1.400,-0.000,1.275),(1.400,-0.187,1.272),(1.400,-0.374,1.263),(1.400,-0.454,1.253),(1.400,-0.469,1.248),(1.400,-0.478,1.242),(1.400,-0.484,1.233),(1.400,-0.486,1.221),(1.400,-0.486,1.123),(1.400,-0.480,1.107),(1.400,-0.470,1.100),(1.400,-0.437,1.098),(1.400,-0.223,1.108)],.018,.0030,-1,.01,False,.003,.05,False)                         # joint de lunette (liseré)
    yp(S,'glassr',GL,[(1.400,-0.000,1.112),(1.400,0.223,1.108),(1.400,0.439,1.098),(1.400,0.468,1.100),(1.400,0.481,1.107),(1.400,0.486,1.123),(1.400,0.487,1.194),(1.400,0.485,1.227),(1.400,0.480,1.239),(1.400,0.471,1.247),(1.400,0.457,1.253),(1.400,0.434,1.257),(1.400,0.374,1.263),(1.400,0.187,1.272),(1.400,-0.000,1.275),(1.400,-0.187,1.272),(1.400,-0.374,1.263),(1.400,-0.454,1.253),(1.400,-0.469,1.248),(1.400,-0.478,1.242),(1.400,-0.484,1.233),(1.400,-0.486,1.221),(1.400,-0.486,1.123),(1.400,-0.480,1.107),(1.400,-0.470,1.100),(1.400,-0.437,1.098),(1.400,-0.223,1.108)],.0055,-1,.03,False,nmin=.08)
    # ================= lignes d'ouvrants =================
    seam_side(S,[(3.058,1.000),(3.094,0.882),(3.100,0.851),(3.101,0.826),(3.080,0.741),(3.034,0.611),(2.963,0.442),(2.934,0.386),(2.902,0.339),(2.875,0.307),(2.855,0.293),(2.829,0.286),(2.785,0.284),(1.783,0.262),(1.761,0.266),(1.753,0.276),(1.747,0.299),(1.725,0.440),(1.711,0.585),(1.706,0.704),(1.710,0.784),(1.720,0.847),(1.740,0.904),(1.766,0.940),(1.835,0.995),(1.974,1.085),(2.091,1.154),(2.212,1.215),(2.295,1.249),(2.381,1.276),(2.465,1.294),(2.546,1.305),(2.667,1.312),(2.789,1.309),(2.910,1.300),(3.035,1.283),(3.160,1.262),(3.325,1.228),(3.576,1.164),(3.603,1.155),(3.615,1.148),(3.617,1.141),(3.614,1.132),(3.587,1.095),(3.564,1.076),(3.534,1.064),(3.483,1.050),(3.400,1.034),(3.162,0.999),(3.035,0.988),(2.862,0.983),(2.159,0.979)],w=.006,step=.015,off=.004)                                                               # porte
    seam_top(S,[(1.511,0.845),(1.294,0.845),(1.018,0.836),(0.739,0.820)],w=.006,step=.015,off=.004,mid=True)                                                      # capot / ailes
    seam_top(S,[(4.588,0.645),(4.417,0.659),(4.360,0.658),(4.316,0.652),(4.268,0.640),(4.224,0.622),(4.182,0.599),(4.114,0.558)],w=.006,step=.015,off=.004,mid=True)                                                      # malle / ailes arrière
    seam_face(S,[(-0.626,0.752),(-0.587,0.776),(-0.567,0.787),(-0.550,0.792),(-0.525,0.795),(-0.446,0.801),(-0.357,0.804),(0.000,0.808),(0.357,0.804),(0.446,0.801),(0.525,0.795),(0.550,0.792),(0.567,0.787),(0.588,0.776),(0.626,0.752)],1,w=.006,step=.015,off=.004,mid=True)                                                   # bord avant du capot
    # ================= flancs : bas de caisse noir, rétroviseurs, poignées, trappe, feux de gabarit, antenne =================
    SMF=M('sidemkf',(.70,.72,.76),.3,.3);SMR=M('sidemk',(.55,.03,.02),0,.25,emit=(1.,.07,.02),es=.35)
    side_glass(S,'smk',SMF,[(0.581,0.407),(0.579,0.404),(0.557,0.392),(0.552,0.393),(0.549,0.398),(0.555,0.438),(0.563,0.473),(0.580,0.524),(0.583,0.527),(0.586,0.528),(0.607,0.524),(0.609,0.522),(0.610,0.519),(0.591,0.460)],r=.004,proud=.004)                          # feu de gabarit avant
    side_glass(S,'smk',SMR,[(4.077,0.545),(4.077,0.548),(4.079,0.552),(4.096,0.556),(4.100,0.554),(4.105,0.545),(4.121,0.506),(4.133,0.468),(4.143,0.421),(4.142,0.417),(4.140,0.415),(4.135,0.415),(4.117,0.427),(4.109,0.461),(4.102,0.487),(4.092,0.512)],r=.004,proud=.004)                          # feu de gabarit arrière
    for sd in(1,-1):
        side_strip(S,'trim',-.90,.92,.219,.046,sd,BK,.006,.08)                                  # bas de caisse noir
        yb=rside(S,.249,1.03,sd) or HW*.9;mirror_unit(S,m,.249,yb,1.042,sd,PA,1.,0.,bw=.0865,ch=.0465,ln=.18,yo=1.040)
    seam_side(S,[(4.13+.078*math.cos(2*math.pi*k/24),.88+.078*math.sin(2*math.pi*k/24)) for k in range(24)],w=.004,closed=True,sides=(1,))   # trappe de carburant (côté conducteur)
    handles_all(S,m,[-.4775],.826,PA,ln=.15)
    prism_y('ant',[(-0.906,1.333),(-0.906,1.348),(-0.908,1.356),(-0.927,1.385),(-0.929,1.391),(-0.928,1.394),(-0.923,1.397),(-0.905,1.403),(-0.884,1.406),(-0.855,1.406),(-0.827,1.403),(-0.803,1.398),(-0.783,1.392),(-0.764,1.384),(-0.747,1.374),(-0.731,1.361)],-.013,.013,PA,True)                                                   # antenne en aileron de requin
    # ================= face avant (dessin coté : projection orthogonale de la vue de face, lacet nul) =================
    LHM=M('lampmv',(.010,.011,.016),0.,.2,coat=1.,spec=.35);DRY=M('drlyel',(1.,.62,.10),0,.2,emit=(1.,.58,.08),es=1.05);DRW=M('drlwh',(.85,.88,.95),0,.2,emit=(.88,.90,.98),es=1.1)
    GRF=M('framegr',(.045,.047,.052),.5,.2,coat=1.);LHB=M('lampbase',(.075,.078,.088),.85,.24);POD=M('lamppod',(.004,.004,.006),0,.04,coat=1.,spec=.7);RNG=M('lampring',(.62,.64,.68),1.,.16)
    LENS=LHM if EXPORT else thin_glass('lenshead',(.62,.64,.68))                                  # verre de l'optique : feuille transparente en rendu, absent du modèle de jeu
    LH=[(0.080,0.906,0.758),(0.080,0.900,0.714),(0.080,0.894,0.688),(0.080,0.887,0.675),(0.080,0.879,0.668),(0.080,0.857,0.664),(0.080,0.796,0.658),(0.080,0.640,0.648),(0.080,0.613,0.649),(0.080,0.604,0.652),(0.080,0.599,0.656),(0.080,0.583,0.679),(0.080,0.540,0.750),(0.080,0.709,0.755),(0.080,0.875,0.765),(0.080,0.891,0.763)]
    yp(S,'bezel',GB,[(0.080,0.910,0.760),(0.080,0.904,0.714),(0.080,0.898,0.687),(0.080,0.891,0.672),(0.080,0.880,0.664),(0.080,0.857,0.660),(0.080,0.796,0.654),(0.080,0.640,0.644),(0.080,0.613,0.645),(0.080,0.603,0.648),(0.080,0.596,0.653),(0.080,0.579,0.677),(0.080,0.533,0.753),(0.080,0.709,0.759),(0.080,0.875,0.769),(0.080,0.892,0.767)],.004,1,.02)
    yp(S,'lamp',LHB,LH,.0065,1,.02)                                                          # fond d'optique : métal sombre
    cpatch(S,'pod',RNG,0.653,.697,.040,.040,1,0.,.0085,.012,pw=2.,nr=28)                                 # couronne du projecteur
    cpatch(S,'pod',POD,0.653,.697,.036,.036,1,0.,.0100,.012,pw=2.,nr=28)                                 # lentille du projecteur
    cpatch(S,'pod',RNG,0.741,.697,.040,.040,1,0.,.0085,.012,pw=2.,nr=28)                                 # couronne du projecteur
    cpatch(S,'pod',POD,0.741,.697,.036,.036,1,0.,.0100,.012,pw=2.,nr=28)                                 # lentille du projecteur
    cpatch(S,'pod',RNG,0.833,.697,.040,.040,1,0.,.0085,.012,pw=2.,nr=28)                                 # couronne du projecteur
    cpatch(S,'pod',POD,0.833,.697,.036,.036,1,0.,.0100,.012,pw=2.,nr=28)                                 # lentille du projecteur
    yp(S,'drl',DRY,[(.08,0.620,0.732),(.08,0.694,0.732),(.08,0.694,0.748),(.08,0.620,0.748)],.0125,1,.01)    # barre jaune
    yp(S,'drl',DRY,[(.08,0.708,0.736),(.08,0.782,0.736),(.08,0.782,0.752),(.08,0.708,0.752)],.0125,1,.01)    # barre jaune
    yp(S,'drl',DRY,[(.08,0.800,0.741),(.08,0.874,0.741),(.08,0.874,0.757),(.08,0.800,0.757)],.0125,1,.01)    # barre jaune
    cband(S,'drl',DRW,[(0.687,0.727),(0.680,0.691),(0.677,0.683),(0.673,0.677),(0.660,0.673),(0.617,0.667)],.0055,.012,mid=True,closed=False)                                    # filet blanc en U de la cellule
    cband(S,'drl',DRW,[(0.775,0.730),(0.768,0.695),(0.765,0.686),(0.761,0.681),(0.748,0.676),(0.705,0.671)],.0055,.012,mid=True,closed=False)                                    # filet blanc en U de la cellule
    cband(S,'drl',DRW,[(0.868,0.739),(0.861,0.703),(0.858,0.695),(0.854,0.690),(0.842,0.685),(0.798,0.679)],.0055,.012,mid=True,closed=False)                                    # filet blanc en U de la cellule
    if not EXPORT:yp(S,'lens',LENS,LH,.0155,1,.02)
    GO=[(0.080,-0.499,0.749),(0.080,-0.592,0.595),(0.080,-0.603,0.570),(0.080,-0.606,0.553),(0.080,-0.603,0.543),(0.080,-0.593,0.531),(0.080,-0.554,0.497),(0.080,-0.505,0.466),(0.080,-0.490,0.460),(0.080,-0.472,0.456),(0.080,-0.434,0.452),(0.080,-0.332,0.447),(0.080,0.000,0.442),(0.080,0.295,0.446),(0.080,0.447,0.453),(0.080,0.473,0.456),(0.080,0.491,0.460),(0.080,0.528,0.479),(0.080,0.557,0.499),(0.080,0.584,0.521),(0.080,0.600,0.538),(0.080,0.606,0.551),(0.080,0.604,0.569),(0.080,0.592,0.595),(0.080,0.499,0.749)]
    yp(S,'grille',PB,GO,.004,1,.014,False,xcl=.6)                                                     # cadre noir laqué
    GI=[(0.080,-0.469,0.748),(0.080,-0.544,0.620),(0.080,-0.556,0.595),(0.080,-0.560,0.579),(0.080,-0.558,0.572),(0.080,-0.552,0.565),(0.080,-0.528,0.549),(0.080,-0.501,0.538),(0.080,-0.465,0.530),(0.080,-0.382,0.520),(0.080,-0.226,0.516),(0.080,0.192,0.515),(0.080,0.354,0.519),(0.080,0.440,0.526),(0.080,0.497,0.537),(0.080,0.520,0.545),(0.080,0.541,0.556),(0.080,0.554,0.567),(0.080,0.559,0.577),(0.080,0.558,0.590),(0.080,0.550,0.609),(0.080,0.469,0.748)]
    yp(S,'grille',GB,GI,.0065,1,.02,False,xcl=.6)                                                    # ouverture noire
    honey(S,'grille',GM,[(y,z) for d,y,z in GI],.046,.0042,.0115)                                  # maillage en nid d'abeilles (alvéoles de 5 cm)
    cband(S,'gframe',PB,[(.44,.53),(.44,.745)],.020,.020,mid=True,closed=False)                    # montants entre la calandre centrale et les ouïes latérales
    BAR=[(-.03,.440),(.012,.440),(.017,.446),(.018,.455),(.018,.505),(.017,.512),(.012,.518),(-.03,.518)]      # bandeau bas du cadre de calandre (x = 2,37 m)
    skin_loft(S,'bumper',PB,BAR,'f',taper=(.40,.53))
    LO=[(0.090,-0.386,0.412),(0.090,-0.442,0.335),(0.090,-0.467,0.296),(0.090,-0.472,0.282),(0.090,-0.469,0.279),(0.090,-0.460,0.277),(0.090,-0.408,0.274),(0.090,0.408,0.274),(0.090,0.458,0.277),(0.090,0.469,0.279),(0.090,0.472,0.282),(0.090,0.469,0.293),(0.090,0.455,0.316),(0.090,0.387,0.412)]
    yp(S,'grille',GB,LO,.004,1,.03,False)                                                      # prise d'air basse centrale
    honey(S,'grille',GM,[(y,z) for d,y,z in LO],.036,.0038,.0095)
    yp(S,'divider',BK,[(.08,-.05,.272),(.08,.05,.272),(.08,.05,.414),(.08,-.05,.414)],.014,1,.02,False)   # bloc central
    SI=[(0.090,0.650,0.517),(0.090,0.834,0.516),(0.090,0.840,0.516),(0.090,0.840,0.273),(0.090,0.838,0.272),(0.090,0.816,0.270),(0.090,0.556,0.270)]
    yp(S,'grille',PB,SI,.004,1,.012,xcl=.6)                                                          # prises d'air d'angle : cadre noir laqué
    yp(S,'grille',GB,[(0.090,0.658,0.505),(0.090,0.828,0.504),(0.090,0.828,0.284),(0.090,0.815,0.282),(0.090,0.573,0.282)],.0065,1,.012,xcl=.6)
    honey(S,'grille',GM,[(0.820,0.285),(0.815,0.284),(0.576,0.284),(0.632,0.430),(0.820,0.430)],.032,.0036,.0105,pair=True)
    LIP=[(-.03,.220),(.050,.220),(.066,.223),(.071,.233),(.0685,.245),(.045,.253),(.015,.269),(-.03,.271)]   # lame de bouclier : épaisseur et saillie relevées sur le profil du plan
    skin_loft(S,'bumper',BK,LIP,'f',taper=(.40,.74))
    NOSE=[(-.03,.743),(.042,.743),(.048,.749),(.047,.753),(.035,.763),(.002,.783),(-.03,.787)]               # nez de requin : bord de capot en surplomb
    skin_loft(S,'bumper',PA,NOSE,'f',taper=(.50,.66))
    fx=lambda y,z:surf(S,y,z,1) or X_(.05)
    plate(S,'plate',fx(0,.4065)+.012,0,.4065,1,.52,.11,m['PL'],BK)
    # capot : prise d'air trapézoïdale, cadre sombre, fond noir, quatre lamelles et nervure centrale
    tpatch_trap(S,'vent',GRF,X_(.52),X_(.29),.318,.280,proud=.004,nx=8,ny=8)
    tpatch_trap(S,'vent',GB,X_(.505),X_(.305),.302,.266,proud=.0052,nx=8,ny=8)
    for dd in(.480,.438,.396,.354):
        tpatch_trap(S,'louv',GRF,X_(dd),X_(dd-.022),.296-(.52-dd)*.15,.296-(.52-dd+.022)*.15,proud=.0085,nx=1,ny=8)
    zr=rtop(S,X_(.40),0)
    if zr:box('rib',.20,.010,.012,(X_(.40),0,zr+.0065),GRF,.002,seg=1)
    # ================= arrière (dessin coté, vue de dos) =================
    TLN=M('tlbar',(.80,.03,.02),0,.18,emit=(1.,.04,.02),es=.55);RFL=M('refl',(.45,.02,.02),0,.3,emit=(1.,.05,.02),es=.15);EXD=M('exhdark',(.022,.022,.025),.85,.35)
    TS=M('tlsmoke',(.020,.004,.005),0,.06,coat=1.,emit=(1.,.03,.02),es=.006,spec=.25);TLB=M('tlbase',(.10,.012,.012),.12,.42)
    TLENS=TS if EXPORT else thin_glass('lenstail',(.50,.42,.42))                                    # verre fumé : feuille transparente en rendu, absent du modèle de jeu
    DFM=M('diffuser',(.045,.046,.050),.35,.32);SLM=M('slotchr',(.70,.72,.76),1.,.22)
    TL=[(0.070,0.444,0.767),(0.070,0.428,0.855),(0.070,0.439,0.931),(0.070,0.637,0.930),(0.070,0.679,0.928),(0.070,0.706,0.923),(0.070,0.728,0.915),(0.070,0.747,0.900),(0.070,0.767,0.874),(0.070,0.776,0.860),(0.070,0.780,0.849),(0.070,0.781,0.838),(0.070,0.778,0.827),(0.070,0.772,0.813),(0.070,0.763,0.801),(0.070,0.754,0.791),(0.070,0.744,0.783),(0.070,0.733,0.777),(0.070,0.721,0.773),(0.070,0.695,0.769),(0.070,0.638,0.766),(0.070,0.513,0.765)]
    yp(S,'tl',GB,[(0.070,0.441,0.763),(0.070,0.423,0.855),(0.070,0.435,0.935),(0.070,0.637,0.934),(0.070,0.679,0.932),(0.070,0.707,0.927),(0.070,0.730,0.918),(0.070,0.750,0.902),(0.070,0.771,0.876),(0.070,0.779,0.862),(0.070,0.784,0.850),(0.070,0.785,0.838),(0.070,0.782,0.826),(0.070,0.775,0.811),(0.070,0.766,0.798),(0.070,0.757,0.788),(0.070,0.746,0.779),(0.070,0.735,0.774),(0.070,0.722,0.769),(0.070,0.695,0.765),(0.070,0.638,0.762),(0.070,0.513,0.761)],.003,-1,.011)
    yp(S,'tl',TLB,TL,.0055,-1,.011,True,gnorm=True)                                            # fond du feu
    yp(S,'tlbar',TLN,[(0.070,0.657,0.847),(0.070,0.651,0.915),(0.070,0.696,0.912),(0.070,0.702,0.847),(0.070,0.718,0.782),(0.070,0.672,0.780)],.0105,-1,.012)
    yp(S,'tlbar',TLN,[(0.070,0.573,0.848),(0.070,0.567,0.916),(0.070,0.612,0.913),(0.070,0.618,0.848),(0.070,0.634,0.784),(0.070,0.589,0.781)],.0105,-1,.012)
    yp(S,'tlbar',TLN,[(0.070,0.486,0.848),(0.070,0.480,0.916),(0.070,0.525,0.913),(0.070,0.531,0.848),(0.070,0.547,0.783),(0.070,0.502,0.781)],.0105,-1,.012)
    if not EXPORT:yp(S,'tlens',TLENS,[(0.070,0.432,0.832),(0.070,0.428,0.855),(0.070,0.439,0.931),(0.070,0.637,0.930),(0.070,0.679,0.928),(0.070,0.706,0.923),(0.070,0.728,0.915),(0.070,0.747,0.900),(0.070,0.767,0.874),(0.070,0.776,0.860),(0.070,0.780,0.849),(0.070,0.781,0.838),(0.070,0.778,0.827),(0.070,0.772,0.813),(0.070,0.763,0.801),(0.070,0.754,0.791),(0.070,0.744,0.783),(0.070,0.733,0.777),(0.070,0.721,0.773),(0.070,0.695,0.769),(0.070,0.638,0.766),(0.070,0.521,0.765)],.0145,-1,.011,True,gnorm=True,lens=8)
    seam_face(S,[(-0.385,0.554),(-0.304,0.639),(-0.286,0.656),(-0.273,0.665),(-0.260,0.670),(-0.243,0.673),(-0.153,0.674),(0.204,0.674),(0.237,0.673),(0.256,0.671),(0.275,0.664),(0.293,0.651),(0.384,0.554)],-1,w=.007)                                                            # creux de plaque
    plate_rear(S,m,.5825,.52,.11)
    yp(S,'refl',RFL,[(0.090,0.443,0.432),(0.090,0.446,0.428),(0.090,0.450,0.427),(0.090,0.692,0.427),(0.090,0.697,0.430),(0.090,0.699,0.435),(0.090,0.698,0.439),(0.090,0.690,0.449),(0.090,0.685,0.452),(0.090,0.447,0.452),(0.090,0.442,0.450),(0.090,0.439,0.445)],.005,-1,.01)
    SH=[(-.03,.636),(.003,.636),(.02,.664),(.053,.70),(.055,.713),(.048,.724),(.02,.75),(0.,.775),(-.03,.775)]   # rebord au-dessus de la plaque (profil du plan : x = -2,396)
    skin_loft(S,'bumpr',PA,SH,'r',taper=(.62,.80))
    VB=[(-.03,.26),(.0,.262),(.02,.30),(.045,.37),(.062,.44),(.055,.50),(.035,.545),(.0,.558),(-.03,.558)]          # jupe noire : renflement du plan (x = -2,406 à z = 0,44)
    def vbz(y,z):                                                                                 # bord haut de la jupe : suit le dessin (languette de plaque au centre)
        a=abs(y);zt=.45 if a<.245 else (.45+.053*(a-.245)/.015 if a<.26 else (.503+.055*(a-.26)/.14 if a<.40 else (.558 if a<.75 else max(.42,.558-(a-.75)*1.6))))
        return z+(zt-.558)*min(1.,max(0.,(z-.40)/.158))
    skin_loft(S,'bumpr',BK,VB,'r',taper=(.66,.87),ye=.91,zmap=vbz)
    side_glass(S,'trim',BK,[(4.111,0.273),(4.348,0.306),(4.383,0.313),(4.404,0.322),(4.419,0.335),(4.440,0.361),(4.561,0.543),(4.575,0.555),(4.647,0.558),(4.742,0.554),(4.758,0.545),(4.800,0.501)],r=.01,proud=.003)                                             # coin noir de jupe, de chaque côté
    yp(S,'diff',DFM,[(0.090,-0.000,0.420),(0.090,0.268,0.420),(0.090,0.294,0.419),(0.090,0.307,0.416),(0.090,0.318,0.408),(0.090,0.328,0.395),(0.090,0.376,0.306),(0.090,0.397,0.262),(0.090,0.398,0.253),(0.090,0.394,0.248),(0.090,0.379,0.246),(0.090,0.326,0.245),(0.090,-0.326,0.245),(0.090,-0.382,0.246),(0.090,-0.394,0.248),(0.090,-0.398,0.252),(0.090,-0.397,0.262),(0.090,-0.389,0.281),(0.090,-0.333,0.387),(0.090,-0.320,0.406),(0.090,-0.307,0.416),(0.090,-0.294,0.419),(0.090,-0.268,0.420)],.012,-1,.03,False)
    yp(S,'diff',SLM,[(0.090,-0.000,0.314),(0.090,0.192,0.315),(0.090,0.199,0.317),(0.090,0.206,0.322),(0.090,0.236,0.360),(0.090,0.237,0.363),(0.090,0.234,0.365),(0.090,-0.235,0.365),(0.090,-0.237,0.363),(0.090,-0.237,0.361),(0.090,-0.207,0.323),(0.090,-0.200,0.318),(0.090,-0.192,0.315)],.016,-1,.02,False)
    yp(S,'exhh',GB,[(0.090,0.797,0.265),(0.090,0.674,0.265),(0.090,0.666,0.268),(0.090,0.661,0.273),(0.090,0.658,0.279),(0.090,0.657,0.336),(0.090,0.654,0.350),(0.090,0.647,0.365),(0.090,0.636,0.378),(0.090,0.623,0.388),(0.090,0.605,0.396),(0.090,0.587,0.398),(0.090,0.568,0.395),(0.090,0.552,0.389),(0.090,0.538,0.379),(0.090,0.527,0.365),(0.090,0.520,0.351),(0.090,0.517,0.337),(0.090,0.516,0.280),(0.090,0.513,0.273),(0.090,0.509,0.268),(0.090,0.499,0.265),(0.090,0.396,0.265)],.012,-1,.03)                                                              # logements d'échappement
    for sd in(1,-1):                                                                              # quatre sorties d'échappement rondes (deux par côté)
        for y in(.545,.655):
            xs=surf(S,sd*y,.331,-1)
            if xs is not None:
                cyl('exhb',.052,.05,(xs+.012,sd*y,.331),(0,math.pi/2,0),BK,24)
                exhaust(xs+.004,sd*y,.331,.044,.06,EXD,m['DK'])
    LIPT=[(-2.179,0.652),(-2.213,0.571),(-2.257,0.453),(-2.282,0.381),(-2.302,0.306),(-2.313,0.250),(-2.319,0.189),(-2.322,0.000),(-2.319,-0.189),(-2.313,-0.250),(-2.302,-0.306),(-2.282,-0.381),(-2.257,-0.453),(-2.213,-0.571),(-2.179,-0.652)]
    prism_z('lipspoil',LIPT,.968,.990,PA,True,.004)                                               # becquet de malle : lèvre du plan (x = -2,325)
def ml_x(S,m):
    """Mercedes-AMG G 63 (W463A) : volumes relevés sur le plan coté (Getoutlines, AMG G 63 2018) recalé sur les cotes officielles"""
    mm_(m);L=S['L'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];CH=m['CH'];DK=m['DK'];TR=m['TR']
    GB=M('grillebg',(.008,.008,.008),0,.6);SK=M('skidk',(.02,.02,.022),0,.5)
    def bloft(name,pts,mat,ex=3.2,n=20):
        """volume lofté le long de x : pts = [(d, demi-largeur, z bas, z haut)] sections en rectangle arrondi (superellipse), relevées sur les contours du plan"""
        e=2./ex;rings=[]
        for d,hw,zb,zt in pts:
            zc,hz=(zb+zt)/2,(zt-zb)/2;r=[]
            for i in range(n):
                t=2*math.pi*i/n;ct,st=math.cos(t),math.sin(t);r.append((X_(d),hw*np.sign(ct)*abs(ct)**e,zc+hz*np.sign(st)*abs(st)**e))
            rings.append(r)
        return loft_rings(name,rings,mat)
    # --- pare-chocs avant (profil, dessus et face du plan)
    bump_f=bloft('bumper',[(.005,.474,.52,.650),(.02,.490,.474,.673),(.05,.543,.406,.685),(.08,.593,.382,.690),(.11,.640,.375,.700),(.15,.700,.369,.700),(.25,.848,.369,.700),(.35,.915,.369,.700),(.45,.940,.355,.700)],PA)
    # --- pare-chocs arrière
    bump_r=bloft('bumpr',[(4.50,.909,.414,.680),(4.55,.900,.430,.680),(4.58,.876,.440,.684),(4.60,.858,.453,.682),(4.62,.830,.476,.679),(4.64,.750,.506,.677),(4.665,.550,.523,.665)],PA)
    # --- roue de secours (axe en x) sur le hayon : pneu sous housse, du plan (d 4,595 à 4,873, R .388, centre z 1,174, y +.165)
    zs_,ys_,Rs_=1.177,.159,.388
    # pneu entre les plans x -2,397 (face arrière) et -2,194 (bride avant R .36 jusqu'à -2,159), housse arrière : disque R .370 puis moyeu R .317 (cercles de la vue arrière), face arrière à d 4,873
    lathe('spare',[(0,-.0995),(Rs_-.05,-.0995),(Rs_-.02,-.090),(Rs_,-.062),(Rs_,.068),(Rs_-.02,.095),(Rs_-.05,.1035),(0,.1035)],m['RB'],(X_(4.734),ys_,zs_),'x',64)
    lathe('spare',[(0,.1035),(.36,.1035),(.36,.139),(0,.139)],M('spareflange',(.035,.035,.038),0,.55),(X_(4.734),ys_,zs_),'x',64)                       # bride avant (R .36), ligne du plan à x -2,194
    lathe('sparec',[(0,-.0995),(.358,-.0995),(.370,-.104),(.370,-.115),(.358,-.119),(0,-.119)],PA,(X_(4.734),ys_,zs_),'x',64)
    lathe('sparec',[(0,-.119),(.317,-.119),(.317,-.139),(0,-.139)],M('spareboss',(.07,.07,.076),.2,.4),(X_(4.734),ys_,zs_),'x',64)                      # moyeu de la housse (cercle R .317 de la vue arrière)
    def hull2(P):
        P=sorted(set(map(tuple,np.round(P,5))));cr=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);lo=[];up=[]
        for p in P:
            while len(lo)>=2 and cr(lo[-2],lo[-1],p)<=0:lo.pop()
            lo.append(p)
        for p in reversed(P):
            while len(up)>=2 and cr(up[-2],up[-1],p)<=0:up.pop()
            up.append(p)
        return np.array(lo[:-1]+up[:-1])
    # --- vitrages au contour du plan : pare-brise (face #1012), lunette (arrière #1008), vitres de porte avant, de porte arrière et de custode (profil #1018/#1019/#1022)
    def fpoly(P):      # boucle (y,z) du plan -> (yc,zc,w,h,poly normalisé) pour cpatch
        P=_thin(P,.004);ys=[p[0] for p in P];zs=[p[1] for p in P];yc=(min(ys)+max(ys))/2;zc=(min(zs)+max(zs))/2;w=max(ys)-min(ys);h=max(zs)-min(zs)
        return yc,zc,w,h,[((y-yc)/w,(z-zc)/h) for y,z in P]
    Ld=lambda k:[(L/2-p[0],p[1]) for p in PL(k)]       # courbe de profil du plan (x,z) -> (d depuis le nez, z)
    yc,zc,w,h,po=fpoly(np.array(_hp([tuple(q) for q in hull2(PL('front1012'))],(0,1.385),(1,1.385),(0,1.6))));cpatch(S,'glassw',GL,yc,zc,w,h,1,0,.004,.012,poly=po,pair=False,bez=GB,bw=.02,nr=72)
    yc,zc,w,h,po=fpoly(hull2(PL('rear1008')));cpatch(S,'glassr',GL,yc,zc,w,h,-1,0,.004,.012,poly=po,pair=False,bez=GB,bw=.02,nr=72)
    for k,n_ in(('side1018','glassd'),('side1019','glassd'),('side1022','glassq')):side_glass(S,n_,GL,_thin(hull2(np.array(Ld(k))),.006),r=0,bez=GB,bw=.012)
    # --- face avant (plan : vue de face) : calandre Panamericana à barres verticales chromées, optiques rondes à anneau, clignotants d'aile, pare-chocs à prises latérales, plaque et sabot
    xg=surf(S,0,.90,1) or X_(.135)
    # panneau central peint (plan : coutures à y ±.469, z .71-1.06) en saillie de PD devant la face de la caisse ; la calandre est un renfoncement de ce panneau
    PD=.015;xf_=xg+PD;yo,zo0,zo1=.460,.776,1.030;yp,zp0,zp1=.492,.738,1.052;DKL=M('dark.hl',(.008,.010,.014),0,.10)
    box('panel',.056,2*yp,zp1-zo1,(xf_-.028,0,(zp1+zo1)/2),PA,.007,seg=2)                                   # traverse haute
    box('panel',.056,2*yp,zo0-zp0,(xf_-.028,0,(zo0+zp0)/2),PA,.007,seg=2)                                   # traverse basse
    for sd in(1,-1):box('panel',.056,yp-yo,zo1-zo0,(xf_-.028,sd*(yp+yo)/2,(zo0+zo1)/2),PA,.007,seg=2)      # montants
    box('grille',.010,2*yp-.010,.022,(xg+.001,0,.727),GB,.002,seg=1)                                         # fente sombre sous le panneau (plan : z .716-.738)
    box('grille',.010,2*yo,zo1-zo0,(xg+.001,0,(zo0+zo1)/2),GB,.002,seg=1)                                  # fond de calandre, posé sur la face de la caisse
    dl=PD-.008                                                                                                  # parois sombres de l'ouverture
    for z_ in(zo1-.0015,zo0+.0015):box('grille',dl,2*yo,.003,(xg+dl/2,0,z_),GB,0,seg=1)
    for sd in(1,-1):box('grille',dl,.003,zo1-zo0,(xg+dl/2,sd*(yo-.0015),(zo0+zo1)/2),GB,0,seg=1)
    for z_ in(zo1-.002,zo0+.002):box('gframe',.008,2*yo,.004,(xf_-.004,0,z_),CH,.0015,seg=1)               # liseré chromé de l'ouverture
    for sd in(1,-1):box('gframe',.008,.004,zo1-zo0,(xf_-.004,sd*(yo-.002),(zo0+zo1)/2),CH,.0015,seg=1)
    for y_ in(.134,.196,.259,.322,.386):                                                                       # barreaux verticaux chromés, en retrait du panneau (plan : 5 de chaque côté de l'emblème, pas .063)
        if y_>yo-.012:continue
        for sd in(1,-1):box('bar',.008,.014,.236,(xg+.0075,sd*y_,.903),CH,.003,seg=1)
    # emblème maison au centre de la calandre (demande explicite) : étoile à trois branches creusées dans un anneau chromé, dessin original inspiré du modèle réel
    ez=.903;Rt,Rn,Re,Rw=.079,.016,.0865,.0125;pts=[]
    for i in range(3):
        at=math.radians(90+120*i);an=at+math.radians(60);ap=at-math.radians(60)
        for a0,a1 in((ap,at),(at,an)):                                                                         # arête notch -> pointe (puis pointe -> notch), flanc creusé de 10 %
            r0,r1=(Rn,Rt) if a0==ap else (Rt,Rn);P0=(r0*math.cos(a0),r0*math.sin(a0));P1=(r1*math.cos(a1),r1*math.sin(a1))
            pts.append(P0);pts.append((.45*(P0[0]+P1[0]),.45*(P0[1]+P1[1])))
    prism_x('gframe',[(y_,ez+z_) for y_,z_ in pts],xg+.005,xg+.0128,CH,bev=.0012)
    ring_tube('gframe',xg+.0055,0,ez,Re-Rw,Rw,CH,1,64,.0072)
    # optiques rondes dans leur nacelle : cuvette sombre, anneau chromé et glace affleurants (aucun volume détaché de l'aile)
    YWL=22.                                                                                                      # lacet de l'optique : pan coupé de la nacelle (plan de dessus : ~25 deg à partir de y .47)
    cpatch(S,'bezel',GB,.633,.935,.238,.222,1,YWL,.003,.016,pw=2.,pair=True,nr=56)                              # jonc sombre autour de la bague
    cpatch(S,'lamp',m['LH'],.633,.935,.222,.206,1,YWL,.005,.016,pw=2.,pair=True,bez=CH,bw=.011,nr=48)           # bague chromée et anneau de feu de jour
    cpatch(S,'hl',DKL,.633,.935,.160,.150,1,YWL,.008,.012,pw=2.,pair=True,nr=40)                                # glace sombre
    cpatch(S,'hl',CH,.633,.935,.092,.086,1,YWL,.011,.010,pw=2.,pair=True,nr=32)                                 # réflecteur du projecteur
    cpatch(S,'hl',DKL,.633,.935,.066,.062,1,YWL,.013,.010,pw=2.,pair=True,nr=24)
    for sd in(1,-1):
        z_=rtop(S,X_(.42),sd*.71)
        if z_:box('amber',.100,.075,.045,(X_(.42),sd*.71,z_+.014),m['LO'],.012,seg=1)
    # --- pare-chocs avant : volume peint, prises d'air latérales à maillage et barre lumineuse, plaque, sabot
    for sd in(1,-1):
        xb=surf(S,sd*.466,.556,1) or X_(.10)
        box('grille',.020,.373,.192,(xb+.004,sd*.466,.556),GB,.012,seg=1)
        box('bar',.024,.340,.020,(xb+.010,sd*.466,.556),m['LB'],.004,seg=1)
        box('slot',.018,.074,.154,(xb+.004,sd*.4295,.575),GB,.006,seg=1)
    xb=surf(S,0,.625,1) or X_(.10)
    plate(S,'plate',xb+.004,0,.625,1,.50,.095,m['PL'],TR)
    # --- arrière (plan : vue arrière) : feux horizontaux, plaque dans le pare-chocs, bavettes, roue de secours sur le hayon
    for sd in(1,-1):
        xr_=surf(S,sd*.710,.769,-1)
        if xr_ is not None:
            box('bezel',.030,.262,.098,(xr_+.004,sd*.710,.769),TR,.006,seg=1)
            lens_rect('tl',xr_-.004,sd*.710,.769,.246,.082,.02,m['LT'],-1,None,.005,.010)
    xr_=surf(S,0,.589,-1) or X_(4.50)
    plate(S,'plate',xr_-.006,0,.589,-1,.50,.105,m['PL'],TR)
    box('carrier',.062,.40,.52,(X_(4.571),ys_,1.08),SK,.012,seg=1)                                                   # support de la roue sur le hayon (comble le jour du plan, d 4,54 à 4,60)
    # --- essieux, différentiels et traverse : bord bas du plan en face/arrière (z .30 au centre, .27 au pont, .205 aux moyeux)
    AXP=[(-.70,.205),(-.65,.213),(-.55,.258),(-.50,.300),(-.12,.305),(-.07,.270),(.07,.270),(.12,.305),(.50,.300),(.55,.258),(.65,.213),(.70,.205),(.70,.45),(-.70,.45)]
    for xa in S['axles']:prism_x('axle',AXP,xa-.10,xa+.10,SK,False,.006)
    box('xmem',.39,.70,.060,(-.555,0,.332),SK,.008,seg=1)
    # --- lignes de la caisse relevées sur le plan : joints (profil, face, dessus), baguettes latérales noires
    def fseam(k,w=.005,mat=None,off=.003,closed=False,name='seam',fwd=1,obj=None):    # ligne de la vue de face ou d'arrière du plan, posée sur la caisse (les deux moitiés si la courbe n'est que d'un côté)
        P=[tuple(p) for p in PL(k)]
        for sg in((1,) if min(p[0] for p in P)<0 else (1,-1)):cseam(S,[(sg*p[0],p[1]) for p in P],'face',w,mat,off,.02,name,closed,obj,1,fwd)
    def tseam(k,w=.005,mat=None,off=.003,closed=False,name='seam'):    # ligne de la vue de dessus du plan (x,y), posée sur la caisse par lancers verticaux
        P=[(L/2-p[0],p[1]) for p in PL(k)]
        for sd in((1,) if min(p[1] for p in P)<0 else (1,-1)):cseam(S,P,'top',w,mat,off,.02,name,closed,None,sd)
    for k in('side12','side13','side81'):cseam_side(S,Ld(k),.005,GB,False,.003,.03,'seam')                   # joints de portes (#12 avant, #13 arrière) et bord d'aile (#81)
    for k in('side69','side71','side72','side73'):cseam_side(S,Ld(k),.004,GB,False,.003,.03,'seam')          # lignes de capot et d'aile
    for k in('top453','top507','top586','top454','top463'):tseam(k,.005,GB,.003)                             # capot et ailes vus de dessus
    for k in('front122','front125','front132','front174','front175','front133','front199','front231','front232','front159'):fseam(k,.005,GB,.003)   # face : capot, calandre, optique, pare-chocs, sabot
    # --- joints et arêtes du plan non couverts par une pièce : rubans fins de 4 mm posés sur la caisse (profil, dessus, face, arrière), sur le pare-chocs pour les lignes basses
    for k in ('side3','side4','side6','side8','side9','side11','side15','side17','side18','side19','side23','side28','side31','side35','side46','side57','side65','side70','side75','side76','side77','side90','side91','side92','side93','side94','side102','side103','side113','side114','side118','side119','side121','side127','side131','side138','side139','side140','side142','side144','side159','side161','side164','side175','side205','side212','side228','side234','side238','side249','side257','side262',):cseam_side(S,Ld(k),.004,GB,False,.002,.03,'seam')
    for k in ('side152','side165','side171',):cseam_side(S,Ld(k),.004,GB,False,.002,.03,'seam',obj=bump_f)
    for k in ('top16','top27','top41','top43','top44','top45','top53','top54','top55','top59','top62','top66','top69','top70','top75','top98','top101','top103','top111','top114','top115','top127','top169','top174','top175','top176','top177','top195','top203','top232','top236','top254','top257','top258','top263','top277','top281','top288','top289','top307','top315','top318','top328','top357','top363','top374','top375','top383','top441','top488','top503','top504','top512','top513','top532','top533','top536','top537','top567','top568','top570','top590','top602','top608','top609','top612','top613','top614','top627','top632','top634','top635',):tseam(k,.004,GB,.002)
    for k in ('front1','front2','front3','front5','front7','front11','front13','front14','front18','front90','front91','front96','front97','front98','front107','front109','front111','front112','front114','front115','front120','front121','front127','front130','front133','front134','front136','front139','front140','front154','front155','front158','front160','front162','front163','front164','front165','front170','front171','front183','front185',):fseam(k,.004,GB,.002)
    for k in ('front196','front197','front199','front204','front207','front208','front211','front213','front216','front217','front218','front219','front228','front229','front231','front232','front233','front236','front237',):fseam(k,.004,GB,.002,obj=bump_f)
    for k in ('rear1','rear4','rear8','rear9','rear10','rear12','rear13','rear14','rear15','rear19','rear53','rear67','rear68','rear69','rear70','rear71','rear75','rear82','rear83','rear90','rear97','rear98',):fseam(k,.004,GB,.002,False,'seam',-1)
    for k in ('rear102','rear104','rear105','rear109','rear110','rear112','rear113','rear115','rear119','rear122','rear123','rear130','rear133','rear136','rear137','rear139','rear141','rear142','rear143','rear144','rear147','rear148','rear159','rear166',):fseam(k,.004,GB,.002,False,'seam',-1,bump_r)
    # --- joints et arêtes courts du plan (0,08 à 0,15 m) non couverts par une pièce : rubans de 4 mm
    for k in ('side2','side5','side7','side32','side43','side53','side56','side60','side83','side107','side109','side122','side135','side141','side239','side255',):cseam_side(S,Ld(k),.004,GB,False,.002,.03,'seam')
    for k in ('side166','side193','side199','side226','side232','side246','side247',):cseam_side(S,Ld(k),.004,GB,False,.002,.03,'seam',obj=bump_f)
    for k in ('side178',):cseam_side(S,Ld(k),.004,GB,False,.002,.03,'seam',obj=bump_r)
    for k in ('top1','top7','top12','top14','top17','top28','top47','top64','top68','top93','top150','top151','top164','top213','top237','top239','top264','top269','top270','top286','top292','top336','top343','top345','top347','top349','top351','top355','top361','top362','top364','top366','top370','top371','top373','top394','top399','top404','top418','top486','top554','top563','top573','top577','top580','top605','top607','top616','top630','top631','top633','top641',):tseam(k,.004,GB,.002)
    for k in ('front4','front12','front99','front113','front116','front117','front118','front119','front123','front131','front161','front173','front128','front129','front176','front186','front187','front192','front193','front194',):fseam(k,.004,GB,.002)
    for k in ('front189','front190','front202','front203','front205','front209','front215','front220','front223','front224','front225','front226','front230','front238','front240','front241','front243','front249',):fseam(k,.004,GB,.002,obj=bump_f)
    for k in ('rear62','rear76','rear77','rear79','rear81','rear84','rear86','rear89','rear99',):fseam(k,.004,GB,.002,False,'seam',-1)
    for k in ('rear100','rear101','rear103','rear108','rear111','rear118','rear121','rear124','rear161','rear162',):fseam(k,.004,GB,.002,False,'seam',-1,bump_r)
    for sd in(1,-1):                                                                                           # poignées de porte (plan : traits z .987-1.020, x .88-.94 et -.10-0) et charnières de la porte avant (liseré x .814)
        for x_ in(.91,-.052):handle(S,x_,1.003,sd,CH,.115)
        for z_ in(.88,1.05):
            y_=rside(S,.814,z_,sd)
            if y_:box('hinge',.030,.014,.075,(.814,sd*(y_+.004),z_),CH,.004,seg=1)
    for a_,b_ in((95,104),(97,106),(99,108),(101,110)):                                                         # baguettes latérales noires (deux lignes du plan, z .992 et 1.016)
        A=PL('side%d'%a_);B=PL('side%d'%b_);x0=min(A[:,0].min(),B[:,0].min());x1=max(A[:,0].max(),B[:,0].max());zc=(A[:,1].mean()+B[:,1].mean())/2;hh=abs(A[:,1].mean()-B[:,1].mean())+.006
        for sd in(1,-1):side_strip(S,'trim',x0,x1,zc,hh,sd,TR,.004,.10)
    # --- marchepieds
    for sd in(1,-1):
        so_=box('step',1.90,.07,.055,(X_(2.40),sd*.930,.372),DK,.012,seg=1)
        for k in('side272','side261'):cseam_side(S,Ld(k),.004,GB,False,.002,.03,'seam',(sd,),so_)        # arêtes basse et haute du marchepied (plan : z .366 et .388-.398)
    # --- sorties d'échappement latérales sous le seuil (plan : boucles de profil x -.46 à -.55 et -.60 à -.70, z .30-.36), deux tubes par côté
    for sd in(1,-1):
        for x0_ in(-.454,-.602):exhaust(x0_,sd*.86,.328,.030,.10,CH,DK,-1)
    # --- passages de roue : élargisseurs peints
    FLM=[(-.012,-.004),(.050,-.004),(.060,.012),(.060,.078),(.050,.092),(-.012,.092)]
    for xa in S['axles']:
        for sd in(1,-1):arch_trim(S,'flare',xa,sd,PA,FLM,1.,a0=10,a1=170)
    # --- rétroviseurs balayés sur les silhouettes du plan (contour de la vue de dessus : coque x .53-.77, y .967-1.098 ; contour de face : y .89-1.094, z 1.274-1.437), pied entre la porte et la coque
    MIRT=[(.53,1.094),(.544,1.098),(.592,1.098),(.64,1.084),(.698,1.045),(.766,.967),(.80,.885),(.563,.885),(.568,.997),(.539,1.055),(.53,1.074)]
    MIRF=[(.89,1.423),(.895,1.322),(.895,1.26),(.914,1.274),(1.055,1.274),(1.074,1.284),(1.089,1.308),(1.094,1.37),(1.084,1.389),(1.05,1.418),(.992,1.428),(.963,1.432),(.9,1.437)]
    st_,gl_=mirsec(hull2(np.array(MIRT)),hull2(np.array(MIRF)))
    for sd in(1,-1):
        mirror_sweep(S,m,sd,PA,st_,2.4,16,gl_)
        mirror_foot(S,sd,PA,.72,.86,[(.84,1.20,1.30,.80),(.89,1.20,1.31,.90),(.90,1.274,1.33,1.),(.95,1.275,1.34,1.)])
def rim_ct(x,y,r,wd,side,r0,dark):
    """jante acier 22,5 x 8,25 à dix goujons, voile peint argent percé de dix grands trous ronds, écrous à témoin jaune ;
    roue avant : moyeu bombé ; roues arrière : voile creusé"""
    front=x>0;ST=M('steelw',(.70,.70,.68),.45,.38);PK=M('pocket',(.02,.02,.025),0,.6);NU=M('nutm',(.55,.55,.55),.8,.3);YE=M('nutind',(.95,.78,.05),0,.4)
    yf=y+side*(wd/2-.012);dish=.03 if front else .09;yd=yf-side*dish
    cyl('barrel',r0*.985,wd*.45,(x,y-side*wd*.25,r),(math.pi/2,0,0),dark,40)
    lathe('rimlip',[(r0*.84,-side*.004),(r0*1.0,-side*.004),(r0*1.0,side*.010),(r0*.93,side*.012),(r0*.84,-side*.004)],ST,(x,yf,r),'y',48)
    lathe('rimlip',[(r0*.86,0),(r0*.70,-side*dish*.8),(r0*.66,-side*dish),(r0*.60,-side*dish),(r0*.60,-side*(dish+.01)),(r0*.86,-side*.01),(r0*.86,0)],ST,(x,yf,r),'y',48)
    cyl('face',r0*.62,.016,(x,yd-side*.004,r),(math.pi/2,0,0),ST,48)
    for k in range(10):
        a=2*math.pi*k/10+math.pi/10;rr=r0*.46
        P=[(x+math.cos(a)*rr+math.cos(t)*r0*.10,r+math.sin(a)*rr+math.sin(t)*r0*.10) for t in np.linspace(0,2*math.pi,14,endpoint=False)]
        prism_y('face',P,yd-side*.010,yd+side*.0075,PK)
    cyl('hubc',r0*.30,.03,(x,yd+side*.012,r),(math.pi/2,0,0),ST,32)
    for k in range(10):
        a=2*math.pi*k/10;rr=r0*.585*.5
        cyl('lug',.014,.035,(x+math.cos(a)*rr,yd+side*.022,r+math.sin(a)*rr),(math.pi/2,0,0),NU,6)
        cyl('lug',.019,.012,(x+math.cos(a)*rr,yd+side*.014,r+math.sin(a)*rr),(math.pi/2,0,0),YE,8)
    if front:lathe('cap',[(r0*.20,0),(r0*.19,side*.05),(r0*.12,side*.075),(0,side*.08)],M('capm',(.35,.35,.36),.7,.3),(x,yd+side*.02,r),'y',24)
    else:cyl('cap',r0*.15,.05,(x,yd+side*.03,r),(math.pi/2,0,0),M('capm',(.35,.35,.36),.7,.3),24)
def ct_x(S,m):
    """Isuzu FVZ 260-300 6x4 MWB citerne (cabine Forward large avancée, sans marque) : cotes Isuzu Australie (L 7605, l 2445, empattement 4410,
    porte-à-faux avant 1440, hauteur de cabine 2850) ; face avant : panneau plat, calandre en relief à deux barres chromées sur fond sombre,
    pare-chocs peint enveloppant à optiques d'angle, marchepieds ; cabine : pare-brise incliné, grandes vitres de porte, rétroviseurs à bras,
    poignées encastrées, déflecteur de toit ; châssis : longerons, réservoir, batterie, silencieux, protections latérales, garde-boue, bavettes ;
    citerne elliptique à fonds bombés, cerclages, trous d'homme, passerelle et garde-corps, escalier latéral, flexibles et coffres, armoire
    de vannes ; arrière : fond bombé, collecteur et vanne, poutre de choc à bandes, barre anti-encastrement, feux, plaque"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR'];DK=m['DK'];CHR=m['CH'];GB=M('grillebg',(.008,.008,.008),0,.6)
    ST=M('steelb',(.30,.31,.31),.6,.45);CHS=M('chassis',(.035,.035,.035),.3,.6);PL=M('blk',(.025,.025,.027),0,.55);GY=M('greytrim',(.45,.46,.47),.1,.5)
    YL=M('safey',(.95,.68,.03),0,.45);TK=M('tankalu',(.80,.81,.82),.55,.42,coat=.25);CHK=M('checker',(.55,.56,.57),.7,.4)
    CR=M('chevr',(.75,.05,.04),0,.4);CY=M('chevy',(.95,.75,.05),0,.4);BL=M('valveb',(.05,.18,.55),.3,.4);RD=M('extin',(.7,.03,.03),0,.4)
    xf,wr=S['xf'],S['wr'];ax=S['axles'];wyF,wyR=S['wyA']
    # ================= cabine : vitrages (pare-brise incliné, grande vitre de porte), montants noirs
    cpatch(S,'glassw',GL,0,2.40,2.12,.78,1,0,.004,.012,pw=9,taper=.06,pitch=18,pair=False,bez=GB,bw=.04,nr=72)
    side_glass(S,'glassd',GL,[(.38,2.76),(1.32,2.76),(1.33,2.16),(.52,2.10)],r=[.05,.04,.04,.12],bez=GB,bw=.016)
    # lignes d'ouvrants : porte (contourne le passage de roue), panneau de marchepied, bas de caisse
    seam_side(S,[(1.42,2.76),(.30,2.76),(.22,2.55),(.17,1.30),(.17,1.02),(.68,1.02),(.76,1.16),(.95,1.34),(1.42,1.34),(1.42,2.76)])
    seam_side(S,[(2.04,1.34),(1.42,1.34)])
    # poignée encastrée, rappel de clignotant sur l'aile, feu de gabarit
    for sd in(1,-1):
        y=rside(S,X_(1.28),1.74,sd)
        if y:box('hdl',.05,.03,.17,(X_(1.28),sd*(y+.008),1.74),PL,.01,seg=1)
        y=rside(S,X_(.40),1.06,sd)
        if y:box('ind',.07,.03,.05,(X_(.40),sd*(y+.006),1.06),m['LO'],.01,seg=1)
    # arceau noir du passage de roue et bavolet gris de marche
    for sd in(1,-1):
        P=[];A=[];B=[]
        for k in range(12):
            a=math.radians(6+66*k/11);P.append((xf-.64*math.cos(a),sd*(HW+.004),.5+.80*math.sin(a)));A.append((0,sd,0));B.append((-math.cos(a),0,math.sin(a)))
        sweepf('trim',P,A,B,[(-.012,0),(.012,0),(.012,.075),(-.012,.075)],PL)
    # ================= face avant : panneau, calandre en relief à deux barres chromées, fond sombre
    cpatch(S,'grille',GB,0,1.17,1.34,.36,1,0,.006,.06,pw=9,taper=-.05,pair=False)
    for z in(1.02,1.13,1.24,1.33):cpatch(S,'bar',m['TR'],0,z,1.22,.022,1,0,.032,.012,pw=8,pair=False)             # lames sombres
    for z in(1.08,1.285):band_s(S,'gframe',[(-.66,z),(.66,z)],.034,CHR,.03,.03)                                         # barres chromées
    for z in(1.32,1.01):band_s(S,'gframe',[(-.69,z),(.69,z)],.024,PL,.02,.03)
    for sd in(1,-1):band_s(S,'gframe',[(sd*.69,1.01),(sd*.70,1.32)],.026,PL,.02,.03)
    cpatch(S,'trim',GB,0,1.97,2.18,.05,1,0,.006,.02,pw=10,pair=False)                                                   # bas de baie noir
    # pare-soleil (casquette) au-dessus du pare-brise et rails de gabarit
    prism_y('deflector',[(X_(.39),2.81),(X_(.24),2.79),(X_(.20),2.76),(X_(.37),2.775)],-1.05,1.05,PA)
    for yy in(-.75,-.25,.25,.75):box('ind',.05,.10,.04,(X_(.30),yy,2.835),m['LO'],.01,seg=1)
    # déflecteur de toit : passerelle repliée au-dessus de la cabine (cadre et tôle)
    for sd in(1,-1):
        rod('defl',(X_(2.70),sd*.50,3.30),(X_(1.55),sd*.50,3.12),.022,GY,8);rod('defl',(X_(2.66),sd*.50,3.30),(X_(2.66),sd*.50,2.84),.020,GY,8)
    prism_y('defl',[(X_(1.55),3.10),(X_(2.70),3.28),(X_(2.70),3.31),(X_(1.55),3.13)],-.50,.50,GY)
    z=rtop(S,X_(1.9),-.85)
    if z:rod('ant',(X_(1.9),-.85,z),(X_(1.9),-.85,z+.45),.005,TR,6)
    box('beac',.14,.14,.09,(X_(1.0),.55,2.90),M('amberb',(1,.5,.05),0,.3,emit=(1,.45,.05),es=.8),.03,seg=2)
    # rétroviseurs : grand miroir plat à bras tubulaire, miroir grand-angle, miroir d'accostage
    for sd in(1,-1):
        xa=X_(.36);yb=rside(S,xa,2.45,sd) or HW
        rod('arm',(xa,sd*(yb-.01),2.62),(xa+.02,sd*(yb+.15),2.62),.016,PL,8);rod('arm',(xa+.02,sd*(yb+.15),2.62),(xa+.02,sd*(yb+.15),2.02),.016,PL,8)
        rod('arm',(xa,sd*(yb-.01),2.06),(xa+.02,sd*(yb+.15),2.02),.016,PL,8)
        box('mir',.07,.20,.43,(xa+.03,sd*(yb+.20),2.32),PL,.025,(0,0,sd*math.radians(-6)),seg=2)
        box('mir',.012,.17,.39,(xa-.007,sd*(yb+.20),2.32),DK,0,(0,0,sd*math.radians(-6)),seg=1)
        box('mir',.07,.15,.15,(xa+.04,sd*(yb+.19),2.00),PL,.025,(0,0,sd*math.radians(-6)),seg=2)
    # essuie-glaces (trois bras) au repos
    for y0 in(-.78,.0,.62):
        xs=surf(S,y0+.30,2.00,1)
        if xs:box('wiper',.02,.70,.02,(xs+.02,y0+.30,2.00),DK,0,(math.radians(-5),0,0),seg=1)
    # ================= pare-chocs peint enveloppant (volume), optiques d'angle, antibrouillards, marches d'accès
    fd=lambda y:float(np.interp(abs(y),[0,.7,.95,1.08,1.14,1.18],[.02,.03,.06,.12,.20,.30]))
    yy=[1.18,1.14,1.08,.95,.7,.35,0];Y_=yy+[-y for y in yy[::-1][1:]]
    prism_z('bumper',[(X_(fd(y)),y) for y in Y_]+[(X_(.40),-1.18),(X_(.40),1.18)],.48,.88,PA)
    prism_z('bumper',[(X_(fd(y)+.02),y*.985) for y in Y_]+[(X_(.34),-1.16),(X_(.34),1.16)],.44,.48,PL)
    box('bumper',.04,.74,.10,(X_(.035),0,.62),GB,.01,seg=1)                                                             # entrées d'air basses
    box('bumper',.04,.22,.07,(X_(.035),.36,.76),PL,.01,seg=1)
    for sd in(1,-1):
        lens_rect('lamp',X_(fd(sd*.88)+.004),sd*.88,.665,.25,.27,.05,m['LH'],1,None,.012,.01)                          # optique d'angle rectangulaire
        box('bumper',.03,.30,.30,(X_(fd(sd*.88)+.012),sd*.88,.665),PL,.01,seg=1)
        lens_rect('ind',X_(fd(sd*1.0)+.004),sd*1.0,.50,.07,.05,.02,m['LO'],1,None,.004,.004)
        box('step',.34,.30,.035,(X_(.46),sd*1.03,.43),GY,.006,seg=1)                                                    # marchepied bas (acier strié)
        for k in range(6):box('step',.30,.010,.008,(X_(.46),sd*(.90+k*.05),.452),PL,0,seg=1)
        box('step',.03,.03,.30,(X_(.30),sd*1.07,.58),PL,.005,seg=1);box('step',.03,.03,.30,(X_(.62),sd*1.07,.58),PL,.005,seg=1)
        box('step',.46,.26,.035,(X_(.94),sd*(HW+.01),.70),GY,.006,seg=1)                                                # marche d'accès à la porte
        box('towf',.10,.05,.07,(X_(.0),sd*.34,.55),ST,.01,seg=1)
    plate(S,'plate',X_(.0),0,.66,1,.36,.12,m['PL'],PL)
    box('fup',.10,2.1,.10,(X_(.30),0,.50),CHS,.01,seg=1)
    # ================= châssis : longerons, traverses, réservoir 200 L (gauche), batterie, silencieux (droite), protections latérales
    xe=7.50
    for sd in(1,-1):box('rail',X_(.50)-X_(xe),.09,.25,((X_(.50)+X_(xe))/2,sd*.43,1.0),CHS,.008,seg=1)
    for d in(.7,2.2,3.5,4.9,6.0,7.0,7.4):box('xmem',.10,.78,.18,(X_(d),0,1.0),CHS,.008,seg=1)
    box('fuelt',.90,.54,.52,(X_(3.40),.80,.72),M('tankm',(.55,.56,.57),.7,.35),.07,seg=3)
    for d in(3.05,3.75):box('fuelt',.05,.56,.54,(X_(d),.80,.72),CHS,.005,seg=1)
    cyl('fuelt',.05,.04,(X_(3.20),1.01,.99),(0,0,0),CHS,16)
    box('batt',.34,.46,.36,(X_(2.55),.85,.82),PL,.02,seg=1);box('batt',.36,.48,.03,(X_(2.55),.85,1.00),CHS,.005,seg=1)
    cyl('dpf',.21,.95,(X_(2.90),-.82,.80),(0,math.pi/2,0),M('dpfm',(.62,.60,.56),.8,.35),24)
    box('adb',.32,.30,.36,(X_(3.60),-.82,.74),PL,.04,seg=2)
    cyl('airt',.11,.80,(X_(4.20),-.80,.68),(0,math.pi/2,0),CHS,18)
    exhaust(X_(3.40),-.88,.64,.05,.18,CHR,DK,-1)
    for sd in(1,-1):                                                                                                    # protections latérales anti-encastrement
        for z in(.50,.80):box('guard',X_(3.2)-X_(4.45),.04,.08,((X_(3.2)+X_(4.45))/2,sd*1.12,z),CHS,.008,seg=1)
        for d in(3.3,4.35):box('guard',.04,.70,.04,(X_(d),sd*.80,.80),CHS,.005,seg=1);box('guard',.04,.04,.34,(X_(d),sd*1.12,.65),CHS,.005,seg=1)
    # garde-boue des essieux arrière (voûtes) et bavettes
    for x in ax[1:]:
        for sd in(1,-1):
            P=[];A=[];B=[];R=wr+.06
            for k in range(14):
                a=math.radians(20+140*k/13);P.append((x+R*math.cos(a),sd*wyR,wr+R*math.sin(a)));A.append((0,1,0));B.append((math.cos(a),0,math.sin(a)))
            sweepf('guard',P,A,B,[(-.34,0),(.34,0),(.34,.02),(-.34,.02)],PL)
    for sd in(1,-1):
        box('flap',.012,.52,.70,(ax[-1]-wr-.12,sd*(wyR+.09),.60),RB_(m),0,seg=1)
        box('flap',.012,.34,.58,(xf-.62-.04,sd*(wyF+.03),.62),RB_(m),0,seg=1)
    # ================= citerne : section elliptique (ellipse aplatie), fonds bombés, cerclages, trous d'homme, passerelle, garde-corps
    d0,d1=2.42,7.12;x0,x1=X_(d1),X_(d0);zc=2.05;ry=1.20;rz=.75;N=44;P=3.0
    ring=lambda x,k:[(x,k*ry*math.copysign(abs(math.cos(2*math.pi*j/N))**(2/(P if math.sin(2*math.pi*j/N)>=0 else 7.)),math.cos(2*math.pi*j/N)),zc+k*rz*math.copysign(abs(math.sin(2*math.pi*j/N))**(2/(P if math.sin(2*math.pi*j/N)>=0 else 7.)),math.sin(2*math.pi*j/N))) for j in range(N)]
    hd=[(.17,.10),(.15,.52),(.10,.78),(.05,.93),(.02,.985)]
    rings=[ring(x0-dx,k) for dx,k in hd]+[ring(x0+(x1-x0)*t,1.0) for t in np.linspace(0,1,14)[1:-1]]+[ring(x1+dx,k) for dx,k in hd[::-1]]
    loft_rings('cargo',rings,TK)
    for t in(.0,.24,.5,.76,1.0):
        x=x0+.02+t*(x1-x0-.04)
        loft_rings('band',[ring(xx,1.012) for xx in(x-.025,x+.025)],m['DK'])
    # sabots et faux-châssis de la citerne
    for sd in(1,-1):box('sub',x1-x0,.10,.14,((x0+x1)/2,sd*.45,1.18),CHS,.008,seg=1)
    for d in np.linspace(d0+.3,d1-.3,6):box('xmem',.12,1.9,.10,(X_(d),0,1.26),CHS,.006,seg=1)
    # passerelle (tôle striée) et garde-corps jaunes sur le dessus
    box('walk',x1-x0-.5,.66,.035,((x0+x1)/2,0,zc+rz+.03),CHK,.008,seg=1)
    for sd in(1,-1):
        yr=sd*.66;zb=zc+rz*(1-(abs(yr)/ry)**P)**(1/P)
        xs_=np.linspace(x0+.20,x1-.20,6)
        for xx in xs_:rod('rail',(xx,yr,zb-.02),(xx,yr,3.52),.017,YL,8)
        for z in(3.52,3.18):rod('rail',(xs_[0],yr,z),(xs_[-1],yr,z),.019,YL,8)
    for z in(3.52,3.18):rod('rail',(x0+.20,-.66,z),(x0+.20,.66,z),.019,YL,8);rod('rail',(x1-.20,-.66,z),(x1-.20,.66,z),.019,YL,8)
    # trous d'homme (couvercle à brides) et entonnoir de remplissage, canon à eau à l'arrière
    for d in(3.4,5.0,6.5):cyl('hatch',.26,.07,(X_(d),0,zc+rz+.07),(0,0,0),m['CH'],24);cyl('hatch',.20,.05,(X_(d),0,zc+rz+.13),(0,0,0),ST,20)
    prism_y('hatch',[(X_(4.25),zc+rz+.02),(X_(4.75),zc+rz+.02),(X_(4.62),zc+rz+.22),(X_(4.38),zc+rz+.22)],.62,1.0,m['CH'])
    cyl('cannon',.05,.34,(X_(6.9),-.40,zc+rz+.30),(0,math.radians(70),0),ST,12)
    # escalier latéral droit derrière la cabine (marches, limons, portillon) jusqu'à la passerelle
    ys=-1.00
    for sd in(-1,1):rod('stair',(X_(2.50),ys+sd*.24,.62),(X_(2.78),ys+sd*.24,3.52),.022,YL,8)
    for k in range(9):
        t=k/8;z=.85+t*2.4;x=X_(2.54+.22*t)
        box('stair',.20,.46,.03,(x,ys,z),CHK,.006,seg=1)
    rod('stair',(X_(2.78),ys-.24,3.52),(X_(2.78),-.66,3.52),.019,YL,8);rod('stair',(X_(2.78),ys+.24,3.18),(X_(2.78),-.66,3.18),.019,YL,8)
    # ================= flexibles, coffres latéraux, armoire de vannes (côté gauche) et dévidoir
    box('cabinet',1.10,.42,.58,(X_(3.55),HW-.05,1.62),M('cabm',(.82,.83,.84),.6,.4),.02,seg=2)
    box('cabinet',1.06,.01,.54,(X_(3.55),HW+.17,1.62),GB,0,seg=1)
    for sd in(1,):
        cyl('valve',.055,.50,(X_(3.30),sd*(HW+.02),1.72),(0,0,0),m['CH'],14);cyl('valve',.07,.10,(X_(3.30),sd*(HW+.02),1.50),(0,0,0),BL,14)
        rod('hose',(X_(3.80),sd*(HW+.03),1.45),(X_(3.95),sd*(HW+.07),1.10),.035,DK,10);rod('hose',(X_(3.95),sd*(HW+.07),1.10),(X_(4.20),sd*(HW+.07),1.12),.035,DK,10)
    box('toolbox',.95,.40,.44,(X_(5.05),-HW+.05,1.45),M('toolm',(.62,.63,.64),.75,.3),.012,seg=2)
    box('toolbox',.08,.012,.05,(X_(5.05),-HW-.16,1.55),CHS,.003,seg=1)
    box('toolbox',.95,.40,.44,(X_(5.75),HW-.05,1.45),M('toolm',(.62,.63,.64),.75,.3),.012,seg=2)
    cyl('reel',.20,.34,(X_(6.35),HW-.10,1.62),(math.pi/2,0,0),DK,22)
    # ================= face arrière : fond bombé, collecteur de vidange et vanne, extincteur, échelle, feux, poutre à bandes, barre anti-encastrement
    xh=X_(d1+.17)
    for z in(1.85,):rod('pipe',(xh-.04,-.95,z),(xh-.04,.95,z),.038,m['CH'],12)
    for sd in(1,-1):rod('pipe',(xh-.04,sd*.95,z),(xh-.04,sd*.95,2.25),.032,m['CH'],10)
    rod('pipe',(xh-.04,.05,1.85),(xh-.04,.05,1.50),.045,m['CH'],12);cyl('valve',.10,.12,(xh-.07,.05,1.42),(0,math.pi/2,0),BL,16)
    cyl('valve',.07,.06,(xh-.12,.30,1.42),(0,math.pi/2,0),m['CH'],16)
    cyl('extin',.07,.36,(xh-.05,-.95,1.55),(0,0,0),RD,14)
    for sd in(1,-1):rod('ladder',(xh-.06,-.70+sd*.22,1.50),(xh-.06,-.70+sd*.22,3.46),.020,YL,8)
    for k in range(10):rod('ladder',(xh-.06,-.92,1.60+k*.20),(xh-.06,-.48,1.60+k*.20),.014,YL,6)
    for sd in(1,-1):
        lens_rect('tl',X_(d1+.02),sd*1.05,2.88,.12,.07,.03,m['LT'],-1,None,.004,.005)
        box('tlb',.05,.14,.09,(X_(d1+.02),sd*1.05,2.88),PL,.01,seg=1)
    box('beac',.12,.12,.09,(X_(d1+.02),0,2.92),M('amberb',(1,.5,.05),0,.3,emit=(1,.45,.05),es=.8),.03,seg=2)
    xb=X_(7.52)
    box('bumpr',.14,2.36,.30,(xb,0,1.24),PA,.02,seg=1)                                                                 # poutre de choc peinte
    for sd in(1,-1):
        for k in range(8):
            t=k/8;box('bumpr',.004,.05,.22,(xb-.072,sd*(.18+t*.94),1.18),CR if k%2==0 else CY,0,(math.radians(35),0,0),seg=1)
        box('bumpr',.05,.14,.10,(xb-.06,sd*1.07,1.34),PL,.01,seg=1)
        lens_rect('tl',xb-.07,sd*1.07,1.34,.12,.07,.02,m['LT'],-1,None,.004,.004)
        box('bumpr',.10,.10,.46,(X_(7.50),sd*.46,.85),ST,.01,seg=1)
    box('bumpr',.07,2.30,.09,(X_(7.42),0,.58),ST,.012,seg=1)                                                          # barre anti-encastrement (tube)
    cyl('bumpr',.04,2.30,(X_(7.42),0,.58),(math.pi/2,0,0),ST,12)
    box('hitch',.12,.20,.14,(X_(7.46),0,.88),CHS,.012,seg=1)
    plate(S,'plate',X_(7.595),0,1.08,-1,.36,.12,m['PL'],PL)

def sp_x(S,m):
    """A110 (2017-2022, version de base), sans marque : vitrages au contour relevé (custode sombre, montant B laqué), lignes d'ouvrants, trappe ronde,
    rétroviseurs, poignées ; face avant : phares ronds à anneau et croix lumineux, deux feux ronds dans le bouclier, grande bouche trapézoïdale à lames
    sur fond sombre, entrées d'air latérales, emplacement de plaque, lame basse ; arrière : feux en X, creux de plaque, diffuseur noir à ailettes,
    sortie centrale trapézoïdale, catadioptres, ouïes de lunette"""
    mm_(m);L=S['L'];HW=S['W']/2;GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    PB=M('pianosp',(.01,.01,.011),0,.12,coat=1.);BK=M('bumpsp',(.025,.025,.028),0,.55);HAL=M('halosp',(.9,.93,1.),0,.15,emit=(1,1,1),es=1.4);LHM=M('lampsp',(.012,.013,.018),0.,.32,emit=(.5,.6,1.),es=.03,spec=.12)
    TS=M('tlsmokesp',(.10,.006,.008),0,.12,coat=1.,emit=(1.,.04,.02),es=.10,spec=.3);XB=M('xbarsp',(.9,.04,.03),0,.3,emit=(1.,.07,.03),es=1.6);PLK=M('platesp',(.025,.025,.03),0,.45);REF=M('reflsp',(.45,.02,.02),0,.3,emit=(1,.05,.02),es=.15)
    MR=lambda P:P+[(d,-y,z) for d,y,z in P[-2:0:-1]]
    RD=lambda P:[(L-d,y,z) for d,y,z in P]                        # arrière : d compté depuis l'extrémité arrière
    def GW(P,g):                                                  # contour (d,y,z) élargi de g autour de son centre (plan y,z)
        cy=sum(p[1] for p in P)/len(P);cz=sum(p[2] for p in P)/len(P);R=[]
        for d,y,z in P:
            r=math.hypot(y-cy,z-cz) or 1.;R.append((d,y+(y-cy)/r*g,z+(z-cz)/r*g))
        return R
    def zpatch(name,mat,pts,proud=.003,h=.03,grow=0.):
        """pièce sur un dessus incliné (pare-brise, lunette) : contour (d,y,z) triangulé en vue de dessus, sommets reprojetés verticalement sur la caisse"""
        body=S['body'];P=[(L/2-d,y) for d,y,z in pts]
        if grow:
            cx=sum(p[0] for p in P)/len(P);cy=sum(p[1] for p in P)/len(P);P=[(x+(x-cx)/(math.hypot(x-cx,y-cy) or 1.)*grow,y+(y-cy)/(math.hypot(x-cx,y-cy) or 1.)*grow) for x,y in P]
        P2,T=_ytri(P,h);V=[];ok=[]
        for x,y in P2:
            hit,loc,nor,i=body.ray_cast(Vector((x,y,3.)),Vector((0,0,-1)))
            if hit:nn=Vector(nor).normalized();V.append((loc.x+nn.x*proud,loc.y+nn.y*proud,loc.z+nn.z*proud))
            else:V.append((0,0,0))
            ok.append(bool(hit))
        F=[]
        for tt in T:
            if not all(ok[i] for i in tt):continue
            q,r,u=[Vector(V[i]) for i in tt[:3]];nz=(r-q).cross(u-q).z
            F.append(tuple(tt if nz>0 else tt[::-1]))
        if F:mesh_from(name,V,F,[mat],None,True)
    # ================= vitrages =================
    side_glass(S,'glassd',GL,[(2.631,1.136),(2.557,1.155),(2.482,1.161),(2.387,1.168),(2.292,1.169),(2.198,1.166),(2.103,1.158),(2.018,1.138),(1.942,1.112),(1.875,1.088),(1.823,1.049),(1.776,1.006),(1.743,.958),(1.724,.915),(1.734,.887),(2.124,.895),(2.559,.906),(2.601,1.027)],r=[.01,.1,.1,.1,.1,.1,.1,.08,.08,.06,.06,.04,.02,.01,.01,.02,.01,.01],bez=GB,bw=.012)
    side_glass(S,'glassd',GL,[(2.69,1.129),(2.751,1.097),(2.808,1.062),(2.851,1.031),(2.884,1.006),(2.9,.99),(2.907,.949),(2.899,.937),(2.833,.917),(2.692,.908),(2.664,.906),(2.645,1.0),(2.665,1.11)],r=[.01,.1,.1,.08,.04,.03,.01,.02,.04,.03,.01,.01,.01],bez=GB,bw=.012)
    side_glass(S,'trim',PB,[(2.64,1.14),(2.685,1.135),(2.66,.906),(2.60,.906)],r=.004,proud=.005)                           # montant B laqué
    WS=MR([(1.885,-.007,1.18),(1.903,-.182,1.181),(1.951,-.364,1.181),(1.965,-.454,1.175),(1.953,-.508,1.163),(1.917,-.551,1.138),(1.847,-.587,1.105),(1.775,-.621,1.053),(1.6,-.643,.986),(1.403,-.658,.914),(1.11,-.654,.855),(1.118,-.007,.855)])
    WS=[(d,-y,z) for d,y,z in WS]
    zpatch('glassw',GB,WS,proud=.0025,grow=.02);zpatch('glassw',GL,WS,proud=.0045)
    RW=MR([(2.829,.003,1.178),(2.82,.173,1.175),(2.787,.345,1.167),(2.775,.43,1.150),(2.75,.50,1.135),(2.745,.545,1.105),(2.77,.572,1.073),(3.312,.563,1.006),(3.421,.568,.964),(3.545,.574,.914),(3.60,.552,.893),(3.625,.46,.912),(3.64,.30,.932),(3.652,.155,.94),(3.656,.002,.943)])
    zpatch('glassr',GB,RW,proud=.0025,grow=.02);zpatch('glassr',GL,RW,proud=.0045)
    wipers(S,m,2,X_(1.30),.50)
    # ================= lignes d'ouvrants =================
    for sd in(1,-1):
        seam_side(S,[(1.451,.861),(1.415,.796),(1.4,.704),(1.392,.611),(1.386,.517),(1.386,.423),(1.393,.327),(1.395,.24),(1.395,.21)],sides=(sd,))                                  # avant de la porte
        seam_side(S,[(1.395,.21),(1.564,.227),(1.753,.238),(1.942,.243),(2.13,.251),(2.319,.257),(2.46,.265),(2.507,.275),(2.553,.299)],sides=(sd,))                              # bas de porte
        seam_side(S,[(2.657,.906),(2.693,.845),(2.699,.771),(2.69,.679),(2.668,.584),(2.636,.49),(2.59,.395),(2.553,.299)],sides=(sd,))                                              # arrière de la porte
    # ================= flancs =================
    for sd in(1,-1):
        yb=rside(S,X_(1.64),.90,sd) or HW*.9
        mirror_unit(S,m,X_(1.74),yb,.95,sd,PA,1.,.04,bw=.078,ch=.072,ln=.20,yo=.985)
    handles_all(S,m,[X_(2.506)],.764,PA,ln=.235)
    CIR=[(1.209+.076*math.cos(2*math.pi*k/24),.742+.076*math.sin(2*math.pi*k/24)) for k in range(24)]
    seam_side(S,CIR,w=.004,closed=True,sides=(-1,))                                                                       # trappe de carburant ronde (côté droit)
    side_glass(S,'ind',m['LO'],[(1.36,.576),(1.27,.576),(1.27,.552),(1.36,.552)],r=.01,proud=.004)                         # répétiteur latéral
    # ================= face avant =================
    HL=[(.686,.723,.742),(.665,.678,.745),(.617,.628,.739),(.401,.565,.718),(.301,.525,.682),(.237,.498,.647),(.18,.474,.612),(.131,.479,.578),(.148,.516,.556),(.179,.561,.558),(.235,.617,.579),(.312,.667,.616),(.438,.714,.658),(.60,.76,.69)]
    YW=32.;PT=28.
    ypatch(S,'bezel',GB,GW(HL,.007),proud=.0035,fwd=1,h=.02);ypatch(S,'lamp',LHM,HL,proud=.0065,fwd=1,h=.02)
    for dd in((.168,.009,.03),(.134,.012,.03)):                                                                                # anneau lumineux puis lentille sombre
        cpatch(S,'halo' if dd[0]>.15 else 'lamp',HAL if dd[0]>.15 else LHM,.605,.654,dd[0],dd[0],1,YW,dd[1],dd[2],pw=2.,pitch=PT)
    cpatch(S,'cross',HAL,.605,.654,.15,.008,1,YW,.0145,.01,pw=8.,pitch=PT);cpatch(S,'cross',HAL,.605,.654,.008,.15,1,YW,.0145,.01,pw=8.,pitch=PT)       # croix lumineuse
    for sd in(1,-1):                                                                                                        # deux feux ronds dans le bouclier
        xs=surf(S,sd*.363,.511,1)
        if xs is not None:
            ring_tube('bezel',xs-.002,sd*.363,.511,.068,.012,GB,1,28,.014);ring_tube('halo',xs+.004,sd*.363,.511,.054,.016,HAL,1,28,.010);lens_round('lamp',xs+.002,sd*.363,.511,.042,.02,LHM,1,24)
    MO=[(0,.369),(.262,.366),(.498,.374),(.665,.248),(.558,.226),(.412,.212),(.213,.214),(0,.214)]
    ypatch(S,'grille',GB,[(0,y,z) for y,z in MO],proud=.004,fwd=1,h=.02)                                                    # bouche trapézoïdale, fond sombre
    for z,yy in((.322,.50),(.285,.58),(.248,.60)):
        ystrip(S,'bar',TR,[(0,0.,z),(0,yy,z)],.008,proud=.010,fwd=1)                                                        # lames horizontales
    VE=[(.423,.791,.515),(.303,.732,.485),(.246,.696,.437),(.237,.695,.387),(.25,.717,.335),(.268,.736,.312),(.283,.745,.341),(.346,.775,.432)]
    ypatch(S,'grille',GB,VE,proud=.004,fwd=1,h=.02)                                                                        # entrée d'air latérale
    xs=surf(S,0,.355,1)
    if xs is not None:plate(S,'plate',xs-.002,0,.355,1,.50,.105,PLK,TR)
    # ================= arrière =================
    TL=[(3.79,.716,.715),(3.868,.641,.741),(3.946,.517,.753),(4.083,.391,.761),(4.1,.316,.764),(4.109,.315,.751),(4.115,.375,.718),(4.107,.448,.687),(4.064,.537,.671),(3.92,.651,.675),(3.839,.696,.693)]
    YR=-25.
    TDM=ymap(S,-1,.25,.80,.60,.84)        # profondeur lissée : les feux franchissent l'arête pavillon / panneau arrière en nappe
    ypatch(S,'tl',GB,GW(TL,.01),proud=.005,fwd=-1,h=.02,dm=TDM);ypatch(S,'tl',TS,TL,proud=.009,fwd=-1,h=.02,dm=TDM)
    ystrip(S,'tl',XB,[(3.85,.69,.70),(3.93,.60,.715),(4.0,.50,.727),(4.06,.42,.740),(4.095,.35,.752)],.012,proud=.0125,fwd=-1,h=.008,dm=TDM)    # barres lumineuses croisées (X)
    ystrip(S,'tl',XB,[(3.85,.69,.725),(3.93,.60,.715),(4.0,.50,.705),(4.06,.42,.695),(4.095,.35,.69)],.012,proud=.0125,fwd=-1,h=.008,dm=TDM)
    seam_face(S,[(-.265,.51),(-.265,.64),(.265,.64),(.265,.51),(-.265,.51)],-1)                                              # creux de plaque
    xs=surf(S,0,.576,-1)
    if xs is not None:plate(S,'plate',xs+.008,0,.576,-1,.50,.105,PLK,TR)
    DF=[(4.155,0,.401),(4.134,.36,.396),(4.11,.505,.391),(4.079,.579,.379),(4.024,.642,.31),(4.004,.651,.25),(4.028,.511,.238),(4.022,.22,.234),(4.022,0,.234)]
    ypatch(S,'diff',GB,DF,proud=.004,fwd=-1)                                                                                 # diffuseur noir
    ypatch(S,'refl',REF,[(4.12,.37,.368),(4.12,.505,.366),(4.12,.505,.355),(4.12,.37,.356)],proud=.004,fwd=-1)                  # catadioptres
    def hex_ring(x,k):
        return [(x,y*k,.318+(z-.318)*k) for y,z in((-.09,.366),(.09,.366),(.125,.318),(.09,.267),(-.09,.267),(-.125,.318))]
    xe0=-L/2+.006;xe1=xe0+.12                                                                                              # sortie centrale : affleure l'arrière du diffuseur
    loft_rings('exh',[hex_ring(xe0,1.),hex_ring(xe1,1.),hex_ring(xe1,.88)],m['CH'],caps=False)
    loft_rings('exh',[hex_ring(xe0,1.),hex_ring(xe0,.88)],m['CH'],caps=False)
    loft_rings('exh',[hex_ring(xe1,.88),hex_ring(xe0+.02,.88)],m['DK'],caps=False)
    loft_rings('exh',[hex_ring(xe0+.02,.88),hex_ring(xe0+.021,.0)],m['DK'],caps=False)
    seam_top(S,[(3.662,.428),(3.754,.407),(3.828,.358),(3.924,.305),(4.03,.22),(4.10,.12),(4.12,0.)],w=.006)                  # ligne d'ouvrant du capot moteur
def arcz(da,zc,R,a0=-2,a1=182,n=14,pw=2.4,kx=1.,kz=1.):
    """arc de passage de roue (surperellipse) [(d,z)] de l'avant vers l'arrière, centré en (da,zc), rayon R"""
    P=[]
    for i in range(n+1):
        t=math.radians(a0+(a1-a0)*i/n);c,s_=math.cos(t),math.sin(t)
        P.append((da-kx*R*math.copysign(abs(c)**(2/pw),c),zc+kz*R*math.copysign(abs(s_)**(2/pw),s_)))
    return P
def mk_x(S,m):
    """Bronco 4 portes (U725, 2021-2024), sans marque : calandre noire pleine largeur entre deux phares ronds à anneau de jour, capot plat
    à repères d'ailes, gros élargisseurs noirs, pare-chocs acier à crochets et antibrouillards, toit amovible noir et ses joints, montants
    arrière épais, rétroviseurs sur le cadre de pare-brise, poignées, marchepieds, porte arrière latérale à roue de secours, feux arrière
    verticaux, pare-chocs arrière, gros pneus tout-terrain (positions relevées par triangulation et rétroprojection sur trois vues calibrées)"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    FL=M('flarem',(.035,.035,.037),0,.75);GM=M('gunm',(.22,.22,.23),.8,.35);DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6)
    LHM=M('lampmk',(.06,.065,.075),.6,.1,coat=1.,emit=(.8,.88,1.),es=.10);CRM=M('chromemk',(.72,.74,.76),1.,.22)
    daf=L/2-xf;dar=L/2-xr                                     # distances du nez aux essieux
    # --- élargisseurs (gros, noirs, plats)
    def fl_band(outer,dc,wt,n=28):
        O=_resamp(outer,n);I=[];tt=np.linspace(0,1,n);wv=np.interp(tt,[t for t,_ in wt],[w for _,w in wt])
        for i,(d,z) in enumerate(O):
            a=O[max(i-1,0)];c=O[min(i+1,n-1)];tx,tz=c[0]-a[0],c[1]-a[1];nn=math.hypot(tx,tz) or 1;nx,nz=-tz/nn,tx/nn
            if nx*(dc-d)+nz*(wr-z)<0:nx,nz=-nx,-nz
            I.append((d+nx*wv[i],z+nz*wv[i]))
        return O,I
    FF=[(.20,.76),(.25,.80),(.32,.842),(.39,.883),(.456,.921),(.546,.948),(.676,.965),(.81,.968),(.95,.955),(1.07,.925),(1.17,.87),(1.25,.80),(1.31,.72),(1.34,.64)]
    FRr=[(3.03,.54),(3.08,.58),(3.163,.662),(3.26,.765),(3.359,.87),(3.494,.95),(3.701,.988),(3.953,.971),(4.065,.954),(4.216,.897),(4.313,.827),(4.36,.74)]
    O,I=fl_band(FF,daf,[(0,.03),(.15,.10),(.30,.115),(.50,.07),(.70,.06),(.85,.05),(1,.03)]);flare_jl(S,'flare',O,I,FL,yb=.76)
    O,I=fl_band(FRr,dar,[(0,.03),(.20,.05),(.50,.06),(.80,.05),(1,.03)]);flare_jl(S,'flare',O,I,FL,yb=.76)
    # --- face avant : calandre pleine largeur (±.765, z .77-1.06), phares ronds (±.65) traversés par la barre de jour ; rangée haute de trois
    #     ouvertures (la centrale pleine), barre centrale noire sans lettres, rangée basse à montants (relevés sur la photo de face et cam3)
    GF=M('grillef',(.040,.042,.046),.4,.45);GP=M('grillep',(.12,.125,.13),.6,.35)
    cpatch(S,'grille',GF,0,.915,1.53,.29,1,0,.006,.03,pw=12,pair=False,bez=GM,bw=.012)
    cpatch(S,'grille',GB,.31,.998,.26,.048,1,0,.009,.01,pw=6)                               # ouvertures hautes latérales
    for y in(.235,.31,.385):cpatch(S,'bar',GM,y,.998,.012,.040,1,0,.011,.01,pw=4)
    cpatch(S,'bar',GP,0,.998,.26,.042,1,0,.011,.01,pw=3,pair=False)                         # pavé central plein
    cpatch(S,'grille',GB,0,.858,.86,.052,1,0,.009,.01,pw=8,pair=False)                      # rangée basse
    cpatch(S,'bar',GM,0,.858,.84,.008,1,0,.0105,.01,pw=8,pair=False)
    for y in(0,.135,-.135):cpatch(S,'bar',GM,y,.858,.025,.05,1,0,.011,.01,pw=6,pair=False)
    cpatch(S,'lamp',LHM,.65,.92,.205,.205,1,0,.016,.03,pw=2,sub=(.02,.02,.98,.98),bez=CRM,bw=.016)
    cpatch(S,'bar',DRL,.562,.92,.292,.030,1,0,.022,.01,pw=8)                                  # barre de jour (y .42-.71) traversant le phare
    cpatch(S,'bar',GB,0,.92,.80,.034,1,0,.012,.01,pw=10,pair=False,bez=GM,bw=.006)           # barre centrale noire, sans lettres
    # --- pare-chocs avant modulaire noir : poutre (z .54-.71) aux bouts fuyants et descendus, alvéoles à antibrouillards et plots,
    #     ouverture sous la plaque, jupe-sabot (z .34-.545) à logements de crochets de remorquage
    BK=M('bumpblk',(.055,.056,.06),0,.65);FOG=M('fogmk',(.80,.80,.76),0,.2,emit=(1.,.95,.85),es=.25)
    fd=lambda y:float(np.interp(abs(y),[0,.45,.62,.75,.84,.85],[.02,.02,.06,.12,.22,.38]))
    yy=[.85,.84,.80,.75,.68,.62,.54,.45,0];Y_=yy+[-y for y in yy[::-1][1:]]
    prism_z('bumper',[(X_(fd(y)),y) for y in Y_]+[(X_(.40),-.80),(X_(.40),.80)],.54,.71,TR)
    def strip(name,y0,y1,z0,z1,pr,mat,n=8):
        ys=np.linspace(y0,y1,n);return prism_z(name,[(X_(fd(y)-pr),y) for y in ys]+[(X_(fd(y)+.01),y) for y in ys[::-1]],z0,z1,mat)
    for sd in(1,-1):
        yy2=[.84,.80,.75,.68,.62];prism_z('bumper',[(X_(fd(sd*y)),sd*y) for y in yy2]+[(X_(.40),sd*.62),(X_(.40),sd*.84)],.45,.545,TR)   # bouts descendus
        strip('bumper',sd*.25,sd*.78,.555,.665,.003,GB)                                     # alvéole sombre
        strip('bumper',sd*.30,sd*.52,.565,.655,.018,BK,4)                                   # plot en relief
        lens_round('lamp',X_(fd(.55)-.008),sd*.585,.60,.036,.02,FOG,1,16)               # antibrouillard
        for y in(.27,.75):cyl('bumper',.016,.02,(X_(fd(y))+.006,sd*y,.60),(0,math.pi/2,0),BK,12)
    box('bumper',.012,.44,.085,(X_(.02)+.002,0,.595),GB,.004,seg=1)                        # ouverture sous la plaque
    box('bumper',.02,.12,.085,(X_(.02)+.006,0,.595),BK,.006,seg=1)
    prism_y('bumper',[(X_(.07),.545),(X_(.09),.45),(X_(.20),.34),(X_(.42),.34),(X_(.42),.545)],-.58,.58,TR)    # jupe-sabot
    for sd in(1,-1):
        box('bumper',.012,.12,.06,(X_(.085)+.004,sd*.40,.495),GB,.004,seg=1)                # logement de crochet
        box('bumper',.04,.025,.045,(X_(.085)+.012,sd*.40,.495),m['RD'],.006,seg=1)          # crochet de remorquage
    plate(S,'plate',X_(.02)+.012,0,.715,1,.30,.15,m['PL'],TR)
    # --- repères d'ailes (lame noire inclinée en haut des ailes, y = ±.707 : de d=.235, z=1.09 à d=.525, z=1.225)
    for sd in(1,-1):
        z=rtop(S,X_(.38),sd*.707)
        if z:box('trim',.31,.035,.03,(X_(.38),sd*.707,z+.012),TR,.008,rot=(0,math.radians(24),0),seg=1)
    # --- ouïes latérales du capot (deux fentes sombres sur la retombée du capot, derrière les repères d'ailes)
    for (d0,z0),(d1,z1),h in(((.66,1.115),(1.23,1.150),.016),((.46,1.075),(1.39,1.100),.014)):     # rayons de la photo cam3 lancés sur la caisse
        side_glass(S,'trim',GB,[(d0,z0-h/2),(d0,z0+h/2),(d1,z1+h/2),(d1,z1-h/2)],r=.006,proud=.003)
    # --- vitrages et montants (d depuis le nez, z) : porte avant 1,62-2,42 ; montant B large 2,42-2,73 ; porte arrière 2,73-3,35 ; montant C 3,35-3,47 ; custode 3,47-4,32
    side_glass(S,'glassd',GL,[(1.62,1.24),(1.90,1.69),(2.42,1.69),(2.42,1.24)],r=.03,bez=GB,bw=.012)
    side_glass(S,'glassd',GL,[(2.73,1.24),(2.73,1.69),(3.35,1.69),(3.35,1.24)],r=.03,bez=GB,bw=.012)
    side_glass(S,'glassq',GL,[(3.47,1.31),(3.47,1.70),(4.32,1.70),(4.32,1.31)],r=.04,bez=GB,bw=.012)
    cpatch(S,'glassw',GL,0,0,1.16,.53,1,0,.004,.012,pw=10,pitch=41,xtop=X_(1.75),pair=False,bez=GB,bw=.02,nr=72)
    cpatch(S,'trim',TR,0,1.56,1.40,.56,-1,0,.003,.012,pw=14,pair=False)                      # arrière du toit noir autour de la lunette
    cpatch(S,'glassr',GL,0,1.54,1.00,.34,-1,0,.004,.012,pw=7,pair=False,bez=GB,bw=.016,nr=72)
    wipers(S,m,2,X_(1.62),.52)
    # --- galerie : deux barres longitudinales noires (y=±.60) sur pied avant galbé au coin du pare-brise et petit pied arrière
    for sd in(1,-1):
        prism_y('rr',[(X_(d),z) for d,z in((1.78,1.60),(1.80,1.70),(1.86,1.79),(1.94,1.85),(2.02,1.865),(3.87,1.865),(3.91,1.853),(3.90,1.79),(3.80,1.79),
                 (3.79,1.840),(2.10,1.840),(2.02,1.825),(1.96,1.79),(1.91,1.74),(1.88,1.68))],sd*.582,sd*.618,TR)
    # --- flancs : poignées (d=2,38 et 3,29, z=1,07), rétroviseurs (y=±.91, z=1,34), marchepieds
    handles_all(S,m,[X_(2.36),X_(3.27)],1.07,PA,ln=.15)
    for sd in(1,-1):
        yb=rside(S,X_(1.60),1.30,sd) or .70;mirror_unit(S,m,X_(1.66),yb,1.34,sd,TR,1.7,max(.04,.776-yb))
        box('step',2.00,.17,.06,(X_(2.58),sd*.865,.41),TR,.015,seg=2)
    side_glass(S,'trim',TR,[(1.45,.53),(1.45,.63),(3.05,.63),(3.05,.53)],r=.02,proud=.004)   # bas de caisse noir entre les passages de roue
    # --- arrière : feux verticaux (y=±.745, z=1,04), hayon battant (charnières à droite, y=-.47), pare-chocs, roue de secours
    for sd in(1,-1):
        lens_rect('tl',X_(4.60),sd*.745,1.04,.11,.26,.02,m['LT'],-1,(.05,.05,.95,.95),.006,.004)
    Q=[(4.20,.90),(4.30,.95),(4.40,.94),(4.47,.80),(4.47,-.80),(4.40,-.94),(4.30,-.95),(4.20,-.90)]
    prism_z('bumpr',[(X_(d),y) for d,y in Q],.45,.70,TR)
    plate(S,'plate',X_(4.47)-.006,-.30,.58,-1,.36,.16,m['PL'],TR)
    seam_face(S,[(.70,1.31),(.70,.80),(-.47,.80),(-.47,1.31)],-1)                           # contour du hayon battant
    for z in(1.19,.82):
        xs=surf(S,-.47,z,-1)
        if xs:box('trim',.04,.14,.07,(xs-.015,-.47,z),PA,.008,seg=1)
    spare_mk(S,m,X_(L),1.01)
    exhaust(X_(4.30),.58,.36,.038,.20,m['CH'],m['DK'])
    box('bumpr',.03,.05,.10,(X_(4.66),0,1.44),TR,.006,seg=1);lens_rect('tl',X_(4.68),0,1.445,.20,.035,.02,m['LT'],-1,None,.004,.004)   # troisième feu stop
def mx_drum(S,m,xfe,zfe,Ls,mat,ang=8.):
    """toupie Stetter : cône avant (calotte, palier du réducteur), partie cylindrique, cône arrière vers l'ouverture de chargement,
    axe incliné (avant plus bas) ; Ls = longueur projetée du nez de la toupie à l'ouverture arrière (9 m³ : 5,62 m ; 7 m³ : 4,72 m,
    cône avant et virole raccourcis). Pièce 'cargo' séparée (cachée et remplacée par la toupie tournante du skin « Toupie béton »)"""
    cut=5.62-Ls;a=math.radians(ang);ca,sa=math.cos(a),math.sin(a)
    prof=[(0.,.50),(.06,.62),(.22,.76),(.60,.92),(1.2,1.06),(2.0,1.155),(2.75-cut/3,1.18),(3.95-cut,1.16),(4.70-cut,.98),(5.10-cut,.80),(5.45-cut,.58),(5.62-cut,.46)]
    N=40;rings=[]
    for s,r in prof:
        cx=xfe-s*ca;cz=zfe+s*sa+(.04*_rmp(s,4.70-cut,5.62-cut))     # ouverture arrière légèrement remontée (cône excentré)
        rings.append([(cx+r*sa*math.sin(2*math.pi*j/N)*0,r*math.cos(2*math.pi*j/N),cz+r*math.sin(2*math.pi*j/N)) for j in range(N)])
    # anneaux tournés à la normale de l'axe
    R2=[]
    for (s,r),ring in zip(prof,rings):
        cx=xfe-s*ca;cz=zfe+s*sa+(.04*_rmp(s,4.70-cut,5.62-cut));R2.append([(cx+r*math.sin(2*math.pi*j/N)*sa,r*math.cos(2*math.pi*j/N),cz+r*math.sin(2*math.pi*j/N)*ca) for j in range(N)])
    loft_rings('cargo',R2,mat,caps=False)
    def P(s,th,dr=0.):
        r=float(np.interp(s,[p[0] for p in prof],[p[1] for p in prof]))+dr;cx=xfe-s*ca;cz=zfe+s*sa+(.04*_rmp(s,4.70-cut,5.62-cut))
        return (cx+r*math.sin(th)*sa,r*math.cos(th),cz+r*math.sin(th)*ca)
    return P,prof,cut
def mx_x(S,m):
    """Renault Trucks C 6x4 cabine courte (2013-2024) en toupie, sans marque : cabine avancée étroite (2,30 m) à pare-brise incliné,
    pare-soleil, rampe de projecteurs et gyrophares, rétroviseurs à bras, marchepieds d'angle, poignées, lignes d'ouvrants ;
    face avant : module noir de chantier (calandre en relief à fond sombre, optiques sous grilles, pare-chocs acier en volume à
    marches et crochet) ; châssis (longerons, faux-châssis, réservoir, batterie, protections latérales, garde-boue de tandem, bavettes) ;
    toupie (cônes avant et arrière, virole, spirales extérieures, chemin de roulement et galets, berceaux avant et arrière, réservoir
    d'eau) ; arrière : trémie, goulotte de déchargement orientable, échelle et plateforme, feux, barre anti-encastrement, plaque"""
    mm_(m);L=S['L'];W=S['W'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR'];DK=m['DK'];CH=m['CH']
    GB=M('grillebg',(.008,.008,.008),0,.6);PL=M('blk',(.03,.03,.032),0,.55);CHS=M('chassis',(.035,.035,.035),.3,.6)
    GY=M('greytrim',(.42,.43,.44),.1,.5);ST=M('steelb',(.55,.56,.57),.7,.4);AL=M('alutk',(.70,.71,.72),.9,.3);GV=M('galva',(.60,.61,.62),.8,.45)
    DR=M('box',(.92,.92,.90),.1,.38,coat=.4);SP=M('box',(.86,.86,.84),.1,.45);WT=M('box',(.93,.93,.91),.1,.35,coat=.5)
    xf,wr,ax=S['xf'],S['wr'],S['axles'];xr=S['xr'];nf=S['nf'];SC=MXSCAN
    xt=(ax[-1]+ax[-2])/2;wyF,wyR=S['wyA']
    # ================= cabine : vitrages, montants noirs, ouvrants
    cpatch(S,'glassw',GL,0,0,2.02,.98,1,0,.004,.012,pw=10,taper=.04,pitch=13,xtop=X_(.455),pair=False,bez=GB,bw=.04,nr=72)          # pare-brise
    side_glass(S,'glassd',GL,[(.70,2.14),(1.37,2.32),(1.375,3.03),(.73,3.05),(.64,2.70)],r=[.04,.03,.06,.06,.04],bez=GB,bw=.016)
    cpatch(S,'glassr',GL,0,2.75,1.0,.38,-1,0,.004,.012,pw=8,pair=False,bez=GB,bw=.02)
    seam_side(S,[(1.47,3.10),(1.47,1.02),(.84,1.02),(.62,1.30),(.56,2.10),(.62,3.10)])
    for sd in(1,-1):
        y=rside(S,X_(1.30),2.05,sd)
        if y:box('hdl',.18,.03,.04,(X_(1.30),sd*(y+.012),2.05),PL,.012,seg=1)
        y=rside(S,X_(1.53),2.3,sd)
        if y:rod('hdl',(X_(1.53),sd*(y+.04),1.70),(X_(1.53),sd*(y+.04),2.55),.016,GY,8)
        y=rside(S,X_(.62),1.7,sd)
        if y:rod('hdl',(X_(.60),sd*(y+.03),1.30),(X_(.60),sd*(y+.03),2.05),.016,GY,8)
        box('ind',.14,.02,.05,(X_(.40),sd*1.155,1.45),m['LO'],.01,seg=1)
    # pare-soleil, rampe de projecteurs, gyrophares, rétroviseur avant
    box('deflector',.30,2.22,.07,(X_(.50),0,3.30),PL,.02,(0,math.radians(-8),0),seg=2)
    box('lightbar',.06,1.30,.05,(X_(.72),0,3.37),DK,.01,seg=1)
    for k in range(4):
        y=-.48+k*.32;cyl('lightbar',.075,.09,(X_(.66),y,3.42),(0,math.pi/2,0),CH,16);cyl('lamp',.065,.01,(X_(.61),y,3.42),(0,math.pi/2,0),m['LH'],16)
    for sd in(1,-1):box('beac',.08,.08,.05,(X_(.75),sd*.92,3.36),DK,.01,seg=1);beacon(S,m,X_(.75),sd*.92,3.38,r=.055)
    # rétroviseurs à bras (principal + grand-angle) et bras supérieur
    for sd in(1,-1):
        a0=(X_(.62),sd*1.13,2.98);a1=(X_(.50),sd*1.40,2.98);a2=(X_(.50),sd*1.40,2.30);a3=(X_(.62),sd*1.13,2.30)
        rod('arm',a0,a1,.016,DK,10);rod('arm',a2,a3,.016,DK,10)
        box('mir',.10,.22,.42,(X_(.50),sd*1.43,2.70),PL,.04,seg=2);box('mir',.01,.19,.38,(X_(.555),sd*1.43,2.70),M('mirg',(.6,.62,.64),1.,.05),0,seg=1)
        box('mir',.10,.22,.20,(X_(.50),sd*1.43,2.38),PL,.035,seg=2);box('mir',.01,.19,.17,(X_(.555),sd*1.43,2.38),M('mirg',(.6,.62,.64),1.,.05),0,seg=1)
    rod('arm',(X_(.56),-.95,3.22),(X_(.42),-.95,3.22),.014,DK,8);box('mir',.10,.30,.16,(X_(.40),-.95,3.13),PL,.03,seg=2)
    wipers(S,m,2,X_(.36),.85)
    # ================= face avant : bandeau blanc à fentes de calandre, module noir (calandre en relief, optiques sous grilles, pare-chocs acier)
    xn=X_(.10)
    box('bumper',.12,2.28,.92,(X_(.09),0,.95),PL,.04,seg=2)                              # module noir
    box('grille',.05,1.08,.46,(X_(.02),0,1.10),PL,.02,seg=2)                             # cadre de calandre en relief
    box('grille',.03,.96,.38,(X_(.005),0,1.10),GB,.01,seg=1)
    for k in range(6):box('bar',.025,.94,.025,(X_(-.005),0,.95+k*.06),PL,.006,seg=1)
    for k in range(9):box('bar',.025,.025,.36,(X_(-.006),-.44+k*.11,1.10),PL,.004,seg=1)
    for sd in(1,-1):
        xl=X_(-.005);yl=sd*.84
        box('lamp',.06,.36,.26,(X_(.03),yl,1.17),GB,.03,seg=2)
        box('lamp',.02,.18,.15,(xl,sd*.91,1.18),m['LH'],.02,seg=1);lens_round('lamp',xl+.005,sd*.73,1.18,.065,.02,m['LH'],1,24)
        box('lamp',.02,.30,.04,(xl,yl,1.06),m['LO'],.006,seg=1)
        for k in range(7):rod('grille',(X_(-.03),yl-.16+k*.053,1.04),(X_(-.03),yl-.16+k*.053,1.30),.006,GV,6)     # grille de protection
        for k in range(5):rod('grille',(X_(-.03),yl-.17,1.05+k*.06),(X_(-.03),yl+.17,1.05+k*.06),.006,GV,6)
        box('grille',.04,.37,.025,(X_(-.03),yl,1.31),GV,.006,seg=1);box('grille',.04,.37,.025,(X_(-.03),yl,1.03),GV,.006,seg=1)
    # pare-chocs acier de chantier en volume : poutre, joues, marches d'angle, crochet central
    box('bumper',.16,2.30,.20,(X_(.0),0,.72),PL,.03,seg=2)
    for k in range(3):box('bumper',.02,.36,.03,(X_(-.082),-.18+k*.0,.72),PL,0,seg=1) if False else None
    box('bumper',.03,.80,.08,(X_(-.082),0,.74),GB,.01,seg=1)
    for sd in(1,-1):
        box('bumper',.18,.40,.14,(X_(.03),sd*.95,.57),PL,.025,seg=2)                      # joues
        box('step',.28,.36,.04,(X_(.10),sd*.95,.50),AL,.008,seg=1)                         # marche basse
        box('step',.24,.30,.04,(X_(.25),sd*1.02,.88),AL,.008,seg=1)                        # marche haute (devant la roue)
        box('bumper',.05,.10,.08,(X_(-.09),sd*.55,.62),GV,.01,seg=1)
    cyl('bumper',.045,.16,(X_(-.07),0,.60),(math.pi/2,0,0),GV,12);box('bumper',.10,.20,.10,(X_(-.02),0,.60),ST,.02,seg=1)
    plate(S,'plate',X_(-.085),0,.86,1,.52,.11,m['PL'],TR)
    # passages de roue avant : arceau noir et bavette
    for sd in(1,-1):
        Pa=[];Aa=[];Ba=[]
        for k in range(17):
            a=math.pi*k/16;Pa.append((xf+(wr+.10)*math.cos(a),sd*1.13,wr+.02+(wr+.10)*math.sin(a)));Aa.append((0,1,0));Ba.append((math.cos(a),0,math.sin(a)))
        sweepf('flap',Pa,Aa,Ba,[(-.06,0),(.06,0),(.06,.06),(-.06,.06)],PL)
        box('flap',.02,.30,.42,(xf-wr-.14,sd*1.0,.42),TR,.004,seg=1)
    # ================= châssis : longerons, faux-châssis, traverses, réservoir, batterie, protections latérales, échappement
    xc0,xc1=xt-1.30,xf+.55
    for sy in(1,-1):
        box('rail',xc1-xc0,.09,.30,((xc0+xc1)/2,sy*.43,1.12),CHS,.008,seg=1)
        box('rail',xc1-xc0-1.6,.10,.14,((xc0+xc1-1.6)/2,sy*.43,1.34),M('subfr',(.82,.82,.80),.2,.45),.008,seg=1)    # faux-châssis
    for x in np.arange(xc0+.2,xc1,.9):box('rail',.08,.86,.14,(x,0,1.10),CHS,.008,seg=1)
    box('rail',.16,1.80,.14,(xf,0,wr+.02),CHS,.02,seg=1)
    for xa in ax[nf:]:box('rail',.22,1.62,.22,(xa,0,wr),CHS,.03,seg=1);bpy.ops.mesh.primitive_uv_sphere_add(radius=.24,location=(xa,0,wr),segments=18,ring_count=9);o=bpy.context.object;o.name='rail';o.data.materials.append(CHS)
    for sy in(1,-1):
        for k in range(3):box('rail',1.6-.18*k,.09,.03,(xt,sy*.43,wr+.22+.035*k),CHS,.004,seg=1)        # ressorts du tandem
    xft=xf-2.28;box('fuelt',.60,.55,.62,(xft,-.82,.78),AL,.06,seg=3)                    # réservoir (droite)
    for x in(xft-.26,xft+.26):box('fuelt',.04,.58,.66,(x,-.82,.78),CHS,.006,seg=1)
    box('fuelt',.10,.12,.06,(xft+.10,-.82,1.10),GV,.01,seg=1)
    box('batt',.70,.45,.46,(xft,.80,.80),CHS,.03,seg=2);box('batt',.66,.43,.03,(xft,.80,1.04),PL,.005,seg=1)   # coffre à batteries (gauche)
    x0p,x1p=ax[nf]+wr+.18,xf-wr-.20-(.0)
    x0p=ax[-2]+wr+.22;x1p=xft+.36
    for sd in(1,-1):
        if x1p-x0p>.3:
            for z in(.58,.80):box('guard',x1p-x0p,.05,.08,((x0p+x1p)/2,sd*1.18,z),GV,.01,seg=1)
            for x in(x0p+.05,x1p-.05):box('guard',.06,.30,.30,(x,sd*1.04,.70),CHS,.01,seg=1)
    rod('exh',(xf-.5,.55,3.20),(xf-.5,.55,1.40),.07,M('exhs',(.75,.75,.73),.9,.3),16)            # échappement vertical derrière la cabine
    cyl('exh',.075,.06,(xf-.5,.55,3.22),(0,0,0),DK,16)
    # garde-boue de tandem et bavettes
    for sd in(1,-1):
        xa,xb=ax[-1]-wr-.12,ax[-2]+wr+.12
        prism_y('flap',[(xa,1.30),(xb,1.30),(xb+.05,1.18),(xb,1.10),(xa,1.10),(xa-.05,1.18)],sd*.92 if sd>0 else -1.30,sd*1.30 if sd>0 else -.92,GY)
        for x in(xa+.05,xb-.05):box('flap',.04,.04,.36,(x,sd*1.0,.95),CHS,.006,seg=1)
        box('flap',.02,.58,.55,(xa-.06,sd*1.0,.45),PL,.004,seg=1)
    # ================= toupie : berceaux, chemin de roulement, galets, spirales, réservoir d'eau
    xfe=xf-1.93;zfe=2.18;Ls=(xfe-(xt-2.575))
    P,prof,cut=mx_drum(S,m,xfe,zfe,Ls,DR,7.)
    ang=math.radians(7.);ca,sa=math.cos(ang),math.sin(ang)
    for k in range(48):                                                                  # deux spirales extérieures (soudures en hélice)
        for ph in(0,math.pi):
            s0=.5+k*(Ls-1.0)/48;s1=s0+(Ls-1.0)/48
            if s1>Ls-.4:continue
            th0=ph+s0*2.1;th1=ph+s1*2.1;rod('cargo',P(s0,th0,.012),P(s1,th1,.012),.022,SP,6)
    sr=4.62-cut;ring=[P(sr,2*math.pi*j/40,.04) for j in range(41)]
    for a_,b_ in zip(ring[:-1],ring[1:]):rod('cargo',a_,b_,.05,GV,8)                     # chemin de roulement
    # berceau arrière (pied en A) et galets
    xs,zs=P(sr,-math.pi/2,0)[0],P(sr,-math.pi/2,0)[2]
    for sd in(1,-1):
        rod('cargo',(xs+.05,sd*.45,1.42),(xs,sd*.72,zs+.30),.07,SP,10);rod('cargo',(xs-.25,sd*.45,1.42),(xs,sd*.72,zs+.30),.06,SP,10)
        cyl('cargo',.12,.10,(xs,sd*.60,zs+.30),(math.pi/2,0,0),GV,16)                    # galet
    box('cargo',.30,1.10,.16,(xs-.1,0,1.46),SP,.02,seg=1)
    # berceau avant (réducteur) et réservoir d'eau
    xg=xfe+.05
    box('cargo',.40,.80,.70,(xg+.05,0,1.80),SP,.04,seg=2);cyl('cargo',.30,.30,(xg-.08,0,zfe),(0,math.pi/2,0),GV,20)
    for sd in(1,-1):rod('cargo',(xg+.25,sd*.45,1.42),(xg+.15,sd*.35,2.10),.07,SP,10)
    xw=xf-1.45;cyl('cargo',.46,.50,(xw,0,2.65),(0,math.pi/2,0),WT,32)
    for sx in(1,-1):lathe('cargo',[(.46,0),(.40,sx*.12),(.22,sx*.20),(0,sx*.22)],WT,(xw+sx*.25,0,2.65),'x',32)
    rod('cargo',(xw,0,2.18),(xw,0,1.90),.05,GV,8)
    # ================= arrière : trémie, goulotte, échelle et plateforme, berceau arrière, feux, barre anti-encastrement, plaque
    xo,zo=P(Ls,0,0)[0],P(Ls,math.pi/2,0)[2]-.0
    sop=P(Ls-.05,0)[0]
    lathe('cargo',[(.52,0),(.48,-.25),(.34,-.55),(.24,-.80)],SP,(xo+.12,0,3.75),'z',28)          # trémie de chargement (entonnoir)
    lathe('cargo',[(0,-.02),(.46,-.02)],M('hopin',(.25,.25,.24),.2,.7),(xo+.12,0,3.70),'z',28)
    for sd in(1,-1):rod('cargo',(xo+.22,sd*.38,3.70),(xs-.20,sd*.75,1.45),.05,SP,8)
    # goulotte orientable : collecteur fixe puis goulotte principale pendante (rangée sur le côté droit)
    xc=xo+.05;zc0=zo-.05
    prism_y('cargo',[(xc,zc0),(xc-.35,zc0-.25),(xc-.38,zc0-.45),(xc-.05,zc0-.30)],-.20,.20,SP)
    sweepf('cargo',[(xc-.30,-.05,zc0-.40),(xc-.30,-.45,zc0-1.05),(xc-.28,-.82,zc0-1.70)],[(1,0,0)]*3,[(0,.5,.85)]*3,[(-.17,-.05),(.17,-.05),(.20,.10),(.12,.12),(.12,0),(-.12,0),(-.12,.12),(-.20,.10)],SP)
    rod('cargo',(xc-.30,-.05,zc0-.40),(xc-.10,-.05,zc0-.10),.05,GV,8)
    # échelle (côté gauche) et plateforme de visite de la trémie
    xl=xt-1.82;yl=.95
    for sd in(-1,1):rod('cargo',(xl,yl+sd*.20,.75),(xl+.10,yl+sd*.20,3.55),.022,GV,8)
    for k in range(9):z=.95+k*.25;rod('cargo',(xl+.01+.10*(z-.75)/2.8,yl-.20,z),(xl+.01+.10*(z-.75)/2.8,yl+.20,z),.016,GV,6)
    box('cargo',.55,.55,.04,(xl+.32,yl-.05,2.95),GV,.008,seg=1)
    for sd in(-1,1):rod('cargo',(xl+.05,yl+sd*.25,2.95),(xl+.05,yl+sd*.25,3.80),.018,GV,8);rod('cargo',(xl+.55,yl+sd*.25,2.95),(xl+.55,yl+sd*.25,3.80),.018,GV,8)
    rod('cargo',(xl+.05,yl+.25,3.80),(xl+.55,yl+.25,3.80),.018,GV,8);rod('cargo',(xl+.05,yl-.25,3.80),(xl+.55,yl-.25,3.80),.018,GV,8)
    rod('cargo',(xl+.05,yl-.25,3.80),(xl+.05,yl+.25,3.80),.018,GV,8)
    # arrière du châssis : traverse, feux, barre anti-encastrement, plaque, réflecteurs
    xe=xt-1.32
    box('bumpr',.10,2.20,.14,(xe,0,.62),M('uebar',(.75,.12,.10),.2,.5),.012,seg=1)
    for k in range(10):box('bumpr',.012,.11,.13,(xe-.052,-1.0+k*.22,1.08),M('refstr',(.95,.85,.10),0,.4) if k%2 else M('refstr2',(.8,.06,.05),0,.4),0,seg=1)
    for sd in(1,-1):
        box('bumpr',.12,.10,.55,(xe+.05,sd*.45,.85),CHS,.01,seg=1)
        box('bumpr',.08,.12,.62,(xe+.04,sd*1.05,.92),CHS,.01,seg=1)
        lens_rect('tl',xe-.05,sd*1.05,.95,.34,.10,.03,m['LT'],-1,None,.008,.008)
        box('bumpr',.10,.40,.14,(xe+.0,sd*1.05,.95),PL,.01,seg=1)
    box('bumpr',.08,2.30,.16,(xe+.02,0,1.08),CHS,.01,seg=1)
    plate(S,'plate',xe-.06,0,.85,-1,.52,.11,m['PL'],TR)
    S['exx']=xe

# ---------------------------------------------------------------- spécifications (dessins originaux, sans marque) : profils en x (avant = +x)
# ---------------------------------------------------------------- catégorie SUV : six SUV inspirés de vrais modèles (sans marque)
SUVB2=[(-.012,-.21),(.03,-.218),(.06,-.19),(.068,-.05),(.068,.08),(.056,.19),(.02,.21),(-.012,.208)]
FLUSH=[(-.012,-.16),(.006,-.165),(.016,-.15),(.02,-.10),(.02,.10),(.016,.15),(.006,.165),(-.012,.16)]
SUVB=[(-.012,-.15),(.03,-.158),(.06,-.13),(.068,-.03),(.068,.06),(.056,.13),(.02,.15),(-.012,.148)]
def roof_rail(S,m,xa,xb,y,mat,r=.021,lift=.034,n=14):
    """barres de toit longitudinales : section arrondie balayée le long du toit (suit sa courbure) avec un pied à chaque bout"""
    prof=[(-r,-r*.8),(r*.55,-r*.8),(r,-r*.35),(r,r*.35),(r*.55,r*.8),(-r,r*.8),(-r*1.15,r*.35),(-r*1.15,-r*.35)]
    for sd in(1,-1):
        P=[];N=[]
        for i in range(n+1):
            x=xa+(xb-xa)*i/n;z=rtop(S,x,sd*y)
            if z is not None:P.append((x,sd*y,z+lift));N.append((0,sd))
        if len(P)<3:continue
        sweep('rail',P,N,prof,mat)
        for p in(P[0],P[-1]):box('rfoot',.15,.05,lift+.012,(p[0],p[1],p[2]-lift/2-.006),mat,.012,seg=1)
def skid_plate(S,m,z,w,h,mat,fwd=1,y=0.,name='skid',prot=.07):
    """sabot de protection posé sur la face du bouclier (largeur limitée à la partie plane)"""
    xs=surf(S,y,z,fwd)
    if xs is not None:
        w=min(w,2*flat_hw(S,z,fwd)-.06);box(name,.03,w,h,(xs+fwd*(prot+.004),y,z),mat,.012,seg=1)
def bumper_vent(S,m,z,w,h,y=0.,fwd=1,n=4,vertical=False,frame=None,bars=None,prot=.07,bg=None,front=True):
    """entrée d'air (fond sombre, lamelles, cadre) posée sur la face du bouclier, qui dépasse de la caisse de prot"""
    xs=surf(S,y,z,fwd)
    if xs is None:return
    xs+=fwd*prot;fh=flat_hw(S,z,fwd)-.04
    if abs(y)<1e-6:w=min(w,2*fh)
    else:y=math.copysign(min(abs(y),fh-w/2),y)
    xs=surf(S,y,z,fwd)+fwd*prot
    bg=bg or M('grillebg',(.008,.008,.008),0,.6);b=bars or m['TR'];nm=('grille','bar','gframe') if front else ('vent','vbar','vframe')
    box(nm[0],.03,w,h,(xs+fwd*.002,y,z),bg,.006,seg=1)
    for i in range(n):
        if vertical:box(nm[1],.026,.014,h*.9,(xs+fwd*.012,y-w/2+(i+.5)*w/n,z),b,0,seg=1)
        else:box(nm[1],.026,w*.96,.014,(xs+fwd*.012,y,z-h/2+(i+.5)*h/n),b,0,seg=1)
    box(nm[2],.034,w+.03,h+.03,(xs-fwd*.002,y,z),frame or m['TR'],.01,seg=1)
def light_bar(S,m,z,w,h,fwd=-1,y=0.,depth=.02,name='tl'):
    """feu fin pleine largeur (barre lumineuse)"""
    xs=surf(S,y,z,fwd)
    if xs is not None:
        w=min(w,2*flat_hw(S,z,fwd)-.04);lens_rect(name,xs,y,z,w,h,depth,m['LT'] if fwd<0 else m['LH'],fwd,None,.004,.008)
def cpatch(S,name,mat,y,z,w,h,fwd=1,yaw=0.,proud=.008,depth=.025,pw=5.,taper=0.,slant=0.,lean=0.,sub=None,nr=48,rings=(1.,.94,.8,.6,.38,.18),obj=None,pair=True,bez=None,bw=.012,xat=None,pitch=0.,xtop=None,poly=None,snorm=False,keepv=False,org=None,sides=None,dome=0.):
    """panneau conforme (optique, calandre, prise d'air) : contour en superellipse (exposant pw ; taper = rétrécissement du haut,
    slant = pente du bas/haut selon u, lean = inclinaison des côtés) centré sur la caisse au point vu de face (y,z), projeté sur la
    surface le long de la direction d (lacet yaw en degrés vers l'extérieur, fwd = avant/arrière) puis décollé de proud selon la normale ;
    jupe de profondeur depth vers l'intérieur ; bez = matériau d'un boîtier débordant de bw autour ; UV 0..1 (sub = partie de texture)"""
    if min(w,h)<.035:nr=12;rings=(1.,.5)                                        # jonc, barreau : contour simple
    elif not XQX:nr=max(12,nr//2);rings=rings if len(rings)<=4 else (1.,.92,.6,.25)   # jeu standard : moins de sommets
    if poly and keepv:       # contour polygonal dont les sommets sont conservés (angles vifs) : arêtes subdivisées au pas du périmètre/nr
        Q=np.array(poly,float)
        if np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1])<0:Q=Q[::-1]
        Qc=np.vstack([Q,Q[:1]]);ln=np.linalg.norm(np.diff(Qc,axis=0),axis=1);st=max(1e-6,ln.sum()/nr);D=[]
        for k in range(len(Q)):
            for j in range(max(1,int(round(ln[k]/st)))):D.append(Qc[k]+(Qc[k+1]-Qc[k])*j/max(1,int(round(ln[k]/st))))
        poly=[tuple(q) for q in D];nr=len(D)
    ob=obj or S['body'];out=[]
    for sd in(sides or ((1,-1) if pair else (1,))):
        yy=sd*y;a=math.radians(yaw)*sd
        pc=math.radians(pitch);d=Vector((fwd*math.cos(a)*math.cos(pc),math.sin(a)*math.cos(pc),math.sin(pc))).normalized();e1=Vector((0,0,1)).cross(d).normalized()
        if fwd*sd<0 and pair:e1=-e1
        e2=Vector((0,0,1)) if pitch==0 else (d.cross(e1).normalized() if d.cross(e1).z>0 else -d.cross(e1).normalized())
        if org is not None:Pc=Vector((org[0],sd*org[1],org[2]))      # origine donnée (point 3D, côté gauche)
        else:
            hit=ob.ray_cast(Vector((xtop,yy,6.)),Vector((0,0,-1))) if xtop is not None else ob.ray_cast(Vector((fwd*9,yy,z)),Vector((-fwd,0,0))) if xat is None else ob.ray_cast(Vector((xat,sd*9,z)),Vector((0,-sd,0)))
            if not hit[0]:continue
            Pc=hit[1]
        def outline(sc,ww,hh):
            pts=[]
            if poly:
                Q=np.array(poly,float)
                if np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1])<0:Q=Q[::-1]
                if keepv:return [(q[0]*ww*sc,q[1]*hh*sc) for q in Q]
                Qc=np.vstack([Q,Q[:1]]);sl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Qc,axis=0),axis=1))])
                for i in range(nr):
                    s_=sl[-1]*i/nr;k=min(len(Q)-1,int(np.searchsorted(sl,s_,side='right'))-1);f_=(s_-sl[k])/max(1e-9,sl[k+1]-sl[k]);q=Qc[k]+(Qc[k+1]-Qc[k])*f_
                    pts.append((q[0]*ww*sc,q[1]*hh*sc))
                return pts
            for i in range(nr):
                t=2*math.pi*i/nr;c,s_=math.cos(t),math.sin(t)
                u=math.copysign(abs(c)**(2/pw),c)*ww/2;v=math.copysign(abs(s_)**(2/pw),s_)*hh/2
                k=1-taper*(v/hh+.5);u*=k;u+=lean*v;v+=slant*u
                pts.append((u*sc,v*sc))
            return pts
        def proj(u,v):
            Q=Pc+e1*u+e2*v
            ok,loc,nor,i=ob.ray_cast(Q+d*1.5,-d,distance=3.)
            if not ok:return None
            nor=Vector(nor)
            if snorm and 0<=i<len(ob.data.polygons):      # normale lissée : interpolation des normales de sommets de la face touchée
                vs=[ob.data.vertices[k] for k in ob.data.polygons[i].vertices];w=mint.poly_3d_calc([v.co for v in vs],loc);nn=Vector((0,0,0))
                for v,wi in zip(vs,w):nn+=v.normal*wi
                if nn.length>1e-6:nor=nn.normalized()
            if nor.dot(d)<0:nor=-nor
            return loc,nor
        def build(nm,mt,ww,hh,pr,dp,uvsub,dm=0.):
            V=[];UVs=[];rings_i=[];ok=True
            for sc in rings:
                ri=[]
                for (u,v) in outline(sc,ww,hh):
                    r=proj(u,v)
                    if r is None:ok=False;break
                    loc,nor=r;V.append(loc+nor*(pr+dm*(1-sc*sc)));uu=u/ww+.5;vv=v/hh+.5
                    if uvsub:uu=uvsub[0]+uu*(uvsub[2]-uvsub[0]);vv=uvsub[1]+vv*(uvsub[3]-uvsub[1])
                    UVs.append((uu,vv));ri.append(len(V)-1)
                if not ok:break
                rings_i.append(ri)
            if not ok:return None
            r=proj(0,0);V.append(r[0]+r[1]*(pr+dm));UVs.append(((uvsub[0]+uvsub[2])/2,(uvsub[1]+uvsub[3])/2) if uvsub else (.5,.5));ci=len(V)-1
            # jupe (bord vers l'intérieur)
            sk=[]
            for j in rings_i[0]:
                q=V[j];r=proj(*outline(1.,ww,hh)[rings_i[0].index(j)]);V.append(r[0]-r[1]*dp);UVs.append(UVs[j]);sk.append(len(V)-1)
            F=[]
            for A,B in zip(rings_i[:-1],rings_i[1:]):
                for i in range(nr):F.append((A[i],A[(i+1)%nr],B[(i+1)%nr],B[i]))
            for i in range(nr):F.append((rings_i[-1][i],rings_i[-1][(i+1)%nr],ci))
            for i in range(nr):F.append((sk[i],sk[(i+1)%nr],rings_i[0][(i+1)%nr],rings_i[0][i]))
            me=bpy.data.meshes.new(nm);me.from_pydata([tuple(v) for v in V],[],F);uvl=me.uv_layers.new()
            for pg in me.polygons:
                pg.use_smooth=True
                for li in pg.loop_indices:uvl.data[li].uv=UVs[me.loops[li].vertex_index]
            o=link(bpy.data.objects.new(nm,me));me.materials.append(mt)
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
            # orientation : la face doit regarder vers d
            me.update();cnt=sum(1 for pg in me.polygons if pg.normal.dot(d)>0)
            if cnt<len(me.polygons)/2:
                bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
            return o
        if bez is not None:build('bezel',bez,w+2*bw,h+2*bw,proud*.5,depth*.8,None)
        o=build(name,mat,w,h,proud,depth,sub,dome)
        if o:out.append(o)
    return out
def cframe(S,y,z,yaw,pit=0.,obj=None,fwd=1,org=None):
    """repère d'un détail conforme du côté gauche : (point de la caisse vu de face (fwd=1) ou de dos (fwd=-1) en (y,z) ou origine org, direction de projection d, axes e1 e2, objet) ; e1 pointe vers +y dans les deux cas"""
    ob=obj or S['body'];a=math.radians(yaw);pc=math.radians(pit)
    d=Vector((fwd*math.cos(a)*math.cos(pc),math.sin(a)*math.cos(pc),math.sin(pc))).normalized();e1=Vector((0,0,1)).cross(d).normalized()
    if fwd<0:e1=-e1
    e2=Vector((0,0,1)) if pit==0 else (d.cross(e1).normalized() if d.cross(e1).z>0 else -d.cross(e1).normalized())
    if org is not None:return (Vector(org),d,e1,e2,ob)
    hit=ob.ray_cast(Vector((fwd*9,y,z)),Vector((-fwd,0,0)))
    return (hit[1],d,e1,e2,ob) if hit[0] else None
def cproj(fr,u,v,snorm=True):
    """point (u,v) du repère fr projeté sur la caisse le long de d ; renvoie (position, normale lissée) ou None"""
    Pc,d,e1,e2,ob=fr;ok,loc,nor,i=ob.ray_cast(Pc+e1*u+e2*v+d*1.5,-d,distance=3.)
    if not ok:return None
    nor=Vector(nor)
    if snorm and 0<=i<len(ob.data.polygons):
        vs=[ob.data.vertices[k] for k in ob.data.polygons[i].vertices];w=mint.poly_3d_calc([q.co for q in vs],loc);nn=Vector((0,0,0))
        for q,wi in zip(vs,w):nn+=q.normal*wi
        if nn.length>1e-6:nor=nn.normalized()
    if nor.dot(d)<0:nor=-nor
    return loc,nor
def cstrip(S,name,mat,y,z,yaw,pit,P,w,proud=.02,both=False,uvsub=None,fwd=1,org=None):
    """ruban conforme de largeur w le long d'une polyligne P [(u,v)] du repère (y,z,yaw,pit) : côté haut (w>0), côté bas (w<0) ou centré (both) ;
    uvsub=(u0,v0,u1,v1) : partie de texture (optiques)"""
    fr=cframe(S,y,z,yaw,pit,fwd=fwd,org=org)
    if fr is None:return None
    rows=[];uvs=[];n=len(P)
    for i,(u,v) in enumerate(P):
        a=P[max(i-1,0)];b=P[min(i+1,n-1)];tu,tv=b[0]-a[0],b[1]-a[1];l=math.hypot(tu,tv) or 1.;nu,nv=-tv/l,tu/l
        if nv<0:nu,nv=-nu,-nv
        p0,p1=((-w/2,w/2) if both else ((0,w) if w>0 else (w,0)))
        A=cproj(fr,u+nu*p0,v+nv*p0);B=cproj(fr,u+nu*p1,v+nv*p1)
        if A is None or B is None:continue
        rows.append((A[0]+A[1]*proud,B[0]+B[1]*proud));uvs.append(i/max(1,n-1))
    if len(rows)<2:return None
    o=_strip(name,rows,mat,tuple(fr[1]))
    if uvsub:
        me=o.data;uvl=me.uv_layers.new()
        for pg in me.polygons:
            for li in pg.loop_indices:
                k=me.loops[li].vertex_index;t=uvs[k//2];uvl.data[li].uv=(uvsub[0]+t*(uvsub[2]-uvsub[0]),uvsub[1] if k%2==0 else uvsub[3])
    return o
def poly_grow(Q,g):
    """décale un polygone (u,v) de g vers l'extérieur (sommets déplacés sur les bissectrices, onglet limité)"""
    Q=np.array(Q,float);n=len(Q);sg=1. if np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1])>0 else -1.;out=[]
    for i in range(n):
        a,b,c=Q[i-1],Q[i],Q[(i+1)%n];t1=b-a;t2=c-b;t1=t1/(np.linalg.norm(t1)+1e-12);t2=t2/(np.linalg.norm(t2)+1e-12)
        n1=np.array([t1[1],-t1[0]])*sg;n2=np.array([t2[1],-t2[0]])*sg;k=min(3.,1./max(.34,1.+float(np.dot(n1,n2))))
        out.append(tuple(b+(n1+n2)*k*g))
    return out
def lamp_uv(S,fr,pts,fwd=1,sg=None):
    """points 3D relevés sur une photo (d depuis le nez, |y|, z) -> (u,v) du repère conforme fr (cframe) d'un cpatch du côté gauche"""
    sg=1. if sg is None else sg;Q=[]                      # cframe : e1 vers +y (avant comme arrière) = axe u d'un cpatch apparié du côté gauche
    for dd,y,z in pts:
        V=Vector((fwd*(S['L']/2-dd),y,z))-fr[0];Q.append((sg*V.dot(fr[2]),V.dot(fr[3])))
    return Q
def lamp3(S,name,mat,pts,yaw,proud=.008,depth=.02,grow=0.,fwd=1,nr=56,rings=(1.,.94,.8,.6,.38,.18),snorm=True,dome=0.):
    """optique ou feu défini par un contour de points 3D (d,|y|,z) relevés sur les photos (côté gauche, symétrique) : projeté sur la caisse le long
    de la direction de lacet yaw, dans le repère d'un cpatch centré sur la moyenne des points ; grow = élargissement du contour"""
    L=S['L'];org=sum((Vector((fwd*(L/2-dd),y,z)) for dd,y,z in pts),Vector())/len(pts)
    fr=cframe(S,0,0,yaw,fwd=fwd,org=org);Q=lamp_uv(S,fr,pts,fwd)
    if grow:Q=poly_grow(Q,grow)
    return cpatch(S,name,mat,0,0,1.,1.,fwd,yaw,proud,depth,poly=Q,nr=nr,rings=rings,keepv=True,snorm=snorm,org=org,dome=dome)
def lamp3c(S,name,mat,pts,yaw=0.,proud=.008,depth=.02,grow=0.,fwd=1,nr=72,rings=(1.,.94,.8,.6,.38,.18),snorm=True):
    """comme lamp3 pour un contour central (y signé, +y à gauche), une seule pièce : vitre arrière, bandeau"""
    L=S['L'];org=sum((Vector((fwd*(L/2-dd),y,z)) for dd,y,z in pts),Vector())/len(pts)
    fr=cframe(S,0,0,yaw,fwd=fwd,org=org);Q=lamp_uv(S,fr,pts,fwd,sg=float(fwd))   # cpatch non apparié : e1 = z x d (vers -y à l'arrière)
    if grow:Q=poly_grow(Q,grow)
    return cpatch(S,name,mat,0,0,1.,1.,fwd,yaw,proud,depth,poly=Q,nr=nr,rings=rings,keepv=True,snorm=snorm,org=org,pair=False)
def _ytri(P,h):
    """triangulation de Delaunay contrainte d'un polygone (y,z) : bord échantillonné au pas h, points intérieurs en grille (à plus de .45 h du bord)"""
    from mathutils.geometry import delaunay_2d_cdt
    B=[]
    for a,b in zip(P,P[1:]+P[:1]):
        n=max(1,int(math.hypot(b[0]-a[0],b[1]-a[1])/h+.999));B+=[(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n) for k in range(n)]
    A=np.array(P,float);Bn=np.roll(A,-1,0);lo=A.min(0);hi=A.max(0)
    gy,gz=np.meshgrid(np.arange(lo[0]+h*.5,hi[0],h),np.arange(lo[1]+h*.5,hi[1],h));C=np.column_stack([gy.ravel(),gz.ravel()]);I=[]
    if len(C):
        ins=np.zeros(len(C),bool);dm=np.full(len(C),1e9)
        for a,b in zip(A,Bn):
            e=b-a;l2=float(e@e) or 1e-12;t=np.clip(((C-a)@e)/l2,0,1);dm=np.minimum(dm,np.linalg.norm(C-(a+t[:,None]*e),axis=1))
            c=((a[1]>C[:,1])!=(b[1]>C[:,1]))&(C[:,0]<(b[0]-a[0])*(C[:,1]-a[1])/((b[1]-a[1]) if b[1]!=a[1] else 1e-12)+a[0]);ins^=c
        I=[tuple(q) for q in C[ins&(dm>.45*h)]]
    r=delaunay_2d_cdt([Vector(q) for q in B+I],[],[list(range(len(B)))],1,1e-7)
    return [(v.x,v.y) for v in r[0]],r[2]
def ymap(S,fwd,y0,y1,z0,z1,r=.025,st=.004):
    """profondeur de la caisse vue de face / de dos sur un rectangle (y,z), lissée vers l'observateur sur un rayon r : une pièce qui chevauche une arête vive (pavillon / panneau arrière) la franchit en nappe au lieu de s'étirer en lamelles"""
    body=S['body'];L=S['L'];ys=np.arange(y0,y1+st,st);zs=np.arange(z0,z1+st,st);D=np.full((len(zs),len(ys)),np.nan)
    for j,z in enumerate(zs):
        for i,y in enumerate(ys):
            hit,loc,nor,k=body.ray_cast(Vector((fwd*(L/2+1.),float(y),float(z))),Vector((-fwd,0,0)))
            if hit:D[j,i]=loc.x
    for j in range(D.shape[0]):
        row=D[j]
        if np.isnan(row).all():continue
        idx=np.where(~np.isnan(row))[0];row[:]=np.interp(np.arange(len(row)),idx,row[idx])
    for i in range(D.shape[1]):
        col=D[:,i];ok=~np.isnan(col)
        if ok.any():D[:,i]=np.interp(np.arange(len(col)),np.where(ok)[0],col[ok])
    k=max(1,int(round(r/st)));pad=np.pad(D,k,mode='edge');sm=np.empty_like(D)
    for j in range(D.shape[0]):
        for i in range(D.shape[1]):
            w=pad[j:j+2*k+1,i:i+2*k+1];sm[j,i]=w.min() if fwd<0 else w.max()      # arête vers l'observateur
    for _ in range(3):                                                           # puis adoucit (moyenne 3x3 répétée), sans jamais repasser derrière la caisse
        pad=np.pad(sm,1,mode='edge');av=sum(pad[1+dj:1+dj+sm.shape[0],1+di:1+di+sm.shape[1]] for dj in(-1,0,1) for di in(-1,0,1))/9.
        sm=np.minimum(av,sm) if fwd<0 else np.maximum(av,sm)
    def f(y,z):                                                                  # interpolation bilinéaire
        u=(min(max(abs(y),y0),y1)-y0)/st;v=(min(max(z,z0),z1)-z0)/st;i=min(int(u),sm.shape[1]-2);j=min(int(v),sm.shape[0]-2);a=u-i;b=v-j
        return float(sm[j,i]*(1-a)*(1-b)+sm[j,i+1]*a*(1-b)+sm[j+1,i]*(1-a)*b+sm[j+1,i+1]*a*b)
    return f
def _yhit(S,fwd,y,z,proud,nmin=0.,xcl=.3,xlim=None):
    """point de la caisse sous (y,z) vu de face (fwd=1) ou de dos (fwd=-1) : lancer le long de x, décollé de proud ; rend (sommet, appui valide, normale lissée).
    Un appui rasant (|nx|<nmin : le coin de l'angle, le montant) est refusé : la pièce s'arrête proprement au lieu de s'étirer en éclats"""
    L=S['L'];body=S['body'];dr=Vector((-fwd,0,0))
    hit,loc,nor,i=body.ray_cast(Vector((fwd*(L/2+1.),y,z)),dr);k=0
    ko=lambda h,l:h and xlim is not None and fwd*(l.x-xlim)<0
    if ko(hit,loc):hit=False
    kmx=50 if xlim is not None else 14;stp=.002 if xlim is not None else .007
    while not hit and k<kmx:                              # sommet au-delà de la silhouette de l'angle : on le rabat vers l'axe jusqu'à toucher la caisse (pas de trou, bord franc)
        k+=1;hit,loc,nor,i=body.ray_cast(Vector((fwd*(L/2+1.),y*(1-stp*k),z)),dr)
        if ko(hit,loc):hit=False
    if not hit:return (0,0,0),False,Vector((fwd,0,0))
    if S.get('ypnorm'):                                  # décollement le long de la normale (et non de x seul) : aux angles rasants la pièce ne déborde plus de la silhouette de la caisse
        nn=Vector(nor).normalized()
        if nn.x*fwd<0:nn=-nn
        for _ in range(2):                               # le décollement déplace aussi le sommet en (y,z) : le rayon est relancé depuis la position corrigée pour que le contour reste exact en vue de dos
            h2,l2,n2,i2=body.ray_cast(Vector((fwd*(L/2+1.),y-nn.y*proud,z-nn.z*proud)),dr)
            if not h2:break
            loc=l2;nn=Vector(n2).normalized()
            if nn.x*fwd<0:nn=-nn
        return (loc.x+nn.x*proud,loc.y+nn.y*proud,loc.z+nn.z*proud),True,nn
    v=(loc.x+fwd*proud/max(abs(nor.x),xcl),loc.y,loc.z);nn=Vector(nor)
    if 0<=i<len(body.data.polygons):                     # normale lissée : interpolation des normales de sommet de la face touchée
        vs=[body.data.vertices[kk] for kk in body.data.polygons[i].vertices];w=mint.poly_3d_calc([q.co for q in vs],loc);n2=Vector((0,0,0))
        for q,wi in zip(vs,w):n2+=q.normal*wi
        if n2.length>1e-6:nn=n2.normalized()
    if nn.x*fwd<0:nn=-nn
    return v,abs(nor.x)>=nmin,nn
def ypatch(S,name,mat,pts,proud=.003,fwd=-1,h=.025,pair=True,nmin=0.,lens=0,gnorm=False,xcl=.3,ldil=0,lcap=.003,dm=None,xlim=None,xdrop=0.,xfix=None,dk=.5,dmhit=False):
    """pièce plaquée sur la caisse : polygone de points 3D relevés (d,|y|,z) triangulé dans le plan (y,z) (maille h), sommets reprojetés par lancers
    de rayons le long de x (vue de face / de dos) puis décollés de proud : exacte quel que soit le gauchissement de l'angle ; sommets sans appui ignorés.
    lens>0 (rendu seulement) : feuille de verre lissée (lens passes de lissage de x) puis remontée pour ne jamais rentrer dans la pièce dessous :
    elle ne suit pas les plis de la caisse sous l'optique, donc ses reflets restent propres. gnorm : normales calculées sur la pièce elle-même.
    xcl : plancher de |nx| pour le décollement le long de x (proud/|nx|) : plus il est haut, moins la pièce s'envole sur une pente raide.
    xdrop>0 : triangle écarté si ses sommets diffèrent de plus de xdrop en x (marche d'une arête vive : lamelle étirée).
    dmhit : avec dm, 1 : écarte les sommets sans appui sur la caisse ; 2 : appui exact là où il est valide, nappe lissée ailleurs.
    dk : l'appui lissé dm est décollé de proud/dk le long de x (dk .5 : becquet et lunette ; 1 : pare-chocs, qui ne doivent pas dépasser le bout de la caisse).
    xfix : f(y,z,x)->x, corrige l'abscisse d'un appui (lunette : prolonge la pente du verre sous le plateau de malle, hors de vue).
    xlim : un appui à x en deçà (fwd>0 : x<xlim ; fwd<0 : x>xlim) est refusé comme un manque (rayon tombé au fond d'un passage de roue : le sommet est rabattu vers l'axe jusqu'à toucher le nez).
    dm : carte de profondeur (ymap) à la place des lancers de rayons. Normales de sommet de la caisse (rendu seulement) : si la fiche porte ycn"""
    out=[];cn=bool(S.get('ycn')) and dm is None and not gnorm
    for sd in((1,-1) if pair else (1,)):
        P2,T=_ytri([(sd*y,z) for d,y,z in pts],h);V=[];ok=[];NN=[]
        for y,z in P2:
            if dm is not None and dmhit==2:     # hybride : appui exact là où il est valide, nappe lissée seulement où il est refusé (passage de roue) : la pièce ne déborde pas aux angles
                v,o_,nn=_yhit(S,fwd,y,z,proud,nmin,xcl,xlim)
                if o_:V.append(v);ok.append(True);NN.append(tuple(nn));continue
            if dm is not None:
                hit_=S['body'].ray_cast(Vector((fwd*(S['L']/2+1.),y,z)),Vector((-fwd,0,0)))[0] if dmhit else True      # dmhit : pas d'appui du tout (au-delà du contour de la caisse) = sommet écarté, la nappe ne déborde pas
                V.append((dm(y,z)+fwd*proud/dk,y,z));ok.append(bool(hit_));NN.append((fwd,0.,0.));continue
            v,o_,nn=_yhit(S,fwd,y,z,proud,nmin,xcl,xlim)
            if xfix and o_:v=(xfix(y,z,v[0]),v[1],v[2])
            V.append(v);ok.append(o_);NN.append(tuple(nn))
        if lens and not EXPORT and sum(ok)>4:
            nb=[set() for _ in V]
            for t in T:
                for i in t:nb[i]|=set(t)-{i}
            X=np.array([v[0] for v in V]);X0=X.copy();okm=np.array(ok)
            for _ in range(int(ldil)):                           # dilatation : chaque sommet prend l'appui le plus saillant de son voisinage (la feuille enjambe les plis)
                Xd=X.copy()
                for i in range(len(V)):
                    if okm[i]:
                        for j in nb[i]:
                            if okm[j] and fwd*X[j]>fwd*Xd[i]:Xd[i]=X[j]
                X=Xd
            for _ in range(int(lens)):
                Xn=X.copy()
                for i in range(len(V)):
                    if okm[i]:
                        q=[j for j in nb[i] if okm[j]]
                        if q:Xn[i]=.5*X[i]+.5*X[q].mean()
                X=Xn
            dl=min(lcap,max(0.,float(np.max(fwd*(X0-X)[okm]))));X=X+fwd*dl   # remonte la feuille lissée : toujours au-dessus de la surface décollée
            V=[(float(X[i]),V[i][1],V[i][2]) if ok[i] else V[i] for i in range(len(V))];NN=None
        F=[]
        for t in T:
            if not all(ok[i] for i in t):continue
            if xdrop and max(V[j][0] for j in t)-min(V[j][0] for j in t)>xdrop:continue
            q,r,u=[Vector(V[i]) for i in t[:3]];n=(r-q).cross(u-q)
            F.append(tuple(t if n.x*fwd>0 else t[::-1]))
        if F:
            o=mesh_from(name,V,F,[mat],None,True)
            if not EXPORT and NN and cn:    # rendu : normales de sommet de la caisse (le verre ou le vernis reflète comme la peau qu'il recouvre)
                try:o.data.normals_split_custom_set_from_vertices(NN)
                except Exception:pass
            out.append(o)
    return out
def yring(S,name,mat,pts,w,proud=.003,fwd=-1,step=.01,pair=False,ov=.004,nmin=0.,nobot=False):
    """liseré (joint de vitre) de largeur visible w autour d'un contour fermé de points 3D relevés (d,|y|,z), ov passant sous la pièce voisine : bande plaquée
    par lancers de rayons le long de x, un sommet tous les step (pas de triangulation intérieure : ni éclats ni recouvrement avec le verre)"""
    out=[]
    for sd in((1,-1) if pair else (1,)):
        P=np.array([(sd*y,z) for d,y,z in pts],float);Q=[]
        for a,b in zip(P,np.roll(P,-1,0)):
            k=max(1,int(np.linalg.norm(b-a)/step+.999));Q+=[a+(b-a)*i/k for i in range(k)]
        Q=np.array(Q);m_=len(Q);Tg=np.roll(Q,-1,0)-np.roll(Q,1,0);Tg=Tg/np.maximum(np.linalg.norm(Tg,axis=1),1e-9)[:,None];Nn=np.column_stack([-Tg[:,1],Tg[:,0]])
        if ((Q-Q.mean(0))*Nn).sum()<0:Nn=-Nn                  # normale vers l'extérieur
        V=[];ok=[];NN=[]
        for q,n_ in zip(Q,Nn):
            for off in(w*(min(1.,max(0.,(n_[1]+.5)/.3)) if nobot else 1.),-ov):   # nobot : pas de liseré sous le bord bas (caché par le capot)
                y,z=q+n_*off;v,o_,nn=_yhit(S,fwd,y,z,proud,nmin);V.append(v);ok.append(o_);NN.append(tuple(nn))
        F=[]
        for i in range(m_):
            a,b=2*i,2*((i+1)%m_)
            for t in((a,b,b+1),(a,b+1,a+1)):
                if not all(ok[j] for j in t):continue
                q,r,u=[Vector(V[j]) for j in t];n=(r-q).cross(u-q);F.append(tuple(t if n.x*fwd>0 else t[::-1]))
        if F:
            o=mesh_from(name,V,F,[mat],None,True)
            if not EXPORT and NN and S.get('ycn'):
                try:o.data.normals_split_custom_set_from_vertices(NN)
                except Exception:pass
            out.append(o)
    return out
def ystrip(S,name,mat,pts,w,proud=.003,fwd=-1,h=.02,pair=True,dm=None):
    """ruban de largeur w (dans le plan y,z) le long d'une polyligne de points 3D relevés, plaqué comme ypatch"""
    P=[np.array((y,z),float) for d,y,z in pts];n=len(P);A=[];B=[]
    for i in range(n):
        t=P[min(i+1,n-1)]-P[max(i-1,0)];t=t/np.linalg.norm(t);nn=np.array((-t[1],t[0]))
        A.append(P[i]+nn*w/2);B.append(P[i]-nn*w/2)
    return ypatch(S,name,mat,[(0.,float(q[0]),float(q[1])) for q in A+B[::-1]],proud,fwd,h,pair,dm=dm)
def gsurf(S,xa,xb,ya,yb,st=.01,rad=2,sg=1.3):
    """surface lissée posée sur le dessus de la caisse (z par rayons verticaux, maximum local puis flou gaussien) : support d'une vitre bombée sur une caisse un peu
    irrégulière (pied de montant, crête d'aile) ; renvoie G(x,y), interpolation bilinéaire"""
    xs=np.arange(xa,xb+st*.5,st);ys=np.arange(ya,yb+st*.5,st);nx=len(xs);ny=len(ys);Z=np.full((ny,nx),np.nan);ix=np.arange(nx)
    for j,y in enumerate(ys):
        row=np.array([np.nan if (z:=rtop(S,x,y)) is None else z for x in xs],float);ok=~np.isnan(row)
        if ok.any():Z[j]=np.interp(ix,ix[ok],row[ok])
    for j in list(range(1,ny))+list(range(ny-2,-1,-1)):
        if np.isnan(Z[j]).any():Z[j]=Z[j-1] if j>0 and not np.isnan(Z[j-1]).any() else Z[min(j+1,ny-1)]
    Zp=np.pad(Z,rad,mode='edge');Zm=np.max([Zp[rad+dj:rad+dj+ny,rad+di:rad+di+nx] for dj in range(-rad,rad+1) for di in range(-rad,rad+1)],axis=0)
    k=np.exp(-.5*(np.arange(-4,5)/sg)**2);k/=k.sum()
    Zq=np.pad(Zm,((4,4),(0,0)),mode='edge');Zm=sum(k[t]*Zq[t:t+ny] for t in range(9))
    Zq=np.pad(Zm,((0,0),(4,4)),mode='edge');Zs=sum(k[t]*Zq[:,t:t+nx] for t in range(9))
    def G(x,y):
        u=min(max((x-xa)/st,0.),nx-1-1e-9);v=min(max((y-ya)/st,0.),ny-1-1e-9);i=int(u);j=int(v);fu=u-i;fv=v-j
        return (Zs[j,i]*(1-fu)+Zs[j,i+1]*fu)*(1-fv)+(Zs[j+1,i]*(1-fu)+Zs[j+1,i+1]*fu)*fv
    return G
def wspatch(S,name,mat,P,G,proud=.005,h=.012):
    """vitre posée sur la surface lissée G : polygone (x,y) vu de dessus triangulé (maille h), sommet = (x,y,G+proud) ; projection verticale, donc aucune déchirure
    là où la caisse est presque horizontale (pied de pare-brise)"""
    P2,T=_ytri([tuple(q) for q in P],h);V=[(x,y,G(x,y)+proud) for x,y in P2];F=[]
    for t in T:
        q,r,u=[Vector(V[i]) for i in t[:3]];n=(r-q).cross(u-q);F.append(tuple(t if n.z>0 else t[::-1]))
    return mesh_from(name,V,F,[mat],None,True)
def lamp_strip(S,name,mat,pts,w,yaw,proud=.01,fwd=1):
    """ruban de largeur w le long d'une polyligne de points 3D relevés (d,|y|,z), des deux côtés (fwd=-1 : arrière, d depuis l'arrière)"""
    L=S['L'];org=sum((Vector((fwd*(L/2-dd),y,z)) for dd,y,z in pts),Vector())/len(pts);fr=cframe(S,0,0,yaw,fwd=fwd,org=org);P=lamp_uv(S,fr,pts,fwd)
    for sd in(1,-1):
        cstrip(S,name,mat,0,0,sd*yaw,0,[(sd*u,v) for u,v in P],w,proud,both=True,fwd=fwd,org=Vector((org.x,sd*org.y,org.z)))
def rpoly(pts,r,n=4):
    """polygone aux coins arrondis (rayon r, ou liste d'un rayon par sommet)"""
    P=[np.array(p,float) for p in pts];m_=len(P);out=[]
    for i in range(m_):
        a,b,c=P[i-1],P[i],P[(i+1)%m_];d1=a-b;d2=c-b;l1=np.linalg.norm(d1);l2=np.linalg.norm(d2);d1=d1/l1;d2=d2/l2
        ang=math.acos(float(np.clip(np.dot(d1,d2),-1,1)));rr=r[i] if isinstance(r,(list,tuple)) else r
        if rr<=0 or ang>math.pi-.05:out.append((float(b[0]),float(b[1])));continue
        tt=min(rr/math.tan(ang/2),.45*l1,.45*l2);p1=b+d1*tt;p2=b+d2*tt
        for k in range(n+1):
            s_=k/n;q=(1-s_)**2*p1+2*s_*(1-s_)*b+s_*s_*p2;out.append((float(q[0]),float(q[1])))
    return out
def side_glass(S,name,mat,pts,r=.03,proud=.004,bez=None,bw=.014,depth=.012,nr=72,sides=None):
    """vitre (ou panneau) de flanc au contour exact : pts [(d depuis le nez, z)], coins arrondis (r : un rayon ou un par sommet), joint bez autour ;
    sides : (1,) flanc gauche seul, (-1,) flanc droit seul"""
    L=S['L'];Q=rpoly(pts,r);ds=[q[0] for q in Q];zs=[q[1] for q in Q];dc=(min(ds)+max(ds))/2;zc=(min(zs)+max(zs))/2;w=max(ds)-min(ds);h=max(zs)-min(zs)
    return cpatch(S,name,mat,0,zc,w,h,1,90,proud,depth,poly=[((d-dc)/w,(z-zc)/h) for d,z in Q],xat=L/2-dc,bez=bez,bw=bw,nr=nr,sides=sides)
def _strip(name,rows,mat,want):
    """ruban à partir de rangées de 2 sommets ; faces orientées vers want"""
    V=[v for r_ in rows for v in r_]
    if len(rows)<2:return None
    F=[(i*2,i*2+2,i*2+3,i*2+1) for i in range(len(rows)-1)];o=mesh_from(name,V,F,[mat],None,True);me=o.data;me.update()
    if sum(1 for pg in me.polygons if pg.normal.dot(Vector(want))>0)<len(me.polygons)/2:
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
    return o
def _senv(rows,c,sg,k):
    """lisse un ruban d'ouvrant posé sur une caisse irrégulière : tendance = flou de la coordonnée c (0 x, 1 y, 2 z, sens sg), puis enveloppe (maximum glissant
    sur ±k rangées, flou) de l'écart à la tendance ; le ruban suit la tendance et reste au-dessus des bosses, sans flotter sur les pentes ; chaque bord à part"""
    n=len(rows)
    if k<=0 or n<3:return rows
    R=[[list(v) for v in r_] for r_ in rows];g=np.exp(-.5*(np.arange(-2*k,2*k+1)/(.6*k))**2);g/=g.sum()
    lp=lambda a:np.convolve(np.pad(a,2*k,mode='edge'),g,mode='valid')
    for j in range(2):
        Z=np.array([sg*rows[i][j][c] for i in range(n)]);Tr=lp(Z);N=Z-Tr
        E=np.array([N[max(0,i-k):i+k+1].max() for i in range(n)]);Zf=Tr+np.maximum(lp(E),N)
        for i in range(n):R[i][j][c]=float(sg*Zf[i])
    return [tuple(tuple(v) for v in r_) for r_ in R]
def _dense(pts,step,closed=False):
    P=[np.array(p,float) for p in pts]
    if closed:P=P+[P[0]]
    Q=[]
    for a,b in zip(P[:-1],P[1:]):
        n=max(1,int(np.linalg.norm(b-a)/step))
        for k in range(n):Q.append(a+(b-a)*k/n)
    Q.append(P[-1]);T=[]
    for i in range(len(Q)):
        tt=Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)];tt=tt/max(1e-9,np.linalg.norm(tt));T.append(np.array((-tt[1],tt[0])))
    return Q,T
def _emit(S,name,segs,mat,want,c,sg,sm):
    """émet les rubans : d'un seul tenant, ou (S['seamsplit']) un ruban par tronçon continu pour ne pas tirer de corde au-dessus des trous du tir de rayons"""
    if not S.get('seamsplit'):segs=[[r_ for s_ in segs for r_ in s_]]
    else:segs=[r_ for r_ in segs if len(r_)>=3]
    for rows in segs:
        if sm:rows=_senv(rows,c,sg,sm)
        _strip(name,rows,mat,want)
def seam_side(S,pts,w=.007,mat=None,closed=False,off=.003,step=.035,name='seam',sides=(1,-1),obj=None,sm=0):
    """ligne d'ouvrant sur les flancs : ruban fin le long de pts [(d,z)]"""
    L=S['L'];mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q,T=_dense(pts,step,closed)
    for sd in sides:
        segs=[[]]
        for q,n_ in zip(Q,T):
            row=[]
            for sg in(-1,1):
                d,z=q+n_*sg*w/2;y=rside(S,L/2-d,z,sd,obj)
                if y is None:row=None;break
                row.append((L/2-d,sd*(y+off),z))
            if row:segs[-1].append(row)
            elif segs[-1]:segs.append([])
        _emit(S,name,segs,mat,(0,sd,0),1,sd,0 if closed else sm)
def seam_top(S,pts,w=.007,mat=None,off=.003,step=.035,name='seam',mid=False,sm=0):
    """ligne d'ouvrant sur le dessus (capot) : pts [(d,y)], des deux côtés"""
    L=S['L'];mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q,T=_dense(pts,step)
    for sd in(1,-1):
        segs=[[]]
        for q,n_ in zip(Q,T):
            row=[]
            zm=rtop(S,L/2-q[0],sd*q[1]) if mid else None
            for sg in(-1,1):
                d,y=q+n_*sg*w/2;z=zm if mid else rtop(S,L/2-d,sd*y)
                if z is None:row=None;break
                row.append((L/2-d,sd*y,z+off))
            if row:segs[-1].append(row)
            elif segs[-1]:segs.append([])
        _emit(S,name,segs,mat,(0,0,1),2,1,sm)
def seam_face(S,pts,fwd=1,w=.007,mat=None,off=.003,step=.035,name='seam',mid=False,sm=0):
    """ligne d'ouvrant sur la face avant ou arrière : pts [(y,z)]"""
    mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q,T=_dense(pts,step);segs=[[]]
    for q,n_ in zip(Q,T):
        row=[]
        xm=surf(S,q[0],q[1],fwd) if mid else None
        for sg in(-1,1):
            y,z=q+n_*sg*w/2;x=xm if mid else surf(S,y,z,fwd)
            if x is None:row=None;break
            row.append((x+fwd*off,y,z))
        if row:
            if S.get('seamsplit') and segs[-1] and abs(row[0][0]-segs[-1][-1][0][0])>.08:segs.append([])   # saut de x : le rayon est passé du bout de la caisse à son flanc
            segs[-1].append(row)
        elif segs[-1]:segs.append([])
    _emit(S,name,segs,mat,(fwd,0,0),0,fwd,sm)
def _rhit(ob,o,d):
    ok,loc,n,i=ob.ray_cast(Vector(o),Vector(d))
    if not ok:return None
    n=np.array(n,float)
    if n.dot(np.array(d,float))>0:n=-n
    return np.array(loc,float),n/max(1e-9,np.linalg.norm(n))
def cseam(S,pts,proj,w=.005,mat=None,off=.003,step=.02,name='seam',closed=False,obj=None,sd=1,fwd=1,dmax=.025):
    """joint de panneau conforme à la caisse : pts = points du plan de projection ('side' : (d,z), 'top' : (d,y), 'face' : (y,z)), impacts par lancer de rayons sur obj (défaut : la caisse) ;
    l'échantillonnage est raffiné là où deux impacts successifs sont à plus de dmax (surface oblique) ; chaque rangée est dans le plan tangent (largeur w constante),
    décalée de off le long de la normale ; le ruban est coupé là où le rayon ne touche rien"""
    if not XQX:step*=2.5;dmax*=2.8        # jeu standard : rangées plus espacées (le ruban reste à moins de 1 à 2 mm de la caisse)
    L=S['L'];ob=obj or S['body'];mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q=[np.array(q,float) for q in _dense(pts,step,closed)[0]]
    def ray(q):
        if proj=='side':return _rhit(ob,(L/2-q[0],sd*5,q[1]),(0,-sd,0))
        if proj=='top':return _rhit(ob,(L/2-q[0],sd*q[1],6.),(0,0,-1))
        return _rhit(ob,(fwd*9,q[0],q[1]),(-fwd,0,0))
    H=[ray(q) for q in Q]
    for _ in range(4):
        Q2=[Q[0]];H2=[H[0]];ch=False
        for i in range(1,len(Q)):
            a,b=H[i-1],H[i]
            if a is not None and b is not None and np.linalg.norm(a[0]-b[0])>dmax:qm=(Q[i-1]+Q[i])/2;Q2.append(qm);H2.append(ray(qm));ch=True
            Q2.append(Q[i]);H2.append(H[i])
        Q,H=Q2,H2
        if not ch:break
    def flush(run):
        if len(run)<2:return
        P_=np.array([h[0] for h in run]);N_=np.array([h[1] for h in run]);n=len(P_);rows=[]
        for i in range(n):
            Ns=N_[max(i-1,0):i+2].sum(0);Ns=Ns/max(1e-9,np.linalg.norm(Ns));T=P_[min(i+1,n-1)]-P_[max(i-1,0)];T=T-Ns*T.dot(Ns);ln=np.linalg.norm(T)
            if ln<1e-6:continue
            B=np.cross(Ns,T/ln);rows.append([tuple(P_[i]-B*w/2+Ns*off),tuple(P_[i]+B*w/2+Ns*off)])
        if len(rows)>=2:_strip(name,rows,mat,tuple(N_.mean(0)))
    run=[];pv=None
    for h in H:
        if h is None or (pv is not None and np.linalg.norm(h[0]-pv)>3*dmax):flush(run);run=[]       # coupure : rayon manqué ou saut d'une surface à l'autre
        pv=None if h is None else h[0]
        if h is not None:run.append(h)
    flush(run)
def cseam_side(S,pts,w=.007,mat=None,closed=False,off=.003,step=.035,name='seam',sides=(1,-1),obj=None):
    """seam_side conforme (voir cseam)"""
    for sd in sides:cseam(S,pts,'side',w,mat,off,step,name,closed,obj,sd)
def cseam_top(S,pts,w=.007,mat=None,off=.003,step=.035,name='seam',mid=False):
    """seam_top conforme (voir cseam)"""
    for sd in(1,-1):cseam(S,pts,'top',w,mat,off,step,name,False,None,sd)
def lampset(S,m,y,z,w,h,fwd=1,yaw=0.,proud=.012,depth=.03,kw=.55,kh=.72,lsub=None,lpw=None,hm=None,**k):
    """optique moderne : boîtier sombre à la forme du phare (liseré bez) et projecteur plus petit vers l'extérieur (seul le projecteur est un feu cassable)"""
    GB=M('grillebg',(.008,.008,.008),0,.6);sb=k.pop('sub',None);lsub=lsub or sb or (.12,.12,.88,.88);k.pop('bez',None);k.pop('bw',None)
    cpatch(S,'bezel',hm or GB,y,z,w,h,fwd,yaw,proud,depth,**k)
    if lpw is not None:k['pw']=lpw
    return cpatch(S,'lamp',m['LH'],y+w*(1-kw)*.3,z,w*kw,h*kh,fwd,yaw,proud+.005,depth,sub=lsub,**k)
def tpatch(S,name,mat,x0,x1,y0,y1,proud=.005,nx=6,ny=3,pair=True):
    """panneau posé sur le dessus de la caisse (ouïes de capot, grille moteur) : grille projetée verticalement"""
    out=[]
    for sd in((1,-1) if pair else (1,)):
        V=[];F=[];ok=True
        for i in range(nx+1):
            for j in range(ny+1):
                x=x0+(x1-x0)*i/nx;y=sd*(y0+(y1-y0)*j/ny);z=rtop(S,x,y)
                if z is None:ok=False;break
                V.append((x,y,z+proud))
            if not ok:break
        if not ok:continue
        for i in range(nx):
            for j in range(ny):
                a=i*(ny+1)+j;f=(a,a+ny+1,a+ny+2,a+1);F.append(f if (sd>0)==(y1>y0) else tuple(reversed(f)))
        out.append(mesh_from(name,V,F,[mat],None,True))
    return out
def tpatch_trap(S,name,mat,x0,x1,hw0,hw1,proud=.005,nx=6,ny=3):
    """comme tpatch (sans paire) avec une demi-largeur qui varie linéairement de hw0 (en x0) à hw1 (en x1) : prise d'air de capot trapézoïdale"""
    V=[];F=[]
    for i in range(nx+1):
        x=x0+(x1-x0)*i/nx;hw=hw0+(hw1-hw0)*i/nx
        for j in range(ny+1):
            y=-hw+2*hw*j/ny;z=rtop(S,x,y)
            if z is None:return None
            V.append((x,y,z+proud))
    for i in range(nx):
        for j in range(ny):
            a=i*(ny+1)+j;F.append((a,a+ny+1,a+ny+2,a+1) if x1>x0 else (a,a+1,a+ny+2,a+ny+1))
    return mesh_from(name,V,F,[mat],None,True)
def thin_glass(name,tint=(.16,.18,.20),refl=1.5,rough=.02):
    """verre mince pour les rendus (feuille sans épaisseur) : transparent teinté, reflets de Fresnel ; le nœud Principled reste présent
    (l'export en lit couleur, métal et rugosité). Retourne le matériau (créé une fois par nom)."""
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*tint,1);b.inputs['Roughness'].default_value=rough
    tr=nt.nodes.new('ShaderNodeBsdfTransparent');tr.inputs['Color'].default_value=(*tint,1)
    gl=nt.nodes.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=rough;gl.inputs['Color'].default_value=(.95,.97,1.,1)
    fr=nt.nodes.new('ShaderNodeFresnel');fr.inputs['IOR'].default_value=refl
    mx=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs['Fac'],mx.inputs['Fac']);nt.links.new(tr.outputs['BSDF'],mx.inputs[1]);nt.links.new(gl.outputs['BSDF'],mx.inputs[2])
    nt.links.new(mx.outputs['Shader'],nt.nodes['Material Output'].inputs['Surface']);return m
def window_trim(S,m,xs,mat,dz=.012,h=.022):
    """liseré de vitrage : baguette fine le long de la ceinture"""
    for sd in(1,-1):side_strip(S,'wtrim',-S['L']/2+.9,S['L']/2-.9,blt(S,xs)+dz,h,sd,mat,.004,.15)
def spoiler_lip(S,m,x,mat,w=1.1,th=.03,ang=-12,dx=.0):
    """petit becquet de bord de toit"""
    z=rtop(S,x,0)
    if z:box('spoiler',.12,w,th,(x+dx,0,z+.01),mat,.01,(0,math.radians(ang),0),seg=1)
def suv_mirrors(S,m,mat,sz=1.1,dx=.2):
    """rétroviseurs au coin avant de la porte : posés contre le flanc (jamais sur le capot)"""
    x=cowl(S)-dx;z=blt(S,x)+.11
    for sd in(1,-1):
        yb=None
        for zz in(z-.03,z-.12,z-.22):
            yb=rside(S,x,zz,sd)
            if yb is not None and yb>S['W']/2*.8:break
        mirror_unit(S,m,x,yb if yb is not None else S['W']/2*.92,z,sd,mat,sz)
def roof_rack(S,m,xa,xb,hw,mat,lift=.11,ns=8,basket=True):
    """galerie de toit d'expédition : cadre tubulaire sur pieds, lattes transversales, rambarde (basket)"""
    zz=[rtop(S,x,0) for x in(xa,(xa+xb)/2,xb)];zz=[z for z in zz if z is not None]
    if not zz:return
    z=max(zz)+lift
    for sd in(1,-1):
        rod('rr',(xa,sd*hw,z),(xb,sd*hw,z),.02,mat,8)
        for x in(xa+.18,(xa+xb)/2,xb-.18):
            zt=rtop(S,x,sd*(hw-.05)) or z-lift
            rod('foot',(x,sd*(hw-.05),zt-.01),(x,sd*hw,z),.018,mat,8)
        if basket:
            rod('rr',(xa+.04,sd*hw,z+.10),(xb-.04,sd*hw,z+.10),.014,mat,8)
            for k in range(5):
                x=xa+.04+(xb-xa-.08)*k/4;rod('rr',(x,sd*hw,z),(x,sd*hw,z+.10),.011,mat,6)
    for x in(xa,xb):
        rod('rr',(x,-hw,z),(x,hw,z),.02,mat,8)
    if basket:rod('rr',(xb-.04,-hw,z+.10),(xb-.04,hw,z+.10),.014,mat,8);rod('rr',(xa+.04,-hw,z+.10),(xa+.04,hw,z+.10),.014,mat,8)
    for i in range(ns):
        x=xa+(xb-xa)*(i+.5)/ns;box('rrx',.07,2*hw-.02,.018,(x,0,z),mat,.004,seg=1)
def skirts(S,m,z,h,mat):
    """jupes latérales entre les passages de roue"""
    xf,xr,wr=S['xf'],S['xr'],S['wr']
    for sd in(1,-1):side_strip(S,'trim',xr+wr+.10,xf-wr-.10,z,h,sd,mat)
def tip_trap(x,y,z,w,h,ln,mat,name='exh'):
    """embout d'échappement trapézoïdal (rectangle arrondi au bas plus étroit), tube ouvert vers l'arrière : axe x"""
    def ring(xx,sc):
        r=[]
        for i in range(24):
            t=2*math.pi*i/24;c,s_=math.cos(t),math.sin(t);u=math.copysign(abs(c)**.5,c)*w/2*sc;v=math.copysign(abs(s_)**.5,s_)*h/2*sc
            r.append((xx,y+u*(1-.12*(v<0)*abs(v)/(h/2)),z+v))
        return r
    return loft_rings(name,[ring(x,1.),ring(x-ln,1.),ring(x-ln,.8),ring(x-ln*.4,.8)],mat,caps=False)
CYLIP=[(-.01,-.014),(.03,-.018),(.042,-.01),(.036,.01),(-.01,.016)]
def cy_x(S,m):
    """Cayenne Coupé restylé (2024) : vitrages au contour relevé (montants noirs brillants), optiques restylées à quatre points lumineux et retour sur l'aile,
    grande ouverture sombre à lames (prises latérales et calandre), bouclier à lame basse et plaque, capot enveloppant, lignes d'ouvrants,
    élargisseurs et bas de caisse noirs, becquet de pavillon, bandeau de feux pleine largeur sous une lèvre de hayon, plaque dans le bouclier arrière,
    réflecteurs rouges, bas de bouclier anthracite et quatre sorties d'échappement chromées"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL']
    BK=M('gloss',(.012,.012,.013),0,.12,coat=1);SL=M('slat',(.035,.035,.037),.2,.4)
    # --- vitrages
    def fpoly(P):      # boucle (y,z) du plan -> (yc,zc,w,h,poly normalisé) pour cpatch
        P=_thin(P,.004);ys=[p[0] for p in P];zs=[p[1] for p in P];yc=(min(ys)+max(ys))/2;zc=(min(zs)+max(zs))/2;w=max(ys)-min(ys);h=max(zs)-min(zs)
        return yc,zc,w,h,[((y-yc)/w,(z-zc)/h) for y,z in P]
    def fseam(k,w=.005,mat=None,off=.003,closed=False,name='seam',fwd=1,obj=None):    # ligne de la vue de face ou d'arrière du plan, posée sur la caisse (les deux moitiés si la courbe n'est que d'un côté)
        P=[tuple(p) for p in PL(k)]
        for sg in((1,) if min(p[0] for p in P)<0 else (1,-1)):cseam(S,[(sg*p[0],p[1]) for p in P],'face',w,mat,off,.02,name,closed,None,1,fwd)
    yc,zc,w,h,po=fpoly(PL('front40'));cpatch(S,'glassw',GL,yc,zc,w,h,1,0,.004,.012,poly=po,pair=False,bez=GB,bw=.025,nr=72)       # pare-brise : boucle #40 de la vue de face
    yc,zc,w,h,po=fpoly(PL('rear6'));cpatch(S,'glassr',GL,yc,zc,w,h,-1,0,.004,.012,poly=po,pair=False,bez=GB,bw=.02,nr=72)        # lunette : boucle #6 de la vue arrière
    Ld=lambda k:[(L/2-p[0],p[1]) for p in PL(k)]       # courbe de profil du plan coté (x,z) -> (d depuis le nez, z)
    W34=_thin(Ld('side34'),.006);l27=[(L/2-p[0],p[1]) for p in (PL('side27')[0],PL('side27')[-1])];l28=[(L/2-p[0],p[1]) for p in (PL('side28')[0],PL('side28')[-1])]
    GD=_hp(W34,l27[0],l27[1],(L/2-.3,1.3));GQ=_hp(W34,l28[0],l28[1],(L/2+.8,1.3));GP=_hp(_hp(W34,l28[0],l28[1],(L/2-.2,1.3)),l27[0],l27[1],(L/2+.2,1.3))
    side_glass(S,'glassd',GL,GD,r=0,bez=GB,bw=.012)                                   # vitre de la porte avant : boucle #34 du plan, coupée au montant #27
    side_glass(S,'glassq',GL,GQ,r=0,bez=GB,bw=.012)                                   # vitre de porte arrière et de custode : boucle #34, coupée au montant #28
    side_glass(S,'trim',BK,GP,r=0,proud=.006)                                         # montant B noir entre #28 et #27
    side_glass(S,'trim',GB,_band(*Ld('side30')[::len(Ld('side30'))-1],.005),r=0,proud=.0075)   # joint de porte #30 dans le montant
    side_glass(S,'trim',BK,_band(*Ld('side33')[::len(Ld('side33'))-1],.007),r=0,proud=.0065)    # montant de custode #33 (arrière de la porte arrière)
    side_glass(S,'trim',BK,_thin(Ld('side31'),.004) and _band(Ld('side31')[0],Ld('side31')[-1],.007),r=0,proud=.0065)   # traverse de custode #31
    # --- face avant (Coupé restylé 2024) : relevée sur la photo de face (caméra reconstituée par la ligne de sol, le toit et les rétroviseurs)
    AN=M('anth',(.035,.036,.04),.1,.45);SM=M('lgl',(.05,.05,.055),1,.15)
    cpatch(S,'bumper',PA,0,.56,1.66,.50,1,0,.004,.02,pw=10,pair=False)                                              # peau peinte du bouclier
    cpatch(S,'bumper',AN,0,.30,1.60,.34,1,0,.006,.03,pw=10,pair=False)                                              # bas de bouclier anthracite
    yc,zc,w,h,po=fpoly(PL('front30'));cpatch(S,'grille',GB,yc,zc,w,h,1,0,.007,.05,poly=po,pair=False,nr=64)       # ouverture sombre : boucle #30 de la vue de face
    fseam('front3',.005,GB,.004,True,'grille')                                                                      # contour de l'ouverture #3
    for k in('front32','front33','front34','front35'):fseam(k,.006,SL,.011,False,'bar')                           # lames de calandre #32-#35
    for k in('front4','front5','front6','front7'):fseam(k,.008,SL,.011,False,'bar')                                # montants #4-#7
    for k in('front46','front48','front49'):
        for sg in(1,-1):ystrip(S,'bar',SL,[(0.,sg*float(p[0]),float(p[1])) for p in PL(k)],.012,.011,1,.01,False)   # lames des prises latérales #46/#48/#49
    for k in('front45','front47','front50'):fseam(k,.008,SL,.011,False,'bar')
    yc,zc,w,h,po=fpoly(PL('front59'));cpatch(S,'grille',GB,yc,zc,w,h,1,0,.010,.04,poly=po,pair=True,nr=48)       # rideau d'air / antibrouillard #59
    for k in('front38','front44','front41','front42','front43'):fseam(k,.005,GB,.004,False,'bumper')              # lignes du bouclier #38/#41-#44
    yc,zc,w,h,po=fpoly(PL('front60'));cpatch(S,'bezel',SM,yc,zc,w,h,1,0,.008,.03,poly=po,pair=True,pitch=0,bez=GB,bw=.008,nr=64)     # optique : contour #60
    yc,zc,w,h,po=fpoly(PL('front14'));cpatch(S,'bezel',SM,yc,zc,w,h,1,0,.011,.03,poly=po,pair=True,pitch=0,nr=64)                   # glace d'optique #14
    yc,zc,w,h,po=fpoly(PL('front15'));cpatch(S,'lamp',m['LH'],yc,zc,w,h,1,0,.013,.03,poly=po,pair=True,nr=48)                       # projecteur : cercle #15
    side_glass(S,'bezel',SM,_thin([(L/2-p[0],p[1]) for p in PL('side111')],.006),r=0,proud=.006,bez=GB,bw=.008)   # retour de l'optique sur l'aile (profil #111)
    for yy,zz in((.770,1.026),(.676,1.015),(.770,.948),(.671,.935)):cpatch(S,'drl',m['LB'],yy,zz,.056,.013,1,14,.013,.01,pw=3,pair=True)   # quatre points lumineux (restylage 2024, absents du plan)
    cpatch(S,'cam',M('camg',(.01,.012,.016),0,.1,coat=1),0,.651,.07,.07,1,0,.008,.01,pw=2,pair=False)               # caméra de calandre
    cpatch(S,'plate',m['PL'],0,.49,.52,.115,1,0,.009,.01,pw=14,pair=False)                                          # plaque dans le bouclier
    for sd in(1,-1):
        cpatch(S,'bar',AN,.383,.52,.07,.066,1,0,.008,.01,pw=6)                                                       # cache du gicleur
        cpatch(S,'bar',GB,.318,.503,.022,.022,1,0,.010,.01,pw=2,pair=True)                                          # capteur de stationnement
    fseam('front37',.005,GB,.003,False,'seam')                                                                   # bord avant du capot #37
    for k in('front8','front9','front10','front39'):fseam(k,.005,GB,.003,False,'seam')                          # joints de capot #8/#9/#10 et de bas de pare-brise #39
    seam_top(S,[(.18,.50),(.30,.66),(.55,.78),(.95,.81),(1.30,.78),(1.53,.70)])
    cpatch(S,'ind',m['LO'],.80,.905,.06,.022,1,90,.006,.01,pw=4,xat=X_(.27))
    # --- flancs
    for k in('side29','side32','side42'):cseam_side(S,Ld(k),.005,GB,False,.003,.03,'seam')              # joints de portes avant/arrière et d'aile (#29/#30, #32/#33, #42)
    for k in('side112',):cseam_side(S,Ld(k),.005,GB,False,.003,.03,'seam')                                # bord du hayon et de l'aile arrière (#112)
    for k in('side110',):cseam_side(S,Ld(k),.005,GB,False,.003,.03,'seam')                                # ligne de capot (#110)
    for k in('side4','side5','side9','side10'):cseam_side(S,Ld(k),.004,PA,False,.002,.03,'seam')          # arêtes de caractère #4/#5/#9/#10 (relief de 2 mm)
    st_,gl_=mirsec(PL('top39'),PL('front56'))      # rétroviseurs : coque balayée sur les boucles du plan coté (dessus #39, face #56), pied d'après la face #54 et le profil #99
    for sd in(1,-1):
        mirror_sweep(S,m,sd,BK,st_,2.4,16,gl_)
        mirror_foot(S,sd,BK,.573,.708,[(.86,1.075,1.15,.55),(.90,1.062,1.152,.9),(.96,1.058,1.152,1.),(1.0,1.058,1.152,1.)])
    for k0,k1,k2 in(('side109','side107','side108'),('side106','side104','side105')):                                # poignées : coque #109/#106, fentes #107-#108 / #104-#105
        side_glass(S,'hdl',PA,_thin(Ld(k0),.004),r=0,proud=.010,depth=.012)
        for k in(k1,k2):cseam_side(S,Ld(k),.004,GB,False,.011,.02,'hdl')
    for xa in S['axles']:
        for sd in(1,-1):arch_trim(S,'flare',xa,sd,GB,[(u*.4,v*.9) for u,v in FLARE],1.)   # élargisseur : largeur radiale 6 cm (R .444 à .505, #116 et #120)
    for sd in(1,-1):side_strip(S,'trim',xr+wr+.08,xf-wr-.08,.31,.07,sd,GB,.012)
    def tseam(k,w=.005,mat=None,off=.003,closed=False,name='seam'):    # ligne de la vue de dessus du plan (x,y), posée sur la caisse par lancers verticaux ; courbe d'un seul côté : les deux flancs
        P=[(L/2-p[0],p[1]) for p in PL(k)]
        for sd in((1,) if min(p[1] for p in P)<0 else (1,-1)):cseam(S,P,'top',w,mat,off,.02,name,closed,None,sd)
    for k in('top12','top14','top15','top36','top37','top42','top43','top44'):tseam(k,.005,GB,.003)                       # joints de capot, de bas de pare-brise et de portes vus de dessus
    for k in('top3','top7','top8','top9','top10','top11','top16','top18','top19','top20','top21','top22','top26'):tseam(k,.004,PA,.002)   # arêtes (capot, pavillon, hayon, ailes) en relief de 2 mm
    # --- toit
    tpatch(S,'roof',BK,X_(2.22),X_(3.94),-.50,.50,.004,16,8,pair=False)   # pavillon en carbone
    z=rtop(S,X_(3.78),0)
    if z:box('ant',.17,.055,.065,(X_(3.78),0,z+.02),BK,.025,(0,math.radians(8),0),seg=1)
    ducktail(S,m,X_(3.95),X_(4.27),1.08,GB,lift=.025,th=.022)
    for sd in(1,-1):
        z=rtop(S,X_(4.14),sd*.545)
        if z:box('spoiler',.24,.012,.035,(X_(4.14),sd*.545,z+.005),GB,.006,(0,math.radians(-10),0),seg=1)
    wipers(S,m,2,None,.45)
    # --- arrière (Coupé restylé) : hauteurs relevées sur la photo arrière (caméra reconstituée par la plaque et la roue, sol à z=0 vérifié)
    rseam=lambda *a_,**k_:fseam(*a_,fwd=-1,**k_)
    SMK=M('smoke',(.012,.004,.006),0,.10,coat=1)
    yc,zc,w,h,po=fpoly(PL('rear13'));cpatch(S,'tlb',SMK,yc,zc,w,h,-1,0,.008,.02,poly=po,pair=False,nr=64)       # bandeau de feux fumé : boucle #13 de la vue arrière
    z4=PL('rear4');cpatch(S,'tl',m['LT'],0,float(z4[:,1].mean()),2*float(z4[:,0].max()),.016,-1,0,.012,.01,pw=10,pair=False,sub=(.1,.45,.9,.55))   # trait lumineux #4
    side_glass(S,'tl',m['LT'],_thin(Ld('side98'),.006),r=0,proud=.007)                                         # feu au flanc : boucle #98 du profil
    cseam_side(S,Ld('side3'),.005,SMK,False,.010,.02,'tl')                                                     # trait intérieur #3
    for k in('rear3','rear7'):rseam(k,.005,GB)                                                                 # bord bas du hayon (#3) et découpe de hayon (#7)
    plate_rear(S,m,.6635,.505,.125,off=-.008)                                                                   # plaque : boucle #19
    P17=[tuple(p) for p in PL('rear17')];cpatch(S,'bumpr',AN,0,.35,2*max(abs(p[0]) for p in P17),.30,-1,0,.003,.03,poly=[(p[0]/(2*max(abs(q[0]) for q in P17)),(p[1]-.35)/.30) for p in P17]+[(-.5,-.5),(.5,-.5)],pair=False,nr=64) if False else None
    yc,zc,w,h,po=fpoly(P17+[(-P17[-1][0],.2),(-P17[0][0],.2)]);cpatch(S,'bumpr',AN,yc,zc,w,h,-1,0,.003,.03,poly=po,pair=False,nr=64)   # bas de bouclier anthracite : sous la ligne #17
    side_glass(S,'bumpr',AN,_thin(Ld('side97'),.006)+[(L/2+2.466,.2),(L/2+1.887,.2)],r=0,proud=.006)           # bas de bouclier au flanc : sous la ligne #97
    for k in('rear14',):rseam(k,.005,GB,.004,True,'bumpr')                                                    # contour du bas de bouclier #14
    for k in('rear34',):
        ystrip(S,'refl',m['RD'],[(0.,float(p[0]),float(p[1])) for p in PL(k)],.03,.008,-1,.01,True)                                  # catadioptre #34
    yc,zc,w,h,po=fpoly(PL('rear30'));cpatch(S,'diff',GB,yc,zc,w,h,-1,0,.010,.04,poly=po,pair=True,nr=48)       # cuvette d'échappement #30
    for k in('rear16','rear5','rear15','rear18','rear32','rear33'):rseam(k,.006,GB,.004,False,'diff')          # lames et ailettes du diffuseur
    for k in('side113','side118','side119'):cseam_side(S,Ld(k),.005,GB,False,.008,.03,'bumpr')                  # lignes du bouclier arrière au flanc
    for sd in(1,-1):
        for yy in(.53,.65):
            xs=surf(S,sd*yy,.372,-1)
            if xs is not None:tip_trap(xs+.08,sd*yy,.372,.092,.062,.09,m['CH'])   # sorties dans la cuvette
def rv_x(S,m):
    """Urus (2018-2022), sans marque : vitrages au contour relevé (pointe effilée de custode, montants noirs laqués), ouïe d'aile, rétroviseurs,
    poignées, trappe, baguette basse ; face avant sans calandre classique : bandeau d'entrée d'air matriciel en nid d'abeille sous le capot,
    entrées latérales à trois lames couleur caisse, cadre en Y couleur caisse en volume, prise d'air basse à montants, lame inférieure noire,
    phares effilés ; arrière : lunette étroite, becquet de hayon, hayon à arêtes vives et creux de plaque, feux en Y reliés par un bandeau,
    fentes verticales d'angle, pare-chocs à diffuseur gris à ailettes et quatre sorties rondes"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    PB=M('pianob',(.01,.01,.011),0,.12,coat=1.);BK=M('bumpblk',(.025,.025,.028),0,.55);GRY=M('diffgry',(.115,.12,.125),.3,.5);CHS=M('chromes',(.62,.63,.65),1.,.18)
    # ================= vitrages (cam1 : rétroprojection sur le plan des vitres) =================
    # contour des vitres relevé sur la photo de profil (cam1) : bord bas = ceinture, montant B incliné vers l'arrière, montant de custode incliné vers l'avant, pointe de custode
    side_glass(S,'glassd',GL,[(2.806,1.516),(2.528,1.532),(2.367,1.516),(2.206,1.43),(1.939,1.317),(1.722,1.176),(1.725,1.141),(2.103,1.136),(2.576,1.162),(2.676,1.168)],r=[.01,.08,.06,.08,.08,.02,.015,.05,.08,.008],bez=GB,bw=.012)
    side_glass(S,'trim',PB,[(2.94,1.511),(2.806,1.516),(2.682,1.173),(2.803,1.173)],r=.008,proud=.005)                  # montant B
    side_glass(S,'glassd',GL,[(2.94,1.522),(3.171,1.511),(3.386,1.496),(3.654,1.459),(3.815,1.432),(3.918,1.39),(4.019,1.337),(4.045,1.305),(4.01,1.284),(3.896,1.253),(3.79,1.237),(3.631,1.227),(3.368,1.211),(3.156,1.195),(2.929,1.184)],r=[.008,.12,.12,.12,.08,.08,.04,.006,.01,.05,.08,.12,.12,.12,.008],bez=GB,bw=.012)
    side_glass(S,'trim',PB,[(3.566,1.448),(3.523,1.448),(3.678,1.201),(3.726,1.201)],r=.004,proud=.0055)              # montant de custode
    cpatch(S,'glassw',GL,0,0,1.50,.80,1,0,.012,.012,pw=7,taper=.17,pitch=62,xtop=X_(1.89),pair=False,bez=GB,bw=.022,nr=72)
    GLR=[(1.013,0.563,1.478),(0.963,0.482,1.480),(0.915,0.283,1.480),(0.902,0.001,1.481),(0.914,-0.282,1.480),(0.968,-0.495,1.480),(1.034,-0.577,1.480),(1.015,-0.588,1.472),(0.821,-0.608,1.392),(0.628,-0.631,1.308),(0.570,-0.628,1.280),(0.543,-0.440,1.280),(0.517,0.001,1.279),(0.543,0.441,1.280),(0.572,0.640,1.280),(0.624,0.643,1.305),(0.850,0.619,1.393),(0.908,0.585,1.444),(0.974,0.573,1.466)]   # contour de la lunette (photo de dos)
    lamp3c(S,'glassr',GB,GLR,0.,proud=.0025,depth=.012,grow=.008,fwd=-1)
    lamp3c(S,'glassr',GL,GLR,0.,proud=.0045,depth=.012,fwd=-1)
    wipers(S,m,2,X_(1.56),.55)
    # ================= lignes d'ouvrants =================
    seam_top(S,[(.16,.30),(.25,.62),(.60,.80),(1.10,.86),(1.48,.88)])                                   # capot (bord avant, joints d'ailes)
    for sd in(1,-1):
        seam_side(S,[(1.63,1.13),(1.62,1.0),(1.60,.80),(1.55,.62),(1.53,.40)],sides=(sd,))             # avant de la porte avant
        seam_side(S,[(2.765,1.17),(2.765,.30)],sides=(sd,))
        seam_side(S,[(3.91,1.25),(3.90,1.05),(3.86,.86),(3.78,.72),(3.70,.60)],sides=(sd,))           # arrière de la porte arrière (contourne l'arche)
        seam_side(S,[(2.0,.27),(3.55,.255)],sides=(sd,))                                               # bas de portes
    # ================= flancs =================
    for sd in(1,-1):
        side_glass(S,'vent',PB,[(1.59,1.074),(1.476,1.024),(1.358,.965),(1.41,.929),(1.446,.916),(1.519,.986)],r=.008,proud=.006)   # ouïe d'aile (sortie d'air de l'arche), contour relevé sur la photo de profil
        side_glass(S,'vent',PB,[(4.777,.929),(4.743,.921),(4.61,.735),(4.612,.714),(4.64,.719)],r=.004,proud=.004)                      # fente d'angle arrière vue de profil
        side_glass(S,'hdl',BK,[(2.717,.99),(2.665,1.027),(2.549,1.022),(2.47,.964),(2.46,.917),(2.523,.875),(2.602,.854),(2.68,.875),(2.717,.938)],r=.012,proud=.0025)   # creux de poignée avant
        side_glass(S,'hdl',BK,[(3.838,1.025),(3.77,1.051),(3.653,1.046),(3.572,1.015),(3.555,.967),(3.634,.952),(3.74,.947),(3.805,.968)],r=.012,proud=.0025)          # creux de poignée arrière
        side_strip(S,'trim',X_(3.50),X_(1.70),.24,.07,sd,BK,.008,.08)                                   # bas de caisse noir
        side_strip(S,'trim',X_(3.46),X_(1.73),.42,.012,sd,CHS,.006,.08)                                 # baguette basse argent
        yb=rside(S,X_(1.95),1.22,sd) or HW*.95;mirror_unit(S,m,X_(2.08),yb,1.26,sd,PB,1.,.035,bw=.081,ch=.078,ln=.25,yo=.965)
    handles_all(S,m,[X_(2.59)],.93,PA,ln=.22)
    handles_all(S,m,[X_(3.70)],1.0,PA,ln=.22)
    y=rside(S,X_(4.15),1.05,-1)
    RR=[]                                                                                                 # trappe de carburant : simple contour (rectangle arrondi) qui épouse le flanc
    for cd,cz,a0 in((4.15+.13-.045,1.05+.08-.045,0),(4.15-.13+.045,1.05+.08-.045,90),(4.15-.13+.045,1.05-.08+.045,180),(4.15+.13-.045,1.05-.08+.045,270)):
        RR+=[(cd+.045*math.cos(math.radians(a0+90*k/5)),cz+.045*math.sin(math.radians(a0+90*k/5))) for k in range(6)]
    seam_side(S,RR,w=.004,closed=True,sides=(-1,))
    for xa in S['axles']:
        for sd in(1,-1):arch_trim(S,'flare',xa,sd,BK,[(-.012,-.004),(.008,-.004),(.016,.008),(.016,.03),(.008,.04),(-.012,.038)],1.,n=26,a0=-6,a1=186)
    # ================= face avant (cam2 : photo de face, plan de la face) =================
    LHM=M('lampur',(.012,.013,.018),0.,.32,emit=(.5,.6,1.),es=.03,spec=.12);DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6)
    fx=lambda y,z:surf(S,y,z,1) or X_(.05)
    # phares : longs biseaux relevés en 3D sur les photos de face (cam2) et de profil (cam1) (d depuis le nez, |y|, z), enroulés sur l'angle de l'aile
    AMB=M('amber',(.30,.07,.025),0,.3,emit=(1.,.22,.03),es=.10,spec=.2);DRB=M('drlband',(.20,.215,.25),0,.4,emit=(.80,.86,1.),es=.06,spec=.15)
    LT=[(0.261,0.453,0.909),(0.322,0.525,0.927),(0.381,0.624,0.949),(0.446,0.728,0.970),(0.600,0.845,0.972),(0.690,0.896,0.927)]                  # arête haute
    LB=[(0.625,0.886,0.915),(0.561,0.881,0.887),(0.471,0.876,0.851),(0.360,0.871,0.832),(0.279,0.858,0.854),(0.230,0.812,0.855),
        (0.215,0.789,0.852),(0.183,0.715,0.843),(0.179,0.688,0.851),(0.160,0.583,0.845),(0.154,0.513,0.844),(0.240,0.465,0.901)]                                # arête basse (retour vers la pointe intérieure)
    YW=40.
    lamp3(S,'bezel',GB,LT+LB,YW,proud=.0035,depth=.02,grow=.007)
    lamp3(S,'lamp',LHM,LT+LB,YW,proud=.0065,depth=.02)
    lamp3(S,'lamp',DRB,[(0.278,0.484,0.913),(0.244,0.555,0.898),(0.229,0.606,0.891),(0.215,0.662,0.886),(0.230,0.715,0.893),(0.248,0.764,0.898),(0.215,0.789,0.852),(0.183,0.715,0.843),(0.179,0.688,0.851),(0.160,0.583,0.845),(0.154,0.513,0.844),(0.240,0.465,0.901)],YW,proud=.0085,depth=.015)                                      # bandeau clair du bas
    lamp3(S,'lamp',DRL,[(0.459,0.869,0.873),(0.294,0.853,0.872),(0.295,0.861,0.859),(0.460,0.872,0.860)],YW,proud=.0095,depth=.012)                          # barre blanche qui s'enroule sur le flanc
    lamp3(S,'lamp',AMB,[(0.690,0.896,0.927),(0.543,0.867,0.928),(0.470,0.870,0.876),(0.471,0.876,0.851),(0.561,0.881,0.887),(0.625,0.886,0.915)],YW,proud=.0095,depth=.012)   # clignotant d'angle
    lamp_strip(S,'lamp',DRL,[(0.543,0.867,0.928),(0.470,0.872,0.870)],.008,YW,proud=.0105)                                                            # trait blanc oblique
    cpatch(S,'bezel',GB,.668,.803,.086,.037,1,0,.0035,.01,pw=3.5)                                                                              # cache de lave-phare
    cpatch(S,'cap',m['PA'],.668,.803,.076,.027,1,0,.0055,.01,pw=3.5)
    seam_face(S,[(-.50,.905),(-.20,.912),(0,.926),(.20,.912),(.50,.905)],1)                             # bord avant du capot (pointe centrale)
    # grande ouverture noire (y ±.92, z .45-.775) fermée en bas par le cadre en Y couleur caisse
    OP=[(-.90,.775),(.90,.775),(.925,.62),(.90,.45),(.47,.585),(-.47,.585),(-.90,.45),(-.925,.62)]
    cpatch(S,'grille',GB,0,.69,.96,.19,1,0,.012,.07,pair=False,pw=10,nr=48)                             # bandeau central
    SI=[(.47,.775),(.92,.775),(.935,.62),(.905,.45),(.47,.585)]                                          # entrées latérales (sens extérieur = u>0)
    cpatch(S,'grille',GB,.70,.61,.48,.33,1,18,.012,.07,poly=[((y-.70)/.48,(z-.61)/.33) for y,z in SI],nr=40)
    hexgrid(S,'grille',BK,-.46,.46,.62,.76,.15,.016,.045)                                          # nid d'abeille du bandeau central
    cpatch(S,'grille',PB,0,.69,.12,.075,1,0,.026,.02,pair=False,pw=3,bez=BK,bw=.008)                   # module central (capteur)
    for sd in(1,-1):
        for zl,y0,y1 in((.725,.53,.90),(.655,.55,.91),(.59,.60,.90)):                                  # trois lames couleur caisse, coudées vers le haut côté intérieur
            band_s(S,'bumper',[(sd*y1,zl),(sd*(y0+.07),zl),(sd*y0,zl+.022)],.014,PA,pr=.022,dp=.06)
        band_s(S,'bumper',[(sd*.47,.585),(sd*.68,.522),(sd*.905,.452)],.032,PA,pr=.026,dp=.05)        # branche du Y vers l'angle bas
    band_s(S,'bumper',[(-.47,.585),(.47,.585)],.026,PA,pr=.026,dp=.05)                                  # traverse du Y
    # prise d'air basse noire entre les branches du Y : trois montants et barre basse couleur caisse
    LO=[(-.47,.568),(.47,.568),(.89,.44),(.90,.355),(-.90,.355),(-.89,.44)]
    LO=[(-.01,.568),(.47,.568),(.90,.44),(.91,.352),(-.01,.352)]
    cpatch(S,'grille',GB,.45,.46,.92,.216,1,0,.012,.08,poly=[((y-.45)/.92,(z-.46)/.216) for y,z in LO],nr=40)
    for y in(-.305,0,.31):band_s(S,'bumper',[(y,.445),(y,.352)],.026,PA,pr=.024,dp=.05)
    band_s(S,'bumper',[(-.62,.348),(.62,.348)],.016,PA,pr=.024,dp=.05)
    plate(S,'plate',fx(0,.505)+.012,0,.505,1,.52,.11,m['PL'],BK)
    for sd in(1,-1):                                                                                     # angles bas noirs et antibrouillards ronds
        cpatch(S,'grille',BK,sd*.74,.37,.22,.09,1,15,.006,.02,pw=4)
        cpatch(S,'lamp',M('fogur',(.5,.5,.5),.8,.2),sd*.745,.36,.035,.035,1,10,.012,.01,pw=2)
    # prise d'air latérale de l'angle avant relevée sur la photo de profil (cam1) : cavité noire, ailettes coudées couleur caisse
    lamp3(S,'grille',GB,[(0.394,0.890,0.750),(0.221,0.844,0.731),(0.229,0.863,0.669),(0.262,0.896,0.593),(0.290,0.910,0.515),(0.303,0.906,0.451),(0.341,0.911,0.441),(0.410,0.918,0.426),(0.465,0.928,0.458),(0.476,0.932,0.485),(0.447,0.935,0.585),(0.411,0.903,0.699)],80.,proud=.004,depth=.03)
    for FN in([(0.374,0.901,0.693),(0.242,0.872,0.696)],[(0.409,0.929,0.585),(0.345,0.917,0.594),(0.317,0.907,0.620),(0.244,0.884,0.623)],[(0.423,0.927,0.500),(0.370,0.921,0.510),(0.350,0.921,0.532),(0.280,0.910,0.541)],[(0.398,0.919,0.621),(0.328,0.909,0.625)],[(0.425,0.931,0.538),(0.361,0.923,0.542)]):lamp_strip(S,'bumper',PA,FN,.012,80.,proud=.009)
    bumper_swept(S,'bumper',.255,[(-.012,-.04),(.030,-.042),(.045,-.03),(.048,.015),(.035,.035),(-.012,.04)],BK,'f',stop=xf+.48,off=-.03)   # lame inférieure
    # ================= arrière (cam3 : photo arrière ; feux relevés en 3D sur les photos de dos et de profil, d depuis l'arrière) =================
    TS=M('tlsmoke',(.020,.004,.005),0,.06,coat=1.,emit=(1.,.03,.02),es=.006,spec=.25);TLN=M('tlline',(1.,.25,.2),0,.2,emit=(1.,.08,.05),es=1.4)
    GRF=M('framegr',(.20,.205,.21),.6,.4);TLS=M('tlslat',(.42,.43,.47),.8,.3);EXD=M('exhdark',(.022,.022,.025),.85,.35)
    ht=min(.64,(rside(S,X_(4.93),1.22,1) or .72)-.03)
    prism_y('spoiler',[(X_(4.80),1.216),(X_(4.915),1.219),(X_(4.918),1.207),(X_(4.80),1.204)],-ht,ht,PB)               # becquet de hayon noir laqué
    # feux : long biseau fumé (bandeau) avec crochet d'angle, filet rouge, lames ; coin latéral en pointe sur le flanc
    TLO=[(0.259,0.397,1.198),(0.250,0.376,1.180),(0.242,0.364,1.165),(0.236,0.362,1.153),(0.230,0.365,1.141),(0.226,0.372,1.132),(0.225,0.404,1.130),(0.225,0.458,1.130),(0.225,0.512,1.128),(0.225,0.566,1.126),(0.224,0.620,1.125),(0.229,0.647,1.123),(0.232,0.668,1.120),(0.232,0.679,1.109),(0.236,0.701,1.096),(0.240,0.728,1.069),(0.245,0.750,1.058),(0.254,0.783,1.057),(0.277,0.827,1.058),(0.290,0.839,1.066),(0.304,0.850,1.079),(0.320,0.862,1.096),(0.326,0.865,1.106),(0.326,0.852,1.139),(0.321,0.841,1.152),(0.313,0.829,1.161),(0.308,0.818,1.171),(0.305,0.807,1.179),(0.299,0.796,1.182),(0.294,0.785,1.185),(0.270,0.757,1.187),(0.259,0.729,1.190),(0.259,0.702,1.193),(0.260,0.675,1.195),(0.259,0.648,1.195),(0.260,0.594,1.197),(0.260,0.540,1.198),(0.259,0.459,1.198)]   # contour du feu vu de dos
    TLW=[(0.266,0.792,1.141),(0.326,0.860,1.137),(0.380,0.877,1.125),(0.436,0.886,1.107),(0.491,0.891,1.088),(0.549,0.895,1.068),(0.516,0.904,1.055),(0.477,0.911,1.034),(0.444,0.917,1.016),(0.425,0.919,1.014),(0.388,0.913,1.023),(0.346,0.905,1.035),(0.306,0.865,1.064),(0.277,0.823,1.089)]   # pointe latérale vue de profil
    lamp3(S,'tl',GB,TLO,25.,proud=.003,depth=.02,grow=.005,fwd=-1)
    lamp3(S,'tl',TS,TLO,25.,proud=.0055,depth=.02,fwd=-1)
    lamp3(S,'tl',GB,TLW,80.,proud=.0035,depth=.02,grow=.004,fwd=-1)
    lamp3(S,'tl',TS,TLW,80.,proud=.0065,depth=.02,fwd=-1)
    lamp_strip(S,'tl',TLN,[(0.236,0.370,1.153),(0.237,0.432,1.154),(0.238,0.512,1.154),(0.237,0.593,1.150),(0.236,0.647,1.147),(0.244,0.701,1.144),(0.255,0.756,1.143),(0.273,0.794,1.140)],.0065,25.,proud=.0085,fwd=-1)                                           # filet rouge
    lamp_strip(S,'tl',TLN,[(0.351,0.890,1.084),(0.395,0.904,1.067),(0.437,0.912,1.045)],.006,80.,proud=.0095,fwd=-1)
    lamp_strip(S,'tl',TLS,[(0.310,0.849,1.099),(0.290,0.817,1.127)],.008,25.,proud=.0085,fwd=-1)                                            # lames du crochet
    lamp_strip(S,'tl',TLS,[(0.301,0.843,1.087),(0.284,0.815,1.116)],.008,25.,proud=.0085,fwd=-1)
    lamp3(S,'vent',PB,[(0.289,0.866,0.973),(0.262,0.834,0.974),(0.262,0.837,0.963),(0.276,0.870,0.890),(0.282,0.890,0.839),(0.288,0.909,0.777),(0.296,0.915,0.766),(0.323,0.930,0.770),(0.329,0.930,0.795),(0.325,0.922,0.841),(0.303,0.896,0.912)],35.,proud=.002,depth=.02,fwd=-1)                                            # fente d'angle
    cpatch(S,'tl',PB,0,1.159,.70,.056,-1,0,.007,.02,pw=10,pair=False)                                    # bandeau noir laqué central
    # hayon : contour, creux de plaque
    seam_face(S,[(-.646,1.17),(-.646,.79),(.646,.79),(.646,1.17)],-1)
    cpatch(S,'plate',PA,0,.915,.58,.18,-1,0,-.012,.02,pw=6,pair=False)                                  # creux de plaque (en retrait)
    plate_rear(S,m,.915,.52,.11)
    # pare-chocs arrière : partie basse noire, diffuseur gris à ailettes et nid d'abeille, catadioptres, quatre sorties
    seam_face(S,[(-.92,.64),(-.70,.655),(.70,.655),(.92,.64)],-1)
    bumper_swept(S,'bumpr',.43,[(-.010,-.045),(.003,-.047),(.006,-.04),(.006,.04),(.003,.047),(-.010,.045)],BK,'r',stop=xr-.68)    # lèvre basse
    DF=[(-.01,.585),(.60,.585),(.62,.42),(-.01,.42)]                                                    # diffuseur gris (une moitié par côté)
    cpatch(S,'bumpr',GRY,.30,.47,.62,.19,-1,0,.012,.03,poly=[((y-.30)/.62,(z-.47)/.19) for y,z in DF],nr=32)
    cpatch(S,'bumpr',GB,0,.634,1.08,.052,-1,0,.010,.02,pw=8,pair=False)                                   # bandeau nid d'abeille
    CRN=[(0.284,0.900,0.615),(0.136,0.562,0.644),(0.136,0.610,0.588),(0.139,0.643,0.561),(0.193,0.779,0.553),(0.262,0.900,0.537)]   # coin noir laqué (photo de dos)
    FRM=[(0.279,0.900,0.507),(0.240,0.868,0.525),(0.192,0.779,0.540),(0.153,0.683,0.547),(0.138,0.637,0.566),(0.137,0.594,0.609),(0.136,0.557,0.652),(0.130,0.519,0.668),(0.115,0.428,0.671),(0.102,0.214,0.672),(0.101,0.001,0.672)]   # cadre gris : traverse haute, courbe d'angle, barre basse
    XS=[(0.289,0.900,0.501),(0.240,0.868,0.519),(0.192,0.779,0.532),(0.152,0.683,0.523),(0.143,0.648,0.491),(0.137,0.632,0.417),(0.138,0.632,0.331),(0.256,0.891,0.324),(0.348,0.900,0.341)]   # entourage noir des sorties d'échappement
    BS=[(0.372,0.900,0.590),(0.284,0.900,0.615),(0.136,0.562,0.644),(0.130,0.519,0.668),(0.101,0.001,0.672),(0.040,0.001,0.347),(0.377,0.900,0.372)]   # bas de pare-chocs noir : de la traverse haute au bas de caisse
    GQ=[(0.152,0.683,0.526),(0.143,0.648,0.491),(0.137,0.632,0.417),(0.130,0.605,0.412),(0.131,0.605,0.556),(0.137,0.637,0.556)]   # flanc gris du diffuseur
    ypatch(S,'bumpr',BK,BS,.0045,-1,h=.04)
    ypatch(S,'bumpr',BK,XS,.0055,-1,h=.04)
    ypatch(S,'bumpr',GRF,GQ,.0085,-1)
    ypatch(S,'bumpr',PB,CRN,.0065,-1)
    ystrip(S,'bumpr',GRF,FRM,.040,.0105,-1)
    DB=[(-.01,.425),(.62,.425),(.62,.375),(-.01,.375)]                                                  # dessous noir du diffuseur
    cpatch(S,'bumpr',BK,.30,.40,.62,.05,-1,0,.004,.02,poly=[((y-.30)/.62,(z-.40)/.05) for y,z in DB],nr=24)
    for y in(-.381,-.117,.147,.41):
        xs=surf(S,y,.51,-1) or X_(L)+.02
        prism_x('fin',[(y-.008,.39),(y+.008,.39),(y+.008,.57),(y-.008,.57)],xs-.012,xs+.04,GRY,bev=.003)
    lamp_strip(S,'tl',M('refl',(.45,.02,.02),0,.3,emit=(1,.05,.02),es=.15),[(0.249,0.885,0.635),(0.196,0.779,0.645),(0.157,0.670,0.654),(0.137,0.557,0.663)],.016,15.,proud=.008,fwd=-1)   # catadioptre
    for sd in(1,-1):
        for y in(.808,.698):
            xs=surf(S,sd*y,.405,-1)
            if xs is not None:
                cyl('exhb',.058,.05,(xs+.014,sd*y,.405),(0,math.pi/2,0),BK,24)
                exhaust(xs+.006,sd*y,.405,.045,.035,EXD,m['DK'])
    z=rtop(S,X_(4.30),0)
    if z:box('ant',.14,.04,.045,(X_(4.30),0,z+.015),PA,.02,seg=2)
def band_s(S,name,pts,w,mat,pr=.012,dp=.03,fwd=1,st=.012):
    """jonc en volume continu qui épouse la face avant (fwd=1) ou arrière (-1) : polyligne (y,z) de largeur w, saillie pr, ancrage dp"""
    Q=[pts[0]]
    for a,b in zip(pts,pts[1:]):
        k=max(1,int(math.hypot(b[0]-a[0],b[1]-a[1])/st));Q+=[(a[0]+(b[0]-a[0])*t/k,a[1]+(b[1]-a[1])*t/k) for t in range(1,k+1)]
    V=[];n=len(Q)
    for i,(y,z) in enumerate(Q):
        a=Q[max(i-1,0)];b=Q[min(i+1,n-1)];ty,tz=b[0]-a[0],b[1]-a[1];l=math.hypot(ty,tz) or 1.;ny,nz=-tz/l*w/2,ty/l*w/2
        for (yy,zz) in((y-ny,z-nz),(y+ny,z+nz)):
            xs=surf(S,yy,zz,fwd)
            if xs is None:xs=surf(S,y,z,fwd) or 0.
            V.append((xs+fwd*pr,yy,zz));V.append((xs-fwd*dp,yy,zz))
    F=[]
    for i in range(n-1):
        a,b=4*i,4*(i+1)
        F+=[(a,a+2,b+2,b),(a+1,b+1,b+3,a+3),(a,b,b+1,a+1),(a+2,a+3,b+3,b+2)]
    F+=[(0,1,3,2),(4*(n-1),4*(n-1)+2,4*(n-1)+3,4*(n-1)+1)]
    return solid(name,V,F,mat,True)
def hexgrid(S,name,mat,y0,y1,z0,z1,cell,wall,depth,fwd=1):
    """grille en nid d'abeille en volume (un seul maillage) posée sur la face avant/arrière : cellules hexagonales de pas cell,
    parois d'épaisseur wall et de profondeur depth, qui suivent la surface de la caisse"""
    V=[];F=[];r=cell/math.sqrt(3);dy=cell;dz=1.5*r;row=0;z=z0+r*.5
    while z<z1-r*.3:
        y=y0+(dy/2 if row%2 else 0)
        while y<y1+1e-6:
            xs=surf(S,y,z,fwd)
            if xs is not None:
                H=[(y+r*math.sin(math.radians(60*k)),z+r*math.cos(math.radians(60*k))) for k in range(6)]
                for k in range(6):
                    (ya,za),(yb,zb)=H[k],H[(k+1)%6]
                    if not(z0<=za<=z1 and z0<=zb<=z1):continue
                    mx,mz=(ya+yb)/2-y,(za+zb)/2-z;ln=math.hypot(mx,mz);nx,nz=mx/ln*wall/2,mz/ln*wall/2
                    for (a,b) in(((ya-nx,za-nz),(yb-nx,zb-nz)),((ya+nx,za+nz),(yb+nx,zb+nz))):pass
                    q=[(ya-nx,za-nz),(yb-nx,zb-nz),(yb+nx,zb+nz),(ya+nx,za+nz)];i0=len(V)
                    for yy,zz in q:V.append((xs+fwd*.006,yy,zz))
                    for yy,zz in q:V.append((xs-fwd*depth,yy,zz))
                    F+=[(i0,i0+1,i0+2,i0+3),(i0+4,i0+7,i0+6,i0+5),(i0,i0+4,i0+5,i0+1),(i0+1,i0+5,i0+6,i0+2),(i0+2,i0+6,i0+7,i0+3),(i0+3,i0+7,i0+4,i0)]
            y+=dy
        z+=dz;row+=1
    return solid(name,V,F,mat,False) if V else None
def cowl_tg(body):
    """pare-brise du plan coté (Kodiaq) : le dessus place le haut du vitrage à x 0,54 aux angles (0,62 dans la coque) et sa base reculée de 7 cm aux angles,
    la face et le profil gardent l'axe : coins du pare-brise abaissés (bombé transversal), nul dans l'axe, sans toucher aux silhouettes"""
    A=float(os.environ.get('TGCOWL','.08'))
    for v in body.data.vertices:
        x,y,z=v.co;ay=abs(y)
        if z<1.10:continue
        w=float(sstep((x-.30)/.18))*(1-float(sstep((x-1.12)/.12)));f=1-float(sstep((ay-.70)/.08))
        if w>0 and f>0:v.co.z=z-A*(ay/.70)**2*w*f
    for v in body.data.vertices:                                   # dessous entre les roues : vues de face et de dos à z .30, profil (bas de caisse extérieur) à .284
        x,y,z=v.co
        if z<.31 and abs(x)<1.9:v.co.z=z+.013*(1-float(sstep((abs(y)-.62)/.12)))
    body.data.update()
def tg_x(S,m):
    """Kodiaq II (2024), sans marque : pièces relevées sur le plan coté (the-blueprints.com, Kodiaq 2024) zone par zone"""
    mm_(m);L=S['L'];W=S['W'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR'];DK=m['DK']
    PB=M('pianob',(.01,.01,.011),0,.12,coat=1.)
    cq=lambda a,b:a if XQX else b                                          # pas des remplissages : fin en XQ, plus large en jeu standard (budget de triangles)
    P_=lambda k:[tuple(map(float,q)) for q in PL(k)]
    def sfill(name,mat,P,h=.004,cell=.012,smooth=False,obj=None):          # remplissage conforme d'un contour du plan de profil [(x,z)], deux flancs
        return cfillg(S,name,mat,[(-x,z) for x,z in P],obj=obj,pair=True,yaw=90.,c=(0.,0.),org=(0.,0.,0.),h=h,cell=cell,smooth=smooth)
    def pip(P,a,b):                                                          # points (a,b) dans le polygone P
        P=np.asarray(P,float);ins=np.zeros(len(a),bool)
        for i in range(len(P)):
            (ya,za),(yb,zb)=P[i],P[(i+1)%len(P)]
            if za==zb:continue
            ins^=((za>b)!=(zb>b))&(a<ya+(b-za)*(yb-ya)/(zb-za))
        return ins
    body=S['body']
    # --- habillage noir du bas de caisse (passages de roue, bas de portes, coins de boucliers) : faces de caisse sous la courbe du plan passées en noir,
    #     puis bande conforme dont le bord haut suit la courbe (profil) ; bas de bouclier arrière et lame avant au contour des vues de dos et de face
    T=np.array(P_('side_bas_noir'));T=T[np.argsort(T[:,0])];zc=lambda x:np.interp(x,T[:,0],T[:,1])
    RB_=np.array(P_('rear_bas_noir'));FB_=np.array(P_('front_bas'))
    C_=np.array([p.center for p in body.data.polygons]);N_=np.array([p.normal for p in body.data.polygons])
    Vv=np.array([v.co for v in body.data.vertices]);vlow=Vv[:,2]<zc(Vv[:,0])-.004
    low=np.array([all(vlow[list(p.vertices)]) for p in body.data.polygons])|((N_[:,0]<-.05)&(C_[:,0]<-1.9)&pip(RB_,C_[:,1],C_[:,2]+.012))|((N_[:,0]>.05)&(C_[:,0]>1.9)&pip(FB_,C_[:,1],C_[:,2]+.012))
    for p,l,c in zip(body.data.polygons,low,C_):
        if c[2]>.12:p.material_index=2 if l else (0 if p.material_index==2 else p.material_index)
    cc=cq(.02,.04)
    TT=P_('side_bas_noir');sfill('clad',TR,TT+[(TT[-1][0],.05),(TT[0][0],.05)],h=.003,cell=cc)
    cfillg(S,'rclad',TR,fitc(S,P_('rear_bas_noir'),c=(0.,.52),fwd=-1,step=.02,closed=True,h=.004),pair=False,fwd=-1,c=(0.,.52),h=.004,cell=cc)
    cfillg(S,'fclad',TR,fitc(S,P_('front_bas'),c=(0.,.32),step=.02,closed=True,h=.004),pair=False,c=(0.,.32),h=.004,cell=cc)
    # --- vitrages de flanc : cadre noir brillant (contour sombre du plan), glaces au contour du plan
    sfill('dlo',PB,P_('side_dlo'),h=.003,cell=cq(.02,.035))
    for k in('side_vitre_av','side_vitre_ar','side_vitre_fixe','side_custode'):sfill('glass',GL,P_(k),h=.006,cell=cq(.015,.045),smooth=True)
    # --- pare-brise et lunette : contours des vues de face et de dos déprojetés suivant la normale du vitrage
    cg=cq(.015,.045)
    def screen(name,mat,k,d0,d1,fwd,h,grow=0.):
        za,zb=rtop(S,X_(d0)),rtop(S,X_(d1));pit=90-math.degrees(math.atan2(abs(zb-za),abs(d1-d0)))
        Pm=body.ray_cast(Vector((X_((d0+d1)/2),0,6.)),Vector((0,0,-1)))[1];o_=(Pm.x,0.,Pm.z);c_=(0.,Pm.z)
        P=P_(k)
        if grow:                                                              # cadre : enveloppe convexe du contour élargie de grow
            from scipy.spatial import ConvexHull
            A=np.array(P);A=A[ConvexHull(A).vertices];cy_,cz_=A.mean(0);wy,wz=np.ptp(A[:,0]),np.ptp(A[:,1])
            P=[(cy_+(y-cy_)*(wy+2*grow)/wy,cz_+(z-cz_)*(wz+2*grow)/wz) for y,z in A]
        Q=fitc(S,P,c=c_,pit=pit,org=o_,fwd=fwd,h=h,step=.02,closed=True)
        return cfillg(S,name,mat,Q,pair=False,fwd=fwd,pit=pit,org=o_,c=c_,h=h,cell=cg,smooth=True)
    screen('wframe',PB,'front_pare_brise',1.35,2.05,1,.004,grow=.018)
    screen('glassw',GL,'front_pare_brise',1.35,2.05,1,.007)
    screen('hframe',PB,'rear_cadre_lunette',4.26,4.44,-1,.004)
    screen('glassr',GL,'rear_lunette',4.26,4.44,-1,.007)
    # --- face avant : contours relevés sur le plan (vue de face), déprojetés sur la caisse (fitc) ; calandre et pare-chocs dans l'esprit du Bronco (cadre, fond, lames)
    KF=M('kframe',(.010,.010,.012),.3,.22,coat=1.);KB=M('kbartg',(.012,.012,.014),.35,.25,coat=.6);GM=M('mesh3',(.060,.060,.066),.5,.38)
    LI=M('lampin',(.16,.17,.20),.6,.22,coat=1.);DR=M('drltg',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6);CR=m['CH']
    def zr(P,y):
        zs=[]
        for i in range(len(P)):
            (y0,z0),(y1,z1)=P[i],P[(i+1)%len(P)]
            if (y0-y)*(y1-y)<=0 and y0!=y1:zs.append(z0+(z1-z0)*(y-y0)/(y1-y0))
        return (min(zs),max(zs)) if zs else None
    def shrink(P,k,c):return [(c[0]+(y-c[0])*k[0],c[1]+(z-c[1])*k[1]) for y,z in P]
    # calandre : fond sombre, cadre noir brillant épais, lames verticales (pas du plan)
    FK=P_('front_calandre');cK=(0.,.80);QK=fitc(S,FK,c=cK,h=.018,step=.02,closed=True)
    cband(S,'kidf',KF,QK,.022,.018,pair=False,c=cK)
    FKi=shrink(FK,(.965,.92),(0.,.803));ppatch(S,'kidg',GB,fitc(S,FKi,c=cK,h=.004,step=.02,closed=True),c=cK,pair=False,proud=.004,depth=.01,nr=160)
    for y in np.arange(-.546,.547,.052):
        r_=zr(FKi,y)
        if r_ is None or r_[1]-r_[0]<.05:continue
        zb,zt=r_;cpatch(S,'bar',KB,y,(zb+zt)/2,.016,zt-zb-.012,1,0,.020,.012,pw=8,pair=False)
    # projecteurs : boîtier sombre au contour du plan, deux modules, filet de jour sur le bord haut ; feu bas (antibrouillard) sous l'optique
    cH=(.68,.93);yH=32;HQ=fitc(S,P_('front_phare'),yaw=yH,c=cH,h=.008,step=.015,closed=True)
    cfillg(S,'hll',LI,HQ,yaw=yH,c=cH,h=.008,cell=cq(.012,.025),smooth=True)
    cband(S,'hlf',TR,HQ,.008,.009,yaw=yH,c=cH)
    for yy,zz in((.795,.955),(.705,.948)):
        cc=[(yy+.030*math.cos(t*math.pi/8),zz+.014*math.sin(t*math.pi/8)) for t in range(16)]
        ppatch(S,'hlm',m['LH'],fitc(S,cc,yaw=yH,c=cH,h=.012,step=.01,closed=True),yaw=yH,c=cH,proud=.012,depth=.02,nr=32)
    HT=sorted([q for q in P_('front_phare') if q[1]>.94],key=lambda q:q[0])
    if len(HT)>3:cband(S,'drl',DR,fitc(S,[(y,z-.010) for y,z in HT],yaw=yH,c=cH,h=.011,step=.02),.008,.011,yaw=yH,c=cH,closed=False,mid=True,step=.02)
    cF=(.75,.80);FQ=fitc(S,P_('front_feu_bas'),yaw=yH,c=cF,h=.008,step=.015,closed=True)
    cfillg(S,'fll',LI,FQ,yaw=yH,c=cF,h=.008,cell=.01,smooth=True);cband(S,'flf',TR,FQ,.007,.009,yaw=yH,c=cF)
    ppatch(S,'flm',m['LH'],fitc(S,[(.80+.032*math.cos(t*math.pi/8),.795+.012*math.sin(t*math.pi/8)) for t in range(16)],yaw=yH,c=cF,h=.012,step=.01,closed=True),yaw=yH,c=cF,proud=.012,depth=.02,nr=32)
    # entrée basse : fond nid d'abeilles au contour du plan, plaque de radar ovale ; prises d'air verticales des coins
    cG=(0.,.47);QG=fitc(S,P_('front_grille_basse'),c=cG,h=.006,step=.02,closed=True)
    cfillg(S,'cing',GB,QG,pair=False,c=cG,h=.004,cell=cq(.02,.04))
    cband(S,'cinf',KF,QG,.010,.008,pair=False,c=cG)
    honey(S,'cinh',GM,fitc(S,shrink(P_('front_grille_basse'),(.97,.86),(0.,.468)),c=cG,h=.010,step=.02,closed=True),.040,.0045,.010,pair=False,c=cG)
    ppatch(S,'radar',GB,fitc(S,[(.055*math.cos(t*math.pi/12),.458+.024*math.sin(t*math.pi/12)) for t in range(24)],c=cG,h=.014,step=.01,closed=True),c=cG,pair=False,proud=.014,depth=.01,nr=48)
    cO=(.82,.56);OQ=fitc(S,P_('front_ouie'),yaw=50,c=cO,h=.006,step=.015,closed=True)
    cfillg(S,'ouie',GB,OQ,yaw=50,c=cO,h=.006,cell=.01);cband(S,'ouief',KF,OQ,.008,.008,yaw=50,c=cO)
    # --- bas du hayon et feux : lèvre en surplomb au-dessus du bouclier (profil : x -2,346 de z 1,04 à 1,21, creux à x -2,29 vers z 1,0)
    R=[]
    for y in np.linspace(-.86,.86,35):
        ok,lc,nr,_=body.ray_cast(Vector((-9,y,1.12)),Vector((1,0,0)))
        if not ok or nr.x>-.35:continue                                     # rayon hors de la face arrière (coin plus arrondi en XQ) : pas d'anneau, la lèvre ne déborde pas en aileron
        xs=lc.x;k=max(0.,1-(abs(y)/.86)**4);d=.068*k+.004
        R.append([(xs+.01,y,1.226),(xs-d,y,1.208),(xs-d-.002,y,1.12),(xs-d,y,1.04),(xs+.01,y,1.026)])
    lip=loft_rings('hatchlip',R,PA);rsurf=rc_merge([body,lip],'rearsurf')
    # --- feux arrière à signature en C (vue de dos) : boîtier rouge au contour du plan, fond fumé, C orange et barres blanches, bandeau rouge bas
    #     prolongé vers le centre (barre sous le hayon) ; vue de profil : retour du boîtier sur l'aile
    LB=M('lampbody',(.030,.004,.006),.3,.10,coat=1.);TL=M('tlred',(.42,.01,.012),.2,.18,coat=1.);WL=M('tlwhite',(.85,.86,.9),0,.2,emit=(1,.95,.95),es=.6)
    cT=(.62,1.11);yT=36;RD=dict(yaw=yT,c=cT,fwd=-1,obj=rsurf)
    RF=[(-y,z) for y,z in P_('rear_feu')];QT=fitc(S,RF,step=.015,closed=True,h=.006,**RD)
    cfillg(S,'tlh',TL,QT,h=.006,cell=cq(.012,.025),smooth=True,**RD)
    cfillg(S,'tli',LB,fitc(S,shrink(RF,(.93,.70),(.61,1.112)),step=.015,closed=True,h=.008,**RD),h=.008,cell=cq(.012,.025),smooth=True,**RD)
    C_t=[(.686,1.142),(.740,1.143),(.785,1.138),(.800,1.124),(.802,1.100),(.795,1.081),(.775,1.075),(.70,1.073),(.60,1.072),(.512,1.070)]
    cband(S,'tlc',m['LO'],fitc(S,C_t,step=.012,h=.011,**RD),.010,.011,closed=False,mid=True,step=.015,**RD)
    for P2 in([(.413,1.134),(.762,1.134)],[(.682,1.098),(.762,1.098)]):cband(S,'tlw',WL,fitc(S,P2,step=.015,h=.012,**RD),.008,.012,closed=False,mid=True,step=.015,**RD)
    cband(S,'tl',m['LT'],fitc(S,[(.80,1.050),(.60,1.048),(.42,1.047)],step=.015,h=.011,**RD),.014,.011,closed=False,mid=True,step=.015,uvc=(.359,.859),**RD)
    RBr=P_('rear_barre');cfillg(S,'tlb',m['LT'],fitc(S,RBr,c=(0.,1.06),fwd=-1,obj=rsurf,step=.015,closed=True,h=.008),pair=False,fwd=-1,obj=rsurf,c=(0.,1.06),h=.008,cell=.01,uvc=(.359,.859))
    cfillg(S,'stop3',m['LT'],fitc(S,P_('rear_stop'),c=(0.,1.52),fwd=-1,step=.015,closed=True,h=.006),pair=False,fwd=-1,c=(0.,1.52),h=.006,cell=.008,uvc=(.359,.859))
    sfill('tls',TL,P_('side_feu'),h=.006,cell=cq(.012,.025),smooth=True,obj=rsurf)
    for o in [o for o in bpy.data.objects if o.name.split('.')[0] in('tls','tlh','tli','tlc','tlw')]:   # partage au coin : retour latéral (tls) sans ses faces tournées vers l'arrière, feu de hayon sans ses faces tournées vers le côté
        bm=bmesh.new();bm.from_mesh(o.data);mw=o.matrix_world.to_3x3();sl=o.name.startswith('tls')
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if ((mw@f.normal).normalized().x<-.8 if sl else abs((mw@f.normal).normalized().y)>.8)],context='FACES');bm.to_mesh(o.data);bm.free()
    rc_free(rsurf)
    # bouclier arrière : sabot gris en U, catadioptres des coins (dos et profil), sorties d'échappement cachées sous le bouclier
    SK=M('skidtg',(.32,.33,.35),.6,.35)
    cfillg(S,'skid',SK,fitc(S,P_('rear_skid'),c=(0.,.63),fwd=-1,step=.015,closed=True,h=.008),pair=False,fwd=-1,c=(0.,.63),h=.008,cell=.01)
    RR=[(-y,z) for y,z in P_('rear_catadioptre')];cfillg(S,'rfl',m['LT'],fitc(S,RR,c=(.72,.62),yaw=40,fwd=-1,step=.01,closed=True,h=.008),c=(.72,.62),yaw=40,fwd=-1,h=.008,cell=.008,uvc=(.359,.859))
    sfill('rfl',m['LT'],P_('side_catadioptre'),h=.008,cell=.01)
    EXD=M('exhdark',(.022,.022,.025),.85,.35);cyl('exh',.030,.10,(-2.20,-.45,.405),(0,math.pi/2,0),EXD,20);cyl('exhi',.022,.01,(-2.25,-.45,.405),(0,math.pi/2,0),M('exhin',(.004,.004,.004),0,.9),16)   # sortie cachée sous le bouclier (côté droit, EXH)
    # --- flancs : poignées (cuvette sombre, poignée couleur caisse), joints de portes et pli bas des portes relevés sur le plan de profil
    D_=lambda P:[(L/2-x,z) for x,z in P]
    for k in('side_poignee_av','side_poignee_ar'):
        Ph=P_(k);cx=sum(q[0] for q in Ph)/len(Ph);cz=sum(q[1] for q in Ph)/len(Ph)
        sfill('pocket',DK,Ph,h=.002,cell=.01);sfill('hdl',PA,[(cx+(x-cx)*.9,cz+(z-cz)*.62) for x,z in Ph],h=.012,cell=.01,smooth=True)
    for k in('side_joint_av','side_joint_b','side_joint_ar'):cseam_side(S,D_(P_(k)),w=.006,mat=GB,off=.003,step=.02,name='seam')
    CRS=M('creasetg',(.035,.045,.040),.3,.5)
    cseam_side(S,D_(P_('side_pli_bas')),w=.005,mat=CRS,off=.002,step=.03,name='crease')
    # --- toit : panneau noir et deux glaces du toit panoramique (vue de dessus)
    def tfill(name,mat,P,h):return cfillg(S,name,mat,[(y,-x) for x,y in P],pair=False,pit=89.9,c=(0.,0.),org=(0.,0.,1.),h=h,cell=cq(.02,.06),smooth=True)
    RA=P_('top_toit_av');RR_=P_('top_toit_ar');x0=min(q[0] for q in RR_)-.035;x1=max(q[0] for q in RA)+.035;yy=max(abs(q[1]) for q in RA+RR_)+.035
    tfill('roofp',PB,[(x1,yy),(x0,yy),(x0,-yy),(x1,-yy)],.003)
    tfill('glassp',GL,RA,.006);tfill('glassp',GL,RR_,.006)
    # --- rétroviseurs : coque balayée (vues de dessus et de face du plan), glace sombre à l'arrière, pied sur la porte
    MT=[(.835,.665,.835,1.098,1.262),(.93,.655,.816,1.098,1.260),(1.0,.631,.771,1.104,1.248),(1.05,.619,.736,1.110,1.225),(1.075,.610,.700,1.125,1.205),(1.089,.607,.652,1.150,1.180)]
    for sd in(1,-1):
        mirror_swept(S,m,sd,PA,MT,[(.86,1.11,1.25),(1.06,1.13,1.215)])
        mirror_foot(S,sd,PB,.640,.775,[(.76,1.100,1.170,.60),(.80,1.102,1.172,.85),(.85,1.108,1.180,1.),(.88,1.112,1.185,1.)],name='mir')     # pied noir sur la porte (profil : x .64-.78)
    # --- barres de toit basses (vue de dessus : axe y 0,535 à l'arrière, 0,58 à l'avant, x -1,61 à 0,22) : dessus sur le profil du plan, pieds posés sur le pavillon, bouts arrondis
    for sd in(1,-1):
        R=[]
        for x in np.linspace(-1.61,.22,38):
            e=min(1.,(x+1.61)/.06,(.22-x)/.06);zt=float(S['H'].top(x))+.002;zb=(rtop(S,x,sd*(.535+.045*(x+1.61)/1.83)) or zt-.03)-.006;zt=zb+(zt-zb)*(.35+.65*math.sqrt(max(e,0.)))
            c=.535+.045*(x+1.61)/1.83;R.append([(x,sd*y,z) for y,z in((c-.017,zb),(c+.017,zb),(c+.014,zt-.010),(c+.007,zt),(c-.007,zt),(c-.014,zt-.010))])
        loft_rings('rail',R,m['CH'])
    # --- becquet de pavillon (profil : bord de fuite x -2,11 à z 1,53-1,56)
    prism_y('spoiler',[(-1.90,1.581),(-2.0,1.571),(-2.06,1.561),(-2.095,1.553),(-2.108,1.541),(-2.10,1.527),(-2.03,1.525),(-1.90,1.55)],-.58,.58,PA)
    # --- antenne requin (profil : x -1,56 à -1,48, sommet 1,666)
    prism_y('ant',[(-1.48,1.63),(-1.505,1.668),(-1.53,1.664),(-1.565,1.63)],-.03,.03,PA)
    # --- déflecteurs d'air sous caisse devant les roues avant (vue de face : y .56 à .64, z .225 à .30)
    for sd in(1,-1):prism_y('skid',[(1.86,.30),(1.99,.30),(1.99,.262),(1.94,.24),(1.88,.225)],sd*.56,sd*.64,DK)   # devant les roues avant seulement (le plan arrière n'en montre pas)

def inset_poly(P,d):
    """décalage vers l'intérieur d'un polygone convexe (y,z) de d : chaque arête reculée de d, sommets recalculés"""
    P=[np.array(p,float) for p in P];n=len(P);ar=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n));sg=1. if ar>0 else -1.;E=[]
    for i in range(n):
        t=P[(i+1)%n]-P[i];t=t/np.linalg.norm(t);E.append((P[i]+np.array([-t[1],t[0]])*sg*d,t))
    out=[]
    for i in range(n):
        (p1,t1),(p2,t2)=E[i-1],E[i];A=np.array([t1,-t2]).T
        if abs(np.linalg.det(A))<1e-9:out.append((float(p2[0]),float(p2[1])));continue
        k=np.linalg.solve(A,p2-p1);q=p1+t1*k[0];out.append((float(q[0]),float(q[1])))
    return out
def cband(S,name,mat,P,w,h,obj=None,pair=True,base=-.004,top_in=.004,yaw=0.,c=None,closed=True,mid=False,step=.05,nw=1,fwd=1,uvc=None):
    """ruban en relief qui épouse la surface (lancers de rayons) le long de la polyligne P [(y,z)] du côté gauche : fermée (cadre, largeur w vers
    l'intérieur) ou ouverte, centrée (mid) ; h = hauteur au-dessus de la surface ; nw = échantillons en travers (bandeaux larges) ;
    c = centre du repère (par défaut le centre de P)"""
    P=[tuple(q) for q in P];n=len(P);yc,zc=c if c else (sum(q[0] for q in P)/n,sum(q[1] for q in P)/n);out=[]
    if step:                                   # sommets intermédiaires : le ruban suit la courbure de la surface
        Q=[]
        for i in range(n if closed else n-1):
            a_,b_=P[i],P[(i+1)%n];k=max(1,int(math.ceil(math.hypot(b_[0]-a_[0],b_[1]-a_[1])/step)));Q+=[(a_[0]+(b_[0]-a_[0])*j/k,a_[1]+(b_[1]-a_[1])*j/k) for j in range(k)]
        if not closed:Q.append(P[-1])
        P=Q;n=len(P)
    ar=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n))
    for sd in((1,-1) if pair else (1,)):
        fr=cframe(S,sd*yc,zc,yaw*sd,0.,obj,fwd)
        if fr is None:continue
        sg=(1. if ar*sd>0 else -1.) if closed else 1.
        rows=[]
        for i,(y,z) in enumerate(P):
            a=P[(i-1)%n] if closed else P[max(i-1,0)];b=P[(i+1)%n] if closed else P[min(i+1,n-1)]
            tu,tv=sd*(b[0]-a[0]),b[1]-a[1];l=math.hypot(tu,tv) or 1.;nu,nv=-tv/l*sg,tu/l*sg;u=sd*(y-yc);v=z-zc
            o0=-w/2 if mid else 0.;R=[]
            for j in range(nw+1):
                o=o0+w*j/nw;Aj=cproj(fr,u+nu*o,v+nv*o)
                if Aj is None:R=None;break
                R.append(Aj)
            if R is None:continue                                   # point hors surface : ignoré
            hh=lambda j:h-top_in if j==nw else h
            rows.append([R[0][0]+R[0][1]*base]+[R[j][0]+R[j][1]*hh(j) for j in range(nw+1)]+[R[nw][0]+R[nw][1]*base])
        if len(rows)<3:continue
        K=nw+3;V=[q for r_ in rows for q in r_];m_=len(rows);F=[]
        for i in range(m_ if closed else m_-1):
            j=(i+1)%m_
            for k in range(K-1):F.append((K*i+k,K*i+k+1,K*j+k+1,K*j+k))
        o=mesh_from(name,V,F,[mat],None,False);me=o.data;me.update();dv=Vector(fr[1])
        if sum(1 for pg in me.polygons if pg.normal.dot(dv)>0)<len(me.polygons)/2:
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
        if uvc:
            uvl=me.uv_layers.new()
            for li in range(len(me.loops)):uvl.data[li].uv=uvc
        out.append(o)
    return out
def ppatch(S,name,mat,P,r=0.,yaw=0.,c=None,**kw):
    """panneau conforme au contour polygonal P [(y,z)] du côté gauche (coins arrondis de rayon r) ; c = centre du repère (partagé entre pièces d'un même détail)"""
    Q=rpoly(P,r) if r>0 else list(P);ys=[q[0] for q in Q];zs=[q[1] for q in Q]
    if c is None:yc=(min(ys)+max(ys))/2;zc=(min(zs)+max(zs))/2;w=max(ys)-min(ys);h=max(zs)-min(zs)
    else:yc,zc=c;w=2*max(abs(y-yc) for y in ys);h=2*max(abs(z-zc) for z in zs)
    return cpatch(S,name,mat,yc,zc,w,h,poly=[((y-yc)/w,(z-zc)/h) for y,z in Q],yaw=yaw,**kw)
def cfill(S,name,mat,P,obj=None,pair=True,yaw=0.,c=None,h=.004,base=-.004,K=10,n=64,fwd=1,uvc=None,smooth=False):
    """remplissage conforme d'un contour convexe P [(y,z)] : K anneaux homothétiques (assez denses pour suivre la courbure, contrairement à cpatch en jeu standard),
    jupe jusqu'à la surface ; les points hors surface reprennent celui de l'anneau précédent"""
    P=[tuple(q) for q in P];m0=len(P);yc,zc=c if c else (sum(q[0] for q in P)/m0,sum(q[1] for q in P)/m0);out=[]
    Q=np.array(P+P[:1],float);sl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]);pts=[]
    for i in range(n):
        s_=sl[-1]*i/n;k=min(m0-1,int(np.searchsorted(sl,s_,side='right'))-1);f_=(s_-sl[k])/max(1e-9,sl[k+1]-sl[k]);q=Q[k]+(Q[k+1]-Q[k])*f_;pts.append((q[0],q[1]))
    gy=sum(p[0] for p in pts)/n;gz=sum(p[1] for p in pts)/n
    for sd in((1,-1) if pair else (1,)):
        fr=cframe(S,sd*yc,zc,yaw*sd,0.,obj,fwd)
        if fr is None:continue
        V=[];rings=[];prev=None
        for k in range(K):
            sc=1-k/K;ring=[]
            for i,(y,z) in enumerate(pts):
                r=cproj(fr,sd*(gy+(y-gy)*sc-yc),gz+(z-gz)*sc-zc)
                if r is None:r=prev[i] if prev else None
                if r is None:break
                ring.append(r)
            if len(ring)<n:break
            V+=[r[0]+r[1]*h for r in ring];rings.append(list(range(len(V)-n,len(V))));prev=ring
        if not rings:continue
        rc=cproj(fr,sd*(gy-yc),gz-zc)
        if rc is None:rc=prev[0]
        V.append(rc[0]+rc[1]*h);ci=len(V)-1;F=[]
        for A,B in zip(rings[:-1],rings[1:]):
            for i in range(n):F.append((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
        for i in range(n):F.append((rings[-1][i],rings[-1][(i+1)%n],ci))
        ring0=[]                                      # jupe : le contour extérieur ramené sur la surface (base)
        for i,(y,z) in enumerate(pts):
            r=cproj(fr,sd*(y-yc),z-zc)
            if r is None:r=(Vector(V[rings[0][i]]),Vector((0,0,1)))
            V.append(r[0]+r[1]*base);ring0.append(len(V)-1)
        for i in range(n):F.append((ring0[i],ring0[(i+1)%n],rings[0][(i+1)%n],rings[0][i]))
        o=mesh_from(name,V,F,[mat],None,smooth);me=o.data;me.update();dv=Vector(fr[1])
        if sum(1 for pg in me.polygons if pg.normal.dot(dv)>0)<len(me.polygons)/2:
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
        if uvc:
            uvl=me.uv_layers.new()
            for li in range(len(me.loops)):uvl.data[li].uv=uvc
        out.append(o)
    return out
def honey(S,name,mat,P,cell,wall,h,obj=None,pair=False,yaw=0.,c=None,base=-.002,fwd=1):
    """nid d'abeilles conforme : arêtes d'hexagones (sommet à sommet = cell, parois = wall, hauteur h) à l'intérieur du polygone P [(y,z)] ; prismes fermés"""
    P=[tuple(q) for q in P];n=len(P);yc,zc=c if c else (sum(q[0] for q in P)/n,sum(q[1] for q in P)/n);a=cell/2;out=[];sq=math.sqrt(3)
    def inside(y,z):
        ins=False
        for i in range(n):
            (y0,z0),(y1,z1)=P[i],P[(i+1)%n]
            if (z0>z)!=(z1>z) and y<y0+(z-z0)*(y1-y0)/(z1-z0):ins=not ins
        return ins
    ys=[q[0] for q in P];zs=[q[1] for q in P];E={}
    for ci in range(-int((max(ys)-min(ys))/(1.5*a))-3,int((max(ys)-min(ys))/(1.5*a))+4):
        for ri in range(-int((max(zs)-min(zs))/(sq*a))-3,int((max(zs)-min(zs))/(sq*a))+4):
            cy=yc+ci*1.5*a;cz=zc+ri*sq*a+(ci%2)*sq*a/2
            pts=[(cy+a*math.cos(math.radians(60*k)),cz+a*math.sin(math.radians(60*k))) for k in range(6)]
            for k in range(6):
                p0,p1=pts[k],pts[(k+1)%6]
                if inside(*p0) and inside(*p1):E[tuple(sorted(((round(p0[0],4),round(p0[1],4)),(round(p1[0],4),round(p1[1],4)))))]=(p0,p1)
    for sd in((1,-1) if pair else (1,)):
        fr=cframe(S,sd*yc,zc,yaw*sd,0.,obj,fwd)
        if fr is None:continue
        V=[];F=[]
        for p0,p1 in E.values():
            u0,v0=sd*(p0[0]-yc),p0[1]-zc;u1,v1=sd*(p1[0]-yc),p1[1]-zc;tu,tv=u1-u0,v1-v0;l=math.hypot(tu,tv);nu,nv=-tv/l*wall/2,tu/l*wall/2
            Q=[cproj(fr,*q_) for q_ in((u0-nu,v0-nv),(u0+nu,v0+nv),(u1+nu,v1+nv),(u1-nu,v1-nv))]
            if any(q_ is None for q_ in Q):continue
            b=len(V);V+=[q_[0]+q_[1]*base for q_ in Q]+[q_[0]+q_[1]*h for q_ in Q]
            F+=[(b+4,b+5,b+6,b+7),(b,b+1,b+5,b+4),(b+1,b+2,b+6,b+5),(b+2,b+3,b+7,b+6),(b+3,b,b+4,b+7),(b+3,b+2,b+1,b)]
        if not F:continue
        o=mesh_from(name,V,F,[mat],None,False);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free();out.append(o)
    return out
def chin_loft(S,name,mat,sl,end='f',db=.45,n=(5,9,4)):
    """volume de pare-chocs lofté en tranches horizontales : sl = [(z, d_nez, demi-largeur de la face plane, longueur d'arrondi, demi-largeur max, exposant)] ;
    d_nez = distance du bout de la voiture à la face de la tranche, db = distance à laquelle la tranche rentre dans la caisse"""
    L=S['L'];sg=1 if end=='f' else -1;rings=[]
    for z,dt,wf,L1,wm,pw in sl:
        H=[(db,wm)]+[(db+(dt+L1-db)*k/(n[0]),wm) for k in range(1,n[0]+1)]       # côté droit, de l'arrière vers l'avant
        for k in range(1,n[1]+1):
            th=math.pi/2*k/n[1];H.append((dt+L1*(1-math.sin(th)**(2/pw)),wf+(wm-wf)*math.cos(th)**(2/pw)))
        H+=[(dt,wf*(1-k/n[2])) for k in range(1,n[2]+1)]
        ring=[(sg*(L/2-d),y,z) for d,y in H]+[(sg*(L/2-d),-y,z) for d,y in H[-2:0:-1]]+[(sg*(L/2-db),-wm,z)]
        rings.append(ring)
    o=loft_rings(name,rings,mat,True,True)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free();return o
def sill_loft(S,name,mat,mat2,prof,zref=.45,tp=.26,e0=.30,n=22,zt=None,ztop=.452,ek=None):
    """bas de caisse en relief : profil fermé prof [(u,z,k)] (u = saillie vers l'extérieur par rapport au flanc à zref ; k = matière de l'arête qui part du point : 0 mat, 1 mat2)
    balayé entre les deux passages de roue (arche = demi-ellipse de S['arches'], donc bout en arc) ; la saillie retombe à e0 sur la longueur tp en bout ;
    zt(x) = hauteur voulue du haut du profil (nominal ztop) le long de x : le profil est compressé entre le bord bas (fixe) et ce haut. Les deux côtés."""
    A=sorted(S['arches']);xr,R,zat=A[0];xf=A[-1][0];bf=pchip(S['botx']);zbr=float(bf(xr));zbf=float(bf(xf));zlo=min(p[1] for p in prof)
    def xe(z,end):
        zb=zbr if end<0 else zbf;k=math.sqrt(max(0.,1-((z-zb)/(zat-zb))**2)) if z>zb else 1.
        R_=R*(ek[0]+(1-ek[0])*float(sstep((z-zlo)/(ek[1]-zlo)))) if ek else R      # ek : (fraction du rayon d'arche en bas, z où le rayon plein est atteint)
        return xr+R_*k if end<0 else xf-R_*k
    xlo=xr+R+.05;xhi=xf-R-.05;M_=len(prof);V0=[];FM=[]
    for i in range(n+1):
        t=.5-.5*math.cos(math.pi*i/n)
        for u,z,k in prof:
            a=xe(z,-1);b=xe(z,1);x=a+(b-a)*t;ee=e0+(1-e0)*float(sstep(min(t,1-t)*(b-a)/tp))
            yr=rside(S,min(max(x,xlo),xhi),zref,1)
            V0.append((x,yr+(u*ee if u>0 else u),zlo+(z-zlo)*((zt(x)-zlo)/(ztop-zlo) if zt else 1.)))
    F0=[]
    for i in range(n):
        for j in range(M_):F0.append((i*M_+j,(i+1)*M_+j,(i+1)*M_+(j+1)%M_,i*M_+(j+1)%M_));FM.append(prof[j][2])
    F0.append(tuple(range(M_-1,-1,-1)));FM.append(0);F0.append(tuple(n*M_+j for j in range(M_)));FM.append(0)
    out=[]
    for sd in(1,-1):
        V=[(x,sd*y,z) for x,y,z in V0];F=F0 if sd>0 else [tuple(reversed(f)) for f in F0]
        o=mesh_from(name,V,F,[mat,mat2],FM,True);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free();o.data.update();out.append(o)
    return out
def cowl_x3(body):
    """pare-brise du plan coté (X5) : face et dessus ne sont cohérents que si les angles de la base du vitrage sont plus bas et plus enveloppants que dans la coque
    (base de la face à z 1,236 constante, arc de base du dessus reculé de 24 cm aux angles) : coins de pare-brise abaissés jusqu'à 5,6 cm, nul dans l'axe, sur le capot et sur les ailes"""
    for v in body.data.vertices:
        x,y,z=v.co;ay=abs(y)
        if z<1.15:continue
        w=float(sstep((x-.25)/.2))*(.55+.45*float(sstep((x-.6)/.22)))*(1-float(sstep((x-1.06)/.1)));f=1-float(sstep((ay-.70)/.07))
        if w>0 and f>0:v.co.z=z-.056*(ay/.733)**2.2*w*f
    body.data.update()
def hood_x3(d,u):
    """capot : plateau central bombé entre deux nervures qui partent des coins de calandre vers la base du pare-brise, retombée vers les ailes"""
    A=_rmp(d,.12,.40)*(1-.45*_rmp(d,1.1,1.55));f=.030*(1-_rmp(u,.42,.60))+.006*(1-_rmp(u,.0,.42))
    return VOL*A*f
def dens(T,step=.02,closed=False):
    """polyligne T [(y,z)] rééchantillonnée : sommets conservés, segments coupés au pas step au plus"""
    T=[tuple(q) for q in T];n=len(T);out=[]
    for i in range(n if closed else n-1):
        a_,b_=T[i],T[(i+1)%n];k=max(1,int(math.ceil(math.hypot(b_[0]-a_[0],b_[1]-a_[1])/step)));out+=[(a_[0]+(b_[0]-a_[0])*j/k,a_[1]+(b_[1]-a_[1])*j/k) for j in range(k)]
    if not closed:out.append(T[-1])
    return out
def cfillg(S,name,mat,P,obj=None,pair=True,yaw=0.,c=None,h=.004,base=-.004,cell=.012,fwd=1,uvc=None,smooth=False,pit=0.,org=None):
    """remplissage conforme d'un contour simple quelconque P [(y,z)] (concave admis) : triangulation de Delaunay contrainte (points intérieurs en grille de pas cell),
    jupe jusqu'à la surface ; les triangles dont un sommet manque la surface sont omis"""
    from mathutils import geometry as mgeo
    P=[tuple(q) for q in P];m0=len(P);yc,zc=c if c else (sum(q[0] for q in P)/m0,sum(q[1] for q in P)/m0);out=[]
    B=dens(P,cell*.9,True);nb=len(B);Bn=np.array(B,float);Pn=np.array(P,float)
    y0,y1=Bn[:,0].min(),Bn[:,0].max();z0,z1=Bn[:,1].min(),Bn[:,1].max();G=[]
    for j in range(int((z1-z0)/(cell*.866))+1):
        for i in range(int((y1-y0)/cell)+1):G.append((y0+(j%2)*cell/2+i*cell,z0+j*cell*.866))
    G=np.array(G,float).reshape(-1,2);ins=np.zeros(len(G),bool)
    for i in range(m0):
        (ya,za),(yb,zb)=Pn[i],Pn[(i+1)%m0]
        if za==zb:continue
        ins^=((za>G[:,1])!=(zb>G[:,1]))&(G[:,0]<ya+(G[:,1]-za)*(yb-ya)/(zb-za))
    G=G[ins]
    if len(G):G=G[np.min(np.linalg.norm(G[:,None,:]-Bn[None,:,:],axis=2),axis=1)>=cell*.55]
    V2,_,F2,ov,_,_=mgeo.delaunay_2d_cdt([Vector((q[0],q[1])) for q in B]+[Vector((q[0],q[1])) for q in G],[],[list(range(nb))],1,1e-7)
    inm={}
    for k,lst in enumerate(ov):
        for j in lst:inm[j]=k
    loop=[inm[i] for i in range(nb)]
    for sd in((1,-1) if pair else (1,)):
        fr=cframe(S,sd*yc,zc,yaw*sd,pit,obj,fwd,org)
        if fr is None:continue
        R=[cproj(fr,sd*(v_[0]-yc),v_[1]-zc) for v_ in V2];V=[];idx={};
        for k,r in enumerate(R):
            if r is not None:idx[k]=len(V);V.append(r[0]+r[1]*h)
        F=[tuple(idx[k] for k in f) for f in F2 if all(k in idx for k in f)]
        bot={}
        for k in set(loop):
            if k in idx:bot[k]=len(V);V.append(R[k][0]+R[k][1]*base)
        for i in range(nb):
            a_,b_=loop[i],loop[(i+1)%nb]
            if a_ in bot and b_ in bot and a_!=b_:F.append((bot[a_],bot[b_],idx[b_],idx[a_]))
        if not F:continue
        o=mesh_from(name,V,F,[mat],None,smooth);me=o.data;me.update();dv=Vector(fr[1])
        if sum(1 for pg in me.polygons if pg.normal.dot(dv)>0)<len(me.polygons)/2:
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
        if uvc:
            uvl=me.uv_layers.new()
            for li in range(len(me.loops)):uvl.data[li].uv=uvc
        out.append(o)
    return out
def fitc(S,T,yaw=0.,c=None,obj=None,fwd=1,it=8,pit=0.,org=None,step=None,closed=False,h=0.):
    """contour local (côté gauche) d'un détail conforme (cband / cfill / ppatch) dont la projection sur la surface (cproj) tombe, vue de face (fwd=1) ou de dos (fwd=-1),
    sur le contour T [(y,z)] relevé sur le plan coté (le bord visible de la pièce est à la hauteur h au-dessus de la surface : elle est déprojetée avec ce décollement) : Newton par différences finies (le lacet oblique et la courbure déforment la projection) ; c = centre du repère,
    à redonner tel quel au détail"""
    if step:T=dens(T,step,closed)
    n=len(T);yc,zc=c if c else (sum(q[0] for q in T)/n,sum(q[1] for q in T)/n);fr=cframe(S,yc,zc,yaw,pit,obj,fwd,org)
    if fr is None:return list(T)
    Q=[[y-yc,z-zc] for y,z in T]
    def H(u,v):
        r=cproj(fr,u,v,False)
        if r is None:return None
        q_=r[0]+r[1]*h;return (q_.y,q_.z)
    for _ in range(it):
        for k,(u,v) in enumerate(Q):
            h0=H(u,v)
            if h0 is None:continue
            ey,ez=T[k][0]-h0[0],T[k][1]-h0[1]
            if math.hypot(ey,ez)<3e-4:continue
            d=.004;hu=H(u+d,v);hv=H(u,v+d)
            if hu is None or hv is None:continue
            a=(hu[0]-h0[0])/d;b=(hv[0]-h0[0])/d;c_=(hu[1]-h0[1])/d;e=(hv[1]-h0[1])/d;det=a*e-b*c_
            if abs(det)<.05:continue
            du=(e*ey-b*ez)/det;dv=(-c_*ey+a*ez)/det;f=min(1.,.05/max(1e-9,math.hypot(du,dv)));Q[k][0]+=du*f;Q[k][1]+=dv*f
    if os.environ.get('FITDBG'):
        res=[(math.hypot(T[k][0]-h[0],T[k][1]-h[1]),k) for k,(u,v) in enumerate(Q) for h in [H(u,v)] if h is not None];miss=sum(1 for u,v in Q if H(u,v) is None)
        print('fitc n=%d miss=%d max=%.4f at %s'%(n,miss,max(res)[0] if res else -1,T[max(res)[1]] if res else None),flush=True)
    return [(yc+u,zc+v) for u,v in Q]
def seam(S,name,mat,T,w=.004,h=.003,c=None,obj=None,yaw=0.,fwd=1,closed=False,pair=False,step=.02):
    """liseré / joint de panneau le long d'une polyligne T [(y,z)] relevée sur le plan (vue de face ou de dos, côté gauche si pair) : déprojeté (fitc) puis ruban conforme centré"""
    n=len(T);cc=c if c else (sum(q[0] for q in T)/n,sum(q[1] for q in T)/n);Q=fitc(S,T,yaw=yaw,c=cc,obj=obj,fwd=fwd,step=step,closed=closed,h=h+.0)
    return cband(S,name,mat,Q,w,h,obj=obj,pair=pair,yaw=yaw,c=cc,closed=closed,mid=True,fwd=fwd,step=0)
def plan_loft(name,mat,ys,xr,xf,zf,N=9):
    """solide au contour en plan donné par x arrière xr(y) et x avant xf(y), profil vertical zf(x,y) -> (z haut, z bas) : sections fermées aux stations ys, bouchons aux extrémités"""
    rings=[]
    for y in ys:
        a,b=xr(y),xf(y);xs=[a+(b-a)*k/(N-1) for k in range(N)];t=[zf(x,y) for x in xs]
        rings.append([(x,y,z[0]) for x,z in zip(xs,t)]+[(x,y,z[1]) for x,z in zip(xs[::-1],t[::-1])])
    return loft_rings(name,rings,mat,True,False)
def rc_merge(objs,name='rcmerge'):
    """objet auxiliaire (non rendu) réunissant la géométrie de plusieurs objets : les lancers de rayons touchent la première surface visible (pare-chocs devant la caisse)"""
    bm=bmesh.new()
    for o in objs:bm.from_mesh(o.data)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);ob.hide_render=True;return ob
def rc_free(ob):
    me=ob.data;bpy.data.objects.remove(ob);bpy.data.meshes.remove(me)
def x3_x(S,m):
    """X5 M : double haricot à doubles barreaux, optiques effilées à feux de jour en L, grandes entrées verticales du bouclier M,
    ouïes d'aile, feux arrière en L, diffuseur et quatre sorties, barres de toit noires"""
    seam_side=cseam_side;seam_top=cseam_top                                  # joints de panneau conformes (largeur constante sur les surfaces obliques)
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    for p_ in S['body'].data.polygons:                                        # bande noire de la caisse au bas du hayon : le bouclier la recouvre, au-dessus elle reste couleur caisse
        c_=p_.center
        if p_.material_index==2 and c_.x<-L/2+.45 and .60<c_.z<.95 and abs(c_.y)<.95:p_.material_index=0
    PA=m['PA'];GL=m['GL'];TR=m['TR'];CH=m['CH'];DK=m['DK']
    KF=M('kframe',(.010,.010,.012),.3,.22,coat=1.);KB=M('kbar',(.018,.018,.020),.2,.3);GM=M('mesh3',(.060,.060,.066),.5,.38);RG=M('rimg',(.30,.30,.32),.5,.4);LI=M('lampin',(.16,.17,.20),.6,.22,coat=1.);DR=M('drlx3',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6)
    def zr(P,y):
        zs=[]
        for i in range(len(P)):
            (y0,z0),(y1,z1)=P[i],P[(i+1)%len(P)]
            if (y0-y)*(y1-y)<=0 and y0!=y1:zs.append(z0+(z1-z0)*(y-y0)/(y1-y0))
        return min(zs),max(zs)
    # ---- face avant : contours relevés sur le plan coté (vue de face, côté gauche) puis déprojetés sur la surface (fitc) : les pièces se recouvrent sur le plan
    sym=lambda H_:H_+[(-y,z) for y,z in H_[-2:0:-1]]
    FHD=[(.942,.931),(.946,.922),(.945,.912),(.942,.901),(.936,.888),(.928,.876),(.918,.866),(.908,.859),(.897,.855),(.874,.850),(.835,.845),(.594,.827),(.564,.827),(.555,.829),(.546,.834),(.538,.843),(.529,.854),(.496,.906),(.716,.956),(.812,.975),(.837,.980),(.854,.981),(.875,.979),(.887,.975),(.897,.970),(.916,.956)]
    FKO=[(.010,.691),(.014,.690),(.016,.688),(.025,.666),(.038,.649),(.048,.643),(.064,.638),(.088,.637),(.127,.637),(.244,.640),(.316,.644),(.329,.646),(.338,.650),(.350,.656),(.362,.666),(.400,.702),(.424,.729),(.434,.743),(.439,.752),(.446,.773),(.450,.817),(.452,.873),(.451,.888),(.448,.898),(.443,.905),(.434,.913),(.398,.937),(.382,.944),(.363,.948),(.284,.949),(.122,.945),(.077,.940),(.059,.936),(.046,.931),(.031,.921),(.022,.910),(.015,.899),(.011,.897)]
    FKI=[(.038,.885),(.045,.897),(.058,.907),(.071,.912),(.099,.916),(.166,.920),(.306,.922),(.356,.921),(.375,.918),(.389,.911),(.415,.894),(.421,.888),(.425,.881),(.423,.809),(.420,.784),(.417,.769),(.413,.760),(.406,.749),(.374,.714),(.338,.680),(.329,.675),(.322,.672),(.291,.669),(.166,.664),(.093,.663),(.065,.665),(.055,.671),(.050,.677),(.046,.685),(.037,.713),(.031,.748),(.029,.784),(.029,.839),(.032,.864)]
    FBY=(.072,.1227,.1734,.2241,.2748,.3255,.3762)
    F69=sym([(0,.2965),(.326,.297),(.336,.298),(.343,.302),(.371,.340),(.376,.343),(.381,.345),(.403,.347),(.600,.348),(.611,.351),(.630,.359),(.661,.378),(.677,.390),(.685,.397),(.691,.406),(.695,.414),(.697,.425),(.698,.603),(.696,.607),(.693,.610),(.689,.610),(.685,.609),(.575,.514),(0,.514)])
    F68=[(.673,.599),(.672,.451),(.671,.430),(.669,.421),(.665,.415),(.659,.410),(.613,.379),(.600,.375),(.579,.374),(-.579,.374),(-.600,.375),(-.607,.377),(-.616,.381),(-.655,.407),(-.666,.416),(-.670,.424),(-.672,.437),(-.673,.460),(-.673,.599),(-.575,.514),(.575,.514)]
    F79=sym([(0,.514),(.084,.514),(.112,.513),(.119,.511),(.124,.507),(.133,.496),(.143,.478),(.150,.462),(.153,.450),(.152,.437),(.148,.424),(.141,.409),(.132,.394),(.126,.386),(.117,.378),(.107,.375),(.101,.374),(0,.374)])
    F85=[(.905,.427),(.889,.427),(.879,.428),(.869,.431),(.861,.435),(.854,.441),(.850,.448),(.847,.459),(.845,.470),(.845,.647),(.846,.701),(.849,.710),(.855,.718),(.865,.723),(.883,.730),(.888,.719),(.894,.698),(.899,.671),(.902,.639),(.905,.588),(.906,.517),(.906,.451)]
    # pare-chocs (volume + lèvre) ; la surface visible de la face est la réunion caisse + pare-chocs
    chin=chin_loft(S,'bumper',PA,[(.245,.200,.30,.44,.80,1.6),(.300,.075,.32,.46,.84,1.6),(.345,.030,.38,.46,.88,1.6),(.385,.014,.44,.42,.93,1.5),(.43,.010,.48,.40,.955,1.5),(.55,.010,.48,.40,.955,1.5),(.62,.020,.48,.40,.955,1.5),(.665,.050,.48,.40,.955,1.5),(.69,.070,.48,.40,.955,1.5)])
    chin_loft(S,'bumper',TR,[(.245,.215,.28,.44,.78,1.6),(.322,.010,.36,.44,.84,1.6),(.376,-.008,.42,.42,.90,1.5)],db=.30)
    fsurf=rc_merge([S['body'],chin],'frontsurf')
    # entrée basse : cadre noir brillant (contour 69), ouverture sombre à nid d'abeilles (contour 68 + bord haut), barres, lame diagonale, plaque hexagonale centrale
    c69=(0.,.45);Q69=fitc(S,F69,c=c69,obj=fsurf,h=.009,step=.02,closed=True)
    cfill(S,'cinf',KF,Q69,obj=fsurf,pair=False,c=c69,h=.004,K=12,n=120)
    cband(S,'cinf',KF,Q69,.014,.009,obj=fsurf,pair=False,c=c69)
    Q68=fitc(S,F68,c=c69,obj=fsurf,h=.006,step=.02,closed=True)
    ppatch(S,'cing',GB,Q68,c=c69,obj=fsurf,pair=False,proud=.006,depth=.01,nr=120)
    honey(S,'cinh',GM,fitc(S,inset_poly(F68,.012),c=c69,obj=fsurf,h=.010,step=.02,closed=True),.046,.0045,.010,obj=fsurf,pair=False,c=c69)
    for zz,y0,y1 in((.474,.145,.528),(.425,.148,.471)):
        cband(S,'cinr',KF,fitc(S,[(y0,zz),(y1,zz)],c=(.33,zz),obj=fsurf,h=.009,step=.02),.008,.011,obj=fsurf,closed=False,mid=True,step=.03,c=(.33,zz))
    cband(S,'cind',KF,fitc(S,[(.575,.514),(.412,.374)],c=(.49,.44),obj=fsurf,h=.009,step=.02),.010,.011,obj=fsurf,closed=False,mid=True,step=.03,c=(.49,.44))
    c79=(0.,.444);Q79=fitc(S,F79,c=c79,obj=fsurf,h=.014,step=.02,closed=True)
    ppatch(S,'cinp',GB,Q79,c=c79,obj=fsurf,pair=False,proud=.012,depth=.01,nr=72)
    cband(S,'cinp',RG,Q79,.007,.014,obj=fsurf,pair=False,c=c79)
    # fente verticale du coin de pare-chocs (prise d'air latérale)
    cS=(.875,.58);QS=fitc(S,F85,yaw=45,c=cS,obj=fsurf,h=.009,step=.02,closed=True)
    ppatch(S,'slot',GB,QS,yaw=45,c=cS,obj=fsurf,proud=.006,depth=.012,nr=72)
    cband(S,'slotf',KF,QS,.008,.009,yaw=45,c=cS,obj=fsurf)
    # double haricot : cadre noir brillant, fond sombre, doubles barreaux verticaux (positions du plan)
    cK=(.23,.80);KO=fitc(S,FKO,c=cK,h=.022,step=.02,closed=True);KI=fitc(S,FKI,c=cK,h=.004,step=.02,closed=True)
    cband(S,'kidf',KF,KO,.024,.022,c=cK)
    ppatch(S,'kidg',GB,KI,c=cK,proud=.004,depth=.01,nr=120)
    for y in FBY:
        for dy in(-.0055,.0055):
            zb,zt=zr(FKI,y+dy);cpatch(S,'bar',KB,y+dy,(zb+zt)/2,.007,zt-zb-.016,1,0,.022,.01,pw=8)
    # phares effilés au contour du plan (côté gauche, vue de face) : cadre noir, fond sombre, deux modules, signature de jour (bandeau haut épais + crochet fin)
    cH=(.72,.90);yH=35;HQ=fitc(S,FHD,yaw=yH,c=cH,h=.010,step=.02,closed=True)
    cband(S,'hlf',TR,HQ,.012,.010,yaw=yH,c=cH)
    ppatch(S,'hll',LI,fitc(S,inset_poly(FHD,.012),yaw=yH,c=cH,h=.004,step=.02,closed=True),yaw=yH,c=cH,proud=.004,depth=.02,nr=72)
    for yy,zz in((.676,.888),(.814,.908)):
        cc=[(yy+.026*math.cos(t*math.pi/6),zz+.026*math.sin(t*math.pi/6)) for t in range(12)]
        ppatch(S,'hlm',m['LH'],fitc(S,cc,yaw=yH,c=cH,h=.008,step=.012,closed=True),yaw=yH,c=cH,proud=.008,depth=.02,nr=24)
    TOP=[(.55,.917),(.716,.956),(.812,.975),(.837,.980),(.854,.981),(.875,.979),(.887,.975),(.897,.970),(.916,.956)]
    cband(S,'drl',DR,fitc(S,[(y,z-.020) for y,z in TOP],yaw=yH,c=cH,h=.008,step=.02),.026,.010,yaw=yH,c=cH,closed=False,mid=True,step=.03)
    cband(S,'drl',DR,fitc(S,[(.925,.925),(.931,.905),(.921,.885),(.905,.868),(.880,.862),(.840,.857)],yaw=yH,c=cH,h=.006,step=.02),.008,.008,yaw=yH,c=cH,closed=False,mid=True,step=.03)
    rc_free(fsurf)
    cpatch(S,'grille',GB,0,.98,.20,.06,1,0,.02,.03,pw=6,xat=X_(1.32))
    # --- pare-chocs arrière : volume lofté (épaule arrondie sur le hayon, coins enveloppants), bandeau noir de diffuseur au contour du plan, entourages des sorties, quatre sorties rondes
    bump=chin_loft(S,'bumpr',PA,[(.345,0.128,.38,.38,.80,1.6),(.385,0.062,.40,.38,.86,1.6),(.45,0.027,.46,.36,.895,1.6),(.545,0.019,.46,.36,.915,1.6),(.566,0.021,.46,.36,.915,1.6),(.60,0.044,.46,.36,.915,1.6),(.625,0.072,.45,.37,.915,1.6),(.65,0.124,.44,.38,.915,1.6),(.69,0.112,.42,.40,.915,1.6),(.715,0.106,.36,.48,.915,1.6),(.735,0.104,.33,.52,.915,1.6)],end='r',db=.75)
    DF=M('diffx3',(.008,.008,.010),.10,.45);TP=M('tipx3',(.030,.030,.034),.9,.22);LB=M('lampbody',(.030,.004,.006),.3,.10,coat=1.);RL=M('rlens',(.20,.21,.24),.4,.42);PD=M('podx3',(.020,.020,.024),.55,.18,coat=1.)
    # contours relevés sur le plan coté (vue de dos, côté gauche y>0, repère du modèle) : bandeau de diffuseur, entourage de sortie, feu, barres du feu, lignes d'ouvrants
    R44=[(-.262,.489),(-.271,.492),(-.296,.510),(-.305,.514),(-.492,.514),(-.510,.512),(-.522,.507),(-.532,.498),(-.596,.382),(-.604,.371),(-.611,.365),(-.618,.362),(-.630,.361),(-.773,.362),(-.795,.366),(-.816,.376),(-.830,.387),(-.834,.399),(-.831,.423),(-.816,.467),(-.802,.500),(-.788,.527),(-.779,.540),(-.769,.550),(-.746,.562),(-.708,.569),(-.647,.571),(.361,.572),(.666,.571),(.712,.568),(.739,.564),(.757,.558),(.771,.548),(.781,.537),(.795,.514),(.813,.474),(.830,.424),(.834,.399),(.830,.388),(.818,.377),(.800,.368),(.782,.363),(.760,.361),(.653,.361),(.615,.363),(.606,.368),(.598,.379),(.529,.500),(.519,.509),(.501,.514),(.304,.514),(.296,.510),(.271,.492),(.264,.489)]
    R60=[(.594,.450),(.596,.437),(.606,.416),(.625,.389),(.636,.380),(.648,.379),(.754,.379),(.772,.382),(.777,.385),(.779,.390),(.778,.405),(.769,.434),(.759,.452),(.750,.458),(.732,.460),(.615,.459),(.600,.456),(.596,.453)]
    R56=[(.860,1.006),(.821,1.002),(.768,.999),(.726,.998),(.700,.999),(.673,1.006),(.609,1.033),(.586,1.040),(.563,1.045),(.527,1.048),(.387,1.047),(.370,1.050),(.352,1.057),(.337,1.067),(.329,1.077),(.327,1.086),(.330,1.094),(.341,1.110),(.356,1.127),(.371,1.140),(.395,1.154),(.421,1.163),(.511,1.176),(.687,1.194),(.753,1.197),(.794,1.195),(.821,1.188),(.843,1.176),(.860,1.158),(.871,1.136),(.877,1.114),(.881,1.085),(.886,1.024),(.884,1.017),(.880,1.012)]
    R4=[(.823,1.167),(.822,1.144),(.820,1.128),(.815,1.122),(.805,1.120),(.376,1.105)];R5=[(.862,1.025),(.852,1.054),(.845,1.067),(.836,1.075),(.823,1.078),(.720,1.079),(.374,1.071)]
    R0=[(.886,.686),(.854,.737),(.832,.765),(.811,.781),(.800,.786),(.785,.789),(.750,.791),(0,.791),(-.750,.791),(-.786,.789),(-.808,.783),(-.830,.767),(-.856,.733),(-.886,.686)]
    R61=[(.561,.447),(.556,.458),(.555,.467),(.558,.472),(.567,.475),(.812,.475)]
    RN=R61+[(.830,.424),(.834,.399),(.830,.388),(.818,.377),(.800,.368),(.782,.363),(.760,.361),(.653,.361),(.615,.363),(.606,.368),(.598,.379)]
    c44=(0.,.47);Q44=fitc(S,R44,c=c44,obj=bump,fwd=-1,step=.02,closed=True,h=.005)
    cfillg(S,'dif',DF,Q44,obj=bump,pair=False,fwd=-1,h=.005,c=c44)
    c60=(.687,.42);QN=fitc(S,RN,c=c60,obj=bump,fwd=-1,step=.02,closed=True,h=.009)
    cfillg(S,'nch',PD,QN,obj=bump,fwd=-1,h=.009,c=c60)
    Q60=fitc(S,R60,c=c60,obj=bump,fwd=-1,step=.02,closed=True,h=.014)
    cfill(S,'exs',DF,Q60,obj=bump,fwd=-1,h=.013,K=8,n=72,c=c60)
    cband(S,'exb',TP,Q60,.006,.014,obj=bump,fwd=-1,c=c60)
    for sd in(1,-1):                                                                                                                         # quatre sorties : godets courts, axe incliné de 40° vers l'extérieur, paires dans chaque entourage
        for yy,xo in((.6335,-2.367),(.7395,-2.278)):lathe('exh',[(0,0),(.0405,0),(.0405,-.0585),(.033,-.0585),(.033,-.0265),(0,-.0265)],TP,(xo+.075*math.cos(math.radians(40)),sd*(yy-.075*math.sin(math.radians(40))),.4195),'x',24,yaw=-sd*40)
    # feux arrière : boîtier fumé au contour du plan, barres rouges le long des deux traits du plan, lentille grise de recul
    cT=(.62,1.10);yT=38;RD=dict(yaw=yT,c=cT,fwd=-1)
    cfill(S,'tlh',LB,fitc(S,R56,yaw=yT,c=cT,fwd=-1,h=.006,step=.02,closed=True),h=.006,K=12,n=72,smooth=True,**RD)
    cfill(S,'tlr',RL,fitc(S,[(.45,1.128),(.58,1.130),(.58,1.166),(.45,1.162)],yaw=yT,c=cT,fwd=-1,h=.009,step=.02,closed=True),h=.009,K=6,n=32,**RD)
    cband(S,'tl',m['LT'],fitc(S,R4,yaw=yT,c=cT,fwd=-1,h=.009,step=.02),.012,.011,closed=False,mid=True,step=.03,uvc=(.359,.859),**RD)
    cband(S,'tl',m['LT'],fitc(S,R5,yaw=yT,c=cT,fwd=-1,h=.009,step=.02),.012,.011,closed=False,mid=True,step=.03,uvc=(.359,.859),**RD)
    # réflecteur rouge du coin de pare-chocs (moitié haute sur la caisse, moitié basse sur le bouclier)
    RC=(.888,.74);RU=[(-0.209,0.033),(-0.175,0.025),(-0.129,-0.050),(-0.168,-0.050),(-0.179,-0.029),(-0.204,0.019)]
    cfill(S,'rfl',m['LT'],[(RC[0]+u,RC[1]+v) for u,v in RU],yaw=55,c=RC,fwd=-1,h=.012,K=8,n=32,uvc=(.359,.859))
    RC2=(.88,.63);RU2=[(-0.073,0.080),(-0.037,0.081),(-0.015,0.054),(0.033,-0.058),(0.012,-0.054),(-0.032,0.015)]
    cfill(S,'rfl',m['LT'],[(RC2[0]+u,RC2[1]+v) for u,v in RU2],obj=bump,yaw=55,c=RC2,fwd=-1,h=.012,K=8,n=32,uvc=(.359,.859))
    # plaque dans son cadre, lignes d'ouvrants du hayon (plan : z .87) et du bouclier (plan : bord haut du bouclier)
    plate_rear(S,m,1.012,w=.52,h=.11)
    cband(S,'plrim',PA,[(-.30,.915),(.30,.915),(.30,1.109),(-.30,1.109)],.012,.010,pair=False,fwd=-1,step=.03)
    rsurf=rc_merge([S['body'],bump],'rearsurf');cs=dict(obj=rsurf,fwd=-1)
    seam(S,'shut',TR,R0,c=(0.,.76),**cs)                                                                                                       # bord haut du bouclier
    seam(S,'shut',TR,[(.685,.870),(-.685,.870)],c=(0.,.87),**cs)                                                                               # bas du hayon
    seam(S,'shut',TR,[(.874,.614),(-.874,.614)],c=(0.,.614),**cs)                                                                              # ligne du bouclier
    seam(S,'shut',TR,[(.600,.376),(-.600,.376)],c=(0.,.376),**cs)                                                                              # bas du bandeau noir
    seam(S,'shut',TR,[(.327,1.085),(-.327,1.085)],c=(0.,1.085),**cs)                                                                           # trait entre les feux
    R41=[(.610,.614),(.643,.685),(.661,.727),(.671,.757),(.680,.790),(.683,.815),(.685,.856),(.684,1.054),(.681,1.149),(.677,1.202),(.670,1.262),(.662,1.311),(.645,1.387),(.626,1.459),(.612,1.503),(.595,1.540),(.587,1.551),(.576,1.562),(.563,1.572),(.548,1.580),(.512,1.592),(.474,1.598),(.418,1.602),(-.000,1.604)]
    seam(S,'shut',TR,R41,c=(.4,1.1),pair=True,**cs)                                                                                            # contour du hayon (moitié, symétrisée)
    R36=[(-.000,1.246),(.555,1.247),(.597,1.250),(.634,1.255),(.659,1.262),(.676,1.270),(.688,1.279),(.695,1.286),(.700,1.294),(.703,1.304),(.705,1.318),(.704,1.332),(.697,1.371),(.669,1.472),(.641,1.553),(.633,1.570),(.624,1.581),(.613,1.590),(.601,1.598),(.573,1.608),(.538,1.614),(.481,1.618),(.390,1.621),(-.000,1.624)]
    seam(S,'shut',TR,R36,c=(.4,1.4),pair=True,**cs)                                                                                            # cadre de lunette (moitié, symétrisée)
    seam(S,'shut',TR,[(.343,.870),(.386,.908),(.410,.927),(.438,.943),(.459,.949),(.489,.952),(.566,.955),(.828,.957)],c=(.6,.92),pair=True,**cs)  # pli sous le feu
    rc_free(rsurf)
    roof_rail(S,m,X_(4.40),X_(2.55),.585,m['TR'],lift=.009)
    # --- vitrages au contour exact (relevé photo de profil, caméra cam1) : custode, vitre arrière de porte, montant B noir, vitre avant
    GL=m['GL'];TR=m['TR']
    # pare-brise et lunette arrière au contour du plan (vue de face / de dos), déprojetés sur la caisse selon la normale du vitrage (repère incliné)
    Pw=S['body'].ray_cast(Vector((X_(1.726),0,6.)),Vector((0,0,-1)))[1];ow=(Pw.x,0.,Pw.z);cw=(0.,Pw.z);W63=[(0, 1.236), (-0.704, 1.236), (-0.73, 1.238), (-0.742, 1.243), (-0.746, 1.248), (-0.747, 1.255), (-0.746, 1.275), (-0.737, 1.309), (-0.721, 1.361), (-0.694, 1.437), (-0.667, 1.504), (-0.65, 1.536), (-0.634, 1.558), (-0.621, 1.569), (-0.603, 1.58), (-0.582, 1.588), (-0.561, 1.593), (-0.517, 1.598), (-0.382, 1.604), (-0.266, 1.608), (-0.153, 1.608), (-0.146, 1.605), (-0.141, 1.599), (-0.137, 1.563), (-0.134, 1.556), (-0.129, 1.552), (-0.122, 1.55), (-0.065, 1.55), (-0.06, 1.548), (-0.052, 1.541), (-0.047, 1.52), (-0.043, 1.515), (-0.036, 1.512), (0.036, 1.512), (0.043, 1.515), (0.047, 1.52), (0.052, 1.54), (0.056, 1.546), (0.06, 1.549), (0.065, 1.55), (0.122, 1.55), (0.129, 1.552), (0.134, 1.556), (0.137, 1.563), (0.141, 1.599), (0.146, 1.605), (0.153, 1.608), (0.312, 1.607), (0.45, 1.601), (0.539, 1.596), (0.582, 1.588), (0.609, 1.577), (0.627, 1.565), (0.643, 1.547), (0.657, 1.524), (0.68, 1.472), (0.718, 1.368), (0.74, 1.299), (0.746, 1.277), (0.748, 1.262), (0.746, 1.25), (0.741, 1.242), (0.731, 1.238), (0.713, 1.236)]
    cg=.015 if XQX else .03                                                                                                                  # pas du maillage du verre (suit la courbure de la caisse)
    Qw=fitc(S,W63,c=cw,pit=57,org=ow,h=.007,step=.02,closed=True)
    cfillg(S,'glassw',GL,Qw,pair=False,pit=57,org=ow,c=cw,h=.007,cell=cg,smooth=True)                                                         # pare-brise
    cfillg(S,'sens',GB,fitc(S,[(.153,1.608),(.146,1.605),(.141,1.599),(.137,1.563),(.134,1.556),(.129,1.552),(.122,1.550),(.065,1.550),(.060,1.549),(.056,1.546),(.052,1.540),(.047,1.520),(.043,1.515),(.036,1.512),(-.036,1.512),(-.043,1.515),(-.047,1.520),(-.052,1.540),(-.056,1.546),(-.060,1.549),(-.065,1.550),(-.122,1.550),(-.129,1.552),(-.134,1.556),(-.137,1.563),(-.141,1.599),(-.146,1.605),(-.153,1.608)],c=cw,pit=57,org=ow,h=.010,step=.01,closed=True),pair=False,pit=57,org=ow,c=cw,h=.010,cell=.012)       # boîtier du capteur / rétroviseur intérieur
    Pr=S['body'].ray_cast(Vector((X_(4.634),0,6.)),Vector((0,0,-1)))[1];orr=(Pr.x,0.,Pr.z);cr=(0.,Pr.z);R35=[(-0.0, 1.576), (0.255, 1.575), (0.378, 1.572), (0.425, 1.568), (0.453, 1.564), (0.479, 1.558), (0.503, 1.549), (0.531, 1.533), (0.553, 1.513), (0.572, 1.49), (0.582, 1.468), (0.588, 1.44), (0.592, 1.388), (0.59, 1.344), (0.583, 1.317), (0.572, 1.302), (0.563, 1.294), (0.554, 1.289), (0.532, 1.283), (0.497, 1.28), (0.091, 1.279), (0.082, 1.282), (0.064, 1.301), (0.053, 1.306), (-0.064, 1.301), (-0.082, 1.282), (-0.091, 1.279), (-0.497, 1.28), (-0.532, 1.283), (-0.554, 1.289), (-0.563, 1.294), (-0.572, 1.302), (-0.583, 1.317), (-0.59, 1.344), (-0.592, 1.388), (-0.588, 1.44), (-0.582, 1.468), (-0.572, 1.49), (-0.553, 1.513), (-0.531, 1.533), (-0.503, 1.549), (-0.479, 1.558), (-0.453, 1.564), (-0.425, 1.568), (-0.378, 1.572), (-0.255, 1.575)]
    cfillg(S,'glassr',GL,fitc(S,R35,c=cr,pit=46,org=orr,fwd=-1,h=.007,step=.02,closed=True),pair=False,fwd=-1,pit=46,org=orr,c=cr,h=.007,cell=cg,smooth=True)     # lunette arrière
    # becquet de pavillon : bord arrière du plan (vue de dessus, courbe qui revient vers l'avant aux extrémités) et profil du plan (vue de profil), pointe arrondie
    YA=[0,.15,.276,.408,.457,.502,.546,.564,.577,.603,.62];XA=[-2.0595,-2.057,-2.050,-2.032,-2.021,-2.007,-1.981,-1.963,-1.944,-1.885,-1.834]
    ZT=lambda x:float(np.interp(x,[-2.058,-2.045,-2.00,-1.90,-1.80],[1.628,1.642,1.657,1.678,1.693]));ZB=lambda x:float(np.interp(x,[-2.052,-2.00,-1.95,-1.86,-1.80],[1.602,1.584,1.590,1.640,1.62]))
    def zsp(x,y):
        t=ZT(x);k=1-.8*float(sstep((abs(y)-.45)/.18));return t,t-(t-ZB(x))*k
    YS=[-.62,-.60,-.577,-.55,-.50,-.44,-.36,-.25,-.12,0,.12,.25,.36,.44,.50,.55,.577,.60,.62]
    plan_loft('spoiler',m['PA'],YS,lambda y:float(np.interp(abs(y),YA,XA)),lambda y:-1.80,zsp)
    # antenne requin : empreinte du plan (dessus), profil du plan (profil), sommet arrondi en travers
    FA=[[0,-1.626],[.022,-1.622],[.041,-1.607],[.052,-1.588],[.054,-1.574]];FB=[[0,-1.397],[.012,-1.399],[.021,-1.405],[.033,-1.428],[.050,-1.502],[.054,-1.53]]
    FT=lambda x:float(np.interp(x,[-1.626,-1.62,-1.60,-1.55,-1.49,-1.41,-1.397],[1.700,1.700,1.752,1.771,1.771,1.738,1.715]))
    plan_loft('fin',m['TR'],[-.054,-.050,-.041,-.030,-.018,-.008,0,.008,.018,.030,.041,.050,.054],lambda y:float(np.interp(abs(y),[q[0] for q in FA],[q[1] for q in FA])),lambda y:float(np.interp(abs(y),[q[0] for q in FB],[q[1] for q in FB])),
              lambda x,y:(1.690+(FT(x)-1.690)*math.sqrt(max(0.,1-(y/.0545)**2)),1.690))
    side_glass(S,'glassq',GL,[(3.449,1.665),(3.719,1.650),(3.909,1.620),(3.999,1.560),(4.109,1.450),(4.149,1.400),(4.109,1.330),(4.089,1.310),(3.889,1.270),(3.409,1.240)],r=.02,bez=GB,bw=.012)      # glace fixe arrière
    side_glass(S,'glassd',GL,[(2.869,1.668),(3.419,1.665),(3.379,1.2345),(2.819,1.2017)],r=.02,bez=GB,bw=.012)                                                                          # glace de porte arrière
    side_glass(S,'trim',TR,[(3.419,1.665),(3.449,1.665),(3.409,1.2362),(3.379,1.2345)],r=.004,proud=.005)                                                                               # séparateur
    side_glass(S,'trim',TR,[(2.739,1.668),(2.869,1.668),(2.819,1.2017),(2.589,1.188)],r=.01,proud=.005)                                                                              # montant B noir
    side_glass(S,'glassf',GL,[(1.593,1.130),(1.649,1.200),(1.789,1.320),(2.079,1.510),(2.279,1.600),(2.599,1.650),(2.739,1.665),(2.589,1.188),(2.069,1.158)],r=[.004,.02,.02,.02,.02,.02,.02,.02,.02],bez=GB,bw=.012)                  # glace de porte avant
    # bas de caisse : jupe couleur caisse en relief sous les portes (arête haute à la jointure des portes qui descend vers l'avant : z .42 → .37, bord bas à z .275), fin joint sombre en haut
    sills=sill_loft(S,'sill',PA,TR,[(-.006,.463,1),(.004,.459,1),(.004,.452,0),(.009,.447,0),(.020,.431,0),(.029,.410,0),(.033,.390,0),(.032,.367,0),(.027,.342,0),(.018,.314,0),(.006,.256,0),(-.012,.244,0),(-.045,.240,0),(-.130,.240,0),(-.130,.463,0)],
              zt=lambda x:.24+(.388-.01496*(x+.934)-.24)/1.0519,ek=(.74,.42))
    for sd in(1,-1):
        box('wing',.15,.07,.11,(X_(.355),sd*.665,.245),m['TR'],.02,seg=1)      # lame basse du coin avant
        box('wing',.16,.07,.07,(-1.83,sd*.665,.285),m['TR'],.02,seg=1)         # lame basse arrière devant le bouclier
    MX=M('mirx3',(.008,.008,.010),0,.14,coat=1.)
    MS=[(.930,.640,.076,1.2415,.0865),(.950,.640,.076,1.2425,.0875),(1.000,.636,.076,1.2410,.0840),(1.020,.622,.075,1.2385,.0815),(1.040,.6075,.0725,1.2360,.0760),(1.060,.595,.070,1.2310,.0690),
        (1.080,.5825,.0645,1.2210,.0560),(1.090,.575,.057,1.2145,.0475),(1.100,.570,.050,1.2070,.0350),(1.110,.566,.031,1.2010,.0140),(1.115,.565,.012,1.1990,.0040)]
    for sd in(1,-1):
        mirror_sweep(S,m,sd,MX,MS,ex=2.2,gl=(1.02,.045,.045,-.49));box('arm',.10,.07,.030,(.61,sd*.905,1.173),MX,.005,seg=1)                       # rétroviseurs : sections relevées sur les silhouettes du plan coté (face et dessus)
    D_=lambda P:[(L/2-x,z) for x,z in P]                                                                                                           # point du plan de profil (x,z) -> (d depuis le nez, z)
    for Po,Pi in(([(-1.118, 1.157), (-1.154, 1.156), (-1.182, 1.153), (-1.205, 1.147), (-1.224, 1.136), (-1.234, 1.125), (-1.234, 1.113), (-1.225, 1.1), (-1.209, 1.09), (-1.189, 1.081), (-1.155, 1.073), (-1.123, 1.069), (-1.088, 1.068), (-1.058, 1.071), (-1.03, 1.078), (-1.011, 1.087), (-1.001, 1.098), (-0.999, 1.109), (-1.003, 1.118), (-1.013, 1.127), (-1.026, 1.136), (-1.048, 1.144), (-1.069, 1.15)],[(-1.23, 1.118), (-1.228, 1.113), (-1.22, 1.107), (-1.198, 1.102), (-1.032, 1.093), (-1.012, 1.097), (-1.007, 1.1), (-1.004, 1.105), (-1.006, 1.111), (-1.012, 1.116), (-1.035, 1.121), (-1.201, 1.13), (-1.223, 1.126), (-1.228, 1.123)]),([(-0.002, 1.087), (-0.034, 1.087), (-0.064, 1.083), (-0.091, 1.076), (-0.109, 1.066), (-0.118, 1.055), (-0.118, 1.043), (-0.108, 1.03), (-0.091, 1.019), (-0.07, 1.01), (-0.044, 1.004), (-0.012, 0.999), (0.025, 0.998), (0.055, 1.001), (0.082, 1.007), (0.104, 1.016), (0.115, 1.028), (0.117, 1.037), (0.114, 1.047), (0.105, 1.057), (0.089, 1.067), (0.068, 1.075), (0.047, 1.081)],[(-0.114, 1.048), (-0.112, 1.043), (-0.107, 1.039), (-0.087, 1.033), (0.079, 1.024), (0.102, 1.026), (0.11, 1.031), (0.112, 1.036), (0.11, 1.041), (0.105, 1.045), (0.087, 1.051), (-0.082, 1.06), (-0.104, 1.058), (-0.111, 1.054)])):                                                                                               # poignées de porte : poche sombre et poignée, contours du plan de profil
        side_glass(S,'pocket',DK,D_(Po),r=0,proud=.002,depth=.01,nr=96);side_glass(S,'hdl',m['PA'],D_(Pi),r=0,proud=.011,depth=.01,nr=96)
    side_glass(S,'trim',m['TR'],D_([(.931,.655),(1.007,.708),(1.027,.719),(1.052,.730),(1.084,.735),(1.123,.734),(1.139,.730),(1.142,.728),(1.143,.722),(1.134,.698),(1.114,.660),(1.003,.467),(.983,.439),(.974,.433),(.969,.434),(.964,.438),(.924,.497)]),r=0,proud=.007,nr=96)      # ouïe d'aile avant (plan)
    seam_side(S,D_([(.925,.530),(.978,.522),(.985,.522),(.991,.526),(1.076,.667),(1.079,.678),(1.074,.688),(1.033,.722)]),w=.008,mat=GB,off=.009,step=.02,name='seam')
    # joints et plis relevés sur le plan de profil : bas de jupe, ligne de caractère, pli bas de portes, ligne capot/aile, montant arrière
    CRS=M('creasex3',(.020,.020,.024),.3,.5)
    seam_side(S,D_([(-.999,1.102),(-.937,1.095),(-.891,1.085),(-.688,1.017),(-.666,1.011),(-.624,1.006),(-.206,.977),(1.203,.893)]),w=.004,mat=CRS,step=.04,name='crease')
    seam_side(S,D_([(-.829,.573),(.571,.510),(.648,.509),(.701,.513),(.739,.524),(.783,.549),(.885,.618)]),w=.004,mat=CRS,step=.04,name='crease')
    seam_side(S,D_([(1.007,1.209),(1.097,1.172),(1.162,1.155),(1.548,1.119),(1.699,1.099),(1.844,1.073),(1.981,1.039),(2.053,1.014),(2.135,.978)]),w=.005,mat=GB,step=.04,name='seam')
    ssurf=rc_merge([S['body'],chin,bump]+sills,'sidesurf')                                                                                                                      # surface de lancer de rayons : caisse + pare-chocs
    seam_side(S,D_([(-.926,.268),(-.903,.267),(1.128,.267),(1.137,.274)]),w=.005,mat=GB,step=.04,name='seam',obj=ssurf)             # bas de la jupe latérale (plan, tracé 122), posé sur la jupe
    # arches (plis au-dessus des passages de roue) et plis de caisse du plan de profil
    seam_side(S,D_([(2.205,.387),(2.103,.389),(2.092,.394),(2.089,.402),(2.082,.474),(2.073,.513),(2.058,.561),(2.034,.616),(2.003,.669),(1.972,.711),(1.936,.749),(1.897,.783),(1.855,.813),(1.814,.836),(1.760,.859),(1.732,.868),(1.704,.876),(1.647,.886),(1.618,.889),(1.560,.889),(1.531,.887),(1.474,.877),(1.418,.861),(1.365,.839),(1.295,.797),(1.253,.763),(1.215,.725),(1.181,.683),(1.151,.638),(1.127,.590),(1.116,.564),(1.101,.514),(1.090,.465),(1.085,.414),(1.085,.357)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-.881,.387),(-.883,.434),(-.889,.480),(-.900,.524),(-.914,.567),(-.932,.609),(-.954,.648),(-.979,.685),(-1.006,.719),(-1.037,.751),(-1.071,.780),(-1.107,.807),(-1.146,.830),(-1.187,.849),(-1.230,.865),(-1.274,.877),(-1.321,.885),(-1.368,.889),(-1.414,.888),(-1.460,.883),(-1.505,.874),(-1.548,.861),(-1.590,.844),(-1.630,.824),(-1.668,.800),(-1.704,.773),(-1.737,.743),(-1.768,.710),(-1.795,.674),(-1.820,.635),(-1.841,.594),(-1.858,.551),(-1.871,.505)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-.885,.660),(-.919,.715),(-.959,.765),(-1.004,.810),(-1.054,.850),(-1.108,.884),(-1.166,.911),(-1.226,.933),(-1.289,.947),(-1.354,.954),(-1.419,.953),(-1.483,.946),(-1.546,.931),(-1.606,.909),(-1.664,.880),(-1.719,.845),(-1.769,.803)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(1.976,.796),(1.943,.825),(1.908,.851),(1.871,.874),(1.833,.894),(1.794,.912),(1.754,.926),(1.713,.937),(1.671,.945),(1.629,.950),(1.586,.951),(1.543,.949),(1.501,.945),(1.459,.936),(1.417,.925),(1.376,.910),(1.335,.892)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-1.980,1.036),(-1.968,1.004),(-1.955,.980),(-1.942,.963),(-1.925,.950),(-1.854,.916),(-1.631,.824)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-1.810,1.158),(-1.235,1.119)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    # bouclier avant et arrière, côtés d'optique (plan de profil)
    seam_side(S,D_([(1.866,.943),(1.790,.847)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(2.261,.322),(2.281,.554),(2.291,.734)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(2.375,.727),(2.311,.733),(2.271,.733),(2.245,.726),(2.238,.720),(2.233,.711),(2.227,.683),(2.219,.618),(2.206,.447),(2.206,.376),(2.211,.352),(2.218,.341),(2.231,.332),(2.249,.325),(2.354,.298),(2.374,.295),(2.389,.297),(2.411,.305),(2.447,.323),(2.462,.335),(2.465,.340),(2.465,.346),(2.449,.376),(2.446,.400),(2.449,.430),(2.465,.510),(2.478,.596),(2.477,.609),(2.464,.629),(2.463,.640)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(2.419,.356),(2.374,.364),(2.362,.370),(2.358,.386),(2.359,.427),(2.378,.595),(2.384,.602),(2.395,.606),(2.414,.606),(2.439,.602)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(2.461,.641),(2.446,.654),(2.437,.674),(2.428,.710),(2.416,.782),(2.410,.838),(2.409,.912),(2.411,.954),(2.414,.959),(2.420,.961),(2.430,.959),(2.438,.954),(2.461,.925),(2.473,.901),(2.480,.867),(2.483,.832),(2.483,.790),(2.476,.678),(2.470,.645),(2.467,.640)]),w=.005,mat=GB,step=.02,name='seam',closed=True,obj=ssurf)
    seam_side(S,D_([(-1.282,.879),(-1.332,1.074),(-1.342,1.126),(-1.344,1.152),(-1.342,1.177),(-1.336,1.211),(-1.326,1.245)]),w=.005,mat=GB,step=.03,name='seam',obj=ssurf)
    seam_side(S,D_([(-1.327,1.242),(-1.273,1.371),(-1.131,1.679)]),w=.007,mat=GB,step=.03,name='seam',off=.009,obj=ssurf)
    # hayon, côté de bouclier arrière et becquet (plan de profil)
    seam_side(S,D_([(-2.351,1.123),(-2.364,1.182),(-2.368,1.220),(-2.363,1.246),(-2.350,1.263),(-2.333,1.273),(-2.309,1.279),(-2.204,1.286),(-2.165,1.292),(-2.132,1.303),(-2.088,1.330),(-1.987,1.407),(-1.809,1.550),(-1.773,1.582),(-1.751,1.606),(-1.734,1.632),(-1.720,1.668),(-1.711,1.705)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-2.319,1.277),(-2.227,1.377),(-2.151,1.454),(-2.092,1.510),(-2.010,1.582)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-2.059,1.628),(-1.778,1.577)]),w=.005,mat=CRS,step=.02,name='crease',obj=ssurf)
    seam_side(S,D_([(-2.301,1.059),(-2.322,1.003),(-2.344,.934),(-2.360,.870),(-2.369,.812),(-2.371,.773),(-2.368,.740),(-2.361,.708),(-2.342,.646)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(-2.272,.663),(-2.286,.730),(-2.290,.776),(-2.289,.796),(-2.284,.815),(-2.254,.861),(-2.248,.880),(-2.250,.908),(-2.266,.984),(-2.263,1.025)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(-1.817,.501),(-1.932,.513),(-1.966,.520),(-1.991,.528),(-2.009,.539),(-2.047,.575),(-2.133,.650),(-2.158,.664),(-2.182,.670),(-2.222,.671),(-2.263,.665),(-2.325,.651),(-2.370,.637),(-2.396,.625),(-2.413,.613),(-2.424,.598),(-2.428,.580)]),w=.005,mat=GB,step=.02,name='seam',obj=ssurf)
    seam_side(S,D_([(-2.239,.471),(-2.287,.550),(-2.299,.564),(-2.311,.574),(-2.341,.580),(-2.420,.580),(-2.438,.577),(-2.446,.569),(-2.449,.552),(-2.448,.495),(-2.445,.471),(-2.437,.439),(-2.425,.410),(-2.413,.391),(-2.401,.379),(-2.383,.368),(-2.339,.352),(-2.261,.329),(-2.238,.327),(-2.219,.334),(-2.208,.346),(-2.200,.359),(-2.196,.373),(-2.197,.386),(-2.208,.416)]),w=.005,mat=GB,step=.02,name='seam',closed=True,obj=ssurf)
    side_glass(S,'hls',LI,D_([(2.362,.915),(2.283,.943),(2.200,.965),(2.126,.980),(2.049,.988),(1.977,.989),(1.926,.984),(1.912,.980),(1.897,.972),(1.866,.943),(1.950,.898),(1.988,.881),(2.025,.869),(2.245,.817),(2.332,.802),(2.348,.803),(2.363,.808),(2.372,.819),(2.378,.836),(2.382,.864),(2.380,.889),(2.374,.905)]),r=.004,proud=.0035,depth=.01,nr=96)                                                   # enveloppe latérale du phare (plan de profil, tracé 124)
    side_glass(S,'tls',LB,D_([(-2.240,1.022),(-2.161,1.019),(-2.071,1.020),(-2.022,1.024),(-1.987,1.033),(-1.966,1.044),(-1.942,1.063),(-1.884,1.119),(-1.867,1.145),(-1.864,1.157),(-1.866,1.171),(-1.874,1.182),(-1.887,1.190),(-1.907,1.195),(-1.947,1.198),(-2.207,1.207),(-2.269,1.203),(-2.280,1.192),(-2.280,1.179),(-2.280,1.168),(-2.280,1.157),(-2.280,1.140),(-2.280,1.114),(-2.280,1.095),(-2.280,1.078),(-2.280,1.069),(-2.280,1.056),(-2.270,1.027)]),r=.004,proud=.0035,depth=.01,nr=96)                           # enveloppe latérale du feu arrière (tracé 150)
    rc_free(ssurf)
    # dessus : lignes de capot et de bas de pare-brise relevées sur le plan de dessus
    TD=lambda P:[(L/2-x,y) for x,y in P]
    seam_top(S,TD([(1.257,.505),(1.644,.471),(1.842,.451),(2.067,.422),(2.160,.406),(2.260,.385),(2.281,.383),(2.298,.388),(2.309,.398),(2.314,.410),(2.313,.422),(2.304,.438),(2.141,.616),(2.106,.650),(2.068,.680),(2.019,.707),(1.969,.723),(1.879,.740),(1.746,.757)]),w=.004,mat=CRS,step=.04,name='crease')
    seam_top(S,TD([(.974,.771),(1.026,.801),(1.072,.822),(1.121,.835),(1.165,.839),(1.484,.828),(2.196,.791)]),w=.005,mat=GB,step=.04,name='seam')
    seam_top(S,TD([(.409,.000),(.404,.195),(.396,.293),(.387,.365),(.363,.489),(.317,.652)]),w=.004,mat=CRS,step=.03,name='crease')                                                      # bord avant du pavillon (plan de dessus, tracé 173)
    wipers(S,m)
def rr_x(S,m):
    """Range Rover (L460, 2022-2024), sans marque : calandre rectangulaire sombre à rangées décalées de petits pavés en relief et cadre fin,
    phares très fins qui s'enroulent sur l'angle sous la lèvre du capot coquille, pare-chocs avant à grande prise basse barrée de deux joncs
    clairs, feux de jour, plaque et lame argent ; flancs lisses à vitrage affleurant, montants noirs et toit flottant, ouïe en U sur les portes
    avant, poignées affleurantes ; arrière à lunette encadrée de noir, bandeau noir laqué pleine largeur, feux verticaux fins, hayon en deux
    parties (jonc argent), creux de plaque, pare-chocs arrière en volume à catadioptres et lame (positions relevées sur trois vues calibrées)"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    PB=M('pianob',(.01,.01,.011),0,.12,coat=1.);CHS=M('chromes',(.62,.63,.65),1.,.18);BK=M('bumpblk',(.03,.03,.033),0,.6)
    GRY=M('trimgry',(.13,.13,.14),.35,.42);GP=M('grillep',(.30,.31,.33),.9,.3);DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6)
    LHM=M('lamprr',(.07,.075,.085),.9,.10,coat=1.,emit=(.85,.9,1.),es=.02);TS=M('tlsmoke',(.008,.003,.004),0,.05,coat=1.,emit=(1.,.03,.02),es=.004)
    TLN=M('tlline',(.22,.03,.03),0,.2,emit=(1.,.10,.06),es=.08);RF=M('reflr',(.45,.02,.02),0,.25)
    fx=lambda y,z:surf(S,y,z,1) or X_(.10);rx=lambda y,z:surf(S,y,z,-1) or X_(4.95)
    for p_ in S['body'].data.polygons:                                        # bande noire de la caisse au bas du hayon (au-dessus du bouclier) : couleur caisse
        c_=p_.center
        if p_.material_index==2 and c_.x<-L/2+.45 and .58<c_.z<1.0 and abs(c_.y)<.95:p_.material_index=0
    # ================= vitrages (cam1 : rétroprojection), montants noirs, toit noir flottant =================
    # vitrages au contour du plan coté (PL : courbes du dessin dans le repère du modèle) ; pare-brise et lunette projetés le long de x
    PD=lambda k:[(L/2-q[0],q[1]) for q in PL(k)]
    def PN(k,fw=1,sgn=1):      # courbe (y,z) de face ou d'arrière -> centre, largeur, hauteur, contour normalisé (u le long de e1 de cpatch)
        Q=PL(k);yc=(Q[:,0].max()+Q[:,0].min())/2;zc=(Q[:,1].max()+Q[:,1].min())/2;w=Q[:,0].max()-Q[:,0].min();h=Q[:,1].max()-Q[:,1].min()
        return yc,zc,w,h,[(sgn*fw*(q[0]-yc)/w,(q[1]-zc)/h) for q in Q]
    side_glass(S,'glassd',GL,PD('rr_side_vitre_av'),r=.004,bez=GB,bw=.006,proud=.002)
    side_glass(S,'glassd',GL,PD('rr_side_vitre_ar'),r=.004,bez=GB,bw=.006,proud=.002)
    side_glass(S,'glassq',GL,PD('rr_side_custode_porte'),r=.004,bez=GB,bw=.006,proud=.002)
    side_glass(S,'glassq',GL,PD('rr_side_custode'),r=.004,bez=GB,bw=.006,proud=.002)
    yc,zc,w,h,P_=PN('rr_front_parebrise');cpatch(S,'glassw',GL,yc,zc,w,h,1,0,.004,.012,pair=False,poly=P_,nr=120)
    yc,zc,w,h,P_=PN('rr_rear_lunette',-1);cpatch(S,'glassr',GL,yc,zc,w,h,-1,0,.004,.012,pair=False,poly=P_,nr=120)
    side_glass(S,'trim',PB,[(4.80,1.24),(4.90,1.25),(4.93,1.30),(4.72,1.56),(4.55,1.755),(4.44,1.75),(4.60,1.50)],r=[.01,.02,.03,.04,.03,.02,.02],proud=.003)   # montant D noir
    wipers(S,m,2,X_(1.66),.58)
    # aileron de pavillon noir au-dessus de la lunette, antenne requin (point le plus haut : 1,867 m)
    # toit couleur caisse (plan Land Rover) avec grand toit vitré panoramique (plan coté : d 2,42-3,85, quasi toute la largeur du pavillon)
    Q=PL('rr_top_toit_vitre');tpatch_trap(S,'glassroof',GL,Q[:,0].max(),Q[:,0].min(),(Q[:,1].max()-Q[:,1].min())/2,(Q[:,1].max()-Q[:,1].min())/2,proud=.004,nx=12,ny=8)
    tpatch_trap(S,'trim',BK,X_(1.26),X_(1.38),.74,.72,proud=.004,nx=4,ny=10)   # grille d'auvent noire au pied du pare-brise
    zr=rtop(S,X_(3.96),0.) or 1.83
    prism_y('fin',[(X_(d),zr+h) for d,h in((3.87,-.01),(3.89,.015),(3.93,.032),(3.98,.040),(4.03,.040),(4.05,.02),(4.06,-.01))],-.03,.03,PB)
    # ================= lignes d'ouvrants =================
    seam_side(S,[(.52,1.015),(.90,1.045),(1.30,1.07),(1.62,1.085)])                  # capot coquille : ligne de fermeture le long de l'aile
    seam_side(S,[(3.87,1.20),(3.86,.98),(3.85,.86)])
    # ================= face avant (cam2 : rayons de la photo lancés sur la caisse) =================
    # calandre (plan coté : y ±.58 en haut, ±.55 en bas, z .817-1.045), fond noir profond, cadre fin argent en relief,
    # six rangées décalées de petits pavés horizontaux en relief
    GO=[tuple(q) for q in PL('rr_front_calandre')]
    yc,zc,w,h,P_=PN('rr_front_calandre');cpatch(S,'grille',GB,yc,zc,w,h,1,0,.004,.06,pair=False,poly=P_,nr=64)
    band_s(S,'gframe',[(y*.985,zc+(z-zc)*.95) for y,z in GO]+[(GO[0][0]*.985,zc+(GO[0][1]-zc)*.95)],.014,CHS,pr=.014)
    for i,z in enumerate(np.linspace(.838,1.024,9)):                                       # pavés couchés dans la pente de la face, orientés sur la surface
        yh=.55+.03*(z-.817)/.228-.03;y=-yh+(.06 if i%2 else 0.)+.065
        while y<yh-.06:
            xb=fx(y,z);ya=fx(y-.04,z);yb_=fx(y+.04,z);yaw=math.atan2(yb_-ya,.08)
            box('gbar',.016,.12,.010,(xb-.004,y,z),GP,.003,rot=(0,math.radians(-26),yaw),seg=1);y+=.15
    # phares très fins (plan coté : y .58-.88, z .93-1.07) : du coin haut de la calandre jusqu'à l'angle de l'aile, bord haut sous la lèvre du capot,
    # pointe effilée qui se prolonge sur l'aile
    yc,zc,w,h,LP=PN('rr_front_phare_g')
    cpatch(S,'bezel',GB,yc,zc,w,h,1,0,.008,.03,poly=LP,nr=48)
    cpatch(S,'lamp',LHM,yc,zc,w*.92,h*.8,1,0,.012,.03,poly=LP,sub=(.08,.30,.92,.70),nr=48)
    cpatch(S,'lamp',DRL,.74,1.062,.32,.006,1,45,.014,.01,pw=8)
    for sd in(1,-1):cpatch(S,'lamp',DRL,sd*.645,.925,.11,.012,1,0,.014,.01,pw=8)   # retour bas des feux de jour (signature en L) contre la calandre                           # fil de feux de jour en haut du phare
    seam_face(S,[(-.92,1.075),(-.58,1.075),(0,1.08),(.58,1.075),(.92,1.075)],1)             # lèvre du capot coquille
    # pare-chocs avant (plan coté) : grande prise basse noire pleine largeur (y ±.83, z .395-.645, plus haute aux bouts), deux joncs argent,
    # feux de jour aux bouts, plaque au-dessus, lame argent en bas, raccords avec les ailes
    IG=[tuple(q) for q in PL('rr_front_prise')];yc,zc,w,h,P_=PN('rr_front_prise')
    cpatch(S,'bumper',GB,yc,zc,w,h,1,0,.018,.06,pair=False,poly=P_,nr=96)                 # fond noir de la prise basse au contour du plan
    band_s(S,'bumper',[(y*.99,zc+(z-zc)*.96) for y,z in IG]+[(IG[0][0]*.99,zc+(IG[0][1]-zc)*.96)],.012,BK,pr=.024)
    band_s(S,'bumper',[(-.66,.59),(.66,.59)],.016,CHS,pr=.032)
    band_s(S,'bumper',[(-.66,.517),(.66,.517)],.014,CHS,pr=.030)
    for sd in(1,-1):band_s(S,'lamp',[(sd*.50,.517),(sd*.64,.517)],.018,LHM,pr=.034)
    SK=M('skidrr',(.55,.56,.58),.8,.32)
    band_s(S,'skid',[(-.65,.34),(.65,.34)],.08,SK,pr=.022)                             # lame inférieure argent sous la prise
    plate(S,'plate',fx(0,.72)+.010,0,.72,1,.52,.11,m['PL'],BK)
    # ================= flancs =================
    side_glass(S,'trim',GRY,[(1.60,1.09),(1.79,1.09),(1.79,.61),(1.74,.56),(1.65,.56),(1.60,.61)],r=.02,proud=.004)   # ouïe en U gris foncé (portes avant)
    side_glass(S,'trim',GB,[(1.665,1.05),(1.725,1.05),(1.725,.65),(1.695,.62),(1.665,.65)],r=.01,proud=.006)
    for sd in(1,-1):
        yb=rside(S,X_(2.02),1.26,sd) or HW*.95;mirror_unit(S,m,X_(2.0),yb,1.33,sd,PB,1.38,.03,yo=1.0)
        side_strip(S,'trim',X_(3.82),X_(1.42),.435,.05,sd,GRY,.004,.10)                   # bas de portes gris foncé
    handles_all(S,m,[X_(2.43)],1.08,PA,ln=.21);handles_all(S,m,[X_(3.59)],1.10,PA,ln=.19)
    seam_side(S,rpoly([(3.99,.945),(4.24,.945),(4.24,1.115),(3.99,1.115)],.04),closed=True,sides=(-1,))   # trappe à carburant (côté droit)
    # ================= arrière (cam3) =================
    # bandeau noir laqué pleine largeur sous la lunette (plan coté : z 1.08-1.18), qui rejoint les feux verticaux fins sur les angles
    BND=M('bandrr',(.008,.008,.009),0,.22);yc,zc,w,h,P_=PN('rr_rear_bandeau',-1);cpatch(S,'trim',BND,yc,zc,w,h,-1,0,.008,.02,pair=False,poly=P_,nr=64)
    Q=PL('rr_rear_feu_d');Q=Q if Q[:,0].mean()>0 else PL('rr_rear_feu_g')     # feu du côté gauche (y > 0), doublé par symétrie
    yc,zc,w,h=(Q[:,0].max()+Q[:,0].min())/2,(Q[:,1].max()+Q[:,1].min())/2,Q[:,0].max()-Q[:,0].min(),Q[:,1].max()-Q[:,1].min()
    cpatch(S,'tl',TS,yc,zc,w,h,-1,0,.005,.03,poly=[(-(q[0]-yc)/w,(q[1]-zc)/h) for q in Q],nr=32)
    cpatch(S,'tl',TLN,yc,zc,.006,h*.85,-1,0,.008,.01,pw=8)
    # hayon en deux parties : partie haute (lunette, bandeau, plaque) jusqu'au jonc argent, partie basse jusqu'au seuil
    seam_face(S,[(-.715,1.25),(-.715,.79),(.715,.79),(.715,1.25)],-1)
    seam_face(S,[(-.70,.775),(-.70,.645),(.70,.645),(.70,.775)],-1)
    band_s(S,'trim',[(-.68,.782),(.68,.782)],.012,CHS,pr=.008,fwd=-1)
    plate(S,'plate',rx(0,1.015)-.008,0,1.015,-1,.52,.11,m['PL'],BK)
    # pare-chocs arrière en volume : partie basse noire (seuil de chargement en haut), catadioptres, lame argent
    bumper_swept(S,'bumpr',.50,[(-.062,-.13),(-.030,-.13),(-.010,-.10),(.010,.08),(.010,.10),(-.08,.11)],BK,'r',stop=xr-.30,off=.006)
    for sd in(1,-1):cpatch(S,'tl',RF,sd*.49,.50,.30,.022,-1,0,.024,.01,pw=8)
    band_s(S,'bumpr',[(-.55,.44),(.55,.44)],.015,CHS,pr=.026,fwd=-1)
DTB=[(-.012,-.17),(.020,-.175),(.034,-.155),(.040,-.10),(.040,.12),(.032,.15),(.014,.165),(-.012,.16)]          # pare-chocs gris (coupe)
def rim_dt(x,y,r,wd,side,r0,dark):
    """jante alliage 18 pouces du Duster 3 (finition haute) : voile noir brillant à cinq branches doubles vrillées, facettes usinées claires
    en losange entre les branches, anneau extérieur usiné, cinq écrous, cache-moyeu"""
    BKr=M('alloyk',(.03,.03,.032),.5,.25);AL=M('alloyd',(.74,.75,.76),.8,.22);PK=M('pocket',(.02,.02,.025),0,.6);yf=y+side*(wd/2-.03)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    cyl('face',r0*.92,.024,(x,yf-side*.012,r),(math.pi/2,0,0),PK,48)
    for k in range(5):
        a0=2*math.pi*k/5+math.pi/2
        for dv in(-1,1):                                                                   # branche double vrillée (noire)
            P=[]
            for i in range(7):
                t=i/6;rr=r0*(.26+.66*t);aa=a0+dv*(.09+.06*t)+.14*t*t;w=.020+.020*t
                P.append((rr,aa,w))
            Q=[(x+math.cos(a)*u-math.sin(a)*(-w),r+math.sin(a)*u+math.cos(a)*(-w)) for u,a,w in P]+[(x+math.cos(a)*u-math.sin(a)*w,r+math.sin(a)*u+math.cos(a)*w) for u,a,w in P[::-1]]
            prism_y('spoke',Q,yf-side*.032,yf+side*.004,BKr)
        b0=a0+math.pi/5+.20                                                                # facette usinée entre deux branches
        D=[(r0*.48,b0),(r0*.80,b0-.17),(r0*.90,b0+.02),(r0*.74,b0+.20)]
        prism_y('spoke',[(x+math.cos(a)*u,r+math.sin(a)*u) for u,a in D],yf-side*.02,yf+side*.006,AL)
    lathe('rimlip',[(r0*.90,0),(r0*.985,0),(r0*.985,-side*.03),(r0*.90,-side*.03),(r0*.90,0)],AL,(x,yf+side*.008,r),'y',48)
    cyl('hubc',r0*.27,.03,(x,yf-side*.004,r),(math.pi/2,0,0),BKr,32)
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2+math.pi/5;cyl('lug',.011,.02,(x+math.cos(a)*r0*.19,yf+side*.006,r+math.sin(a)*r0*.19),(math.pi/2,0,0),AL,10)
    cyl('cap',r0*.11,.03,(x,yf+side*.008,r),(math.pi/2,0,0),M('capm',(.05,.05,.055),.6,.3),24)
def dt_x(S,m):
    """Duster 3 (2024), sans marque : bandeau avant réunissant phares fins à signature en Y et calandre à barrettes doubles, capot à bossage,
    bouclier couleur caisse à rideaux d'air, cadre inférieur gris à grille alvéolée, antibrouillards et lèvre ; épais élargisseurs gris,
    panneau noir d'aile, protections de bas de caisse, vitrages et montants relevés sur photo, poignée arrière dans le montant, trappe,
    barres de toit, antenne ; hayon à lunette encadrée de noir, becquet, feux en Y sur les angles, barre de hayon, creux de plaque,
    pare-chocs arrière gris enveloppant à seuil sombre, insert et catadioptres (positions relevées sur photos calibrées)"""
    mm_(m);L=S['L'];W=S['W'];HW=W/2;GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR']
    FL=M('flarem',(.085,.087,.09),0,.8);GM=M('gunm',(.20,.20,.21),.6,.4);DRL=M('drl',(.95,.96,1.),0,.15,emit=(1,1,1),es=1.6)
    LHM=M('lampdt',(.05,.055,.065),.6,.1,coat=1.,emit=(.8,.88,1.),es=.08);GBR=M('grillebar',(.60,.61,.62),.7,.3)
    daf=L/2-xf;dar=L/2-xr
    # --- élargisseurs gris (plats et larges) et bas de caisse
    def fl_band(outer,dc,wt,n=28):
        O=_resamp(outer,n);I=[];tt=np.linspace(0,1,n);wv=np.interp(tt,[t for t,_ in wt],[w for _,w in wt])
        for i,(d,z) in enumerate(O):
            a=O[max(i-1,0)];c=O[min(i+1,n-1)];tx,tz=c[0]-a[0],c[1]-a[1];nn=math.hypot(tx,tz) or 1;nx,nz=-tz/nn,tx/nn
            if nx*(dc-d)+nz*(wr-z)<0:nx,nz=-nx,-nz
            I.append((d+nx*wv[i],z+nz*wv[i]))
        return O,I
    FF=[(.33,.50),(.36,.66),(.45,.79),(.58,.88),(.74,.93),(.90,.94),(1.05,.925),(1.19,.87),(1.29,.77),(1.34,.62),(1.35,.45)]
    FRr=[(3.10,.50),(3.12,.70),(3.22,.84),(3.40,.915),(3.62,.94),(3.82,.935),(3.98,.89),(4.08,.80),(4.13,.70)]
    O,I=fl_band(FF,daf,[(0,.03),(.2,.075),(.5,.085),(.8,.075),(1,.03)]);flare_jl(S,'flare',O,I,FL,yb=.80)
    O,I=fl_band(FRr,dar,[(0,.03),(.2,.08),(.5,.09),(.8,.08),(1,.05)]);flare_jl(S,'flare',O,I,FL,yb=.80)
    side_glass(S,'trim',FL,[(1.33,.30),(1.33,.43),(2.2,.47),(3.08,.52),(3.08,.30)],r=.02,proud=.012)        # bas de caisse gris
    side_glass(S,'trim',FL,[(1.30,.48),(1.30,1.02),(1.62,1.04),(1.62,.87),(1.50,.82),(1.54,.48)],r=.02,proud=.008)  # panneau noir d'aile
    side_glass(S,'vent',GB,[(1.34,.94),(1.34,.99),(1.58,1.005),(1.58,.955)],r=.008,proud=.010)
    # --- vitrages au contour relevé (cam1) : pare-brise, triangle de rétroviseur, porte avant, montant B noir incliné, porte arrière,
    #     poignée arrière dans la pièce noire du bord de vitre, custode fixe à bout arrondi
    cpatch(S,'glassw',GL,0,0,1.44,.60,1,0,.004,.012,pw=10,taper=.12,pitch=44,xtop=X_(1.665),pair=False,bez=GB,bw=.02,nr=72)
    side_glass(S,'trim',GB,[(1.50,1.115),(1.65,1.12),(1.65,1.36),(1.52,1.29)],r=.01,proud=.004)
    side_glass(S,'glassd',GL,[(1.65,1.12),(2.30,1.157),(2.43,1.52),(2.03,1.555),(1.65,1.36)],r=.03,bez=GB,bw=.012)
    side_glass(S,'trim',GB,[(2.30,1.157),(2.446,1.178),(2.615,1.53),(2.43,1.52)],r=.01,proud=.004)          # montant B noir
    side_glass(S,'glassd',GL,[(2.446,1.178),(3.21,1.225),(3.27,1.538),(2.615,1.53)],r=.03,bez=GB,bw=.012)
    side_glass(S,'trim',GB,[(3.20,1.225),(3.28,1.228),(3.275,1.345),(3.205,1.335)],r=.008,proud=.006)      # pièce noire de poignée
    side_glass(S,'glassq',GL,[(3.30,1.24),(3.63,1.375),(3.65,1.42),(3.59,1.525),(3.29,1.54)],r=.04,bez=GB,bw=.012)
    # --- lignes d'ouvrants : capot, portes (la porte arrière contourne l'élargisseur), trappe à carburant (côté droit)
    seam_top(S,[(.08,.70),(.12,.82),(.40,.86),(1.00,.875),(1.42,.88)])
    seam_side(S,[(1.62,1.11),(1.62,.87)])
    seam_side(S,[(2.375,1.17),(2.378,.70),(2.372,.48)])
    seam_side(S,[(3.28,1.23),(3.41,1.05),(3.40,.93)])
    seam_side(S,[(3.46,.958),(3.71,.962),(3.72,1.09),(3.47,1.075),(3.46,.958)],closed=True,sides=(-1,))
    # --- face avant : bandeau (z .83-.92, relevé sur la vue avant calibrée) : phares fins à signature en Y couché (trait de jour et chevron à
    #     l'angle), calandre noire à deux cellules par côté (barrettes doubles), cellule centrale pleine sans logo ; le bandeau tourne sur les angles
    cpatch(S,'grille',GB,0,.872,1.20,.090,1,0,.010,.03,pw=12,pair=False)                                 # fond du bandeau
    for y in(.21,.43):
        for z in(.860,.886):cpatch(S,'bar',GBR,y,z,.17,.012,1,0,.016,.01,pw=6)                          # barrettes doubles
        cpatch(S,'bar',GM,y+.11,.873,.012,.075,1,0,.014,.01,pw=4)                                      # séparations
    cpatch(S,'bar',GM,0,.873,.18,.065,1,0,.013,.01,pw=6,pair=False)                                   # cellule centrale pleine
    HLP=[(-.5,.5),(.5,.5),(.5,.20),(.20,-.5),(-.5,-.5)]
    cpatch(S,'lamp',LHM,0,.872,.66,.10,1,62,.014,.03,poly=HLP,nr=24,sub=(.05,.2,.95,.8),xat=X_(.28))                # phare fin qui tourne sur l'angle
    cpatch(S,'bar',DRL,0,.866,.52,.011,1,62,.020,.01,pw=8,xat=X_(.24))                                          # trait de jour
    cpatch(S,'bar',DRL,0,.884,.012,.04,1,70,.020,.01,pw=8,lean=-.9,xat=X_(.50))                                 # chevron (Y couché) à l'angle
    cpatch(S,'bar',DRL,0,.850,.012,.04,1,70,.020,.01,pw=8,lean=.9,xat=X_(.50))
    cpatch(S,'ind',m['LO'],0,.842,.10,.010,1,65,.018,.01,pw=8,xat=X_(.40))
    # bouclier couleur caisse (z .68-.83) : rideaux d'air verticaux aux angles
    cpatch(S,'grille',GB,0,.72,.024,.15,1,65,.008,.03,pw=8,xat=X_(.36))
    # cadre inférieur gris en volume (z .33-.68, plus haut aux angles) qui enveloppe le nez et rejoint les élargisseurs : grille alvéolée
    #     trapézoïdale, antibrouillards ronds, plaque sur le cadre, lèvre
    fd=lambda y:float(np.interp(abs(y),[0,.40,.55,.65,.75,.82,.86],[.012,.015,.025,.06,.16,.32,.44]))
    yy=[.86,.82,.75,.65,.55,.40,0];Y_=yy+[-y for y in yy[::-1][1:]]
    bp=prism_z('bumper',[(X_(fd(y)),y) for y in Y_]+[(X_(.52),-.80),(X_(.52),.80)],.33,.585,FL)
    yc=[.50,.45,.30,0];YC=yc+[-y for y in yc[::-1][1:]]
    bt=prism_z('bumper',[(X_(fd(y)),y) for y in YC]+[(X_(.25),-.50),(X_(.25),.50)],.585,.685,FL)           # haut du cadre (sous la plaque)
    cpatch(S,'grille',GB,0,.48,.94,.18,1,0,.008,.03,pw=8,pair=False,obj=bp,taper=.15)
    for i in range(4):cpatch(S,'bar',GM,0,.415+i*.044,.90-i*.035,.007,1,0,.012,.01,pw=8,pair=False,obj=bp)
    for y in np.arange(-.40,.41,.08):cpatch(S,'bar',GM,y,.48,.007,.16,1,0,.012,.01,pw=6,pair=False,obj=bp)
    for sd in(1,-1):
        cpatch(S,'bumper',GM,sd*.60,.47,.11,.09,1,25,.006,.02,pw=4,pair=False,obj=bp)
        x0=X_(fd(.60))
        lens_round('lamp',x0+.004-.02,sd*.60,.47,.030,.02,m['LH'],1,16)
    cpatch(S,'plate',m['PL'],0,.625,.52,.11,1,0,.012,.01,pw=14,pair=False,obj=bt)
    cpatch(S,'skid',GM,0,.36,.80,.04,1,0,.010,.02,pw=8,pair=False,obj=bp)
    # --- arrière : lunette encadrée de noir sous le becquet, ailettes, 3e feu stop, essuie-glace
    cpatch(S,'trim',GB,0,1.345,1.22,.25,-1,0,.004,.012,pw=8,pair=False)
    cpatch(S,'glassr',GL,0,1.35,1.10,.19,-1,0,.006,.012,pw=7,pair=False,nr=72)
    xs=surf(S,0,1.50,-1)
    if xs is not None:
        prism_x('spoiler',[(-.66,1.52),(-.30,1.525),(0,1.53),(.30,1.525),(.66,1.52),(.62,1.475),(0,1.49),(-.62,1.475)],xs-.06,xs+.10,PA)
        lens_rect('tl',xs-.05,0,1.485,.36,.014,.02,m['LT'],-1,None,.003,.004)
        for sd in(1,-1):prism_x('spoiler',[(sd*.61,1.49),(sd*.655,1.49),(sd*.65,1.43),(sd*.62,1.45)],xs-.04,xs+.04,GB)
    xs=surf(S,0,1.30,-1)
    if xs is not None:box('wiper',.03,.30,.012,(xs-.02,.10,1.25),TR,0,(math.radians(10),0,0),seg=1)
    # hayon : lignes d'ouvrant intérieures aux feux, barre sombre, creux de plaque, nervure basse
    seam_face(S,[(-.57,1.17),(-.57,.76),(.57,.76),(.57,1.17)],-1)
    cpatch(S,'bar',GM,0,1.09,.74,.032,-1,0,.012,.01,pw=8,pair=False)
    cpatch(S,'trim',PA,0,1.0,.60,.16,-1,0,-.008,.02,pw=10,pair=False)
    cpatch(S,'plate',m['PL'],0,1.0,.52,.11,-1,0,.006,.01,pw=14,pair=False)
    cpatch(S,'trim',PA,0,.80,1.04,.012,-1,0,.004,.01,pw=8,pair=False)
    # feux arrière en Y couché sur les angles (relevés sur la vue arrière calibrée : bord intérieur y=±.584, z .95-1.18) : boîtier sombre
    #     à encoche intérieure (feu de recul), deux branches rouges convergeant vers le centre, tige rouge vers l'angle
    def arm(a,b,t):
        dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy);nx,ny=-dy/n*t/2,dx/n*t/2
        return [(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)]
    TLP=[(-.5,.5),(.44,.20),(.5,.17),(.5,-.12),(-.5,-.5),(-.5,-.29),(-.33,-.06),(-.36,.17)]
    ly,lz,lw,lh,lyaw=.725,1.065,.37,.23,40
    cpatch(S,'tl',GB,ly,lz,lw,lh,-1,lyaw,.010,.03,poly=TLP,nr=32)
    for P in(arm((-.44,.40),(.02,.04),.11),arm((-.44,-.40),(.02,-.04),.11),[(-.02,.06),(.47,.10),(.47,-.02),(-.02,-.06)]):
        cpatch(S,'tl',m['LT'],ly,lz,lw,lh,-1,lyaw,.016,.01,poly=P,nr=16)
    cpatch(S,'tl',M('rev',(.85,.85,.85),0,.2),ly,lz,lw,lh,-1,lyaw,.014,.01,poly=[(-.47,.10),(-.37,.10),(-.30,-.05),(-.47,-.20)],nr=12)
    # pare-chocs arrière gris en volume (z .46-.75) : face large et plate, angles arrondis qui rejoignent les élargisseurs ;
    #     seuil sombre en haut, insert sombre bas à deux caches de crochet, catadioptres dans les angles bas
    rd_=lambda y:float(np.interp(abs(y),[0,.40,.60,.72,.82,.88,.91],[4.343,4.33,4.29,4.22,4.12,4.03,3.97]))
    yy=[.91,.88,.82,.72,.60,.40,0];Y_=yy+[-y for y in yy[::-1][1:]]
    prism_z('bumpr',[(X_(rd_(y)),y) for y in Y_]+[(X_(3.92),-.84),(X_(3.92),.84)],.46,.70,FL)
    yy2=[.86,.82,.72,.60,.40,0];Y2=yy2+[-y for y in yy2[::-1][1:]]
    prism_z('bumpr',[(X_(rd_(y)-.012),y) for y in Y2]+[(X_(4.10),-.80),(X_(4.10),.80)],.70,.725,GB)   # seuil sombre
    prism_z('lift',[(X_(rd_(y)-.006),y) for y in np.linspace(-.52,.52,9)]+[(X_(4.25),.52),(X_(4.25),-.52)],.40,.52,GM)
    for sd in(1,-1):
        box('lift',.02,.09,.04,(X_(rd_(.34))-.008,sd*.34,.50),GB,.006,seg=1)
        lens_rect('tl',X_(rd_(.80))-.004,sd*.80,.53,.02,.13,.012,m['LT'],-1,None,.003,.0)
        o=lens_rect('tl',X_(rd_(.72))-.006,sd*.70,.53,.012,.12,.03,m['LT'],-1,None,.003,.0);o.rotation_euler=(0,0,sd*math.radians(-35))
    for y in(-.42,-.15,.15,.42):cyl('bumpr',.011,.012,(X_(rd_(y))+.004,y,.62),(0,math.pi/2,0),GB,10)   # capteurs
    # --- flancs : rétroviseurs sombres sur les portes, poignées, barres de toit, antenne fouet
    for sd in(1,-1):
        yb=rside(S,X_(1.58),1.22,sd) or HW*.97;mirror_unit(S,m,X_(1.62),yb,1.25,sd,FL,1.25,.03)
    handles_all(S,m,[X_(2.22)],.99,PA,ln=.20)
    for sd in(1,-1):
        y=rside(S,X_(3.24),1.29,sd)
        if y:box('hdl',.025,.016,.08,(X_(3.24),sd*(y+.012),1.29),GM,.006,seg=1)
    roof_rail(S,m,X_(3.66),X_(1.82),.56,TR,r=.018,lift=.040)
    z=rtop(S,X_(3.92),0)
    if z:
        cyl('ant',.018,.03,(X_(3.92),0,z+.01),(0,0,0),TR,12);rod('ant',(X_(3.92),0,z+.02),(X_(4.20),0,z+.38),.005,TR,6)
    wipers(S,m,2,X_(1.42),.50)
MUP={   # pièces du plan coté (dimensions.com) : (vue, genre, contours) ; profil (x,z), face et arrière (u,z) en coordonnée d'écran, dessus (x,y), en m
 'hl':('front','center',[[(-0.4768,0.6806),(-0.5169,0.6641),(-0.5294,0.6635),(-0.5339,0.6581),(-0.5806,0.6464),(-0.6219,0.6425),(-0.6806,0.6425),(-0.7594,0.6476),(-0.8044,0.6539),(-0.8544,0.6654),(-0.8781,0.6742),(-0.8872,0.6794),(-0.8999,0.6906),(-0.9072,0.7031),(-0.9146,0.7231),(-0.9211,0.7606),(-0.9237,0.7906),(-0.9221,0.8081),(-0.9194,0.8115),(-0.9106,0.8158),(-0.8956,0.8186),(-0.8356,0.8174),(-0.7644,0.8061),(-0.6781,0.7846),(-0.6181,0.7646),(-0.5769,0.7458),(-0.5106,0.7071),(-0.4771,0.6831)],[(0.4843,0.6806),(0.4853,0.6844),(0.5156,0.7059),(0.5856,0.7465),(0.6344,0.7683),(0.6981,0.7884),(0.7594,0.8036),(0.8056,0.8124),(0.8431,0.8174),(0.9031,0.8186),(0.9186,0.8156),(0.9269,0.8112),(0.9299,0.8069),(0.9300,0.7769),(0.9261,0.7456),(0.9209,0.7194),(0.9147,0.7031),(0.9069,0.6903),(0.8997,0.6831),(0.8856,0.6747),(0.8619,0.6654),(0.8119,0.6539),(0.7531,0.6464),(0.6881,0.6425),(0.6294,0.6425),(0.5969,0.6451),(0.5681,0.6504),(0.5419,0.6579),(0.5369,0.6635),(0.5231,0.6642)]]),
 'band':('front','center',[[(0.4070,0.6369),(0.4019,0.6350),(0.1331,0.6350),(0.0919,0.6324),(0.0781,0.6296),(0.0569,0.6196),(0.0456,0.6112),(0.0031,0.5703),(-0.0150,0.5894),(-0.0481,0.6184),(-0.0706,0.6296),(-0.0844,0.6324),(-0.1244,0.6350),(-0.3969,0.6350),(-0.4008,0.6369),(-0.3944,0.6409),(-0.3506,0.6524),(-0.2806,0.6636),(-0.2306,0.6675),(-0.1044,0.6712),(0.1131,0.6712),(0.2556,0.6662),(0.2969,0.6624),(0.3369,0.6561),(0.3869,0.6446),(0.4031,0.6396)]]),
 'wscr':('front','center',[[(0.6812,1.0494),(0.6784,1.0344),(0.6734,1.0231),(0.6681,1.0163),(0.6594,1.0091),(0.6469,1.0029),(0.6369,1.0001),(0.6006,0.9963),(-0.0381,1.0000),(-0.0494,0.9988),(-0.5844,0.9963),(-0.6144,0.9976),(-0.6306,1.0001),(-0.6535,1.0094),(-0.6649,1.0194),(-0.6696,1.0281),(-0.6749,1.0481),(-0.6750,1.0631),(-0.6709,1.0881),(-0.6534,1.1506),(-0.6184,1.2506),(-0.6024,1.2794),(-0.5896,1.2894),(-0.5794,1.2934),(-0.5206,1.2987),(-0.3494,1.3075),(-0.1181,1.3162),(-0.0956,1.3133),(-0.0556,1.2916),(-0.0356,1.2851),(0.0406,1.2850),(0.0599,1.2906),(0.1031,1.3134),(0.1256,1.3162),(0.1444,1.3162),(0.5269,1.2987),(0.5756,1.2949),(0.5944,1.2903),(0.6044,1.2837),(0.6134,1.2731),(0.6246,1.2506),(0.6509,1.1781),(0.6709,1.1131),(0.6799,1.0744)]]),
 'bumF':('front','center',[[(0.9373,0.2144),(0.9244,0.2008),(-0.9231,0.2002),(-0.9373,0.2144),(-0.9377,0.2256),(-0.9400,0.2306),(-0.9402,0.2506),(-0.9425,0.2556),(-0.9425,0.2794),(-0.9450,0.2856),(-0.9450,0.3219),(-0.9475,0.3281),(-0.9475,0.3644),(-0.9500,0.3719),(-0.9499,0.6206),(-0.9481,0.6224),(-0.9381,0.6166),(-0.8944,0.6076),(-0.8056,0.5939),(-0.6731,0.5789),(-0.6381,0.5763),(-0.6019,0.5763),(-0.5644,0.5801),(-0.5094,0.5916),(-0.4506,0.6129),(-0.4094,0.6336),(-0.0969,0.6312),(-0.0706,0.6271),(-0.0481,0.6159),(-0.0225,0.5944),(0.0031,0.5674),(0.0363,0.6006),(0.0531,0.6146),(0.0781,0.6271),(0.1044,0.6312),(0.4144,0.6336),(0.4644,0.6091),(0.5069,0.5941),(0.5544,0.5826),(0.6056,0.5763),(0.6644,0.5776),(0.7719,0.5889),(0.8931,0.6064),(0.9481,0.6187),(0.9500,0.6144),(0.9500,0.3706),(0.9475,0.3644),(0.9450,0.2856),(0.9425,0.2794),(0.9425,0.2556),(0.9402,0.2506),(0.9400,0.2306),(0.9377,0.2256)]]),
 'tl':('rear','center',[[(-0.4650,0.7819),(-0.4669,0.7776),(-0.4719,0.7763),(-0.8931,0.7763),(-0.9181,0.7789),(-0.9294,0.7829),(-0.9336,0.7906),(-0.9337,0.8019),(-0.9296,0.8231),(-0.9128,0.8681),(-0.8959,0.8981),(-0.8806,0.9169),(-0.8631,0.9290),(-0.8431,0.9359),(-0.8331,0.9375),(-0.8269,0.9351),(-0.8044,0.9411),(-0.7769,0.9412),(-0.5806,0.9274),(-0.5444,0.9224),(-0.5206,0.9147),(-0.5106,0.9075),(-0.5041,0.8981),(-0.5001,0.8894),(-0.5011,0.8844),(-0.5331,0.8824),(-0.5681,0.8774),(-0.6181,0.8659),(-0.6356,0.8596),(-0.6544,0.8496),(-0.6719,0.8350),(-0.6757,0.8269),(-0.6681,0.8239),(-0.6456,0.8225),(-0.4806,0.8223),(-0.4766,0.8169),(-0.4654,0.7869)],[(0.9487,0.8056),(0.9486,0.7894),(0.9447,0.7831),(0.9344,0.7789),(0.9081,0.7763),(0.4881,0.7763),(0.4831,0.7773),(0.4813,0.7806),(0.4841,0.7956),(0.4935,0.8194),(0.4969,0.8224),(0.6619,0.8225),(0.6844,0.8239),(0.6920,0.8269),(0.6899,0.8331),(0.6731,0.8484),(0.6619,0.8553),(0.6381,0.8646),(0.5944,0.8761),(0.5181,0.8848),(0.5164,0.8894),(0.5204,0.8981),(0.5276,0.9081),(0.5344,0.9134),(0.5481,0.9196),(0.5856,0.9261),(0.7681,0.9400),(0.8194,0.9412),(0.8419,0.9354),(0.8519,0.9374),(0.8769,0.9296),(0.8922,0.9206),(0.9046,0.9081),(0.9278,0.8694),(0.9434,0.8294)]]),
 'spoil':('rear','center',[[(0.6399,1.0181),(0.6360,1.0131),(0.6281,1.0091),(0.6106,1.0063),(0.5194,1.0189),(0.4294,1.0336),(0.3581,1.0411),(0.2231,1.0487),(0.1156,1.0512),(-0.0944,1.0512),(-0.2031,1.0487),(-0.3044,1.0437),(-0.4219,1.0324),(-0.5931,1.0063),(-0.6119,1.0091),(-0.6206,1.0138),(-0.6236,1.0194),(-0.6194,1.0246),(-0.6044,1.0309),(-0.5506,1.0436),(-0.4606,1.0586),(-0.3619,1.0711),(-0.2919,1.0775),(-0.2031,1.0825),(0.0131,1.0862),(0.2194,1.0825),(0.2906,1.0787),(0.3781,1.0711),(0.4844,1.0574),(0.5856,1.0399),(0.6306,1.0271),(0.6375,1.0231)]]),
 'rglass':('rear','center',[[(0.5250,1.2006),(0.5221,1.1806),(0.5109,1.1456),(0.4959,1.1169),(0.4875,1.1069),(0.4744,1.0954),(0.4619,1.0891),(0.4469,1.0851),(0.3119,1.0775),(0.2694,1.0812),(0.1806,1.0850),(0.0031,1.0875),(-0.1631,1.0850),(-0.2519,1.0812),(-0.2969,1.0775),(-0.3194,1.0800),(-0.4219,1.0839),(-0.4419,1.0879),(-0.4581,1.0954),(-0.4749,1.1106),(-0.4846,1.1244),(-0.4909,1.1369),(-0.5059,1.1806),(-0.5087,1.2094),(-0.5058,1.2256),(-0.5027,1.2319),(-0.4947,1.2394),(-0.4719,1.2508),(-0.4394,1.2596),(-0.3956,1.2674),(-0.2894,1.2799),(-0.1869,1.2875),(-0.1006,1.2912),(0.0469,1.2925),(0.1531,1.2900),(0.2769,1.2824),(0.3656,1.2736),(0.4481,1.2611),(0.4881,1.2508),(0.5119,1.2387),(0.5181,1.2331),(0.5221,1.2256),(0.5249,1.2119)]]),
 'diff':('rear','center',[[(0.8150,0.2019),(0.8127,0.1919),(0.8081,0.1900),(0.6981,0.1902),(0.6965,0.1919),(0.6953,0.2056),(0.6919,0.2099),(0.6869,0.2124),(0.6819,0.2103),(0.6781,0.2059),(0.6773,0.1919),(0.6731,0.1900),(0.4606,0.1900),(0.4494,0.1974),(0.4369,0.1900),(0.2194,0.1900),(0.2081,0.1974),(0.1944,0.1900),(-0.1794,0.1900),(-0.1919,0.1974),(-0.2009,0.1906),(-0.4219,0.1900),(-0.4331,0.1974),(-0.4456,0.1900),(-0.6569,0.1900),(-0.6610,0.1919),(-0.6629,0.2069),(-0.6669,0.2109),(-0.6719,0.2124),(-0.6759,0.2106),(-0.6795,0.2056),(-0.6802,0.1919),(-0.6819,0.1902),(-0.7956,0.1905),(-0.7975,0.1931),(-0.8000,0.2106),(-0.7949,0.2469),(-0.7846,0.2831),(-0.7681,0.3122),(-0.7575,0.3244),(-0.7519,0.3273),(-0.7487,0.3331),(-0.7194,0.3534),(-0.7019,0.3608),(-0.6731,0.3686),(-0.6344,0.3749),(-0.5769,0.3800),(-0.4906,0.3825),(0.5069,0.3825),(0.5919,0.3800),(0.6494,0.3749),(0.6756,0.3711),(0.7094,0.3634),(0.7394,0.3509),(0.7631,0.3337),(0.7673,0.3269),(0.7731,0.3247),(0.7881,0.3060),(0.7958,0.2931),(0.8046,0.2706),(0.8111,0.2444),(0.8149,0.2206)]]),
 'bumR':('rear','center',[[(0.9473,0.2019),(0.9369,0.1908),(0.6994,0.1900),(0.6965,0.1919),(0.6946,0.2069),(0.6906,0.2109),(0.6856,0.2124),(0.6780,0.2056),(0.6773,0.1919),(0.6731,0.1900),(0.4606,0.1900),(0.4494,0.1974),(0.4369,0.1900),(0.2194,0.1900),(0.2081,0.1974),(0.1944,0.1900),(-0.1794,0.1900),(-0.1919,0.1974),(-0.2009,0.1906),(-0.4219,0.1900),(-0.4331,0.1974),(-0.4456,0.1900),(-0.6569,0.1900),(-0.6610,0.1919),(-0.6629,0.2069),(-0.6669,0.2109),(-0.6719,0.2124),(-0.6759,0.2106),(-0.6795,0.2056),(-0.6802,0.1919),(-0.6831,0.1900),(-0.9306,0.1901),(-0.9381,0.1957),(-0.9470,0.2069),(-0.9500,0.2181),(-0.9502,0.2331),(-0.9525,0.2381),(-0.9525,0.2544),(-0.9550,0.2606),(-0.9550,0.2844),(-0.9575,0.2906),(-0.9575,0.3169),(-0.9600,0.3231),(-0.9600,0.3494),(-0.9625,0.3556),(-0.9625,0.3794),(-0.9650,0.3856),(-0.9650,0.4069),(-0.9675,0.4131),(-0.9700,0.4594),(-0.9725,0.4656),(-0.9725,0.4869),(-0.9750,0.4931),(-0.9749,0.5806),(-0.9731,0.5832),(-0.9469,0.5921),(-0.9069,0.6011),(-0.8881,0.6036),(-0.7106,0.6037),(-0.7069,0.6029),(-0.6937,0.5831),(-0.6769,0.5691),(-0.6606,0.5617),(-0.6331,0.5563),(0.6469,0.5563),(0.6756,0.5616),(0.6944,0.5704),(0.7087,0.5819),(0.7217,0.6019),(0.7244,0.6036),(0.9031,0.6037),(0.9356,0.5986),(0.9731,0.5886),(0.9750,0.5856),(0.9750,0.4931),(0.9725,0.4869),(0.9700,0.4381),(0.9677,0.4331),(0.9675,0.4131),(0.9650,0.4069),(0.9650,0.3856),(0.9625,0.3794),(0.9625,0.3556),(0.9600,0.3494),(0.9600,0.3231),(0.9575,0.3169),(0.9575,0.2906),(0.9550,0.2844),(0.9550,0.2606),(0.9527,0.2556),(0.9525,0.2381),(0.9502,0.2331),(0.9500,0.2181),(0.9477,0.2131)]]),
 'roofg':('top','center',[[(-0.6919,-0.5015),(-0.7006,-0.5037),(-0.7569,-0.5037),(-0.8181,-0.5000),(-0.9544,-0.4886),(-1.0731,-0.4749),(-1.1144,-0.4674),(-1.1356,-0.4609),(-1.1431,-0.4562),(-1.1524,-0.4469),(-1.1594,-0.4336),(-1.1650,-0.4044),(-1.1650,0.4019),(-1.1609,0.4256),(-1.1534,0.4419),(-1.1460,0.4506),(-1.1311,0.4594),(-1.0906,0.4686),(-1.0181,0.4786),(-0.9306,0.4874),(-0.7856,0.4987),(-0.7331,0.5012),(-0.6981,0.4999),(-0.6844,0.4946),(-0.6767,0.4856),(-0.6739,0.4769),(-0.6725,0.4606),(-0.6713,0.3819),(-0.6700,-0.0294),(-0.6712,-0.0394),(-0.6713,-0.3869),(-0.6739,-0.4806),(-0.6767,-0.4894),(-0.6813,-0.4956)],[(-0.0369,-0.4565),(-0.0619,-0.4659),(-0.0944,-0.4712),(-0.4169,-0.4712),(-0.4444,-0.4699),(-0.4694,-0.4659),(-0.4781,-0.4612),(-0.4834,-0.4531),(-0.4874,-0.4406),(-0.4900,-0.4219),(-0.4900,0.4169),(-0.4846,0.4469),(-0.4799,0.4556),(-0.4719,0.4620),(-0.4331,0.4675),(-0.0881,0.4674),(-0.0594,0.4621),(-0.0306,0.4496),(-0.0119,0.4347),(0.0047,0.4106),(0.0108,0.3969),(0.0186,0.3669),(0.0411,0.2081),(0.0450,0.1656),(0.0475,0.0931),(0.0475,-0.0981),(0.0450,-0.1681),(0.0374,-0.2394),(0.0159,-0.3831),(0.0059,-0.4119),(-0.0044,-0.4285),(-0.0194,-0.4449)]]),
 'skirt':('side','side',[[(-1.0250,0.1731),(-1.0250,0.2419),(-1.0239,0.2444),(0.9056,0.2262),(0.9144,0.2250),(1.0306,0.2250),(1.0381,0.2238),(1.1231,0.2237),(1.1256,0.2227),(1.1259,0.2006),(1.1119,0.1704),(1.0569,0.1563),(-0.8431,0.1562),(-1.0056,0.1538),(-1.0112,0.1556),(-1.0237,0.1694)]]),
 'gl1':('side','side',[[(0.5258,1.1169),(0.5244,1.1152),(0.5019,1.1108),(0.4906,1.1059),(0.4769,1.0956),(0.4678,1.0831),(0.4591,1.0606),(0.4551,1.0331),(0.4564,1.0081),(0.4622,0.9881),(0.4594,0.9863),(0.3831,0.9863),(0.1806,0.9913),(-0.1306,1.0050),(-0.2081,1.0101),(-0.2107,1.0119),(-0.3297,1.3581),(-0.3269,1.3600),(-0.3106,1.3600),(-0.2419,1.3549),(-0.1306,1.3411),(-0.0406,1.3236),(0.0306,1.3059),(0.1444,1.2721),(0.2506,1.2359),(0.3281,1.2071),(0.4281,1.1658),(0.5094,1.1272)]]),
 'gl2':('side','side',[[(-0.3753,1.0219),(-0.3781,1.0200),(-0.3906,1.0200),(-0.5994,1.0351),(-0.8056,1.0539),(-1.0469,1.0826),(-1.1256,1.0939),(-1.1292,1.0956),(-1.1299,1.0981),(-1.0081,1.3070),(-0.8319,1.3311),(-0.6806,1.3474),(-0.5306,1.3587),(-0.4431,1.3612),(-0.4402,1.3594)]]),
 'gl3':('side','side',[[(-1.0116,1.3044),(-1.1254,1.1069),(-1.1331,1.0964),(-1.1519,1.0976),(-1.2394,1.1114),(-1.3331,1.1289),(-1.3656,1.1366),(-1.4106,1.1528),(-1.4244,1.1613),(-1.4333,1.1719),(-1.4336,1.1819),(-1.4309,1.1931),(-1.4246,1.2056),(-1.4206,1.2099),(-1.3956,1.2245),(-1.3594,1.2371),(-1.2869,1.2561),(-1.1719,1.2799),(-1.0144,1.3062)]]),
 'hdl1':('side','side',[[(0.0861,0.8569),(0.0831,0.8529),(0.0744,0.8501),(0.0531,0.8500),(-0.0456,0.8550),(-0.0794,0.8589),(-0.0969,0.8653),(-0.1172,0.8781),(-0.1294,0.8903),(-0.1311,0.8969),(-0.1294,0.8995),(-0.1244,0.9011),(-0.0981,0.9012),(-0.0081,0.8975),(0.0406,0.8924),(0.0569,0.8884),(0.0681,0.8824),(0.0821,0.8669),(0.0858,0.8606)]]),
 'hdl2':('side','side',[[(-0.9676,0.9181),(-0.9704,0.9144),(-0.9756,0.9126),(-1.0131,0.9125),(-1.0506,0.9150),(-1.0881,0.9150),(-1.1344,0.9189),(-1.1456,0.9217),(-1.1747,0.9406),(-1.1834,0.9494),(-1.1849,0.9569),(-1.1831,0.9595),(-1.1756,0.9611),(-1.0769,0.9600),(-1.0156,0.9549),(-0.9956,0.9496),(-0.9890,0.9456),(-0.9756,0.9319)]]),
}
MUL={   # lignes intérieures du plan coté (dimensions.com), hors pièces : joints de panneaux et filets ; profil (x,z), dessus (x,y), face et arrière (u,z) en coordonnée d'écran, en m
 'doorb':('side',[(-0.2350,0.2384),(-0.2327,0.8289),(-0.2335,0.8633),(-0.2369,0.9038),(-0.2401,0.9236),(-0.2449,0.9454),(-0.2497,0.9629),(-0.2572,0.9850),(-0.2633,1.0000)]),
 'doorr':('side',[(-0.7848,0.2439),(-1.1809,0.7412),(-1.2285,0.8027),(-1.2654,0.8524),(-1.3067,0.9108),(-1.3269,0.9417),(-1.3403,0.9640),(-1.3465,0.9756),(-1.3539,0.9926)]),
 'quarter':('side',[(-2.4251,0.6856),(-2.1627,0.6618),(-1.7681,0.6293)]),
 'nosecut':('side',[(2.0163,0.4419),(2.1163,0.4279),(2.2118,0.4135),(2.2546,0.4054),(2.2768,0.4001),(2.2962,0.3945),(2.3155,0.3874),(2.3282,0.3814),(2.3364,0.3755),(2.3456,0.3668),(2.3538,0.3575),(2.3620,0.3467),(2.3738,0.3274),(2.3853,0.3037),(2.3877,0.3003),(2.3922,0.2970),(2.3967,0.2955),(2.4003,0.2955),(2.4499,0.3006),(2.4551,0.3032),(2.4590,0.3071),(2.4617,0.3124),(2.4617,0.3188),(2.4521,0.3651),(2.4487,0.3884),(2.4472,0.4040),(2.4458,0.4327),(2.4456,0.4514),(2.4462,0.4699),(2.4476,0.4874),(2.4498,0.5040),(2.4541,0.5248),(2.4630,0.5580),(2.4649,0.5708),(2.4649,0.5805),(2.4610,0.5876),(2.4549,0.5930),(2.4416,0.6017),(2.4225,0.6118)]),
 'hood':('top',[(0.7104,0.9134),(0.7274,0.8935),(0.7434,0.8760),(0.7659,0.8543),(0.7781,0.8442),(0.7897,0.8358),(0.8036,0.8278),(0.8152,0.8232),(0.9371,0.7936),(0.9717,0.7860),(1.0356,0.7733),(1.0920,0.7640),(1.3902,0.7203),(1.5264,0.6985),(1.6081,0.6835),(1.6462,0.6759),(1.7338,0.6562),(1.7872,0.6421),(1.8639,0.6186),(1.9046,0.6049),(1.9909,0.5737),(2.0813,0.5384),(2.1417,0.5130),(2.1943,0.4892),(2.2391,0.4669),(2.2759,0.4464),(2.3053,0.4273),(2.3307,0.4083),(2.3422,0.3988),(2.3599,0.3828),(2.3755,0.3666),(2.3940,0.3437),(2.4048,0.3271),(2.4195,0.2995),(2.4303,0.2741),(2.4380,0.2513),(2.4461,0.2196),(2.4507,0.1936),(2.4543,0.1622),(2.4578,0.1117),(2.4594,0.0671),(2.4603,-0.0012),(2.4594,-0.0693),(2.4578,-0.1139),(2.4543,-0.1645),(2.4507,-0.1958),(2.4461,-0.2218),(2.4380,-0.2536),(2.4303,-0.2764),(2.4195,-0.3018),(2.4048,-0.3293),(2.3916,-0.3492),(2.3726,-0.3721),(2.3565,-0.3882),(2.3422,-0.4010),(2.3266,-0.4138),(2.2962,-0.4358),(2.2703,-0.4520),(2.2391,-0.4693),(2.1943,-0.4914),(2.1417,-0.5153),(2.0813,-0.5406),(1.9909,-0.5760),(1.9470,-0.5923),(1.9046,-0.6072),(1.8440,-0.6272),(1.7872,-0.6443),(1.7338,-0.6585),(1.6824,-0.6704),(1.6081,-0.6857),(1.5682,-0.6933),(1.4828,-0.7081),(1.3902,-0.7225),(1.0786,-0.7683),(1.0356,-0.7756),(0.9717,-0.7882),(0.9006,-0.8043),(0.8158,-0.8253),(0.8059,-0.8290),(0.7961,-0.8341),(0.7848,-0.8414),(0.7712,-0.8520),(0.7549,-0.8667),(0.7315,-0.8911),(0.7104,-0.9156)]),
 'hatch':('rear',[(0.6965,1.2006),(0.7057,1.1394),(0.7154,1.0918),(0.7192,1.0783),(0.7226,1.0692),(0.7372,1.0391),(0.7487,1.0104),(0.7529,0.9949),(0.7555,0.9778),(0.7576,0.9459),(0.7575,0.9015),(0.7542,0.8218),(0.7485,0.7402),(0.7430,0.6917),(0.7352,0.6497),(0.7293,0.6274),(0.7238,0.6106),(0.7201,0.6013),(0.7151,0.5923),(0.7096,0.5849),(0.7015,0.5768),(0.6920,0.5701),(0.6841,0.5661),(0.6732,0.5621),(0.6628,0.5596),(0.6516,0.5580),(0.6353,0.5572),(-0.6207,0.5572),(-0.6371,0.5580),(-0.6483,0.5596),(-0.6603,0.5626),(-0.6726,0.5675),(-0.6821,0.5731),(-0.6904,0.5799),(-0.6993,0.5903),(-0.7042,0.5984),(-0.7082,0.6075),(-0.7127,0.6205),(-0.7216,0.6536),(-0.7285,0.6917),(-0.7340,0.7402),(-0.7396,0.8218),(-0.7417,0.8619),(-0.7433,0.9111),(-0.7433,0.9378),(-0.7424,0.9611),(-0.7406,0.9809),(-0.7379,0.9974),(-0.7349,1.0085),(-0.7286,1.0251),(-0.7197,1.0458),(-0.7085,1.0682),(-0.7043,1.0796),(-0.7018,1.0885),(-0.6966,1.1109),(-0.6913,1.1394),(-0.6821,1.2006)]),
 'plate':('rear',[(0.4947,0.8250),(0.4623,0.7449),(0.4439,0.7035),(0.4357,0.6864),(0.4228,0.6622),(0.4175,0.6540),(0.4115,0.6472),(0.4020,0.6395),(0.3904,0.6328),(0.3759,0.6268),(0.3626,0.6229),(0.3426,0.6189),(0.3229,0.6166),(0.2846,0.6150),(-0.2701,0.6150),(-0.3024,0.6161),(-0.3199,0.6178),(-0.3360,0.6203),(-0.3527,0.6241),(-0.3723,0.6311),(-0.3867,0.6389),(-0.3976,0.6478),(-0.4058,0.6580),(-0.4173,0.6788),(-0.4383,0.7230),(-0.4579,0.7692),(-0.4803,0.8250)]),
 'rbump':('rear',[(0.9729,0.4388),(0.9486,0.4459),(0.9176,0.4520),(0.8801,0.4572),(0.8360,0.4615),(0.7853,0.4648),(0.7279,0.4672),(0.6640,0.4686),(0.5936,0.4690),(-0.6496,0.4686),(-0.7135,0.4672),(-0.7970,0.4633),(-0.8444,0.4594),(-0.8757,0.4560),(-0.9115,0.4506),(-0.9341,0.4459),(-0.9585,0.4388)]),
 'fbump':('front',[(0.6043,0.4690),(0.4574,0.4575),(0.3831,0.4529),(0.3081,0.4493),(0.2325,0.4464),(0.1563,0.4443),(0.0795,0.4431),(0.0020,0.4427),(-0.0753,0.4431),(-0.1521,0.4443),(-0.2284,0.4464),(-0.3040,0.4493),(-0.3789,0.4529),(-0.4533,0.4575),(-0.6002,0.4690)]),
 'gril_t':('front',[(0.5503,0.3623),(0.4604,0.3515),(0.3789,0.3439),(0.3062,0.3394),(0.2730,0.3382),(-0.2379,0.3379),(-0.2852,0.3387),(-0.3374,0.3412),(-0.4144,0.3474),(-0.4562,0.3515),(-0.5461,0.3623)]),
 'gril_b':('front',[(-0.8800,0.2290),(0.8800,0.2290)]),
 'gril_l':('front',[(-0.4280,0.2287),(-0.4167,0.3475)]),
 'gril_r':('front',[(0.4321,0.2287),(0.4209,0.3475)]),
 'sin_l':('front',[(-0.5812,0.3068),(-0.5597,0.2749),(-0.5518,0.2646),(-0.5450,0.2574),(-0.5335,0.2480),(-0.5227,0.2409),(-0.5080,0.2330),(-0.4973,0.2287)]),
 'sin_r':('front',[(0.5854,0.3068),(0.5609,0.2709),(0.5491,0.2574),(0.5376,0.2480),(0.5269,0.2409),(0.5121,0.2330),(0.5014,0.2287)]),
 'fend_l':('front',[(-0.7758,0.8083),(-0.7848,0.8433),(-0.7941,0.8719),(-0.8023,0.8938),(-0.8189,0.9308),(-0.8278,0.9480),(-0.8399,0.9691)]),
 'fend_r':('front',[(0.7800,0.8083),(0.7890,0.8433),(0.7982,0.8719),(0.8065,0.8938),(0.8146,0.9130),(0.8230,0.9308),(0.8319,0.9480),(0.8440,0.9691)]),
}
MUP.update({
 'grill':('front','center',[[(-0.5461,0.3623),(-0.4562,0.3515),(-0.4144,0.3474),(-0.3374,0.3412),(-0.2852,0.3387),(-0.2379,0.3379),(0.2730,0.3382),(0.3062,0.3394),(0.3789,0.3439),(0.4604,0.3515),(0.5503,0.3623),(0.5854,0.3068),(0.5609,0.2709),(0.5491,0.2574),(0.5376,0.2480),(0.5269,0.2409),(0.5121,0.2330),(0.5014,0.2287),(-0.4973,0.2287),(-0.4973,0.2287),(-0.5080,0.2330),(-0.5227,0.2409),(-0.5335,0.2480),(-0.5450,0.2574),(-0.5518,0.2646),(-0.5597,0.2749),(-0.5812,0.3068)]]),
 'mk':('side','side',[[(1.0531,0.7760),(1.0510,0.7775),(1.0491,0.7803),(1.0484,0.7850),(1.0491,0.7873),(1.0508,0.7898),(1.0560,0.7927),(1.1890,0.7890),(1.1915,0.7882),(1.1940,0.7865),(1.1961,0.7835),(1.1968,0.7813),(1.1960,0.7765),(1.1943,0.7740),(1.1488,0.7287),(1.1440,0.7263),(1.1393,0.7270)]]),
 'bar':('rear','center',[[(0.0072,0.8953),(-0.2080,0.8941),(-0.3065,0.8925),(-0.4298,0.8886),(-0.4875,0.8855),(-0.5345,0.8816),(-0.5591,0.8788),(-0.5843,0.8747),(-0.6094,0.8686),(-0.6322,0.8613),(-0.6462,0.8554),(-0.6580,0.8480),(-0.6730,0.8345),(-0.6760,0.8307),(-0.6769,0.8279),(-0.6756,0.8268),(-0.6693,0.8253),(-0.6425,0.8243),(0.6575,0.8243),(0.6852,0.8254),(0.6902,0.8267),(0.6919,0.8281),(0.6909,0.8311),(0.6881,0.8346),(0.6718,0.8491),(0.6612,0.8556),(0.6473,0.8615),(0.6245,0.8688),(0.5994,0.8749),(0.5742,0.8790),(0.5496,0.8818),(0.5026,0.8857),(0.4449,0.8888),(0.3270,0.8925),(0.2231,0.8943)]]),
})
SLATS=[(-0.5228, 0.5269, 0.2507),(-0.5377, 0.5413, 0.2645),(-0.548, 0.552, 0.2784),(-0.5574, 0.5614, 0.2922),(-0.5667, 0.5709, 0.3061),(-0.5589, 0.5631, 0.3199)]
def mu_lines(S,m,LD=None,SLS=None,OFFX=None):
    """joints de panneaux du plan coté (MUL) : rubans conformes à la caisse (cseam), largeur constante dans le plan tangent ; lamelles de la calandre basse"""
    L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);SL=M('grilleslat',(.05,.05,.055),.2,.4);OFF={'nosecut':.0045,'fbump':.0045,'gril_t':.0045,'gril_b':.0045,'gril_l':.0045,'gril_r':.0045,'sin_l':.0045,'sin_r':.0045,'rbump':.0045} if OFFX is None else OFFX   # sous un patch de pare-chocs (décollé de 3 mm) : ruban plus haut
    def tag(k,f):
        n0=set(bpy.data.objects.keys());f()
        for n in set(bpy.data.objects.keys())-n0:bpy.data.objects[n]['lid']=k
    for k,(view,P) in (LD or MUL).items():
        if view=='side':
            for sd in(1,-1):tag(k,lambda:cseam(S,[(L/2-a,b) for a,b in P],'side',.005,GB,OFF.get(k,.0025),.02,'seam',False,None,sd))
        elif view=='top':tag(k,lambda:cseam(S,[(L/2-a,b) for a,b in P],'top',.006,GB,OFF.get(k,.0025),.02,'seam',False,None,1))
        else:
            fw=1 if view=='front' else -1
            tag(k,lambda:cseam(S,[((a if fw>0 else -a),b) for a,b in P],'face',.005,GB,OFF.get(k,.0025),.02,'seam',False,None,1,fw))
    for i,(a,b,z) in enumerate(SLATS if SLS is None else SLS):tag('slat%d'%i,lambda:cseam(S,[(a,z),(b,z)],'face',.006,SL,.009,.02,'bar',False,None,1,1))
def _mu_hit(S,view,sd,a,b,proud):
    """appui de la caisse sous (a,b) vu de profil (a=x, b=z ; lancer le long de y) ou de dessus (a=x, b=y ; le long de z), décollé de proud le long du lancer : l'empreinte vue reste exacte"""
    body=S['body']
    if view=='side':
        hit,loc,nor,i=body.ray_cast(Vector((a,sd*9,b)),Vector((0,-sd,0)))
        return (loc.x,loc.y+sd*proud/max(abs(nor.y),.3),loc.z) if hit else None
    hit,loc,nor,i=body.ray_cast(Vector((a,b,9)),Vector((0,0,-1)))
    return (loc.x,loc.y,loc.z+proud/max(abs(nor.z),.3)) if hit else None
def _mu_sheet(S,name,mat,view,P,proud,h,sides):
    out=[];ax=1 if view=='side' else 2
    for sd in sides:
        P2,T=_ytri(P,h);V=[];ok=[]
        for a,b in P2:
            v=_mu_hit(S,view,sd,a,b,proud);ok.append(v is not None);V.append(v or (0,0,0))
        F=[]
        for t in T:
            if not all(ok[i] for i in t):continue
            q,r,u=[Vector(V[i]) for i in t[:3]];n=(r-q).cross(u-q);F.append(tuple(t if n[ax]*(sd if view=='side' else 1)>0 else t[::-1]))
        if F:out.append(mesh_from(name,V,F,[mat],None,True))
    return out
def _mu_uv(o,view):
    me=o.data;uvl=me.uv_layers.new();A=np.array([v.co[:] for v in me.vertices]);c=[0,2] if view=='side' else [1,2] if view in('front','rear') else [0,1]
    lo=A[:,c].min(0);sp=np.maximum(A[:,c].max(0)-lo,1e-6)
    for p in me.polygons:
        for li in p.loop_indices:uvl.data[li].uv=tuple((A[me.loops[li].vertex_index][c]-lo)/sp)
def _mu_slope(S,fw,pr):
    """verre posé derrière un plateau (malle) : au-dessous de l'arête où la caisse saute du panneau arrière à la pente du verre, la pente est prolongée (sous le plateau, donc cachée) au lieu de retomber sur le panneau : plus de nappe horizontale en travers du plateau"""
    body=S['body'];L=S['L'];cache={}
    def col(y):
        k=round(abs(y)/.005);
        if k not in cache:
            zs=np.arange(.95,1.40,.005);xs=[]
            for z in zs:
                hit,loc,nor,i=body.ray_cast(Vector((fw*(L/2+1.),float(k*.005),float(z))),Vector((-fw,0,0)));xs.append(loc.x if hit else np.nan)
            xs=np.array(xs);c=None
            for i in range(len(zs)-4):
                if np.isfinite(xs[i:i+4]).all() and fw*(xs[i]-xs[i+1])>.05:va=_yhit(S,fw,k*.005,float(zs[i+1]),pr)[0][0];vb=_yhit(S,fw,k*.005,float(zs[i+3]),pr)[0][0];c=(float(zs[i+1]),va,(vb-va)/(zs[i+3]-zs[i+1]));break
            cache[k]=c
        return cache[k]
    def f(y,z,x):
        c=col(y)
        return x if c is None or z>=c[0]-1e-9 else c[1]+c[2]*(z-c[0])
    return f
def mu_p(S,key,name,mat,proud=.003,h=.02,bez=None,bw=.004,xl=None,gz=0.,dmr=0.,xf=0,dk=.5,dmhit=False,D=None,gr=0.):
    """pièce du plan coté : contours relevés (MUP[key]) triangulés puis projetés sur la caisse par lancers de rayons (profil : le long de y ; face et arrière : le long de x ;
    dessus : le long de z), décollés de proud le long du lancer ; bez : joint sombre débordant de bw autour ; gr : contour de la pièce agrandi de gr (m) ; D : table de contours (défaut MUP)"""
    view,kind,polys=(D or MUP)[key];out=[];fw=1 if view=='front' else -1;XL=xl
    for P in polys:
        for mt,pr,g,nm in(((bez,proud*.5,bw,'bezel'),) if bez else ())+((mat,proud,gr,name),):
            Q=poly_grow(P,g) if g else P;ob=[]
            if view in('side','top'):ob=_mu_sheet(S,nm,mt,view,Q,pr,h,(1,-1) if view=='side' else (1,))
            else:
                pts=[(0,u if fw>0 else -u,v) for u,v in Q];dm=None
                if dmr:   # pièce à cheval sur une arête vive (becquet) : carte de profondeur lissée vers l'observateur, la pièce franchit l'arête en nappe
                    ya=min(abs(u) for u,v in Q)-.03;yb=max(abs(u) for u,v in Q)+.03;za=min(v for u,v in Q)-.03;zb=max(v for u,v in Q)+.03;dm=ymap(S,fw,max(ya,0.),yb,za,zb,dmr,.005)
                ob=ypatch(S,nm,mt,pts,proud=pr,fwd=fw,h=h,pair=(kind=='pair'),xlim=XL,nmin=gz,dm=dm,dk=dk,dmhit=dmhit,xfix=_mu_slope(S,fw,pr) if xf else None)
            if nm==name:
                for o in ob:_mu_uv(o,view);o['pid']=key;out.append(o)
        if not out:print('mu_p : contour manquant',key)
    return out
MIRF=[(1.0966,1.0298),(1.0903,1.0506),(1.0808,1.0662),(1.0493,1.0956),(0.9774,1.1176),(0.9161,1.1266),(0.9018,1.1216),(0.8868,1.0973),(0.8781,1.0544),(0.8778,1.0076),(0.8858,0.9842),(0.8977,0.9781),(0.9696,0.9722),(1.0465,0.9736),(1.066,0.9776),(1.0822,0.9899),(1.0929,1.0074)]   # contour du rétroviseur gauche en vue de face du plan coté (y,z) ; MIRR : étendues normalisées par tranche de x relevées sur les vues de dessus et de profil (x,y min,y max,z min,z max)
MIRR=[(0.455,0.9066,0.9607,0.3526,0.4923),(0.4583,0.9066,0.9607,0.25,0.6256),(0.468,0.8601,0.9765,0.1314,0.8013),(0.4836,0.666,1.0,0.0577,0.9122),(0.5043,0.4351,0.9957,0.0051,0.9731),(0.5292,0.1629,0.9751,0.0,1.0),(0.5568,0.0144,0.897,0.0019,0.9974),(0.586,0.0,0.7753,0.0038,0.9647),(0.6152,0.0,0.6373,0.0051,0.8974),(0.6428,0.0,0.5055,0.0064,0.8),(0.6677,0.0,0.3795,0.0083,0.6654),(0.6884,0.0048,0.2683,0.0256,0.5019),(0.704,0.0134,0.1735,0.1333,0.2519),(0.7137,0.0311,0.0982,0.1494,0.2282),(0.717,0.0489,0.0695,0.1494,0.2282)]
def mu_mirror(S,m,mat,sd,MF=None,MR=None,clip=False):
    """rétroviseur : coque lofée dont chaque tranche reprend le contour de face du plan, mis aux étendues y et z des vues de dessus et de profil à ce x ;
    clip=False : contour mis à l'échelle de la boîte (mu) ; clip=True : contour coupé par la boîte (intersection des trois vues, coins du plan conservés)"""
    MF=MF or MIRF;MR=MR or MIRR
    y0=min(p[0] for p in MF);y1=max(p[0] for p in MF);z0=min(p[1] for p in MF);z1=max(p[1] for p in MF);rings=[]
    for x,yl,yr,zl,zh in MR:   # étendues normalisées (0..1) rapportées à la boîte du contour de face
        ya=y0+yl*(y1-y0);yb=y0+max(yr,yl+.04)*(y1-y0);za=z0+zl*(z1-z0);zb=z0+max(zh,zl+.04)*(z1-z0)
        if clip:rings.append([(x,sd*min(max(y,ya),yb),min(max(z,za),zb)) for y,z in MF])    # intersection des trois vues : le contour de face coupé par la boîte (y,z) de la tranche
        else:rings.append([(x,sd*(ya+(y-y0)/(y1-y0)*(yb-ya)),za+(z-z0)/(z1-z0)*(zb-za)) for y,z in MF])
    return loft_rings('mir',rings,mat)
def mu_x(S,m):
    """Berline électrique liftback (2021+), sans marque ni logo : toutes les pièces sont des contours relevés sur le plan coté (MUP) puis projetés sur la caisse :
    vitres de portes et de custode sans cadre (joint noir), pare-brise et lunette, toit vitré en deux panneaux, poignées affleurantes, jupes latérales, phares,
    bandeau de nez fermé (pas de calandre), pare-chocs avant et arrière en volume, diffuseur, feux arrière, becquet de malle ; rétroviseurs au gabarit du plan"""
    mm_(m);L=S['L'];PA=m['PA'];GL=m['GL'];LH=m['LH'];LT=m['LT']
    GB=M('grillebg',(.008,.008,.008),0,.6);BK=M('bumpblk',(.025,.025,.028),0,.55)
    for sd in(1,-1):
        mu_mirror(S,m,PA,sd)
    for k in('gl1','gl2','gl3'):mu_p(S,k,'glassd',GL,.004,bez=GB,bw=.012)
    mu_p(S,'wscr','glassw',GL,.004,bez=GB,bw=.02,gz=.12)
    mu_p(S,'rglass','glassr',GL,.004,bez=GB,bw=.008,gz=.2,xf=1)
    mu_p(S,'roofg','glassr',GL,.0035,bez=GB,bw=.008)
    for k in('hdl1','hdl2'):mu_p(S,k,'hdl',PA,.004,h=.005,bez=GB,bw=.003)
    mu_p(S,'skirt','trim',BK,.005)
    mu_p(S,'hl','hl',LH,.006,bez=GB,bw=.004)
    mu_p(S,'band','bumper',PA,.003,bez=GB,bw=.003)
    mu_p(S,'bumF','bumper',PA,.003,xl=1.8,dmr=.02,dk=1.,dmhit=2)
    mu_p(S,'bumR','bumpr',PA,.003,xl=-1.75,dmr=.02,dk=1.,dmhit=2)
    mu_p(S,'diff','bumpr',BK,.006,xl=-1.75,dmr=.02,dk=1.,dmhit=2)
    mu_p(S,'tl','tl',LT,.006,bez=GB,bw=.004)
    mu_p(S,'spoil','spoiler',PA,.004,h=.005,bez=GB,bw=.003,dmr=.03)
    mu_p(S,'grill','grille',GB,.005)
    mu_p(S,'mk','mark',GB,.004)
    mu_p(S,'bar','lift',GB,.004)
    mu_lines(S,m)
MYP={   # pièces du plan coté (dimensions.com, Model Y) : (vue, genre, contours) ; profil (x,z), face et arrière (u,z) en coordonnée d'écran, dessus (x,y), en m
 'hl':('front','center',[[(-0.5254,0.7981),(-0.5306,0.7913),(-0.5381,0.7866),(-0.5756,0.7729),(-0.6144,0.7639),(-0.6344,0.7614),(-0.6694,0.7613),(-0.7019,0.7664),(-0.7281,0.7729),(-0.7844,0.7904),(-0.8119,0.8016),(-0.8274,0.8144),(-0.8371,0.8294),(-0.8433,0.8444),(-0.8462,0.8619),(-0.8461,0.8831),(-0.8421,0.9031),(-0.8296,0.9444),(-0.8209,0.9631),(-0.8137,0.9731),(-0.8044,0.9819),(-0.7931,0.9884),(-0.7831,0.9911),(-0.7581,0.9896),(-0.7306,0.9784),(-0.7069,0.9612),(-0.6938,0.9481),(-0.6712,0.9194),(-0.6522,0.9006),(-0.6419,0.8941),(-0.5919,0.8734),(-0.5828,0.8681),(-0.5790,0.8631),(-0.5719,0.8599),(-0.5256,0.8097),(-0.5238,0.8044)],[(0.5254,0.7981),(0.5238,0.8056),(0.5256,0.8110),(0.5731,0.8612),(0.5956,0.8759),(0.6306,0.8891),(0.6485,0.8981),(0.6694,0.9175),(0.6901,0.9444),(0.7081,0.9625),(0.7306,0.9784),(0.7581,0.9896),(0.7831,0.9911),(0.7931,0.9884),(0.8022,0.9831),(0.8196,0.9644),(0.8296,0.9431),(0.8421,0.9019),(0.8461,0.8806),(0.8462,0.8619),(0.8434,0.8456),(0.8346,0.8256),(0.8256,0.8125),(0.8119,0.8016),(0.7944,0.7941),(0.7281,0.7729),(0.6694,0.7613),(0.6331,0.7614),(0.5844,0.7704),(0.5419,0.7847),(0.5357,0.7881)]]),
 'wscr':('front','center',[[(0.6550,1.1706),(0.6520,1.1606),(0.6484,1.1556),(0.6406,1.1504),(0.6294,1.1475),(-0.6294,1.1475),(-0.6431,1.1516),(-0.6509,1.1581),(-0.6549,1.1681),(-0.6550,1.1881),(-0.6499,1.2244),(-0.6359,1.2881),(-0.6184,1.3594),(-0.5946,1.4419),(-0.5812,1.4669),(-0.5647,1.4806),(-0.5556,1.4859),(-0.5244,1.4949),(-0.4681,1.5036),(-0.3756,1.5136),(-0.2594,1.5236),(-0.1169,1.5312),(0.0656,1.5325),(0.2031,1.5275),(0.4006,1.5111),(0.5169,1.4961),(0.5456,1.4896),(0.5644,1.4809),(0.5781,1.4694),(0.5884,1.4556),(0.6009,1.4219),(0.6184,1.3581),(0.6461,1.2419),(0.6536,1.1981)]]),
 'fog':('front','center',[[(-0.8811,0.5456),(-0.8781,0.5534),(-0.8706,0.5561),(-0.8294,0.5536),(-0.6344,0.5249),(-0.6256,0.5220),(-0.6251,0.5156),(-0.6301,0.5056),(-0.6431,0.4954),(-0.6631,0.4866),(-0.6856,0.4801),(-0.7094,0.4814),(-0.8106,0.4937),(-0.8296,0.4906),(-0.8346,0.4856),(-0.8336,0.4756),(-0.8164,0.4131),(-0.8179,0.3944),(-0.8219,0.3917),(-0.8410,0.4031),(-0.8559,0.4194),(-0.8646,0.4369),(-0.8746,0.4719),(-0.8812,0.5194)],[(0.8811,0.5431),(0.8811,0.5231),(0.8761,0.4831),(0.8646,0.4381),(0.8571,0.4219),(0.8481,0.4100),(0.8419,0.4041),(0.8206,0.3914),(0.8181,0.3923),(0.8164,0.3994),(0.8164,0.4144),(0.8336,0.4781),(0.8333,0.4869),(0.8296,0.4906),(0.8106,0.4937),(0.7081,0.4814),(0.6856,0.4801),(0.6619,0.4867),(0.6406,0.4966),(0.6288,0.5069),(0.6239,0.5181),(0.6256,0.5224),(0.6331,0.5249),(0.8406,0.5549),(0.8719,0.5559),(0.8781,0.5522)]]),
 'intake':('front','center',[[(0.5699,0.3506),(0.5683,0.3456),(0.5649,0.3431),(0.5444,0.3389),(0.4581,0.3325),(0.2781,0.3263),(0.0756,0.3250),(0.0656,0.3238),(-0.2156,0.3250),(-0.4006,0.3300),(-0.4806,0.3338),(-0.5444,0.3389),(-0.5656,0.3429),(-0.5694,0.3455),(-0.5700,0.3494),(-0.5684,0.3569),(-0.5646,0.3631),(-0.5469,0.3825),(-0.5219,0.4037),(-0.4994,0.4196),(-0.4744,0.4328),(-0.4594,0.4383),(-0.4356,0.4424),(-0.4081,0.4437),(-0.2019,0.4437),(-0.1906,0.4425),(0.4081,0.4437),(0.4344,0.4424),(0.4519,0.4399),(0.4694,0.4346),(0.4944,0.4221),(0.5169,0.4071),(0.5581,0.3712),(0.5659,0.3606)]]),
 'lip':('front','center',[[(0.9200,0.3481),(0.9124,0.2956),(0.9034,0.2556),(0.8959,0.2356),(0.8806,0.2156),(0.8606,0.2016),(0.8381,0.1941),(0.8056,0.1901),(0.7581,0.1875),(0.7256,0.1875),(0.7069,0.1901),(0.6906,0.1942),(0.6606,0.2059),(0.6590,0.2044),(0.6585,0.1919),(0.6544,0.1900),(-0.6544,0.1900),(-0.6585,0.1919),(-0.6590,0.2031),(-0.6619,0.2050),(-0.6944,0.1929),(-0.7231,0.1876),(-0.7569,0.1875),(-0.8169,0.1914),(-0.8481,0.1967),(-0.8644,0.2041),(-0.8794,0.2156),(-0.8921,0.2319),(-0.8996,0.2469),(-0.9059,0.2681),(-0.9187,0.3444),(-0.9181,0.3476),(-0.9156,0.3479),(-0.9049,0.3331),(-0.8956,0.3238),(-0.8731,0.3117),(-0.8369,0.3064),(-0.7756,0.3025),(-0.5831,0.2975),(-0.3906,0.2975),(-0.3819,0.2963),(-0.1906,0.2962),(-0.1819,0.2950),(0.1819,0.2950),(0.1906,0.2962),(0.5844,0.2975),(0.7456,0.3013),(0.8194,0.3050),(0.8581,0.3089),(0.8794,0.3141),(0.8910,0.3206),(0.9022,0.3306),(0.9169,0.3516),(0.9194,0.3514)]]),
 'tl':('rear','center',[[(-0.8386,0.9794),(-0.8384,0.9894),(-0.8121,1.0769),(-0.8009,1.0981),(-0.7881,1.1096),(-0.7769,1.1146),(-0.7606,1.1186),(-0.7194,1.1225),(-0.5494,1.1225),(-0.5156,1.1158),(-0.4956,1.1059),(-0.4797,1.0919),(-0.4629,1.0669),(-0.4480,1.0394),(-0.4353,1.0106),(-0.4369,1.0090),(-0.4456,1.0075),(-0.5119,1.0075),(-0.5831,1.0049),(-0.5944,1.0021),(-0.6156,0.9921),(-0.6381,0.9762),(-0.6469,0.9676),(-0.6556,0.9625),(-0.8206,0.9626),(-0.8312,0.9669),(-0.8359,0.9719)],[(0.8374,0.9781),(0.8346,0.9719),(0.8300,0.9669),(0.8206,0.9626),(0.6544,0.9625),(0.6469,0.9663),(0.6194,0.9896),(0.5994,0.9996),(0.5831,1.0046),(0.5719,1.0062),(0.4456,1.0075),(0.4361,1.0094),(0.4351,1.0131),(0.4579,1.0594),(0.4781,1.0910),(0.4906,1.1034),(0.5144,1.1158),(0.5481,1.1225),(0.7194,1.1225),(0.7594,1.1186),(0.7794,1.1134),(0.7897,1.1081),(0.8009,1.0969),(0.8096,1.0806),(0.8171,1.0594),(0.8371,0.9906)]]),
 'rglass':('rear','center',[[(0.4787,1.4419),(0.4699,1.3931),(0.4584,1.3456),(0.4484,1.3206),(0.4375,1.3056),(0.4219,1.2942),(0.4069,1.2879),(0.3906,1.2839),(0.3181,1.2788),(0.2744,1.2788),(0.2181,1.2825),(0.0981,1.2862),(-0.1006,1.2862),(-0.2194,1.2825),(-0.2756,1.2788),(-0.3481,1.2800),(-0.3919,1.2839),(-0.4144,1.2904),(-0.4244,1.2954),(-0.4356,1.3031),(-0.4459,1.3144),(-0.4520,1.3256),(-0.4621,1.3556),(-0.4787,1.4369),(-0.4786,1.4481),(-0.4749,1.4556),(-0.4681,1.4609),(-0.4544,1.4636),(-0.3244,1.4786),(-0.2144,1.4886),(-0.1131,1.4950),(-0.0381,1.4975),(0.0381,1.4975),(0.1369,1.4937),(0.2144,1.4886),(0.3356,1.4774),(0.4631,1.4621),(0.4694,1.4596),(0.4756,1.4535)]]),
 'spoil':('rear','center',[[(0.3970,1.0056),(0.3956,1.0040),(0.3694,1.0001),(0.2219,0.9839),(0.1406,0.9775),(0.0556,0.9738),(-0.0606,0.9738),(-0.1781,0.9800),(-0.3194,0.9939),(-0.3969,1.0040),(-0.3983,1.0056),(-0.3956,1.0074),(-0.3681,1.0087),(-0.1869,1.0112),(0.1894,1.0112),(0.1969,1.0100),(0.3681,1.0087),(0.3944,1.0074)]]),
 'diff':('rear','center',[[(0.7661,0.2419),(0.7652,0.2394),(0.4031,0.2386),(0.3781,0.2349),(0.3531,0.2284),(0.2906,0.2054),(0.2556,0.1976),(0.2394,0.1963),(-0.2419,0.1963),(-0.2819,0.2029),(-0.3106,0.2117),(-0.3544,0.2284),(-0.3856,0.2361),(-0.4044,0.2386),(-0.7631,0.2388),(-0.7672,0.2406),(-0.7446,0.3044),(-0.7244,0.3536),(-0.6996,0.4006),(-0.6856,0.4187),(-0.6794,0.4249),(-0.6748,0.4269),(-0.6719,0.4324),(-0.6597,0.4419),(-0.6406,0.4521),(-0.6169,0.4596),(-0.5894,0.4649),(-0.5394,0.4687),(0.5394,0.4687),(0.5969,0.4636),(0.6219,0.4583),(0.6456,0.4496),(0.6681,0.4349),(0.6731,0.4273),(0.6794,0.4249),(0.6894,0.4135),(0.7046,0.3906),(0.7221,0.3569),(0.7446,0.3019)]]),
 'roofg':('top','center',[[(0.1794,-0.5485),(0.1660,-0.5619),(0.1469,-0.5721),(0.1219,-0.5774),(0.0894,-0.5787),(-0.2981,-0.5588),(-1.0231,-0.5312),(-1.0769,-0.5274),(-1.1256,-0.5211),(-1.1531,-0.5146),(-1.1722,-0.5044),(-1.1894,-0.4872),(-1.1996,-0.4681),(-1.2111,-0.4281),(-1.2224,-0.3644),(-1.2311,-0.2969),(-1.2387,-0.2031),(-1.2437,-0.0294),(-1.2412,0.1456),(-1.2362,0.2394),(-1.2311,0.2956),(-1.2211,0.3719),(-1.2121,0.4219),(-1.2009,0.4631),(-1.1934,0.4794),(-1.1869,0.4885),(-1.1744,0.5012),(-1.1656,0.5071),(-1.1519,0.5134),(-1.1381,0.5171),(-1.0856,0.5249),(-1.0169,0.5300),(-0.3194,0.5563),(0.0706,0.5762),(0.1281,0.5749),(0.1456,0.5708),(0.1660,0.5606),(0.1809,0.5444),(0.1934,0.5144),(0.2074,0.4556),(0.2199,0.3769),(0.2261,0.3206),(0.2325,0.2294),(0.2375,0.0356),(0.2350,-0.1719),(0.2261,-0.3219),(0.2199,-0.3781),(0.2074,-0.4581),(0.1946,-0.5119),(0.1871,-0.5331)]]),
 'gl1':('side','side',[[(0.6760,1.2094),(0.6744,1.2077),(0.6531,1.2061),(0.6369,1.2009),(0.6269,1.1949),(0.6166,1.1844),(0.6092,1.1694),(0.6064,1.1569),(0.6063,1.1206),(0.6099,1.0994),(0.6069,1.0963),(0.4631,1.1025),(-0.1931,1.1405),(-0.2071,1.1794),(-0.3222,1.5331),(-0.3194,1.5350),(-0.2756,1.5350),(-0.1969,1.5312),(-0.1356,1.5261),(-0.0269,1.5124),(0.0994,1.4884),(0.1806,1.4684),(0.2619,1.4446),(0.3519,1.4134),(0.4106,1.3896),(0.4844,1.3558),(0.5544,1.3184),(0.6344,1.2709),(0.6594,1.2537),(0.6656,1.2472),(0.6696,1.2394)]]),
 'gl2':('side','side',[[(-0.3377,1.1506),(-0.3406,1.1488),(-0.3569,1.1488),(-0.8669,1.1775),(-1.1556,1.1977),(-1.1583,1.2006),(-1.1836,1.4381),(-1.1832,1.4481),(-1.1694,1.4524),(-1.0881,1.4674),(-0.8806,1.4999),(-0.7794,1.5136),(-0.6906,1.5224),(-0.5981,1.5287),(-0.4894,1.5337),(-0.4094,1.5348),(-0.4064,1.5306)]]),
 'gl3':('side','side',[[(-1.2318,1.2119),(-1.2344,1.2101),(-1.3219,1.2354),(-1.3981,1.2604),(-1.4581,1.2829),(-1.5056,1.3053),(-1.5231,1.3163),(-1.5296,1.3244),(-1.5296,1.3356),(-1.5235,1.3431),(-1.5081,1.3515),(-1.4331,1.3808),(-1.3281,1.4134),(-1.2556,1.4323),(-1.2526,1.4244),(-1.2326,1.2619)]]),
 'hdl1':('side','side',[[(0.0873,0.9594),(0.0844,0.9575),(0.0456,0.9575),(-0.0106,0.9600),(-0.0656,0.9600),(-0.0919,0.9626),(-0.1019,0.9660),(-0.1106,0.9713),(-0.1206,0.9828),(-0.1284,0.9956),(-0.1219,0.9987),(-0.0769,0.9974),(-0.0681,0.9937),(-0.0594,0.9829),(-0.0456,0.9789),(0.0719,0.9761),(0.0831,0.9721)]]),
 'hdl2':('side','side',[[(-0.9402,1.0081),(-0.9431,1.0063),(-0.9869,1.0063),(-1.1131,1.0101),(-1.1256,1.0129),(-1.1356,1.0176),(-1.1456,1.0278),(-1.1560,1.0444),(-1.1494,1.0475),(-1.1056,1.0461),(-1.0981,1.0437),(-1.0881,1.0316),(-1.0744,1.0276),(-1.0331,1.0275),(-0.9506,1.0236),(-0.9441,1.0194)]]),
 'rep':('side','side',[[(1.1911,0.8631),(1.1806,0.8494),(1.1560,0.8281),(1.1431,0.8204),(1.1319,0.8201),(1.1156,0.8255),(1.0494,0.8605),(1.0353,0.8706),(1.0327,0.8769),(1.0356,0.8796),(1.0431,0.8811),(1.0781,0.8812),(1.1594,0.8761),(1.1869,0.8709),(1.1907,0.8681)]]),
}
MYL={   # lignes intérieures du plan coté (dimensions.com, Model Y), hors pièces : joints de panneaux et filets ; profil (x,z), dessus (x,y), face et arrière (u,z) en coordonnée d'écran, en m
 'doorb':('side',[(-0.1974,0.3096),(-0.1833,0.3915),(-0.1754,0.4448),(-0.1698,0.4910),(-0.1674,0.5178),(-0.1657,0.5472),(-0.1658,0.5822),(-0.1692,0.6498),(-0.1760,0.7295),(-0.1847,0.8035),(-0.1890,0.8331),(-0.1995,0.8920),(-0.2056,0.9212),(-0.2158,0.9647),(-0.3653,1.5367)]),
 'doorr':('side',[(-1.2285,0.8065),(-1.2454,0.8552),(-1.2551,0.8856),(-1.2636,0.9142),(-1.2741,0.9540),(-1.2807,0.9844),(-1.2854,1.0120),(-1.2898,1.0505),(-1.2924,1.0879),(-1.2924,1.1048),(-1.2915,1.1164),(-1.2901,1.1229),(-1.2857,1.1337),(-1.2741,1.1527),(-1.2426,1.1923),(-1.2343,1.2064),(-1.2321,1.2120),(-1.2311,1.2168),(-1.2307,1.2298),(-1.2312,1.2421),(-1.2335,1.2676),(-1.2541,1.4341)]),
 'doorf':('side',[(0.8164,1.1873),(0.8422,1.1667),(0.8603,1.1511),(0.8771,1.1354),(0.9027,1.1089),(0.9251,1.0820),(0.9462,1.0520),(0.9561,1.0354),(0.9715,1.0054),(0.9810,0.9846),(0.9924,0.9555),(0.9982,0.9373),(1.0026,0.9201),(1.0058,0.9020),(1.0071,0.8833),(1.0056,0.8014),(1.0009,0.6744),(0.9989,0.6356),(0.9959,0.5945),(0.9919,0.5512),(0.9810,0.4576),(0.9741,0.4075),(0.9574,0.3003)]),
 'quarter':('side',[(-1.7559,0.7003),(-1.9155,0.7166),(-1.9956,0.7264),(-2.0146,0.7297),(-2.0278,0.7334),(-2.0399,0.7385),(-2.0487,0.7441),(-2.0558,0.7510),(-2.0598,0.7573),(-2.0617,0.7621),(-2.0664,0.7801),(-2.0720,0.8071),(-2.0861,0.8884),(-2.0976,0.9643)]),
 'nosecut':('side',[(2.0697,0.4832),(2.1743,0.4711),(2.2052,0.4681),(2.2256,0.4671),(2.2408,0.4691),(2.2500,0.4731),(2.2543,0.4766),(2.2600,0.4837),(2.2613,0.4878),(2.2610,0.4931),(2.2601,0.4948),(2.2572,0.4974),(2.2495,0.5013),(2.2380,0.5054),(2.2113,0.5119),(2.1831,0.5164),(2.1254,0.5236),(2.0627,0.5301),(2.0598,0.5292),(2.0571,0.5273),(2.0552,0.5243),(2.0546,0.5220),(2.0553,0.5166),(2.0761,0.4696),(2.0933,0.4326),(2.1068,0.4060),(2.1128,0.3957),(2.1186,0.3875),(2.1269,0.3790),(2.1342,0.3734),(2.1422,0.3686),(2.1511,0.3645),(2.1619,0.3609),(2.1811,0.3569),(2.2292,0.3495),(2.3290,0.3368)]),
 'shl':('side',[(1.0863,0.8819),(0.8295,0.8960),(-0.0375,0.9319),(-0.6007,0.9504),(-1.1353,0.9626)]),
 'rock':('side',[(-0.7311,0.5437),(-0.6090,0.5284),(-0.4849,0.5140),(-0.2356,0.4883),(0.0087,0.4670),(0.2394,0.4504),(0.4166,0.4402),(0.5842,0.4330),(0.7481,0.4281),(0.9139,0.4250)]),
 'qline':('side',[(-1.9048,1.1175),(-1.7696,1.1172),(-1.6293,1.1147),(-1.4837,1.1097),(-1.3329,1.1024),(-1.1769,1.0928),(-1.0157,1.0809),(-0.8494,1.0666),(-0.6778,1.0499)]),
 'fh':('front',[(-0.5662,1.6024),(-0.4939,1.6091),(-0.4221,1.6149),(-0.3508,1.6199),(-0.2799,1.6239),(-0.2094,1.6271),(-0.1394,1.6293),(-0.0699,1.6307),(-0.0008,1.6311),(0.0683,1.6307),(0.1378,1.6293),(0.2078,1.6271),(0.2783,1.6239),(0.3492,1.6199),(0.4205,1.6149),(0.4923,1.6091),(0.5646,1.6024),(0.5825,1.5745),(0.6012,1.5413),(0.6174,1.5075),(0.6256,1.4878),(0.6365,1.4580),(0.6518,1.4082),(0.6739,1.3322),(0.6837,1.2958),(0.6924,1.2606),(0.6995,1.2265),(0.7050,1.1933),(0.7093,1.1573),(0.7105,1.1315),(0.7098,1.1119),(0.7074,1.0946),(0.7024,1.0775),(0.6969,1.0662),(0.6871,1.0517),(0.6662,1.0255),(0.6405,0.9960),(0.5991,0.9516),(0.5815,0.9338),(0.5559,0.9097),(0.5393,0.8953),(0.5192,0.8790),(0.4996,0.8647),(0.4881,0.8571),(0.4695,0.8461),(0.4543,0.8386),(0.4349,0.8306),(0.4190,0.8254),(0.3987,0.8206),(0.3736,0.8169),(0.3479,0.8157),(-0.3581,0.8158),(-0.3837,0.8178),(-0.4003,0.8206),(-0.4247,0.8266),(-0.4443,0.8336),(-0.4635,0.8422),(-0.4748,0.8482),(-0.4898,0.8571),(-0.5090,0.8702),(-0.5288,0.8853),(-0.5492,0.9023),(-0.5831,0.9338),(-0.6006,0.9516),(-0.6421,0.9960),(-0.6678,1.0255),(-0.6826,1.0438),(-0.6938,1.0589),(-0.7007,1.0701),(-0.7053,1.0809),(-0.7093,1.0960),(-0.7114,1.1119),(-0.7122,1.1315),(-0.7109,1.1573),(-0.7066,1.1933),(-0.7027,1.2181),(-0.6941,1.2606),(-0.6854,1.2958),(-0.6754,1.3322),(-0.6413,1.4480),(-0.6347,1.4680),(-0.6272,1.4878),(-0.6190,1.5075),(-0.6052,1.5365),(-0.5897,1.5650),(-0.5724,1.5932)]),
 'cowl':('front',[(0.7082,1.0994),(-0.7098,1.0994)]),
 'nosearc':('front',[(0.5790,0.6260),(0.5677,0.6404),(0.5521,0.6558),(0.5307,0.6718),(0.5114,0.6834),(0.4864,0.6956),(0.4620,0.7055),(0.4392,0.7133),(0.4230,0.7181),(0.3883,0.7270),(0.3603,0.7331),(0.3097,0.7418),(0.2657,0.7476),(0.2186,0.7523),(0.1683,0.7560),(0.1151,0.7586),(0.0587,0.7602),(-0.0008,0.7607),(-0.0603,0.7602),(-0.1167,0.7586),(-0.1700,0.7560),(-0.2202,0.7523),(-0.2673,0.7476),(-0.3112,0.7418),(-0.3619,0.7331),(-0.3899,0.7270),(-0.4246,0.7181),(-0.4408,0.7133),(-0.4636,0.7055),(-0.4881,0.6956),(-0.5130,0.6834),(-0.5349,0.6701),(-0.5537,0.6558),(-0.5694,0.6404),(-0.5806,0.6260)]),
 'nosebar':('front',[(0.5287,0.5133),(0.4141,0.5027),(0.3210,0.4952),(0.2495,0.4907),(0.1994,0.4891),(-0.2010,0.4891),(-0.2365,0.4900),(-0.3226,0.4952),(-0.4157,0.5027),(-0.5303,0.5133)]),
 'bumcut':('front',[(0.9210,0.3631),(0.9138,0.3483),(0.9048,0.3351),(0.8943,0.3246),(0.8859,0.3188),(0.8759,0.3141),(0.8646,0.3112),(0.8497,0.3092),(0.8192,0.3066),(0.7869,0.3047),(0.7012,0.3016),(0.5874,0.2994),(-0.0008,0.2957),(-0.5890,0.2994),(-0.7028,0.3016),(-0.7885,0.3047),(-0.8405,0.3081),(-0.8662,0.3112),(-0.8775,0.3141),(-0.8876,0.3188),(-0.8991,0.3273),(-0.9078,0.3368),(-0.9166,0.3504),(-0.9225,0.3631)]),
 'hatchcut':('rear',[(0.6708,1.1239),(0.6282,0.7937),(0.6142,0.6975),(0.6090,0.6666),(0.6046,0.6456),(0.6000,0.6323),(0.5953,0.6234),(0.5896,0.6156),(0.5828,0.6090),(0.5782,0.6055),(0.5698,0.6007),(0.5558,0.5957),(0.5440,0.5935),(0.5312,0.5927),(-0.5333,0.5927),(-0.5462,0.5935),(-0.5531,0.5946),(-0.5641,0.5975),(-0.5720,0.6007),(-0.5803,0.6055),(-0.5882,0.6119),(-0.5945,0.6191),(-0.5986,0.6253),(-0.6028,0.6338),(-0.6059,0.6423),(-0.6112,0.6666),(-0.6164,0.6975),(-0.6304,0.7937),(-0.6730,1.1239)]),
 'tg143':('rear',[(0.5696,1.1645),(0.2665,1.1580),(-0.0011,1.1559),(-0.2687,1.1580),(-0.5717,1.1645)]),
 'tg142':('rear',[(-0.4311,1.0091),(-0.3708,1.0007),(-0.3124,0.9934),(-0.2558,0.9873),(-0.2011,0.9823),(-0.1482,0.9784),(-0.0973,0.9756),(-0.0483,0.9739),(-0.0011,0.9734),(0.0461,0.9739),(0.0952,0.9756),(0.1461,0.9784),(0.1989,0.9823),(0.2536,0.9873),(0.3102,0.9934),(0.3686,1.0007),(0.4289,1.0091)]),
 'diffline':('rear',[(-0.6540,0.3169),(0.6519,0.3169)]),
 'roofedge':('rear',[(-0.5193,1.6066),(-0.5041,1.5376),(-0.5004,1.5260),(-0.4956,1.5149),(-0.4917,1.5094),(-0.4853,1.5053),(-0.4770,1.5030),(-0.4686,1.5023),(-0.4555,1.5029),(-0.3964,1.5108),(-0.3432,1.5168),(-0.2889,1.5219),(-0.2335,1.5261),(-0.1770,1.5294),(-0.1194,1.5316),(-0.0608,1.5331),(-0.0011,1.5335),(0.0587,1.5331),(0.1173,1.5316),(0.1748,1.5294),(0.2314,1.5261),(0.2867,1.5219),(0.3410,1.5168),(0.3942,1.5108),(0.4533,1.5029),(0.4626,1.5023),(0.4725,1.5027),(0.4822,1.5049),(0.4885,1.5085),(0.4918,1.5120),(0.4964,1.5213),(0.5004,1.5323),(0.5035,1.5433),(0.5171,1.6066)]),
 'c253':('rear',[(-0.2837,1.2789),(-0.3263,1.2795),(-0.3639,1.2814),(-0.3894,1.2838),(-0.4176,1.2881),(-0.4383,1.2929),(-0.4547,1.2986),(-0.4659,1.3048),(-0.4737,1.3117),(-0.4872,1.3289),(-0.4968,1.3446),(-0.5046,1.3610),(-0.5108,1.3783),(-0.5238,1.4331),(-0.5389,1.5079),(-0.5476,1.5474),(-0.5542,1.5717),(-0.5592,1.5857),(-0.5658,1.6004),(-0.5696,1.6060),(-0.5735,1.6101),(-0.5760,1.6111),(-0.5805,1.6111),(-0.5893,1.6091),(-0.6055,1.6030),(-0.6155,1.5978),(-0.6304,1.5877),(-0.6427,1.5774),(-0.6595,1.5609),(-0.6652,1.5536),(-0.6756,1.5370),(-0.6845,1.5193),(-0.6938,1.4979),(-0.7037,1.4725),(-0.7246,1.4105),(-0.7756,1.2396),(-0.8106,1.1257)]),
 'c245':('rear',[(0.2815,1.2789),(0.3241,1.2795),(0.3617,1.2814),(0.3872,1.2838),(0.4154,1.2881),(0.4361,1.2929),(0.4526,1.2986),(0.4650,1.3057),(0.4715,1.3117),(0.4849,1.3289),(0.4958,1.3468),(0.5024,1.3610),(0.5085,1.3783),(0.5216,1.4331),(0.5444,1.5434),(0.5507,1.5675),(0.5581,1.5886),(0.5641,1.6013),(0.5676,1.6063),(0.5712,1.6100),(0.5738,1.6111),(0.5783,1.6111),(0.5871,1.6091),(0.6033,1.6030),(0.6133,1.5978),(0.6282,1.5877),(0.6424,1.5757),(0.6573,1.5609),(0.6625,1.5544),(0.6734,1.5370),(0.6823,1.5193),(0.6982,1.4813),(0.7066,1.4585),(0.7170,1.4274),(0.7327,1.3767),(0.7750,1.2345),(0.8084,1.1257)]),
 'q252':('rear',[(-0.8019,1.1529),(-0.7591,1.1790),(-0.7196,1.2053),(-0.6920,1.2259),(-0.6791,1.2365),(-0.6643,1.2499),(-0.6550,1.2594),(-0.6462,1.2699),(-0.6314,1.2907),(-0.6149,1.3171),(-0.6094,1.3275),(-0.6041,1.3397),(-0.5995,1.3559),(-0.5964,1.3732),(-0.5945,1.3904),(-0.5934,1.4115),(-0.5936,1.4268),(-0.5957,1.4487),(-0.5974,1.4604),(-0.6033,1.4882),(-0.6186,1.5428),(-0.6261,1.5653),(-0.6328,1.5715),(-0.6374,1.5732),(-0.6404,1.5732),(-0.6472,1.5705),(-0.6588,1.5608)]),
 'q244':('rear',[(0.7997,1.1529),(0.7569,1.1790),(0.7175,1.2053),(0.6898,1.2259),(0.6769,1.2365),(0.6621,1.2499),(0.6501,1.2625),(0.6441,1.2699),(0.6258,1.2958),(0.6127,1.3171),(0.6072,1.3275),(0.6023,1.3388),(0.5973,1.3559),(0.5949,1.3691),(0.5927,1.3859),(0.5912,1.4115),(0.5916,1.4294),(0.5928,1.4431),(0.5958,1.4634),(0.5996,1.4818),(0.6151,1.5383),(0.6237,1.5650),(0.6299,1.5711),(0.6352,1.5732),(0.6382,1.5732),(0.6451,1.5705),(0.6567,1.5608)]),
 'diffo':('rear',[(-0.7995,0.2497),(-0.7885,0.2812),(-0.7719,0.3252),(-0.7560,0.3633),(-0.7441,0.3884),(-0.7303,0.4134),(-0.7225,0.4251),(-0.7113,0.4395),(-0.6956,0.4556),(-0.6801,0.4679),(-0.6710,0.4738),(-0.6614,0.4789),(-0.6423,0.4868),(-0.6248,0.4919),(-0.6019,0.4964),(-0.5761,0.4996),(-0.5477,0.5014),(-0.5178,0.5019),(0.5157,0.5019),(0.5456,0.5014),(0.5635,0.5004),(0.5842,0.4985),(0.6093,0.4948),(0.6226,0.4919),(0.6401,0.4868),(0.6521,0.4822),(0.6688,0.4738),(0.6833,0.4640),(0.6934,0.4556),(0.7061,0.4429),(0.7148,0.4326),(0.7256,0.4173),(0.7342,0.4030),(0.7420,0.3884),(0.7538,0.3633),(0.7698,0.3252),(0.7974,0.2497)]),
 'shoulder':('top',[(-2.2135,-0.0001),(-2.2126,0.0474),(-2.2097,0.0932),(-2.2049,0.1372),(-2.2000,0.1690),(-2.1940,0.1998),(-2.1817,0.2488),(-2.1696,0.2860),(-2.1593,0.3126),(-2.1460,0.3424),(-2.1336,0.3661),(-2.1249,0.3810),(-2.1136,0.3985),(-2.0942,0.4238),(-2.0840,0.4353),(-2.0707,0.4486),(-2.0568,0.4607),(-2.0454,0.4694),(-2.0244,0.4829),(-2.0120,0.4895),(-1.9959,0.4966),(-1.9688,0.5059),(-1.9468,0.5120),(-1.9233,0.5176),(-1.8715,0.5277),(-1.8335,0.5333),(-1.7713,0.5403),(-1.7029,0.5454),(-0.5363,0.6151),(-0.3430,0.6246),(-0.0178,0.6381),(0.1207,0.6461),(0.1844,0.6507),(0.3005,0.6611),(0.5619,0.6906),(0.7833,0.7133),(0.8391,0.7185),(0.9432,0.7261),(1.0151,0.7294),(1.0813,0.7308),(1.1421,0.7301),(1.2000,0.7275),(1.2416,0.7245),(1.3328,0.7156),(1.4348,0.7026),(1.5477,0.6858),(1.6343,0.6702),(1.6895,0.6582),(1.7430,0.6448),(1.7944,0.6302),(1.8560,0.6100),(1.9031,0.5924),(1.9482,0.5735),(2.0011,0.5487),(2.0486,0.5241),(2.0824,0.5048),(2.1128,0.4855),(2.1456,0.4617),(2.1705,0.4405),(2.1867,0.4241),(2.2057,0.4006),(2.2228,0.3756),(2.2382,0.3489),(2.2519,0.3206),(2.2661,0.2843),(2.2761,0.2521),(2.2845,0.2184),(2.2927,0.1768),(2.2991,0.1341),(2.3037,0.0904),(2.3065,0.0456),(2.3075,-0.0001),(2.3065,-0.0460),(2.3037,-0.0907),(2.2991,-0.1344),(2.2927,-0.1772),(2.2845,-0.2188),(2.2761,-0.2525),(2.2661,-0.2846),(2.2593,-0.3031),(2.2519,-0.3209),(2.2382,-0.3493),(2.2228,-0.3760),(2.2057,-0.4010),(2.1867,-0.4244),(2.1654,-0.4455),(2.1456,-0.4620),(2.1198,-0.4810),(2.0904,-0.5002),(2.0486,-0.5245),(2.0011,-0.5490),(1.9482,-0.5739),(1.9031,-0.5928),(1.8560,-0.6103),(1.8317,-0.6187),(1.7944,-0.6305),(1.7430,-0.6452),(1.6895,-0.6585),(1.6343,-0.6706),(1.5771,-0.6812),(1.4900,-0.6950),(1.3825,-0.7099),(1.2859,-0.7208),(1.2205,-0.7264),(1.1612,-0.7299),(1.1022,-0.7311),(1.0598,-0.7310),(0.9917,-0.7289),(0.8924,-0.7231),(0.8391,-0.7188),(0.7833,-0.7137),(0.5619,-0.6909),(0.3005,-0.6615),(0.1844,-0.6511),(0.1207,-0.6465),(-0.0178,-0.6384),(-0.3430,-0.6249),(-0.5363,-0.6154),(-1.7029,-0.5458),(-1.7713,-0.5406),(-1.8134,-0.5362),(-1.8715,-0.5280),(-1.9151,-0.5198),(-1.9468,-0.5124),(-1.9688,-0.5062),(-1.9893,-0.4995),(-2.0024,-0.4943),(-2.0152,-0.4883),(-2.0395,-0.4739),(-2.0512,-0.4655),(-2.0652,-0.4539),(-2.0840,-0.4357),(-2.0967,-0.4212),(-2.1089,-0.4054),(-2.1205,-0.3884),(-2.1293,-0.3740),(-2.1379,-0.3588),(-2.1480,-0.3386),(-2.1593,-0.3130),(-2.1663,-0.2953),(-2.1788,-0.2586),(-2.1894,-0.2201),(-2.1940,-0.2002),(-2.2000,-0.1694),(-2.2049,-0.1376),(-2.2097,-0.0936),(-2.2120,-0.0594),(-2.2135,-0.0123)]),
 'tq284':('top',[(-1.3202,-0.6467),(-1.3282,-0.6211),(-1.3427,-0.5700),(-1.3493,-0.5446),(-1.3609,-0.4941),(-1.3728,-0.4313),(-1.3817,-0.3689),(-1.3877,-0.3072),(-1.3902,-0.2580),(-1.3942,-0.0834),(-1.3954,-0.0001),(-1.3902,0.2577),(-1.3877,0.3068),(-1.3817,0.3687),(-1.3728,0.4310),(-1.3636,0.4811),(-1.3553,0.5190),(-1.3427,0.5697),(-1.3282,0.6208),(-1.3202,0.6464)]),
 'tq299':('top',[(-1.2297,-0.6498),(-1.2286,-0.6684),(-1.2230,-0.7058),(-1.2230,-0.7187),(-1.2241,-0.7258),(-1.2260,-0.7322),(-1.2308,-0.7429),(-1.2510,-0.7761),(-1.2564,-0.7864),(-1.2613,-0.7980),(-1.2651,-0.8099),(-1.2689,-0.8289),(-1.2698,-0.8412),(-1.2689,-0.8542),(-1.2669,-0.8621),(-1.2650,-0.8665),(-1.2582,-0.8768),(-1.2182,-0.9203),(-1.2062,-0.9324),(-1.1937,-0.9435)]),
 'tq313':('top',[(-1.2297,0.6495),(-1.2296,0.6575),(-1.2283,0.6706),(-1.2230,0.7054),(-1.2230,0.7184),(-1.2240,0.7249),(-1.2260,0.7319),(-1.2308,0.7425),(-1.2521,0.7778),(-1.2564,0.7860),(-1.2613,0.7976),(-1.2657,0.8120),(-1.2689,0.8286),(-1.2698,0.8409),(-1.2689,0.8538),(-1.2669,0.8617),(-1.2642,0.8678),(-1.2566,0.8784),(-1.2148,0.9235),(-1.2062,0.9321),(-1.1937,0.9431)]),
 'tb296':('top',[(-0.3435,-0.6814),(-0.3161,-0.7164),(-0.2709,-0.7772),(-0.2106,-0.8546),(-0.1749,-0.9031)]),
 'tb310':('top',[(-0.3435,0.6811),(-0.3161,0.7160),(-0.2709,0.7769),(-0.2106,0.8543),(-0.1749,0.9027)]),
 'ws288':('top',[(1.1204,-0.7310),(1.1394,-0.6973),(1.1628,-0.6517),(1.1738,-0.6286),(1.1942,-0.5819),(1.2124,-0.5345),(1.2248,-0.4983),(1.2360,-0.4618),(1.2491,-0.4125),(1.2602,-0.3623),(1.2715,-0.2999),(1.2792,-0.2519),(1.2857,-0.2055),(1.2933,-0.1393),(1.2968,-0.0974),(1.3000,-0.0377),(1.3006,-0.0001),(1.3000,0.0374),(1.2982,0.0767),(1.2933,0.1389),(1.2885,0.1827),(1.2792,0.2515),(1.2715,0.2995),(1.2602,0.3620),(1.2491,0.4121),(1.2360,0.4615),(1.2248,0.4980),(1.2124,0.5341),(1.1942,0.5815),(1.1738,0.6283),(1.1628,0.6514),(1.1394,0.6969),(1.1204,0.7306)]),
 'ws289':('top',[(1.2029,-0.7277),(1.2230,-0.6833),(1.2416,-0.6389),(1.2591,-0.5942),(1.2752,-0.5494),(1.2900,-0.5045),(1.3036,-0.4594),(1.3159,-0.4141),(1.3268,-0.3688),(1.3365,-0.3232),(1.3449,-0.2775),(1.3520,-0.2317),(1.3578,-0.1857),(1.3623,-0.1396),(1.3656,-0.0932),(1.3675,-0.0468),(1.3681,-0.0001),(1.3675,0.0464),(1.3656,0.0929),(1.3623,0.1392),(1.3578,0.1853),(1.3520,0.2313),(1.3449,0.2772),(1.3365,0.3229),(1.3268,0.3684),(1.3159,0.4138),(1.3036,0.4590),(1.2900,0.5041),(1.2752,0.5490),(1.2591,0.5939),(1.2416,0.6385),(1.2230,0.6830),(1.2029,0.7273)]),
}
MIRFY=[(0.8505,1.0581),(0.8488,1.0644),(0.8489,1.0819),(0.8524,1.0894),(0.8591,1.1181),(0.8691,1.1544),(0.8767,1.1781),(0.8797,1.1844),(0.8844,1.1912),(0.8919,1.1971),(0.8994,1.2008),(0.9131,1.2037),(0.9406,1.2037),(0.9594,1.2011),(1.0019,1.1909),(1.0231,1.1834),(1.0356,1.1762),(1.0424,1.1694),(1.0459,1.1644),(1.0521,1.1506),(1.0611,1.1181),(1.0661,1.0931),(1.0659,1.0806),(1.0634,1.0744),(1.0606,1.0716),(1.0494,1.0667),(1.0369,1.0639),(1.0169,1.0614),(1.0056,1.0611),(1.0019,1.0601),(0.9869,1.0599),(0.9819,1.0588),(0.9444,1.0575),(0.9381,1.0563),(0.9156,1.0562),(0.9094,1.0550),(0.8844,1.0550),(0.8769,1.0538),(0.8569,1.0539),(0.8531,1.0554)]   # contour du rétroviseur vu de face (y,z), côté +y
MIRRY=[(0.648, 0.9257, 1.0005, 0.275, 1.0001),(0.6652, 0.7245, 1.0063, 0.2667, 1.0168),(0.6825, 0.5577, 1.0063, 0.2584, 1.0168),(0.6997, 0.391, 1.0063, 0.2584, 1.0001),(0.7169, 0.2357, 0.9947, 0.0, 0.9668),(0.7342, 0.0, 0.966, 0.0, 0.9168),(0.7514, 0.0, 0.9257, 0.0, 0.8418),(0.7686, 0.0, 0.8682, 0.0, 0.7251),(0.7858, 0.0, 0.7877, 0.0, 0.5584),(0.8031, 0.0, 0.69, 0.0, 1.0),(0.8203, 0.0, 0.5922, 0.0, 1.0),(0.8375, 0.0, 0.4887, 0.0, 1.0),(0.8548, 0.0, 0.391, 0.0, 1.0),(0.872, 0.1897, 0.2702, 0.0, 1.0)]
RIMMY={   # branches de la jante (plan coté de profil, roues arrière et avant), (dx,dz) depuis le moyeu, en m
 'r':[[(0.0200,0.0460),(0.0172,0.0475),(0.0147,0.0512),(0.0095,0.0712),(0.0095,0.0812),(0.0447,0.2625),(0.0500,0.2727),(0.0537,0.2742),(0.0637,0.2742),(0.0887,0.2665),(0.1012,0.2593),(0.1115,0.2475),(0.1130,0.2425),(0.1130,0.2325),(0.0990,0.2037),(0.0647,0.1512),(0.0422,0.1112),(0.0370,0.0912),(0.0370,0.0837),(0.0393,0.0712),(0.0384,0.0587),(0.0300,0.0497)],[(-0.0113,0.0486),(-0.0175,0.0497),(-0.0288,0.0569),(-0.0356,0.0637),(-0.0414,0.0725),(-0.1125,0.2245),(-0.1177,0.2375),(-0.1193,0.2487),(-0.1156,0.2550),(-0.1080,0.2600),(-0.0838,0.2677),(-0.0675,0.2693),(-0.0538,0.2652),(-0.0488,0.2612),(-0.0450,0.2555),(-0.0408,0.2350),(-0.0355,0.1462),(-0.0318,0.1187),(-0.0278,0.1062),(-0.0228,0.0962),(-0.0085,0.0800),(-0.0033,0.0687),(-0.0048,0.0587),(-0.0085,0.0512)],[(0.0447,0.0250),(0.0432,0.0275),(0.0435,0.0350),(0.0557,0.0575),(0.1800,0.1743),(0.1950,0.1865),(0.2025,0.1892),(0.2087,0.1877),(0.2155,0.1812),(0.2309,0.1587),(0.2367,0.1412),(0.2352,0.1300),(0.2287,0.1207),(0.2150,0.1122),(0.2012,0.1060),(0.1287,0.0777),(0.1025,0.0652),(0.0925,0.0580),(0.0832,0.0487),(0.0727,0.0300),(0.0662,0.0247),(0.0625,0.0232),(0.0500,0.0231)],[(-0.0374,0.0325),(-0.0438,0.0294),(-0.0638,0.0310),(-0.0763,0.0353),(-0.1013,0.0485),(-0.2350,0.1235),(-0.2430,0.1325),(-0.2430,0.1387),(-0.2403,0.1450),(-0.2243,0.1675),(-0.2138,0.1765),(-0.2000,0.1818),(-0.1913,0.1815),(-0.1825,0.1777),(-0.1645,0.1600),(-0.1156,0.1000),(-0.0903,0.0737),(-0.0738,0.0635),(-0.0500,0.0577),(-0.0425,0.0531),(-0.0373,0.0412)],[(0.2817,0.0187),(0.2817,-0.0025),(0.2789,-0.0163),(0.2731,-0.0275),(0.2675,-0.0328),(0.2600,-0.0355),(0.2387,-0.0343),(0.1625,-0.0148),(0.1250,-0.0070),(0.1050,-0.0070),(0.0975,-0.0086),(0.0775,-0.0177),(0.0675,-0.0180),(0.0587,-0.0143),(0.0525,-0.0079),(0.0508,-0.0038),(0.0537,0.0012),(0.0597,0.0062),(0.0787,0.0155),(0.2562,0.0380),(0.2700,0.0380),(0.2762,0.0355),(0.2802,0.0300)],[(-0.2805,-0.0188),(-0.2805,-0.0025),(-0.2777,0.0162),(-0.2706,0.0275),(-0.2663,0.0315),(-0.2600,0.0342),(-0.2438,0.0342),(-0.1500,0.0110),(-0.1225,0.0057),(-0.1038,0.0057),(-0.0938,0.0085),(-0.0763,0.0165),(-0.0663,0.0167),(-0.0575,0.0130),(-0.0514,0.0075),(-0.0496,0.0025),(-0.0550,-0.0046),(-0.0663,-0.0116),(-0.0788,-0.0168),(-0.2575,-0.0393),(-0.2675,-0.0393),(-0.2763,-0.0356),(-0.2790,-0.0300)],[(-0.2100,-0.1869),(-0.2188,-0.1766),(-0.2290,-0.1613),(-0.2340,-0.1488),(-0.2356,-0.1400),(-0.2340,-0.1313),(-0.2313,-0.1259),(-0.2269,-0.1213),(-0.2088,-0.1110),(-0.1488,-0.0877),(-0.1038,-0.0678),(-0.0913,-0.0593),(-0.0820,-0.0500),(-0.0715,-0.0313),(-0.0650,-0.0254),(-0.0488,-0.0244),(-0.0435,-0.0263),(-0.0419,-0.0325),(-0.0437,-0.0400),(-0.0550,-0.0591),(-0.0644,-0.0688),(-0.1875,-0.1831),(-0.1963,-0.1889),(-0.2013,-0.1905),(-0.2050,-0.1902)],[(0.2402,-0.1488),(0.2230,-0.1713),(0.2150,-0.1778),(0.2025,-0.1830),(0.1937,-0.1830),(0.1887,-0.1814),(0.1812,-0.1768),(0.1669,-0.1625),(0.1180,-0.1025),(0.0912,-0.0745),(0.0750,-0.0648),(0.0687,-0.0623),(0.0512,-0.0590),(0.0450,-0.0556),(0.0411,-0.0500),(0.0385,-0.0425),(0.0386,-0.0338),(0.0437,-0.0308),(0.0662,-0.0320),(0.0742,-0.0350),(0.2287,-0.1198),(0.2412,-0.1282),(0.2439,-0.1325),(0.2442,-0.1400)],[(-0.0675,-0.2743),(-0.0900,-0.2665),(-0.1013,-0.2593),(-0.1075,-0.2529),(-0.1118,-0.2425),(-0.1118,-0.2350),(-0.1084,-0.2250),(-0.0978,-0.2050),(-0.0573,-0.1425),(-0.0410,-0.1125),(-0.0358,-0.0925),(-0.0358,-0.0838),(-0.0381,-0.0725),(-0.0372,-0.0600),(-0.0291,-0.0513),(-0.0188,-0.0470),(-0.0148,-0.0500),(-0.0110,-0.0600),(-0.0083,-0.0713),(-0.0083,-0.0838),(-0.0408,-0.2525),(-0.0448,-0.2675),(-0.0488,-0.2738),(-0.0538,-0.2756)],[(0.1100,-0.2609),(0.0850,-0.2690),(0.0700,-0.2706),(0.0550,-0.2665),(0.0461,-0.2563),(0.0420,-0.2350),(0.0380,-0.1613),(0.0330,-0.1188),(0.0265,-0.1013),(0.0218,-0.0938),(0.0072,-0.0775),(0.0045,-0.0688),(0.0073,-0.0563),(0.0125,-0.0499),(0.0162,-0.0498),(0.0287,-0.0570),(0.0380,-0.0663),(0.0427,-0.0738),(0.1146,-0.2275),(0.1202,-0.2425),(0.1205,-0.2500),(0.1175,-0.2556)]],
 'f':[[(0.0207,0.0458),(0.0155,0.0500),(0.0102,0.0687),(0.0102,0.0862),(0.0455,0.2650),(0.0482,0.2703),(0.0519,0.2734),(0.0644,0.2742),(0.0919,0.2652),(0.1035,0.2575),(0.1110,0.2487),(0.1137,0.2362),(0.1109,0.2262),(0.0997,0.2050),(0.0654,0.1525),(0.0429,0.1125),(0.0377,0.0950),(0.0377,0.0800),(0.0400,0.0675),(0.0378,0.0575),(0.0284,0.0487)],[(-0.0106,0.0486),(-0.0143,0.0485),(-0.0218,0.0522),(-0.0318,0.0600),(-0.0383,0.0675),(-0.0457,0.0812),(-0.1158,0.2325),(-0.1186,0.2412),(-0.1186,0.2500),(-0.1168,0.2541),(-0.1131,0.2576),(-0.0843,0.2677),(-0.0668,0.2693),(-0.0531,0.2652),(-0.0453,0.2562),(-0.0426,0.2475),(-0.0401,0.2275),(-0.0361,0.1525),(-0.0311,0.1162),(-0.0257,0.1012),(-0.0221,0.0950),(-0.0068,0.0778),(-0.0038,0.0712),(-0.0041,0.0600)],[(0.0444,0.0251),(0.0426,0.0300),(0.0442,0.0375),(0.0483,0.0425),(0.0542,0.0550),(0.0620,0.0637),(0.1869,0.1805),(0.2019,0.1892),(0.2069,0.1889),(0.2112,0.1862),(0.2297,0.1612),(0.2359,0.1462),(0.2362,0.1325),(0.2346,0.1275),(0.2306,0.1225),(0.2244,0.1172),(0.2069,0.1085),(0.1344,0.0802),(0.1032,0.0652),(0.0851,0.0512),(0.0792,0.0425),(0.0744,0.0321),(0.0657,0.0241),(0.0507,0.0231)],[(-0.0372,0.0325),(-0.0418,0.0295),(-0.0518,0.0295),(-0.0643,0.0310),(-0.0781,0.0361),(-0.2293,0.1197),(-0.2381,0.1257),(-0.2433,0.1325),(-0.2433,0.1375),(-0.2396,0.1462),(-0.2261,0.1650),(-0.2118,0.1777),(-0.2031,0.1815),(-0.1906,0.1814),(-0.1831,0.1777),(-0.1663,0.1625),(-0.1174,0.1025),(-0.0968,0.0794),(-0.0881,0.0722),(-0.0731,0.0634),(-0.0668,0.0610),(-0.0493,0.0577),(-0.0437,0.0537),(-0.0403,0.0500),(-0.0362,0.0362)],[(0.2812,0.0262),(0.2813,-0.0063),(0.2796,-0.0150),(0.2725,-0.0288),(0.2607,-0.0355),(0.2382,-0.0343),(0.1469,-0.0110),(0.1257,-0.0070),(0.1044,-0.0070),(0.0944,-0.0098),(0.0769,-0.0178),(0.0682,-0.0180),(0.0619,-0.0159),(0.0553,-0.0113),(0.0514,-0.0050),(0.0518,-0.0013),(0.0557,0.0030),(0.0732,0.0134),(0.0857,0.0167),(0.2044,0.0307),(0.2569,0.0381),(0.2694,0.0380),(0.2757,0.0359),(0.2784,0.0337)],[(-0.2798,-0.0275),(-0.2799,0.0050),(-0.2783,0.0137),(-0.2718,0.0268),(-0.2643,0.0326),(-0.2593,0.0342),(-0.2443,0.0342),(-0.2306,0.0317),(-0.1506,0.0110),(-0.1231,0.0057),(-0.1043,0.0057),(-0.0968,0.0073),(-0.0768,0.0164),(-0.0656,0.0167),(-0.0552,0.0112),(-0.0501,0.0050),(-0.0516,-0.0013),(-0.0556,-0.0053),(-0.0731,-0.0153),(-0.0843,-0.0180),(-0.2581,-0.0394),(-0.2681,-0.0393),(-0.2743,-0.0372),(-0.2770,-0.0350)],[(-0.2118,-0.1856),(-0.2271,-0.1650),(-0.2348,-0.1463),(-0.2348,-0.1350),(-0.2333,-0.1300),(-0.2249,-0.1200),(-0.1931,-0.1048),(-0.1268,-0.0790),(-0.0968,-0.0640),(-0.0825,-0.0513),(-0.0731,-0.0334),(-0.0643,-0.0254),(-0.0493,-0.0244),(-0.0431,-0.0264),(-0.0412,-0.0313),(-0.0431,-0.0393),(-0.0553,-0.0600),(-0.1856,-0.1818),(-0.1956,-0.1889),(-0.2006,-0.1905),(-0.2056,-0.1902)],[(0.2409,-0.1475),(0.2287,-0.1650),(0.2132,-0.1790),(0.2044,-0.1827),(0.1932,-0.1828),(0.1844,-0.1790),(0.1726,-0.1688),(0.1275,-0.1138),(0.0969,-0.0795),(0.0782,-0.0661),(0.0682,-0.0623),(0.0519,-0.0590),(0.0438,-0.0538),(0.0389,-0.0438),(0.0394,-0.0328),(0.0432,-0.0308),(0.0594,-0.0307),(0.0749,-0.0350),(0.2244,-0.1173),(0.2385,-0.1263),(0.2434,-0.1313),(0.2449,-0.1375)],[(-0.0618,-0.2755),(-0.0843,-0.2690),(-0.0972,-0.2625),(-0.1071,-0.2538),(-0.1108,-0.2463),(-0.1123,-0.2363),(-0.1090,-0.2263),(-0.0983,-0.2063),(-0.0566,-0.1413),(-0.0416,-0.1138),(-0.0363,-0.0963),(-0.0363,-0.0800),(-0.0387,-0.0688),(-0.0365,-0.0588),(-0.0306,-0.0523),(-0.0193,-0.0470),(-0.0156,-0.0488),(-0.0140,-0.0513),(-0.0091,-0.0675),(-0.0075,-0.0775),(-0.0428,-0.2613),(-0.0459,-0.2700),(-0.0490,-0.2738),(-0.0531,-0.2755)],[(0.1082,-0.2615),(0.0832,-0.2693),(0.0682,-0.2705),(0.0532,-0.2653),(0.0457,-0.2555),(0.0414,-0.2275),(0.0374,-0.1538),(0.0337,-0.1225),(0.0272,-0.1025),(0.0200,-0.0913),(0.0082,-0.0791),(0.0052,-0.0725),(0.0055,-0.0613),(0.0093,-0.0525),(0.0119,-0.0499),(0.0169,-0.0498),(0.0219,-0.0523),(0.0331,-0.0613),(0.0397,-0.0688),(0.1107,-0.2195),(0.1197,-0.2413),(0.1200,-0.2500),(0.1169,-0.2568)]]}
def my_x(S,m):
    """SUV électrique compact 5 portes (2020-2024), sans marque ni logo : mêmes outils que mu_x, contours relevés sur le plan coté (MYP) puis projetés sur la caisse :
    vitres de portes et de custode sans cadre, pare-brise, lunette, toit vitré, poignées affleurantes, phares et feux de jour bas, entrée d'air basse, lèvre noire, diffuseur, feux arrière"""
    mm_(m);L=S['L'];PA=m['PA'];GL=m['GL'];LH=m['LH'];LT=m['LT']
    GB=M('grillebg',(.008,.008,.008),0,.6);BK=M('bumpblk',(.025,.025,.028),0,.55)
    for sd in(1,-1):
        mu_mirror(S,m,PA,sd,MIRFY,MIRRY,clip=True)
    for k in('gl1','gl2','gl3'):mu_p(S,k,'glassd',GL,.004,bez=GB,bw=.012,D=MYP)
    mu_p(S,'wscr','glassw',GL,.004,bez=GB,bw=.02,gz=.12,D=MYP)
    mu_p(S,'rglass','glassr',GL,.004,bez=GB,bw=.008,gz=.2,xf=1,D=MYP)
    mu_p(S,'roofg','glassr',GL,.0035,bez=GB,bw=.008,D=MYP)
    for k,g in(('hdl1',.0002),('hdl2',0.)):mu_p(S,k,'hdl',PA,.004,h=.005,bez=GB,bw=.003,D=MYP,gr=g)   # gr : contour agrandi de 0,2 mm (poignée avant, 10 px de haut à 400 px/m)
    mu_p(S,'rep','mark',GB,.004,D=MYP)
    mu_p(S,'hl','hl',LH,.006,bez=GB,bw=.004,D=MYP)
    mu_p(S,'fog','hl',LH,.005,bez=GB,bw=.003,D=MYP)
    mu_p(S,'intake','grille',GB,.005,D=MYP)
    mu_p(S,'lip','bumper',BK,.004,xl=1.8,dmr=.02,dk=1.,dmhit=2,D=MYP)
    mu_p(S,'tl','tl',LT,.006,bez=GB,bw=.004,D=MYP)
    mu_p(S,'spoil','spoiler',PA,.004,h=.005,bez=GB,bw=.003,dmr=.03,D=MYP)
    mu_p(S,'diff','bumpr',BK,.006,xl=-1.75,dmr=.02,dk=1.,dmhit=2,D=MYP)
    box('floorp',.58,1.32,.10,(-1.41,0,.217),m['TR'],.01,seg=1)   # fond de caisse (batterie) entre les roues : bas de la vue arrière du plan (z .167, garde au sol officielle), caché dans le disque de roue en vue de profil
    mu_lines(S,m,MYL,[],{})
def DS(L,pts):return sorted([(round(L/2-p[0],4),)+tuple(p[1:]) for p in pts])   # [(d depuis le nez, ...)] -> [(x, ...)]
def DR(L,rs):return [(round(L/2-b,4),round(L/2-a,4)) for a,b in rs]
def DX(L,ds):return [round(L/2-d,4) for d in ds]
def V2(L,W,**k):d=dict(L=L,W=W,cam=37,tz=.75);d.update(k);return d
def rv_tailz(L):
    """rv : arrondi en plan des angles hauts de l'arrière (au-dessus de z .72) : largeur relative selon la distance st à l'extrémité arrière"""
    ts=[0,.17,.19,.21,.24,.28,.33,.40,9.];fs=[.69,.69,.74,.81,.89,.94,.99,1.,1.]
    def f(x,z):
        st=x+L/2;b=min(1.,max(0.,(z-.52)/.38));b=b*b*(3-2*b)
        return 1.-(1.-float(np.interp(st,ts,fs)))*b
    return f
SHARP=('cy',)
def _rmp(v,a,b):
    t=min(1.,max(0.,(v-a)/(b-a)));return t
# NS-BEGIN : surface du nez (capot, ailes, bord avant) = B-spline cubique uniforme (coefficients en mm), ajustée par moindres carrés avec une pénalité de plaque mince sur les contraintes 3D du plan coté
# (ellipse du phare des trois vues, joint de capot, pli, crête d'aile, joint aile/bouclier, silhouette de profil) ; noeuds x 0.80 + 0.10 i, y 0.08 j (symétrique)
NSX0,NSHX,NSHY=0.80,0.10,0.08
NS=np.array([
    [1025.7,1004.9,1014.2,1001.0,1009.2,978.8,995.4,913.1,936.2,919.5,921.0,698.1,931.8,-785.4],
    [965.2,966.5,964.9,966.0,961.3,965.4,943.7,938.2,873.0,919.2,916.5,735.3,809.8,722.1],
    [865.4,865.7,866.5,867.4,869.9,871.4,878.1,878.4,881.7,833.1,862.9,865.1,816.5,829.3],
    [860.0,861.6,861.3,863.5,864.2,868.0,867.9,871.7,887.7,859.5,836.6,850.6,854.5,824.7],
    [841.8,838.2,841.5,840.2,847.3,846.9,854.8,879.7,870.8,844.0,848.7,825.7,809.1,815.3],
    [818.9,819.1,819.0,820.0,822.8,829.7,841.7,849.7,853.9,858.2,837.4,777.7,792.7,755.6],
    [788.1,788.0,788.5,788.8,793.6,805.7,821.2,838.9,846.4,841.3,843.3,780.6,743.7,715.5],
    [758.9,758.8,758.9,759.3,765.8,782.5,803.1,824.9,834.4,833.7,826.6,779.3,707.3,621.8],
    [729.7,730.1,729.7,730.2,738.4,758.0,781.6,805.5,828.1,827.1,848.3,839.6,695.8,669.3],
    [701.4,701.0,700.6,700.6,711.6,732.8,756.7,789.7,823.1,836.4,781.6,775.4,763.2,646.4],
    [670.5,671.8,670.0,671.4,685.9,714.1,726.6,787.0,806.1,709.4,600.3,722.7,672.0,763.0],
    [642.7,639.1,638.8,640.2,672.6,710.6,718.6,745.4,670.4,572.6,600.3,685.1,571.2,682.6],
    [603.9,611.0,608.5,616.8,650.4,695.9,638.7,601.1,563.4,558.1,604.1,565.8,584.3,995.0],
    [615.3,598.8,585.2,586.7,651.3,620.3,565.6,558.1,544.5,581.1,579.7,574.3,580.2,-3831.3],
    [591.7,576.3,564.6,564.8,553.0,537.5,543.3,537.7,548.5,551.3,538.6,560.4,358.7,0.0],
    [504.5,505.2,513.1,504.7,492.3,491.7,498.4,491.9,483.4,492.9,588.7,492.8,-711.4,0.0],
    [405.0,417.3,423.4,431.4,430.6,415.7,407.1,446.2,502.7,533.3,17.3,-357882060.4,-0.0,0.0],
    [346.2,329.2,373.5,366.3,352.9,375.0,467.8,212.1,-10361249.8,0.0,0.0,0.0,0.0,0.0]
],float)
# NS-END
def _bsp(t):
    t=np.abs(t);return np.where(t<1,(4-6*t**2+3*t**3)/6,np.where(t<2,(2-t)**3/6,0.))
def nose_rc(x,y):
    """surface du dessus du nez (capot, ailes, bord avant) : B-spline cubique de coefficients NS (mm), symétrique en y ; x en m, y en m -> z en m"""
    bx=_bsp((x-NSX0)/NSHX-(np.arange(NS.shape[0])-1));j=np.arange(NS.shape[1]);t=abs(y)/NSHY
    by=_bsp(t-j)+np.where(j>=1,_bsp(t+j),0.)
    return float(bx@NS@by)/1000.
def deck_rc(x,y,dz=1.):
    """911 : pont arrière presque plat jusqu'au joint du capot moteur (y 0,5) puis épaule qui retombe : au-dessus de la coque lissée d'origine (bombé de 11 cm au joint), le plan coté place
    le bord du verre, la grille et le bord arrière du capot (vues de dessus et de dos) jusqu'à 5 cm plus haut à y 0,45 ; correction nulle sur l'axe et vers la silhouette ;
    dz : hauteur du point au-dessus de la ceinture (les points d'épaule, sous la ceinture, ne reçoivent que le relèvement de l'épaule arrière)"""
    t=abs(y);d=0.
    if dz>.002:
        A=float(np.interp(x,[-2.15,-2.0,-1.9,-1.7,-1.56,-1.5,-1.3,-1.1],[0.,.05,.054,.044,.023,.016,.006,0.]))
        Dc=float(np.interp(x,[-2.05,-1.96,-1.93,-1.85,-1.75,-1.62,-1.54,-1.51,-1.46,-1.40],[0.,.006,.010,.006,.001,.002,.007,.008,.004,0.]))   # léger creux sur l'axe (bord du verre, bord arrière du capot : plan coté, vue de dos)
        d=A*float(sstep((t-.2)/.3))*(1-float(sstep((t-.65)/.2)))-Dc*(1-float(sstep(t/.22)))
    Ex=float(np.interp(x,[-2.15,-2.0,-1.9,-1.84,-1.78,-1.7],[0.,.06,.09,.094,.05,0.]))                                                          # épaule arrière : le joint capot moteur / aile (#26 dessus, #29 dos) passe 6 cm plus haut que la coque d'origine
    return d+Ex*(1. if dz>-.02 else float(sstep((dz+.14)/.12)))*float(sstep((t-.52)/.16))*(1-float(sstep((t-.8)/.08)))
_HRC={}
def hood_rc(d,u):
    """911 : capot avant en cuvette (centre plus bas, bords relevés) entre deux ailes plus hautes dont la crête suit le joint du capot (y .40 au nez -> .66 au pare-brise) ;
    au-delà de la crête l'aile retombe d'un cran net (jusqu'à 10 cm vers l'optique) puis reste à plat sous le phare, comme le plan coté (hauteur de l'ellipse du phare
    relevée sur les trois vues, écart de 9 mm en moyenne) ; derrière le phare le flanc retombe en pente vers la paroi"""
    if not _HRC:                                                                                                  # courbes lissées (cubique monotone) : des interpolations linéaires laissent des plis qui ondulent les reflets du capot
        _HRC['yc']=pchip(list(zip([.1,.35,.5,.68,.84,1.1,1.4],[.40,.50,.53,.57,.62,.65,.66])))
        _HRC['Hc']=pchip(list(zip([.04,.15,.35,.514,.676,.844,1.082,1.32,1.45,1.6],[0,.03,.071,.089,.10,.089,.052,.003,0,0])))
        _HRC['so']=pchip(list(zip([.1,.5,.9],[.12,.2,.38])))
        _HRC['Dm']=pchip(list(zip([.1,.34,.52,.68,.85],[.03,.104,.10,.01,0.])))
        _HRC['w']=pchip(list(zip([.1,.34,.52,.68,.85],[.05,.044,.035,.035,.05])))
    kw=1-float(sstep((d-1.5)/.12))                                                                                 # fenêtre : la forme de capot s'arrête au pare-brise (sinon la chute d'aile de 3 cm se retrouve sur tout le pont arrière et y plisse la caisse)
    if kw<=0:return 0.
    yc=float(_HRC['yc'](d));Hc=float(_HRC['Hc'](d))
    y=u*.88
    if y<=yc:f=Hc*(y/yc)**2.2
    else:
        dy=y-yc;so=float(_HRC['so'](d));lam=float(sstep((.9-d)/.25))      # lam : 1 devant, 0 derrière le phare
        Dm=float(_HRC['Dm'](d));w=float(_HRC['w'](d))
        f=max(Hc-((1-lam)*so*dy+lam*Dm*(1-math.exp(-dy/w))),-.03)
    f-=.02*math.exp(-((d-1.40)/.045)**2)*float(sstep((u-.55)/.25))                                              # creux de cowl : sans lui l'aile fait une bosse de 2 cm à la jonction capot / base de pare-brise (x .86)
    return VOL*f*kw
def hood_sp(d,u):
    """A110 : nervure centrale en V qui s'élargit vers le pare-brise, galbes d'ailes au-dessus des phares"""
    A=_rmp(d,.04,.40)*(1-.6*_rmp(d,.9,1.33))*(1-_rmp(d,1.45,1.95))   # s'éteint avant le pare-brise : le gabarit de capot sert aussi au pont arrière
    f=0. if u<.56 else (.045*math.sin(math.pi/2*_rmp(u,.56,.78)) if u<.78 else .045*(1-.6*_rmp(u,.78,1.)**1.6))
    us=.13+.30*_rmp(d,.10,1.33);sp=.032*_rmp(d,.10,.30)*(1-_rmp(u,us,us+.06))*(1-_rmp(d,1.45,1.95))
    return VOL*(A*f+sp)
def hood_ht(d,u):
    """Clio V : plateau central aux arêtes convergeant vers la calandre, gorge puis crête d'aile"""
    up=.24+.40*_rmp(d,.12,1.10);k=_rmp(d,.10,.26)
    pl=.030*(1-_rmp(u,up,up+.05));ch=-.012*math.sin(math.pi*_rmp(u,up+.05,.86)) if u>up+.05 else 0.
    cr=.014*_rmp(u,.82,.90)*(1-.4*_rmp(u,.93,1.))
    return VOL*k*(pl+ch+cr)
def hood_wg(d,u):
    """Passat B9 : capot coquille, bossage central tendu entre deux arêtes vives, épaule d'aile"""
    uc=.44+.14*_rmp(d,.2,1.40);k=_rmp(d,.12,.30)
    return VOL*k*(.028*(1-_rmp(u,uc,uc+.045))-.008*math.sin(math.pi*_rmp(u,uc+.045,.88))+.010*_rmp(u,.84,.90))
def hood_gg(d,u):
    """Golf IV : capot coquille, plateau central discret entre deux arêtes qui s'écartent de la calandre vers les montants"""
    uc=.34+.13*_rmp(d,.12,1.26);return _rmp(d,.13,.26)*.010*(1-_rmp(u,uc,uc+.07))
def hood_f6(d,u):
    """F-650 : capot basculant à plateau central large, flancs tombants vers l'épaule des ailes (arête marquée), retour vertical sur la face"""
    k=_rmp(d,.12,.22)*(1-_rmp(d,1.20,1.29));t=_rmp(u,.68,1.)
    dome=.022*(1-_rmp(u,.36,.40))*_rmp(d,.13,.30)*(1-_rmp(d,1.05,1.22))          # bossage central à arêtes vives
    return k*(-.17*(1-math.sqrt(max(0.,1-t*t))))+dome
def hood_hl(d,u):
    """Hilux : capot à bossage central large (plateau de la largeur de la calandre, flancs inclinés), épaule d'aile légèrement relevée"""
    k=_rmp(d,.10,.32)*(1-.30*_rmp(d,1.10,1.38));uc=.40+.10*_rmp(d,.2,1.2)
    return VOL*k*(.026*(1-_rmp(u,uc-.14,uc))+.008*_rmp(u,.78,.9)*(1-.5*_rmp(u,.92,1.)))
def hood_rd(d,u):
    """Defender L663 : plateau central surélevé aux bords nets, de l'avant du capot jusqu'au pare-brise"""
    return _rmp(d,.05,.30)*.022*(1-_rmp(u,.50,.56))
def hood_vv(d,u):
    """Volvo 240 : capot plat à plateau central surélevé de la largeur de la calandre"""
    return _rmp(d,.13,.20)*.024*(1-_rmp(u,.47,.51))
def hood_x4(d,u):
    """Land Cruiser 70 (2023) : large plateau central surélevé entre deux arêtes, et sur lui un bossage étroit qui naît au premier tiers
    (écope ouverte vers l'avant) et file jusqu'au pare-brise"""
    return VOL*(.025*_rmp(d,.13,.22)*(1-_rmp(u,.64,.72))+.035*_rmp(d,.55,.61)*(1-_rmp(u,.17,.25)))
def hood_tg(d,u):
    """Kodiaq II : bossage central tendu entre deux arêtes vives nées aux coins hauts de la calandre, qui s'écartent vers le pare-brise ; épaule d'aile"""
    uc=.42+.17*_rmp(d,.12,1.40);k=_rmp(d,.05,.22)
    return VOL*k*(.026*(1-_rmp(u,uc,uc+.03))-.006*math.sin(math.pi*_rmp(u,uc+.03,.86))+.009*_rmp(u,.84,.90))
def hood_mv(d,u):
    """Mustang GT : bossage central plat (arêtes à 60 % de la demi-largeur du capot : lignes D15/D19 du plan coté, du bas du pare-brise à la prise d'air), flancs en pente vers les ailes"""
    k=_rmp(d,.22,.40)*(1-_rmp(d,1.42,1.56));return VOL*k*.045*u*u*(1-_rmp(u,.60,.665))
def hood_rv(d,u):
    """Urus : plateau central en hexagone bordé de deux arêtes vives qui partent des coins intérieurs des phares et s'écartent vers le pare-brise,
    creux de part et d'autre, crête d'aile marquée au-dessus des phares"""
    uc=.40+.10*_rmp(d,.25,1.45);k=_rmp(d,.06,.30)*(1-_rmp(d,1.45,1.70))   # le relief du capot s'arrête au bas du pare-brise (pas sur le hayon)
    return VOL*k*(.022*(1-_rmp(u,uc,uc+.025))-.010*math.sin(math.pi*_rmp(u,uc+.025,.80))+.012*math.sin(math.pi*_rmp(u,.76,.98)))
def hood_rr(d,u):
    """Range Rover L460 : capot coquille lisse, léger bombé central, arête douce vers la ligne de fermeture sur l'aile"""
    k=_rmp(d,.06,.30);return VOL*k*(.012*(1-_rmp(u,.30,.62))+.006*_rmp(u,.86,.93)*(1-_rmp(u,.95,1.)))
def hood_dt(d,u):
    """Duster 3 : bossage central trapézoïdal (plus étroit à l'avant) bordé de deux arêtes, nervures latérales vers les ailes"""
    k=_rmp(d,.12,.34)*(1-.4*_rmp(d,1.25,1.42));uc=.26+.12*_rmp(d,.15,1.30)
    return VOL*k*(.022*(1-_rmp(u,uc,uc+.05))+.008*_rmp(u,.62,.68)*(1-_rmp(u,.74,.82)))
def hood_sd(d,u):
    """Challenger : deux larges bossages (|y| de .10 à .60 m) un peu plus hauts que le canal central et que les côtés, de l'avant des extracteurs au pare-brise"""
    k=_rmp(d,.25,.48)*(1-_rmp(d,1.30,1.46));w=_rmp(u,.09,.15)*(1-_rmp(u,.66,.74))
    return -VOL*.009*k*(1-w)
def SPEC(id):
    S=SPEC0(id);S['id']=id
    if id in SHARP:
        e=list(S['endF']);e[0]*=.8;e[1]+=(1-e[1])*.3;e[2]*=.6
        if len(e)>3:e[3]+=.8
        S['endF']=tuple(e);S['hedge']=S.get('hedge',.03)*.6;Lh=S['L']/2
        S['topx']=[(q[0],q[1],(q[2]*.55 if q[0]>Lh-.75 else q[2])) for q in S['topx']]
    uc=lambda x:U(S,x)   # x -> u (pour l'intérieur et les métadonnées de jeu)
    S['sidex']=sorted(S['sidex']);S['screenx']=sorted(S['screenx'])
    S['screens']=[(uc(a),uc(b)) for a,b in S['screenx']];S['side']=[(uc(a),uc(b)) for a,b in S['sidex']];S['seams']=[uc(x) for x in sorted(S.get('seamsm',S['seamsx']))]   # seamsm : lignes d'ouvrants du jeu quand elles diffèrent des rainures modelées (seamsx)
    S['gh']=(uc(S['ghx'][0]),uc(S['ghx'][1]))
    return S
def SPEC0(id):
    if id=='cy':   # Porsche Cayenne Coupé restylé (2024) : profil, face et arrière relevés sur le dessin coté (dimensions.com) et sur photos (caméras reconstituées), pavillon fuyant, hanches larges
        L=4.931
        return V2(L,1.983,col=(.10,.11,.12),cam=37,tz=.85,camh=1.75,exl=.06,exr=.05,flare=.004,lipw=.022,archgx=.067,archgz=.067,noglass=True,rim='cay',track=(1.594,1.594),inner0=.62,
         topx=DS(L,[(0,0.79,0),(0.02,0.84,0.02),(0.07,0.862,0.04),(0.15,0.902,0.06),(0.3,0.9764,0.1),(0.5,1.0441,0.2),(0.8,1.1066,0.4),(1,1.1356,0.4),(1.2,1.1561,0.3),(1.42,1.1502,0.08),(1.5,1.2381,0.1),(1.7,1.3569,0.2),(1.9,1.4658,0.3),(2.1,1.568,0.3),(2.3,1.6426,0.5),(2.6,1.674,0.9),(2.9,1.6776,0.9),(3.2,1.6672,0.9),(3.6,1.64,0.7),(3.9,1.585,0.5),(4.156,1.5,0.15),(4.31,1.417,0.1),(4.515,1.3215,0.1),(4.72,1.226,0.1),(4.803,1.17,0.06),(4.864,1.1,0.05),(4.895,0.95,0.05),(4.926,0.78,0.08),(4.931,0.62,0)]),
         beltx=DS(L,[(0,0.75),(0.3,0.93),(0.6,1.03),(1.0,1.09),(1.4,1.14),(1.8,1.165),(2.4,1.172),(3.0,1.19),(3.5,1.21),(3.9,1.215),(4.31,1.2),(4.618,1.17),(4.823,1.12),(4.931,1.0)]),
         botx=DS(L,[(0,0.45),(0.08,0.36),(0.2,0.3221),(0.35,0.2519),(0.5,0.2195),(0.6,0.2195),(4.207,0.2195),(4.31,0.2195),(4.515,0.246),(4.618,0.26),(4.72,0.3),(4.823,0.325),(4.926,0.418),(4.931,0.43)]),
         widx=DS(L,[(0,0.17),(0.004,0.27),(0.01,0.32),(0.02,0.365),(0.035,0.4907),(0.055,0.542),(0.08,0.5894),(0.12,0.6476),(0.17,0.7215),(0.23,0.8084),(0.3,0.905),(0.4,0.9563),(0.45,0.9682),(0.7,0.982),(0.9,0.9884),(1.1,0.9898),(1.3,0.9882),(1.5,1.0046),(1.7,1.01),(1.9,1.004),(2.1,1),(2.5,0.9931),(3.1,0.9928),(3.4,1.0038),(3.7,0.9867),(3.9,0.9837),(4.105,0.986),(4.31,0.9889),(4.515,0.9578),(4.618,0.9078),(4.72,0.842),(4.823,0.692),(4.874,0.521),(4.9,0.389),(4.915,0.12),(4.926,0.05),(4.931,0.03)]),
         shl=DS(L,[(0,.03),(0.6,.04),(1.0,.075),(1.4,.105),(1.6,.11),(2.0,.10),(3.2,.12),(3.5,.14),(4.0,.12),(4.3,.12),(4.5,.18),(4.7,.26),(4.931,.28)]),
         crx=DS(L,[(0,.80),(1.5,.95),(4.0,1.00),(4.931,1.0)]),crd=.008,lod=-.008,
         roofw=DS(L,[(0,0.6615),(2.6,0.6615),(3.3,0.6517),(3.8,0.6174),(4.1,0.5782),(4.4,0.5449),(4.931,0.5449)]),dsill=.049,crown=.03,rwid=.12,tuck=.13,tw=.65,shp=.9,endF=(.06,.95,.040,3.0),endR=(.06,.95,.025,3.0),hcam=-.02,hedge=.03,
         stx=DX(L,[.03,.06,.10,.16,.25,4.61,4.64,4.66,4.68,4.70,4.75,4.80,4.85,4.90,4.92]),
         seamsx=DX(L,[1.585]),seamsm=DX(L,[1.585,2.72,3.80]),sidex=DR(L,[(1.75,2.80),(2.86,3.92)]),screenx=DR(L,[(1.55,2.17),(4.25,4.61)]),ghx=(L/2-3.95,L/2-1.58),roofx=L/2-2.6,extras=[cy_x])
    if id=='rv':   # Lamborghini Urus (2018-2022) : profil, vitrages, ouvrants et accessoires relevés sur trois vues calibrées (profil, face, arrière), cotes Lamborghini
        L=5.112
        return V2(L,2.016,col=(.04,.16,.10),cam=37,tz=.85,camh=1.7,exl=.07,noglass=True,rim='rv',track=(1.695,1.710),flare=0.,lipw=.014,
         topx=DS(L,[(0,.46,0),(.02,.56,.02),(.06,.70,.03),(.11,.835,.05),(.23,.915,.08),(.36,.965,.3),(.66,1.04,.6),(.92,1.09,.6),(1.19,1.135,.4),(1.50,1.175,.05),(2.28,1.585,.3),(2.90,1.638,.9),(3.50,1.605,.9),(4.10,1.515,.5),(4.25,1.472,.15),(4.415,1.375,.05),(4.50,1.322,0),(4.58,1.285,0),(4.665,1.250,0),(4.75,1.224,0),(4.83,1.208,.02),(4.90,1.206,.03),(4.943,1.205,.03),(4.954,1.12,.03),(4.952,.90,.03),(4.960,.76,.03),(4.975,.69,.03),(5.025,.665,.03),(5.075,.63,.03),(5.112,.56,0)]),
         beltx=DS(L,[(0,.80),(.3,.93),(.7,1.035),(1.2,1.12),(1.5,1.13),(1.9,1.128),(2.1,1.134),(2.58,1.158),(2.84,1.174),(3.155,1.19),(3.63,1.222),(3.88,1.245),(4.0,1.262),(4.3,1.25),(4.7,1.20),(5.112,1.10)]),
         botx=DS(L,[(0,.27),(.08,.23),(.5,.22),(.9,.24),(1.5,.22),(3.6,.20),(4.4,.24),(4.85,.30),(5.0,.33),(5.08,.35),(5.112,.37)]),
         widx=DS(L,[(0,.143),(.03,.252),(.05,.326),(.08,.444),(.10,.512),(.13,.630),(.16,.742),(.19,.854),(.22,.897),(.25,.915),(.30,.93),(.40,.945),(.60,.97),(1.0,.993),(2.0,.985),(3.3,.995),(4.0,1.008),(4.5,.99),(4.75,.968),(4.85,.945),(4.90,.92),(4.93,.86),(4.96,.74),(4.995,.60),(5.04,.47),(5.085,.34),(5.112,.25)]),
         crx=DS(L,[(0,.86),(1.0,.95),(2.6,.98),(3.6,1.02),(4.3,1.05),(5.112,1.0)]),crd=DS(L,[(0,.006),(.5,.006),(.8,.02),(1.1,.03),(1.45,.022),(1.9,.012),(2.5,.008),(3.8,.016),(4.6,.012),(5.112,.006)]),lod=DS(L,[(0,-.01),(.55,-.01),(.85,.012),(1.1,.016),(1.45,.008),(1.8,-.01),(5.112,-.01)]),
         archx=[(.07,.02),(.085,.025)],
         roofw=DS(L,[(0,.71),(2.2,.71),(3.0,.62),(3.6,.611),(4.2,.60),(4.8,.589),(5.112,.589)]),crown=.03,tuck=.05,shl=DS(L,[(0,.06),(.25,.075),(.45,.11),(.7,.12),(1.0,.095),(1.4,.068),(2.8,.065),(3.4,.158),(3.9,.219),(4.3,.24),(4.55,.207),(4.7,.13),(4.85,.10),(5.112,.10)]),shp=DS(L,[(0,1.8),(2.8,1.8),(3.4,1.65),(3.9,1.913),(4.4,2.194),(4.9,1.8),(5.112,1.8)]),dsill=DS(L,[(0,.03),(2.8,.03),(3.4,.018),(4.0,.06),(5.112,.06)]),tw=.38,tailz=rv_tailz(L),endF=(.30,.84,.03,2.6),endR=(.26,.88,.03,3.0),hcam=DS(L,[(0,.035),(4.5,.035),(4.8,.012),(5.112,.0)]),hedge=DS(L,[(0,.03),(4.0,.03),(4.3,.081),(4.6,.072),(4.9,.03),(5.112,.03)]),
         stx=DX(L,[.012,.03,.06,.10,.15,4.56,4.70,4.85,4.95,5.00,5.03,5.06,5.08,5.10]),
         seamsx=DX(L,[1.63,2.765,3.91]),sidex=DR(L,[(1.95,2.76),(2.83,3.88),(3.91,4.05)]),screenx=DR(L,[(1.50,2.28),(4.58,4.95)]),ghx=(L/2-4.05,L/2-1.50),roofx=L/2-2.9,
         hoodu=[.95,.90,.84,.78,.70,.62,.56,.52,.48,.44,.36,.24,.12,0.],hoodf=hood_rv,extras=[rv_x])
    if id=='tg':   # Škoda Kodiaq (2e génération, 2024) : silhouettes des quatre vues relevées sur le plan coté (the-blueprints.com, Kodiaq 2024), cotes Škoda
        L=4.758
        return V2(L,1.864,col=(.20,.30,.24),cam=37,tz=.85,camh=1.75,exl=.07,noglass=True,nogroove=True,rim='tg',track=(1.586,1.575),flare=0.,lipw=.014,
         archx=[(.026,.092),(.016,.092)],
         topx=DS(L,[(0.0000,0.6200,0),(0.0090,0.6600,0),(0.0290,0.6900,0),(0.0390,0.7500,0),(0.0430,0.9000,0),(0.0490,0.9161,0),(0.0740,0.9386,0),(0.0990,0.9583,0),(0.1240,0.9756,0),(0.1490,0.9907,0),(0.1740,1.0040,0),(0.1990,1.0157,0),(0.2240,1.0261,0),(0.2490,1.0352,0),(0.2740,1.0433,0),(0.2990,1.0506,0),(0.3240,1.0571,0),(0.3490,1.0631,0),(0.3740,1.0686,0),(0.3990,1.0736,0),(0.4240,1.0784,0),(0.4490,1.0830,0),(0.4740,1.0873,0),(0.4990,1.0915,0),(0.5240,1.0956,0),(0.5490,1.0996,0),(0.5740,1.1035,0),(0.5990,1.1073,0),(0.6240,1.1110,0),(0.6490,1.1146,0),(0.6740,1.1182,0),(0.6990,1.1216,0),(0.7240,1.1249,0),(0.7490,1.1280,0),(0.7740,1.1310,0),(0.7990,1.1338,0),(0.8240,1.1364,0),(0.8490,1.1387,0),(0.8740,1.1409,0),(0.8990,1.1428,0),(0.9240,1.1445,0),(0.9490,1.1459,0),(0.9740,1.1472,0),(0.9990,1.1482,0),(1.0240,1.1492,0),(1.0490,1.1499,0),(1.0740,1.1507,0),(1.0990,1.1514,0),(1.1240,1.1523,0),(1.1490,1.1533,0),(1.1740,1.1546,0),(1.1990,1.1564,0),(1.2340,1.2064,0),(1.2590,1.2192,0),(1.2840,1.2320,0),(1.3090,1.2450,0),(1.3340,1.2580,0),(1.3590,1.2711,0),(1.3840,1.2842,0),(1.4090,1.2974,0),(1.4340,1.3107,0),(1.4590,1.3240,0),(1.4840,1.3374,0),(1.5090,1.3509,0),(1.5340,1.3644,0),(1.5590,1.3780,0),(1.5840,1.3917,0),(1.6090,1.4054,0),(1.6340,1.4192,0),(1.6590,1.4331,0),(1.6840,1.4470,0),(1.7090,1.4610,0),(1.7340,1.4751,0),(1.7590,1.4892,0),(1.7790,1.5135,0),(1.8040,1.5257,0),(1.8290,1.5369,0),(1.8540,1.5471,0),(1.8790,1.5566,0),(1.9040,1.5652,0),(1.9290,1.5731,0),(1.9540,1.5804,0),(1.9790,1.5871,0),(2.0040,1.5932,0),(2.0290,1.5988,0),(2.0540,1.6039,0),(2.0790,1.6086,0),(2.1040,1.6128,0),(2.1290,1.6168,0),(2.1540,1.6204,0),(2.1790,1.6237,0),(2.2040,1.6267,0),(2.2290,1.6294,0),(2.2540,1.6320,0),(2.2790,1.6343,0),(2.3040,1.6365,0),(2.3290,1.6385,0),(2.3540,1.6403,0),(2.3790,1.6420,0),(2.4040,1.6436,0),(2.4290,1.6451,0),(2.4540,1.6464,0),(2.4790,1.6477,0),(2.5040,1.6489,0),(2.5290,1.6500,0),(2.5540,1.6510,0),(2.5790,1.6520,0),(2.6040,1.6529,0),(2.6290,1.6537,0),(2.6540,1.6545,0),(2.6790,1.6552,0),(2.7040,1.6559,0),(2.7290,1.6565,0),(2.7540,1.6571,0),(2.7790,1.6576,0),(2.8040,1.6580,0),(2.8290,1.6585,0),(2.8540,1.6588,0),(2.8790,1.6591,0),(2.9040,1.6594,0),(2.9290,1.6595,0),(2.9540,1.6597,0),(2.9790,1.6598,0),(3.0040,1.6598,0),(3.0290,1.6597,0),(3.0540,1.6596,0),(3.0790,1.6595,0),(3.1040,1.6592,0),(3.1290,1.6589,0),(3.1540,1.6586,0),(3.1790,1.6581,0),(3.2040,1.6577,0),(3.2290,1.6571,0),(3.2540,1.6565,0),(3.2790,1.6558,0),(3.3040,1.6550,0),(3.3290,1.6542,0),(3.3540,1.6534,0),(3.3790,1.6524,0),(3.4040,1.6514,0),(3.4290,1.6503,0),(3.4540,1.6492,0),(3.4790,1.6480,0),(3.5040,1.6468,0),(3.5290,1.6455,0),(3.5540,1.6442,0),(3.5790,1.6428,0),(3.6040,1.6413,0),(3.6290,1.6398,0),(3.6540,1.6383,0),(3.6790,1.6367,0),(3.7040,1.6351,0),(3.7290,1.6334,0),(3.7540,1.6317,0),(3.7790,1.6300,0),(3.8040,1.6282,0),(3.8290,1.6264,0),(3.8540,1.6245,0),(3.8790,1.6226,0),(3.9040,1.6207,0),(3.9290,1.6187,0),(3.9540,1.6166,0),(3.9790,1.6146,0),(4.0040,1.6124,0),(4.0290,1.6102,0),(4.0540,1.6080,0),(4.0790,1.6056,0),(4.1040,1.6032,0),(4.1290,1.6007,0),(4.1540,1.5981,0),(4.1790,1.5954,0),(4.2040,1.5925,0),(4.2290,1.5895,0),(4.2540,1.5864,0),(4.2790,1.5830,0),(4.3040,1.5795,0),(4.3290,1.5758,0),(4.3540,1.5718,0),(4.3790,1.5675,0),(4.4040,1.5630,0),(4.4290,1.5581,0),(4.4570,1.5200,0),(4.4660,1.4400,0),(4.4790,1.3600,0),(4.5090,1.3000,0),(4.5590,1.2620,0),(4.6090,1.2440,0),(4.6640,1.2240,0),(4.6710,1.0000,0),(4.6790,0.9700,0),(4.6890,0.9300,0),(4.7090,0.8850,0),(4.7190,0.8600,0),(4.7310,0.8000,0),(4.7470,0.7300,0),(4.7570,0.6800,0),(4.7580,0.6400,0)]),
         beltx=DS(L,[(0,1.0),(.30,1.07),(1.25,1.135),(1.8,1.135),(2.4,1.15),(2.9,1.17),(3.4,1.20),(3.8,1.215),(4.0,1.235),(4.2,1.25),(4.45,1.26),(4.758,1.24)]),
         botx=DS(L,[ (0.0,0.600),(0.009,0.400),(0.019,0.300),(0.079,0.286),(0.379,0.284),(0.519,0.284),(1.379,0.29),(2.4,.295),(3.279,0.305),(3.379,0.330),(4.079,0.340),(4.299,0.360),(4.469,0.378),(4.619,0.400),(4.669,0.455),(4.739,0.480),(4.754,0.520),(4.758,0.620) ]),
         widx=DS(L,[(0,.42),(.02,.445),(.05,.558),(.08,.638),(.11,.69),(.14,.728),(.17,.763),(.20,.793),(.23,.824),(.26,.854),(.29,.872),(.33,.886),(.38,.894),(.48,.905),(.60,.915),(.72,.922),(.85,.925),(.98,.925),(1.12,.921),(1.30,.913),(1.50,.9075),(3.05,.9075),(3.25,.913),(3.45,.921),(3.62,.925),(3.95,.925),(4.10,.918),(4.28,.906),(4.38,.893),(4.43,.883),(4.49,.870),(4.55,.842),(4.61,.798),(4.64,.764),(4.67,.714),(4.70,.638),(4.73,.516),(4.758,.42)]),
         tw=.6,tuck=.02,shl=DS(L,[(0,.10),(2.4,.11),(3.4,.135),(4.0,.15),(4.4,.15),(4.758,.14)]),shp=3.0,dsill=.015,roofw=.68,bow=.02,crown=.015,rwid=.03,wva=[(.7745,.27),(.7745,.27)],
         endF=(.001,1.,.01),endR=(.001,1.,.01),hcam=.04,hedge=.025,
         screenx=DR(L,[(1.28,2.03),(4.23,4.48)]),sidex=DR(L,[(1.69,2.52),(2.63,3.48),(3.58,4.09)]),hullfix=cowl_tg,seamsx=DX(L,[1.41,2.51,3.55]),ghx=(L/2-4.48,L/2-1.28),roofx=0.,lampx=('hlm','flm','tlb','stop3','rfl'),partmap=dict(fclad='bumper',cing='bumper',cinf='bumper',cinh='bumper',radar='bumper',ouie='bumper',ouief='bumper',rclad='bumpr',kidf='bar',kidg='bar'),
         hoodu=[.95,.90,.85,.80,.75,.70,.65,.60,.56,.52,.48,.44,.40,.30,.20,.10,0.],extras=[tg_x])
    if id=='x3':   # BMW X5 M (F95) : grand SUV sportif, double haricot, épaulement marqué, vitre arrière à contre-coude
        L=4.938;dF=.012;dR=.122     # la caisse lofée va de dF à L-dR ; les pare-chocs sont des volumes à part (chin_loft)
        return V2(L,2.015,col=(.03,.13,.40),cam=37,tz=.85,camh=1.75,exl=.07,flare=.0206,lipw=.022,noglass=True,rim='x5',tyrec=.45,track=(1.685,1.685),archgx=.09,archgz=.088,dashw=.72,dashdx=-.10,dashdz=-.05,hullfix=cowl_x3,lampx=('hlm','rfl'),partmap=dict(cinf='bumper',cing='bumper',cinh='bumper',cinr='bumper',cind='bumper',cinp='bumper',slot='bumper',slotf='bumper',kidf='bar',kidg='bar',dif='bumpr',nch='bumpr',exs='bumpr',exb='bumpr'),loftL=L-dF-dR,loftX=(dR-dF)/2,
         topx=DS(L,[(dF,.36,0),(dF+.002,.60,.01),(dF+.006,.72,.01),(.024,.90,.015),(.039,.96,.02),(.059,.975,.02),(.089,.9925,0),(.109,1.0025,0),(.159,1.0225,0),(.209,1.0361,0),(.259,1.0446,0),(.309,1.0557,0),(.359,1.0618,0),(.409,1.0715,0),(.509,1.094,0),(.609,1.1115,0),(.709,1.129,0),(.809,1.144,0),(.909,1.1565,0),(1.009,1.164,0),(1.109,1.1693,0),(1.209,1.1804,0),(1.309,1.184,0),(1.359,1.1858,.02),
                    (1.409,1.235,0),(1.509,1.3025,0),(1.609,1.37,0),(1.709,1.4325,0),(1.809,1.495,0),(1.909,1.5575,0),(1.959,1.585,0),(2.009,1.6125,0),(2.059,1.64,0),(2.109,1.67,0),(2.159,1.685,0),(2.209,1.695,0),(2.259,1.7075,0),(2.309,1.7175,0),(2.359,1.725,0),(2.409,1.73,0),(2.459,1.7375,0),(2.559,1.744,0),(2.659,1.749,0),(2.759,1.7515,0),(2.909,1.754,0),(3.459,1.754,0),(3.559,1.7515,0),(3.659,1.749,0),(3.759,1.744,0),(3.859,1.739,0),(4.109,1.7165,0),(4.359,1.679,0),
                    (4.41,1.664,.05),(4.769,1.292,.10),(4.815,1.15,.04),(4.828,.80,.03),(L-dR,.64,0)]),
         beltx=DS(L,[(0,1.0),(.5,1.04),(1.0,1.08),(1.4,1.17),(1.65,1.20),(2.5,1.22),(3.41,1.24),(3.89,1.27),(4.09,1.31),(4.5,1.30),(4.938,1.15)]),
         botx=DS(L,[(0,.36),(.15,.31),(.55,.30),(.9,.34),(4.0,.34),(4.18,.27),(4.269,.247),(4.319,.25),(4.369,.265),(4.419,.285),(4.469,.297),(4.569,.315),(4.669,.333),(4.769,.338),(4.819,.352),(4.869,.375),(4.938,.52)]),
         widx=DS(L,[(0,.90),(.3,.945),(.9,.980),(2.0,.980),(3.4,.986),(4.0,.984),(4.7,.95),(4.938,.90)]),
         crx=DS(L,[(0,.98),(1.4,1.03),(4.0,1.07),(4.938,1.05)]),crd=.002,lod=-.002,
         roofw=.662,bow=.018,crown=.0292,rwid=.06,dsill=.0115,tuck=.05,shl=DS(L,[(0,.035),(1.0,.04),(1.4,.066),(1.65,.102),(1.8,.112),(2.5,.113),(3.4,.150),(3.9,.162),(4.2,.168),(4.5,.115),(4.938,.06)]),shp=1.76,apy=.085,tw=.656,endF=(.55,.52,.02,2.0),endR=(.78,.58,.03,2.2),hcam=.05,hedge=.02,
         hoodu=[.92,.84,.74,.64,.56,.50,.44,.36,.28,.20,.10,0.],hoodf=hood_x3,
         seamsx=DX(L,[1.54,2.65,3.80]),sidex=DR(L,[(1.45,2.43),(2.52,3.50),(3.58,4.28)]),screenx=DR(L,[(1.41,2.52),(4.42,4.76)]),ghx=(L/2-4.8,L/2-1.37),roofx=L/2-3.0,extras=[x3_x])
    if id=='rr':   # Range Rover (L460, 2022-2024, empattement standard) : profil, vitrages et ouvrants relevés sur photo (caméra reconstituée), cotes Land Rover
        L=5.052
        return V2(L,2.0,col=(.45,.42,.36),cam=37,tz=.95,camh=1.8,exl=.07,noglass=True,rim='rr',track=(1.7023,1.7043),flare=0.,lipw=0.,archx=[(.045,.045),(.035,.03)],wva=[(.84,.27),(.84,.27)],
         loftL=L-.045,loftX=-.0075,
         topx=DS(L,[(.03,.62,0),(.033,.72,.02),(.05,.818,.02),(.08,.93,.03),(.15,1.052,.04),(.3,1.137,.2),(.5,1.17,.3),(.8,1.21,.4),(1.1,1.245,.3),(1.37,1.262,.02),(1.45,1.323,.03),(1.8,1.585,.05),(2.0,1.725,.06),(2.2,1.812,.1),(2.5,1.836,.4),(3.0,1.838,.8),(3.6,1.838,.5),(4.1,1.835,.3),(4.25,1.815,.2),(4.45,1.785,.1),(4.60,1.725,.03),(4.70,1.587,.03),(4.80,1.46,.03),(4.90,1.348,.03),(4.98,1.285,.03),(5.02,1.25,.02),(5.032,1.0,.02),(5.037,.60,.02)]),
         beltx=DS(L,[(0,.96),(.35,1.0),(.9,1.035),(1.45,1.085),(1.72,1.14),(2.43,1.164),(3.12,1.18),(3.87,1.20),(4.65,1.21),(5.052,1.15)]),
         botx=DS(L,[(0,.40),(.03,.35),(.08,.29),(.3,.285),(.45,.285),(.6,.225),(1.0,.225),(1.25,.255),(1.35,.27),(2.0,.265),(3.0,.288),(3.4,.27),(3.55,.25),(3.65,.215),(4.12,.215),(4.2,.29),(4.3,.32),(4.6,.318),(4.8,.338),(4.9,.40),(4.98,.458),(5.02,.485),(5.052,.52)]),
         widx=DS(L,[(0,.993),(3.3,.993),(3.9,.982),(5.052,.982)]),
         crx=DS(L,[(0,.96),(.86,1.0),(1.6,1.04),(2.43,1.067),(3.12,1.094),(4.48,1.125),(5.052,1.11)]),crd=.006,lod=-.006,
         roofw=[(L/2-d,v) for d,v in((4.9,.55),(4.4,.60),(3.4,.665),(2.6,.70),(2.0,.70))],crown=.02,rwid=.10,tuck=.09,shl=[(L/2-d,v) for d,v in((5.052,.10),(4.2,.10),(3.4,.06),(2.4,.02),(1.5,.02),(0,.02))],tw=.36,dsill=[(L/2-d,v) for d,v in((5.052,.10),(3.6,.08),(3.0,.06),(2.3,.07),(0,.07))],endF=(.04,.95,.015,2.),endR=(.04,.95,.015,2.),hcam=.05,hedge=.02,gh0=.25,gh1=.35,blackpillars=True,
         endFk=[(L/2-d,k) for d,k in((2.0,1.),(.80,1.),(.50,.98),(.30,.93),(.15,.84),(.08,.72),(.03,.40),(.01,.36),(0,.30))],
         endRk=[(L/2-d,k) for d,k in((5.052,.15),(5.04,.30),(5.02,.40),(4.98,.55),(4.90,.71),(4.80,.81),(4.70,.86),(4.60,.90),(4.45,.925),(4.30,.95),(4.15,.99),(3.2,1.))],
         stx=DX(L,[.004,.02,.03,.04,.06,.08,.11,.15,.20,.25,.30,.36,4.55,4.60,4.65,4.70,4.80,4.88,4.95,4.98,5.00,5.015,5.03,5.045]),
         seamsx=DX(L,[1.36,2.655,3.87]),sidex=DR(L,[(1.55,2.62),(2.68,3.84),(3.90,4.80)]),screenx=DR(L,[(1.37,2.20),(4.60,4.98)]),ghx=(L/2-4.85,L/2-1.36),roofx=L/2-3.3,
         hoodu=[.95,.90,.84,.76,.66,.56,.46,.36,.26,.14,0.],hoodf=hood_rr,extras=[rr_x])
    if id=='dt':   # Dacia Duster (3e génération, 2024) : profil, vitrages et ouvrants relevés sur photos (caméras reconstituées), cotes Dacia
        L=4.343
        return V2(L,1.813,col=(.62,.60,.54),cam=37,tz=.85,camh=1.75,noglass=True,rim='dt',track=(1.578,1.556),flare=0.,lipw=.014,
         topx=DS(L,[(.03,.36,0),(.03,.66,.02),(.06,.70,.02),(.07,.82,.02),(.08,.92,.02),(.12,.965,.03),(.30,1.01,.2),(.80,1.07,.5),(1.30,1.12,.15),(1.46,1.135,.03),
                    (1.86,1.555,.12),(2.10,1.612,.3),(2.9,1.618,.6),(3.70,1.60,.3),(3.95,1.565,.04),(4.03,1.53,.02),(4.06,1.455,.02),(4.165,1.24,.03),(4.205,1.15,.04),(4.225,.78,.02),(4.26,.74,.01),(4.26,.42,0)]),
         beltx=DS(L,[(0,.90),(.30,1.00),(.90,1.07),(1.50,1.11),(1.65,1.116),(2.26,1.158),(2.45,1.178),(3.28,1.227),(3.45,1.30),(3.63,1.375),(3.80,1.36),(4.343,1.18)]),
         botx=DS(L,[(0,.42),(.10,.36),(.35,.33),(.75,.33),(1.0,.30),(3.2,.30),(3.95,.36),(4.20,.40),(4.343,.48)]),
         widx=DS(L,[(0,.58),(.07,.62),(.20,.68),(.35,.745),(.57,.80),(.75,.855),(.95,.875),(2.2,.873),(3.4,.875),(3.9,.870),(4.343,.85)]),
         crx=DS(L,[(0,.80),(.9,.86),(2.2,.88),(3.5,.90),(4.343,.88)]),crd=.006,
         roofw=.80,crown=.025,tuck=.045,shl=.05,tw=.36,rwid=.06,dsill=DS(L,[(0,.035),(3.3,.035),(3.7,.07),(4.0,.12),(4.343,.16)]),endF=(.10,.92,.02,3.0),endR=(.50,.25,.02,1.4),hcam=.025,hedge=.03,gh0=.14,gh1=.24,
         archx=[(.085,.10),(.085,.10)],
         stx=DX(L,[.004,.02,.035,.05,.075,.10,.14,.20,4.20,4.24,4.27,4.30,4.32,4.335]),
         seamsx=DX(L,[1.62,2.375,3.40]),sidex=DR(L,[(1.55,2.33),(2.40,3.27),(3.29,3.66)]),screenx=DR(L,[(1.46,1.86),(4.06,4.165)]),ghx=(L/2-3.75,L/2-1.48),roofx=L/2-2.7,
         hoodu=[.92,.86,.78,.70,.62,.55,.48,.40,.30,.20,.10,0.],hoodf=hood_dt,extras=[dt_x])
    if id=='rc':   # Porsche 911 Carrera (992) : moteur arrière, ailes avant plus hautes que le capot, pavillon en goutte, hanches larges
        L=4.519
        return V2(L,1.852,col=(.62,.04,.03),cam=36,tz=.62,flare=0.,lipw=.02,exl=.07,noglass=True,track=(1.591,1.557),
         topx=DS(L,[(0.05,0.4914,0),(0.0995,0.5228,0.1),(0.1595,0.542,0.15),(0.2395,0.5745,0.25),(0.3395,0.5935,0.25),(0.4395,0.6206,0.25),(0.5395,0.6963,0.25),(0.6595,0.7145,0.6),(0.8095,0.7383,0.9),(0.9595,0.7651,1.2),(1.1095,0.8074,1.2),(1.2595,0.8582,0.6),(1.3595,0.8761,0.04),(1.4595,0.9586,0.4),(1.6095,1.0383,0.5),(1.7595,1.1174,0.5),(1.9095,1.1884,0.5),(2.0595,1.2574,0.6),(2.2095,1.2876,0.8),(2.3595,1.2979,0.9),(2.5095,1.2977,0.9),(2.6595,1.2899,0.8),(2.8095,1.2723,0.8),(2.9595,1.2473,0.8),(3.1095,1.2096,0.8),(3.2595,1.174,0.8),(3.4095,1.135,0.8),(3.5595,1.0948,0.8),(3.7095,1.0535,0.8),(3.8595,1.0107,0.8),(4.0095,0.9651,0.7),(4.1595,0.9152,0.6),(4.2795,0.8739,0.3),(4.3595,0.8419,0.05),(4.389,0.83,0)]),
         beltx=DS(L,[(0,.66),(.30,.77),(1.0,.83),(1.45,.865),(1.75,.877),(2.4,.905),(2.74,.912),(3.15,.93),(3.5,.945),(3.8,.93),(4.1,.86),(4.519,.74)]),
         botx=DS(L,[(0,.25),(.04,.175),(.10,.142),(.3,.138),(1.4,.138),(3.0,.14),(3.5,.16),(4.0,.186),(4.2,.20),(4.38,.235),(4.46,.29),(4.519,.40)]),
         widx=DS(L,[(0.05,0.4225),(0.1295,0.5825),(0.2095,0.7157),(0.3095,0.8161),(0.4595,0.8789),(0.6595,0.9175),(0.8595,0.9334),(1.0595,0.9353),(1.2595,0.933),(1.4595,0.907),(1.7595,0.8962),(2.0595,0.8983),(2.4595,0.8907),(2.8595,0.9065),(3.2095,0.9425),(3.2595,0.9519),(3.3095,0.9637),(3.3595,0.9718),(3.4095,0.9780),(3.4595,0.9768),(3.5095,0.9728),(3.5595,0.9642),(3.6095,0.9519),(3.6595,0.9415),(3.7595,0.9349),(3.9595,0.8956),(4.1095,0.8409),(4.2095,0.781),(4.3095,0.708),(4.389,0.6107)]),
         shl=DS(L,[(0,0),(0.9,0),(1.5,0.0906),(1.9,0.1393),(2.3,0.1692),(2.9,0.1947),(3.4,0.2191),(3.9,0.2425),(4.3,0.2652),(4.519,0.2875)]),shp=DS(L,[(0,2.44),(3.6,2.44),(4.2,2.0),(4.52,1.9)]),
         dsill=DS(L,[(0,0.0089),(1.4,0.0189),(2.2,0.0089),(3,0.0089),(3.6,0.0189),(4.1,0.0289),(4.519,0.0289)]),
         roofw=DS(L,[(0,0.8051),(1.4,0.7281),(2.4,0.6499),(3.1,0.5763),(3.5,0.5034),(4.519,0.4306)]),
         seamsplit=True,nogroove=True,wva=[(.7955,.245),(.7675,.315)],tcr=.06,
         gfl=DS(L,[(3.3665,0.6400,0.9800,0.6360,0.9840,0.6240,0.9980),(3.3165,0.6543,0.9567,0.6242,1.0156,0.6121,1.0321),(3.2665,0.6645,0.9494,0.6186,1.0363,0.6064,1.0523),(3.2165,0.6734,0.9443,0.6138,1.0541,0.6016,1.0699),(3.1665,0.6816,0.9396,0.6097,1.0704,0.5976,1.0861),(3.1165,0.6891,0.9354,0.6063,1.0858,0.5941,1.1014),(3.0665,0.6960,0.9316,0.6034,1.1003,0.5912,1.1159),(3.0165,0.7023,0.9281,0.6010,1.1138,0.5888,1.1293),(2.9665,0.7081,0.9249,0.5991,1.1264,0.5870,1.1418),(2.9165,0.7133,0.9220,0.5977,1.1379,0.5856,1.1532),(2.8665,0.7180,0.9192,0.5967,1.1483,0.5845,1.1635),(2.8165,0.7221,0.9167,0.5960,1.1574,0.5838,1.1726),(2.7665,0.7257,0.9144,0.5956,1.1652,0.5834,1.1803),(2.7165,0.7291,0.9122,0.5955,1.1716,0.5834,1.1867),(2.6665,0.7320,0.9102,0.5958,1.1768,0.5837,1.1918),(2.6165,0.7347,0.9083,0.5965,1.1806,0.5844,1.1956),(2.5665,0.7371,0.9065,0.5976,1.1830,0.5855,1.1980),(2.5165,0.7393,0.9048,0.5992,1.1841,0.5870,1.1991),(2.4665,0.7412,0.9032,0.6011,1.1838,0.5889,1.1988),(2.4165,0.7429,0.9016,0.6036,1.1820,0.5914,1.1969),(2.3665,0.7444,0.9001,0.6066,1.1786,0.5944,1.1936),(2.3165,0.7457,0.8986,0.6102,1.1734,0.5980,1.1885),(2.2665,0.7468,0.8972,0.6148,1.1662,0.6026,1.1814),(2.2165,0.7478,0.8957,0.6205,1.1567,0.6082,1.1720),(2.1665,0.7486,0.8942,0.6276,1.1443,0.6153,1.1598),(2.1165,0.7490,0.8927,0.6366,1.1278,0.6242,1.1439),(2.0665,0.7491,0.8912,0.6467,1.1056,0.6343,1.1224),(2.0165,0.7492,0.8895,0.6577,1.0789,0.6453,1.0961),(1.9595,0.7491,0.8878,0.6713,1.0444,0.6586,1.0620),(1.8595,0.7480,0.8846,0.6975,1.0129,0.6848,0.9970)]),gfd=[(-1.2,.004,.003),(-.75,.004,.003),(-.45,.0087,.003),(.45,.0087,.003)],
         hcam=DS(L,[(0,-.01),(1.5,-.02),(2.9,.02),(3.6,.10),(4.0,.13),(4.2,.115),(4.3,.098),(4.39,.078),(4.519,.065)]),
         hcap=[(.40,.895),(.90,.895),(1.0,.95)],wssw=[(0,.923),(.1,.917),(.2,.903),(.3,.881),(.4,.850),(.5,.808),(.55,.781),(.6,.749),(.64,.712),(.70,.70)],crown=0.057,crownx=DS(L,[(0,.057),(1.30,.057),(1.40,.09),(1.5,.125),(1.56,.135),(1.66,.125),(1.76,.11),(1.86,.08),(1.93,.09),(2.05,.095),(2.17,.072),(2.28,.057),(4.52,.057)]),tuck=.08,tw=0.549,endF=(0.450,1.000,.05,2.40),endR=(0.350,1.000,.13,2.40),hedge=DS(L,[(0,.02),(3.0,.02),(3.5,.015),(4.0,.008),(4.52,.005)]),archx=[(.052,.05),(.058,.05)],
         seamsx=DX(L,[1.52,2.78]),sidex=DR(L,[(1.58,3.45)]),screenx=DR(L,[(1.44,2.10),(3.05,3.85)]),ghx=(L/2-3.9,L/2-1.46),roofx=L/2-2.6,gh0=.04,gh1=.30,
         hoodu=[.97,.91,.85,.79,.74,.66,.57,.48,.38,.28,.17,0.],hoodf=hood_rc,deckf=deck_rc,nosef=nose_rc,extras=[rc_x],rim='rc',endpaint=(.40,.40),capfull=True,dashw=.62,ypnorm=True,shf=[.28,.55,.8],domek=2,zrise=DS(L,[(0,.035),(3.5,.035),(4.0,0.),(4.52,0.)]),efrac=DS(L,[(0,.35),(3.5,.35),(4.0,0.),(4.52,0.)]),
         domeR=[(0.0769, 0.9728, 0.0032, -0.0043), (0.1538, 0.943, 0.007, -0.0096), (0.2692, 0.8929, 0.0135, -0.054), (0.3846, 0.8349, 0.0209, -0.0785), (0.5, 0.7673, 0.0295, -0.0892), (0.6154, 0.6874, 0.0402, -0.0959), (0.7308, 0.5895, 0.1208, -0.1126), (0.8077, 0.5093, 0.2346, -0.1292), (0.8846, 0.4076, 0.2369, -0.1582), (0.9423, 0.3019, 0.2399, -0.2049), (0.9808, 0.196, 0.2439, -0.2599)])   # anneaux du dôme arrière (t = profondeur / endR[2], échelle de largeur, écart du dessous, écart du dessus) relevés sur la vue de dessus et le profil du plan coté
    if id=='sd':   # Dodge Challenger SRT Hellcat (2015-2023, caisse étroite) : profil, plan, vitrages et ouvrants relevés sur le dessin coté et les photos, cotes constructeur
        L=5.018;dF=.03;dR=.008
        return V2(L,1.923,col=(.26,.07,.36),cam=36,tz=.68,camh=1.6,exl=.07,noglass=True,rim='sd',track=(1.625,1.618),flare=0.,lipw=.014,zsmin=.02,loftL=L-dF-dR,loftX=(dR-dF)/2,
         topx=DS(L,[(0,.822,0),(.02,.826,.01),(.06,.838,.03),(.10,.848,.04),(.20,.889,0),(.30,.917,.15),(.40,.972,.3),(.50,.987,.4),(.60,.994,.6),(.80,1.006,.6),(1.0,1.010,.6),(1.2,1.013,.4),(1.38,1.019,.06),(1.48,1.040,.05),
          (2.20,1.402,1.0),(2.95,1.453,.8),(3.62,1.412,.25),(4.20,1.137,.4),(4.70,1.082,.3),(4.855,1.06,.01),(4.859,.80,0),(4.89,.795,.03),(4.955,.77,.03),(4.995,.75,.03),(5.012,.72,0),(5.018,.70,0)]),
         beltx=DS(L,[(0,.80),(.3,.85),(.6,.93),(1.0,.96),(1.5,.985),(1.85,.985),(2.9,1.0),(3.04,1.01),(3.5,1.09),(4.2,1.08),(4.8,1.03),(5.018,.9)]),
         botx=DS(L,[(0,.795),(.185,.795),(.195,.25),(.5,.24),(.9,.24),(1.5,.175),(2.5,.182),(3.5,.19),(4.3,.21),(4.5,.19),(4.65,.235),(4.68,.281),(4.80,.276),(4.86,.288),(4.88,.313),(4.92,.361),(4.96,.411),(4.98,.443),(5.0,.50),(5.018,.52)]),
         widx=DS(L,[(0,.20),(.03,.33),(.05,.43),(.075,.545),(.10,.645),(.13,.74),(.16,.82),(.19,.855),(.22,.875),(.25,.887),(.30,.900),(.40,.915),(.50,.921),(.60,.930),(.70,.937),(.80,.943),(.90,.948),(1.0,.952),(1.2,.956),(1.4,.958),(1.6,.959),(3.0,.959),(3.2,.958),(3.4,.957),(3.6,.954),(3.8,.950),(4.0,.944),(4.2,.936),(4.4,.934),(4.6,.922),(4.7,.915),(4.8,.905),(4.9,.883),(4.96,.80),(5.0,.68),(5.018,.55)]),
         crx=DS(L,[(0,.78),(.5,.80),(1.0,.826),(1.4,.836),(1.9,.841),(3.0,.843),(3.1,.853),(3.3,.885),(3.5,.91),(3.7,.922),(3.9,.927),(4.8,.93),(5.018,.93)]),crd=.008,lod=-.006,
         roofw=.69,crown=.03,tuck=.05,shl=.05,shp=1.8,tw=.66,dsill=DS(L,[(0,.03),(3.0,.03),(3.3,.07),(3.9,.07),(4.4,.03),(5.018,.03)]),endF=(.05,1.0,.012,3.0),endR=(.05,1.0,.012,3.0),hcam=.04,hedge=.035,
         archx=[(.085,.062),(.035,.062)],dkz=(L/2-4.80,.505),
         hoodu=[.95,.90,.84,.78,.70,.64,.58,.52,.46,.40,.30,.20,.12,0.],hoodf=hood_sd,
         stx=DX(L,[.045,.06,.10,.15,.185,.195,.25,.30,3.55,3.5615,3.5893,3.6057,4.2345,4.2509,4.2787,4.29,4.80,4.85,4.853,4.857,4.861,4.87,4.89,4.92,4.95,4.98,5.0,5.008]),
         seamsx=[],sidex=DR(L,[(1.80,3.0),(3.04,3.55)]),screenx=DR(L,[(1.50,2.20),(3.64,4.20)]),ghx=(L/2-4.2,L/2-1.5),roofx=L/2-3.0,extras=[sd_x])
    if id=='ht':   # Volkswagen Golf IV R32 (3 portes) : profil et vitrages relevés sur photos, pare-chocs R32 en volume, gros montant arrière
        L=4.176
        return V2(L,1.735,col=(.02,.07,.34),cam=38,tz=.68,flare=.02,lipw=.022,exl=.05,exr=.04,noglass=True,rim='r32',
         topx=DS(L,[(0,.45,0),(.012,.545,.015),(.035,.578,.010),(.068,.592,.006),(.115,.715,.025),(.26,.79,.2),(.52,.862,.5),(.79,.902,.6),(1.06,.937,.5),(1.26,.965,.08),(1.92,1.336,.22),(2.10,1.39,.5),(2.40,1.422,.9),(2.95,1.412,.9),(3.47,1.385,.6),(3.76,1.355,.08),(4.02,.975,.06),(4.105,.645,.012),(4.14,.628,.012),(4.165,.56,.02),(4.176,.45,0)]),
         beltx=DS(L,[(0,.56),(.115,.70),(.26,.775),(.52,.84),(.88,.875),(1.13,.90),(1.33,.905),(1.5,.895),(2.5,.905),(3.45,.915),(3.9,.92),(4.176,.80)]),
         botx=DS(L,[(0,.215),(.06,.19),(.5,.18),(3.6,.185),(3.95,.215),(4.12,.225),(4.176,.24)]),
         widx=DS(L,[(0,.58),(.05,.665),(.15,.765),(.30,.826),(.55,.855),(.88,.8675),(1.6,.858),(2.6,.858),(3.4,.8675),(3.75,.855),(3.95,.82),(4.08,.76),(4.14,.69),(4.176,.60)]),
         shl=DS(L,[(0,.03),(.88,.05),(1.6,.035),(2.6,.04),(3.4,.06),(3.95,.05),(4.176,.04)]),
         dsill=DS(L,[(0,.03),(1.26,.035),(2.4,.045),(3.4,.06),(4.0,.08),(4.176,.06)]),
         roofw=DS(L,[(0,.80),(1.26,.80),(2.5,.77),(3.6,.73),(4.176,.70)]),
         crx=DS(L,[(0,.66),(.9,.79),(3.4,.82),(4.176,.80)]),crd=.006,
         crown=.04,tuck=.05,endF=(.05,.96,.018,3.0),endR=(.05,.96,.018,3.0),hcam=.028,hedge=.03,
         stx=DX(L,[.012,.024,.035,.05,.068,.09,.115,.15,4.02,4.06,4.105,4.122,4.14,4.155,4.165]),
         seamsx=DX(L,[1.30,2.60]),sidex=DR(L,[(1.50,2.50),(2.63,3.40)]),screenx=DR(L,[(1.26,1.92),(3.76,4.02)]),ghx=(L/2-4.0,L/2-1.28),roofx=L/2-2.5,
         hoodu=[.94,.88,.82,.76,.68,.60,.52,.44,.36,.24,.12,0.],hoodf=hood_gg,extras=[ht_x])
    if id=='wg':   # Volvo 240 break (245) : caisse carrée, long capot plat à plateau, calandre droite, gros pare-chocs noirs, hayon presque vertical
        L=4.785
        return V2(L,1.715,col=(.10,.10,.11),cam=38,tz=.72,flare=.014,lipw=.02,exl=.10,loftL=4.58,loftX=-.0075,
         topx=DS(L,[(.11,.55,0),(.125,.765,.012),(.30,.79,.3),(1.40,.935,.05),(1.46,.945,.03),(1.90,1.385,.07),(2.05,1.415,.4),(2.9,1.455,.9),(4.0,1.45,.9),(4.42,1.43,.05),(4.48,1.395,.04),(4.66,.95,.03),(4.69,.62,0)]),
         beltx=DS(L,[(.11,.74),(1.42,.915),(1.60,.955),(4.60,.955),(4.69,.93)]),
         botx=DS(L,[(.11,.30),(.5,.26),(1.3,.25),(4.0,.25),(4.5,.30),(4.69,.42)]),
         widx=DS(L,[(.11,.80),(.25,.845),(.9,.857),(2.4,.857),(4.0,.857),(4.5,.845),(4.69,.82)]),
         crx=DS(L,[(.11,.69),(4.69,.80)]),crd=.008,
         roofw=.84,crown=.015,rwid=.04,tuck=.03,shl=.028,dsill=.02,endF=(.10,.965,.012,5.5),endR=(.10,.965,.012,5.5),hcam=.006,hedge=.012,gtop=.385,
         seamsx=DX(L,[1.60,2.50,3.34]),sidex=DR(L,[(1.67,2.47),(2.55,3.25),(3.37,4.50)]),screenx=DR(L,[(1.46,1.90),(4.48,4.66)]),ghx=(L/2-4.6,L/2-1.48),roofx=L/2-3.0,
         hoodu=[.92,.86,.76,.64,.56,.51,.47,.40,.30,.20,.10,0.],hoodf=hood_vv,extras=[wg_x])
    if id=='x4':   # Toyota Land Cruiser 76 break 5 portes (2023, AX) : profil, vitrages et face relevés sur photos ; caisse 4,39 m, roue de secours comprise 4,89 m
        L=4.89
        return V2(L,1.87,col=(.86,.86,.84),cam=37,tz=1.0,camh=1.9,loftL=4.30,loftX=.15,flare=.02,lipw=.022,track=(1.555,1.46),noglass=True,rim='ax',archgx=.09,archgz=.12,exx=-2.05,exl=.06,
         topx=DS(L,[(.145,.52,0),(.148,1.19,.01),(.17,1.245,.03),(.40,1.262,.6),(1.0,1.29,.6),(1.44,1.315,.06),(1.515,1.33,.02),(1.79,1.865,.05),(1.92,1.915,.25),(4.20,1.92,.3),(4.275,1.90,.04),(4.43,1.25,.15),(4.445,.52,0)]),
         beltx=DS(L,[(.145,1.18),(.5,1.20),(1.45,1.265),(1.6,1.30),(2.5,1.31),(3.5,1.325),(4.445,1.335)]),
         botx=DS(L,[(.145,.52),(.25,.57),(.9,.57),(4.2,.57),(4.445,.52)]),
         widx=DS(L,[(.145,.86),(.21,.893),(.6,.895),(4.2,.895),(4.445,.885)]),
         crx=DS(L,[(0,1.09),(4.89,1.10)]),crd=.006,
         roofw=.89,crown=.03,tuck=.025,shl=.015,tw=.3,rwid=.05,dsill=.03,endF=(.07,.97,.012,5.0),endR=(.08,.97,.015,4.8),hcam=.04,hedge=.03,
         seamsx=DX(L,[1.47,2.49,3.445]),sidex=DR(L,[(1.605,2.475),(2.565,3.475),(3.525,4.385)]),screenx=DR(L,[(1.515,1.79)]),ghx=(L/2-4.40,L/2-1.53),roofx=L/2-3.0,
         hoodu=[.95,.86,.72,.64,.52,.40,.30,.25,.17,.09,.04,0.],hoodf=hood_x4,extras=[x4_x])
    if id=='jp':   # Jeep Wrangler Rubicon 2 portes (JL, 2018-2023) : profil, vitrages et ouvrants relevés sur photo (caméra reconstituée), cotes FCA
        L=4.237
        return V2(L,1.875,col=(.70,.10,.06),cam=38,tz=.95,camh=1.8,loftL=3.51,loftX=L/2-2.085,noglass=True,rim='jl',flare=0.,lipw=.012,
         topx=DS(L,[(.33,.78,0),(.37,1.10,.02),(.41,1.178,.03),(.78,1.262,.5),(1.36,1.305,.4),(1.63,1.33,.02),(1.955,1.80,.03),(2.00,1.836,.06),(3.64,1.838,.05),(3.69,1.80,.03),(3.80,1.222,.01),(3.84,1.21,0)]),
         beltx=DS(L,[(.33,1.06),(.50,1.09),(1.40,1.14),(1.60,1.20),(1.70,1.207),(3.84,1.21)]),
         botx=DS(L,[(.33,.74),(.90,.74),(1.20,.68),(1.36,.60),(2.60,.59),(2.80,.62),(3.60,.66),(3.84,.66)]),
         widx=DS(L,[(.33,.79),(.45,.83),(1.0,.84),(1.6,.82),(2.6,.81),(3.5,.81),(3.84,.80)]),
         shl=DS(L,[(.33,.11),(1.35,.10),(1.62,.015),(3.84,.015)]),dsill=.008,
         roofw=.95,crown=.015,tuck=.03,tw=.3,rwid=.04,endF=(.06,.97,.008,5.0),endR=(.05,.97,.01,5.0),hcam=.025,hedge=.02,gh0=.25,gh1=.35,blackpillars=True,vinyl=(L/2-3.86,L/2-2.0),
         archx=[(.145,.15),(.085,.12)],
         seamsx=DX(L,[1.669,2.59]),sidex=DR(L,[(1.846,2.515),(2.69,3.62)]),screenx=DR(L,[(1.63,1.955),(3.69,3.80)]),ghx=(L/2-3.80,L/2-1.65),roofx=L/2-2.8,extras=[jp_x])
    if id=='rd':   # Land Rover Defender 110 (L663, 2020-2024) : profil, vitrages et ouvrants relevés sur photo (caméra reconstituée), cotes JLR
        L=5.018
        return V2(L,1.996,col=(.30,.36,.31),cam=37,tz=1.0,camh=1.9,loftL=4.67,loftX=L/2-.03-2.335,noglass=True,rim='rd',track=1.704,flare=0.,lipw=.012,
         topx=DS(L,[(0,.47,0),(.005,1.06,.03),(.04,1.125,.05),(.16,1.17,.12),(.45,1.225,.4),(.85,1.262,.6),(1.42,1.295,.03),(1.90,1.765,.10),(2.25,1.878,.25),(3.0,1.886,.5),(4.48,1.886,.12),(4.615,1.83,.05),(4.64,1.40,.08),(4.69,.86,.04),(4.70,.62,0)]),
         beltx=DS(L,[(0,1.06),(.10,1.12),(.40,1.20),(1.0,1.245),(1.42,1.29),(1.62,1.325),(4.70,1.33)]),
         botx=DS(L,[(0,.48),(.15,.40),(.45,.32),(1.30,.265),(3.40,.26),(4.30,.36),(4.55,.48),(4.70,.60)]),
         widx=DS(L,[(0,.94),(.10,.962),(.35,.965),(2.4,.965),(4.4,.965),(4.70,.955)]),
         shl=DS(L,[(0,.02),(1.40,.02),(1.70,.04),(4.70,.04)]),dsill=.012,
         roofw=.92,crown=.02,tuck=.03,tw=.34,rwid=.07,endF=(.26,.74,.012,2.0),endR=(.20,.78,.02,2.0),hcam=.03,hedge=.03,gh0=.14,gh1=.24,blackpillars=True,vinyl=(L/2-4.70,L/2-1.86),
         archx=[(.093,.055),(.093,.065)],
         stx=DX(L,[.005,.02,.04,.07,.10,.14,.19,.24,4.46,4.50,4.54,4.58,4.62,4.65,4.68]),
         seamsx=DX(L,[1.48,2.605]),sidex=DR(L,[(1.68,2.53),(2.63,3.26),(3.96,4.47)]),screenx=DR(L,[(1.42,1.90),(4.615,4.64)]),ghx=(L/2-4.47,L/2-1.44),roofx=L/2-3.0,
         hoodu=[.92,.86,.76,.66,.60,.56,.53,.50,.40,.25,.12,0.],hoodf=hood_rd,extras=[rd_x])
    if id=='pk':   # Toyota Hilux double cabine (8e génération restylée, 2020-2024) : profil, vitrages et ouvrants relevés sur photos (caméra reconstituée), cotes Toyota
        L=5.325;dh=.188     # face de caisse reculée de dh derrière le pare-buffle plastique (plans relevés sur la photo 151)
        return V2(L,1.855,col=(.30,.31,.33),cam=36,tz=.95,camh=1.9,loftL=3.42-dh,loftX=L/2-dh-(3.42-dh)/2,noglass=True,rim='hl',flare=.01,lipw=.016,
         topx=DS(L,[(0,1.04,.01),(.06,1.083,.03),(.35,1.12,.3),(1.0,1.24,.5),(1.35,1.305,.1),(1.43,1.325,.04),(2.04,1.785,.12),(2.30,1.815,.4),(3.18,1.81,.3),(3.32,1.78,.05),(3.42,1.38,0)]),
         beltx=DS(L,[(0,.95),(.5,1.02),(1.30,1.20),(1.43,1.30),(2.4,1.32),(3.42,1.34)]),
         botx=DS(L,[(0,.40),(.12,.40),(.5,.46),(3.42,.46)]),
         widx=DS(L,[(0,.47),(.05,.54),(.16,.65),(.30,.77),(.45,.85),(.65,.895),(.95,.90),(1.9,.895),(2.4,.89),(3.42,.88)]),
         archx=[(.062,.124),(.062,.17)],
         exx=L/2-4.94,exhx=L/2-5.19,roofw=.88,crown=.02,tuck=DS(L,[(0,.15),(.15,.10),(.5,.035),(1.0,.03),(3.42,.03)]),shl=.02,tw=.3,endF=(.14,.88,.012,2.4),endR=(.06,.97,.01,4.0),hcam=.02,hedge=.03,blackpillars=True,
         seamsx=DX(L,[1.38,2.41]),sidex=DR(L,[(1.80,2.30),(2.46,3.11)]),screenx=DR(L,[(1.43,2.04),(3.30,3.42)]),ghx=(L/2-3.40,L/2-1.40),roofx=L/2-2.75,wy0=.772,exl=.24,
         stx=DX(L,[.22,.26,.30,.35,.40,.45,.50,.55,.60,.66,.72]),
         hoodu=[.92,.86,.78,.70,.62,.55,.48,.40,.30,.20,.10,0.],hoodf=hood_hl,extras=[pk_x])
    if id=='tr':   # Renault Trucks D 12 LOW 4x2 (2013-2023) à caisse fourgon : cabine courte 2,1 m (profil relevé sur photo à caméra reconstituée)
        L=7.14 if TRSCAN else 7.10;d0,d1=.08,1.69
        return V2(L,2.55,col=(.80,.80,.78),cam=36,tz=1.5,camh=2.6,loftL=d1-d0,loftX=L/2-(d0+d1)/2,dbox=1.85,sdoor=(2.13,3.07),
         topx=DS(L,[(d0,1.70,0),(.115,1.765,.03),(.31,2.50,.05),(.40,2.605,.10),(.75,2.665,.5),(1.40,2.665,.4),(1.66,2.63,.05),(d1,2.45,0)]),
         beltx=DS(L,[(d0,1.70),(.3,1.74),(d1,1.76)]),
         botx=DS(L,[(d0,.93),(d1,.95)]),
         widx=DS(L,[(d0,.985),(.16,1.035),(.40,1.05),(d1,1.05)]),
         track=(1.96,1.80),noglass=True,
         roofw=.93,crown=.05,tuck=.0,shl=.03,tw=.3,endF=(.12,.93,.015,2.4),endR=(.05,.97,.01),hcam=.02,hedge=.03,
         seamsx=[],sidex=DR(L,[(.34,1.31)]),screenx=DR(L,[(.115,.31)]),ghx=(L/2-1.31,L/2-.30),roofx=L/2-1.0,rim='trk',extras=[tr_x])
    if id=='dp':   # Mitsubishi Fuso Fighter FN2428 6x4 benne : cotes Fuso NZ (L 7515, l 2470, H 2675, empattement 4300, porte-à-faux avant 1245), profil relevé sur le plan coté
        L=7.515;c0,c1=.03,1.92
        return V2(L,2.47,col=(.85,.5,.05),cam=36,tz=1.5,camh=2.6,loftL=c1-c0,loftX=L/2-(c0+c1)/2,noglass=True,rim='dp',track=(1.925,1.85),archx=[(-.02,.196)],
         topx=DS(L,[(1.92,2.60,0),(1.895,2.675,.04),(.70,2.675,.30),(.36,2.53,.08),(.051,1.60,.06),(.03,1.45,0)]),
         beltx=DS(L,[(1.92,1.95),(1.25,1.95),(.38,1.78),(.05,1.55),(.03,1.50)]),
         botx=DS(L,[(1.92,1.28),(1.80,1.27),(1.74,1.02),(1.70,1.0),(.10,1.0),(.03,1.02)]),
         widx=DS(L,[(1.92,1.20),(1.85,1.235),(.25,1.235),(.05,1.228),(.03,1.22)]),
         roofw=.95,crown=.03,tuck=.02,shl=.02,tw=.3,endF=(.16,.90,.02,2.4),endR=(.06,.96,.01),gdepth_in=.01,
         seamsx=DX(L,[1.333]),sidex=[],screenx=DR(L,[(.051,.36)]),ghx=(L/2-1.85,L/2-.40),roofx=L/2-1.0,hedge=.03,extras=[dp_x])
    if id=='tw':   # Ford F-650 Super Duty cabine simple 158 po (2017-2021) en dépanneuse intégrée 12 t : capot basculant avec ailes, cabine relevée sur photo (caméra reconstituée)
        L=TW_L+(6.604-4.013 if TWSCAN else 0.)
        return V2(L,2.456,col=(.9,.9,.88),cam=34,tz=1.4,camh=2.5,loftL=2.66-1.18,loftX=L/2-(2.66+1.18)/2,noglass=True,rim='f6',track=(2.03,1.83),
         topx=DS(L,[(1.18,1.70,0),(1.22,1.757,.02),(1.29,1.79,.03),(1.96,2.245,.06),(2.20,2.27,.3),(2.55,2.27,.2),(2.62,2.24,.04),(2.66,2.10,0)]),
         beltx=DS(L,[(1.18,1.67),(1.30,1.68),(2.66,1.72)]),
         botx=DS(L,[(1.18,.835),(2.66,.835)]),
         widx=DS(L,[(1.18,1.02),(1.40,1.02),(2.66,1.015)]),
         roofw=.88,crown=.03,tuck=.04,shl=.06,tw=.3,endF=(.04,.97,.01,4.0),endR=(.05,.97,.01,4.0),hcam=.015,hedge=.03,blackpillars=True,
         stx=DX(L,[1.19,1.21,1.23,1.25,1.27,1.29,2.62,2.64]),
         seamsx=[],sidex=DR(L,[(1.54,2.37)]),screenx=DR(L,[(1.29,1.96)]),ghx=(L/2-2.62,L/2-1.30),roofx=L/2-2.3,extras=[tw_x])
    if id=='bs':   # Ikarus 311.24 (1963-1972) : autocar à face plate, moteur avant à droite du conducteur, roues arrière jumelées (profil relevé sur photo à caméra reconstituée)
        L=8.54;d0,d1=.17,8.42
        return V2(L,2.42,col=(.30,.33,.17),col2=(.72,.69,.56),ttz=1.60,cam=34,tz=1.5,camh=2.8,loftL=d1-d0,loftX=L/2-(d0+d1)/2,
         topx=DS(L,[(d0,1.30,0),(.31,1.66,0),(.335,1.72,0),(.345,2.24,0),(.39,2.50,.05),(.52,2.70,.15),(.80,2.83,.35),(1.4,2.885,.6),(4.3,2.89,1.),(7.3,2.86,.6),(8.0,2.66,.3),(8.30,2.42,.12),(d1,2.24,0)]),
         beltx=DS(L,[(d0,1.25),(.31,1.59),(.45,1.62),(1.4,1.63),(4.3,1.64),(d1,1.64)]),
         botx=DS(L,[(d0,.62),(.28,.46),(.50,.40),(8.05,.40),(8.30,.45),(d1,.64)]),
         widx=DS(L,[(d0,1.21),(d1,1.21)]),
         track=(1.93,1.70),dualwell=True,noglass=True,flatws=False,capfull=True,roofsec=[(1,0),(.94,.50),(.72,.85),(0,1)],
         crownx=DS(L,[(d0,.06),(.36,.08),(.52,.30),(.85,.50),(1.3,.55),(7.4,.55),(8.0,.40),(8.30,.20),(d1,.10)]),
         archx=[(.15,.05),(.17,.06)],
         roofw=.95,crown=.10,rwid=.17,tuck=.05,shl=.055,dsill=.0,tw=.3,endF=(.36,.80,.04,2.2),endR=(.30,.82,.05,2.4),hcam=.02,hedge=.03,
         stx=DX(L,[.19,.21,.23,.25,.27,.29,.31,.325,.335,.34,.345,.36,.39,.43,.47,8.12,8.20,8.27,8.33,8.38]),
         seamsx=[],sidex=DR(L,[(.42,1.06),(1.15,1.87),(2.88,4.04),(4.16,5.06),(5.18,6.41),(6.54,7.41),(7.53,7.88)]),screenx=DR(L,[(d0,.27),(8.36,d1)]),
         ghx=(L/2-8.30,L/2-.30),roofx=0.,rim='ik',extras=[bs_x])
    if id=='mv':   # Ford Mustang GT coupé (S650, 2024) : silhouettes (profil, dessus, face, dos) relevées sur le plan coté dimensions.com mis à l'échelle (4,811 m), détails sur photos
        L=4.811
        return V2(L,1.916,col=(.02,.28,.68),cam=37,tz=.70,camh=1.5,exl=.07,noglass=True,rim='mv',track=(1.575,1.643),flare=0.,lipw=.014,loftL=4.6700,loftX=-0.0050,
         topx=DS(L,[(4.7255,0.803,0),(4.6755,0.866,0.01),(4.6735,0.99,0.01),(4.5435,1.006,2.149),(4.4615,1.019,1.063),(4.3535,1.044,0.832),(4.2815,1.067,0.697),(4.2355,1.085,0.107),(4.2175,1.089,0.122),(4.1175,1.126,1.548),(3.9215,1.185,3),(3.6775,1.248,3),(3.4275,1.304,3),(3.0635,1.371,1.298),(2.9855,1.381,3),(2.9235,1.388,1.447),(2.8015,1.397,1.82),(2.6495,1.399,1.408),(2.5595,1.395,1.323),(2.4275,1.381,1.286),(2.3155,1.36,0.457),(2.2675,1.346,0.395),(2.1175,1.283,2.073),(1.9435,1.195,3),(1.7575,1.087,3),(1.5975,0.984,0.01),(1.5535,0.984,0.01),(1.5275,1.006,0.067),(1.5115,1.014,0.068),(1.4955,1.018,0.096),(1.4735,1.02,0.219),(1.3575,1.02,3),(1.1275,1.013,3),(0.9435,1.003,3),(0.8355,0.994,2.936),(0.6815,0.976,2.295),(0.5195,0.947,1.644),(0.3815,0.911,1.239),(0.2735,0.873,1.379),(0.2135,0.849,1.154),(0.0895,0.792,0)]),
         beltx=DS(L,[(0,.80),(.5,.89),(1.0,.94),(1.6,.945),(2.0,.95),(2.3,.968),(3.0,.972),(3.9,.975),(4.4,1.0),(4.811,1.0)]),
         botx=DS(L,[(4.7255,0.321),(4.6855,0.277),(4.6755,0.271),(4.6555,0.268),(4.6255,0.268),(4.6155,0.278),(4.6055,0.28),(4.5055,0.276),(4.4055,0.257),(4.1855,0.226),(3.3155,0.213),(3.3055,0.195),(3.2955,0.19),(3.2755,0.189),(1.4355,0.162),(1.4255,0.163),(1.4155,0.176),(1.4055,0.177),(0.6055,0.229),(0.5955,0.218),(0.5855,0.214),(0.0955,0.22)]),
         widx=DS(L,[(4.7455,0.4729),(4.7255,0.5308),(4.7055,0.5828),(4.6855,0.6292),(4.6655,0.6711),(4.6455,0.7071),(4.6255,0.7396),(4.6055,0.7612),(4.5755,0.7798),(4.5455,0.7934),(4.5055,0.8091),(4.4555,0.8283),(4.4055,0.8461),(4.3055,0.881),(4.2055,0.9124),(4.1055,0.9403),(4.0055,0.9556),(3.8055,0.961),(3.6055,0.9599),(3.4055,0.9519),(3.2055,0.9285),(3.0055,0.9096),(2.8055,0.9107),(2.6055,0.9138),(2.4055,0.9169),(2.2055,0.9201),(2.0055,0.9234),(1.8055,0.9278),(1.6055,0.9357),(1.4055,0.955),(1.2055,0.9606),(1.0055,0.9605),(0.8055,0.9577),(0.7055,0.9516),(0.6055,0.9363),(0.5055,0.9129),(0.4555,0.9046),(0.4055,0.8933),(0.3555,0.8731),(0.3055,0.8342),(0.2555,0.7862),(0.2055,0.7332),(0.1555,0.6752),(0.1255,0.6367),(0.1055,0.6093),(0.0855,0.5783),(0.0655,0.539)]),
         crx=DS(L,[(0,.78),(1.6,.84),(3.2,.88),(4.811,.92)]),crd=DS(L,[(0,0),(4.811,0)]),
         bulge=DS(L,[(0,0),(4.811,0)]),
         roofw=.69,crown=.045,tuck=.04,shl=DS(L,[(0,.09),(.8,.10),(1.3,.10),(2.0,.07),(2.7,.05),(3.3,.05),(3.8,.09),(4.3,.10),(4.811,.09)]),tw=.78,ugm=(.55,.45),shp=DS(L,[(0,1.0),(4.811,1.0)]),rwid=.12,endF=(.01,1.,0.006,2.),endR=(.01,1.,0.006,2.),hoodu=[.97,.92,.86,.80,.74,.69,.65,.61,.57,.52,.44,.34,.22,.10,0.],hoodf=hood_mv,hcam=DS(L,[(0,.05),(2.0,.04),(3.4,.03),(4.2,.02),(4.811,.012)]),hedge=DS(L,[(0,.02),(4.811,.02)]),ycn=1,
         stx=DX(L,[4.6535, 4.6595, 4.6645, 4.6685, 4.6725, 4.6765, 4.6815]),
         seamsx=DX(L,[1.70,3.03]),sidex=[],screenx=DR(L,[(1.62,2.40)]),ghx=(L/2-4.25,L/2-1.80),roofx=L/2-2.9,extras=[] if os.environ.get('HULLONLY') else [mv_x])
    if id=='ml':   # Mercedes-AMG G 63 (W463A, 2018-2024) : coque, vitrages, ouvrants, face, arrière, roue de secours et accessoires relevés sur le plan coté (Getoutlines, AMG G 63 2018) recalé sur les cotes officielles et sur quatre photos
        L=4.873
        return V2(L,1.984,col=(.08,.08,.09),cam=37,tz=1.0,camh=1.9,loftL=4.42,loftX=L/2-(.135+4.555)/2,noglass=True,rim='ml',track=(1.69,1.61),flare=.0,lipw=.022,archgx=.06,archgz=.06,
         topx=DS(L,[(.135,1.00,0),(.145,1.065,.02),(.30,1.176,.3),(.70,1.231,.6),(1.40,1.279,.1),(1.48,1.281,.02),(1.55,1.365,.02),(1.60,1.381,.02),(1.93,1.900,.1),(2.10,1.925,.3),(2.7,1.963,.6),(3.5,1.969,.6),(4.2,1.950,.15),(4.40,1.912,.05),(4.45,1.711,.03),(4.48,1.568,.0),(4.52,1.402,.0),(4.55,1.361,.02),(4.555,1.2,0)]),
         beltx=DS(L,[(.135,1.02),(.3,1.17),(1.56,1.285),(4.555,1.285)]),
         botx=DS(L,[(.135,.395),(.2,.37),(.4,.345),(1.30,.345),(1.40,.386),(1.50,.369),(1.60,.354),(1.75,.347),(1.9,.345),(4.2,.345),(4.4,.36),(4.45,.391),(4.5,.414),(4.555,.43)]),
         widx=DS(L,[(.135,.47),(.16,.52),(.20,.62),(.25,.72),(.30,.82),(.34,.88),(.40,.91),(.5,.935),(4.555,.935)]),
         roofw=.833,crown=.10,tuck=.012,shl=.05,dsill=.036,tw=.3,rwid=.10,ugm=(.45,.5),roofsec=[(1.0,0.),(.935,.6),(.774,1.0),(0.,1.0)],endF=(.01,1.,.0,2.2),endR=(.01,1.,.0,5.0),hcam=.03,hedge=.03,
         stx=DX(L,[.14,.20,.25,.30,.34,.70,1.40,1.48,1.55,1.60,1.93,4.20,4.40,4.45]),
         seamsx=DX(L,[1.42,2.39,3.38]),sidex=DR(L,[(1.45,2.25),(2.45,3.17),(3.30,4.30)]),screenx=DR(L,[(1.56,1.95)]),ghx=(L/2-4.30,L/2-1.40),roofx=L/2-3.0,extras=[ml_x])
    if id=='ct':   # Isuzu FVZ 260-300 6x4 MWB citerne : cotes Isuzu Australie (L 7605, l 2445, H cabine 2850, empattement 4410, porte-à-faux avant 1440), profil relevé sur photo de profil redressée
        L=7.605;c0,c1=.04,2.065
        return V2(L,2.445,col=(.75,.08,.06),cam=36,tz=1.5,camh=2.6,loftL=c1-c0,loftX=L/2-(c0+c1)/2,noglass=True,rim='ct',track=(1.93,1.84),archx=[(.13,.29)],
         topx=DS(L,[(2.065,2.70,0),(2.045,2.855,.05),(.75,2.855,.30),(.36,2.80,.08),(.085,1.98,.05),(.05,1.70,0),(.04,1.40,0)]),
         beltx=DS(L,[(2.065,2.15),(1.30,2.15),(.50,2.08),(.10,1.98),(.05,1.80)]),
         botx=DS(L,[(2.065,1.30),(1.98,1.26),(1.92,1.0),(.10,.96),(.04,.98)]),
         widx=DS(L,[(2.065,1.115),(1.95,1.12),(.25,1.12),(.07,1.10),(.04,1.09)]),
         roofw=.95,crown=.03,tuck=.02,shl=.02,tw=.3,endF=(.16,.90,.02,2.4),endR=(.06,.96,.01),gdepth_in=.01,
         seamsx=DX(L,[1.42]),sidex=[],screenx=DR(L,[(.085,.36)]),ghx=(L/2-1.35,L/2-.38),roofx=L/2-1.0,hedge=.03,extras=[ct_x])
    if id=='sp':   # Alpine A110 (2017-2022, version de base) : berlinette à moteur central, capot plongeant, pavillon bombé, flancs creusés
        L=4.178
        return V2(L,1.798,col=(.03,.14,.48),cam=36,tz=.58,noglass=True,rim='sp',flare=0.,lipw=.014,exl=.07,track=(1.556,1.553),
         topx=DS(L,[(0,0.5,0),(0.06,0.53,0.04),(0.15,0.58,0.12),(0.33,0.6679,0.45),(0.6,0.6886,0.5),(0.95,0.7785,0.4),(1.22,0.8497,0.08),(1.4,0.9588,0),(1.58,1.0674,0),(1.76,1.143,0),(1.88,1.177,0),(1.98,1.212,0.3),(2.3,1.2562,0.9),(2.72,1.2093,0.9),(3,1.15,0.9),(3.28,1.066,0.7),(3.77,0.892,0.6),(3.95,0.7948,0.25),(4.1,0.82,0.06),(4.178,0.62,0)]),
         beltx=DS(L,[(0,.60),(.35,.74),(.95,.82),(1.25,.88),(1.6,.92),(2.2,.93),(2.8,.94),(3.3,.92),(3.7,.90),(4.0,.84),(4.178,.78)]),
         botx=DS(L,[(0,.20),(.12,.165),(.45,.145),(1.0,.14),(2.0,.135),(3.0,.14),(3.8,.155),(4.07,.26),(4.178,.34)]),
         widx=DS(L,[(0,.895),(1.0,.897),(1.5,.88),(1.9,.868),(2.8,.870),(3.0,.895),(3.6,.897),(4.178,.88)]),
         shl=DS(L,[(0,.10),(.85,.14),(1.5,.10),(2.4,.12),(2.9,.15),(3.2,.19),(3.8,.23),(4.18,.14)]),shp=DS(L,[(0,1.8),(2.4,1.8),(3.2,2.7),(4.18,2.7)]),
         dsill=DS(L,[(0,.03),(1.3,.05),(2.0,.07),(2.8,.10),(3.4,.15),(3.9,.18),(4.18,.10)]),
         roofw=DS(L,[(0,.70),(1.3,.70),(2.3,.64),(3.3,.55),(4.18,.50)]),
         lod=DS(L,[(0,0),(1.15,0),(1.5,-.026),(2.6,-.032),(3.1,0),(4.18,0)]),crd=DS(L,[(0,0),(1.15,0),(1.5,-.01),(2.6,-.012),(3.1,0),(4.18,0)]),
         hcam=DS(L,[(0,0),(1.3,-.01),(2.8,.02),(3.4,.08),(4.0,.11),(4.18,.09)]),
         crown=.05,tuck=.07,archx=[(.055,.06),(.055,.06)],dkz=(L/2-3.75,.23),stx=[round(L/2-3.30-.04*k,4) for k in range(21)],gh0=.02,gh1=.30,endF=(.65,.30,.05,2.0),endR=(.60,.45,.05,2.0),hedge=.02,
         seamsx=DX(L,[1.38,2.52]),sidex=DR(L,[(1.43,2.52),(2.60,3.0)]),screenx=DR(L,[(1.30,1.98),(2.85,3.60)]),ghx=(L/2-3.6,L/2-1.32),roofx=L/2-2.3,
         hoodu=[.90,.78,.68,.60,.56,.50,.42,.34,.26,.18,.09,0.],hoodf=hood_sp,extras=[sp_x])
    if id=='mk':   # Ford Bronco 4 portes (U725, 2021-2024) : profil, vitrages, ouvrants et élargisseurs relevés sur trois vues calibrées (deux trois-quarts et un trois-quarts avant), cotes Ford
        L=4.811
        return V2(L,1.928,col=(.10,.30,.55),cam=37,tz=1.0,camh=1.9,loftL=4.40,loftX=L/2-.20-4.40/2,noglass=True,rim='mk',track=1.651,flare=0.,lipw=.012,
         topx=DS(L,[(.20,.80,0),(.22,1.04,.02),(.27,1.10,.05),(.70,1.17,.5),(1.45,1.25,.4),(1.52,1.275,.02),(1.97,1.80,.04),(2.06,1.852,.08),(4.42,1.852,.06),(4.47,1.80,.04),(4.59,1.31,.02),(4.60,1.22,0)]),
         beltx=DS(L,[(.20,1.07),(.5,1.14),(1.5,1.225),(1.56,1.225),(3.40,1.225),(3.52,1.31),(4.60,1.31)]),
         botx=DS(L,[(.20,.72),(.5,.62),(1.2,.50),(3.2,.50),(4.0,.58),(4.60,.62)]),
         widx=DS(L,[(.20,.74),(.3,.77),(.9,.805),(2.0,.805),(4.0,.805),(4.5,.79),(4.60,.77)]),
         roofw=.80,crown=.05,tuck=.03,tw=.3,rwid=.09,dsill=.09,endF=(.06,.97,.01,5.0),endR=(.06,.97,.01,5.0),hcam=.02,hedge=.02,gh0=.25,gh1=.35,blackpillars=True,vinyl=(L/2-4.60,L/2-1.98),vinylg=.05,vinylk=8,
         archx=[(.11,.12),(.11,.12)],
         seamsx=DX(L,[1.56,2.62,3.54]),sidex=DR(L,[(1.66,2.42),(2.73,3.35),(3.47,4.32)]),screenx=DR(L,[(1.52,2.06)]),ghx=(L/2-4.50,L/2-1.60),roofx=L/2-3.2,extras=[mk_x])
    if id=='mx':   # Renault Trucks C 6x4 cabine courte 2,30 m (2013-2024) en toupie 7 m³ : cabine relevée sur photos (caméra reconstituée)
        L=MX_L+(.9 if MXSCAN else 0.)
        return V2(L,2.55,col=(.95,.95,.93),cam=36,tz=1.6,camh=2.9,loftL=1.84-.10,loftX=L/2-(1.84+.10)/2,noglass=True,rim='c10',track=(2.05,1.86),
         topx=DS(L,[(1.84,3.12,0),(1.80,3.25,.04),(.75,3.26,.25),(.58,3.21,.05),(.33,2.12,.04),(.14,1.49,.04),(.10,1.38,0)]),
         beltx=DS(L,[(1.84,2.32),(1.38,2.32),(.69,2.13),(.33,2.12),(.10,1.40)]),
         botx=DS(L,[(1.84,1.25),(1.62,1.02),(.20,1.02),(.10,1.06)]),
         widx=DS(L,[(1.84,1.13),(1.70,1.15),(.30,1.15),(.14,1.13),(.10,1.10)]),
         roofw=.95,crown=.03,tuck=.02,shl=.02,tw=.3,endF=(.06,.96,.01,3.0),endR=(.06,.96,.01),gdepth_in=.01,hedge=.03,
         stx=DX(L,[.105,.12,.16,.30,.36,.56,.60,1.78,1.82]),
         seamsx=[],sidex=DR(L,[(.70,1.375)]),screenx=DR(L,[(.33,.60)]),ghx=(L/2-1.80,L/2-.35),roofx=L/2-1.2,extras=[mx_x])
    if id=='mu':   # berline électrique liftback (restylage 2021+) : profil, dessus, face et arrière relevés sur le plan coté (dimensions.com), cotes constructeur
        L=4.979
        return V2(L,1.97,col=(.03,.07,.20),cam=37,tz=.75,camh=1.6,noglass=True,rim='mu',track=(1.723,1.708),flare=0.,lipw=.014,archgx=.04,archgz=.04,
         topx=DS(L,[(4.9776,0.5481,0),(4.9664,0.5856,0),(4.9339,0.6394,0),(4.9189,0.6719,0),(4.9076,0.7069,0),(4.8976,0.7519,0),(4.8964,1.0769,0),(4.8951,1.0806,0),(4.8876,1.0856,0),(4.8726,1.0881,0),(4.8464,1.0869,0),(4.7739,1.0744,0),(4.7364,1.0706,0),(4.6676,1.0731,0),(4.4639,1.1544,0),(4.3564,1.1944,0),(4.2714,1.2244,0),(4.0989,1.2794,0),(4.0051,1.3069,0),(3.8589,1.3456,0),(3.7539,1.3681,0),(3.6414,1.3881,0),(3.4376,1.4156,0),(3.2664,1.4331,0),(3.1351,1.4431,0),(3.0789,1.4456,0),(2.9514,1.4456,0),(2.6626,1.4356,0),(2.5901,1.4294,0),(2.5114,1.4194,0),(2.3551,1.3906,0),(2.1926,1.3481,0),(2.0351,1.2969,0),(1.8676,1.2331,0),(1.7239,1.1694,0),(1.5326,1.0731,0),(1.3739,0.9844,0),(1.1651,0.9781,0),(1.0751,0.9731,0),(0.9639,0.9619,0),(0.8114,0.9381,0),(0.6401,0.9019,0),(0.4451,0.8506,0),(0.3039,0.8069,0),(0.2414,0.7844,0),(0.1851,0.7606,0),(0.0951,0.7119,0),(0.0514,0.6856,0),(0.0289,0.6681,0),(0.0276,0.5881,0),(0.0226,0.5806,0),(0.0214,0.2344,0),(0.0014,0.2281,0)]),
         beltx=DS(L,[(0,.70),(.3,.80),(1.0,.90),(1.4,.975),(1.9,.99),(2.6,.995),(3.0,1.007),(3.9,1.045),(4.07,1.075),(4.28,1.12),(4.55,1.07),(4.979,.93)]),
         botx=DS(L,[(4.979,0.459),(4.977,0.436),(4.973,0.394),(4.961,0.354),(4.943,0.333),(4.909,0.303),(4.873,0.281),(4.794,0.261),(4.775,0.246),(4.74,0.236),(4.655,0.221),(4.3995,0.188),(3.5195,0.188),(3.5,0.153),(3.4895,0.152),(3.4495,0.153),(3.4095,0.154),(3.3695,0.155),(3.34,0.156),(1.3895,0.156),(1.3765,0.17),(1.3595,0.202),(0.5595,0.201),(0.034,0.199),(0.014,0.2),(0.0015,0.204),(0,0.208)]),
         widx=DS(L,[(4.9776,0.12),(4.9701,0.2131),(4.9564,0.3069),(4.9401,0.3762),(4.9114,0.4681),(4.8739,0.5744),(4.8314,0.675),(4.8001,0.7269),(4.7664,0.7662),(4.7376,0.7906),(4.7089,0.8094),(4.6251,0.8519),(4.5814,0.8694),(4.3614,0.9505),(4.3014,0.9683),(4.2426,0.9797),(4.0839,0.9932),(3.6526,0.9944),(3.5826,0.9916),(3.5076,0.9806),(3.3601,0.9489),(3.2851,0.9406),(2.1239,0.9356),(1.6964,0.9362),(1.4489,0.9438),(1.3139,0.9588),(1.2339,0.965),(1.0426,0.9662),(0.8289,0.9638),(0.7189,0.96),(0.6126,0.9525),(0.5214,0.94),(0.4789,0.93),(0.4301,0.9138),(0.3951,0.8988),(0.3551,0.8762),(0.3264,0.8538),(0.3001,0.8262),(0.2464,0.7588),(0.1514,0.6225),(0.1126,0.5575),(0.0801,0.4938),(0.0514,0.4275),(0.0264,0.3569),(0.0089,0.2931),(0.0014,0.2525)]),
         roofw=0.9164,crown=0.0359,tuck=0.0112,shl=DS(L,[(0,.02),(.8,.02),(1.3,.1),(1.8,.1934),(4.98,.1934)]),shp=1.9614,tw=0.5174,dsill=0.043,rwid=0.052,bow=0.0126,ugm=(0.175,0.5122),
         endF=(.1,1.,.03,2.),endR=(.1,1.,.03,2.),hcam=[(-L/2,.03),(.8,.03),(1.05,.06),(1.2,.07),(1.4,.098),(1.6,.098),(1.8,.103),(2.0,.118),(2.2,.092),(L/2,.092)],hedge=0.03,gh0=0.08,gh1=0.2,
         stx=DX(L,[.032,.05,.08,.12,.2,.3,4.7,4.8,4.86,4.9,4.92,4.935,4.945,4.955,4.965,4.972]),
         seamsx=[],sidex=DR(L,[(1.965,2.82),(2.865,3.62),(3.5,3.92)]),screenx=DR(L,[(1.43,2.24),(4.04,4.64)]),ghx=(L/2-4.64,L/2-1.43),roofx=L/2-2.9,ycn=True,extras=[mu_x])
    if id=='my':   # SUV électrique compact 5 portes (2020-2024) : profil, dessus, face et arrière relevés sur le plan coté (dimensions.com), cotes constructeur
        L=4.751
        return V2(L,1.92,col=(.2,.22,.25),cam=37,tz=.75,camh=1.7,noglass=True,rim='my',track=(1.585,1.585),flare=0.,lipw=.014,archgx=.04,archgz=.04,
         topx=DS(L,[(4.7499,0.6569),(4.7461,0.7106),(4.7136,0.7856),(4.7124,1.0369),(4.7061,1.0894),(4.7049,1.2256),(4.7024,1.2344),(4.6949,1.2419),(4.6386,1.2519),(4.5236,1.2644),(4.4374,1.2819),(4.1374,1.3881),(4.0511,1.4156),(3.8899,1.4619),(3.7086,1.5056),(3.4286,1.5619),(3.1949,1.5994),(3.0299,1.6169),(2.8811,1.6244),(2.6874,1.6231),(2.4786,1.6119),(2.3549,1.5994),(2.1874,1.5669),(2.0499,1.5294),(1.9599,1.4994),(1.8811,1.4694),(1.7149,1.3931),(1.4586,1.2594),(1.1774,1.1006),(1.0961,1.0944),(0.9974,1.0781),(0.8499,1.0469),(0.7061,1.0131),(0.5786,0.9806),(0.4836,0.9531),(0.4011,0.9256),(0.2999,0.8856),(0.1236,0.8069),(0.0661,0.7781),(0.0374,0.7594),(0.0336,0.7481),(0.0324,0.5556),(0.0011,0.4944)]),
         beltx=DS(L,[(0,.65),(.3,.80),(.7,.93),(1.2,1.03),(1.7,1.075),(2.3,1.103),(3.0,1.148),(3.5,1.178),(3.7,1.205),(3.9,1.28),(4.3,1.285),(4.6,1.12),(4.751,.80)]),
         botx=DS(L,[(4.7499,0.5806),(4.7449,0.5356),(4.7349,0.5006),(4.7024,0.4294),(4.7011,0.3331),(4.6974,0.3131),(4.6861,0.2944),(4.2974,0.2606),(4.2661,0.2631),(4.2574,0.2719),(4.2524,0.2894),(4.2286,0.2894),(3.3674,0.2581),(3.3574,0.2569),(3.3561,0.1756),(3.2111,0.2094),(3.0574,0.2269),(1.3211,0.2219),(1.3174,0.2481),(0.4661,0.2244),(0.4636,0.1844),(0.2549,0.2431),(0.0424,0.2919),(0.0174,0.3019),(0.0061,0.3231),(0.0049,0.4606),(0.0011,0.4694)]),
         widx=DS(L,[(4.7499,0.1575),(4.7374,0.2206),(4.7186,0.2844),(4.6886,0.3688),(4.6649,0.4212),(4.6299,0.4838),(4.5961,0.5275),(4.5824,0.5494),(4.5399,0.6462),(4.5099,0.7025),(4.4836,0.74),(4.4524,0.7706),(4.4261,0.7906),(4.3961,0.8094),(4.3349,0.8406),(4.2486,0.875),(4.1686,0.8994),(4.0699,0.9219),(3.9786,0.9356),(3.8961,0.9431),(3.7699,0.9475),(3.6049,0.9456),(3.4824,0.9381),(3.3861,0.9269),(3.2661,0.9056),(3.2236,0.9006),(3.1686,0.8981),(2.6111,0.9031),(1.7761,0.9038),(1.1349,0.935),(0.8061,0.935),(0.7049,0.9325),(0.5461,0.9225),(0.4436,0.9088),(0.4036,0.8988),(0.3724,0.8875),(0.3436,0.8712),(0.3274,0.8575),(0.2974,0.825),(0.2524,0.7688),(0.1911,0.685),(0.1499,0.6212),(0.1274,0.5825),(0.0949,0.5188),(0.0536,0.4175),(0.0349,0.3575),(0.0186,0.2912),(0.0074,0.2288),(0.0011,0.1788)]),
         roofw=[(-2.2,0.3000),(-1.5,0.7033),(-0.8,0.7392),(0,0.7362),(0.8,0.7826),(1.5,0.5097)],crown=0.0245,tuck=0.0059,shl=[(-2.2,0.0500),(-1.5,0.1400),(-0.8,0.1200),(0,0.1000),(0.8,0.1000),(1.5,0.0600)],shp=1.1194,tw=0.3806,dsill=[(-2.2,0.0300),(-1.5,0.1150),(-0.8,0.0928),(0,0.0950),(0.8,0.0985),(1.5,0.0948)],rwid=0.0500,bow=0.0400,ugm=(0.1000,0.4139),
         endF=(.1,1.,.03,2.),endR=(.1,1.,.03,2.),hcam=.03,hedge=0.03,gh0=0.08,gh1=0.2,
         stx=DX(L,[.03,.05,.08,.12,.2,.3,4.47,4.56,4.63,4.66,4.68,4.696,4.706,4.716,4.726,4.736]),
         seamsx=[],sidex=DR(L,[(1.66,2.74),(2.67,3.60),(3.57,3.94)]),screenx=DR(L,[(1.20,2.20),(3.60,4.47)]),ghx=(L/2-4.47,L/2-1.20),roofx=L/2-2.88,ycn=True,extras=[my_x])
    raise KeyError(id)

# ---------------------------------------------------------------- export to the game (game coords: x=By, y=Bz, z=Bx)
PARTS=[(('bumper','skid','winch'),'bumpF',dict(z=0,th=40,r=.15,bump=1)),(('bumpr','lift'),'bumpR',dict(z=1,th=40,r=.15,bump=1)),
 (('grille','bar','gframe'),'grille',dict(z=0,th=26,r=.06)),(('mir','arm'),'mir*',dict(th=16,r=.08)),(('spoiler','spoil'),'spoiler',dict(z=1,th=22,r=.2)),
 (('scoop',),'scoop',dict(z=0,th=40,r=.15)),(('spare','sparec'),'spare',dict(z=1,th=40,r=.4)),(('snork','snorkh'),'snork*',dict(th=30,r=.06)),
 (('rr','foot','rrx','can'),'rack',dict(z=1,th=55,r=.3)),(('rollbar','lbar'),'rollbar',dict(z=1,th=60,r=.2)),(('step',),'step*',dict(th=40,r=.05)),
 (('deflector',),'defl',dict(z=0,th=50,r=.3)),(('boom','boombase','hook'),'boom',dict(z=1,th=65,r=.4)),(('lightbar','beac'),'beacons',dict(z=0,th=45,r=.1)),
 (('toolbox',),'tool*',dict(th=35,r=.2)),(('ac',),'ac',dict(z=1,th=55,r=.3)),(('exh',),'exh',dict(z=1,th=30,r=.05)),(('ant',),'ant',dict(z=1,th=16,r=.05)),
 (('flap',),'flap*',dict(z=1,th=30,r=.1)),(('wheelchock',),'chock*',dict(th=30,r=.1))]
MATK={'paint':'paint','glass':'glass','trim':'trim','chrome':'chrome','lamp':'head','tail':'tail','ind':'amber','dark':'dark','rubber':'rubber','grillebg':'dark','box':'cargo','blk':'dark','vinyl':'dark'}
def matinfo(m):
    b=m.node_tree.nodes.get('Principled BSDF');g=lambda k:b.inputs[k].default_value
    c=list(g('Base Color'))[:3];e=list(g('Emission Color'))[:3];es=g('Emission Strength')
    return dict(c=[round(v,4) for v in c],m=round(g('Metallic'),3),r=round(g('Roughness'),3),e=[round(v*es,3) for v in e] if es>0 else None,cc=round(g('Coat Weight'),2))
def odata(o,dg,split,need_uv):
    me=o.evaluated_get(dg).to_mesh();bm=bmesh.new();bm.from_mesh(me);o.evaluated_get(dg).to_mesh_clear();bm.transform(o.matrix_world)
    bm.normal_update()
    if split:
        th=math.radians(split);es=[e for e in bm.edges if len(e.link_faces)!=2 or e.calc_face_angle(0)>th]
        if es:bmesh.ops.split_edges(bm,edges=es)
    bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.normal_update();bm.verts.ensure_lookup_table()
    uvl=bm.loops.layers.uv.active if need_uv else None
    key={};P=[];N=[];UV=[];T=[];FM=[];FC=[]
    for f in bm.faces:
        tri=[]
        for l in f.loops:
            v=l.vert;uv=tuple(round(x,4) for x in l[uvl].uv) if uvl else None;k=(v.index,uv)
            if k not in key:
                key[k]=len(P);c=v.co;n=v.normal;P.append((c.y,c.z,c.x));N.append((n.y,n.z,n.x));UV.append(uv or (0,0))
            tri.append(key[k])
        T.append(tri);FM.append(f.material_index);c=f.calc_center_median();FC.append((c.y,c.z,c.x))
    bm.free()
    return np.array(P,np.float64).reshape(-1,3),np.array(N,np.float64).reshape(-1,3),np.array(UV,np.float64).reshape(-1,2),np.array(T,np.int64).reshape(-1,3),np.array(FM),np.array(FC).reshape(-1,3)
class Grp:
    def __init__(s,kind,key,mat,props=None):s.kind=kind;s.key=key;s.mat=mat;s.props=props or {};s.P=[];s.N=[];s.UV=[];s.T=[];s.nv=0
    def add(s,P,N,UV,T):s.P.append(P);s.N.append(N);s.UV.append(UV);s.T.append(T+s.nv);s.nv+=len(P)
def subset(P,N,UV,T,sel):
    T=T[sel];u,inv=np.unique(T.ravel(),return_inverse=True);return P[u],N[u],UV[u],inv.reshape(-1,3)
def export(S,vid):
    import json
    dg=bpy.context.evaluated_depsgraph_get();L=S['L'];W=S['W'];groups={}
    def G(kind,key,mat,props=None):
        k=(key,mat)
        if k not in groups:groups[k]=Grp(kind,key,mat,props)
        return groups[k]
    lights=[]
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH' or o.name.startswith('Plane'):continue
        base=o.name.split('.')[0];mats=[sl.material.name.split('.')[0] if sl.material else 'dark' for sl in o.material_slots] or ['dark']
        if base=='body':
            P,N,UV,T,FM,FC=odata(o,dg,50,False)
            for mi,mn in enumerate(mats):
                sel=FM==mi
                if not sel.any():continue
                g='paint' if mn=='paint' else 'glass' if mn=='glass' else 'cargo' if mn=='box' else 'btrim'
                G('def',g,g).add(*subset(P,N,UV,T,sel))
            continue
        lamp=(base in('lamp','hl','tl','rlamp') or base in S.get('lampx',())) and mats[0] in('lamp','tail')   # lampx : noms d'objets supplémentaires qui sont des feux (propre à un véhicule)
        P,N,UV,T,FM,FC=odata(o,dg,20 if base=='cargo' else 30,lamp)
        if not len(T):continue
        if base=='cargo':G('def','cargo','cargo').add(P,N,UV,T);continue
        if lamp:
            g=Grp('light','L%d'%len(lights),MATK.get(mats[0],mats[0]));g.add(P,N,UV,T);g.props=dict(front=mats[0]=='lamp');lights.append(g);continue
        if base in('dash','seat','stw','stcol','drv','helm','visor','arm','leg'):
            for mi,mn in enumerate(mats):
                sel=FM==mi
                if sel.any():G('int','int',MATK.get(mn,mn)).add(*subset(P,N,UV,T,sel))
            continue
        side=1 if P[:,0].mean()>0 else -1
        key='static';props=None
        pb=S.get('partmap',{}).get(base,base)                       # partmap : objet d'un véhicule rattaché à la pièce détachable d'un autre nom (pare-chocs, calandre)
        for names,k,pr in PARTS:
            if pb in names:
                props=dict(pr)
                if k.endswith('*'):k=k[:-1]+('L' if side>0 else 'R');props.setdefault('z',2 if side>0 else 3)
                if k=='bumpF' and P[:,2].mean()<0:k='bumpR';props['z']=1
                key=k;break
        for mi,mn in enumerate(mats):
            sel=FM==mi
            if not sel.any():continue
            mk=MATK.get(mn,mn);G('part' if key!='static' else 'static',key,mk,props).add(*subset(P,N,UV,T,sel))
    allg=list(groups.values())+lights
    # ---- baked ambient occlusion per vertex (vehicle + its wheels + ground), stored as occlusion 0..1
    from mathutils.bvhtree import BVHTree
    VV=[];TT=[];off=0
    for g in allg:
        for P,T in zip(g.P,g.T):pass
        Pc=np.concatenate(g.P);Tc=np.concatenate(g.T)
        if g.kind=='light':continue
        VV.append(Pc);TT.append(Tc+off);off+=len(Pc)
    # wheels as occluders (game coords: x lateral, y up, z forward)
    wr,ww,wy=S['wr'],S['ww'],S['wy'];seg=20;dgw=GAME[vid].get('dual')
    for ia,ax in enumerate(S['axles']):
        for sd,wyy in [(sd_,wy+o_) for sd_ in(1,-1) for o_ in((-dgw/2,dgw/2) if dgw and ia>=S.get('nf',1) else (0.,))]:
            ang=np.linspace(0,2*math.pi,seg,endpoint=False);ring=[]
            for xo in(-ww/2,ww/2):ring.append(np.stack([np.full(seg,sd*wyy+xo),wr+.01+np.sin(ang)*wr,ax+np.cos(ang)*wr],1))
            Pw=np.concatenate(ring+[np.array([[sd*wyy-ww/2,wr,ax],[sd*wyy+ww/2,wr,ax]])]);t=[]
            for i in range(seg):
                j=(i+1)%seg;t+=[[i,j,seg+j],[i,seg+j,seg+i],[2*seg,j,i],[2*seg+1,seg+i,seg+j]]
            VV.append(Pw);TT.append(np.array(t)+off);off+=len(Pw)
    G0=np.array([[-30,-.005,-30],[30,-.005,-30],[30,-.005,30],[-30,-.005,30]]);VV.append(G0);TT.append(np.array([[0,2,1],[0,3,2]])+off);off+=4
    VA=np.concatenate(VV);TA=np.concatenate(TT)
    bvh=BVHTree.FromPolygons([tuple(v) for v in VA],[tuple(int(i) for i in t) for t in TA],all_triangles=True)
    rng=np.random.default_rng(5);K=int(os.environ.get('AOK','28'));DMAX=.55
    u1=rng.random(K);u2=rng.random(K);r=np.sqrt(u1);th=2*math.pi*u2;HS=np.stack([r*np.cos(th),r*np.sin(th),np.sqrt(1-u1)],1)
    from mathutils import Vector as Vc
    t0=time.time()
    for g in allg:
        P=np.concatenate(g.P);N=np.concatenate(g.N);N=N/np.maximum(1e-9,np.linalg.norm(N,axis=1,keepdims=True));occ=np.zeros(len(P))
        if g.kind!='light':
            for i in range(len(P)):
                n=N[i];a=np.array([1.,0,0]) if abs(n[0])<.9 else np.array([0,1.,0]);t1=np.cross(n,a);t1/=np.linalg.norm(t1);t2=np.cross(n,t1)
                D=HS[:,0:1]*t1+HS[:,1:2]*t2+HS[:,2:3]*n;o=Vc(P[i]+n*.006);acc=0.
                for d in D:
                    h=bvh.ray_cast(o,Vc(d),DMAX)
                    if h[0] is not None:acc+=1-(h[3]/DMAX)**1.5
                occ[i]=acc/K
        g.occ=np.clip(occ*1.25,0,1)
    print('AO',vid,round(time.time()-t0,1),'s',flush=True)
    # pivots: parts -> bbox centre of the whole cluster, lights -> own centre, def/static -> origin
    cl={}
    for g in allg:
        Pc=np.concatenate(g.P)
        if g.kind=='part':cl.setdefault(g.key,[]).append(Pc)
    piv={k:((np.concatenate(v).min(0)+np.concatenate(v).max(0))/2) for k,v in cl.items()}
    bin_=bytearray();out=[];mats={}
    def pad():
        while len(bin_)%4:bin_.append(0)
    for g in allg:
        P=np.concatenate(g.P);N=np.concatenate(g.N);UV=np.concatenate(g.UV);T=np.concatenate(g.T)
        if g.kind=='part':pv=piv[g.key]
        elif g.kind=='light':pv=(P.min(0)+P.max(0))/2
        else:pv=np.zeros(3)
        rec=dict(k=g.kind,key=g.key,mat=g.mat,p=[round(float(v),4) for v in pv],nv=int(len(P)),ni=int(T.size));rec.update(g.props)
        q=np.round((P-pv)*2048).astype(np.int16);rec['op']=len(bin_);bin_+=q.tobytes();pad()
        if g.kind!='def':nn=N/np.maximum(1e-9,np.linalg.norm(N,axis=1,keepdims=True));rec['on']=len(bin_);bin_+=np.round(nn*127).astype(np.int8).tobytes();pad()
        if g.kind=='light':rec['ou']=len(bin_);bin_+=np.round(np.clip(UV,0,1)*65535).astype(np.uint16).tobytes();pad()
        rec['oa']=len(bin_);bin_+=np.round(g.occ*255).astype(np.uint8).tobytes();pad()
        big=len(P)>65535;rec['i32']=big;rec['oi']=len(bin_);bin_+=T.astype(np.uint32 if big else np.uint16).tobytes();pad()
        out.append(rec)
    for m in bpy.data.materials:
        n=m.name.split('.')[0]
        if m.use_nodes and m.node_tree.nodes.get('Principled BSDF'):mats[MATK.get(n,n)]=matinfo(m)
    # ---- metadata
    top=S['F']['top'];belt=S['F']['belt'];bot=S['F']['bot'];body=bpy.data.objects['body']
    def ray(x,obj=None,y=0.):
        best=None
        for ob in ([obj] if obj else [o for o in bpy.context.scene.objects if o.type=='MESH' and not o.name.startswith('Plane')]):
            mi=ob.matrix_world.inverted();ok,loc,nor,idx=ob.ray_cast(mi@Vector((x,y,9)),(mi.to_3x3()@Vector((0,0,-1))).normalized(),depsgraph=dg)
            if ok:
                z=(ob.matrix_world@loc).z
                if best is None or z>best:best=z
        return best
    scr=sorted(S.get('screens',[]),key=lambda ab:ab[0]);fr=scr[-1];rr=scr[0] if len(scr)>1 and scr[0][1]<.5 else None
    cabover=vid in('tr','dp','bs','ct','mx')
    roofu=dict(x4=.27,bs=.62,tw=.2,dp=.45,rd=.45,ml=.4,mx=.45).get(vid,(S['gh'][0]+S['gh'][1])/2)
    if vid=='tr':cg=bpy.data.objects['cargo'];rx=cg.location.x;roof=[ray(rx,cg),rx]
    else:rx=ux(S,roofu);roof=[ray(rx,body),rx]
    xrf=ux(S,fr[0]);cab=dict(w=W*.8,yb=belt(fr[0]),yt=ray(xrf-.12,body),zf=xrf-.18,rf=0)
    hood=None if cabover else [ray((ux(S,fr[1])+L/2)/2,body),(ux(S,fr[1])+L/2)/2]
    fz=max(float(np.concatenate(g.P)[:,2].max()) for g in allg if g.kind in('def','part') and g.key in('paint','bumpF','grille'))
    su=S['side'][-1] if S.get('side') else (.5,.6);um=(su[0]+su[1])/2;xd=ux(S,um)
    if vid=='bs':xd=L/2-2.35     # porte passagers (flanc droit), au milieu des quatre vantaux
    yb,yt=bot(um),belt(um)
    eng=[0,belt(.92)+.05,L/2-.85] if not cabover else [0,S['wr']*2+.45,L/2-.9]
    if vid=='bs':eng=[-.45,S['wr']*2+.25,L/2-.70]   # moteur avant, à droite du conducteur
    ex=S['exh'];exh=[ex[1],ex[2],ex[0]]
    meta=dict(id=vid,L=L,W=W,wx=round(S['wy'],4),dual=GAME[vid].get('dual'),axles=S['axles'],roof=roof,cab=cab,hood=hood,fz=round(fz-.04,3),door=[xd,(yb+yt)/2,min((yt-yb)*.42,.45)],
      L2=[W/2*.98,bot(.5),belt(.5)],zWF=ux(S,fr[0]),zWR=ux(S,rr[1]) if rr else None,eng=eng,exh=exh,groups=out,mats=mats,
      seams=[ux(S,u) for u in S.get('seams',[])],belt=[belt(.5),belt(.85)],hz=[ux(S,fr[1]),L/2],tz=[ux(S,rr[0]),-L/2] if (rr and vid in('rc','sd')) else None,cabover=cabover,
      side=[[ux(S,a),ux(S,b)] for a,b in S.get('side',[])],bot=bot(.5))
    os.makedirs(VEXP,exist_ok=True)
    open(f'{VEXP}/{vid}.json','w').write(json.dumps(meta));open(f'{VEXP}/{vid}.bin','wb').write(bytes(bin_))
    tv=sum(g['nv'] for g in out);ti=sum(g['ni'] for g in out)//3
    print('EXPORTED',vid,'verts',tv,'tris',ti,'bytes',len(bin_),'groups',len(out),flush=True)

# ---------------------------------------------------------------- contrôle : les roues ne traversent jamais la carrosserie
def wheel_clash(S):
    from mathutils.bvhtree import BVHTree
    TM=M('tyre_chk',(.03,.03,.03));RM=TM;DK=TM
    before=set(bpy.context.scene.objects);cand=[o for o in before if o.type=='MESH' and not o.name.startswith('Plane') and o.name.split('.')[0] in('body','cargo','bed','guard','flare','rail','bedside','fender')]
    dg=GAME[S['id']].get('dual')
    for ia,xa in enumerate(S['axles']):
        for sd in(1,-1):
            wy_=S['wyA'][0 if ia<S.get('nf',1) else 1] if S.get('wyA') else S['wy']   # voie de l'essieu, comme au montage des roues
            for o_ in((-dg/2,dg/2) if dg and ia>=S.get('nf',1) else (0.,)):wheel(xa,sd*(wy_+o_),S['wr'],S['ww'],sd,TM,RM,DK)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    def tree(o):
        me=o.evaluated_get(dg).to_mesh();mw=o.matrix_world;V=[tuple(mw@v.co) for v in me.vertices];Fs=[tuple(p.vertices) for p in me.polygons];o.evaluated_get(dg).to_mesh_clear()
        return BVHTree.FromPolygons(V,Fs)
    tyres=[o for o in bpy.context.scene.objects if o.name.split('.')[0]=='tyre'];tot=0;det=[]
    for t in tyres:
        bt=tree(t);c=t.data.vertices[0].co
        for o in cand:
            ov=tree(o).overlap(bt);n=len(ov)
            if n and os.environ.get('CHECKWD'):
                me=o.data;mw=o.matrix_world
                for i,j in ov[:6]:print('CLASHF',[tuple(round(v,3) for v in mw@me.polygons[i].center)],flush=True)
            if n:tot+=n;det.append((o.name,round(c.x,2),round(c.y,2),n))
    print('WHEELCLASH',S['id'],tot,det[:8],'objets testés',len(cand),flush=True)

# ---------------------------------------------------------------- boucle principale
def facedbg(S):
    for fwd in(1,-1):
        for y in(0.,.4,.7):
            print('FACE',S['id'],'F' if fwd>0 else 'R','y=%.1f'%y,'z-plat=(%.2f,%.2f)'%face_z(S,y,fwd),'x=%.3f'%(surf(S,y,.9,fwd) or 0))
        for z in(.7,.9,1.1):print('FLATHW',S['id'],'F' if fwd>0 else 'R','z=%.1f'%z,'%.2f'%flat_hw(S,z,fwd),'W/2=%.2f'%(S['W']/2))
for vid in WHICH:
    S=SPEC(vid)
    if EXPORT:
        build(S)
        if os.environ.get('FACEDBG'):facedbg(S)
        export(S,vid)                                  # l'export d'abord : le contrôle des roues ajoute des pneus d'essai à la scène
        if os.environ.get('CHECKW'):wheel_clash(S)
    else:sc,cam,tgt,dist=build(S);render(sc,cam,tgt,dist,vid,L=S['L'],ctr=(0,0,min(S.get('tz',.7),1.0) if vid not in('tr','dp','tw','bs') else S.get('tz',1.4)*.9))
print('DONE')
