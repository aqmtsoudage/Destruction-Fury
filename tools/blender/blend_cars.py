"""Blender: véhicules originaux (sans marque) de « Destruction Fury ! » : carrosseries sculptées par sections (profil de côté à congés,
plan, section à bombé/rentrant, passages de roue construits dans la forme, joints de portes, vitres en retrait), détails modélisés
(optiques, calandres, pare-chocs enveloppants, rétroviseurs, poignées, plaques, échappements creux...), intérieur, roues, rendus d'essai
ou export vers le jeu (EXPORT=1) avec occlusion ambiante cuite par sommet.
Usage : [EXPORT=1] blender -b -P blend_cars.py -- <id>[,<id>...]     (variables : DF_OUT, DF_TEX, DF_VEXP, SPP, RX, AOK)"""
import bpy, time, bmesh, math, sys, os, random
import numpy as np
from mathutils import Vector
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
    sun=bpy.data.lights.new('sun','SUN');sun.energy=3.;sun.angle=math.radians(5);so=bpy.data.objects.new('sun',sun);so.rotation_euler=(math.radians(50),0,math.radians(35));sc.collection.objects.link(so)
    for nm,loc,rot,sz,en in(('fill',(-5,-5,6),(40,0,-40),(8,8),420),('strip',(0,0,6),(0,0,0),(1.6,9),500)):
        ar=bpy.data.lights.new(nm,'AREA');ar.energy=en
        if nm=='strip':ar.shape='RECTANGLE';ar.size=sz[0];ar.size_y=sz[1]
        else:ar.size=sz[0]
        ao=bpy.data.objects.new(nm,ar);ao.location=loc;ao.rotation_euler=tuple(math.radians(v) for v in rot);sc.collection.objects.link(ao)
    bpy.ops.mesh.primitive_plane_add(size=120);g=bpy.context.object;g.name='Plane';gm=bpy.data.materials.new('ground');gm.use_nodes=True;b=gm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(.3,.3,.3,1);b.inputs['Roughness'].default_value=.9;g.data.materials.append(gm)
    return sc

def M(name,col,metal=0.,rough=.5,coat=0.,emit=None,es=0.,alpha=1.):
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    if coat:b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.04
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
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
        s.hedge=g('hedge',-1.);s.endF=g('endF',(.35,.72,.04));s.endR=g('endR',(.35,.72,.04));s.ddF=s.endF[2];s.ddR=s.endR[2]
        s.x0=s.xa+s.ddR;s.x1=s.xb-s.ddF
        s.arches=S.get('arches',[]);s.inner=S.get('inner',.6);s.seams=S.get('seamsx',[]);s.nt=g('nsub',0)
        mid=(s.x0+s.x1)/2;s.wcab=g('wcab',float(s.wid(S.get('roofx',mid))))
        s.sidex=S.get('sidex',[]);s.screenx=S.get('screenx',[]);s.gtop=S.get('gtop',9.);s.vinyl=S.get('vinyl')
        f0=lambda v:(lambda x:v)
        mk=lambda k:(pchip(S[k]) if isinstance(S.get(k),list) else f0(float(S.get(k,0.))))
        s.ws=max(s.screenx,key=lambda r:r[1]) if (s.screenx and g('flatws',True)) else None;s.apw=g('apw',.05);s.gcow=g('gcow',.05)
        if s.ws:
            xs0=s.ws[0];s.wsz=float(s.top(xs0))-s.crown-.012-float(s.belt(xs0))
        s.hoodu=g('hoodu');s.hoodf=g('hoodf')
        mkd=lambda k,v0:(pchip(S[k]) if isinstance(S.get(k),list) else f0(float(S.get(k,v0))))
        s.tuckf=mkd('tuck',.06);s.shlf=mkd('shl',.035);s.dsillf=mkd('dsill',.03);s.roofwf=mkd('roofw',.82)
        s.crz=pchip(S['crx']) if S.get('crx') else None;s.crd=mk('crd');s.lod=mk('lod');s.bulge=mk('bulge')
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
        zsg=float(s.belt(x));zsh=min(zsg,zt-cam-.035);zs=max(zsh+(zsg-zsh)*g,zb+.2);T=float(s.tuckf(x));Sh=float(s.shlf(x));tw=s.tw
        ha=s.arch_h(x);za=zb+ha;ch=s.ch;gd=s.gdepth*gv
        def yf(z):
            t=min(max((z-zb)/(zs-zb),0.),1.)
            return w-T*(1-t/tw)**2.2 if t<tw else w-Sh*((t-tw)/(1-tw))**1.8
        af=float(sstep(ha/.06))*s.flare
        zl=za+ch;z5=zl+(zs-zl)*.34;z6=zl+(zs-zl)*.68
        if s.crz is not None:z6=min(max(float(s.crz(x)),zl+(zs-zl)*.45),zs-.03);z5=zl+(z6-zl)*.5
        cd=float(s.crd(x));ld=float(s.lod(x))
        y4=yf(zl)+af;lipy=y4-s.lipw;inner=min(s.inner,.75*lipy)
        P=[(0.,zb),(inner,zb),(inner,za),(lipy,za),(y4,zl),(yf(z5)+af*.4-gd+ld,z5),(yf(z6)+af*.08-gd+cd,z6),(yf(zs)-gd*.4,zs)]
        ysh=yf(zs);cr=s.crown
        # gabarit hayon/toit (g=1)
        ysill=ysh-float(s.dsillf(x));yr=min(float(s.roofwf(x))*min(w,s.wcab),ysill-.06);zr=max(zt-cr-.012,zs+.02)
        rw=s.rwid;bw_=s.bow
        if wsf:
            hf=min(1.,max(0.,(zr-zs)/max(s.wsz,.05)));y0=ysill-.015;yr=min(yr,y0+(yr-y0)*hf) if hf<1 else yr;bw_*=hf
            rw=s.rwid+(s.apw-s.rwid)*float(sstep((x-s.ws[0])/.12))
        ug=[(ysill,zs+.008),((ysill+yr)/2+bw_,(zs+zr)/2),(yr,zr),(yr-rw,zt-cr*((yr-rw)/yr)**2),(yr*.5,zt-cr*.25),(0.,zt)]
        # gabarit capot / coffre (g=0)
        yh=ysh-.012;zhs=zt-cam
        f1=.9 if s.hedge<0 else min(.985,max(.74,1-s.hedge/max(yh,.1)))
        bg_=float(s.bulge(x))
        uh=[(ysh-.012,zs+.35*max(zhs-zs,.01)),(yh*f1,zt-cam*f1*f1),(yh*.68,zt-cam*.46),(yh*.46,zt-cam*.21+bg_*.12),(yh*.23,zt-cam*.05+bg_*.85),(0.,zt+bg_)]
        if s.hoodu:
            dn=s.S['L']/2-x;hf=s.hoodf or (lambda d,u:0.)
            zh=lambda u:zt-cam*u*u+bg_*float(np.interp(u,[0,.23,.46,.68,1],[1,.85,.12,0,0]))+hf(dn,u)
            uh=[(ysh-.012,zs+.35*max(zhs-zs,.01)+.6*hf(dn,1.)),(yh*f1,zh(f1))]+[(yh*u,zh(u)) for u in s.hoodu]
            nt=len(s.hoodu)-2;ya=ug[3][0]
            ug=ug[:4]+[(ya*(1-k/nt),zt-cr*(ya*(1-k/nt)/yr)**2) for k in range(1,nt+1)]
        for a,b in zip(uh,ug):P.append((a[0]+(b[0]-a[0])*g,a[1]+(b[1]-a[1])*g))
        P=np.array(P,float);P[:,0]*=ks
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
        def segmat(i):
            x=(X[i]+X[i+1])/2;g=(info[i]['g']+info[i+1]['g'])/2;side,scr=s.glass_state(x);ar=(info[i]['ha']+info[i+1]['ha'])>.008;gv=max(info[i]['gv'],info[i+1]['gv'])
            out=[]
            for k in range(n-1):
                if k==0:mm=2
                elif k in(1,2):mm=2
                elif k==3:mm=0 if ar else 2
                elif k in(4,5,6):mm=2 if (gv>.05) else 0
                elif k==7:mm=0
                elif k in(8,9):mm=1 if (side and g>.5) else ((2 if s.S.get('blackpillars') and g>.5 else 0))
                elif k==10:mm=0
                else:mm=1 if (scr and (g>.35 or (s.ws and s.ws[0]<x<s.ws[1]))) else 0
                out.append(mm)
            return out
        for i in range(m-1):
            sm=segmat(i)
            for j in range(rn):
                k=j if j<n-1 else rn-1-j
                a=i*rn+j;b=i*rn+(j+1)%rn;c=(i+1)*rn+(j+1)%rn;d=(i+1)*rn+j;F.append((a,d,c,b));mm=sm[k]
                if mm==0 and k>=10 and s.vinyl and s.vinyl[0]<=(X[i]+X[i+1])/2<=s.vinyl[1] and (info[i]['g']+info[i+1]['g'])/2>.6:mm=2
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
        nv=len(V);add=[];
        for ri,dd,sgn in((m-1,s.ddF,1),(0,s.ddR,-1)):
            res,tip=dome(ri,dd,sgn,ri*rn);i0=ri*rn
            rr=[ri*rn+np.arange(rn)]
            for q in res:
                rr.append(nv+np.arange(rn));nv+=rn;add.append(q)
            tipi=nv;nv+=1;add.append(tip)
            for a_,b_ in zip(rr[:-1],rr[1:]):
                for j in range(rn):
                    j2=(j+1)%rn
                    f=(a_[j],b_[j],b_[j2],a_[j2]) if sgn>0 else (a_[j],a_[j2],b_[j2],b_[j])
                    F.append(f);k=j if j<n-1 else rn-1-j;FM.append(2 if k<=2 else 0)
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
def rim_tgt(x,y,r,wd,side,r0,dark):
    """jante 22 pouces à 5 branches doubles en V (teinte bronze satiné), creux sombre, disque céramique et étrier jaune derrière"""
    AL=M('alloyn',(.62,.50,.32),1,.3);yf=y+side*(wd/2-.03);yb=y+side*(wd/2-.12)
    cyl('barrel',r0*.985,wd*.5,(x,y-side*wd*.02,r),(math.pi/2,0,0),dark,48)
    bpy.ops.mesh.primitive_torus_add(major_radius=r0*.965,minor_radius=.013,major_segments=48,minor_segments=8,location=(x,yf+side*.004,r),rotation=(math.pi/2,0,0));o=bpy.context.object;o.name='rimlip';o.data.materials.append(AL)
    for p in o.data.polygons:p.use_smooth=True
    cyl('disc',r0*.70,.03,(x,yb,r),(math.pi/2,0,0),M('brakec',(.30,.30,.31),.6,.45),40)
    box('caliper',.20,.06,.09,(x+r0*.48,yb+side*.025,r+r0*.30),M('calipy',(.85,.62,.02),0,.35),.012,(0,-.56,0),seg=1)
    rh=r0*.22;ro=r0*.955
    for k in range(5):
        a=2*math.pi*k/5+math.pi/2
        for sg in(-1,1):
            a1=a+sg*.05;a2=a+sg*.165
            p1=(x+math.cos(a1)*rh,r+math.sin(a1)*rh);p2=(x+math.cos(a2)*ro,r+math.sin(a2)*ro);ln=math.hypot(p2[0]-p1[0],p2[1]-p1[1]);ang=math.atan2(p2[1]-p1[1],p2[0]-p1[0])
            box('spoke',ln,.05,.026,((p1[0]+p2[0])/2,yf-side*.006,(p1[1]+p2[1])/2),AL,.008,(0,-ang,0),seg=1)
    cyl('hubc',r0*.26,.035,(x,yf,r),(math.pi/2,0,0),AL,32);cyl('cap',r0*.13,.04,(x,yf+side*.004,r),(math.pi/2,0,0),M('capm',(.012,.012,.014),.1,.2),24)
    for P,k,mt in((EMB_HEAD,1.7,M('embs',(.86,.84,.78),1,.16)),):               # emblème fictif sur le cache-moyeu
        q=r0*.13*k*.93;V=[(x-side*u*q,y+side*(wd/2-.0045),r+(v+.02)*q) for u,v in P];mesh_from('cap',V,[tuple(range(len(V))) if side<0 else tuple(range(len(V)-1,-1,-1))],[mt])
def wheel(x,y,r,wd,side,TM,RM,dark,rk=.6,style=None):
    seg=48;c=min(.08,r*.2);r0=r*rk;prof=[(r0,-wd/2,0)]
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
    if style=='tgt':return rim_tgt(x,y,r,wd,side,r0,dark)
    bpy.ops.mesh.primitive_circle_add(vertices=40,radius=r0*1.0,fill_type='NGON',location=(x,y+side*(wd/2-.035),r),rotation=(-side*math.pi/2,0,0));d=bpy.context.object
    me=d.data;uvl=me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            co=me.vertices[me.loops[li].vertex_index].co;uvl.data[li].uv=(co.x/(2*r0)+.5,co.y/(2*r0)+.5)
    me.materials.append(RM);cyl('barrel',r0*.97,wd*.45,(x,y,r),(math.pi/2,0,0),dark,32)

GAME={'x4':dict(wb=2.73,cgF=0.423,wr=0.389,ww=0.265),'jp':dict(wb=2.459,cgF=0.444,wr=0.415,ww=0.285),'rd':dict(wb=3.022,cgF=0.451,wr=0.407,ww=0.255),'pk':dict(wb=3.085,cgF=0.4384,wr=0.388,ww=0.265),
 'rc':dict(wb=2.45,cgF=0.48,wr=0.355,ww=0.27),'sd':dict(wb=2.946,cgF=0.486,wr=0.364,ww=0.28),'ht':dict(wb=2.517,cgF=0.52,wr=0.318,ww=0.225),'wg':dict(wb=2.65,cgF=0.4443,wr=0.31,ww=0.185),
 'tr':dict(wb=4.0,cgF=.46,wr=.54,ww=.38,tandem=1),'dp':dict(wb=4.2,cgF=.5,wr=.58,ww=.42,tandem=1),'tw':dict(wb=3.9,cgF=.47,wr=.52,ww=.38),'bs':dict(wb=4.9,cgF=.5,wr=.5,ww=.34),
 'mv':dict(wb=2.72,cgF=0.458,wr=0.343,ww=0.255),'ml':dict(wb=2.89,cgF=0.4337,wr=0.392,ww=0.275),'ct':dict(wb=4.1,cgF=.47,wr=.54,ww=.38,tandem=1),
 'sp':dict(wb=2.419,cgF=0.49,wr=0.315,ww=0.22),'mk':dict(wb=2.95,cgF=0.466,wr=0.402,ww=0.265),'mx':dict(wb=4.2,cgF=.5,wr=.58,ww=.42,tandem=1),
 'cy':dict(wb=2.895,cgF=0.5,wr=0.377,ww=0.3),'rv':dict(wb=2.995,cgF=0.478,wr=0.393,ww=0.285),'tg':dict(wb=2.791,cgF=0.47,wr=0.359,ww=0.235),
 'x3':dict(wb=2.972,cgF=0.465,wr=0.373,ww=0.3),'rr':dict(wb=2.997,cgF=0.4675,wr=0.408,ww=0.285),'dt':dict(wb=2.657,cgF=0.495,wr=0.347,ww=0.215)}
RK={'rc': 0.73, 'sp': 0.73, 'sd': 0.7, 'ht': 0.72, 'wg': 0.58, 'mv': 0.7, 'x4': 0.52, 'jp': 0.52, 'rd': 0.62, 'pk': 0.56, 'ml': 0.65, 'mk': 0.54, 'cy': 0.74, 'rv': 0.71, 'tg': 0.67, 'x3': 0.73, 'rr': 0.68, 'dt': 0.66, 'tr': 0.52, 'ct': 0.52, 'dp': 0.49, 'mx': 0.49, 'tw': 0.55, 'bs': 0.56}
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
    S['wb']=G['wb'];S['wr']=G['wr'];S['ww']=G['ww'];a=G['wb']*(1-G['cgF']);xf=a;xr=a-G['wb']
    axles=[xf]+([xr+.7,xr-.7] if G.get('tandem') else [xr]);S['xr']=xr;S['xf']=xf;S['axles']=axles;wr=S['wr'];ww=S['ww'];hw=S['W']/2
    S['wy']=hw-.42*ww;S['inner']=S['wy']-ww/2-.06
    tk=S['id'] in('tr','dp','tw','bs','ct','mx','mk');S['arches']=[(x,wr+S.get('archgx',.075 if tk else .05),2*wr+S.get('archgz',.085 if tk else .05)) for x in axles]
    H=Hull(S);S['H']=H
    # fonctions en u (comme avant) pour l'intérieur, les métadonnées et les détails
    S['F']=dict(top=lambda u:float(H.top(X(S,u))),belt=lambda u:float(H.belt(X(S,u))),bot=lambda u:float(H.bot(X(S,u))),wid=lambda u:float(H.wid(X(S,u))))
    if S.get('skin'):body=skin_body(S,[PA,GL,TR]);S['bodyx']=body
    else:
        body=H.build([PA,GL,TR]);S['body']=body
        if XQX and XQS>0:subdiv_body(body)
    if not EXPORT:
        for x in axles:
            for side in(1,-1):wheel(x,side*S['wy'],wr,ww,side,TM,RM,DK,float(os.environ.get('RIMK') or RK[S['id']]),S.get('rim'))
    mm=dict(PA=PA,GL=GL,TR=TR,CH=CH,LH=LH,LT=LT,LO=LO,DK=DK,RB=RB)
    if os.environ.get('NODET')!='1':   # NODET=1 : caisse nue, pour contrôler les reflets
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
def sweep(name,P,N,prof,mat,caps=True):
    """balaye un profil fermé [(d,dz)] le long d'un chemin P (n,3) ; N (n,2) = normale sortante dans le plan xy"""
    P=np.asarray(P,float);N=np.asarray(N,float);n=len(P);M=len(prof);V=[]
    for i in range(n):
        for d,dz in prof:V.append((P[i,0]+N[i,0]*d,P[i,1]+N[i,1]*d,P[i,2]+dz))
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
def lathe(name,prof,mat,c,axis='x',seg=20,closed=None):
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
    if closed:return solid(name,V,F,mat)
    # orientation : la normale de la 1re face doit s'éloigner de l'axe
    Vn=np.array(V);f=F[0];nn=np.cross(Vn[f[1]]-Vn[f[0]],Vn[f[2]]-Vn[f[1]]);cen=Vn[list(f)].mean(0);rad=cen-np.array(c,float)
    ax={'x':0,'y':1,'z':2}[axis];rad[ax]=0
    if np.dot(nn,rad)<0:F=[tuple(reversed(q)) for q in F]
    return mesh_from(name,V,F,[mat] if mat else None,None,True)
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
def bumper_swept(S,name,z,prof,mat,end='f',stop=None,off=.0,**kw):
    """pare-chocs enveloppant : profil balayé le long du contour du bout de la caisse, avec retours sur les flancs jusqu'à x=stop"""
    P,N=contour(S,z,end,off,stop,**kw);return sweep(name,P,N,prof,mat)
BLADE=[(-.012,-.058),(.03,-.062),(.05,-.046),(.056,-.01),(.056,.012),(.05,.046),(.03,.062),(-.012,.058)]
def plate(S,name,x,y,z,fwd=1,w=.36,h=.14,mat=None,frame=None):
    """plaque d'immatriculation (verticale, face vers fwd) sur un cadre noir"""
    o=box(name,.012,w+.02,h+.02,(x,y,z),frame,0,seg=1);o2=box(name,.014,w,h,(x+fwd*.002,y,z),mat,0,seg=1);return o,o2
def mirror_unit(S,m,x,yb,z,side,mat,sz=1.,gap=.05):
    """rétroviseur : coque lofée (rectangle arrondi), glace sombre côté conducteur (vers l'arrière), bras ; objets 'mir' et 'arm' par côté"""
    b=.085*sz;c=.058*sz;d=.095*sz;yc=yb+gap+b;rings=[]
    for dx,sc in((0,.97),(.25,1.0),(.58,.92),(.86,.68),(1.0,.36)):
        r=[]
        for i in range(12):
            t=2*math.pi*i/12;ct,st=math.cos(t),math.sin(t);e=2/2.6
            r.append((x+dx*d,side*(yc+b*sc*np.sign(ct)*abs(ct)**e),z+c*sc*np.sign(st)*abs(st)**e))
        rings.append(r)
    sh=loft_rings('mir',rings,mat);gl=box('mir',.01*sz,b*1.7,c*1.55,(x-.004*sz,side*yc,z),m['DK'],0,seg=1)
    arm=box('arm',.05*sz,gap+b*.6,.02*sz,(x+.02*sz,side*(yb+(gap+b*.6)/2-.01),z-c*.55),mat,.006,seg=1)
    return sh,gl,arm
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
EXH={'rc':('r',.50,.30,2),'sd':('r',.62,.30,2),'ht':('r',.42,.295,2),'wg':('r',-.55,.28,1),'x4':('r',-.62,.55,1),'jp':('r',-.6,.58,1),'rd':('r',-.66,.52,1),'pk':('r',-.72,.55,1),
 'tr':('s',1.45),'dp':('s',1.55),'tw':('s',.4),'bs':('r',-.8,.45,1),'mv':('r',.62,.30,2),'ml':('x',-.85,1.03,.62),'ct':('s',1.55),'sp':('r',0.,.30,1),'mk':('r',-.6,.55,1),'mx':('s',1.55),
 'cy':('x',-2.45,.609,.387),'rv':('r',.64,.40,2),'tg':('r',-.55,.36,1),'x3':('r',.66,.40,2),'rr':('r',-.6,.40,1),'dt':('r',-.6,.38,1)}
def interior(S,m):
    vid=S['id'];L=S['L'];F=S['F'];top=F['top'];belt=F['belt'];bot=F['bot'];wid=F['wid']
    LL=S.get('loftL',L);x0=S.get('loftX',0)-LL/2;xu=lambda x:min(1,max(0,(x-x0)/LL))
    scr=sorted(S.get('screens',[]),key=lambda ab:ab[0]);fr=scr[-1];xb=ux(S,fr[1])
    SEAT=M('seatm',(.05,.048,.046),0,.85);DASH=M('dashm',(.022,.022,.024),0,.55);SUIT=M('suit',(.55,.1,.04),0,.75);HELM=M('helmet',(.8,.79,.75),.1,.22,coat=.8)
    truck=vid in('tr','dp','tw','bs','ct','mx');xs=xb-(1.25 if not truck else 1.2 if vid=='bs' else 1.0);us=xu(xs);roof=top(us);hw=wid(us)*.98;floor=bot(us)+.1
    zh=min(roof-.36,floor+1.25) if vid=='bs' else roof-(.3 if truck else .2)
    yd=hw*.46;zsh=zh-.27;zhip=zh-.8;st=max(floor+.08,zhip-.04)
    xd=xb-.28;box('dash',.5,2*hw*.84,.2,(xd,0,belt(xu(xd))-.07),DASH,.03,seg=1)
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
        for sd in((1,-1) if e[3]==2 else (1,)):exhaust(-L/2+.01,sd*e[1],e[2],S.get('exr',.042),S.get('exl',.17),m['CH'],m['DK'])
        S['exh']=(-L/2-.12,e[1],e[2])
    else:
        x=e[1]+.15;top=S['F']['top'](.5)+.45;cyl('stack',.075,top-1.0,(x,W/2+.08,(top+1.0)/2),(0,0,0),m['CH'],16);cyl('stackb',.03,.3,(x,W/2,1.4),(0,math.pi/2,0),m['CH'],8)
        S['exh']=(x,W/2+.08,top+.08)
    if S['id'] in('tr','dp','tw','ct','mx'):
        for sd in(1,-1):box('tl',.05,.3,.14,(-L/2+(.04 if S['id'] not in('tr','ct') else -.03),sd*(W/2-.28),1.15 if S['id']!='tr' else 1.25),m['LT'],.012,seg=1)

VIEWDEF={'q':(35,18,1.9),'s':(90,5,1.7),'f':(0,8,1.7),'r':(180,8,1.7),'rq':(145,18,1.9),'t':(90,80,1.6),'qh':(35,38,1.9),'sq':(35,6,1.7),'fq2':(-35,18,1.9),'rq2':(-145,18,1.9),'qc':(30,10,1.1)}
def render(sc,cam,tgt,dist,name,views=None,L=4.5,ctr=None):
    views=views or os.environ.get('VIEWS','q,s,rq').split(',');files=[]
    cam.data.lens=50;c=Vector(ctr or (0,0,.65))
    for vw in views:
        if vw.startswith('cam'):
            cv=[float(v) for v in os.environ['CAM_'+vw].split(',')];cx,cy,cz,tx,ty,tz,ln,rx,ry=cv[:9];roll=cv[9] if len(cv)>9 else 0.   # 10e valeur facultative : roulis (degrés)
            cam.data.lens=ln;cam.location=(cx,cy,cz);q=(Vector((tx,ty,tz))-cam.location).to_track_quat('-Z','Y')
            if roll:
                from mathutils import Quaternion
                q=q@Quaternion((0,0,1),math.radians(roll))
            cam.rotation_euler=q.to_euler()
            sc.render.resolution_x=int(rx);sc.render.resolution_y=int(ry)
            cam.data.shift_x,cam.data.shift_y=(-cv[10]/rx,cv[11]/rx) if len(cv)>11 else (0,0)   # 11e et 12e valeurs facultatives : décalage du centre optique (pixels)
            camt=os.environ.get('CAMT')=='1'   # fond transparent (Film > Transparent, sol masqué) : silhouette nette pour la planche de contrôle
            pl=bpy.data.objects.get('Plane')
            if camt:
                sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
                if pl:pl.hide_render=True
            os.makedirs(OUT,exist_ok=True);sc.render.filepath=f'{OUT}/{name}_{vw}.png';bpy.ops.render.render(write_still=True);files.append(sc.render.filepath)
            if camt:
                sc.render.film_transparent=False
                if pl:pl.hide_render=False
            sc.render.resolution_x=RX;sc.render.resolution_y=int(RX*.5625);cam.data.lens=50;cam.data.shift_x=cam.data.shift_y=0;continue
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
def plate_rear(S,m,z,w=.36,h=.14,y=0.,fwd=-1):
    xs=surf(S,y,z,fwd)
    if xs is not None:plate(S,'plate',xs+fwd*.004,y,z,fwd,w,h,mm_(m)['PL'],m['TR'])
def flares_all(S,m,mat=None,which=None,sc=1.):
    for xa in (which or S['axles']):
        if not any(abs(a[0]-xa)<1e-6 for a in S['arches']):continue
        if not(S['H'].x0<xa<S['H'].x1):continue
        for sd in(1,-1):arch_trim(S,'flare',xa,sd,mat or m['TR'],None,sc)
def rc_x(S,m):
    """911 (992) : phares ovales verticaux sur les ailes (projecteur rond à quatre points), bouclier à trois entrées d'air et bandeau clignotant,
    bandeau de feux arrière pleine largeur, grille moteur à lamelles, becquet intégré"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.30,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.36,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.27,.62,.15,1,0,.03,.05,pw=8,pair=False)
    cpatch(S,'grille',GB,.56,.28,.36,.15,1,30,.03,.05,pw=6,taper=.1)
    for i in range(3):
        cpatch(S,'bar',m['TR'],0,.225+i*.045,.56,.009,1,0,.036,.01,pw=8,pair=False)
        cpatch(S,'bar',m['TR'],.56,.235+i*.045,.32,.009,1,30,.036,.01,pw=8)
    cpatch(S,'ind',m['LH'],.56,.385,.30,.014,1,30,.036,.01,pw=8)
    yl=.655;xl=X_(.40)
    cpatch(S,'bezel',M('lgl',(.30,.31,.33),1,.25),yl,0,.25,.31,1,6,.010,.03,pw=2.,pitch=62,xtop=xl)
    cpatch(S,'lamp',m['LH'],yl,0,.20,.255,1,6,.016,.03,pw=2.,pitch=62,xtop=xl,sub=(.02,.02,.98,.98))
    cpatch(S,'tl',m['LT'],0,.70,1.50,.026,-1,0,.012,.02,pw=10,pair=False,sub=(.05,.4,.95,.6))
    cpatch(S,'tl',m['LT'],.62,.69,.30,.06,-1,30,.014,.02,pw=6,taper=.25)
    cpatch(S,'diff',GB,0,.25,1.10,.10,-1,0,.02,.03,pw=6,pair=False)
    cpatch(S,'refl',m['LT'],.68,.42,.12,.018,-1,30,.02,.01,pw=8)
    tpatch(S,'louvre',GB,X_(4.28),X_(3.80),.02,.44)
    for k in range(6):
        x=X_(3.86+k*.075);tpatch(S,'louvre',m['TR'],x-.008,x+.008,.02,.44,proud=.008,nx=1,ny=3)
    plate_rear(S,m,.50)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.09,m['PA'])
    handles_all(S,m,[X_(2.62)],.86,m['PA'])
    skirts(S,m,0.2,0.09,GB)
    wipers(S,m)
    flap_fuel(S,X_(.55),.71,1,m['PA'])
def sd_x(S,m):
    """Challenger SRT Hellcat : calandre pleine largeur avec quatre phares ronds à halo, bossage et écope de capot avec extracteurs,
    lame avant, bandeau de feux arrière pleine largeur, becquet de malle, quatre sorties"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.36,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.40,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.70,1.62,.24,1,0,.02,.05,pw=9,pair=False,bez=m['TR'],bw=.015)
    for y in(.56,.74):cpatch(S,'lamp',m['LH'],y,.70,.13,.13,1,0,.03,.03,pw=2.,sub=(.02,.02,.98,.98),bez=m['LH'],bw=.012)
    cpatch(S,'grille',GB,0,.40,1.25,.13,1,0,.022,.05,pw=6,pair=False)
    cpatch(S,'lip',GB,0,.21,1.62,.04,1,0,.04,.02,pw=8,pair=False)
    cpatch(S,'ind',m['LO'],.88,.66,.03,.06,1,62,.02,.01,pw=6)
    scoop(S,m,X_(.95),X_(.38),.34,.055,mat=m['PA'])
    tpatch(S,'louvre',GB,X_(1.30),X_(.98),.24,.38)
    cpatch(S,'tl',m['LT'],0,.88,1.66,.11,-1,0,.012,.02,pw=10,pair=False,sub=(.05,.3,.95,.7))
    cpatch(S,'diff',GB,0,.30,1.20,.08,-1,0,.02,.03,pw=6,pair=False)
    ducktail(S,m,X_(4.80),X_(4.98),1.5,m['PA'],lift=.04)
    for sd in(1,-1):exhaust(-L/2+.01,sd*.50,.30,.042,.07,m['CH'],m['DK'])
    plate_rear(S,m,.60)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.1,m['PA'])
    handles_all(S,m,[X_(2.95)],.94,m['PA'])
    skirts(S,m,0.21,0.1,GB)
    wipers(S,m)
    flap_fuel(S,X_(4.05),.93,-1,m['PA'],r=.05)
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
def x4_x(S,m):
    """Land Cruiser 70 : pare-chocs acier, calandre à lames horizontales entre deux phares ronds dans des boîtiers carrés,
    clignotants d'angle, élargisseurs, snorkel, marchepieds, portes arrière battantes"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.62,PLAS_T,m['TR'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.62,PLAS,m['TR'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,1.07,.86,.30,1,0,.02,.05,pw=8,pair=False,bez=m['TR'],bw=.02)
    for i in range(4):cpatch(S,'bar',m['TR'],0,.965+i*.07,.82,.014,1,0,.03,.01,pw=8,pair=False)
    cpatch(S,'bezel',GB,.70,1.08,.25,.24,1,0,.012,.03,pw=6)
    lamp_round(S,m,.70,1.08,.088,bez=m['CH'])
    cpatch(S,'amber',m['LO'],.76,.88,.12,.05,1,10,.02,.01,pw=6)
    flares_all(S,m,m['TR'],sc=1.35)
    xa,xb=X_(1.20),X_(1.60)
    rod('snork',(xa,-.93,1.08),(xb,-.93,1.92),.05,m['DK'],10);box('snorkh',.16,.12,.12,(xb,-.93,1.97),m['DK'],.02,seg=1)
    lamp_rect(S,m,.80,1.02,.10,.26,-1,.03,'tl',m['LT'],.012)
    box('seam',.012,.012,.90,(-L/2-.002,0,1.38),m['DK'],.002,seg=1)
    box('handle',.03,.12,.03,(-L/2-.01,-.12,1.30),m['TR'],.008,seg=1)
    plate_rear(S,m,.82)
    for sd in(1,-1):box('step',1.95,.16,.04,(X_(2.45),sd*.90,.50),m['DK'],.01,seg=1)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.1)
    handles_all(S,m,[X_(2.32),X_(3.22)],1.27,m['TR'])
    roof_rack(S,m,X_(4.6),X_(2.15),0.7,m['DK'],basket=True)
    wipers(S,m,2,None,.42)
    mudflaps(S,m)
def jp_x(S,m):
    """Wrangler JL : calandre à 7 fentes verticales encadrant deux phares ronds, pare-chocs acier, gros élargisseurs, charnières
    et loquets de capot apparents, feux arrière verticaux, roue de secours sur le hayon, rock rails"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.74,PLAS_T,m['TR'],'f',stop=xf+wr+.04)
    bumper_swept(S,'bumpr',.74,PLAS,m['TR'],'r',stop=xr-wr-.04)
    grille_box(S,m,1.04,.68,.30,n=7,vertical=True,frame=m['PA'],bars=m['TR'])
    lamp_round(S,m,.60,1.07,.095)
    lamp_rect(S,m,.82,1.08,.10,.24,-1,.03,'tl',m['LT'],.012)
    flares_all(S,m,m['TR'],sc=1.6)
    xs=surf(S,0,1.15,-1)
    if xs:spare(xs-.16,1.15,S['wr'],S['ww'],m)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.0)
    handles_all(S,m,[X_(2.25)],1.18,m['TR'])
    for sd in(1,-1):
        for z in(.80,1.12):box('hinge',.12,.02,.05,(X_(1.34),sd*.895,z),m['TR'],.01,seg=1)
        box('latch',.06,.08,.04,(X_(.25),sd*.66,1.31),m['TR'],.008,seg=1)
        box('step',1.25,.12,.10,(X_(1.85),sd*.88,.56),m['TR'],.012,seg=1)
    plate_rear(S,m,.80)
    roof_rack(S,m,X_(3.9),X_(1.85),0.68,m['DK'],basket=True)
    wipers(S,m,2,None,.4)
def rd_x(S,m):
    """Defender 110 : phares carrés arrondis à anneau de jour, calandre fine, entrée basse et sabot alu, ouïe d'aile, habillages noirs
    d'arches et de bas de portes, vitres alpines, feux arrière carrés verticaux, roue de secours sur la porte arrière"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.62,SUVB,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.64,SUVB,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,1.03,.80,.15,1,0,.02,.05,pw=6,pair=False,bez=m['TR'],bw=.012)
    for i in range(2):cpatch(S,'bar',m['PA'],0,1.005+i*.05,.76,.014,1,0,.03,.01,pw=8,pair=False)
    lampset(S,m,.74,1.04,.25,.22,1,10,.012,.03,kw=.62,kh=.72,pw=4.5,sub=(.08,.08,.92,.92))
    cpatch(S,'drl',m['LH'],.74,1.12,.14,.012,1,10,.026,.01,pw=8)
    cpatch(S,'grille',GB,0,.72,.86,.12,1,0,.03,.05,pw=8,pair=False)
    skid_plate(S,m,.52,.80,.09,m['CH'])
    cpatch(S,'grille',GB,0,1.12,.16,.05,1,0,.012,.02,pw=6,xat=X_(1.05))
    flares_all(S,m,m['TR'],sc=1.2)
    for sd in(1,-1):side_strip(S,'trim',X_(4.0),X_(1.30),.56,.16,sd,m['TR'])
    cpatch(S,'alpine',m['GL'],0,1.87,.34,.06,1,0,.006,.01,pw=6,xat=X_(4.05))
    xs=surf(S,0,1.30,-1)
    if xs:spare(xs-.16,1.30,S['wr'],S['ww'],m)
    lamp_rect(S,m,.86,1.15,.10,.30,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.80)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.05)
    handles_all(S,m,[X_(2.40),X_(3.40)],1.22,m['PA'])
    roof_rack(S,m,X_(4.45),X_(2.25),0.72,m['DK'],basket=False)
    wipers(S,m,2,None,.42)
def pk_x(S,m):
    """Hilux double cabine : grande calandre trapèze noire à barre chromée, phares fins effilés, entrée basse et antibrouillards, sabot,
    élargisseurs, benne à parois, ridelle et feux verticaux"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.62,SUVB,m['PA'],'f',stop=xf+wr+.06)
    cpatch(S,'grille',GB,0,.96,.98,.32,1,0,.025,.05,pw=4,taper=.18,pair=False,bez=m['CH'],bw=.018)
    cpatch(S,'bar',m['CH'],0,1.02,.92,.04,1,0,.04,.02,pw=8,pair=False)
    lampset(S,m,.68,1.12,.42,.115,1,26,.014,.03,kw=.80,kh=.78,pw=6,taper=.2,slant=.10,sub=(.15,.3,.85,.7))
    cpatch(S,'grille',GB,0,.68,.80,.10,1,0,.03,.05,pw=6,pair=False)
    cpatch(S,'bezel',GB,.72,.70,.16,.10,1,25,.025,.03,pw=5)
    skid_plate(S,m,.52,.80,.08,m['CH'])
    flares_all(S,m,m['TR'],sc=1.2)
    # benne : parois, plancher, ridelle, passages de roue découpés
    PAN=m['PA'];xb0=X_(5.30);xb1=X_(3.20);hw=S['W']/2-.01;zb,zt=.56,1.22
    for sd in(1,-1):
        o=box('bed',xb1-xb0,.06,zt-zb,((xb0+xb1)/2,sd*(hw-.03),(zb+zt)/2),PAN,.008,seg=1)
        c=cyl('well',wr+.07,.4,(xr,sd*(hw-.1),wr+.02),(math.pi/2,0,0),m['DK'],40);cut(o,c)
        arch_trim(S,'flare',xr,sd,m['TR'],None,1.2,obj=o,zb=zb,R=wr+.07,zat=2*wr+.09)
        box('bedrail',xb1-xb0,.09,.025,((xb0+xb1)/2,sd*(hw-.045),zt+.012),m['TR'],.006,seg=1)
    box('bed',.06,2*hw-.12,zt-zb,(xb0+.03,0,(zb+zt)/2),PAN,.008,seg=1)
    box('bed',.05,2*hw-.12,zt-zb-.08,(xb1-.025,0,(zb+zt)/2+.04),PAN,.006,seg=1)
    box('bedfloor',xb1-xb0-.1,2*hw-.12,.04,((xb0+xb1)/2,0,.80),m['DK'],0,seg=1)
    for k in range(6):box('rib',xb1-xb0-.3,.03,.02,((xb0+xb1)/2,-.68+k*.27,.83),m['TR'],.005,seg=1)
    for sd in(1,-1):lens_rect('tl',xb0,sd*(hw-.10),1.02,.14,.34,.03,m['LT'],-1,None,.006,.01)
    box('handle',.03,.20,.04,(xb0-.02,0,1.12),m['TR'],.008,seg=1)
    box('bumpr',.16,2*hw-.05,.16,(-L/2+.08,0,.62),m['CH'],.04,seg=2)
    x=cowl(S)-.1;mirrors_all(S,m,x,blt(S,x)+.14,m['PA'],1.1)
    handles_all(S,m,[X_(2.25),X_(3.0)],1.20,m['PA'])
    for sd in(1,-1):
        rod('step',(X_(3.05),sd*.93,.47),(X_(1.55),sd*.93,.47),.04,m['CH'],10)
        rod('rollbar',(X_(3.30),sd*.72,1.22),(X_(3.42),sd*.66,1.74),.035,m['DK'],10);rod('rollbar',(X_(3.42),sd*.66,1.74),(X_(3.95),sd*.72,1.22),.035,m['DK'],10)
    rod('rollbar',(X_(3.42),-.66,1.74),(X_(3.42),.66,1.74),.035,m['DK'],10)
    wipers(S,m,2,None,.5)
    mudflaps(S,m)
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
def tr_x(S,m):
    mm_(m);L=S['L'];xf=L/2;cab0=xf-1.95;wr=S['wr']
    chassis(S,m,-L/2+.2,cab0+.2,.95)
    cargo_box(S,m,-L/2,cab0-.08,1.17,3.35,M('box',(.92,.92,.9),0,.4,coat=.5))
    truck_front(S,m,1.05,1.25,.85,m['DK'],wx=3.05)
    big_mirrors(S,m,xf-.3,2.2,m['TR'])
    handles_all(S,m,[xf-.95],1.55,m['TR'])
    wipers(S,m,2,xf-.12,.8)
    prism_y('deflector',[(xf-.65,2.93),(xf-1.8,2.93),(xf-1.8,3.42),(xf-1.25,3.2)],-1.05,1.05,m['PA'])
    for k in range(5):beacon(S,m,xf-.4,-.8+k*.4,2.95)
    mudflaps(S,m)
    cyl('fuelt',.22,.9,(xf-2.4,-1.0,.95),(0,math.pi/2,0),m['CH'],18)
    for sd in(1,-1):
        box('step',.4,.18,.05,(xf-.75,sd*1.15,.62),m['CH'],.01,seg=1);box('step',.4,.18,.05,(xf-.75,sd*1.15,.98),m['CH'],.01,seg=1)
    box('bumpr',.12,W_(S)-.2,.16,(-L/2-.08,0,.62),m['DK'],.02,seg=1)
    plate(S,'plate',-L/2-.01,0,.95,-1,.36,.14,mm_(m)['PL'],m['TR'])
    for k in range(6):box('ind',.03,.08,.04,(xf-1.95-.0+.12,-1.0+k*.4,3.37),m['LO'],.004,seg=1)
def W_(S):return S['W']
def dp_x(S,m):
    mm_(m);L=S['L'];xf=L/2;cab0=xf-2.05;wr=S['wr']
    chassis(S,m,-L/2+.2,cab0+.2,1.0)
    BM=M('bed',(.25,.25,.24),.6,.5);x0=-L/2+.1;x1=cab0-.15
    box('bedf',x1-x0,2.4,.1,((x0+x1)/2,0,1.3),BM,.02,seg=1)
    for sd in(1,-1):
        prism_y('beds',[(x0,1.25),(x1,1.25),(x1,2.78),(x0+.7,2.45),(x0,2.38)],sd*1.16-.04,sd*1.16+.04,BM)
        for k in range(5):box('rib',.06,.06,1.05,(x0+.4+k*.7,sd*1.22,1.85),BM,.01,seg=1)
    box('bedfr',.1,2.4,1.55,(x1,0,2.05),BM,.02,seg=1);box('bedr',.08,2.4,1.0,(x0,0,1.78),BM,.02,seg=1)
    prism_y('canopy',[(x1,2.78),(x1+.9,2.92),(x1+.9,3.0),(x1,2.88)],-1.2,1.2,BM)
    GR=M('gravel',(.22,.2,.17),0,.95);rings=[]
    for i in range(9):
        t=i/8;x=x0+.15+t*(x1-x0-.3);pk=1.55+.42*math.sin(math.pi*min(1,t*1.1))**.8
        rings.append([(x,-1.05,1.33),(x,-.9,pk*.9),(x,-.4,pk),(x,.4,pk),(x,.9,pk*.9),(x,1.05,1.33)])
    loft_rings('gravel',rings,GR)
    truck_front(S,m,1.1,1.3,.9,m['DK'],wx=3.25)
    big_mirrors(S,m,xf-.3,2.25,m['TR'])
    handles_all(S,m,[xf-.95],1.6,m['TR'])
    wipers(S,m,2,xf-.12,.8);mudflaps(S,m)
    for k in range(3):beacon(S,m,xf-.45,-.5+k*.5,3.0)
    box('bumpr',.12,W_(S)-.2,.16,(-L/2-.04,0,.66),m['DK'],.02,seg=1)
    for sd in(1,-1):
        box('step',.4,.18,.05,(xf-.8,sd*1.2,.66),m['CH'],.01,seg=1);box('step',.4,.18,.05,(xf-.8,sd*1.2,1.02),m['CH'],.01,seg=1)
def tw_x(S,m):
    mm_(m);L=S['L'];xf=L/2;cab0=xf-2.9;wr=S['wr']
    chassis(S,m,-L/2+.1,cab0+.2,1.0)
    box('deck',cab0+L/2-.1,2.3,.12,((cab0-L/2)/2,0,1.25),M('deckm',(.3,.3,.3),.7,.4),.02,seg=1)
    for k in range(8):box('plate',.03,2.28,.01,(cab0-.4-k*.5,0,1.315),m['TR'],.003,seg=1)
    box('boombase',.6,.6,.7,(-L/2+.8,0,1.65),m['PA'],.03,seg=1);box('boom',2.2,.2,.22,(-L/2+.3,0,2.4),M('boomc',(.9,.45,.02),0,.4),.02,(0,math.radians(22),0),seg=1)
    cyl('hook',.02,.9,(-L/2-.7,0,2.3),(0,0,0),m['DK'],8)
    box('lift',.3,1.6,.12,(-L/2-.2,0,.85),m['DK'],.02,seg=1)
    for sd in(1,-1):rod('lift',(-L/2-.1,sd*.7,.85),(-L/2-.9,sd*.62,.55),.035,m['DK'],8)
    box('lightbar',.25,1.5,.12,(cab0+.35,0,2.69),M('amberbar',(1,.5,.05),0,.3,emit=(1,.45,.05),es=.8),.03,seg=1)
    truck_front(S,m,1.38,1.38,.95,m['CH'],m['CH'],wx=3.05)
    big_mirrors(S,m,cab0+.95,2.05,m['CH'],1.7)
    handles_all(S,m,[cab0+.95],1.5,m['CH'])
    wipers(S,m,2,cab0+1.28,.55)
    for sd in(1,-1):
        box('toolbox',1.2,.4,.45,(cab0-.9,sd*.98,1.05),m['CH'],.03,seg=1);box('wheelchock',.3,.25,.15,(-L/2+1.6,sd*.9,1.38),M('yel',(.9,.7,.05),0,.5),.02,seg=1)
        box('step',.4,.18,.05,(cab0+.9,sd*1.2,.66),m['CH'],.01,seg=1)
def bs_x(S,m):
    mm_(m);L=S['L'];xf=L/2
    lamp_rect(S,m,.85,.95,.32,.16,1,.03,'lamp',m['LH'],.012)
    lamp_rect(S,m,.95,1.1,.20,.40,-1,.03,'tl',m['LT'],.012)
    bumper_swept(S,'bumper',.70,PLAS_T,m['DK'],'f',stop=3.8)
    bumper_swept(S,'bumpr',.72,PLAS_T,m['DK'],'r',stop=-3.8)
    box('sign',.04,1.6,.22,(xf+.005,0,2.85),M('signm',(.05,.05,.05),0,.5,emit=(1,.6,.1),es=.6),.01,seg=1)
    big_mirrors(S,m,xf-.15,2.3,m['DK'],1.8)
    BK=M('blk',(.02,.02,.02),0,.4)
    for sd in(1,-1):side_strip(S,'stripe',-3.9,3.9,1.25,.12,sd,BK,.004,.2)
    box('doorframe',.9,.015,1.9,(xf-.95,-1.215,1.4),m['DK'],.005,seg=1);box('doorglass',.8,.01,.9,(xf-.95,-1.222,1.85),m['GL'],.005,seg=1)
    wipers(S,m,2,xf-.1,.9)
    box('ac',1.6,1.3,.25,(-.8,0,3.26),M('acm',(.75,.75,.74),0,.5),.06,seg=2)
    for x in(-2.8,1.6):box('hatch',.7,.7,.06,(x,0,3.2),m['TR'],.02,seg=1)
    for k in range(4):beacon(S,m,xf-.3,-.9+k*.6,3.1)
    grille_box(S,m,.55,1.2,.26,n=8,frame=m['DK'],bars=m['DK'])
    plate_rear(S,m,.7,.5,.12)

def mv_x(S,m):
    """Mustang GT (S650) : nez de requin, grande calandre trapézoïdale, optiques effilées à trois barres, ouïes de capot,
    feux arrière à trois barres verticales sur fond noir, lame et diffuseur, quatre sorties"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.36,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.40,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.52,.98,.30,1,0,.02,.05,pw=5,taper=-.18,pair=False,bez=m['TR'],bw=.012)
    lampset(S,m,.66,.735,.36,.095,1,26,.012,.03,kw=.80,kh=.78,pw=7,taper=.15,slant=-.08,sub=(.15,.36,.85,.64))
    for i in range(3):cpatch(S,'drl',m['LH'],.57+i*.055,.70,.012,.05,1,26,.024,.01,pw=8)
    cpatch(S,'grille',GB,.70,.30,.20,.12,1,40,.022,.04,pw=5)
    cpatch(S,'lip',GB,0,.17,1.5,.035,1,0,.035,.02,pw=8,pair=False)
    tpatch(S,'louvre',GB,X_(1.05),X_(.75),.30,.44)
    cpatch(S,'bezel',GB,.62,.88,.36,.17,-1,20,.008,.02,pw=6)
    for i in range(3):cpatch(S,'tl',m['LT'],.50+i*.08,.88,.035,.15,-1,20,.014,.02,pw=6)
    cpatch(S,'diff',GB,0,.88,.70,.12,-1,0,.008,.02,pw=8,pair=False)
    cpatch(S,'diff',GB,0,.28,1.10,.10,-1,0,.02,.03,pw=6,pair=False)
    ducktail(S,m,X_(4.66),X_(4.79),1.4,m['PA'],lift=.03)
    for sd in(1,-1):exhaust(-L/2+.01,sd*.50,.30,.042,.07,m['CH'],m['DK'])
    plate_rear(S,m,.56)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.1,m['PA'])
    handles_all(S,m,[X_(2.95)],.92,m['PA'])
    skirts(S,m,0.21,0.1,GB)
    wipers(S,m)
    flap_fuel(S,X_(4.0),.92,-1,m['PA'])
def ml_x(S,m):
    """Classe G 63 : calandre à barreaux verticaux chromés, phares ronds à anneau, clignotants sur les ailes, bouclier à trois
    grandes entrées, élargisseurs, charnières et poignées apparentes, jonc de protection, sorties latérales, roue sur la porte"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.68,SUVB,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.66,SUVB,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.66,.62,.14,1,0,.03,.05,pw=6,pair=False)
    cpatch(S,'grille',GB,.68,.64,.24,.16,1,0,.03,.05,pw=5)
    cpatch(S,'grille',GB,0,1.04,.84,.30,1,0,.02,.05,pw=6,pair=False,bez=m['CH'],bw=.02)
    for i in range(13):cpatch(S,'bar',m['CH'],-.38+i*(.76/12),1.04,.012,.27,1,0,.03,.01,pw=8,pair=False)
    lamp_round(S,m,.72,1.06,.10,bez=m['CH'])
    for sd in(1,-1):
        z=rtop(S,X_(.10),sd*.80) or 1.22
        box('amber',.10,.09,.05,(X_(.10),sd*.80,z+.02),m['LO'],.012,seg=1)
    flares_all(S,m,m['PA'],sc=1.6)
    for sd in(1,-1):
        for k in(-.07,.07):
            cyl('exh',.04,.12,(xr+wr+.20+k,sd*(S['W']/2-.01),.62),(math.pi/2,0,0),m['CH'],12)
        for xh in(X_(1.42),X_(2.52)):
            for z in(.86,1.20):box('hinge',.06,.025,.08,(xh,sd*.925,z),m['CH'],.008,seg=1)
        side_strip(S,'trim',X_(4.30),X_(.90),.90,.05,sd,m['DK'])
        box('step',1.9,.15,.04,(X_(2.45),sd*.90,.54),m['DK'],.01,seg=1)
    xs=surf(S,0,1.25,-1)
    if xs:spare(xs-.17,1.25,S['wr'],S['ww'],m)
    lamp_rect(S,m,.84,.92,.12,.20,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.78)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.14,m['PA'],1.15)
    handles_all(S,m,[X_(2.38),X_(3.32)],1.26,m['CH'])
    roof_rack(S,m,X_(4.42),X_(1.98),0.72,m['DK'],basket=True)
    wipers(S,m,2,None,.42)
def ct_x(S,m):
    """camion-citerne à cabine avancée : citerne elliptique cerclée, passerelle, trous d'homme, échelle, vannes"""
    mm_(m);L=S['L'];xf=L/2;cab0=xf-1.95;wr=S['wr']
    chassis(S,m,-L/2+.2,cab0+.2,.98)
    x0=-L/2+.15;x1=cab0-.18;zc=2.02;ry=1.15;rz=.86;N=28;rings=[]
    for i in range(13):
        t=i/12;x=x0+t*(x1-x0);k=1.0 if .04<t<.96 else .93
        rings.append([(x,ry*k*math.cos(2*math.pi*j/N),zc+rz*k*math.sin(2*math.pi*j/N)) for j in range(N)])
    TK=M('box',(.86,.87,.88),.55,.28,coat=.6)
    loft_rings('cargo',rings,TK)
    for k in range(5):
        x=x0+.35+k*(x1-x0-.7)/4
        loft_rings('band',[[(xx,(ry+.022)*math.cos(2*math.pi*j/N),zc+(rz+.022)*math.sin(2*math.pi*j/N)) for j in range(N)] for xx in(x-.03,x+.03)],m['DK'])
    box('walk',x1-x0-.3,.5,.04,((x0+x1)/2,0,zc+rz+.04),m['DK'],.01,seg=1)
    for sd in(1,-1):
        for k in range(7):rod('rail',(x0+.25+k*(x1-x0-.5)/6,sd*.32,zc+rz+.04),(x0+.25+k*(x1-x0-.5)/6,sd*.32,zc+rz+.42),.016,m['CH'],6)
        rod('rail',(x0+.25,sd*.32,zc+rz+.42),(x1-.25,sd*.32,zc+rz+.42),.018,m['CH'],6)
    for k in range(3):cyl('hatch',.22,.08,(x0+.9+k*(x1-x0-1.8)/2,0,zc+rz+.07),(0,0,0),m['CH'],20)
    for k in range(6):rod('ladder',(x0-.06,-.25,1.2+k*.3),(x0-.06,.25,1.2+k*.3),.014,m['CH'],6)
    for sd in(1,-1):rod('ladder',(x0-.06,sd*.25,1.1),(x0-.06,sd*.25,zc+rz+.4),.02,m['CH'],6)
    for sd in(1,-1):
        box('cabinet',1.0,.35,.45,(cab0-1.0,sd*1.0,1.05),m['CH'],.02,seg=1)
        cyl('valve',.07,.3,(x0+.3,sd*.6,1.08),(0,math.pi/2,0),m['DK'],12)
    box('hose',.4,1.2,.25,(x0+.5,0,1.08),m['DK'],.02,seg=1)
    truck_front(S,m,1.05,1.25,.85,m['DK'],wx=3.15)
    big_mirrors(S,m,xf-.3,2.2,m['TR'])
    handles_all(S,m,[xf-.95],1.55,m['TR'])
    wipers(S,m,2,xf-.12,.8)
    for k in range(3):beacon(S,m,xf-.4,-.5+k*.5,2.95)
    mudflaps(S,m)
    for sd in(1,-1):
        box('step',.4,.18,.05,(xf-.75,sd*1.17,.62),m['CH'],.01,seg=1);box('step',.4,.18,.05,(xf-.75,sd*1.17,.98),m['CH'],.01,seg=1)
    box('bumpr',.12,W_(S)-.2,.16,(-L/2-.08,0,.62),m['DK'],.02,seg=1)
    plate(S,'plate',-L/2-.01,0,.85,-1,.36,.14,mm_(m)['PL'],m['TR'])
    box('sign',.03,.5,.32,(-L/2-.03,.6,1.45),M('warn',(.9,.45,.02),0,.4),.01,seg=1)

def sp_x(S,m):
    """A110 : phares ronds à croix lumineuse, deux feux auxiliaires ronds dans le bouclier, grande bouche centrale, flancs creusés
    avec écope devant la roue arrière, feux arrière en X, grille moteur, diffuseur et sortie centrale"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.30,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.34,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.27,.78,.13,1,0,.024,.05,pw=4,taper=-.15,pair=False)
    cpatch(S,'bar',m['TR'],0,.27,.74,.010,1,0,.032,.01,pw=8,pair=False)
    cpatch(S,'grille',GB,.68,.27,.10,.15,1,38,.022,.04,pw=4,taper=.3)
    yl=.60;xl=X_(.36)
    cpatch(S,'bezel',M('lgl',(.30,.31,.33),1,.25),yl,0,.30,.20,1,14,.010,.03,pw=2.6,pitch=52,xtop=xl,slant=-.15)
    cpatch(S,'lamp',m['LH'],yl+.02,0,.165,.165,1,14,.016,.03,pw=2.,pitch=52,xtop=xl,sub=(.02,.02,.98,.98))
    cpatch(S,'lamp',m['LH'],.33,0,.12,.12,1,6,.014,.03,pw=2.,pitch=40,xtop=X_(.13),sub=(.02,.02,.98,.98),bez=GB,bw=.014)
    cpatch(S,'lip',GB,0,.17,1.3,.03,1,0,.03,.02,pw=8,pair=False)
    cpatch(S,'bezel',GB,.60,.80,.32,.13,-1,25,.010,.02,pw=5)
    for a in(1.5,-1.5):cpatch(S,'tl',m['LT'],.60,.80,.016,.11,-1,25,.016,.01,pw=8,lean=a)
    cpatch(S,'diff',GB,0,.25,1.0,.11,-1,0,.02,.03,pw=5,pair=False)
    plate_rear(S,m,.52)
    tpatch(S,'louvre',GB,X_(3.95),X_(3.62),.02,.40)
    cpatch(S,'grille',GB,0,.52,.22,.13,1,0,.02,.04,pw=4,taper=.3,xat=X_(3.02))
    ducktail(S,m,X_(4.02),X_(4.14),1.3,m['PA'],lift=.03)
    x=cowl(S)-.10;mirrors_all(S,m,x,blt(S,x)+.09,m['PA'])
    handles_all(S,m,[X_(2.45)],.80,m['PA'])
    skirts(S,m,0.2,0.09,GB)
    wipers(S,m,1)
def mk_x(S,m):
    """Bronco : calandre noire pleine largeur avec phares ronds aux extrémités et feux de jour en C, pare-chocs acier, repères d'ailes,
    gros élargisseurs, feux arrière verticaux étroits, roue de secours sur le hayon, rock rails"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.68,PLAS_T,m['TR'],'f',stop=xf+wr+.04)
    bumper_swept(S,'bumpr',.66,PLAS,m['TR'],'r',stop=xr-wr-.04)
    cpatch(S,'grille',GB,0,1.11,1.60,.24,1,0,.02,.05,pw=8,pair=False,bez=m['TR'],bw=.02)
    lamp_round(S,m,.64,1.11,.09,bez=m['TR'])
    cpatch(S,'drl',m['LH'],.77,1.11,.012,.17,1,0,.03,.01,pw=8)
    for dz in(-.095,.095):cpatch(S,'drl',m['LH'],.69,1.11+dz,.15,.012,1,0,.03,.01,pw=8)
    for sd in(1,-1):
        z=rtop(S,X_(.18),sd*.78) or 1.27
        box('sight',.10,.05,.05,(X_(.18),sd*.78,z+.02),m['TR'],.01,seg=1)
        box('step',1.9,.12,.09,(X_(2.45),sd*.89,.52),m['TR'],.012,seg=1)
    flares_all(S,m,m['TR'],sc=1.7)
    xs=surf(S,0,1.15,-1)
    if xs:spare(xs-.16,1.15,S['wr'],S['ww'],m)
    lamp_rect(S,m,.86,1.12,.08,.36,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.80)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.1)
    handles_all(S,m,[X_(2.30),X_(3.25)],1.22,m['TR'])
    roof_rack(S,m,X_(4.38),X_(1.98),0.7,m['DK'],basket=False)
    wipers(S,m,2,None,.42)
def mx_x(S,m):
    """toupie : tambour incliné à spirales, goulotte, réservoir d'eau, échelle de remplissage"""
    mm_(m);L=S['L'];xf=L/2;cab0=xf-2.05;wr=S['wr']
    chassis(S,m,-L/2+.2,cab0+.2,1.0)
    xa=-L/2+.35;xb=cab0-.35;N=30;rings=[]
    za,zb=2.35,2.05
    for i in range(15):
        t=i/14;x=xa+t*(xb-xa);zc=za+(zb-za)*t
        r=.35+.95*math.sin(math.pi*min(1,.25+t*.95))**.7 if t<.98 else .55
        r=min(r,1.18)
        rings.append([(x,r*math.cos(2*math.pi*j/N),zc+r*math.sin(2*math.pi*j/N)) for j in range(N)])
    DR=M('box',(.9,.9,.88),.4,.35,coat=.5)
    loft_rings('cargo',rings,DR)
    for k in range(3):
        x=xa+.6+k*.9;t=(x-xa)/(xb-xa);zc=za+(zb-za)*t;r=1.2
        rod('fin',(x,-r*.7,zc-r*.7),(x+.35,r*.7,zc+r*.7),.03,m['DK'],6)
    for sd in(1,-1):box('support',.15,.15,1.2,(xb+.05,sd*.55,1.55),m['DK'],.02,seg=1)
    box('support',.2,1.6,.15,(xa+.3,0,1.2),m['DK'],.02,seg=1)
    rod('chute',(xa-.15,0,2.0),(xa-.75,.3,1.45),.14,m['DK'],12)
    cyl('hopper',.32,.4,(xa-.2,0,2.55),(0,math.radians(30),0),m['DK'],16)
    cyl('water',.32,1.1,(cab0-.25,0,2.95),(0,math.pi/2,0),M('wtank',(.85,.85,.85),.2,.3),20)
    for k in range(7):rod('ladder',(xa-.1,-.25,1.1+k*.25),(xa-.1,.25,1.1+k*.25),.015,m['CH'],6)
    for sd in(1,-1):rod('ladder',(xa-.1,sd*.25,1.0),(xa-.1,sd*.25,2.8),.02,m['CH'],6)
    truck_front(S,m,1.1,1.3,.9,m['DK'],wx=3.25)
    big_mirrors(S,m,xf-.3,2.25,m['TR'])
    handles_all(S,m,[xf-.95],1.6,m['TR'])
    wipers(S,m,2,xf-.12,.8);mudflaps(S,m)
    for k in range(2):beacon(S,m,xf-.45,-.35+k*.7,3.0)
    box('bumpr',.12,W_(S)-.2,.16,(-L/2-.04,0,.66),m['DK'],.02,seg=1)
    for sd in(1,-1):
        box('step',.4,.18,.05,(xf-.8,sd*1.2,.66),m['CH'],.01,seg=1);box('step',.4,.18,.05,(xf-.8,sd*1.2,1.02),m['CH'],.01,seg=1)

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
def cpatch(S,name,mat,y,z,w,h,fwd=1,yaw=0.,proud=.008,depth=.025,pw=5.,taper=0.,slant=0.,lean=0.,sub=None,nr=48,rings=(1.,.94,.8,.6,.38,.18),obj=None,pair=True,bez=None,bw=.012,xat=None,pitch=0.,xtop=None,poly=None):
    """panneau conforme (optique, calandre, prise d'air) : contour en superellipse (exposant pw ; taper = rétrécissement du haut,
    slant = pente du bas/haut selon u, lean = inclinaison des côtés) centré sur la caisse au point vu de face (y,z), projeté sur la
    surface le long de la direction d (lacet yaw en degrés vers l'extérieur, fwd = avant/arrière) puis décollé de proud selon la normale ;
    jupe de profondeur depth vers l'intérieur ; bez = matériau d'un boîtier débordant de bw autour ; UV 0..1 (sub = partie de texture)"""
    if min(w,h)<.035:nr=12;rings=(1.,.5)                                        # jonc, barreau : contour simple
    elif not XQX:nr=max(12,nr//2);rings=rings if len(rings)<=4 else (1.,.92,.6,.25)   # jeu standard : moins de sommets
    ob=obj or S['body'];out=[]
    for sd in((1,-1) if pair else (1,)):
        yy=sd*y;a=math.radians(yaw)*sd
        pc=math.radians(pitch);d=Vector((fwd*math.cos(a)*math.cos(pc),math.sin(a)*math.cos(pc),math.sin(pc))).normalized();e1=Vector((0,0,1)).cross(d).normalized()
        if fwd*sd<0 and pair:e1=-e1
        e2=Vector((0,0,1)) if pitch==0 else (d.cross(e1).normalized() if d.cross(e1).z>0 else -d.cross(e1).normalized())
        hit=ob.ray_cast(Vector((xtop,yy,6.)),Vector((0,0,-1))) if xtop is not None else ob.ray_cast(Vector((fwd*9,yy,z)),Vector((-fwd,0,0))) if xat is None else ob.ray_cast(Vector((xat,sd*9,z)),Vector((0,-sd,0)))
        if not hit[0]:continue
        Pc=hit[1]
        def outline(sc,ww,hh):
            pts=[]
            if poly:
                Q=np.array(poly,float)
                if np.sum(Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1])<0:Q=Q[::-1]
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
            if nor.dot(d)<0:nor=-nor
            return loc,nor
        def build(nm,mt,ww,hh,pr,dp,uvsub):
            V=[];UVs=[];rings_i=[];ok=True
            for sc in rings:
                ri=[]
                for (u,v) in outline(sc,ww,hh):
                    r=proj(u,v)
                    if r is None:ok=False;break
                    loc,nor=r;V.append(loc+nor*pr);uu=u/ww+.5;vv=v/hh+.5
                    if uvsub:uu=uvsub[0]+uu*(uvsub[2]-uvsub[0]);vv=uvsub[1]+vv*(uvsub[3]-uvsub[1])
                    UVs.append((uu,vv));ri.append(len(V)-1)
                if not ok:break
                rings_i.append(ri)
            if not ok:return None
            r=proj(0,0);V.append(r[0]+r[1]*pr);UVs.append(((uvsub[0]+uvsub[2])/2,(uvsub[1]+uvsub[3])/2) if uvsub else (.5,.5));ci=len(V)-1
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
        o=build(name,mat,w,h,proud,depth,sub)
        if o:out.append(o)
    return out
def rpoly(pts,r,n=4):
    """polygone aux coins arrondis (rayon r)"""
    P=[np.array(p,float) for p in pts];m_=len(P);out=[]
    for i in range(m_):
        a,b,c=P[i-1],P[i],P[(i+1)%m_];d1=a-b;d2=c-b;l1=np.linalg.norm(d1);l2=np.linalg.norm(d2);d1=d1/l1;d2=d2/l2
        ang=math.acos(float(np.clip(np.dot(d1,d2),-1,1)))
        if r<=0 or ang>math.pi-.05:out.append((float(b[0]),float(b[1])));continue
        tt=min(r/math.tan(ang/2),.45*l1,.45*l2);p1=b+d1*tt;p2=b+d2*tt
        for k in range(n+1):
            s_=k/n;q=(1-s_)**2*p1+2*s_*(1-s_)*b+s_*s_*p2;out.append((float(q[0]),float(q[1])))
    return out
def side_glass(S,name,mat,pts,r=.03,proud=.004,bez=None,bw=.014,depth=.012):
    """vitre (ou panneau) de flanc au contour exact : pts [(d depuis le nez, z)], coins arrondis, joint bez autour"""
    L=S['L'];Q=rpoly(pts,r);ds=[q[0] for q in Q];zs=[q[1] for q in Q];dc=(min(ds)+max(ds))/2;zc=(min(zs)+max(zs))/2;w=max(ds)-min(ds);h=max(zs)-min(zs)
    return cpatch(S,name,mat,0,zc,w,h,1,90,proud,depth,poly=[((d-dc)/w,(z-zc)/h) for d,z in Q],xat=L/2-dc,bez=bez,bw=bw,nr=72)
def _strip(name,rows,mat,want):
    """ruban à partir de rangées de 2 sommets ; faces orientées vers want"""
    V=[v for r_ in rows for v in r_]
    if len(rows)<2:return None
    F=[(i*2,i*2+2,i*2+3,i*2+1) for i in range(len(rows)-1)];o=mesh_from(name,V,F,[mat],None,True);me=o.data;me.update()
    if sum(1 for pg in me.polygons if pg.normal.dot(Vector(want))>0)<len(me.polygons)/2:
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
    return o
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
def seam_side(S,pts,w=.007,mat=None,closed=False,off=.003,step=.035,name='seam',sides=(1,-1)):
    """ligne d'ouvrant sur les flancs : ruban fin le long de pts [(d,z)]"""
    L=S['L'];mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q,T=_dense(pts,step,closed)
    for sd in sides:
        rows=[]
        for q,n_ in zip(Q,T):
            row=[]
            for sg in(-1,1):
                d,z=q+n_*sg*w/2;y=rside(S,L/2-d,z,sd)
                if y is None:row=None;break
                row.append((L/2-d,sd*(y+off),z))
            if row:rows.append(row)
        _strip(name,rows,mat,(0,sd,0))
def seam_top(S,pts,w=.007,mat=None,off=.003,step=.035,name='seam'):
    """ligne d'ouvrant sur le dessus (capot) : pts [(d,y)], des deux côtés"""
    L=S['L'];mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q,T=_dense(pts,step)
    for sd in(1,-1):
        rows=[]
        for q,n_ in zip(Q,T):
            row=[]
            for sg in(-1,1):
                d,y=q+n_*sg*w/2;z=rtop(S,L/2-d,sd*y)
                if z is None:row=None;break
                row.append((L/2-d,sd*y,z+off))
            if row:rows.append(row)
        _strip(name,rows,mat,(0,0,1))
def seam_face(S,pts,fwd=1,w=.007,mat=None,off=.003,step=.035,name='seam'):
    """ligne d'ouvrant sur la face avant ou arrière : pts [(y,z)]"""
    mat=mat or M('grillebg',(.008,.008,.008),0,.6);Q,T=_dense(pts,step);rows=[]
    for q,n_ in zip(Q,T):
        row=[]
        for sg in(-1,1):
            y,z=q+n_*sg*w/2;x=surf(S,y,z,fwd)
            if x is None:row=None;break
            row.append((x+fwd*off,y,z))
        if row:rows.append(row)
    _strip(name,rows,mat,(fwd,0,0))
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
# ---------------------------------------------------------------- peau continue (Panthère) : surface calculée passant par des points relevés en 3D sur photos
def _fsm(tab,sig=.03,lo=-.2,hi=5.2,n=2701):
    """table [(d,v)] -> fonction lissée : cubique monotone puis filtre gaussien (courbure continue, donc aucun pli ni bosse dans les reflets)"""
    f=pchip(tab);a,b=tab[0][0],tab[-1][0];x=np.linspace(lo,hi,n);y=np.array([float(f(min(max(v,a),b))) for v in x])
    # prolongement linéaire aux bouts : le filtre ne rabat pas les valeurs extrêmes
    h=1e-3;g0=(float(f(a+h))-float(f(a)))/h;g1=(float(f(b))-float(f(b-h)))/h;y=np.where(x<a,y+g0*(x-a),np.where(x>b,y+g1*(x-b),y))
    if sig>0:
        st=x[1]-x[0];k=np.arange(-int(4*sig/st),int(4*sig/st)+1)*st;w=np.exp(-.5*(k/sig)**2);w/=w.sum();m_=len(k)//2;yp=np.concatenate([y[0]+(np.arange(-m_,0))*(y[1]-y[0]),y,y[-1]+(np.arange(1,m_+1))*(y[-1]-y[-2])]);y=np.convolve(yp,w,'valid')
    return lambda v:np.interp(v,x,y)
class Skin:
    """caisse = peau (section à points de contrôle suivis le long de d, spline cubique dans la section) + galbe en plan du nez et de la poupe
    (warp : recul A(y) et profil B(z) qui s'éteignent avant les passages de roue) + faces avant et arrière en grille régulière"""
    def __init__(s,S):
        T=S['skin'];s.S=S;s.L=S['L'];s.K=len(T['ctl']);sg=T.get('sig',{})
        s.cy=[_fsm(c[0],sg.get(i,.035)) for i,c in enumerate(T['ctl'])];s.cz=[_fsm(c[1],sg.get(i,.035)) for i,c in enumerate(T['ctl'])]
        s.Af=_fsm(T['Af'],.03,-.3,1.4);s.Ar=_fsm(T['Ar'],.03,-.3,1.4);s.Bf=_fsm(T['Bf'],T.get('sbf',.012),0,2);s.Br=_fsm(T['Br'],T.get('sbr',.012),0,2)
        s.d0,s.d1=T['ends'];s.D0,s.D1=T['fade'];s.p=T.get('p',1.3);s.m=T['m'];s.ds=T['ds'];s.zb=_fsm(T['bot'],.03)
        s.arch=[(s.L/2-x,R,zt) for x,R,zt in S['arches']]
    def wf(s,d):return np.clip(1-d/s.D0,0,1)**s.p
    def wr(s,d):return np.clip((d-s.D1)/(s.d1-s.D1),0,1)**s.p
    def warp(s,d,y,z):
        a=np.abs(y);return d+(s.Af(a)+s.Bf(z))*s.wf(d)+(s.Br(z)-s.Ar(a))*s.wr(d)
    def spl(s,d):
        from scipy.interpolate import CubicSpline
        P=np.array([(float(s.cy[k](d)),float(s.cz[k](d))) for k in range(s.K)]);P[-1,0]=0.
        Q=np.concatenate([P,P[-2::-1]*[-1,1]]);t=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1)**.6)])
        return CubicSpline(t,Q,bc_type='natural'),t[:s.K]
    def sidey(s,d,z):
        """demi-largeur de la peau au point réel (d,z), calculée (sans lancer de rayon : valable aussi dans les passages de roue)"""
        dp=d;y=.95
        for _ in range(5 if (d<s.D0+.1 or d>s.D1-.1) else 1):
            c,t=s.spl(dp);tt=np.linspace(t[0],t[-2],240);Q=c(tt);i=int(np.argmax(Q[:,1]>=z)) if Q[-1,1]>=z else 239
            y=Q[0,0] if i==0 else float(np.interp(z,Q[i-1:i+1,1],Q[i-1:i+1,0]));dp=dp+(d-float(s.warp(dp,y,z)))*.8
        return y
    def crw(s,d):
        C=s.S['skin'].get('crest')
        if not C or not C[0][0]<d<C[-1][0]:return 0.,0.
        f=lambda u:(lambda v:v*v*(3-2*v))(min(1.,max(0.,u)));return f((d-C[0][0])/.22)*f((C[-1][0]-d)/.18),float(np.interp(d,[c[0] for c in C],[c[1] for c in C]))
    def rel(s,d,y,z):
        """relief ajouté à la section : arête du capot, doucement montante depuis l'axe, plus raide côté aile"""
        w,yc=s.crw(d)
        if w<=0:return z
        u=np.abs(y)-yc;return z+np.where(z>.9,w*s.S['skin']['crh']*np.where(u<0,np.clip(1+u/.22,0,1),np.clip(1-u/.10,0,1)),0)
    def za(s,d):
        zb=float(s.zb(d));h=0.
        for da,R,zt in s.arch:
            u=(d-da)/R
            if abs(u)<1:h=max(h,(zt-zb)*(1-abs(u)**2.15)**(1/2.15))
        return zb,zb+h
    def ring(s,d,mul):
        c,t=s.spl(d);zb,za=s.za(d);T=[]
        for k,m in enumerate(s.m):T+=list(t[k]+(t[k+1]-t[k])*np.arange(m*mul)/(m*mul))
        T=np.array(T+[t[-1]]);w,yc=s.crw(d)
        if w>0:                                                              # une ligne du maillage suit la nervure du capot
            k0=sum(s.m[:5])*mul;k1=sum(s.m[:7])*mul;k2=len(T)-1;tt=np.linspace(t[5],t[-1],300);tc=float(np.interp(-yc,-c(tt)[:,0],tt));dt=w*(tc-T[k1])
            for k in range(k0,k2):T[k]+=dt*((k-k0)/(k1-k0) if k<=k1 else (k2-k)/(k2-k1))
        # bas de la peau : hauteur du passage de roue (ou du bas de caisse), points du flanc redistribués
        tt=np.linspace(t[0],t[4],400);zz=c(tt)[:,1];i=int(np.argmax(zz>=za-1e-9));ta=tt[i] if i==0 else np.interp(za,zz[i-1:i+1],tt[i-1:i+1]);kt=3 if ta<t[3]-.02 else 4
        lowr=T<t[kt];T[lowr]=ta+(T[lowr]-t[0])/(t[kt]-t[0])*(t[kt]-ta);P=c(T);P[-1,0]=0.;P[:,1]=s.rel(d,P[:,0],P[:,1]);return P,zb,za
    def stations(s,mul):
        D=sorted(set(round(v,5) for v in s.ds));F=[]
        for da,R,zt in s.arch:F+=[da+R*math.sin(math.radians(a)) for a in(-89,-82,-73,-62,-49,-35,-18,0,18,35,49,62,73,82,89)]+[da-R-.004,da+R+.004]
        D=[v for v in D if all(abs(v-da)>R+.03 for da,R,zt in s.arch)]+F;D=sorted(D);O=[]
        for a,b in zip(D[:-1],D[1:]):
            n=mul if b-a>.012 else 1;O+=list(a+(b-a)*np.arange(n)/n)
        return O+[D[-1]]
    def mesh(s,name,mats,mul=1):
        D=s.stations(mul);R=[];inner=s.S['inner'];lip=.03;V=[];F=[];FM=[]
        for d in D:
            P,zb,za=s.ring(d,mul);y0=P[0,0];inn=min(inner,y0-lip-.02);H=np.concatenate([[(0.,zb),(inn,zb),(inn,za),(y0-lip,za)],P]);R.append(H)
        n=len(R[0]);rn=2*n-2;L=s.L
        for d,H in zip(D,R):
            full=np.concatenate([H,H[-2:0:-1]*[-1,1]]);x=L/2-s.warp(np.full(len(full),d),full[:,0],full[:,1]);V.append(np.column_stack([x,full]))
        for i in range(len(D)-1):
            for j in range(rn):
                k=j if j<n-1 else rn-1-j;F.append((i*rn+j,i*rn+(j+1)%rn,(i+1)*rn+(j+1)%rn,(i+1)*rn+j));FM.append(2 if k<4 else 0)
        nv=len(D)*rn;V=[np.concatenate(V)]
        # faces avant et arrière : grille entre les deux flancs (rangées) et le dessus (colonnes)
        ns=sum(s.m[:s.S['skin']['kc']])*mul                       # rang du coin flanc/dessus dans la section
        for ri,d in((0,D[0]),(len(D)-1,D[-1])):
            P=R[ri][4:];sd=P[:ns+1];tp=P[ns:];nt=len(tp);col=np.concatenate([tp,tp[-2::-1]*[-1,1]]);nc=len(col);G=np.zeros((ns+1,nc),int)
            for r in range(ns+1):
                v=r/ns
                for c_ in range(nc):
                    if r==ns:G[r,c_]=ri*rn+4+ns+c_;continue
                    if c_==0:G[r,c_]=ri*rn+4+r;continue
                    if c_==nc-1:G[r,c_]=ri*rn+(rn-(4+r))%rn;continue
                    yb=col[c_,0]/col[0,0]*sd[0,0];zb_=sd[0,1];u=(1-col[c_,0]/col[0,0])/2
                    e0=sd[r];e1=sd[r]*[-1,1];b=np.array([yb,zb_]);tq=col[c_]
                    q=(1-u)*e0+u*e1+(1-v)*b+v*tq-((1-u)*(1-v)*sd[0]+u*(1-v)*sd[0]*[-1,1]+(1-u)*v*sd[-1]+u*v*sd[-1]*[-1,1])
                    V.append(np.array([[L/2-s.warp(d,q[0],q[1]),q[0],q[1]]]));G[r,c_]=nv;nv+=1
            for r in range(ns):
                for c_ in range(nc-1):F.append((G[r,c_],G[r,c_+1],G[r+1,c_+1],G[r+1,c_]));FM.append(0)
        V=np.concatenate(V);o=mesh_from(name,V,F,mats,FM);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=2e-4);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free()
        for p in o.data.polygons:p.use_smooth=True
        o.data.update();return o
def skin_body(S,mats):
    """caisse du jeu (finesse selon la qualité) et caisse maîtresse très fine, invisible, sur laquelle les détails sont projetés"""
    K=Skin(S);S['K']=K;ms=K.mesh('PlaneMaster',mats,4);ms.hide_render=True;S['body']=ms
    return K.mesh('body',mats,2 if XQX else 1)
# ---------------------------------------------------------------- pièces posées sur la peau : panneaux projetés, découpes de la caisse, encadrements, feux enveloppants
def pdir(yaw,pitch,fwd,sd):
    a=math.radians(yaw);b=math.radians(pitch);d=Vector((fwd*math.cos(a)*math.cos(b),sd*math.sin(a)*math.cos(b),math.sin(b))).normalized()
    e1=Vector((0,0,1)).cross(d).normalized();return d,e1,d.cross(e1).normalized()
def smo(P,step=.02,closed=False,sharp=()):
    """courbe lisse (Catmull-Rom centripète) passant par les points ; sharp = rangs des points qui restent des angles vifs"""
    P=[np.array(p,float) for p in P];n=len(P);out=[]
    g=lambda i:P[i%n] if closed else P[min(max(i,0),n-1)]
    for i in range(n if closed else n-1):
        b,c=g(i),g(i+1);a=2*b-c if (i%n in sharp or (not closed and i==0)) else g(i-1);d=2*c-b if ((i+1)%n in sharp or (not closed and i==n-2)) else g(i+2)
        t1=max(1e-6,np.linalg.norm(b-a))**.5;t2=t1+max(1e-6,np.linalg.norm(c-b))**.5;t3=t2+max(1e-6,np.linalg.norm(d-c))**.5;m=max(1,int(np.linalg.norm(c-b)/step+.5))
        for k in range(m):
            t=t1+(t2-t1)*k/m;A1=a+(b-a)*t/t1;A2=b+(c-b)*(t-t1)/(t2-t1);A3=c+(d-c)*(t-t2)/(t3-t2);B1=A1+(A2-A1)*t/t2;B2=A2+(A3-A2)*(t-t1)/(t3-t1);out.append(tuple(B1+(B2-B1)*(t-t1)/(t2-t1)))
    if not closed:out.append(tuple(P[-1]))
    return out
def p3(S,pts,sd=1,fwd=1):
    """points de contour -> 3D sur la peau : (y,z) vus de face/arrière (fwd), ou (d,y,z) déjà en 3D"""
    out=[];L=S['L']
    for p in pts:
        if len(p)==3:out.append(Vector((L/2-p[0],sd*p[1],p[2])));continue
        x=surf(S,sd*p[0],p[1],fwd);out.append(Vector((x if x is not None else fwd*L/2,sd*p[0],p[1])))
    return out
def pray(S,Q,d):
    ok,loc,n,i=S['body'].ray_cast(Q+d*2.5,-d,distance=5.)
    if not ok:return None
    n=Vector(n);return loc,(n if n.dot(d)>0 else -n)
def skpanel(S,name,mat,pts,yaw=0,pitch=0,fwd=1,proud=.004,depth=.012,step=.05,pair=True,sub=None,sink=0.,at=None,join=None):
    """panneau au contour exact, projeté sur la peau le long de la direction (yaw,pitch), triangulé finement, décollé de proud (ou enfoncé de sink) ;
    at=(d,y,z) : pts sont alors des (u,v) en mètres dans le plan perpendiculaire à la direction, centrés en at (u vers la droite de celui qui regarde)"""
    from mathutils.geometry import delaunay_2d_cdt
    step=step/(2 if XQX else 1);out=[]
    for sd in((1,-1) if pair else (1,)):
        d,e1,e2=pdir(yaw,pitch,fwd,sd)
        if at:c=Vector((S['L']/2-at[0],sd*at[1],at[2]));P2=[(u,v) for u,v in pts]
        else:
            Q=p3(S,pts,sd,fwd);c=sum(Q,Vector((0,0,0)))/len(Q);P2=[((q-c).dot(e1),(q-c).dot(e2)) for q in Q]
        B=[];m_=len(P2)
        for i in range(m_):
            a=np.array(P2[i]);b=np.array(P2[(i+1)%m_]);n=max(1,int(np.linalg.norm(b-a)/step+.5));B+=[tuple(a+(b-a)*k/n) for k in range(n)]
        nb=len(B);A=np.array(B);x0,y0=A.min(0);x1,y1=A.max(0);I=[]
        def inside(p):
            r=False;j=nb-1
            for i in range(nb):
                if (A[i,1]>p[1])!=(A[j,1]>p[1]) and p[0]<(A[j,0]-A[i,0])*(p[1]-A[i,1])/(A[j,1]-A[i,1])+A[i,0]:r=not r
                j=i
            return r
        for gx in np.arange(x0+step/2,x1,step):
            for gy in np.arange(y0+step/2,y1,step):
                if inside((gx,gy)) and np.min(np.hypot(A[:,0]-gx,A[:,1]-gy))>step*.45:I.append((gx,gy))
        vs,_,fs,*_r=delaunay_2d_cdt([Vector(p) for p in B+I],[(i,(i+1)%nb) for i in range(nb)],[],1,1e-6)
        V=[];UV=[];NN=[]
        for p in vs:
            r=pray(S,c+e1*p[0]+e2*p[1],d);u=((p[0]-x0)/max(1e-6,x1-x0),(p[1]-y0)/max(1e-6,y1-y0))
            if r is None:V.append(tuple(c+e1*p[0]+e2*p[1]))
            else:V.append(tuple(r[0]-d*sink if sink else r[0]+r[1]*proud))
            NN.append(r[1] if r else d)
            UV.append((sub[0]+u[0]*(sub[2]-sub[0]),sub[1]+u[1]*(sub[3]-sub[1])) if sub else u)
        F=[]
        for f in fs:
            a,b,c_=[Vector(V[i]) for i in f[:3]];F.append(tuple(f) if (b-a).cross(c_-a).dot(d)>0 else tuple(reversed(f)))
        if depth>0:                                                         # jupe vers l'intérieur
            nv=len(V);area=sum(B[i][0]*B[(i+1)%nb][1]-B[(i+1)%nb][0]*B[i][1] for i in range(nb));sg=1 if area>0 else -1;OUT=[]
            for i in range(nb):
                a=B[i-1];b=B[(i+1)%nb];OUT.append(e1*(sg*(b[1]-a[1]))-e2*(sg*(b[0]-a[0])))
            V+=V[:nb]+[tuple(Vector(V[i])-d*depth) for i in range(nb)];UV+=UV[:nb]*2;NN+=OUT*2
            for i in range(nb):
                j=(i+1)%nb;f=(nv+i,nv+nb+i,nv+nb+j,nv+j);F.append(f if area>0 else tuple(reversed(f)))
        o=mesh_from(name,V,F,[mat],None,True);uvl=o.data.uv_layers.new()
        for pg in o.data.polygons:
            for li in pg.loop_indices:uvl.data[li].uv=UV[o.data.loops[li].vertex_index]
        setn(o,NN);out.append(o)
    return out
def setn(o,N):
    """normales de sommet imposées (celles de la peau) : reflets continus d'un panneau à la tôle, au rendu comme à l'export"""
    me=o.data;N=[tuple(Vector(n).normalized()) for n in N];a=me.attributes.new('skn','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',np.array(N,np.float32).ravel());me.normals_split_custom_set_from_vertices(N);return o
def join_objs(obs):
    obs=[o for o in obs if o];bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();return obs[0]
def skcut(S,pts,yaw=0,pitch=0,fwd=1,pair=True,mat=None,hull=False,proj=True,deep=.35):
    """découpe la caisse du jeu suivant un contour convexe projeté : ouverture (mat=None) ou changement de matière ; bords exacts, recollés à la peau"""
    o=S['bodyx'];bm=bmesh.new();bm.from_mesh(o.data);lay=bm.faces.layers.int.new('zone')
    ng=[f for f in bm.faces if len(f.verts)>4]                              # polygones laissés par les découpes précédentes : triangulés, pour rester convexes
    if ng:bmesh.ops.triangulate(bm,faces=ng)
    for sd in((1,-1) if pair else (1,)):
        d,e1,e2=pdir(yaw,pitch,fwd,sd);Q=p3(S,pts,sd,fwd);c=sum(Q,Vector((0,0,0)))/len(Q);P=[Vector(((q-c).dot(e1),(q-c).dot(e2))) for q in Q]
        if hull:                                                            # enveloppe convexe du contour (la découpe se fait par demi-plans)
            from mathutils.geometry import convex_hull_2d
            P=[P[i] for i in convex_hull_2d(P)]
        if sum(P[i].x*P[(i+1)%len(P)].y-P[(i+1)%len(P)].x*P[i].y for i in range(len(P)))<0:P=P[::-1]
        x0=min(p.x for p in P);x1=max(p.x for p in P);y0=min(p.y for p in P);y1=max(p.y for p in P);bm.normal_update()
        for f in bm.faces:
            f[lay]=0
            if f.normal.dot(d)<.05:continue
            uv=[((v.co-c).dot(e1),(v.co-c).dot(e2),(v.co-c).dot(d)) for v in f.verts]
            if max(q[0] for q in uv)<x0 or min(q[0] for q in uv)>x1 or max(q[1] for q in uv)<y0 or min(q[1] for q in uv)>y1 or max(q[2] for q in uv)<-deep:continue
            f[lay]=1
        for i in range(len(P)):
            a=P[i];b=P[(i+1)%len(P)];t=b-a
            if t.length<1e-5:continue
            no=e1*t.y-e2*t.x;no.normalize();co=c+e1*a.x+e2*a.y            # normale vers l'extérieur du contour
            fs=[f for f in bm.faces if f[lay]];gm=set(fs)
            for f in fs:gm.update(f.edges);gm.update(f.verts)
            bmesh.ops.bisect_plane(bm,geom=list(gm),dist=1e-5,plane_co=co,plane_no=no)
            for f in bm.faces:
                if f[lay] and (f.calc_center_median()-co).dot(no)>1e-6:f[lay]=0
        ins=[f for f in bm.faces if f[lay]];bd={v for f in ins for e in f.edges if any(not g[lay] for g in e.link_faces) for v in e.verts}
        for v in (bd if proj else ()):
            r=pray(S,v.co.copy(),d)
            if r and (r[0]-v.co).length<.02:v.co=r[0]
        if mat is None:bmesh.ops.delete(bm,geom=ins,context='FACES')
        else:
            for f in ins:f.material_index=mat;f[lay]=0
    bm.faces.layers.int.remove(lay);bm.to_mesh(o.data);bm.free();o.data.update()
def skgroove(S,pts,top=False,w=.007,step=.075,yaw=90,pitch=0,face=False):
    """joint d'ouvrant découpé dans la caisse (filet noir à fleur) : les panneaux détachables du jeu gardent un vrai jour ; pts [(d,z)] sur le flanc ou [(d,y)] sur le dessus, [(y,z)] sur la face avant (face)"""
    P=[np.array(p,float) for p in smo(pts,step)];n=len(P);N=[]
    for i in range(n):
        t=P[min(i+1,n-1)]-P[max(i-1,0)];t/=np.linalg.norm(t);N.append(np.array([-t[1],t[0]])*w/2)
    q3=(lambda q:tuple(q)) if face else (lambda q:(q[0],q[1],rtop(S,S['L']/2-q[0],q[1]))) if top else (lambda q:(q[0],S['K'].sidey(q[0],q[1]),q[1]))
    for i in range(n-1):skcut(S,[q3(q) for q in(P[i]-N[i],P[i+1]-N[i+1],P[i+1]+N[i+1],P[i]+N[i])],yaw=0 if top else yaw,pitch=80 if top else pitch,mat=2,proj=False,pair=not face)
def skline(S,zl,mat=2):
    """partage la caisse le long de la ligne z=zl(d) : tout ce qui est dessous prend la matière mat (bas de caisse, lèvre, bas de bouclier)"""
    o=S['bodyx'];bm=bmesh.new();bm.from_mesh(o.data);L=S['L'];val={}
    for v in bm.verts:
        g=v.co.z-float(zl(L/2-v.co.x));val[v]=0. if abs(g)<.003 else g
    es=[e for e in bm.edges if val[e.verts[0]]*val[e.verts[1]]<0 and any(f.material_index==0 for f in e.link_faces)]
    for e in es:
        a,b=e.verts;t=val[a]/(val[a]-val[b]);_,nv=bmesh.utils.edge_split(e,a,t);val[nv]=0.
    for f in list(bm.faces):
        if f.material_index!=0:continue
        zs=[v for v in f.verts if val[v]==0.]
        if len(zs)==2 and not any(zs[1] in e.verts for e in zs[0].link_edges if f in e.link_faces) and min(val[v] for v in f.verts)<0<max(val[v] for v in f.verts):bmesh.utils.face_split(f,zs[0],zs[1])
    for f in bm.faces:
        if f.material_index==0 and sum(val.get(v,0.) for v in f.verts)<0:f.material_index=mat
    bm.to_mesh(o.data);bm.free();o.data.update()
def skframe(S,name,mat,outer,inner,yaw=0,pitch=0,fwd=1,d0=.0,d1=.035,d2=.08,k=3,pair=True,edge=.004,opened=False):
    """encadrement d'une ouverture : biseau du contour extérieur (à fleur) au contour intérieur (profondeur d1), puis paroi jusqu'à d2 ; contours appariés point à point"""
    k*=QM
    for sd in((1,-1) if pair else (1,)):
        d,e1,e2=pdir(yaw,pitch,fwd,sd);A=p3(S,outer,sd,fwd);B=p3(S,inner,sd,fwd);R=[]
        cen=sum(A,Vector((0,0,0)))/len(A)
        for i in range(len(A)-(1 if opened else 0)):
            j=(i+1)%len(A)
            for t in range(k+(1 if opened and i==len(A)-2 else 0)):
                a=A[i].lerp(A[j],t/k);b=B[i].lerp(B[j],t/k);ra=pray(S,a,d);rb=pray(S,b,d);a=ra[0] if ra else a;b=rb[0] if rb else b
                n=(a-b);n-=d*n.dot(d);n=n.normalized() if n.length>1e-6 else Vector((0,0,0))
                R.append([a+n*edge-d*.004,a+n*edge*.6+d*.003,a-n*.004+d*.002,a.lerp(b,.5)-d*(d1*.55),b-d*d1,b-d*d2])
        V=[tuple(p) for r in R for p in r];m_=len(R[0]);n=len(R);F=[]
        for i in range(n-(1 if opened else 0)):
            for j in range(m_-1):F.append((i*m_+j,((i+1)%n)*m_+j,((i+1)%n)*m_+j+1,i*m_+j+1))
        o=mesh_from(name,V,F,[mat],None,True);me=o.data;me.update()
        w=sum(pg.area*(1 if pg.normal.dot(d)>0 else -1) for pg in me.polygons if abs(pg.normal.dot(d))>.2)
        if w<0:
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
def bar_f(S,name,mat,a,b,h,t,off,fwd=1,n=9,pair=True):
    """barreau horizontal qui suit la courbure du bouclier, de a=(y,z) à b=(y,z), hauteur h, épaisseur t, face avant à off sous la peau"""
    n=int(n*QM)
    for sd in((1,-1) if pair else (1,)):
        P=[];N=[]
        for i in range(n+1):
            y=sd*(a[0]+(b[0]-a[0])*i/n);z=a[1]+(b[1]-a[1])*i/n;x=surf(S,y,z,fwd);xa=surf(S,y-.02,z,fwd);xb=surf(S,y+.02,z,fwd)
            if x is None or xa is None or xb is None:continue
            g=(xb-xa)/.04;nn=np.array([fwd,-fwd*g]);nn/=np.linalg.norm(nn);P.append((x-nn[0]*off,y-nn[1]*off,z));N.append(nn)
        c=min(h,t)*.28;sweep(name,P,N,[(-t,-h/2),(-c,-h/2),(0,-h/2+c),(0,h/2-c),(-c,h/2),(-t,h/2)],mat)
def wpanel(S,name,mat,top,bot,proud=.004,depth=.012,dc=4.05,n=44,nz=3,both=True,sub=(0,0,1,1),y0=None):
    """panneau enveloppant l'arrière d'un flanc à l'autre : bords haut et bas donnés en points (d,y,z), hauteurs interpolées selon l'azimut vu du centre (dc,0)"""
    L=S['L'];n=int(n*QM);nz=nz*QM;C=lambda z:Vector((L/2-dc,0,z));az=lambda p:math.atan2(p[1],p[0]-dc)
    zt=pchip([(az(p),p[2]) for p in top]);zb=pchip([(az(p),p[2]) for p in bot]);p1=min(max(az(p) for p in top),max(az(p) for p in bot));p0=-p1 if both else max(min(az(p) for p in top),min(az(p) for p in bot))
    out=[]
    for sd in((1,) if both else (1,-1)):
        V=[];UV=[];F=[];NN=[];M_=nz+5
        for i in range(n+1):
            ph=p0+(p1-p0)*i/n;a=float(zt(abs(ph)));b=float(zb(abs(ph)));d=Vector((-math.cos(ph),sd*math.sin(ph),0));col=[]
            for j in range(nz+1):
                z=b+(a-b)*j/nz;ok,loc,nn,_=S['body'].ray_cast(C(z),d);nn=Vector(nn);nn=nn if nn.dot(d)>0 else -nn;col.append((loc,nn,z,j/nz))
            r=[q[0]+q[1]*proud for q in col];r=[col[0][0]-col[0][1]*depth,r[0]]+r+[r[-1],col[-1][0]-col[-1][1]*depth];w=[0,0]+[q[3] for q in col]+[1,1];up=Vector((0,0,1));NN+=[-up,-up]+[q[1] for q in col]+[up,up]
            for q,v in zip(r,w):V.append(tuple(q));UV.append((sub[0]+(sub[2]-sub[0])*i/n,sub[1]+(sub[3]-sub[1])*v))
        for i in range(n):
            for j in range(M_-1):
                if j in(1,M_-3):continue
                F.append((i*M_+j,i*M_+j+1,(i+1)*M_+j+1,(i+1)*M_+j))
        o=mesh_from(name,V,F,[mat],None,True);me=o.data;me.update();c0=Vector((L/2-dc,0,1.))
        if sum(pg.area*(1 if pg.normal.dot(pg.center-c0)>0 else -1) for pg in me.polygons)<0:
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
        uvl=me.uv_layers.new()
        for pg in me.polygons:
            for li in pg.loop_indices:uvl.data[li].uv=UV[me.loops[li].vertex_index]
        setn(o,NN);out.append(o)
    return out
def flare_band(S,mat,da,outer,n=34):
    """élargisseur d'aile : bande galbée entre l'ouverture de roue et un contour extérieur relevé [(écart en d, z)], posée sur le flanc calculé"""
    K=S['K'];L=S['L'];n=int(n*QM);R=[a for a in K.arch if abs(a[0]-da)<1e-3][0];zb=float(K.zb(da));t=np.linspace(-1,1,400)
    I=np.array([(R[1]*u,zb+(R[2]-zb)*(max(0.,1-abs(u)**2.15))**(1/2.15)) for u in np.sin(t*math.pi/2)]);O=np.array(outer,float)
    f=pchip([(i,p[0]) for i,p in enumerate(O)]);g=pchip([(i,p[1]) for i,p in enumerate(O)]);tt=np.linspace(0,len(O)-1,400);O=np.stack([f(tt),g(tt)],1)
    def rs(Q):
        s_=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]);u=np.linspace(0,s_[-1],n+1);return np.stack([np.interp(u,s_,Q[:,0]),np.interp(u,s_,Q[:,1])],1)
    I=rs(I);O=rs(O)
    for sd in(1,-1):
        rings=[]
        for a,b in zip(O,I):
            r=[]
            for w,of in((0,-.006),(0,.007),(.035,.0105),(.35,.014),(.70,.0165),(.955,.018),(1.,.013),(1.,-.05)):
                q=a+(b-a)*w;d=da+q[0];y=K.sidey(d,q[1]);r.append((L/2-d,sd*(y+of),q[1]))
            rings.append(r)
        V=[p for r in rings for p in r];M_=len(rings[0]);F=[(i*M_+j,i*M_+j+1,(i+1)*M_+j+1,(i+1)*M_+j) for i in range(n) for j in range(M_-1)]
        o=mesh_from('flare',V,F,[mat],None,True);me=o.data;me.update()
        if sum(pg.normal.y*sd*pg.area for pg in me.polygons)<0:
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
# ---------------------------------------------------------------- emblème fictif « Panthère » (aucune marque réelle) : hexagone noir à liseré clair, tête de panthère de face, yeux ambrés
_HALF=lambda P:[(u,v) for u,v in P]+[(-u,v) for u,v in P[::-1] if abs(u)>1e-6]
EMB_SHIELD=[(.5*math.sin(math.radians(a)),.5*math.cos(math.radians(a))) for a in range(360,0,-60)]
EMB_HEAD=_HALF([(0,.245),(.09,.25),(.145,.275),(.185,.335),(.235,.365),(.285,.35),(.315,.29),(.325,.21),(.36,.09),(.365,-.02),(.325,-.13),(.245,-.20),(.215,-.28),(.14,-.355),(0,-.38)])
EMB_EYE=[(.085,-.005),(.12,.05),(.19,.085),(.265,.09),(.235,.025),(.165,-.012)]
EMB_NOSE=_HALF([(0,-.125),(.085,-.12),(.055,-.175),(.018,-.20),(.018,-.245),(.10,-.285),(.09,-.302),(0,-.268)])
def emblem(S,at,size,yaw=0,pitch=0,fwd=1,up=0.):
    sc=lambda P,k=1.:[(u*size*k,v*size*k) for u,v in P];hd=lambda P:[(u*size*.93,(v+.02)*size*.93) for u,v in P];BKE=M('embk',(.012,.012,.014),.1,.18,coat=1);SI=M('embs',(.86,.84,.78),1,.16);AM=M('embe',(1.,.55,.05),0,.25,emit=(1,.5,.05),es=.5)
    k=dict(yaw=yaw,pitch=pitch,fwd=fwd,pair=False,at=at)
    skpanel(S,'badge',SI,sc(EMB_SHIELD),proud=up+.0045,depth=up+.008,step=.02,**k);skpanel(S,'badge',BKE,sc(EMB_SHIELD,.88),proud=up+.006,depth=.002,step=.02,**k)
    skpanel(S,'badge',SI,hd(EMB_HEAD),proud=up+.0075,depth=.002,step=.02,**k)
    for s_ in(1,-1):skpanel(S,'badge',AM,hd([(s_*u,v) for u,v in EMB_EYE]),proud=up+.009,depth=.002,step=.02,**k)
    skpanel(S,'badge',BKE,hd(EMB_NOSE),proud=up+.009,depth=.002,step=.02,**k)
def letters(S,txt,z,h,mat,fwd=-1,space=1.7,proud=.006,th=.002,y=0.):
    """lettrage en relief qui suit la courbure de la face (surnom du véhicule, pas de marque)"""
    c=bpy.data.curves.new('txt','FONT');c.body=txt;c.size=h/.7;c.space_character=space;c.align_x='CENTER';c.resolution_u=3 if XQX else 2;c.extrude=th/2;o=link(bpy.data.objects.new('txt',c))
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(o)
    for v in me.vertices:
        yy=y+fwd*v.co.x;zz=z+v.co.y;x=surf(S,yy,zz,fwd);v.co=(x+fwd*(proud+th/2+v.co.z),yy,zz)
    me.materials.clear();me.materials.append(mat);ob=link(bpy.data.objects.new('badge',me));bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free();return ob
def cy_x(S,m):
    """Cayenne Turbo GT Coupé, arrière du Coupé restylé : contours relevés sur 4 vues avant et 5 vues arrière (caméras reconstituées), en (d,y,z)"""
    mm_(m);L=S['L'];xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d;PA=m['PA'];GL=m['GL'];TR=m['TR'];CH=m['CH']
    GB=M('grillebg',(.008,.008,.008),0,.6);BK=M('gloss',(.012,.012,.013),0,.12,coat=1);SL=M('slatn',(.020,.020,.021),0,.8);SM=M('smoke',(.045,.006,.009),0,.12,coat=1);LG=M('lglc',(.020,.021,.024),.1,.10,coat=1)
    dA=L/2-xf;dR=L/2-xr;PO=.0125                                            # le jeu décale capot, portes et ailes détachables de 12 mm : PO relève ce qui est posé dessus
    FR=M('frm',(.013,.013,.014),0,.85)
    # --- bas noir : lèvre avant, bas de caisse, bas de bouclier arrière (limite de peinture relevée)
    skline(S,pchip([(-.1,.450),(.035,.450),(.066,.453),(.084,.432),(.101,.397),(.124,.358),(.150,.339),(.25,.337),(.6,.330),(1.5,.346),(2.1,.370),(2.62,.382),(3.36,.396),(4.0,.42),(4.34,.450),(4.44,.450),(4.50,.489),(4.54,.528),(4.62,.541),(4.71,.558),(4.80,.561),(4.90,.567),(5.1,.568)]))
    skcut(S,[(-.42,.560),(-.41,.578),(-.309,.697),(-.29,.714),(-.26,.720),(.26,.720),(.29,.714),(.309,.697),(.41,.578),(.42,.560)],fwd=-1,pair=False,mat=2)
    # --- vitrages et montants
    WS=[(1.556,-.785,0),(1.49,-.45,0),(1.468,0,0),(1.49,.45,0),(1.556,.785,0),(1.90,.725,0),(2.262,.655,0),(2.20,.45,0),(2.165,0,0),(2.20,-.45,0),(2.262,-.655,0),(1.90,-.725,0)]
    top=lambda P:[(d,y,rtop(S,X_(d),y)) for d,y,_ in P]
    skpanel(S,'glassw',GL,top(smo(WS,.06,True,(0,4,6,10))),pitch=62,pair=False,proud=.006,step=.065)
    RG=[(4.445,-.612,0),(4.515,-.42,0),(4.548,-.2,0),(4.555,0,0),(4.548,.2,0),(4.515,.42,0),(4.445,.612,0),(4.30,.612,0),(4.08,.618,0),(4.00,.3,0),(4.00,-.3,0),(4.08,-.618,0),(4.30,-.612,0)]
    skpanel(S,'glassr',GL,top(RG),pitch=60,fwd=-1,pair=False,proud=.006,step=.065)
    W1=[(1.722,1.116),(2.25,1.121),(2.765,1.138),(2.750,1.519),(2.52,1.509),(2.31,1.472),(2.11,1.388),(1.915,1.286),(1.79,1.185)]
    W2=[(2.880,1.141),(3.30,1.158),(3.70,1.175),(3.825,1.193),(3.882,1.230),(3.850,1.279),(3.70,1.349),(3.49,1.419),(3.24,1.478),(3.0,1.512),(2.866,1.519)]
    AL=[(1.655,1.098),(1.80,1.096),(2.25,1.103),(2.75,1.120),(3.30,1.139),(3.72,1.157),(3.86,1.177),(3.917,1.226),(3.878,1.291),(3.72,1.367),(3.50,1.439),(3.24,1.498),(3.0,1.532),(2.75,1.541),(2.52,1.530),(2.30,1.492),(2.10,1.408),(1.90,1.302),(1.76,1.196)]
    side=lambda P,sh:[(q[0],S['K'].sidey(q[0],q[1]),q[1]) for q in smo(P,.03,True,sh)]
    skcut(S,side(AL[::2],(0,)),yaw=90,pitch=18,mat=2,hull=True)             # pas de tôle derrière les vitres latérales
    skpanel(S,'trim',GB,side(AL,(0,)),yaw=90,pitch=18,proud=.003,step=.07)
    skpanel(S,'glassd',GL,side(W1,(0,2,3)),yaw=90,pitch=18,proud=.006,depth=.004,step=.07);skpanel(S,'glassq',GL,side(W2,(0,10)),yaw=90,pitch=18,proud=.006,depth=.004,step=.07)
    seam_side(S,[(1.845,1.112),(1.960,1.315)],.016,BK,off=.009);seam_side(S,[(3.752,1.176),(3.545,1.408)],.014,BK,off=.009)   # montants de custode
    # --- face avant : ouvertures réelles
    CG=rpoly([(-.488,.757),(.488,.757),(.488,.551),(-.488,.551)],.014)
    skcut(S,CG,pair=False);skpanel(S,'grille',GB,CG,pair=False,sink=.10,depth=0,step=.12)
    skframe(S,'gframe',FR,CG,[(u*.985,.654+(v-.654)*.95) for u,v in CG],pair=False,d1=.012,d2=.10,k=2,edge=.003)
    for z in(.691,.622):bar_f(S,'bar',SL,(-.49,z),(.49,z),.013,.05,.012,pair=False,n=12)
    for yy in(.262,.10):
        for sd in(1,-1):
            x=surf(S,sd*yy,.65);big=yy>.2;box('bar',.075 if big else .02,.026 if big else .010,.204,(x-(.033 if big else .05),sd*yy,.654),FR if big else SL,.006,seg=1)
    OI=[((.500,.752),(.532,.735)),((.510,.767),(.549,.752)),((.533,.777),(.576,.763)),((.69,.788),(.70,.766)),((.843,.788),(.842,.766)),((.880,.772),(.864,.754)),((.900,.738),(.875,.732)),((.905,.690),(.879,.690)),((.903,.585),(.879,.592)),((.897,.548),(.873,.563)),((.874,.519),(.850,.541)),((.826,.509),(.805,.537)),((.625,.506),(.660,.539)),((.576,.510),(.625,.548)),((.541,.524),(.592,.574)),((.500,.556),(.553,.650))]
    O=[a for a,b in OI];I=[b for a,b in OI]
    skcut(S,O,yaw=34);skframe(S,'gframe',FR,O,I,yaw=34,d1=.032,d2=.10);skpanel(S,'grille',GB,I,yaw=34,sink=.095,depth=0,step=.08)
    bar_f(S,'bar',BK,(.540,.716),(.872,.718),.046,.05,.016)
    for z in(.729,.704):bar_f(S,'drl',m['LB'],(.545,z),(.868,z+.001),.0075,.012,.009)
    bar_f(S,'bar',SL,(.572,.628),(.874,.627),.013,.05,.014)
    LO=[(.545,.449),(.725,.456),(.884,.447),(.889,.436),(.868,.395),(.850,.384),(.80,.381),(.70,.383),(.645,.390),(.590,.414)]
    skcut(S,LO,yaw=34);skframe(S,'gframe',FR,LO,[(.70+(u-.70)*.95,.418+(v-.418)*.84) for u,v in LO],yaw=34,d1=.02,d2=.07,edge=.003);skpanel(S,'grille',GB,LO,yaw=34,sink=.065,depth=0,step=.08)
    bumper_swept(S,'lip',.320,[(-.03,.014),(.004,.012),(.018,-.004),(.021,-.014),(.012,-.027),(-.05,-.032)],TR,'f',stop=xf+wr+.10)
    x=surf(S,0,.47);plate(S,'plate',x+.008,0,.470,1,.52,.11,m['PL'],TR)
    # phares : contour en amande moyenné sur deux photos, boîtier fumé, quatre modules et lentille centrale
    HL=[(.180,.545,.860),(.200,.542,.884),(.233,.550,.904),(.320,.582,.948),(.453,.629,.997),(.590,.684,1.032),(.676,.748,1.046),(.707,.800,1.046),(.708,.838,1.035),(.692,.866,1.014),(.655,.883,.988),(.585,.892,.952),(.511,.888,.914),(.425,.868,.886),(.340,.816,.871),(.272,.742,.862),(.218,.657,.856),(.192,.590,.853)]
    c=np.mean(np.array(HL),0);HB=[tuple(c+(np.array(p)-c)*1.028) for p in HL]
    skcut(S,[tuple(c+(np.array(q)-c)*.985) for q in HL],yaw=38,pitch=38,mat=2,hull=True)   # ni sous les phares
    HL=smo(HL,.02,True);HB=smo(HB,.02,True);K_=dict(yaw=38,pitch=38);Q=lambda w,h,l=.35:[(-w/2-l*h/2,-h/2),(w/2-l*h/2,-h/2),(w/2+l*h/2,h/2),(-w/2+l*h/2,h/2)]
    skpanel(S,'bezel',GB,HB,proud=.002,depth=.01,step=.04,**K_);skpanel(S,'bezel',LG,HL,proud=.005,depth=.004,step=.03,**K_)
    sets=[[],[]]                                                            # quatre modules à deux optiques sur platine chromée, projecteur central à anneau
    for at in((.450,.722,.984),(.538,.820,.991),(.296,.712,.900),(.396,.832,.907)):
        skpanel(S,'bezel',CH,Q(.080,.030),proud=.007,depth=.003,step=.04,at=at,**K_)
        for u in(-.0185,.0185):
            for i,o in enumerate(skpanel(S,'lamp',m['LH'],[(a+u,b) for a,b in Q(.030,.018)],proud=.009,depth=.003,step=.03,at=at,sub=(.3,.3,.7,.7),**K_)):sets[i].append(o)
    ci=lambda r,n:[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n)) for i in range(n)];at=(.385,.777,.937)
    skpanel(S,'bezel',CH,ci(.043,20),proud=.007,depth=.003,step=.04,at=at,**K_);skpanel(S,'bezel',GB,ci(.037,20),proud=.0085,depth=.002,step=.04,at=at,**K_)
    for i,o in enumerate(skpanel(S,'lamp',m['LH'],ci(.025,16),proud=.0105,depth=.003,step=.03,at=at,sub=(.2,.2,.8,.8),**K_)):sets[i].append(o)
    for st in sets:join_objs(st)
    # capot : bord avant, joints d'aile
    skgroove(S,[(-.525,.8905),(-.34,.8830),(-.15,.8825),(0,.8822),(.15,.8825),(.34,.8830),(.525,.8905)],face=True,yaw=0,pitch=30)
    skgroove(S,[(.712,.822),(.914,.824),(1.245,.842),(1.394,.848),(1.455,.838),(1.50,.812),(1.545,.795)],top=True)
    skgroove(S,[(.522,.897),(.560,.876),(.606,.850)],yaw=60)
    emblem(S,(.198,0,.929),.074,pitch=58,up=PO)
    # --- flancs
    skgroove(S,[(1.712,1.094),(1.645,1.035),(1.602,.95),(1.592,.85),(1.584,.69),(1.575,.52),(1.585,.352)])
    skgroove(S,[(2.775,1.118),(2.694,1.035),(2.652,.94),(2.640,.80),(2.638,.66),(2.617,.55),(2.622,.46),(2.622,.385)])
    skgroove(S,[(3.755,1.159),(3.782,1.065),(3.742,.94),(3.716,.868)])
    F_=[(3.812,1.092),(3.862,1.134),(4.020,1.136),(4.062,1.095),(4.082,1.04),(4.045,1.012),(3.93,1.000),(3.862,1.010),(3.825,1.045)]
    seam_side(S,smo(F_,.015,True)+[F_[0]],.005,step=.02,sides=(-1,))        # trappe à carburant : flanc droit seulement
    mirrors_all(S,m,X_(2.02),1.172,BK,1.18,.035)
    DP=M('hdlc',tuple(.35*v for v in S['col']),.2,.5)                        # poignées : palette couleur caisse au-dessus d'une cuvette
    for d0_,z in((2.490,.945),(3.590,.985)):
        el=[(d0_+.004+.066*math.cos(a),z-.020+.040*math.sin(a)) for a in np.linspace(0,2*math.pi,18,endpoint=False)]
        skpanel(S,'trim',DP,side(el,()),yaw=90,pitch=8,proud=PO+.002,depth=.016,step=.05)
        for sd in(1,-1):
            rs=[]
            for u in np.linspace(-1,1,9):
                e=math.sqrt(max(0.,1-abs(u)**3.2));d=d0_+u*.120;h=.0135*(.45+.55*e);y=S['K'].sidey(d,z);o=PO+.006+.020*e
                rs.append([(X_(d),sd*(y+a*o-.002),z+.012*e*0+b*h) for a,b in((0,-1),(.65,-1),(1,-.45),(1,.45),(.65,1),(0,1))])
            loft_rings('hdl',rs,PA)
    for da,P in((dA,[(-.462,.30),(-.462,.40),(-.430,.56),(-.350,.705),(-.235,.802),(-.10,.858),(.05,.872),(.20,.845),(.345,.762),(.455,.63),(.525,.49),(.565,.37),(.575,.30)]),
                (dR,[(-.585,.31),(-.565,.40),(-.510,.55),(-.405,.715),(-.285,.812),(-.12,.862),(.02,.864),(.15,.820),(.27,.745),(.36,.660),(.425,.545),(.452,.44),(.457,.33)])):   # élargisseurs : la tôle s'arrête à leur contour
        skcut(S,[(da+u,S['K'].sidey(da+u,v),v) for u,v in P]+[(da+u,.95,.20) for u in(P[-1][0],P[0][0])],yaw=90,mat=2,hull=True);flare_band(S,TR,da,P)
    for sd in(1,-1):                                                        # bas de caisse en relief
        R=[]
        for d in np.linspace(1.50,3.43,14*QM):
            y=S['K'].sidey(d,.345);h=.012+.030*min(1.,max(0.,(d-1.5)/1.1));R.append([(X_(d),sd*(y+o),z) for o,z in((-.006,.350+h),(.004,.345+h),(.012,.343),(.024,.318),(.026,.285),(.014,.258),(-.06,.250),(-.06,.30))])
        loft_rings('trim',R,TR)
    # --- toit
    RF=[(2.258,-.590),(2.212,-.43),(2.176,0),(2.212,.43),(2.258,.590),(2.7,.580),(3.2,.565),(3.735,.545),(3.735,-.545),(3.2,-.565),(2.7,-.580)]
    skpanel(S,'roof',BK,[(d,y,rtop(S,X_(d),y)) for d,y in RF],pitch=90,pair=False,proud=.003,depth=.004,step=.1)
    z=rtop(S,X_(3.50),0);loft_rings('ant',[[(X_(3.50)+a*.075,b*.022*(1-.75*t),z-.004+t*.055-a*0) for a,b in((1-1.0*t,0),(.35-.6*t,1),(-1,.75),(-1,-.75),(.35-.6*t,-1))] for t in(0,.35,.7,1.)],BK)
    R=[]                                                                    # becquet de pavillon : lame décollée de la lunette
    for y in np.linspace(-.612,.612,17*(QM if QM==1 else 2)):
        e=(abs(y)/.612)**2;da=3.70;z0=rtop(S,X_(da),y);zt=1.499-.030*e;dt=4.262-.035*e;zm=(z0+zt)/2+.012
        R.append([(X_(da),y,z0-.004),(X_(da+.03),y,rtop(S,X_(da+.03),y)+.0035),(X_((da+dt)/2),y,zm),(X_(dt-.03),y,zt+.001),(X_(dt),y,zt-.004),(X_(dt),y,zt-.020),(X_(dt-.05),y,zt-.024),(X_((da+dt)/2+.05),y,zm-.040),(X_(da+.10),y,z0-.055)])
    loft_rings('spoiler',R,BK)
    for sd in(1,-1):                                                        # flasques latérales
        poly=[(3.66,1.492),(3.74,1.520),(3.95,1.520),(4.175,1.500),(4.235,1.472),(4.215,1.418),(4.08,1.408),(3.88,1.448)]
        loft_rings('spoiler',[[(X_(d),sd*(yy+.030*((d-3.66)/.6)),z) for d,z in rpoly(poly,.015,2)] for yy in(.612,.624)],BK)
    wipers(S,m,2,None,.45)
    # --- arrière
    R=[]                                                                    # becquet de hayon : lame fine sur l'arête
    for y in np.linspace(-.712,.712,21*(QM if QM==1 else 2)):
        k=min(1.,(.712-abs(y))/.16);k=k*k*(3-2*k);de=4.798-float(S['K'].Ar(abs(y)));z1=rtop(S,X_(de-.13),y);z2=rtop(S,X_(de-.010),y)
        R.append([(X_(de-.13),y,z1-.006),(X_(de-.12),y,z1-.003+.004*k),(X_(de-.05),y,(z1+z2)/2-.002+.022*k),(X_(de+.004),y,z2-.002+.031*k),(X_(de+.008*k),y,z2-.004+.026*k),(X_(de-.002),y,z2-.010)])
    loft_rings('spoiler',R,BK)
    BT=[(4.86,0,1.101),(4.82,.36,1.100),(4.756,.590,1.0985),(4.694,.717,1.095),(4.531,.830,1.079),(4.345,.899,1.051)];BB=[(4.87,0,.993),(4.856,.309,.994),(4.822,.491,.996),(4.740,.700,.998),(4.611,.835,.997),(4.488,.882,.995),(4.441,.898,1.000),(4.395,.905,1.020),(4.345,.899,1.049)]
    wpanel(S,'bezel',GB,[(d,y,z+.005) for d,y,z in BT[:-1]]+[(4.335,.901,1.054)],[(d,y,z-.005) for d,y,z in BB[:-1]]+[(4.335,.901,1.046)],proud=.002,n=56)
    wpanel(S,'tlb',SM,BT,BB,proud=.005,depth=.004,n=56)                     # bandeau fumé d'une aile à l'autre
    Z=lambda dz,P:[(d,y,z+dz) for d,y,z in P]
    wpanel(S,'tl',m['LT'],[(4.86,0,1.080),(4.756,.59,1.078),(4.694,.717,1.075)],[(4.86,0,1.068),(4.756,.59,1.066),(4.694,.717,1.063)],proud=.008,depth=.003,n=40,nz=1,sub=(.15,.45,.85,.55))
    wpanel(S,'tl',m['LT'],[(4.690,.721,1.076),(4.531,.830,1.064),(4.40,.885,1.046)],[(4.690,.721,1.062),(4.531,.830,1.050),(4.40,.885,1.034)],proud=.008,depth=.003,n=8,nz=1,both=False,sub=(.15,.40,.85,.60))
    wpanel(S,'tl',m['LT'],[(4.822,.40,1.040),(4.756,.59,1.040),(4.700,.710,1.040)],[(4.822,.40,1.018),(4.756,.59,1.018),(4.700,.710,1.018)],proud=.008,depth=.003,n=10,nz=1,both=False,sub=(.1,.35,.9,.65))
    wpanel(S,'tl',m['LT'],[(4.690,.721,1.040),(4.531,.830,1.036),(4.44,.875,1.030)],[(4.690,.721,1.018),(4.531,.830,1.016),(4.44,.875,1.016)],proud=.008,depth=.003,n=8,nz=1,both=False,sub=(.1,.35,.9,.65))
    letters(S,'PANTHÈRE',1.012,.026,CH)
    for sd in(1,-1):
        seam_face(S,[(sd*a,b) for a,b in smo([(.722,.990),(.714,.955),(.716,.880),(.714,.823),(.700,.783),(.664,.739),(.612,.713),(.530,.703),(.312,.6985)],.015)],-1,step=.02,off=.0055)
    seam_top(S,[(4.455,.636),(4.517,.668),(4.60,.700),(4.676,.715)],off=.005)
    seam_side(S,[(4.345,.050+1.0),(4.25,.965),(4.16,.895),(4.085,.850)],.005)
    x=surf(S,0,.625,-1);plate(S,'plate',x-.008,0,.625,-1,.52,.11,m['PL'],TR)
    wpanel(S,'refl',m['RD'],[(4.846,.625,.559),(4.799,.713,.557),(4.712,.808,.552),(4.564,.888,.532),(4.528,.898,.515)],[(4.846,.625,.553),(4.799,.713,.537),(4.712,.808,.527),(4.564,.888,.508),(4.528,.898,.503)],proud=.005,n=14,nz=1,both=False)
    # échappement : logement noir continu aux coins supérieurs arrondis, deux sorties rondes à double paroi par côté
    NO=[(-.744,.322),(-.744,.424),(-.737,.446),(-.722,.460),(-.698,.467),(-.45,.471),(-.2,.472),(.2,.472),(.45,.471),(.698,.467),(.722,.460),(.737,.446),(.744,.424),(.744,.322)]
    skcut(S,[(-.744,.25)]+NO[1:-1]+[(.744,.25)],fwd=-1,pair=False)
    skcut(S,[(4.668,-.738,.315),(4.668,.738,.315),(4.96,.738,.315),(4.96,-.738,.315)],pitch=-89,pair=False,proj=False,deep=.012)   # dessous ouvert derrière le diffuseur (sinon vu par-dessus en ultra, où la tôle est double face)
    skframe(S,'diff',TR,NO,[(u*.984,v if v<.33 else .322+(v-.322)*.955) for u,v in NO],fwd=-1,pair=False,d1=.016,d2=.21,edge=.004,opened=True)
    box('diff',.012,1.50,.18,(X_(4.665),0,.395),GB,0,seg=1)
    for sd in(1,-1):
        for yy,de in((.553,4.890),(.660,4.868)):
            r=.0485;x=X_(de);ln=.17
            lathe('exh',[(r-.004,ln),(r,ln-.02),(r,.007),(r-.0012,.002),(r-.004,0),(r-.0075,.002),(r-.009,.010),(r-.009,ln*.8)],CH,(x,sd*yy,.389),'x',24)
            cyl('exh',r-.009,.004,(x+ln*.55,sd*yy,.389),(0,math.pi/2,0),GB,20)
    # diffuseur : voile noir brillant en retrait et quatre ailettes
    skpanel(S,'diff',BK,rpoly([(-.440,.462),(.440,.462),(.405,.325),(-.405,.325)],.03),fwd=-1,pair=False,sink=.05,depth=.0,step=.08)
    for yy in(.125,.330):
        for sd in(1,-1):
            x=surf(S,sd*yy,.40,-1);loft_rings('diff',[[(x+a,sd*yy+o,z) for a,z in((.06,.468),(.012,.462),(.004,.40),(.022,.326),(.06,.322))] for o in(-.006,.006)],BK)
def rv_x(S,m):
    """Bentayga : grande calandre matricielle à cadre chromé, doubles phares ronds (grand à l'extérieur, petit à l'intérieur),
    entrées basses maillées, feux arrière ovales, chromes de vitres et de bas de caisse, quatre sorties ovales"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.56,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.60,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.90,.70,.36,1,0,.02,.05,pw=3.5,pair=False,bez=m['CH'],bw=.022)
    for i in range(5):cpatch(S,'bar',m['CH'],0,.78+i*.06,.64,.006,1,0,.03,.01,pw=8,pair=False)
    cpatch(S,'lamp',m['LH'],.72,.99,.19,.17,1,18,.014,.03,pw=2.,sub=(.02,.02,.98,.98),bez=m['CH'],bw=.012)
    cpatch(S,'lamp',m['LH'],.52,1.00,.11,.10,1,8,.014,.03,pw=2.,sub=(.02,.02,.98,.98),bez=m['CH'],bw=.01)
    cpatch(S,'grille',GB,.62,.58,.32,.16,1,25,.022,.05,pw=4,bez=m['CH'],bw=.01)
    cpatch(S,'grille',GB,0,.52,.44,.10,1,0,.022,.05,pw=5,pair=False)
    cpatch(S,'tl',m['LT'],.70,1.20,.36,.15,-1,30,.012,.02,pw=2.2,sub=(.05,.2,.95,.8))
    cpatch(S,'bar',m['CH'],0,1.06,1.10,.012,-1,0,.012,.01,pw=8,pair=False)
    cpatch(S,'diff',GB,0,.44,1.30,.10,-1,0,.02,.03,pw=6,pair=False)
    for sd in(1,-1):exhaust(-L/2+.01,sd*.50,.40,.042,.07,m['CH'],m['DK'])
    plate_rear(S,m,.92)
    window_trim(S,m,0,m['CH'])
    for sd in(1,-1):side_strip(S,'trim',X_(4.05),X_(1.0),.40,.03,sd,m['CH'])
    suv_mirrors(S,m,m['PA'])
    handles_all(S,m,[X_(2.55),X_(3.62)],1.10,m['CH'])
    wipers(S,m)
def tg_x(S,m):
    """Kodiaq : calandre droite à barreaux verticaux et cadre, optiques fines, grande entrée basse, sabot, feux arrière en C reliés
    par un jonc rouge, barres de toit"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.52,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.56,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,.89,.84,.22,1,0,.02,.05,pw=7,taper=-.08,pair=False,bez=m['CH'],bw=.015)
    for i in range(9):cpatch(S,'bar',m['TR'],-.36+i*.09,.89,.012,.19,1,0,.03,.01,pw=8,pair=False)
    lampset(S,m,.68,.96,.40,.075,1,24,.012,.03,kw=.80,kh=.78,pw=7,taper=.1,slant=.04,sub=(.15,.36,.85,.64))
    cpatch(S,'lamp',m['LH'],.72,.865,.22,.06,1,26,.014,.03,pw=6,sub=(.15,.36,.85,.64),bez=GB,bw=.012)
    cpatch(S,'grille',GB,0,.55,1.10,.16,1,0,.022,.05,pw=5,taper=.1,pair=False)
    skid_plate(S,m,.38,.90,.06,m['CH'])
    cpatch(S,'tl',m['LT'],.72,1.12,.32,.09,-1,30,.012,.02,pw=6,taper=.2,sub=(.05,.3,.95,.7))
    cpatch(S,'tl',m['LT'],0,1.13,1.10,.012,-1,0,.014,.01,pw=8,pair=False)
    cpatch(S,'diff',GB,0,.42,1.20,.10,-1,0,.02,.03,pw=6,pair=False)
    plate_rear(S,m,.90)
    roof_rail(S,m,X_(4.30),X_(2.40),.62,m['CH'])
    window_trim(S,m,0,m['CH'])
    for sd in(1,-1):side_strip(S,'trim',X_(3.9),X_(.95),.37,.06,sd,m['TR'])
    suv_mirrors(S,m,m['PA'])
    handles_all(S,m,[X_(2.20),X_(3.25)],1.08,m['PA'])
    wipers(S,m)
def x3_x(S,m):
    """X5 M : double haricot à doubles barreaux, optiques effilées à feux de jour en L, grandes entrées verticales du bouclier M,
    ouïes d'aile, feux arrière en L, diffuseur et quatre sorties, barres de toit noires"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.52,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.56,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,.17,.90,.30,.22,1,0,.02,.05,pw=4,bez=m['CH'],bw=.015)
    for dx in(-.09,-.03,.03,.09):cpatch(S,'bar',m['TR'],.17+dx,.90,.012,.19,1,0,.03,.01,pw=8)
    lampset(S,m,.68,.95,.40,.115,1,24,.012,.03,kw=.80,kh=.78,pw=6,taper=.15,slant=.06,sub=(.15,.36,.85,.64))
    cpatch(S,'drl',m['LH'],.72,.985,.26,.012,1,24,.026,.01,pw=8)
    cpatch(S,'drl',m['LH'],.60,.95,.012,.07,1,24,.026,.01,pw=8)
    cpatch(S,'grille',GB,.64,.60,.26,.30,1,30,.022,.05,pw=5,taper=.2)
    cpatch(S,'grille',GB,0,.54,.70,.16,1,0,.022,.05,pw=5,pair=False)
    cpatch(S,'lip',GB,0,.36,1.62,.04,1,0,.035,.02,pw=8,pair=False)
    cpatch(S,'grille',GB,0,.98,.20,.06,1,0,.02,.03,pw=6,xat=X_(1.32))
    cpatch(S,'tl',m['LT'],.72,1.18,.40,.10,-1,30,.012,.02,pw=6,taper=.25,slant=.08,sub=(.05,.3,.95,.7))
    cpatch(S,'diff',GB,0,.42,1.40,.12,-1,0,.02,.03,pw=6,pair=False)
    for sd in(1,-1):exhaust(-L/2+.01,sd*.52,.40,.042,.07,m['CH'],m['DK'])
    plate_rear(S,m,.92)
    roof_rail(S,m,X_(4.40),X_(2.50),.62,m['TR'])
    window_trim(S,m,0,m['TR'])
    for sd in(1,-1):side_strip(S,'trim',X_(4.05),X_(.95),.40,.07,sd,m['TR'])
    suv_mirrors(S,m,m['PA'])
    handles_all(S,m,[X_(2.25),X_(3.35)],1.12,m['PA'])
    wipers(S,m)
def rr_x(S,m):
    """Range Rover : calandre à maille graphique, optiques très fines, grande entrée basse et lames verticales, ouïe de porte,
    bandeau noir de hayon entre deux feux verticaux, toit et montants noirs"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    bumper_swept(S,'bumper',.62,FLUSH,m['PA'],'f',stop=xf+wr+.06)
    bumper_swept(S,'bumpr',.66,FLUSH,m['PA'],'r',stop=xr-wr-.06)
    cpatch(S,'grille',GB,0,1.00,.86,.17,1,0,.02,.05,pw=6,pair=False,bez=m['TR'],bw=.012)
    for i in range(2):cpatch(S,'bar',m['CH'],0,.965+i*.07,.82,.008,1,0,.03,.01,pw=8,pair=False)
    lampset(S,m,.75,1.06,.42,.085,1,18,.012,.03,kw=.80,kh=.78,pw=8,slant=.02,sub=(.1,.42,.9,.58))
    cpatch(S,'grille',GB,0,.66,1.30,.16,1,0,.022,.05,pw=6,pair=False)
    cpatch(S,'grille',GB,.84,.66,.07,.22,1,50,.022,.03,pw=6)
    cpatch(S,'grille',GB,0,.96,.18,.045,1,0,.015,.02,pw=8,xat=X_(1.55))
    cpatch(S,'bezel',GB,0,1.30,1.50,.13,-1,0,.010,.02,pw=10,pair=False)
    cpatch(S,'tl',m['LT'],.86,1.26,.08,.42,-1,40,.014,.02,pw=6)
    cpatch(S,'diff',GB,0,.48,1.30,.08,-1,0,.02,.03,pw=6,pair=False)
    plate_rear(S,m,1.02)
    for sd in(1,-1):side_strip(S,'trim',X_(4.1),X_(1.0),.42,.05,sd,m['TR'])
    suv_mirrors(S,m,m['TR'])
    handles_all(S,m,[X_(2.45),X_(3.55)],1.14,m['PA'],ln=.16)
    wipers(S,m)
def dt_x(S,m):
    """Duster : optiques carrées à feux de jour en Y reliées par la calandre, bouclier noir épais et sabot gris, élargisseurs noirs,
    protections de bas de caisse, feux arrière en Y, barres de toit"""
    mm_(m);L=S['L'];GB=M('grillebg',(.008,.008,.008),0,.6);xf,xr,wr=S['xf'],S['xr'],S['wr'];X_=lambda d:L/2-d
    lampset(S,m,.66,.965,.30,.13,1,20,.012,.03,kw=.80,kh=.78,pw=5,sub=(.15,.3,.85,.7))
    cpatch(S,'drl',m['LH'],.66,.92,.012,.05,1,20,.026,.01,pw=8)
    for a in(.9,-.9):cpatch(S,'drl',m['LH'],.66+a*.022,.975,.012,.05,1,20,.026,.01,pw=8,lean=a)
    cpatch(S,'grille',GB,0,.955,.72,.13,1,0,.02,.04,pw=6,pair=False)
    for i in range(3):cpatch(S,'bar',m['TR'],0,.915+i*.04,.68,.010,1,0,.03,.01,pw=8,pair=False)
    cpatch(S,'bumper',m['TR'],0,.56,1.62,.30,1,0,.03,.04,pw=6,pair=False)
    cpatch(S,'grille',GB,0,.62,.70,.10,1,0,.045,.03,pw=6,pair=False)
    skid_plate(S,m,.45,.70,.08,m['CH'])
    flares_all(S,m,m['TR'],sc=1.5)
    for sd in(1,-1):side_strip(S,'trim',X_(3.55),X_(1.25),.38,.10,sd,m['TR'])
    cpatch(S,'tl',m['LT'],.72,1.08,.20,.13,-1,30,.012,.02,pw=5)
    cpatch(S,'bumpr',m['TR'],0,.55,1.55,.30,-1,0,.03,.04,pw=6,pair=False)
    skid_plate(S,m,.45,.70,.08,m['CH'],fwd=-1,name='lift')
    plate_rear(S,m,.88)
    roof_rail(S,m,X_(3.90),X_(2.20),.60,m['TR'])
    suv_mirrors(S,m,m['TR'])
    handles_all(S,m,[X_(2.05),X_(3.05)],1.05,m['TR'])
    wipers(S,m)
def DS(L,pts):return sorted([(round(L/2-p[0],4),)+tuple(p[1:]) for p in pts])   # [(d depuis le nez, ...)] -> [(x, ...)]
def DR(L,rs):return [(round(L/2-b,4),round(L/2-a,4)) for a,b in rs]
def DX(L,ds):return [round(L/2-d,4) for d in ds]
def V2(L,W,**k):d=dict(L=L,W=W,cam=37,tz=.75);d.update(k);return d
SHARP=('sd','mv','x3','tg','dt','rr','rv')
def _rmp(v,a,b):
    t=min(1.,max(0.,(v-a)/(b-a)));return t
def hood_rc(d,u):
    """911 : ailes en tubes plus hautes que le capot, capot plat avec creux central rectangulaire devant le pare-brise"""
    A=_rmp(d,.04,.42)*(1-.5*_rmp(d,1.0,1.5))
    f=0. if u<.50 else (.085*math.sin(math.pi/2*_rmp(u,.50,.80)) if u<.80 else .085*(1-.5*_rmp(u,.80,1.)**1.6))
    r=-.018*_rmp(d,.74,.80)*(1-_rmp(d,1.40,1.46)) if u<.28 else 0.
    return VOL*A*f+r
def hood_sp(d,u):
    """A110 : nervure centrale en V qui s'élargit vers le pare-brise, galbes d'ailes au-dessus des phares"""
    A=_rmp(d,.04,.40)*(1-.6*_rmp(d,.9,1.33))
    f=0. if u<.56 else (.045*math.sin(math.pi/2*_rmp(u,.56,.78)) if u<.78 else .045*(1-.6*_rmp(u,.78,1.)**1.6))
    us=.13+.30*_rmp(d,.10,1.33);sp=.032*_rmp(d,.10,.30)*(1-_rmp(u,us,us+.06))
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
def hood_vv(d,u):
    """Volvo 240 : capot plat à plateau central surélevé de la largeur de la calandre"""
    return _rmp(d,.13,.20)*.024*(1-_rmp(u,.47,.51))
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
    if id=='cy':   # Porsche Cayenne Turbo GT Coupé (2021-2023) : peau continue passant par les points relevés en 3D (caméras de 9 photos reconstituées ensemble)
        L=4.942
        ctl=[  # points de la demi-section, du bas de caisse à l'axe : ([(d,y)],[(d,z)])
         ([(0,.80),(.3,.86),(.6,.885),(1.6,.90),(3.4,.90),(3.92,.915),(4.35,.895),(4.8,.82)],[(0,.30),(.3,.28),(.6,.28),(1.6,.285),(3.36,.30),(4.35,.312),(4.8,.318)]),
         ([(0,.885),(.1,.905),(.3,.93),(.6,.945),(1.5,.940),(1.75,.946),(2.6,.946),(3.25,.955),(3.45,.950),(3.92,.965),(4.35,.948),(4.6,.905),(4.8,.862)],[(0,.42),(.3,.45),(.6,.48),(1.45,.49),(1.72,.532),(2.6,.555),(3.25,.575),(3.5,.50),(4.35,.48),(4.8,.47)]),
         ([(0,.90),(.1,.92),(.3,.945),(.6,.96),(1.0,.965),(1.5,.960),(1.78,.931),(2.6,.926),(3.2,.936),(3.5,.968),(3.92,.98),(4.35,.96),(4.6,.918),(4.8,.868)],[(0,.55),(.1,.60),(.3,.67),(.6,.70),(1.0,.72),(1.5,.715),(1.78,.665),(2.6,.68),(3.2,.70),(3.5,.72),(4.35,.72),(4.8,.68)]),
         ([(0,.893),(.1,.915),(.3,.94),(.45,.945),(.7,.952),(1.0,.958),(1.6,.955),(2.6,.95),(3.4,.96),(3.92,.974),(4.2,.962),(4.47,.928),(4.8,.857)],[(0,.665),(.1,.73),(.3,.78),(.45,.80),(.7,.87),(1.0,.92),(1.6,.94),(3.92,.95),(4.47,.92),(4.8,.89)]),
         ([(0,.855),(.1,.875),(.3,.893),(.45,.895),(.7,.905),(1.0,.912),(1.5,.908),(1.9,.90),(2.6,.895),(3.2,.90),(3.6,.915),(3.92,.922),(4.2,.905),(4.47,.875),(4.8,.832)],
          [(0,.728),(.1,.80),(.3,.865),(.45,.90),(.7,.985),(1.0,1.025),(1.5,1.045),(1.9,1.08),(2.6,1.105),(3.2,1.11),(3.6,1.105),(3.92,1.09),(4.2,1.065),(4.47,1.055),(4.8,1.05)]),
         ([(0,.74),(.1,.79),(.3,.82),(.45,.825),(.7,.822),(1.0,.83),(1.47,.838),(1.6,.838),(1.9,.80),(2.27,.765),(2.6,.76),(3.2,.76),(3.6,.758),(3.9,.752),(4.1,.745),(4.3,.755),(4.47,.768),(4.7,.782),(4.8,.785)],
          [(0,.752),(.1,.838),(.3,.925),(.45,.968),(.7,1.040),(1.0,1.075),(1.47,1.098),(1.6,1.115),(1.9,1.225),(2.27,1.345),(2.6,1.36),(3.2,1.355),(3.6,1.32),(3.9,1.27),(4.1,1.225),(4.3,1.168),(4.47,1.135),(4.7,1.112),(4.8,1.108)]),
         ([(0,.60),(.1,.66),(.3,.70),(.7,.70),(1.0,.71),(1.47,.76),(1.6,.785),(1.9,.732),(2.27,.668),(2.6,.660),(3.0,.655),(3.67,.640),(4.1,.625),(4.3,.622),(4.47,.632),(4.7,.69),(4.8,.70)],
          [(0,.757),(.1,.853),(.3,.952),(.45,.997),(.7,1.052),(1.0,1.082),(1.47,1.112),(1.6,1.178),(1.9,1.338),(2.27,1.534),(2.6,1.562),(3.0,1.558),(3.67,1.487),(4.1,1.405),(4.3,1.315),(4.47,1.228),(4.7,1.140),(4.8,1.134)]),
         ([(0,.42),(.1,.46),(.7,.50),(1.47,.54),(1.6,.57),(1.9,.55),(2.27,.50),(3.0,.49),(4.1,.47),(4.8,.49)],
          [(0,.760),(.1,.864),(.3,.964),(.45,1.010),(.7,1.060),(1.0,1.092),(1.42,1.125),(1.6,1.222),(1.9,1.402),(2.27,1.590),(2.6,1.606),(3.0,1.603),(3.67,1.546),(4.1,1.463),(4.3,1.360),(4.5,1.240),(4.7,1.153),(4.8,1.145)]),
         ([(0,.22),(4.8,.25)],
          [(0,.762),(.1,.873),(.3,.971),(.45,1.017),(.7,1.065),(1.0,1.099),(1.42,1.135),(1.6,1.243),(1.9,1.430),(2.27,1.612),(2.6,1.630),(3.0,1.626),(3.67,1.568),(4.1,1.485),(4.3,1.380),(4.5,1.256),(4.7,1.158),(4.8,1.150)]),
         ([(0,0),(4.8,0)],
          [(0,.762),(.1,.875),(.3,.973),(.45,1.019),(.7,1.067),(1.0,1.102),(1.42,1.138),(1.6,1.248),(1.9,1.436),(2.27,1.617),(2.6,1.636),(3.0,1.632),(3.67,1.574),(4.1,1.491),(4.3,1.386),(4.5,1.261),(4.7,1.160),(4.8,1.151)])]
        skin=dict(ctl=ctl,kc=4,m=[2,2,2,2,2,2,2,2,2],ends=(0,4.8),fade=(.60,4.35),bot=[(0,.30),(.3,.28),(.6,.28),(1.6,.285),(3.36,.30),(4.35,.312),(4.8,.318)],crest=[(.24,.56),(.45,.502),(.64,.436),(1.16,.308),(1.44,.285)],crh=.007,
         Af=[(0,0),(.15,.010),(.26,.030),(.4,.055),(.5,.080),(.6,.113),(.7,.165),(.8,.240),(.87,.312),(.92,.39),(.96,.48)],
         Ar=[(0,0),(.2,.007),(.32,.02),(.436,.038),(.55,.064),(.65,.10),(.72,.142),(.80,.215),(.86,.29),(.92,.40),(.96,.50)],
         Bf=[(.26,.04),(.33,.02),(.40,.004),(.46,0),(.76,0),(1.2,0)],
         Br=[(.30,.09),(.34,.105),(.42,.132),(.50,.142),(.60,.134),(.70,.122),(.77,.125),(.82,.108),(.95,.082),(1.04,.060),(1.10,.034),(1.15,0),(1.3,0)],
         ds=[0,.03,.06,.10,.15,.21,.28,.36,.45,.53,1.49,1.54,1.60,1.68,1.80,1.95,2.10,2.20,2.28,2.36,2.48,2.65,2.85,3.05,3.25,3.42,4.38,4.44,4.50,4.56,4.62,4.67,4.71,4.75,4.78,4.80])
        return V2(L,1.995,col=(.10,.11,.12),cam=37,tz=.85,camh=1.75,exl=.06,exr=.05,archgx=.05,archgz=.06,noglass=True,rim='tgt',skin=skin,
         topx=DS(L,[(0,.76,0),(.10,.875,.04),(.30,.973,.2),(.7,1.067,.4),(1.42,1.138,.06),(2.2,1.59,.3),(2.6,1.636,.9),(3.1,1.63,.9),(3.67,1.574,.7),(4.1,1.491,.4),(4.5,1.261,.1),(4.7,1.16,.05),(4.85,1.13,.03),(4.942,.60,0)]),
         beltx=DS(L,[(0,.73),(.25,.85),(.5,.95),(1.0,1.05),(1.55,1.10),(2.1,1.155),(2.85,1.18),(3.55,1.18),(3.95,1.16),(4.3,1.12),(4.7,1.09),(4.942,1.0)]),
         botx=DS(L,[(0,.30),(.08,.28),(.4,.28),(1.6,.285),(3.36,.30),(4.3,.312),(4.6,.316),(4.942,.34)]),
         widx=DS(L,[(0,.64),(.06,.76),(.2,.86),(.45,.93),(.8,.962),(1.1,.965),(1.6,.958),(2.6,.952),(3.4,.962),(3.8,.975),(4.1,.975),(4.35,.955),(4.55,.915),(4.70,.84),(4.80,.75),(4.942,.42)]),
         seamsx=DX(L,[1.585]),seamsm=DX(L,[1.60,2.665,3.765]),sidex=DR(L,[(1.75,2.80),(2.86,3.92)]),screenx=DR(L,[(1.50,2.22),(4.05,4.50)]),ghx=(L/2-3.95,L/2-1.58),roofx=L/2-2.6,extras=[cy_x])
    if id=='rv':   # Bentley Bentayga : grand SUV de luxe, long capot, calandre matricielle, doubles phares ronds, ligne de hanche puissante
        L=5.125
        return V2(L,1.998,col=(.04,.16,.10),cam=37,tz=.95,camh=1.8,exl=.07,flare=.02,lipw=.022,
         topx=DS(L,[(0,.66,0),(.10,.96,.10),(.28,1.10,.12),(.65,1.165,.7),(1.60,1.24,.12),(2.48,1.68,.30),(2.85,1.742,.9),(3.9,1.72,.9),(4.75,1.62,.5),(4.92,1.58,.10),(5.07,1.20,.12),(5.10,1.08,.05),(5.125,.92,0)]),
         beltx=DS(L,[(0,1.08),(.6,1.165),(1.6,1.22),(2.6,1.22),(3.7,1.23),(4.4,1.26),(5.125,1.16)]),
         botx=DS(L,[(0,.42),(.15,.31),(.6,.31),(.95,.34),(4.1,.34),(4.6,.31),(5.0,.41),(5.125,.53)]),
         widx=DS(L,[(0,.90),(.3,.97),(1.0,.995),(2.2,.985),(3.6,.995),(4.25,.999),(4.9,.96),(5.125,.89)]),
         crx=DS(L,[(0,1.0),(1.6,1.05),(3.4,1.07),(4.3,1.13),(5.125,1.10)]),crd=DS(L,[(0,.008),(3.0,.010),(4.2,.026),(5.125,.012)]),
         roofw=.80,crown=.03,tuck=.045,shl=.04,tw=.38,endF=(.40,.86,.045,3.0),endR=(.24,.92,.035,3.4),hcam=-.03,hedge=.035,
         seamsx=DX(L,[1.65,2.78,3.85]),sidex=DR(L,[(1.70,2.73),(2.82,3.80),(3.88,4.62)]),screenx=DR(L,[(1.60,2.48),(4.92,5.07)]),ghx=(L/2-5.0,L/2-1.62),roofx=L/2-3.3,extras=[rv_x])
    if id=='tg':   # Skoda Kodiaq (2e génération) : grand SUV familial, calandre droite, arêtes vives, long pavillon
        L=4.758
        return V2(L,1.864,col=(.20,.30,.24),cam=37,tz=.85,camh=1.75,exl=.07,flare=.02,lipw=.022,
         topx=DS(L,[(0,.66,0),(.08,.92,.08),(.22,1.04,.12),(.55,1.08,.6),(1.30,1.15,.12),(2.12,1.60,.30),(2.45,1.645,.9),(3.6,1.645,.9),(4.36,1.60,.4),(4.50,1.555,.10),(4.70,1.17,.12),(4.73,1.08,.05),(4.758,.92,0)]),
         beltx=DS(L,[(0,1.0),(.5,1.08),(1.3,1.14),(2.3,1.15),(3.4,1.16),(4.3,1.17),(4.758,1.10)]),
         botx=DS(L,[(0,.40),(.15,.29),(.55,.29),(.9,.32),(3.9,.32),(4.3,.30),(4.68,.38),(4.758,.50)]),
         widx=DS(L,[(0,.84),(.3,.905),(.9,.925),(2.0,.925),(3.4,.932),(4.0,.93),(4.55,.90),(4.758,.84)]),
         crx=DS(L,[(0,.96),(1.3,1.02),(4.0,1.05),(4.758,1.05)]),crd=.018,lod=-.008,
         roofw=.84,crown=.025,tuck=.04,shl=.03,tw=.36,endF=(.32,.88,.035,3.4),endR=(.18,.94,.025,4.0),hcam=-.015,hedge=.025,
         seamsx=DX(L,[1.35,2.42,3.45]),sidex=DR(L,[(1.40,2.37),(2.47,3.40),(3.48,4.12)]),screenx=DR(L,[(1.30,2.12),(4.50,4.70)]),ghx=(L/2-4.65,L/2-1.32),roofx=L/2-3.0,extras=[tg_x])
    if id=='x3':   # BMW X5 M (F95) : grand SUV sportif, double haricot, épaulement marqué, vitre arrière à contre-coude
        L=4.938
        return V2(L,2.015,col=(.03,.13,.40),cam=37,tz=.85,camh=1.75,exl=.07,flare=.025,lipw=.022,
         topx=DS(L,[(0,.66,0),(.10,.90,.10),(.26,1.04,.12),(.6,1.10,.6),(1.35,1.20,.12),(2.20,1.68,.30),(2.55,1.735,.9),(3.4,1.735,.9),(4.30,1.67,.5),(4.52,1.62,.10),(4.84,1.24,.12),(4.90,1.12,.05),(4.938,.95,0)]),
         beltx=DS(L,[(0,1.02),(.5,1.11),(1.35,1.19),(2.4,1.20),(3.6,1.21),(4.4,1.22),(4.938,1.12)]),
         botx=DS(L,[(0,.40),(.15,.30),(.55,.30),(.9,.34),(4.0,.34),(4.45,.31),(4.85,.40),(4.938,.52)]),
         widx=DS(L,[(0,.90),(.3,.975),(.9,1.005),(2.0,.995),(3.4,1.005),(4.0,1.007),(4.7,.97),(4.938,.90)]),
         crx=DS(L,[(0,.98),(1.4,1.06),(4.0,1.10),(4.938,1.08)]),crd=.018,lod=-.012,
         roofw=.82,crown=.03,tuck=.05,shl=.04,tw=.36,endF=(.38,.86,.045,3.0),endR=(.24,.92,.035,3.4),blackpillars=True,hcam=-.02,hedge=.035,
         seamsx=DX(L,[1.40,2.48,3.55]),sidex=DR(L,[(1.45,2.43),(2.52,3.50),(3.58,4.28)]),screenx=DR(L,[(1.35,2.20),(4.52,4.84)]),ghx=(L/2-4.8,L/2-1.37),roofx=L/2-3.0,extras=[x3_x])
    if id=='rr':   # Range Rover (L460) : grand SUV de luxe, flancs lisses, vitrage affleurant, toit flottant, capot coquille
        L=5.052
        return V2(L,2.0,col=(.45,.42,.36),cam=37,tz=.95,camh=1.8,exl=.07,flare=.015,lipw=.02,
         topx=DS(L,[(0,.74,0),(.06,1.05,.08),(.20,1.16,.12),(.5,1.19,.6),(1.40,1.25,.12),(2.30,1.81,.30),(2.7,1.86,.9),(4.3,1.86,.9),(4.80,1.835,.4),(4.90,1.80,.08),(5.0,1.35,.10),(5.03,1.20,.05),(5.052,1.0,0)]),
         beltx=DS(L,[(0,1.12),(.4,1.19),(1.4,1.25),(2.5,1.26),(3.6,1.265),(4.6,1.27),(5.052,1.20)]),
         botx=DS(L,[(0,.46),(.12,.36),(.55,.36),(.95,.39),(4.1,.39),(4.6,.36),(4.95,.44),(5.052,.56)]),
         widx=DS(L,[(0,.92),(.25,.975),(.9,1.0),(2.2,.995),(3.6,1.0),(4.4,.998),(4.9,.97),(5.052,.92)]),
         roofw=.82,crown=.025,tuck=.035,shl=.02,tw=.38,endF=(.34,.88,.035,3.4),endR=(.16,.95,.02,4.2),hcam=-.012,hedge=.02,blackpillars=True,
         seamsx=DX(L,[1.45,2.65,3.75]),sidex=DR(L,[(1.50,2.60),(2.70,3.70),(3.80,4.70)]),screenx=DR(L,[(1.40,2.30),(4.90,5.0)]),ghx=(L/2-4.95,L/2-1.42),roofx=L/2-3.3,extras=[rr_x])
    if id=='dt':   # Dacia Duster (3e génération) : SUV compact robuste, capot haut et plat, protections noires épaisses
        L=4.343
        return V2(L,1.813,col=(.33,.38,.30),cam=37,tz=.85,camh=1.75,exl=.07,flare=.02,lipw=.022,
         topx=DS(L,[(0,.72,0),(.06,.98,.06),(.18,1.06,.10),(.5,1.085,.6),(1.22,1.14,.12),(2.0,1.57,.25),(2.3,1.615,.9),(3.5,1.62,.9),(3.98,1.595,.3),(4.08,1.56,.08),(4.26,1.18,.10),(4.31,1.08,.05),(4.343,.95,0)]),
         beltx=DS(L,[(0,1.03),(.5,1.085),(1.25,1.11),(2.2,1.12),(3.3,1.13),(4.343,1.10)]),
         botx=DS(L,[(0,.44),(.15,.32),(.5,.31),(.85,.34),(3.5,.34),(3.85,.31),(4.2,.37),(4.343,.50)]),
         widx=DS(L,[(0,.82),(.25,.88),(.85,.906),(1.8,.905),(3.0,.906),(3.7,.905),(4.15,.88),(4.343,.82)]),
         crx=DS(L,[(0,.98),(1.2,1.0),(4.343,1.02)]),crd=.008,
         roofw=.85,crown=.02,tuck=.04,shl=.025,tw=.36,endF=(.30,.89,.03,3.6),endR=(.16,.94,.025,4.2),hcam=-.01,hedge=.025,
         seamsx=DX(L,[1.28,2.26,3.20]),sidex=DR(L,[(1.33,2.22),(2.30,3.15),(3.22,3.90)]),screenx=DR(L,[(1.22,2.0),(4.08,4.26)]),ghx=(L/2-4.2,L/2-1.25),roofx=L/2-2.8,extras=[dt_x])
    if id=='rc':   # Porsche 911 Carrera (992) : moteur arrière, ailes avant plus hautes que le capot, pavillon en goutte, hanches larges
        L=4.519
        return V2(L,1.852,col=(.62,.04,.03),cam=36,tz=.62,flare=.03,lipw=.024,exl=.07,
         topx=DS(L,[(0,.42,0),(.06,.53,.05),(.22,.62,.12),(.50,.69,.4),(1.0,.775,.45),(1.44,.855,.10),(2.10,1.255,.30),(2.46,1.298,.9),(3.05,1.245,.9),(3.40,1.15,.8),(3.70,1.05,.8),(4.0,.93,.6),(4.30,.82,.3),(4.46,.775,.05),(4.519,.60,0)]),
         beltx=DS(L,[(0,.66),(.30,.77),(1.0,.83),(1.45,.86),(2.4,.875),(3.2,.90),(3.7,.90),(4.1,.84),(4.519,.74)]),
         botx=DS(L,[(0,.26),(.12,.16),(.5,.13),(4.0,.15),(4.38,.24),(4.519,.32)]),
         widx=DS(L,[(0,.70),(.25,.84),(.95,.905),(1.6,.875),(2.5,.87),(3.25,.92),(3.75,.926),(4.25,.90),(4.519,.80)]),
         shl=DS(L,[(0,.03),(.9,.05),(1.6,.035),(2.6,.04),(3.3,.07),(3.9,.09),(4.519,.05)]),
         dsill=DS(L,[(0,.03),(1.4,.05),(2.2,.07),(3.0,.11),(3.6,.17),(4.1,.20),(4.519,.10)]),
         roofw=DS(L,[(0,.70),(1.4,.70),(2.4,.64),(3.4,.56),(4.519,.50)]),
         hcam=DS(L,[(0,-.01),(1.5,-.02),(2.9,.02),(3.6,.10),(4.2,.13),(4.519,.10)]),
         crown=.06,tuck=.08,endF=(.45,.78,.05,2.4),endR=(.35,.84,.05,2.8),hedge=.02,
         seamsx=DX(L,[1.52,2.78]),sidex=DR(L,[(1.58,3.45)]),screenx=DR(L,[(1.44,2.10),(3.05,3.85)]),ghx=(L/2-3.9,L/2-1.46),roofx=L/2-2.6,gh0=.04,gh1=.30,
         hoodu=[.90,.80,.70,.60,.52,.50,.48,.40,.29,.27,.14,0.],hoodf=hood_rc,extras=[rc_x])
    if id=='sd':   # Dodge Challenger SRT Hellcat : muscle car, capot long et plat à bossage, calandre pleine largeur, ceinture haute
        L=5.027
        return V2(L,1.923,col=(.26,.07,.36),cam=36,tz=.68,flare=.025,lipw=.022,exl=.07,
         topx=DS(L,[(0,.64,0),(.04,.84,.05),(.8,.875,.8),(1.80,1.0,.10),(2.62,1.41,.25),(2.85,1.45,.6),(3.45,1.445,.5),(4.15,1.06,.12),(4.55,1.03,.6),(4.95,1.02,.06),(5.027,.82,0)]),
         beltx=DS(L,[(0,.82),(.3,.86),(1.8,.97),(2.8,.99),(3.6,1.02),(4.2,1.04),(5.027,.98)]),
         botx=DS(L,[(0,.26),(.12,.15),(.6,.14),(4.6,.16),(4.95,.28),(5.027,.40)]),
         widx=DS(L,[(0,.90),(.2,.935),(1.0,.955),(2.0,.945),(3.2,.955),(3.95,.961),(4.6,.95),(5.027,.90)]),
         crx=DS(L,[(0,.78),(1.5,.85),(3.6,.90),(5.027,.92)]),crd=.01,lod=-.008,
         bulge=DS(L,[(0,0),(.22,0),(.5,.03),(1.5,.035),(1.78,0),(5.027,0)]),
         roofw=.78,crown=.03,tuck=.05,shl=.03,endF=(.15,.94,.02,5.0),endR=(.15,.95,.02,5.0),hcam=.015,hedge=.02,
         seamsx=DX(L,[1.85,3.15]),sidex=DR(L,[(1.90,3.05),(3.10,3.75)]),screenx=DR(L,[(1.80,2.62),(3.50,4.15)]),ghx=(L/2-4.1,L/2-1.82),roofx=L/2-3.1,extras=[sd_x])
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
    if id=='x4':   # Toyota Land Cruiser 70 (LC76, 2023) : break tôlé carré, capot à bossage, phares ronds, élargisseurs, portes arrière battantes
        L=4.91
        return V2(L,1.87,col=(.86,.86,.84),cam=37,tz=1.0,camh=1.9,flare=.02,lipw=.022,
         topx=DS(L,[(0,1.12,0),(.07,1.29,.05),(.30,1.325,.3),(1.30,1.375,.12),(1.36,1.39,.05),(1.84,1.90,.10),(2.0,1.935,.3),(4.70,1.945,.3),(4.84,1.925,.06),(4.91,1.36,0)]),
         beltx=DS(L,[(0,1.30),(1.36,1.34),(2.6,1.35),(4.91,1.36)]),
         botx=DS(L,[(0,.64),(.12,.54),(.5,.48),(4.4,.48),(4.8,.54),(4.91,.64)]),
         widx=DS(L,[(0,.85),(.12,.89),(.8,.895),(2.5,.89),(4.2,.895),(4.8,.89),(4.91,.86)]),
         bulge=DS(L,[(0,0),(.22,0),(.40,.03),(1.12,.03),(1.30,0),(4.91,0)]),
         roofw=.90,crown=.012,tuck=.025,shl=.015,tw=.3,rwid=.05,endF=(.12,.95,.025,4.2),endR=(.10,.96,.02,4.4),hcam=.012,hedge=.03,
         seamsx=DX(L,[1.40,2.48,3.35]),sidex=DR(L,[(1.48,2.42),(2.54,3.30),(3.42,4.78)]),screenx=DR(L,[(1.36,1.84),(4.84,4.91)]),ghx=(L/2-4.86,L/2-1.38),roofx=L/2-3.2,extras=[x4_x])
    if id=='jp':   # Jeep Wrangler Rubicon 2 portes (JL) : calandre à 7 fentes, ailes avant détachées, gros élargisseurs, charnières apparentes, roue sur le hayon
        L=4.334
        return V2(L,1.894,col=(.70,.10,.06),cam=38,tz=.95,camh=1.8,loftL=4.05,loftX=.142,
         topx=DS(L,[(0,1.16,0),(.06,1.27,.02),(.30,1.30,.3),(1.22,1.345,.10),(1.30,1.36,.04),(1.62,1.815,.08),(1.75,1.84,.2),(3.95,1.845,.2),(4.02,1.82,.05),(4.05,1.30,0)]),
         beltx=DS(L,[(0,1.24),(1.3,1.27),(4.05,1.28)]),
         botx=DS(L,[(0,.70),(.10,.60),(.45,.50),(3.6,.50),(3.95,.58),(4.05,.64)]),
         widx=DS(L,[(0,.84),(.10,.88),(.6,.885),(2.0,.885),(3.5,.885),(3.95,.88),(4.05,.86)]),
         roofw=.93,crown=.012,tuck=.025,shl=.015,tw=.3,rwid=.05,endF=(.07,.97,.012,5.0),endR=(.08,.97,.015,4.8),hcam=.004,hedge=.015,
         seamsx=DX(L,[1.30,2.42]),sidex=DR(L,[(1.36,2.36),(2.50,3.92)]),screenx=DR(L,[(1.30,1.62),(4.02,4.05)]),ghx=(L/2-4.0,L/2-1.32),roofx=L/2-2.7,extras=[jp_x])
    if id=='rd':   # Land Rover Defender 110 (L663) : caisse arrondie haute, capot court et plat, vitres alpines, habillages noirs, roue sur la porte arrière
        L=5.018
        return V2(L,1.996,col=(.36,.42,.38),cam=37,tz=1.0,camh=1.9,loftL=4.758,loftX=.13,flare=.02,lipw=.022,
         topx=DS(L,[(0,1.00,0),(.08,1.14,.06),(.25,1.17,.3),(1.28,1.25,.15),(1.34,1.27,.05),(1.90,1.92,.12),(2.10,1.965,.3),(4.55,1.965,.3),(4.70,1.93,.08),(4.758,1.40,0)]),
         beltx=DS(L,[(0,1.20),(1.34,1.30),(2.5,1.32),(4.758,1.34)]),
         botx=DS(L,[(0,.62),(.15,.50),(.55,.44),(4.2,.44),(4.6,.52),(4.758,.62)]),
         widx=DS(L,[(0,.90),(.15,.955),(.7,.97),(2.5,.965),(4.0,.97),(4.6,.96),(4.758,.92)]),
         roofw=.90,crown=.015,tuck=.03,shl=.02,tw=.32,rwid=.03,endF=(.14,.955,.02,4.4),endR=(.12,.96,.02,4.4),hcam=.004,hedge=.025,blackpillars=True,
         seamsx=DX(L,[1.40,2.55,3.55]),sidex=DR(L,[(1.48,2.50),(2.62,3.50),(3.62,4.40)]),screenx=DR(L,[(1.34,1.90),(4.70,4.758)]),ghx=(L/2-4.70,L/2-1.36),roofx=L/2-3.0,extras=[rd_x])
    if id=='pk':   # Toyota Hilux double cabine : grande calandre trapèze, phares fins, capot à bossage, benne
        L=5.325
        return V2(L,1.855,col=(.78,.78,.76),cam=36,tz=.95,camh=1.9,loftL=3.15,loftX=1.0875,flare=.02,lipw=.022,
         topx=DS(L,[(0,.95,0),(.10,1.15,.08),(.40,1.20,.4),(1.28,1.28,.12),(1.34,1.30,.05),(1.98,1.78,.15),(2.20,1.815,.4),(2.95,1.81,.3),(3.08,1.79,.06),(3.15,1.30,0)]),
         beltx=DS(L,[(0,1.16),(1.34,1.27),(2.4,1.29),(3.15,1.30)]),
         botx=DS(L,[(0,.56),(.15,.50),(.5,.46),(3.15,.46)]),
         widx=DS(L,[(0,.84),(.20,.895),(.9,.915),(2.0,.91),(3.15,.905)]),
         crx=DS(L,[(0,1.02),(1.3,1.06),(3.15,1.08)]),crd=.008,
         bulge=DS(L,[(0,0),(.30,0),(.50,.02),(1.10,.02),(1.28,0),(3.15,0)]),
         roofw=.86,crown=.02,tuck=.03,shl=.02,tw=.3,endF=(.25,.92,.04,3.4),endR=(.06,.97,.01,4.0),hcam=.02,hedge=.03,blackpillars=True,
         seamsx=DX(L,[1.38,2.36]),sidex=DR(L,[(1.45,2.30),(2.42,3.02)]),screenx=DR(L,[(1.34,1.98),(3.08,3.15)]),ghx=(L/2-3.10,L/2-1.36),roofx=L/2-2.5,extras=[pk_x])
    if id=='tr':   # camion cabine avancée avec caisse
        return V2(6.8,2.4,col=(.85,.84,.8),cam=36,tz=1.5,camh=2.6,loftL=1.95,loftX=6.8/2-.975,
         topx=[(1.45,2.30,0),(1.51,2.88,.10),(3.02,2.93,.20),(3.31,1.56,.08),(3.40,1.30,0)],
         beltx=[(1.45,1.62),(3.4,1.58)],
         botx=[(1.45,.80),(1.55,.76),(3.3,.75),(3.4,.80)],
         widx=[(1.45,1.16),(1.6,1.19),(2.4,1.2),(3.2,1.19),(3.4,1.14)],
         roofw=.94,crown=.04,tuck=.03,shl=.02,tw=.3,endF=(.22,.93,.04,3.8),endR=(.08,.97,.02),blackbot=True,gdepth_in=.01,
         seamsx=[2.30],sidex=[(1.70,2.22),(2.38,3.12)],screenx=[(3.05,3.31)],ghx=(1.55,3.3),roofx=2.0,hedge=.03,extras=[tr_x])
    if id=='dp':   # camion benne cabine avancée
        return V2(7.2,2.45,col=(.85,.5,.05),cam=36,tz=1.5,camh=2.6,loftL=2.05,loftX=7.2/2-1.025,
         topx=[(1.55,2.35,0),(1.61,2.93,.10),(3.19,2.99,.20),(3.50,1.62,.08),(3.60,1.35,0)],
         beltx=[(1.55,1.68),(3.6,1.64)],
         botx=[(1.55,.85),(1.65,.80),(3.5,.80),(3.6,.85)],
         widx=[(1.55,1.19),(1.7,1.22),(2.5,1.225),(3.4,1.22),(3.6,1.17)],
         roofw=.94,crown=.04,tuck=.03,shl=.02,tw=.3,endF=(.22,.93,.04,3.8),endR=(.08,.97,.02),gdepth_in=.01,
         seamsx=[2.4725],sidex=[(1.80,2.41),(2.53,3.27)],screenx=[(3.22,3.51)],ghx=(1.6,3.5),roofx=2.45,hedge=.03,extras=[dp_x])
    if id=='tw':   # dépanneuse à capot
        return V2(6.6,2.4,col=(.9,.9,.88),cam=34,tz=1.4,camh=2.5,loftL=2.9,loftX=6.6/2-1.45,
         topx=[(.40,2.30,0),(.47,2.58,.08),(1.25,2.62,.16),(1.72,1.74,.12),(3.15,1.66,.06),(3.30,1.30,0)],
         beltx=[(.4,1.66),(1.7,1.66),(3.3,1.6)],
         botx=[(.4,.82),(.55,.78),(3.15,.78),(3.3,.82)],
         widx=[(.4,1.14),(.6,1.17),(1.7,1.18),(2.5,1.19),(3.1,1.16),(3.3,1.08)],
         roofw=.92,crown=.04,tuck=.03,shl=.02,tw=.3,endF=(.22,.93,.04,3.8),endR=(.08,.97,.02),
         seamsx=[1.27],sidex=[(.58,1.22)],screenx=[(1.25,1.72)],ghx=(.45,1.7),roofx=.98,hedge=.035,hcam=.02,extras=[tw_x])
    if id=='bs':   # autocar
        return V2(8.4,2.45,col=(.85,.68,.08),cam=32,tz=1.5,camh=2.6,
         topx=[(-4.20,2.55,0),(-4.15,3.05,.10),(-3.85,3.14,.25),(3.65,3.14,.25),(3.92,3.08,.20),(4.13,1.5,.10),(4.20,.95,0)],
         beltx=[(-4.2,1.55),(0,1.52),(4.2,1.5)],
         botx=[(-4.2,.60),(-4.1,.50),(-3.9,.47),(3.9,.47),(4.1,.50),(4.2,.58)],
         widx=[(-4.2,1.18),(-4.0,1.22),(0,1.225),(4.0,1.22),(4.2,1.18)],
         roofw=.96,crown=.04,tuck=.04,shl=.03,tw=.3,endF=(.30,.94,.05,3.8),endR=(.24,.95,.04,3.8),gtop=1.05,
         seamsx=[],sidex=[(-3.86+.882*i,-3.86+.882*i+.76) for i in range(8)],screenx=[(-4.2,-4.1),(3.90,4.13)],ghx=(-4.15,4.1),roofx=1.01,hedge=.03,extras=[bs_x])
    if id=='mv':   # Ford Mustang GT (S650) : nez de requin, capot long à ouïes, fastback, hanches arrière marquées
        L=4.811
        return V2(L,1.916,col=(.02,.28,.68),cam=36,tz=.66,flare=.025,lipw=.022,exl=.07,
         topx=DS(L,[(0,.70,0),(.05,.80,.06),(.8,.86,.7),(1.78,.98,.10),(2.55,1.35,.25),(2.85,1.397,.7),(3.4,1.33,.8),(3.9,1.17,.6),(4.30,1.05,.2),(4.65,1.02,.4),(4.76,1.025,.05),(4.811,.84,0)]),
         beltx=DS(L,[(0,.80),(.4,.86),(1.8,.95),(2.6,.97),(3.4,1.0),(4.1,1.02),(4.811,.97)]),
         botx=DS(L,[(0,.40),(.10,.16),(.6,.14),(4.4,.16),(4.75,.27),(4.811,.38)]),
         widx=DS(L,[(0,.84),(.25,.91),(.95,.95),(2.0,.94),(3.3,.955),(3.9,.958),(4.5,.93),(4.811,.86)]),
         crx=DS(L,[(0,.78),(1.6,.84),(3.2,.88),(4.811,.92)]),crd=.012,
         bulge=DS(L,[(0,0),(.2,0),(.45,.025),(1.4,.03),(1.7,0),(4.811,0)]),
         roofw=.76,crown=.035,tuck=.055,shl=.035,endF=(.25,.88,.03,3.4),endR=(.20,.92,.03,3.8),hcam=.015,hedge=.025,
         seamsx=DX(L,[1.82,3.12]),sidex=DR(L,[(1.86,3.05),(3.12,3.62)]),screenx=DR(L,[(1.78,2.55),(3.15,4.30)]),ghx=(L/2-4.25,L/2-1.80),roofx=L/2-2.9,extras=[mv_x])
    if id=='ml':   # Mercedes-Benz Classe G (G 63) : boîte à flancs plats, clignotants sur les ailes, calandre à barreaux verticaux, élargisseurs, sorties latérales
        L=4.873
        return V2(L,1.984,col=(.08,.08,.09),cam=37,tz=1.0,camh=1.9,loftL=4.62,loftX=.1265,flare=.025,lipw=.022,
         topx=DS(L,[(0,1.05,0),(.06,1.18,.04),(.15,1.22,.08),(1.30,1.30,.10),(1.36,1.32,.04),(1.72,1.93,.08),(1.85,1.96,.2),(4.52,1.965,.2),(4.58,1.94,.04),(4.62,1.40,0)]),
         beltx=DS(L,[(0,1.22),(1.36,1.33),(4.62,1.36)]),
         botx=DS(L,[(0,.64),(.12,.56),(.5,.50),(4.1,.50),(4.5,.56),(4.62,.62)]),
         widx=DS(L,[(0,.88),(.10,.915),(.5,.92),(2.5,.92),(4.4,.92),(4.62,.90)]),
         roofw=.95,crown=.008,tuck=.012,shl=.01,tw=.3,rwid=.05,endF=(.08,.97,.015,5.0),endR=(.08,.97,.015,5.0),hcam=.008,hedge=.02,
         seamsx=DX(L,[1.40,2.50,3.42]),sidex=DR(L,[(1.46,2.44),(2.56,3.38),(3.48,4.50)]),screenx=DR(L,[(1.36,1.72),(4.58,4.62)]),ghx=(L/2-4.56,L/2-1.38),roofx=L/2-3.0,extras=[ml_x])
    if id=='ct':   # camion-citerne à cabine avancée
        return V2(7.0,2.45,col=(.75,.08,.06),cam=36,tz=1.5,camh=2.6,loftL=1.95,loftX=7.0/2-.975,
         topx=[(1.55,2.30,0),(1.61,2.88,.10),(3.12,2.93,.20),(3.41,1.56,.08),(3.50,1.30,0)],
         beltx=[(1.55,1.62),(3.5,1.58)],
         botx=[(1.55,.80),(1.65,.76),(3.4,.75),(3.5,.80)],
         widx=[(1.55,1.18),(1.7,1.21),(2.5,1.22),(3.3,1.21),(3.5,1.16)],
         roofw=.94,crown=.04,tuck=.03,shl=.02,tw=.3,endF=(.22,.93,.04,3.8),endR=(.08,.97,.02),blackbot=True,gdepth_in=.01,
         seamsx=[2.40],sidex=[(1.80,2.32),(2.48,3.22)],screenx=[(3.15,3.41)],ghx=(1.65,3.4),roofx=2.1,hedge=.03,extras=[ct_x])
    if id=='sp':   # Alpine A110 : berlinette à moteur central, capot plongeant, pavillon bombé, flancs creusés
        L=4.18
        return V2(L,1.798,col=(.03,.14,.48),cam=36,tz=.58,flare=.028,lipw=.022,exl=.07,
         topx=DS(L,[(0,.40,0),(.06,.50,.05),(.22,.585,.12),(.50,.665,.5),(.95,.76,.4),(1.30,.835,.10),(1.98,1.195,.3),(2.28,1.252,.9),(2.75,1.225,.9),(3.25,1.10,.7),(3.70,.95,.6),(4.0,.86,.2),(4.13,.81,.05),(4.18,.62,0)]),
         beltx=DS(L,[(0,.62),(.35,.725),(1.0,.79),(1.4,.84),(2.2,.86),(2.9,.88),(3.6,.90),(4.18,.82)]),
         botx=DS(L,[(0,.25),(.12,.15),(.5,.135),(3.8,.15),(4.08,.24),(4.18,.32)]),
         widx=DS(L,[(0,.66),(.3,.83),(.86,.885),(1.5,.87),(2.3,.862),(3.2,.895),(3.7,.899),(4.0,.87),(4.18,.78)]),
         shl=DS(L,[(0,.03),(.85,.055),(1.5,.04),(2.4,.04),(3.2,.075),(3.8,.08),(4.18,.05)]),
         dsill=DS(L,[(0,.03),(1.3,.05),(2.0,.07),(2.8,.10),(3.4,.15),(3.9,.18),(4.18,.10)]),
         roofw=DS(L,[(0,.70),(1.3,.70),(2.3,.64),(3.3,.55),(4.18,.50)]),
         lod=DS(L,[(0,0),(1.15,0),(1.5,-.026),(2.6,-.032),(3.1,0),(4.18,0)]),crd=DS(L,[(0,0),(1.15,0),(1.5,-.01),(2.6,-.012),(3.1,0),(4.18,0)]),
         hcam=DS(L,[(0,0),(1.3,-.01),(2.8,.02),(3.4,.08),(4.0,.11),(4.18,.09)]),
         crown=.05,tuck=.07,endF=(.50,.74,.05,2.2),endR=(.38,.80,.05,2.6),hedge=.02,
         seamsx=DX(L,[1.38,2.52]),sidex=DR(L,[(1.43,2.52),(2.60,3.0)]),screenx=DR(L,[(1.30,1.98),(2.85,3.60)]),ghx=(L/2-3.6,L/2-1.32),roofx=L/2-2.3,
         hoodu=[.90,.78,.68,.60,.56,.50,.42,.34,.26,.18,.09,0.],hoodf=hood_sp,extras=[sp_x])
    if id=='mk':   # Ford Bronco 4 portes : calandre noire pleine largeur avec phares ronds, ailes à repères, gros élargisseurs, roue sur le hayon
        L=4.811
        return V2(L,1.928,col=(.10,.30,.55),cam=37,tz=1.0,camh=1.9,loftL=4.55,loftX=.1305,flare=.02,lipw=.022,
         topx=DS(L,[(0,1.14,0),(.05,1.25,.02),(.25,1.27,.3),(1.28,1.31,.10),(1.33,1.32,.04),(1.72,1.83,.10),(1.85,1.855,.25),(4.45,1.86,.25),(4.52,1.84,.05),(4.55,1.35,0)]),
         beltx=DS(L,[(0,1.24),(1.33,1.31),(4.55,1.34)]),
         botx=DS(L,[(0,.66),(.12,.56),(.5,.48),(4.1,.48),(4.45,.56),(4.55,.62)]),
         widx=DS(L,[(0,.86),(.10,.90),(.6,.905),(2.3,.90),(3.8,.905),(4.4,.90),(4.55,.875)]),
         crx=DS(L,[(0,1.10),(4.55,1.12)]),crd=.006,
         roofw=.92,crown=.012,tuck=.02,shl=.015,tw=.3,rwid=.04,endF=(.08,.97,.014,5.0),endR=(.08,.97,.015,4.8),hcam=.004,hedge=.015,blackpillars=True,
         seamsx=DX(L,[1.36,2.42,3.35]),sidex=DR(L,[(1.42,2.36),(2.48,3.30),(3.40,4.45)]),screenx=DR(L,[(1.33,1.72),(4.52,4.55)]),ghx=(L/2-4.48,L/2-1.35),roofx=L/2-2.9,extras=[mk_x])
    if id=='mx':   # bétonnière à cabine avancée
        return V2(7.2,2.45,col=(.95,.95,.92),cam=36,tz=1.5,camh=2.6,loftL=2.05,loftX=7.2/2-1.025,
         topx=[(1.55,2.35,0),(1.61,2.93,.10),(3.19,2.99,.20),(3.50,1.62,.08),(3.60,1.35,0)],
         beltx=[(1.55,1.68),(3.6,1.64)],
         botx=[(1.55,.85),(1.65,.80),(3.5,.80),(3.6,.85)],
         widx=[(1.55,1.19),(1.7,1.22),(2.5,1.225),(3.4,1.22),(3.6,1.17)],
         roofw=.94,crown=.04,tuck=.03,shl=.02,tw=.3,endF=(.22,.93,.04,3.8),endR=(.08,.97,.02),gdepth_in=.01,
         seamsx=[2.4725],sidex=[(1.80,2.41),(2.53,3.27)],screenx=[(3.22,3.51)],ghx=(1.6,3.5),roofx=2.45,hedge=.03,extras=[mx_x])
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
    bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.normal_update();bm.verts.ensure_lookup_table();sk=bm.verts.layers.float_vector.get('skn')
    if sk:
        for v in bm.verts:
            if v[sk].length>.5:v.normal=v[sk]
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
                g='paint' if mn=='paint' else 'glass' if mn=='glass' else 'btrim'
                G('def',g,g).add(*subset(P,N,UV,T,sel))
            continue
        lamp=base in('lamp','hl','tl','rlamp') and mats[0] in('lamp','tail')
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
        for names,k,pr in PARTS:
            if base in names:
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
    wr,ww,wy=S['wr'],S['ww'],S['wy'];seg=20
    for ax in S['axles']:
        for sd in(1,-1):
            ang=np.linspace(0,2*math.pi,seg,endpoint=False);ring=[]
            for xo in(-ww/2,ww/2):ring.append(np.stack([np.full(seg,sd*wy+xo),wr+.01+np.sin(ang)*wr,ax+np.cos(ang)*wr],1))
            Pw=np.concatenate(ring+[np.array([[sd*wy-ww/2,wr,ax],[sd*wy+ww/2,wr,ax]])]);t=[]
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
    if vid=='bs':xd=L/2-1.7
    yb,yt=bot(um),belt(um)
    eng=[0,belt(.92)+.05,L/2-.85] if not cabover else [0,S['wr']*2+.45,L/2-.9]
    if vid=='bs':eng=[0,belt(.5)-.2,-L/2+1.1]
    ex=S['exh'];exh=[ex[1],ex[2],ex[0]]
    meta=dict(id=vid,L=L,W=W,wx=round(S['wy'],4),axles=S['axles'],roof=roof,cab=cab,hood=hood,fz=round(fz-.04,3),door=[xd,(yb+yt)/2,min((yt-yb)*.42,.45)],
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
    for xa in S['axles']:
        for sd in(1,-1):wheel(xa,sd*S['wy'],S['wr'],S['ww'],sd,TM,RM,DK)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    def tree(o):
        me=o.evaluated_get(dg).to_mesh();mw=o.matrix_world;V=[tuple(mw@v.co) for v in me.vertices];Fs=[tuple(p.vertices) for p in me.polygons];o.evaluated_get(dg).to_mesh_clear()
        return BVHTree.FromPolygons(V,Fs)
    tyres=[o for o in bpy.context.scene.objects if o.name.split('.')[0]=='tyre'];tot=0;det=[]
    for t in tyres:
        bt=tree(t);c=t.data.vertices[0].co
        for o in cand:
            n=len(tree(o).overlap(bt))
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
