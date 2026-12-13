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
        s.tuck=g('tuck',.06);s.shl=g('shl',.035);s.tw=g('tw',.42);s.crown=g('crown',.04);s.roofw=g('roofw',.82);s.dsill=g('dsill',.03);s.bow=g('bow',.012)
        s.rwid=g('rwid',.075);s.gh0=g('gh0',.11);s.gh1=g('gh1',.20);s.ch=g('ch',.014);s.lipw=g('lipw',.018);s.flare=g('flare',.012);s.gdepth=g('gdepth',.007);s.ge=g('ge',.006)
        cm=g('hcam',.045);s.camf=(pchip(cm) if isinstance(cm,list) else (lambda x:cm))
        s.hedge=g('hedge',-1.);s.endF=g('endF',(.35,.72,.04));s.endR=g('endR',(.35,.72,.04));s.ddF=s.endF[2];s.ddR=s.endR[2]
        s.x0=s.xa+s.ddR;s.x1=s.xb-s.ddF
        s.arches=S.get('arches',[]);s.inner=S.get('inner',.6);s.seams=S.get('seamsx',[]);s.nt=g('nsub',0)
        mid=(s.x0+s.x1)/2;s.wcab=g('wcab',float(s.wid(S.get('roofx',mid))))
        s.sidex=S.get('sidex',[]);s.screenx=S.get('screenx',[]);s.gtop=S.get('gtop',9.);s.vinyl=S.get('vinyl')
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
        side=any(a<=x<=b for a,b in s.sidex);scr=any(a<=x<=b for a,b in s.screenx);return side,scr
    # --- demi-section (y,z) du bas au centre du toit, 14 points
    def half(s,x):
        zb=float(s.bot(x));zt=float(s.top(x));w=float(s.wid(x));cam=float(s.camf(x));ks=s.ks(x);gv=s.groove(x);g=s.gblend(x)
        zsg=float(s.belt(x));zsh=min(zsg,zt-cam-.035);zs=max(zsh+(zsg-zsh)*g,zb+.2);T=s.tuck;Sh=s.shl;tw=s.tw
        ha=s.arch_h(x);za=zb+ha;ch=s.ch;gd=s.gdepth*gv
        def yf(z):
            t=min(max((z-zb)/(zs-zb),0.),1.)
            return w-T*(1-t/tw)**2.2 if t<tw else w-Sh*((t-tw)/(1-tw))**1.8
        af=float(sstep(ha/.06))*s.flare
        zl=za+ch;z5=zl+(zs-zl)*.34;z6=zl+(zs-zl)*.68
        y4=yf(zl)+af;lipy=y4-s.lipw;inner=min(s.inner,.75*lipy)
        P=[(0.,zb),(inner,zb),(inner,za),(lipy,za),(y4,zl),(yf(z5)+af*.4-gd,z5),(yf(z6)+af*.08-gd,z6),(yf(zs)-gd*.4,zs)]
        ysh=yf(zs);cr=s.crown
        # gabarit hayon/toit (g=1)
        ysill=ysh-s.dsill;yr=min(s.roofw*min(w,s.wcab),ysill-.06);zr=max(zt-cr-.012,zs+.02)
        ug=[(ysill,zs+.008),((ysill+yr)/2+s.bow,(zs+zr)/2),(yr,zr),(yr-s.rwid,zt-cr*((yr-s.rwid)/yr)**2),(yr*.5,zt-cr*.25),(0.,zt)]
        # gabarit capot / coffre (g=0)
        yh=ysh-.012;zhs=zt-cam
        f1=.9 if s.hedge<0 else min(.985,max(.74,1-s.hedge/max(yh,.1)))
        uh=[(ysh-.012,zs+.35*max(zhs-zs,.01)),(yh*f1,zt-cam*f1*f1),(yh*.68,zt-cam*.46),(yh*.46,zt-cam*.21),(yh*.23,zt-cam*.05),(0.,zt)]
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
                else:mm=1 if (scr and g>.35) else 0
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
def wheel(x,y,r,wd,side,TM,RM,dark,rk=.6):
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
    bpy.ops.mesh.primitive_circle_add(vertices=40,radius=r0*1.0,fill_type='NGON',location=(x,y+side*(wd/2-.035),r),rotation=(-side*math.pi/2,0,0));d=bpy.context.object
    me=d.data;uvl=me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            co=me.vertices[me.loops[li].vertex_index].co;uvl.data[li].uv=(co.x/(2*r0)+.5,co.y/(2*r0)+.5)
    me.materials.append(RM);cyl('barrel',r0*.97,wd*.45,(x,y,r),(math.pi/2,0,0),dark,32)

GAME={'x4':dict(wb=2.92,cgF=.5,wr=.44,ww=.34),'jp':dict(wb=2.4,cgF=.5,wr=.43,ww=.34),'rd':dict(wb=2.8,cgF=.5,wr=.44,ww=.32),'pk':dict(wb=3.4,cgF=.5,wr=.46,ww=.36),
 'rc':dict(wb=2.72,cgF=.48,wr=.34,ww=.28),'sd':dict(wb=3.05,cgF=.52,wr=.36,ww=.3),'ht':dict(wb=2.5,cgF=.58,wr=.33,ww=.27),'wg':dict(wb=2.75,cgF=.52,wr=.33,ww=.28),
 'tr':dict(wb=4.0,cgF=.46,wr=.54,ww=.38,tandem=1),'dp':dict(wb=4.2,cgF=.5,wr=.58,ww=.42,tandem=1),'tw':dict(wb=3.9,cgF=.47,wr=.52,ww=.38),'bs':dict(wb=4.9,cgF=.5,wr=.5,ww=.34),
 'mv':dict(wb=2.9,cgF=.55,wr=.33,ww=.28),'ml':dict(wb=3.3,cgF=.5,wr=.47,ww=.38),'ct':dict(wb=4.1,cgF=.47,wr=.54,ww=.38,tandem=1),
 'sp':dict(wb=2.6,cgF=.42,wr=.33,ww=.3),'mk':dict(wb=3.1,cgF=.5,wr=.82,ww=.62),'mx':dict(wb=4.2,cgF=.5,wr=.58,ww=.42,tandem=1),
 'cy':dict(wb=2.9,cgF=.49,wr=.40,ww=.31),'rv':dict(wb=2.69,cgF=.5,wr=.375,ww=.27),'tg':dict(wb=2.68,cgF=.5,wr=.37,ww=.27),
 'x3':dict(wb=2.865,cgF=.49,wr=.38,ww=.28),'rr':dict(wb=2.874,cgF=.49,wr=.395,ww=.29),'dt':dict(wb=2.68,cgF=.5,wr=.36,ww=.26)}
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
    S['arches']=[(x,wr+S.get('archgx',.075),2*wr+S.get('archgz',.085)) for x in axles]
    H=Hull(S);S['H']=H
    # fonctions en u (comme avant) pour l'intérieur, les métadonnées et les détails
    S['F']=dict(top=lambda u:float(H.top(X(S,u))),belt=lambda u:float(H.belt(X(S,u))),bot=lambda u:float(H.bot(X(S,u))),wid=lambda u:float(H.wid(X(S,u))))
    body=H.build([PA,GL,TR]);S['body']=body
    if XQX and XQS>0:subdiv_body(body)
    if not EXPORT:
        for x in axles:
            for side in(1,-1):wheel(x,side*S['wy'],wr,ww,side,TM,RM,DK,S.get('rimk',.6))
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
def side_strip(S,name,x0,x1,z,h,side,mat,off=.004,step=.12,zs=None):
    """bandeau vertical (baguette, liseré) posé sur le flanc : suit la surface par lancers de rayons"""
    xs=list(np.arange(x0,x1,step))+[x1];V=[];F=[];n=0
    for x in xs:
        col=[]
        for zz in (z-h/2,z,z+h/2):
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
EXH={'rc':None,'sd':('r',.55,.3,2),'ht':('r',-.5,.3,1),'wg':('r',-.55,.3,1),'x4':('r',.6,.5,2),'jp':('r',-.6,.58,1),'rd':('r',-.66,.62,1),'pk':('r',-.72,.64,1),
 'tr':('s',1.45),'dp':('s',1.55),'tw':('s',.4),'bs':('r',-.8,.45,1),'mv':('r',-.55,.32,1),'ml':('r',.72,.7,1),'ct':('s',1.55),'sp':('r',.32,.34,2),'mk':('r',-.6,1.62,1),'mx':('s',1.55),
 'cy':('r',.62,.42,2),'rv':('r',-.62,.42,1),'tg':('r',.62,.42,2),'x3':('r',.60,.44,2),'rr':('r',.62,.42,2),'dt':('r',-.6,.4,1)}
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
    mm_(m);L=S['L'];xf=L/2
    bumper_swept(S,'bumper',.42,BLADE,m['CH'],'f',stop=1.9,off=.02)
    bumper_swept(S,'bumpr',.46,BLADE,m['CH'],'r',stop=-1.82,off=.02)
    grille_box(S,m,.6,.60,.17,n=5,bars=m['TR'])
    lamp_round(S,m,.44,.605,.075)
    lamp_rect(S,m,.55,.67,.52,.12,-1,.03,'tl',m['LT'],.012,hous=m['TR'])
    plate_rear(S,m,.58)
    mirrors_all(S,m,.86,.935)
    handles_all(S,m,[-.14],.80)
    wipers(S,m)
    ducktail(S,m,-1.95,-2.19,1.5,m['PA'])
    scoop(S,m,1.28,1.68,.5,.07)
    flap_fuel(S,-1.62,.80,-1,m['CH'])
    for sd in(1,-1):exhaust(-L/2+.36,sd*.4,.29,.045,.42,m['CH'],m['DK'])
def sd_x(S,m):
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.46,BLADE2,m['CH'],'f',stop=2.15,off=.02)
    bumper_swept(S,'bumpr',.48,BLADE2,m['CH'],'r',stop=-2.1,off=.02)
    grille_box(S,m,.63,.80,.22,n=13,vertical=True)
    yo=flat_hw(S,.64,1)-.012-.06-.012
    for y in(yo,yo-.14):lamp_rect(S,m,y,.64,.12,.12,1,.03,'lamp',m['LH'],.012,fit=False)
    lamp_rect(S,m,.60,.78,.62,.10,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.60)
    x=cowl(S)-.1;mirrors_all(S,m,x,blt(S,x)+.1,m['CH'])
    handles_all(S,m,[.30,-.62],.86)
    wipers(S,m);antenna(S,m,-1.4,.7,rtop(S,-1.4,.7) or .98,.55)
    for sd in(1,-1):
        side_strip(S,'trim',-2.3,2.3,.62,.03,sd,m['CH']);side_strip(S,'wframe',-.78,.9,blt(S,.1)+.012,.018,sd,m['CH'],.005,.15)
    xs=surf(S,0,.9,1)
    z=rtop(S,L/2-.2,0)
    if z:box('orn',.12,.02,.06,(L/2-.2,0,z+.025),m['CH'],.008,seg=1)
def ht_x(S,m):
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.40,PLAS,m['TR'],'f',stop=1.7)
    bumper_swept(S,'bumpr',.42,PLAS,m['TR'],'r',stop=-1.7)
    grille_box(S,m,.68,.55,.14,n=4,frame=m['TR'],bars=m['TR'])
    lamp_rect(S,m,.60,.70,.34,.15,1,.03,'lamp',m['LH'],.012)
    for sd in(1,-1):
        xs=surf(S,sd*.60,.42,1)
        if xs:lens_round('fog',xs+.008,sd*.60,.42,.04,.03,m['LO'],1,16)
    lamp_rect(S,m,.62,.84,.30,.20,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.62)
    x=cowl(S)-.1;mirrors_all(S,m,x,blt(S,x)+.1,m['TR'])
    handles_all(S,m,[.12],.80,m['TR'])
    wipers(S,m);ducktail(S,m,-1.30,-1.52,1.3,m['TR'],lift=.04)
    for sd in(1,-1):side_strip(S,'stripe',-1.0,1.0,.58,.06,sd,m['RD'])
    z=rtop(S,-1.78,0)
    if z:box('rwiper',.02,.3,.02,(-1.78,0,z+.012),m['TR'],0,(0,math.radians(-35),0),seg=1)
def wg_x(S,m):
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.45,PLAS,m['TR'],'f',stop=1.95)
    bumper_swept(S,'bumpr',.47,PLAS,m['TR'],'r',stop=-1.95)
    grille_box(S,m,.73,.60,.20,n=10,vertical=True)
    lamp_rect(S,m,.62,.74,.34,.17,1,.03,'lamp',m['LH'],.012)
    for sd in(1,-1):
        xs=surf(S,sd*.84,.74,1)
        if xs:lens_rect('ind',xs,sd*.84,.74,.09,.17,.03,m['LO'],1,None,.006,.01)
    lamp_rect(S,m,.78,.80,.15,.34,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.66)
    x=cowl(S)-.1;mirrors_all(S,m,x,blt(S,x)+.1,m['TR'])
    handles_all(S,m,[.15,-.75],.86,m['TR'])
    wipers(S,m);antenna(S,m,.5,.6,rtop(S,.5,.6) or 1.46)
    for sd in(1,-1):
        z=rtop(S,-.85,sd*.72) or 1.46;box('rail',2.3,.05,.05,(-.85,sd*.72,z+.03),m['TR'],.015,seg=1);side_strip(S,'strip',-2.2,2.2,.62,.05,sd,m['TR'])
    z=rtop(S,-2.33,0)
    if z:box('rwiper',.02,.35,.02,(-2.33,0,z+.01),m['TR'],0,(0,math.radians(-15),0),seg=1)
def x4_x(S,m):
    mm_(m);L=S['L'];xf=L/2
    bumper_swept(S,'bumper',.66,PLAS_T,m['PA'],'f',stop=2.0)
    xs=surf(S,0,.5,1)
    if xs:box('skid',.08,1.1,.1,(xs+.02,0,.5),m['CH'],.02,seg=1)
    bumper_swept(S,'bumpr',.68,PLAS_T,m['PA'],'r',stop=-2.0)
    grille_box(S,m,.90,.84,.24,n=4)
    lamp_rect(S,m,.72,.90,.34,.14,1,.03,'lamp',m['LH'],.012,ymin=.5)
    lamp_rect(S,m,.86,1.32,.12,.30,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.95)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.12,m['PA'],1.15)
    handles_all(S,m,[.25,-.60],1.06)
    wipers(S,m,2,None,.5)
    for sd in(1,-1):
        box('step',1.9,.12,.05,(-.08,sd*1.0,.50),m['CH'],.015,seg=1)
        z=rtop(S,-.55,sd*.82) or 1.84;box('rail',2.6,.04,.04,(-.55,sd*.82,z+.025),m['CH'],.012,seg=1)
    z=rtop(S,.1,0) or 1.84;box('sunroof',.8,.9,.012,(.1,0,z+.004),m['GL'],.01,seg=1)
def jp_x(S,m):
    mm_(m);L=S['L'];xf=L/2
    bumper_swept(S,'bumper',.72,PLAS,m['TR'],'f',stop=1.7)
    bumper_swept(S,'bumpr',.74,PLAS,m['TR'],'r',stop=-1.7)
    grille_box(S,m,1.05,.66,.32,n=7,vertical=True,frame=m['PA'],bars=m['TR'])
    lamp_round(S,m,.62,1.08,.095)
    lamp_rect(S,m,.82,1.1,.10,.20,-1,.03,'tl',m['LT'],.012)
    flares_all(S,m,m['TR'],sc=1.3)
    xs=surf(S,0,1.25,-1)
    if xs:spare(xs-.16,1.25,S['wr'],S['ww'],m)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.0)
    handles_all(S,m,[.15],1.22,m['TR'])
    for sd in(1,-1):
        box('hinge',.12,.02,.05,(.7,sd*.95,1.18),m['TR'],.01,seg=1);box('latch',.06,.08,.04,(L/2-.25,sd*.62,1.27),m['TR'],.008,seg=1)
    wipers(S,m,2,None,.4)
def rd_x(S,m):
    mm_(m);L=S['L'];xf=L/2
    bumper_swept(S,'bumper',.76,PLAS_T,m['TR'],'f',stop=1.8)
    xs=surf(S,0,.76,1)
    if xs:box('winch',.2,.4,.16,(xs+.08,0,.76),m['DK'],.02,seg=1)
    bumper_swept(S,'bumpr',.78,PLAS,m['TR'],'r',stop=-1.8)
    grille_box(S,m,1.06,.8,.3,n=5,frame=m['TR'],bars=m['TR'])
    lamp_round(S,m,.62,1.06,.095)
    lamp_rect(S,m,.84,1.1,.10,.20,-1,.03,'tl',m['LT'],.012)
    flares_all(S,m,m['TR'],sc=1.3)
    for sd in(1,-1):
        for k in range(4):
            x=-1.8+k*.9;z=rtop(S,x,sd*.82) or 1.96;box('foot',.05,.05,.1,(x,sd*.82,z+.03),m['TR'],.005,seg=1)
        z=rtop(S,-.45,sd*.82) or 1.96;box('rr',2.9,.05,.05,(-.45,sd*.82,z+.1),m['TR'],.01,seg=1)
    for k in range(6):box('rrx',.05,1.7,.05,(-1.8+k*.55,0,2.06+.09),m['TR'],.01,seg=1)
    CAN=M('can',(.15,.25,.1),0,.5)
    for k in range(3):box('can',.36,.17,.45,(-1.5+k*.22,.45,2.31+.09),CAN,.02,seg=1)
    cyl('snork',.055,1.0,(xf-1.0,-.99,1.75),(0,0,0),m['DK'],10);box('snorkh',.18,.12,.12,(xf-1.0,-.99,2.27),m['DK'],.02,seg=1)
    xs=surf(S,0,1.35,-1)
    if xs:spare(xs-.16,1.35,S['wr'],S['ww'],m)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.0)
    handles_all(S,m,[.25,-.75],1.2,m['TR'])
    wipers(S,m,2,None,.42)
    for k in range(2):cyl('rlamp',.09,.1,(.95,-.35+k*.7,2.12+.09),(0,math.pi/2,0),m['LH'],14)
def pk_x(S,m):
    mm_(m);L=S['L'];xf=L/2;wr=S['wr']
    bumper_swept(S,'bumper',.72,PLAS_T,m['TR'],'f',stop=2.15)
    grille_box(S,m,1.0,.92,.28,n=3,frame=m['TR'],bars=m['TR'])
    lamp_rect(S,m,.78,1.0,.30,.12,1,.03,'lamp',m['LH'],.012,ymin=.52)
    for i in range(5):
        xs=surf(S,-.3+i*.15,1.32,1)
        if xs:box('amber',.03,.05,.03,(xs,-.3+i*.15,1.32),m['LO'],.005,seg=1)
    flares_all(S,m,m['TR'],[a for a in S['axles'] if a>0],1.4)
    # benne : parois, plancher, hayon, ouvertures de roue découpées
    PAN=m['PA'];xb0=-L/2;xb1=-.58;hw=S['W']/2
    for sd in(1,-1):
        o=box('bed',xb1-xb0-.1,.07,.70,((xb0+xb1)/2+.02,sd*(hw-.04),.97),PAN,0,seg=1)
        c=cyl('well',wr+.075,.4,(-1.7,sd*(hw-.1),wr+.02),(math.pi/2,0,0),m['DK'],40);cut(o,c)
        arch_trim(S,'flare',-1.7,sd,m['TR'],None,1.4,obj=o,zb=.62,R=wr+.075,zat=2*wr+.085)
    box('bed',.07,2*hw-.14,.70,(xb0+.035,0,.97),PAN,0,seg=1)
    box('bedfloor',xb1-xb0-.1,2*hw-.14,.05,((xb0+xb1)/2+.02,0,.97),m['DK'],0,seg=1)
    for k in range(6):box('rib',xb1-xb0-.3,.03,.02,((xb0+xb1)/2,-.75+k*.3,1.0),m['TR'],.005,seg=1)
    lamp_rect(S,m,.95,1.12,.10,.36,-1,.03,'tl',m['LT'],.012) if False else None
    for sd in(1,-1):
        xs=xb0
        lens_rect('tl',xs,sd*(hw-.2),1.12,.20,.34,.03,m['LT'],-1,None,.006,.01)
    for sd in(1,-1):rod('rollbar',(-.7,sd*.8,1.3),(-.7,sd*.8,1.95),.035,m['TR'],8)
    rod('rollbar',(-.7,-.8,1.95),(-.7,.8,1.95),.035,m['TR'],8)
    box('lbar',.12,1.4,.1,(.85,0,rtop(S,.85,0)+.07 if rtop(S,.85,0) else 2.0),m['LB'],.02,seg=1)
    x=cowl(S)-.1;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.15)
    handles_all(S,m,[.40],1.25,m['TR'])
    wipers(S,m,2,None,.5)
    box('bumpr',.2,2.1,.2,(-L/2-.05,0,.74),m['TR'],.05,seg=2)
    cyl('bedspare',wr*.95,S['ww']*.85,(-L/2+1.5,0,1.25),(math.pi/2,0,0),m['RB'],28,.04,2)
    mudflaps(S,m)
    xs=surf(S,0,.5,-1)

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
    """monospace : boucliers plastique, calandre fine, feux verticaux, rails de toit, rail de porte coulissante"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.42,PLAS,m['TR'],'f',stop=2.0)
    bumper_swept(S,'bumpr',.44,PLAS,m['TR'],'r',stop=-2.0)
    grille_box(S,m,.70,.72,.12,n=3,frame=m['CH'],bars=m['TR'])
    lamp_rect(S,m,.60,.70,.36,.13,1,.03,'lamp',m['LH'],.012)
    for sd in(1,-1):
        xs=surf(S,sd*.55,.40,1)
        if xs:lens_round('fog',xs+.008,sd*.55,.40,.04,.03,m['LO'],1,16)
    lamp_rect(S,m,.80,1.10,.14,.42,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.62)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.1,m['TR'],1.05)
    handles_all(S,m,[.62],.98,m['TR']);handles_all(S,m,[-.25],.98,m['TR'],.16)
    wipers(S,m,2,None,.46);antenna(S,m,.2,.6,rtop(S,.2,.6) or 1.72,.5)
    for sd in(1,-1):
        z=rtop(S,-.9,sd*.74) or 1.72;box('rail',2.4,.05,.05,(-.9,sd*.74,z+.035),m['CH'],.015,seg=1)
        side_strip(S,'strip',-2.2,2.2,.56,.07,sd,m['TR'])
        side_strip(S,'trim',-2.05,-.05,blt(S,-1.0)+.02,.018,sd,m['CH'],.005,.15)
    z=rtop(S,-2.36,0)
    if z:box('rwiper',.02,.4,.02,(-2.36,0,z-.25),m['TR'],0,(0,math.radians(-8),0),seg=1)
def ml_x(S,m):
    """utilitaire militaire : pare-buffle, treuil, phares ronds encastrés, larges élargisseurs, jerricans, roue de secours"""
    mm_(m);L=S['L'];xf=L/2;wr=S['wr']
    bumper_swept(S,'bumper',.80,PLAS_T,m['DK'],'f',stop=2.25)
    xs=surf(S,0,.80,1)
    if xs:
        box('winch',.22,.46,.18,(xs+.1,0,.82),m['DK'],.02,seg=1)
        for sd in(1,-1):
            rod('bar',(xs+.14,sd*.62,.9),(xs+.14,sd*.62,1.34),.03,m['DK'],8);rod('bar',(xs+.14,sd*.62,1.34),(xs+.02,sd*.62,1.42),.03,m['DK'],8)
        rod('bar',(xs+.14,-.62,1.12),(xs+.14,.62,1.12),.03,m['DK'],8);rod('bar',(xs+.14,-.62,1.34),(xs+.14,.62,1.34),.03,m['DK'],8)
        for sd in(1,-1):box('hook',.1,.05,.08,(xs+.12,sd*.85,.72),m['DK'],.01,seg=1)
    grille_box(S,m,1.12,1.0,.26,n=9,vertical=True,frame=m['PA'],bars=m['DK'])
    lamp_round(S,m,.72,1.13,.085)
    lamp_rect(S,m,.86,1.05,.10,.16,-1,.03,'tl',m['LT'],.012)
    flares_all(S,m,m['DK'],sc=1.55)
    xs=surf(S,0,1.25,-1)
    if xs:
        spare(xs-.17,1.25,S['wr'],S['ww'],m,y=-.35)
        CAN=M('can',(.15,.2,.1),0,.5)
        for k in range(2):box('can',.17,.36,.45,(xs-.1,.32+k*.38,1.2),CAN,.02,seg=1)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.14,m['DK'],1.15)
    handles_all(S,m,[.55,-.40],1.3,m['DK'])
    wipers(S,m,2,None,.42)
    for sd in(1,-1):
        box('step',1.5,.16,.05,(-.1,sd*(S['W']/2+.02),.58),m['DK'],.012,seg=1)
        antenna(S,m,-2.0,sd*.82,rtop(S,-2.0,sd*.82) or 1.9,1.0)
    for k in range(4):box('rrx',.05,1.6,.05,(-1.8+k*.5,0,(rtop(S,-1.05,0) or 1.9)+.09),m['DK'],.01,seg=1)
    for sd in(1,-1):box('rr',1.6,.05,.05,(-1.05,sd*.78,(rtop(S,-1.05,sd*.78) or 1.9)+.06),m['DK'],.01,seg=1)
    mudflaps(S,m)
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
    """supercar en coin des années 80 : aileron, prises d'air latérales, persiennes moteur, quatre sorties"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.30,PLAS,m['TR'],'f',stop=1.95)
    bumper_swept(S,'bumpr',.36,PLAS,m['TR'],'r',stop=-1.95)
    lamp_rect(S,m,.62,.64,.34,.06,1,.03,'lamp',m['LH'],.01)
    for sd in(1,-1):
        xs=surf(S,sd*.6,.36,1)
        if xs:lens_rect('ind',xs+.005,sd*.6,.36,.22,.05,.02,m['LO'],1,None,.005,.008)
    xs=surf(S,0,.70,-1)
    if xs:box('tlband',.04,1.6,.10,(xs-.01,0,.70),m['LT'],.01,seg=1)
    lamp_rect(S,m,.62,.70,.30,.09,-1,.03,'tl',m['LT'],.01)
    for k in range(6):
        x=-1.25-k*.13;z=rtop(S,x,0)
        if z:box('louver',.05,1.0,.02,(x,0,z+.012),m['TR'],.004,(0,math.radians(-10),0),seg=1)
    for sd in(1,-1):
        for k in range(4):box('intake',.36,.03,.03,(-.85,sd*(S['W']/2-.01),.55+k*.06),m['DK'],.006,seg=1)
        side_strip(S,'trim',-2.0,2.0,.30,.05,sd,m['TR'])
    z=rtop(S,-2.05,0) or .9
    box('spoiler',.32,1.7,.035,(-2.05,0,z+.28),m['PA'],.012,(0,math.radians(-6),0),seg=1)
    for sd in(1,-1):box('spoil',.18,.04,.28,(-2.0,sd*.72,z+.14),m['PA'],.01,seg=1)
    x=cowl(S)-.15;mirrors_all(S,m,x,blt(S,x)+.08,m['PA'],.95)
    handles_all(S,m,[-.42],.80,m['TR'])
    wipers(S,m,1,None,.55)
    plate_rear(S,m,.48)
def mk_x(S,m):
    """monster truck : châssis tubulaire apparent, quatre amortisseurs par roue, barre lumineuse, pare-buffle tubulaire"""
    mm_(m);L=S['L'];wr=S['wr'];wy=S['wy']
    for ax in S['axles']:
        cyl('axle',.09,2*wy,(ax,0,wr),(math.pi/2,0,0),m['DK'],16)
        box('diff',.4,.36,.36,(ax,0,wr),m['DK'],.04,seg=1)
        for sd in(1,-1):
            for dx in(-.22,.22):
                rod('shock',(ax+dx,sd*(wy-.42),wr+.06),(ax+dx*1.8,sd*.6,1.52),.06,m['CH'],10)
                rod('shockb',(ax+dx,sd*(wy-.42),wr+.06),(ax+dx*1.4,sd*(wy-.25)*.7+sd*.2,wr+.45),.075,M('spring',(.8,.15,.05),.3,.4),10)
            rod('link',(ax,sd*(wy-.42),wr),(ax-.9*(1 if ax>0 else -1),sd*.5,1.35),.045,m['DK'],8)
    for sd in(1,-1):rod('frame',(-L/2+.3,sd*.55,1.38),(L/2-.3,sd*.55,1.38),.07,m['DK'],10)
    xs=surf(S,0,1.75,1) or L/2
    for sd in(1,-1):rod('bar',(xs+.12,sd*.65,1.55),(xs+.12,sd*.65,2.05),.045,m['CH'],10)
    rod('bar',(xs+.12,-.65,2.05),(xs+.12,.65,2.05),.045,m['CH'],10);rod('bar',(xs+.12,-.65,1.75),(xs+.12,.65,1.75),.045,m['CH'],10)
    grille_box(S,m,1.95,.85,.24,n=6,vertical=True,frame=m['CH'],bars=m['DK'])
    lamp_round(S,m,.62,1.95,.08)
    lamp_rect(S,m,.82,1.95,.12,.2,-1,.03,'tl',m['LT'],.012)
    z=rtop(S,.6,0) or 2.5
    box('lbar',.12,1.5,.1,(.6,0,z+.09),m['LB'],.02,seg=1)
    for sd in(1,-1):box('lbarf',.04,.04,.1,(.6,sd*.6,z+.03),m['DK'],.005,seg=1)
    flares_all(S,m,m['TR'],None,1.7)
    x=cowl(S)-.12;mirrors_all(S,m,x,blt(S,x)+.14,m['TR'],1.1)
    handles_all(S,m,[.35],2.18,m['TR']);wipers(S,m,2,None,.45)
    for sd in(1,-1):rod('rollbar',(-.85,sd*.78,2.2),(-.85,sd*.78,2.85),.04,m['DK'],8)
    rod('rollbar',(-.85,-.78,2.85),(-.85,.78,2.85),.04,m['DK'],8)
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
def cy_x(S,m):
    """SUV sport allemand : boucliers de couleur à grandes prises d'air, phares ronds, calandre fine, barre de feux pleine largeur, toit vitré, quatre sorties"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.52,SUVB,m['PA'],'f',stop=1.9)
    bumper_swept(S,'bumpr',.58,SUVB2,m['PA'],'r',stop=-1.9)
    bumper_vent(S,m,.47,.98,.17,n=6)
    for sd in(1,-1):bumper_vent(S,m,.50,.32,.24,y=sd*.78,n=7,vertical=True)
    grille_box(S,m,.865,.86,.07,n=2,frame=m['CH'],bars=m['TR'])
    lamp_round(S,m,.70,.885,.085,1,.016,.04)
    for sd in(1,-1):
        xs=surf(S,sd*.70,.885,1)
        if xs:
            for dy,dz in((-.036,.036),(.036,.036),(-.036,-.036),(.036,-.036)):lens_round('led',xs+.026,sd*.70+dy,.885+dz,.012,.01,m['LO'],1,10)
    lamp_rect(S,m,.80,1.045,.46,.09,-1,.03,'tl',m['LT'],.010)
    light_bar(S,m,1.045,1.0,.035)
    plate_rear(S,m,.92)
    bumper_vent(S,m,.50,.90,.10,fwd=-1,n=3,front=False,prot=.066)
    suv_mirrors(S,m,m['PA'],1.15)
    handles_all(S,m,[.36,-.62],1.05,m['PA'],.14)
    wipers(S,m,2,None,.5)
    z=rtop(S,-.7,0)
    if z:box('sunroof',1.25,.88,.012,(-.7,0,z+.004),m['GL'],.01,seg=1)
    for sd in(1,-1):
        side_strip(S,'sill',-1.45,1.25,.36,.075,sd,m['TR'],.006,.15)
        exhaust(-L/2+.01,sd*.46,.40,.04,.07,m['CH'],m['DK'])
    window_trim(S,m,0,m['CH'])
    spoiler_lip(S,m,-2.12,m['PA'],1.0,.03,-14)
def rv_x(S,m):
    """SUV familial japonais robuste : boucliers à sabots argentés, grande calandre en trapèze, optiques anguleuses, protections noires d'ailes et de bas de caisse, barres de toit"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.52,SUVB,m['PA'],'f',stop=1.9)
    bumper_swept(S,'bumpr',.58,SUVB2,m['TR'],'r',stop=-1.9)
    skid_plate(S,m,.38,.80,.12,m['CH'],1);skid_plate(S,m,.46,.80,.10,m['CH'],-1,name='lift')
    grille_box(S,m,.83,.86,.15,n=3,frame=m['TR'],bars=m['TR'])
    bumper_vent(S,m,.54,.96,.14,n=4)
    lamp_rect(S,m,.70,.90,.40,.10,1,.03,'lamp',m['LH'],.012,ymin=.45)
    lamp_rect(S,m,.80,1.06,.15,.40,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.94)
    suv_mirrors(S,m,m['PA'],1.1)
    handles_all(S,m,[.36,-.62],1.04,m['CH'],.14)
    wipers(S,m,2,None,.5)
    flares_all(S,m,m['TR'],sc=1.9)
    for sd in(1,-1):side_strip(S,'clad',-1.9,1.9,.34,.17,sd,m['TR'],.006,.15)
    roof_rail(S,m,-1.8,.35,.76,m['CH'])
    window_trim(S,m,0,m['CH'])
    spoiler_lip(S,m,-2.1,m['PA'],1.3,.035,-10)
def tg_x(S,m):
    """SUV compact allemand : calandre à lamelles horizontales chromées, optiques fines reliées par un liseré, ceinture marquée, feux enveloppants, barres de toit"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.50,SUVB,m['PA'],'f',stop=1.85)
    bumper_swept(S,'bumpr',.58,SUVB2,m['PA'],'r',stop=-1.85)
    grille_box(S,m,.84,.64,.17,n=3,frame=m['CH'],bars=m['CH'])
    bumper_vent(S,m,.50,.84,.13,n=5)
    lamp_rect(S,m,.62,.88,.44,.085,1,.03,'lamp',m['LH'],.010,ymin=.36)
    light_bar(S,m,.92,.2,.012,1,name='lamp')
    lamp_rect(S,m,.80,1.04,.12,.32,-1,.03,'tl',m['LT'],.012)
    light_bar(S,m,1.02,.5,.025)
    plate_rear(S,m,.92)
    suv_mirrors(S,m,m['PA'],1.05)
    handles_all(S,m,[.36,-.62],1.02,m['PA'],.14)
    wipers(S,m,2,None,.45)
    roof_rail(S,m,-1.78,.3,.74,m['CH'])
    window_trim(S,m,0,m['CH'])
    for sd in(1,-1):
        side_strip(S,'sill',-1.4,1.3,.35,.07,sd,m['TR'],.006,.15)
        exhaust(-L/2+.01,sd*.62,.42,.04,.07,m['CH'],m['DK'])
    spoiler_lip(S,m,-2.0,m['PA'],1.15,.03,-12)
def x3_x(S,m):
    """SUV sportif allemand à propulsion : double haricot de calandre chromé, optiques hexagonales fines, prises d'air latérales, feux arrière en L, barres de toit alu"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.52,SUVB,m['PA'],'f',stop=1.9)
    bumper_swept(S,'bumpr',.58,SUVB2,m['PA'],'r',stop=-1.9)
    for sd in(1,-1):grille_box(S,m,.86,.27,.30,n=7,vertical=True,y=sd*.155,frame=m['CH'],bars=m['TR'])
    bumper_vent(S,m,.50,.98,.14,n=4)
    for sd in(1,-1):bumper_vent(S,m,.52,.22,.20,y=sd*.80,n=5,vertical=True)
    lamp_rect(S,m,.70,.92,.46,.095,1,.03,'lamp',m['LH'],.010,ymin=.34)
    lamp_rect(S,m,.78,1.05,.12,.30,-1,.03,'tl',m['LT'],.012)
    lamp_rect(S,m,.55,.99,.42,.08,-1,.03,'tl',m['LT'],.010)
    plate_rear(S,m,.92)
    bumper_vent(S,m,.50,.86,.09,fwd=-1,n=3,front=False,prot=.066)
    suv_mirrors(S,m,m['PA'],1.1)
    handles_all(S,m,[.36,-.62],1.04,m['PA'],.14)
    wipers(S,m,2,None,.5)
    roof_rail(S,m,-1.82,.3,.77,m['CH'],lift=.03)
    window_trim(S,m,0,m['CH'])
    for sd in(1,-1):
        side_strip(S,'sill',-1.45,1.3,.35,.07,sd,m['TR'],.006,.15)
        exhaust(-L/2+.01,sd*.60,.44,.042,.07,m['CH'],m['DK'])
        side_strip(S,'vent',.82,1.04,.80,.07,sd,m['CH'],.004,.1)
    spoiler_lip(S,m,-2.04,m['PA'],1.1,.03,-12)
def rr_x(S,m):
    """SUV de luxe britannique : toit flottant noir, calandre large et basse, optiques fines, évent d'aile, feux arrière effilés"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.52,SUVB,m['PA'],'f',stop=1.9)
    bumper_swept(S,'bumpr',.58,SUVB2,m['PA'],'r',stop=-1.9)
    grille_box(S,m,.80,1.10,.14,n=9,vertical=True,frame=m['CH'],bars=m['TR'])
    bumper_vent(S,m,.50,.98,.15,n=4)
    for sd in(1,-1):bumper_vent(S,m,.52,.24,.20,y=sd*.80,n=5,vertical=True)
    lamp_rect(S,m,.74,.90,.46,.075,1,.03,'lamp',m['LH'],.010,ymin=.58)
    lamp_rect(S,m,.78,1.06,.34,.08,-1,.03,'tl',m['LT'],.010)
    plate_rear(S,m,.94)
    bumper_vent(S,m,.50,.90,.10,fwd=-1,n=3,front=False,prot=.066)
    suv_mirrors(S,m,m['PA'],1.1)
    wipers(S,m,2,None,.5)
    window_trim(S,m,0,m['CH'])
    for sd in(1,-1):
        side_strip(S,'sill',-1.45,1.3,.35,.07,sd,m['TR'],.006,.15)
        side_strip(S,'vent',1.16,1.34,.86,.15,sd,m['CH'],.004,.06)
        exhaust(-L/2+.01,sd*.62,.42,.042,.07,m['CH'],m['DK'])
    spoiler_lip(S,m,-2.06,m['TR'],1.2,.03,-14)
def dt_x(S,m):
    """SUV abordable roumain : gros boucliers plastique à sabots argentés, calandre à barres verticales, optiques en Y, protections d'ailes, barres de toit"""
    mm_(m);L=S['L']
    bumper_swept(S,'bumper',.52,SUVB,m['TR'],'f',stop=1.8)
    bumper_swept(S,'bumpr',.58,SUVB2,m['TR'],'r',stop=-1.8)
    skid_plate(S,m,.38,.72,.13,m['CH'],1);skid_plate(S,m,.46,.76,.11,m['CH'],-1,name='lift')
    grille_box(S,m,.84,.76,.18,n=8,vertical=True,frame=m['CH'],bars=m['CH'])
    lamp_rect(S,m,.62,.94,.40,.095,1,.03,'lamp',m['LH'],.012,ymin=.38)
    lamp_rect(S,m,.78,1.06,.12,.34,-1,.03,'tl',m['LT'],.012)
    plate_rear(S,m,.96)
    suv_mirrors(S,m,m['TR'],1.1)
    handles_all(S,m,[.36,-.62],1.04,m['TR'],.14)
    wipers(S,m,2,None,.45)
    flares_all(S,m,m['TR'],sc=1.8)
    for sd in(1,-1):side_strip(S,'clad',-1.7,1.7,.33,.17,sd,m['TR'],.006,.15)
    roof_rail(S,m,-1.7,.3,.72,m['CH'])
    spoiler_lip(S,m,-1.98,m['PA'],1.05,.03,-10)
def V2(L,W,**k):d=dict(L=L,W=W,cam=37,tz=.75);d.update(k);return d
def SPEC(id):
    S=SPEC0(id);S['id']=id
    uc=lambda x:U(S,x)   # x -> u (pour l'intérieur et les métadonnées de jeu)
    S['sidex']=sorted(S['sidex']);S['screenx']=sorted(S['screenx'])
    S['screens']=[(uc(a),uc(b)) for a,b in S['screenx']];S['side']=[(uc(a),uc(b)) for a,b in S['sidex']];S['seams']=[uc(x) for x in sorted(S['seamsx'])]
    S['gh']=(uc(S['ghx'][0]),uc(S['ghx'][1]))
    return S
def SPEC0(id):
    if id=='cy':   # SUV sport allemand, toit fuyant et hanches larges
        return V2(4.92,2.03,col=(.07,.08,.1),cam=37,tz=.85,camh=1.75,exl=.07,rimk=0.68,
         topx=[(-2.46,1.12,0),(-2.17,1.49,.12),(-1.2,1.665,.9),(-.2,1.70,.9),(.08,1.69,.30),(.98,1.055,.16),(2.34,.985,.08),(2.46,.84,0)],
         beltx=[(-2.46,1.12),(-1.6,1.13),(-.5,1.115),(.5,1.085),(1.5,1.02),(2.46,.93)],
         botx=[(-2.46,.50),(-2.32,.38),(-2.0,.28),(2.0,.28),(2.32,.33),(2.46,.46)],
         widx=[(-2.46,.92),(-2.30,.985),(-1.5,1.015),(-.6,1.0),(0,.995),(1.0,1.005),(1.8,1.01),(2.30,.98),(2.46,.92)],
         roofw=.80,crown=.03,tuck=.045,shl=.04,tw=.38,endF=(.22,.93,.04,3.6),endR=(.20,.93,.04,3.6),blackpillars=True,hcam=.03,hedge=.035,
         seamsx=[-1.02,-.06,.86],sidex=[(-1.80,-1.10),(-.98,-.14),(.0,.80)],screenx=[(-2.46,-2.17),(.08,.98)],ghx=(-2.4,1.0),roofx=-.6,extras=[cy_x])
    if id=='rv':   # SUV familial japonais carré, protections d'ailes
        return V2(4.60,1.90,col=(.55,.56,.57),cam=37,tz=.85,camh=1.75,exl=.07,rimk=0.62,
         topx=[(-2.30,1.15,0),(-2.06,1.60,.15),(-1.3,1.675,.8),(-.3,1.69,.9),(.25,1.685,.30),(1.02,1.07,.12),(2.20,1.02,.07),(2.30,.90,0)],
         beltx=[(-2.30,1.14),(-1.4,1.14),(-.4,1.12),(.7,1.10),(1.6,1.05),(2.30,.98)],
         botx=[(-2.30,.50),(-2.2,.38),(-1.9,.25),(1.9,.25),(2.2,.30),(2.30,.50)],
         widx=[(-2.30,.86),(-2.15,.915),(-1.35,.95),(0,.945),(1.35,.95),(2.15,.92),(2.30,.86)],
         roofw=.86,crown=.02,tuck=.045,shl=.03,tw=.36,endF=(.22,.93,.04,3.6),endR=(.16,.95,.04,3.8),blackpillars=True,hcam=.025,hedge=.035,
         seamsx=[-.96,-.06,.84],sidex=[(-1.78,-1.06),(-.92,-.14),(.0,.78)],screenx=[(-2.30,-2.06),(.25,1.02)],ghx=(-2.25,1.0),roofx=-.6,extras=[rv_x])
    if id=='tg':   # SUV compact allemand, silhouette droite et arêtes vives
        return V2(4.51,1.89,col=(.62,.64,.66),cam=37,tz=.85,camh=1.75,exl=.07,rimk=0.64,
         topx=[(-2.255,1.16,0),(-2.03,1.58,.15),(-1.3,1.64,.8),(-.3,1.645,.9),(.22,1.64,.28),(.98,1.06,.12),(2.16,1.0,.07),(2.255,.88,0)],
         beltx=[(-2.255,1.14),(-1.2,1.13),(0,1.10),(1.0,1.06),(2.255,.96)],
         botx=[(-2.255,.50),(-2.14,.37),(-1.85,.24),(1.85,.24),(2.15,.30),(2.255,.46)],
         widx=[(-2.255,.865),(-2.1,.915),(-1.3,.945),(0,.94),(1.3,.945),(2.1,.915),(2.255,.865)],
         roofw=.86,crown=.02,tuck=.04,shl=.025,tw=.36,endF=(.20,.93,.035,3.8),endR=(.16,.95,.035,3.8),hcam=.022,hedge=.03,
         seamsx=[-.94,-.06,.82],sidex=[(-1.76,-1.04),(-.90,-.14),(.0,.76)],screenx=[(-2.255,-2.03),(.22,.98)],ghx=(-2.2,.98),roofx=-.6,extras=[tg_x])
    if id=='x3':   # SUV sportif allemand à propulsion
        return V2(4.71,1.91,col=(.03,.09,.18),cam=37,tz=.85,camh=1.75,exl=.07,rimk=0.66,
         topx=[(-2.355,1.12,0),(-2.08,1.56,.15),(-1.2,1.655,.9),(-.2,1.685,.9),(.12,1.68,.30),(.98,1.04,.14),(2.24,.96,.07),(2.355,.82,0)],
         beltx=[(-2.355,1.14),(-1.4,1.135),(-.4,1.10),(.6,1.06),(1.6,.99),(2.355,.92)],
         botx=[(-2.355,.50),(-2.24,.38),(-1.9,.26),(1.9,.26),(2.2,.30),(2.355,.44)],
         widx=[(-2.355,.87),(-2.2,.92),(-1.4,.955),(0,.95),(1.4,.955),(2.2,.925),(2.355,.87)],
         roofw=.84,crown=.025,tuck=.045,shl=.03,tw=.36,endF=(.22,.93,.04,3.6),endR=(.18,.94,.04,3.6),blackpillars=True,hcam=.03,hedge=.035,
         seamsx=[-.98,-.06,.84],sidex=[(-1.80,-1.06),(-.94,-.14),(.0,.78)],screenx=[(-2.355,-2.08),(.12,.98)],ghx=(-2.3,.98),roofx=-.6,extras=[x3_x])
    if id=='rr':   # SUV de luxe britannique, coin et toit flottant
        return V2(4.80,1.98,col=(.55,.5,.43),cam=37,tz=.85,camh=1.75,exl=.07,rimk=0.68,
         topx=[(-2.40,1.15,0),(-2.12,1.50,.12),(-1.3,1.615,.9),(-.1,1.665,.9),(.16,1.66,.32),(1.04,1.03,.15),(2.28,.95,.07),(2.40,.80,0)],
         beltx=[(-2.40,1.17),(-1.5,1.16),(-.4,1.12),(.7,1.04),(1.6,.97),(2.40,.90)],
         botx=[(-2.40,.50),(-2.28,.38),(-1.95,.27),(1.95,.27),(2.25,.31),(2.40,.44)],
         widx=[(-2.40,.90),(-2.25,.95),(-1.4,.99),(0,.985),(1.4,.99),(2.2,.96),(2.40,.90)],
         roofw=.80,crown=.025,tuck=.045,shl=.035,tw=.38,endF=(.24,.92,.04,3.6),endR=(.20,.93,.04,3.6),hcam=.03,hedge=.035,blackpillars=True,
         seamsx=[-1.0,-.06,.86],sidex=[(-1.76,-1.08),(-.96,-.14),(.0,.80)],screenx=[(-2.40,-2.12),(.16,1.04)],ghx=(-2.3,1.02),roofx=-.7,extras=[rr_x])
    if id=='dt':   # SUV abordable roumain, haut et trapu
        return V2(4.34,1.85,col=(.78,.45,.12),cam=37,tz=.85,camh=1.75,exl=.07,rimk=0.56,
         topx=[(-2.17,1.15,0),(-1.99,1.60,.15),(-1.3,1.66,.8),(-.3,1.665,.9),(.30,1.66,.26),(.95,1.065,.12),(2.07,1.02,.07),(2.17,.90,0)],
         beltx=[(-2.17,1.14),(-1.2,1.13),(0,1.11),(1.0,1.08),(2.17,.98)],
         botx=[(-2.17,.50),(-2.07,.40),(-1.8,.27),(1.8,.27),(2.05,.32),(2.17,.50)],
         widx=[(-2.17,.86),(-2.05,.905),(-1.3,.925),(0,.92),(1.3,.925),(2.05,.905),(2.17,.86)],
         roofw=.86,crown=.02,tuck=.04,shl=.025,tw=.36,endF=(.18,.93,.035,3.8),endR=(.14,.95,.035,3.8),hcam=.02,hedge=.03,
         seamsx=[-.9,-.06,.80],sidex=[(-1.7,-1.0),(-.86,-.14),(.0,.74)],screenx=[(-2.17,-1.99),(.30,.95)],ghx=(-2.1,.95),roofx=-.6,extras=[dt_x])
    if id=='rc':   # coupé musclé fastback des années 70
        return V2(4.55,1.9,col=(.5,.03,.02),cam=36,tz=.62,
         topx=[(-2.275,.78,0),(-2.215,.955,.05),(-1.95,.96,.22),(-.34,1.265,.45),(.30,1.265,.20),(.98,.945,.14),(1.55,.915,.3),(2.17,.885,.06),(2.275,.69,0)],
         beltx=[(-2.275,.91),(-1.5,.935),(-.8,.905),(-.1,.87),(.7,.86),(1.4,.86),(2.275,.84)],
         botx=[(-2.275,.36),(-2.12,.26),(-1.75,.2),(1.75,.2),(2.12,.22),(2.275,.36)],
         widx=[(-2.275,.90),(-2.0,.935),(-1.31,.955),(-.7,.93),(.2,.905),(.9,.925),(1.41,.95),(2.0,.94),(2.275,.9)],
         roofw=.80,crown=.04,tuck=.07,shl=.03,endF=(.26,.90,.04,3.4),endR=(.24,.90,.04,3.4),hcam=.03,hedge=.035,
         seamsx=[-.36,.80],sidex=[(-.34,.78),(-1.22,-.46)],screenx=[(-1.60,-.40),(.28,.98)],ghx=(-1.55,.98),roofx=-.05,extras=[rc_x])
    if id=='sd':   # grande berline américaine des années 70
        return V2(5.4,2.0,col=(.06,.13,.08),cam=35,tz=.65,
         topx=[(-2.70,.80,0),(-2.655,.99,.06),(-1.34,1.01,.30),(-.62,1.395,.22),(.54,1.395,.22),(1.16,1.02,.18),(2.60,.965,.07),(2.70,.84,0)],
         beltx=[(-2.70,.92),(-1.6,.975),(-.5,.98),(.8,.975),(2.0,.95),(2.70,.90)],
         botx=[(-2.7,.36),(-2.55,.28),(-2.2,.26),(2.2,.26),(2.55,.28),(2.7,.36)],
         widx=[(-2.7,.93),(-2.45,.985),(-1.6,1.0),(0,.995),(1.5,1.0),(2.4,.985),(2.7,.94)],
         roofw=.80,crown=.03,tuck=.06,shl=.02,endF=(.24,.92,.04,3.4),endR=(.24,.92,.04,3.4),hcam=.03,hedge=.02,
         seamsx=[-.86,.10,1.04],sidex=[(-.84,.02),(.18,1.0)],screenx=[(-1.34,-.60),(.52,1.18)],ghx=(-1.3,1.15),roofx=0.0,extras=[sd_x])
    if id=='ht':   # compacte sportive carrée des années 80
        return V2(3.95,1.8,col=(.75,.72,.68),cam=38,tz=.7,
         topx=[(-1.975,.88,0),(-1.925,1.03,.05),(-1.40,1.358,.22),(.22,1.358,.22),(.84,.95,.16),(1.86,.885,.06),(1.975,.70,0)],
         beltx=[(-1.975,.94),(-1.0,.90),(0,.885),(.9,.875),(1.975,.80)],
         botx=[(-1.975,.40),(-1.85,.30),(-1.65,.26),(1.65,.26),(1.85,.28),(1.975,.38)],
         widx=[(-1.975,.86),(-1.8,.885),(-1.0,.90),(0,.90),(1.0,.90),(1.8,.885),(1.975,.85)],
         roofw=.84,crown=.03,tuck=.05,shl=.025,endF=(.24,.92,.04,3.6),endR=(.20,.93,.035,3.8),hcam=.025,hedge=.03,
         seamsx=[-.48,.58],sidex=[(-1.36,-.56),(-.40,.70)],screenx=[(-1.90,-1.40),(.22,.84)],ghx=(-1.9,.85),roofx=-.5,extras=[ht_x])
    if id=='wg':   # break scandinave carré
        return V2(4.8,1.82,col=(.42,.46,.5),cam=38,tz=.75,
         topx=[(-2.40,.98,0),(-2.33,1.46,.07),(.60,1.462,.14),(1.22,.99,.12),(2.33,.93,.06),(2.40,.74,0)],
         beltx=[(-2.4,.99),(-1.5,.965),(0,.955),(1.2,.945),(2.4,.87)],
         botx=[(-2.4,.44),(-2.25,.32),(-1.95,.24),(1.95,.24),(2.25,.27),(2.4,.40)],
         widx=[(-2.4,.86),(-2.2,.90),(-1.3,.91),(0,.91),(1.3,.91),(2.2,.90),(2.4,.84)],
         roofw=.86,crown=.02,tuck=.05,shl=.025,endF=(.26,.92,.04,3.6),endR=(.20,.93,.035,3.8),hcam=.025,hedge=.035,
         seamsx=[-1.0,-.2,.98],sidex=[(-2.16,-1.12),(-.92,-.28),(-.12,.92)],screenx=[(-2.40,-2.31),(.60,1.22)],ghx=(-2.3,1.2),roofx=-.6,extras=[wg_x])
    if id=='x4':   # grand 4x4 de luxe carré
        return V2(4.9,2.02,col=(.05,.07,.06),cam=37,tz=.95,camh=1.8,
         topx=[(-2.45,1.15,0),(-2.38,1.835,.10),(1.0,1.835,.14),(1.30,1.12,.14),(2.36,1.10,.06),(2.45,.98,0)],
         beltx=[(-2.45,1.2),(-1.2,1.19),(0,1.18),(1.3,1.17),(2.45,1.12)],
         botx=[(-2.45,.62),(-2.3,.52),(-2.0,.46),(2.0,.46),(2.3,.50),(2.45,.58)],
         widx=[(-2.45,.94),(-2.3,.985),(-1.46,1.01),(0,1.0),(1.46,1.01),(2.3,.99),(2.45,.95)],
         roofw=.88,crown=.02,tuck=.035,shl=.02,tw=.35,endF=(.16,.94,.03,3.8),endR=(.16,.94,.03,3.6),blackpillars=True,
         seamsx=[-.92,-.05,.90],sidex=[(-2.30,-1.15),(-.88,-.14),(.0,.80)],screenx=[(-2.45,-2.37),(1.0,1.30)],ghx=(-2.4,1.25),roofx=-1.1,hcam=.018,hedge=.035,extras=[x4_x])
    if id=='jp':   # petit tout-terrain 2 portes
        return V2(3.95,1.88,col=(.2,.27,.14),cam=38,tz=.95,camh=1.8,
         topx=[(-1.975,1.20,0),(-1.89,1.84,.08),(.55,1.885,.12),(.85,1.30,.10),(1.88,1.27,.06),(1.975,1.12,0)],
         beltx=[(-1.975,1.30),(0,1.29),(1.975,1.26)],
         botx=[(-1.975,.62),(-1.85,.54),(-1.6,.5),(1.6,.5),(1.85,.54),(1.975,.60)],
         widx=[(-1.975,.88),(-1.85,.925),(-1.2,.94),(0,.935),(1.2,.94),(1.85,.925),(1.975,.88)],
         roofw=.93,crown=.012,tuck=.025,shl=.015,tw=.3,rwid=.05,endF=(.12,.95,.025,4.2),endR=(.12,.95,.025,4.2),
         seamsx=[-.55,.62],sidex=[(-1.78,-.68),(-.45,.50)],screenx=[(-1.975,-1.88),(.55,.85)],ghx=(-1.9,.85),roofx=-.55,hcam=.015,hedge=.03,extras=[jp_x])
    if id=='rd':   # break d'expédition
        return V2(4.6,1.9,col=(.62,.55,.4),cam=37,tz=1.0,camh=1.9,
         topx=[(-2.30,1.28,0),(-2.21,1.968,.09),(.95,1.968,.14),(1.25,1.32,.10),(2.21,1.285,.06),(2.30,1.12,0)],
         beltx=[(-2.3,1.33),(0,1.31),(2.3,1.28)],
         botx=[(-2.3,.66),(-2.15,.58),(-1.9,.54),(1.9,.54),(2.15,.58),(2.3,.64)],
         widx=[(-2.3,.90),(-2.15,.94),(-1.4,.95),(0,.945),(1.4,.95),(2.15,.94),(2.3,.90)],
         roofw=.93,crown=.012,tuck=.025,shl=.015,tw=.3,rwid=.05,endF=(.14,.95,.025,4.2),endR=(.14,.95,.025,4.2),
         seamsx=[-.85,.0,.80],sidex=[(-2.08,-1.05),(-.82,-.08),(.06,.78)],screenx=[(-2.28,-2.19),(.95,1.25)],ghx=(-2.2,1.2),roofx=-.23,hcam=.015,hedge=.03,extras=[rd_x])
    if id=='pk':   # pick-up de raid large (caisse seule : la benne est un équipement)
        return V2(5.6,2.18,col=(.78,.78,.76),cam=36,tz=.95,camh=1.9,loftL=3.35,loftX=1.125,
         topx=[(-.55,1.34,0),(-.49,1.905,.09),(1.05,1.908,.16),(1.40,1.34,.12),(2.70,1.30,.06),(2.8,1.10,0)],
         beltx=[(-.55,1.33),(1.0,1.32),(2.8,1.28)],
         botx=[(-.55,.62),(-.4,.58),(.0,.55),(2.5,.55),(2.7,.58),(2.8,.62)],
         widx=[(-.55,.98),(-.3,.99),(.8,1.0),(1.25,1.06),(1.7,1.09),(2.3,1.08),(2.8,1.0)],
         roofw=.86,crown=.02,tuck=.03,shl=.02,tw=.3,endF=(.16,.95,.03,4.),endR=(.12,.95,.02,3.6),blackpillars=True,
         seamsx=[.05,1.10],sidex=[(-.42,-.02),(.14,1.0)],screenx=[(-.56,-.48),(1.05,1.40)],ghx=(-.5,1.35),roofx=.4,hcam=.02,hedge=.035,extras=[pk_x])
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
    if id=='mv':   # monospace familial des années 90
        return V2(4.75,1.86,col=(.12,.22,.36),cam=37,tz=.8,camh=1.7,
         topx=[(-2.375,.98,0),(-2.315,1.70,.09),(.45,1.725,.26),(1.34,1.02,.16),(2.20,.93,.14),(2.375,.76,0)],
         beltx=[(-2.375,1.0),(-1.2,.99),(0,.985),(1.3,.97),(2.375,.88)],
         botx=[(-2.375,.42),(-2.25,.32),(-1.95,.27),(1.95,.27),(2.25,.29),(2.375,.40)],
         widx=[(-2.375,.88),(-2.2,.92),(-1.2,.93),(0,.93),(1.2,.93),(2.2,.915),(2.375,.86)],
         roofw=.86,crown=.03,tuck=.05,shl=.025,endF=(.28,.90,.04,3.4),endR=(.14,.95,.03,3.8),hcam=.03,hedge=.04,
         seamsx=[-1.05,-.05,.90],sidex=[(-2.16,-1.18),(-.98,-.12),(.02,.90)],screenx=[(-2.375,-2.315),(.45,1.34)],ghx=(-2.3,1.3),roofx=-.8,extras=[mv_x])
    if id=='ml':   # utilitaire militaire large et bas
        return V2(4.85,2.2,col=(.24,.27,.16),cam=37,tz=1.0,camh=1.9,
         topx=[(-2.425,1.34,0),(-2.37,1.90,.06),(.70,1.92,.10),(.90,1.50,.08),(2.34,1.40,.05),(2.425,1.20,0)],
         beltx=[(-2.425,1.46),(0,1.46),(2.425,1.40)],
         botx=[(-2.425,.72),(-2.3,.64),(-2.0,.60),(2.0,.60),(2.3,.64),(2.425,.72)],
         widx=[(-2.425,1.02),(-2.3,1.06),(-1.2,1.08),(0,1.08),(1.2,1.08),(2.3,1.06),(2.425,1.0)],
         roofw=.80,crown=.01,tuck=.02,shl=.012,tw=.3,rwid=.05,endF=(.12,.96,.02,4.4),endR=(.12,.96,.02,4.4),blackpillars=True,
         seamsx=[-.80,.12,.92],sidex=[(-.72,.05),(.20,.84)],screenx=[(-2.425,-2.37),(.70,.90)],ghx=(-2.35,.88),roofx=-.9,hcam=.012,hedge=.025,extras=[ml_x])
    if id=='ct':   # camion-citerne à cabine avancée
        return V2(7.0,2.45,col=(.75,.08,.06),cam=36,tz=1.5,camh=2.6,loftL=1.95,loftX=7.0/2-.975,
         topx=[(1.55,2.30,0),(1.61,2.88,.10),(3.12,2.93,.20),(3.41,1.56,.08),(3.50,1.30,0)],
         beltx=[(1.55,1.62),(3.5,1.58)],
         botx=[(1.55,.80),(1.65,.76),(3.4,.75),(3.5,.80)],
         widx=[(1.55,1.18),(1.7,1.21),(2.5,1.22),(3.3,1.21),(3.5,1.16)],
         roofw=.94,crown=.04,tuck=.03,shl=.02,tw=.3,endF=(.22,.93,.04,3.8),endR=(.08,.97,.02),blackbot=True,gdepth_in=.01,
         seamsx=[2.40],sidex=[(1.80,2.32),(2.48,3.22)],screenx=[(3.15,3.41)],ghx=(1.65,3.4),roofx=2.1,hedge=.03,extras=[ct_x])
    if id=='sp':   # supercar en coin des années 80, moteur central
        return V2(4.45,1.95,col=(.85,.85,.82),cam=36,tz=.55,
         topx=[(-2.225,.86,0),(-2.17,.93,.05),(-.70,1.10,.22),(-.05,1.125,.2),(.60,.85,.14),(1.45,.815,.2),(2.05,.70,.10),(2.225,.56,0)],
         beltx=[(-2.225,.86),(-.8,.84),(.4,.80),(2.225,.62)],
         botx=[(-2.225,.30),(-2.05,.19),(-1.8,.16),(1.8,.16),(2.05,.18),(2.225,.28)],
         widx=[(-2.225,.92),(-1.9,.97),(-.8,.975),(0,.95),(.9,.96),(1.9,.93),(2.225,.86)],
         roofw=.72,crown=.04,tuck=.08,shl=.05,endF=(.40,.82,.05),endR=(.20,.88,.04),
         seamsx=[-.62,.50],sidex=[(-.55,.42)],screenx=[(-1.10,-.72),(-.02,.60)],ghx=(-1.05,.6),roofx=-.4,hedge=.03,extras=[sp_x])
    if id=='mk':   # monster truck : petite caisse de pick-up perchée sur des roues géantes
        return V2(4.9,2.6,col=(.12,.35,.75),cam=34,tz=1.6,camh=3.0,loftL=4.7,loftX=0,
         topx=[(-2.35,2.02,0),(-2.3,2.12,.04),(-.95,2.12,.04),(-.9,2.72,.08),(.55,2.74,.12),(.98,2.22,.10),(2.25,2.12,.06),(2.35,1.88,0)],
         beltx=[(-2.35,2.15),(0,2.16),(2.35,2.10)],
         botx=[(-2.35,1.62),(-2.2,1.56),(2.2,1.56),(2.35,1.62)],
         widx=[(-2.35,.93),(-2.2,.95),(0,.96),(2.2,.95),(2.35,.92)],
         roofw=.86,crown=.02,tuck=.02,shl=.02,tw=.3,endF=(.18,.93,.03,3.6),endR=(.10,.96,.02,3.6),blackpillars=True,
         seamsx=[-.88,.55],sidex=[(-.82,.50)],screenx=[(-.95,-.90),(.55,.95)],ghx=(-.9,.92),roofx=-.2,hedge=.03,extras=[mk_x])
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
    roofu=dict(x4=.27,bs=.62,tw=.2,dp=.45,rd=.45,ml=.4,mv=.35,mx=.45).get(vid,(S['gh'][0]+S['gh'][1])/2)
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
