"""Blender: original vehicle designs (no brands) built from lofted cross-sections, subdivided, with wheel wells, glass,
lamps, grille, bumpers, mirrors, door seams, Blender-textured tyres/rims; studio 3/4 renders for drafts."""
import bpy, time, bmesh, math, sys, os, random
import numpy as np
from mathutils import Vector
OUT='/home/claude/drafts';TEX='/home/claude/tex'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
WHICH=args[0].split(',') if args else ['rc']
SPP=int(os.environ.get('SPP','40'));RX=int(os.environ.get('RX','900'))

def lerpf(keys):
    ks=sorted(keys);xs=np.array([k[0] for k in ks]);ys=np.array([k[1] for k in ks])
    return lambda u: float(np.interp(u,xs,ys))

# ---------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
    sc.render.resolution_x=RX;sc.render.resolution_y=int(RX*.56);sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];sky=nt.nodes.new('ShaderNodeTexSky')
    try:sky.sky_type='MULTIPLE_SCATTERING'
    except Exception:pass
    sky.sun_elevation=math.radians(32);sky.sun_rotation=math.radians(-35);nt.links.new(sky.outputs[0],bg.inputs['Color']);bg.inputs['Strength'].default_value=.11
    sun=bpy.data.lights.new('sun','SUN');sun.energy=2.4;sun.angle=math.radians(2.5);so=bpy.data.objects.new('sun',sun);so.rotation_euler=(math.radians(58),0,math.radians(-35+180));sc.collection.objects.link(so)
    ar=bpy.data.lights.new('fill','AREA');ar.energy=350;ar.size=6;ao=bpy.data.objects.new('fill',ar);ao.location=(-3,6,5);ao.rotation_euler=(math.radians(-50),0,math.radians(200));sc.collection.objects.link(ao)
    # ground: worn asphalt-ish
    bpy.ops.mesh.primitive_plane_add(size=60);g=bpy.context.object;gm=bpy.data.materials.new('ground');gm.use_nodes=True;b=gm.node_tree.nodes['Principled BSDF']
    nz=gm.node_tree.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=40;ramp=gm.node_tree.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.035,.034,.032,1);ramp.color_ramp.elements[1].color=(.07,.068,.065,1)
    gm.node_tree.links.new(nz.outputs['Fac'],ramp.inputs[0]);gm.node_tree.links.new(ramp.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.85;g.data.materials.append(gm)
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
def boxuv(o):
    # per-face 0..1 UVs so lamp textures map once on each face
    me=o.data
    if not me.uv_layers:me.uv_layers.new()
    uv=me.uv_layers.active
    for p in me.polygons:
        n=p.normal;ax=max(range(3),key=lambda i:abs(n[i]));a,b=[i for i in range(3) if i!=ax]
        cs=[me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices];mn=[min(c[k] for c in cs) for k in(a,b)];mx=[max(c[k] for c in cs) for k in(a,b)]
        for li in p.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co;uv.data[li].uv=((c[a]-mn[0])/max(1e-6,mx[0]-mn[0]),(c[b]-mn[1])/max(1e-6,mx[1]-mn[1]))
def link(o):bpy.context.scene.collection.objects.link(o);return o
def mesh_from(name,V,F,mats=None,fm=None,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in V],[],[tuple(f) for f in F]);me.update()
    o=link(bpy.data.objects.new(name,me))
    if mats:
        for m in mats:me.materials.append(m)
        if fm is not None:
            for p,i in zip(me.polygons,fm):p.material_index=i
    for p in me.polygons:p.use_smooth=smooth
    return o
def box(name,sx,sy,sz,loc,mat,bev=.01,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot);o=bpy.context.object;o.name=name;o.scale=(sx,sy,sz);bpy.ops.object.transform_apply(scale=True,location=False,rotation=False)
    if name in('hl','tl','lamp'):boxuv(o)
    if bev>0:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=(2 if EXPORT else 3);b.limit_method='ANGLE'
    o.data.materials.append(mat);bpy.ops.object.shade_smooth();return o
def cyl(name,r,depth,loc,rot,mat,v=32,bev=0.):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=depth,location=loc,rotation=rot,vertices=v);o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    if bev>0:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=(2 if EXPORT else 3);b.limit_method='ANGLE'
    bpy.ops.object.shade_smooth();return o

# ---------------------------------------------------------------- body loft
def loft_body(S,mats):
    """S: spec. Cross-sections along x (rear->front), mirrored in y. Face material: 0 paint, 1 glass, 2 black trim"""
    L=S['L'];top=lerpf(S['top']);belt=lerpf(S['belt']);bot=lerpf(S['bot']);wid=lerpf(S['wid']);rw=S.get('roofw',.84)
    N=S.get('N',int(os.environ.get('NSEC','72')));bnd=[v for ab in S.get('screens',[])+S.get('side',[]) for v in ab]+list(S['gh'])
    base=list(np.linspace(.025,.975,N));base=[u for u in base if min([abs(u-b) for b in bnd]+[1])>.35/N]
    us=np.array(sorted(set([0,.004,.012,.988,.996,1]+base+[b for b in bnd if .012<b<.988])))
    gh=S['gh']  # greenhouse u-range (where the roof rises above the belt)
    secs=[]
    for u in us:
        zb,zm,zt,w=bot(u),belt(u),top(u),wid(u)
        endk=min(u,1-u)/.012 if min(u,1-u)<.012 else 1.
        hasg=zt>zm+.06
        wr=w*(rw if hasg else .9)
        crown=S.get('crown',.025)*(1 if hasg else .6)
        P=[(0,zb),(w*.8,zb),(w*.95,zb+.035),(w*.995,zb+.22*(zm-zb)),(w*1.0,zb+.62*(zm-zb)),(w*.995,zm-.025),(w*.975,zm)]
        if hasg:P+= [(w*.935,zm+.035),(wr,zt-.07),(wr*.87,zt-.012),(wr*.45,zt+crown*.8),(0,zt+crown)]
        else:P+= [(w*.95,zt-.012),(w*.72,zt+crown*.5),(0,zt+crown)]
        while len(P)<12:P.insert(-1,((P[-2][0]+P[-1][0])/2,(P[-2][1]+P[-1][1])/2))
        if endk<1:P=[(y*max(endk,.0),zb+(z-zb)*1.0) for y,z in P]
        secs.append((u,P))
    V=[];F=[];FM=[];n=len(secs[0][1]);ring=2*n-2
    LL=S.get('loftL',L);x0=S.get('loftX',0)-LL/2
    for u,P in secs:
        x=x0+u*LL
        half=[(x,y,z) for y,z in P]
        full=half+[(x,-y,z) for (_,y,z) in reversed(half[1:-1])]
        V+=full
    def matfor(u,k,z=9.):
        # k index along the half-section (0 bottom centre ... n-1 roof centre)
        if gh[0]<=u<=gh[1]:
            if k>=8:   # roof / screens (k=8 stays body colour: pillars / roof edge)
                for a,b in S.get('screens',[]):
                    if a<=u<=b and k>=9 and z>belt(u)+.05:return 1
                return 0
            if k==7:   # side glass band
                for a,b in S.get('side',[]):
                    if a<=u<=b:return 1
                return 2 if S.get('blackpillars') else 0
        if k in (0,1) and S.get('blackbot',True):return 2
        return 0
    m=len(secs)
    for i in range(m-1):
        for j in range(ring):
            a=i*ring+j;b=i*ring+(j+1)%ring;c=(i+1)*ring+(j+1)%ring;d=(i+1)*ring+j
            F.append((a,d,c,b))
            uu=(secs[i][0]+secs[i+1][0])/2;kk=j if j<n-1 else ring-1-j;zz=(V[a][2]+V[b][2]+V[c][2]+V[d][2])/4
            FM.append(matfor(uu,kk,zz))
    # caps
    F.append(tuple(range(ring-1,-1,-1)));FM.append(0)
    F.append(tuple((m-1)*ring+j for j in range(ring)));FM.append(0)
    o=mesh_from('body',V,F,mats,FM)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free();o.data.update()
    sd=o.modifiers.new('sd','SUBSURF');sd.levels=sd.render_levels=int(os.environ.get('SUBD','2'))
    bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.modifier_apply(modifier='sd')
    return o

def cut(o,cutter):
    b=o.modifiers.new('cut','BOOLEAN');b.operation='DIFFERENCE';b.object=cutter;b.solver='EXACT'
    bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='cut');bpy.data.objects.remove(cutter)

# ---------------------------------------------------------------- wheels
def wheel(x,y,r,wd,side,TM,RM,dark):
    # tyre: lathe profile with UVs matching the Blender tyre strip (v: .3-.7 tread)
    seg=64;prof=[];r0=r*.66;c=wd*.22
    for i in range(13):
        t=i/12
        if t<.3:rho=r0+(r-c-r0)*t/.3;yy=-wd/2+.01*math.sin(t/.3*math.pi);v=t
        elif t<=.7:a=(t-.3)/.4;yy=-wd/2+c+(wd-2*c)*a;rho=r-.004*math.sin(a*math.pi*6)**2;v=t
        else:rho=r-c-(r-c-r0)*(t-.7)/.3;yy=wd/2;v=t
        if .3<=t<=.7:pass
        prof.append((rho,yy,v))
    # proper rounded shoulders
    prof=[(r0,-wd/2,0),(r*.9,-wd/2-.01,.15),(r-c*.4,-wd/2+.02,.3),(r,-wd/2+c,.36),(r,0,.5),(r,wd/2-c,.64),(r-c*.4,wd/2-.02,.7),(r*.9,wd/2+.01,.85),(r0,wd/2,1)]
    V=[];F=[];UV=[]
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
    # rim disc with Blender steel-wheel texture
    bpy.ops.mesh.primitive_circle_add(vertices=48,radius=r0*1.02,fill_type='NGON',location=(x,y+side*(wd/2-.035),r),rotation=(-side*math.pi/2,0,0));d=bpy.context.object
    me=d.data;uvl=me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            co=me.vertices[me.loops[li].vertex_index].co;uvl.data[li].uv=(co.x/(2*r0*1.02)+.5,co.y/(2*r0*1.02)+.5)
    me.materials.append(RM)
    cyl('barrel',r0*.97,wd*.45,(x,y,r),(math.pi/2,0,0),dark,40)

# ---------------------------------------------------------------- vehicle assembly
def build(S):
    sc=reset();random.seed(3)
    L,W=S['L'],S['W']
    PA=paint_mat(S['col']);GL=M('glass',(.015,.02,.025),0,.03,coat=0);TR=M('trim',(.012,.012,.013),0,.55);CH=M('chrome',(.9,.9,.92),1,.08)
    LH=lamp_mat('lamp',f'{TEX}/lamp_head.jpg',1.2);LT=lamp_mat('tail',f'{TEX}/lamp_tail.jpg',.9);LO=M('ind',(1,.45,.05),0,.2,emit=(1,.45,.05),es=.6)
    DK=M('dark',(.02,.02,.02),0,.7);RB=M('rubber',(.03,.03,.03),0,.8)
    TM=img_mat('tyre',f'{TEX}/tire_a.jpg',f'{TEX}/tire_n.jpg',.9,0,1.2);RM=img_mat('rim',f'{TEX}/rim_a.jpg',f'{TEX}/rim_n.jpg',.35,.8,1.)
    body=loft_body(S,[PA,GL,TR])
    G=GAME[S['id']];S['wb']=G['wb'];S['wr']=G['wr'];S['ww']=G['ww'];a=G['wb']*(1-G['cgF']);xf=a;xr=a-G['wb']
    axles=[xf]+([xr+.7,xr-.7] if G.get('tandem') else [xr]);S['xr']=xr;S['xf']=xf;S['axles']=axles;wr=S['wr'];ww=S['ww'];hw=S['W']/2
    S['wy']=hw-.42*ww;inner=S['wy']-ww/2-.06;outer=hw+.3
    for x in axles:
        for side in(1,-1):
            c=cyl('well',wr+.07,outer-inner,(x,side*(inner+outer)/2,wr+.02),(math.pi/2,0,0),DK,48);cut(body,c)
    # wheel-well cavity faces -> black trim
    me=body.data
    for pq in me.polygons:
        c=pq.center
        for x in axles:
            if math.hypot(c.x-x,c.z-(wr+.02))<wr+.076 and abs(c.y)>inner-.02:pq.material_index=2;break
    # door seams (thin grooves) and shut lines
    for u0 in S.get('seams',[]):
        LL=S.get('loftL',L);x=S.get('loftX',0)-LL/2+u0*LL;zb=lerpf(S['bot'])(u0)+.1;zt=lerpf(S['belt'])(u0)+.01;w=lerpf(S['wid'])(u0)
        for side in(1,-1):
            c=box('seam',.007,.14,zt-zb,(x,side*(w+.05),(zb+zt)/2),DK,0);cut(body,c)
    if not EXPORT:
        for x in axles:
            for side in(1,-1):wheel(x,side*S['wy'],wr,ww,side,TM,RM,DK)
    S['body']=body
    mm=dict(PA=PA,GL=GL,TR=TR,CH=CH,LH=LH,LT=LT,LO=LO,DK=DK,RB=RB)
    for f in S.get('extras',[]):f(S,mm)
    finish(S,mm)
    # camera
    cd=bpy.data.cameras.new('c');cd.lens=50;cam=link(bpy.data.objects.new('c',cd));sc.camera=cam
    dist=max(L,3.5)*1.45+2.2;ang=math.radians(S.get('cam',38))
    cam.location=(math.cos(ang)*dist,-math.sin(ang)*dist,S.get('camh',1.55));tgt=Vector((L*.03,0,S.get('tz',.7)))
    cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
    return sc,cam,tgt,dist

def cut_shell(body,x,S):pass
EXH={'rc':None,'sd':('r',.55,.3,2),'ht':('r',-.5,.3,1),'wg':('r',-.55,.3,1),'x4':('r',.6,.5,2),'jp':('r',-.6,.58,1),'rd':('r',-.66,.62,1),'pk':('r',-.72,.64,1),
 'tr':('s',1.45),'dp':('s',1.55),'tw':('s',.4),'bs':('r',-.8,.45,1)}
def rod(name,a,b,r,mat,v=12):
    a=Vector(a);b=Vector(b);d=b-a;o=cyl(name,r,d.length,(a+b)/2,(0,0,0),mat,v);o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized());return o
def interior(S,m):
    vid=S['id'];L=S['L'];top=lerpf(S['top']);belt=lerpf(S['belt']);bot=lerpf(S['bot']);wid=lerpf(S['wid'])
    LL=S.get('loftL',L);x0=S.get('loftX',0)-LL/2;xu=lambda x:min(1,max(0,(x-x0)/LL))
    scr=sorted(S.get('screens',[]),key=lambda ab:ab[0]);fr=scr[-1];xb=ux(S,fr[1])
    SEAT=M('seatm',(.05,.048,.046),0,.85);DASH=M('dashm',(.022,.022,.024),0,.55);SUIT=M('suit',(.55,.1,.04),0,.75);HELM=M('helmet',(.8,.79,.75),.1,.22,coat=.8)
    truck=vid in('tr','dp','tw','bs');xs=xb-(1.25 if not truck else 1.2 if vid=='bs' else 1.0);us=xu(xs);roof=top(us);hw=wid(us)*.98;floor=bot(us)+.1
    zh=min(roof-.36,floor+1.25) if vid=='bs' else roof-(.3 if truck else .2)
    yd=hw*.46;zsh=zh-.27;zhip=zh-.8;st=max(floor+.08,zhip-.04)
    xd=xb-.28;box('dash',.5,2*hw*.84,.2,(xd,0,belt(xu(xd))-.07),DASH,.03)
    for sd in(1,-1):
        box('seat',.48,.46,.12,(xs-.02,sd*yd,st-.06),SEAT,.03);box('seat',.12,.46,.62,(xs-.28,sd*yd,st+.28),SEAT,.035,(0,math.radians(-14),0))
    xr=xs-.95
    if not truck and ux(S,S['gh'][0])<xr-.3:
        box('seat',.45,2*hw*.78,.12,(xr,0,st-.04),SEAT,.03);box('seat',.12,2*hw*.78,.55,(xr-.25,0,st+.26),SEAT,.035,(0,math.radians(-14),0))
    xw=xs+.4;zw=zsh-.06
    bpy.ops.mesh.primitive_torus_add(major_radius=.17,minor_radius=.022,location=(xw,yd,zw),rotation=(0,math.radians(-63),0),major_segments=24,minor_segments=6);o=bpy.context.object;o.name='stw';o.data.materials.append(m['DK']);bpy.ops.object.shade_smooth()
    rod('stcol',(xw+.02,yd,zw-.02),(xd-.05,yd,belt(xu(xd))-.14),.025,m['DK'])
    box('drv',.24,.38,zsh-zhip+.12,(xs-.07,yd,(zsh+zhip)/2+.02),SUIT,.08,(0,math.radians(-12),0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.14,location=(xs-.03,yd,zh),segments=16,ring_count=10);o=bpy.context.object;o.name='helm';o.data.materials.append(HELM);bpy.ops.object.shade_smooth()
    box('visor',.06,.2,.075,(xs+.095,yd,zh+.005),m['DK'],.02)
    for s2 in(1,-1):
        rod('arm',(xs-.03,yd+s2*.18,zsh-.02),(xw-.04,yd+s2*.15,zw+.03),.045,SUIT,8)
        box('leg',.46,.13,.13,(xs+.2,yd+s2*.1,st+.06),SUIT,.03);box('leg',.12,.12,max(.2,st-floor),(xs+.44,yd+s2*.1,(st+floor)/2),SUIT,.03)
    if vid=='bs':
        x=xs-1.0
        while x>-L/2+1.1:
            for sd in(1,-1):box('seat',.1,hw*.78,.5,(x,sd*hw*.5,floor+.6),SEAT,.02)
            x-=.85
def finish(S,m):
    interior(S,m)
    L=S['L'];W=S['W'];e=EXH[S['id']]
    if e is None:S['exh']=(-L/2-.1,.4,.32)
    elif e[0]=='r':
        for s in((1,-1) if e[3]==2 else (1,)):cyl('exh',.042,.2,(-L/2-.03,s*e[1],e[2]),(0,math.pi/2,0),m['CH'],16)
        S['exh']=(-L/2-.12,e[1],e[2])
    else:
        x=e[1]+.15;top=lerpf(S['top'])(.5)+.45;cyl('stack',.075,top-1.0,(x,W/2+.08,(top+1.0)/2),(0,0,0),m['CH'],16);cyl('stackb',.03,.3,(x,W/2,1.4),(0,math.pi/2,0),m['CH'],8)
        S['exh']=(x,W/2+.08,top+.08)
    if S['id'] in('tr','dp','tw'):
        for s in(1,-1):box('tl',.05,.3,.14,(-L/2+(.04 if S['id']!='tr' else -.03),s*(W/2-.28),1.15 if S['id']!='tr' else 1.25),m['LT'],.012)

def render(sc,cam,tgt,dist,name,views=((38,1.55),(-145,1.7),('far',0))):
    files=[]
    for k,(a,h) in enumerate(views):
        if a=='far':cam.location=(-17*.55,-4,25*.55);cam.data.lens=50;tgt=Vector((1.0,0,.6))
        else:ang=math.radians(a);cam.location=(math.cos(ang)*dist,-math.sin(ang)*dist,h)
        cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'{OUT}/{name}_{k}.png';bpy.ops.render.render(write_still=True);files.append(sc.render.filepath);print('rendered',name,k,flush=True)
    return files

# ---------------------------------------------------------------- detail helpers (placed in world coords)
def lamp_pair(x,y,z,w,h,mat,frame,round_=False,dx=.03):
    for s in(1,-1):
        if round_:o=cyl('lamp',h/2,dx*2,(x,s*y,z),(0,math.pi/2,0),mat,32,.004);cyl('bezel',h/2+.015,dx*1.6,(x-.005,s*y,z),(0,math.pi/2,0),frame,32)
        else:o=box('lamp',dx*2,w,h,(x,s*y,z),mat,.008);boxuv(o);box('bezel',dx*1.7,w+.025,h+.025,(x-.006,s*y,z),frame,.006)
def grille(x,y,z,w,h,frame,bars,vertical=False,n=8):
    box('grille',.04,w,h,(x-.01,0,z),M('grillebg',(.008,.008,.008),0,.6),.006)
    for i in range(n):
        if vertical:box('bar',.03,.014,h*.9,(x+.012,-w/2+(i+.5)*w/n,z),bars,.003)
        else:box('bar',.03,w*.96,.014,(x+.012,0,z-h/2+(i+.5)*h/n),bars,.003)
    box('gframe',.035,w+.04,h+.04,(x-.004,0,z),frame,.01)
def mirrors(x,y,z,mat):
    for s in(1,-1):box('mir',.08,.16,.11,(x,s*(y+.1),z),mat,.02);box('arm',.04,.1,.03,(x+.02,s*(y+.02),z-.03),mat,.008)
def handles(xs,y,z,mat):
    for x in xs:
        for s in(1,-1):box('hdl',.14,.02,.03,(x,s*y,z),mat,.008)


def ux(S,u):LL=S.get('loftL',S['L']);return S.get('loftX',0)-LL/2+u*LL
def wipers(S,m,n=2,u=None,span=.42):
    u=S['gh'][1]+.004 if u is None else u;x=ux(S,u)+.04;z=lerpf(S['top'])(u)+.035
    for i in range(n):box('wiper',.025,span,.02,(x,(-.5+i*1.0)*span*1.05 if n>1 else 0,z),m['TR'],.004,(0,0,math.radians(8)))
def sunroof(S,m,u0,u1,w=.5):
    x0,x1=ux(S,u0),ux(S,u1);z=lerpf(S['top'])((u0+u1)/2)+S.get('crown',.025)+.004;box('sunroof',x1-x0,w*2,.012,((x0+x1)/2,0,z),m['GL'],.01);box('sunframe',x1-x0+.05,w*2+.05,.008,((x0+x1)/2,0,z-.003),m['TR'],.005)
def antenna(x,y,z,m):cyl('ant',.004,.7,(x,y,z+.35),(0,math.radians(-8),0),m['TR'],6)
def beacon(x,y,z,col=(1,.45,.05)):cyl('beac',.07,.12,(x,y,z+.06),(0,0,0),M('beac%.1f'%col[2],col,0,.2,emit=col,es=2.5),16,.01)
def mudflaps(S,m):
    for x in[S['axles'][-1]]:
        for s in(1,-1):box('flap',.02,.4,.45,(x-S['wr']-.12,s*(S['W']/2-.22),.4),m['TR'],.004)
def vents(x,z,w,m,n=4,dx=.07):
    for i in range(n):box('vent',.04,w,.012,(x-i*dx,0,z),m['TR'],.004)
# ---------------------------------------------------------------- vehicle specs (original designs, no brands)
def V2(L,W,**k):d=dict(L=L,W=W,cam=37,tz=.75);d.update(k);return d
GAME={'x4':dict(wb=2.92,cgF=.5,wr=.44,ww=.34),'jp':dict(wb=2.4,cgF=.5,wr=.43,ww=.34),'rd':dict(wb=2.8,cgF=.5,wr=.44,ww=.32),'pk':dict(wb=3.4,cgF=.5,wr=.46,ww=.36),
 'rc':dict(wb=2.72,cgF=.48,wr=.34,ww=.28),'sd':dict(wb=3.05,cgF=.52,wr=.36,ww=.3),'ht':dict(wb=2.5,cgF=.58,wr=.33,ww=.27),'wg':dict(wb=2.75,cgF=.52,wr=.33,ww=.28),
 'tr':dict(wb=4.0,cgF=.46,wr=.54,ww=.38,tandem=1),'dp':dict(wb=4.2,cgF=.5,wr=.58,ww=.42,tandem=1),'tw':dict(wb=3.9,cgF=.47,wr=.52,ww=.38),'bs':dict(wb=4.9,cgF=.5,wr=.5,ww=.34)}
EXPORT=os.environ.get('EXPORT')=='1'
def SPEC(id):
    S=SPEC0(id);S['id']=id;return S
def SPEC0(id):
    if id=='rc':   # fastback muscle coupe
        return V2(4.55,1.9,col=(.5,.03,.02),ohr=.98,wb=2.72,wr=.34,ww=.27,cam=36,tz=.62,seams=[.47,.63],
         top=[(0,.58),(.015,.8),(.06,.83),(.2,.86),(.24,.9),(.48,1.26),(.6,1.28),(.665,.93),(.72,.89),(.93,.83),(.975,.76),(1,.5)],
         belt=[(0,.8),(.5,.84),(.7,.86),(1,.8)],bot=[(0,.3),(.06,.2),(.94,.2),(1,.3)],
         wid=[(0,.84),(.08,.93),(.3,.95),(.75,.95),(.95,.9),(1,.82)],roofw=.78,gh=(.24,.67),screens=[(.25,.46),(.605,.665)],side=[(.47,.62)],extras=[rc_x])
    if id=='sd':   # 70s full-size saloon
        return V2(5.4,2.0,col=(.06,.13,.08),ohr=1.25,wb=3.05,wr=.36,ww=.25,cam=35,tz=.65,seams=[.395,.52,.625],
         top=[(0,.55),(.01,.86),(.06,.9),(.26,.94),(.3,.98),(.39,1.36),(.61,1.38),(.69,.98),(.74,.95),(.96,.9),(.99,.8),(1,.45)],
         belt=[(0,.9),(.5,.93),(1,.9)],bot=[(0,.3),(.05,.26),(.95,.26),(1,.3)],
         wid=[(0,.94),(.05,.99),(.5,1.0),(.95,.99),(1,.95)],roofw=.82,gh=(.3,.7),screens=[(.3,.385),(.615,.695)],side=[(.4,.515),(.525,.615)],extras=[sd_x])
    if id=='ht':   # boxy 80s hot hatch
        return V2(3.95,1.8,col=(.75,.72,.68),ohr=.62,wb=2.5,wr=.33,ww=.24,cam=38,tz=.7,seams=[.33,.62],
         top=[(0,.7),(.012,1.14),(.04,1.27),(.11,1.33),(.58,1.35),(.64,1.28),(.73,.9),(.95,.83),(.99,.74),(1,.45)],
         belt=[(0,.89),(.5,.88),(1,.85)],bot=[(0,.3),(.05,.26),(.95,.26),(1,.3)],
         wid=[(0,.86),(.05,.89),(.5,.9),(.95,.89),(1,.85)],roofw=.86,gh=(.03,.73),screens=[(.02,.11),(.635,.73)],side=[(.12,.31),(.34,.61)],crown=.015,extras=[ht_x])
    if id=='wg':   # square nordic estate
        return V2(4.8,1.82,col=(.42,.46,.5),ohr=1.02,wb=2.77,wr=.33,ww=.23,cam=38,tz=.75,seams=[.22,.44,.67],
         top=[(0,.72),(.012,1.36),(.03,1.44),(.62,1.45),(.68,1.4),(.755,.98),(.8,.95),(.97,.9),(.99,.72),(1,.45)],
         belt=[(0,.95),(.5,.95),(1,.92)],bot=[(0,.3),(.05,.24),(.95,.24),(1,.3)],
         wid=[(0,.86),(.04,.9),(.5,.91),(.96,.89),(1,.84)],roofw=.86,gh=(.02,.76),screens=[(.02,.06),(.69,.76)],side=[(.04,.21),(.23,.43),(.45,.66)],crown=.015,extras=[wg_x])
    if id=='x4':   # full-size luxury 4x4
        return V2(4.9,2.02,col=(.05,.07,.06),ohr=.98,wb=2.92,wr=.44,ww=.3,cam=37,tz=.95,camh=1.8,seams=[.26,.48,.71],
         top=[(0,.85),(.01,1.62),(.03,1.8),(.64,1.83),(.71,1.76),(.77,1.2),(.81,1.16),(.97,1.12),(.99,1.0),(1,.6)],
         belt=[(0,1.2),(.5,1.18),(1,1.15)],bot=[(0,.5),(.06,.46),(.94,.46),(1,.5)],
         wid=[(0,.95),(.05,1.0),(.5,1.01),(.95,1.0),(1,.95)],roofw=.88,gh=(.02,.77),screens=[(.02,.05),(.71,.77)],side=[(.04,.25),(.27,.47),(.49,.7)],crown=.02,blackpillars=True,extras=[x4_x])
    if id=='jp':   # short 2-door off-roader
        return V2(3.95,1.88,col=(.2,.27,.14),ohr=.7,wb=2.4,wr=.43,ww=.3,cam=38,tz=.95,camh=1.8,seams=[.36,.66],
         top=[(0,1.0),(.012,1.8),(.04,1.86),(.62,1.88),(.66,1.82),(.7,1.3),(.97,1.24),(.99,1.1),(1,.75)],
         belt=[(0,1.3),(1,1.28)],bot=[(0,.55),(.05,.5),(.95,.5),(1,.55)],
         wid=[(0,.9),(.04,.94),(.96,.93),(1,.9)],roofw=.92,gh=(.02,.7),screens=[(.02,.045),(.665,.7)],side=[(.05,.33),(.38,.64)],crown=.012,extras=[jp_x])
    if id=='rd':   # expedition wagon
        return V2(4.6,1.9,col=(.62,.55,.4),ohr=.85,wb=2.8,wr=.44,ww=.3,cam=37,tz=1.0,camh=1.9,seams=[.27,.5,.74],
         top=[(0,1.05),(.012,1.88),(.04,1.95),(.7,1.96),(.74,1.9),(.78,1.32),(.97,1.26),(.99,1.12),(1,.8)],
         belt=[(0,1.32),(1,1.3)],bot=[(0,.58),(.05,.54),(.95,.54),(1,.58)],
         wid=[(0,.92),(.04,.95),(.96,.94),(1,.91)],roofw=.93,gh=(.02,.78),screens=[(.02,.045),(.745,.78)],side=[(.05,.25),(.29,.48),(.52,.73)],crown=.012,extras=[rd_x])
    if id=='pk':   # wide-body desert raid pickup
        return V2(5.6,2.18,col=(.78,.78,.76),ohr=1.25,wb=3.4,wr=.46,ww=.36,cam=36,tz=.95,camh=1.9,seams=[.56,.7],
         top=[(0,1.0),(.01,1.28),(.4,1.3),(.405,1.36),(.42,1.86),(.66,1.9),(.7,1.82),(.75,1.38),(.8,1.34),(.97,1.28),(.99,1.12),(1,.7)],
         belt=[(0,1.28),(.4,1.3),(.45,1.32),(1,1.3)],bot=[(0,.62),(.06,.55),(.94,.55),(1,.62)],
         wid=[(0,1.0),(.05,1.05),(.5,1.06),(.95,1.04),(1,.98)],roofw=.84,gh=(.41,.76),screens=[(.415,.43),(.69,.76)],side=[(.43,.55),(.565,.69)],crown=.02,blackpillars=True,extras=[pk_x])
    if id=='tr':   # cab-over box truck, 6 wheels
        return V2(6.8,2.4,col=(.85,.84,.8),ohr=1.55,wb=4.0,wr=.54,ww=.36,tandem=1.25,cam=36,tz=1.5,camh=2.6,loftL=1.95,loftX=6.8/2-.975,seams=[.45],
         top=[(0,2.8),(.06,2.92),(.8,2.92),(.88,2.78),(.97,1.7),(.99,1.4),(1,.85)],belt=[(0,1.62),(1,1.6)],bot=[(0,.8),(.05,.75),(.95,.75),(1,.8)],
         wid=[(0,1.17),(.05,1.2),(.95,1.19),(1,1.15)],roofw=.95,gh=(.05,.98),screens=[(.875,.985)],side=[(.12,.42),(.48,.84)],crown=.02,blackbot=True,extras=[tr_x])
    if id=='dp':   # cab-over dump truck
        return V2(7.2,2.45,col=(.85,.5,.05),ohr=1.6,wb=4.2,wr=.58,ww=.4,tandem=1.35,cam=36,tz=1.5,camh=2.6,loftL=2.05,loftX=7.2/2-1.025,seams=[.45],
         top=[(0,2.85),(.06,2.98),(.8,2.98),(.88,2.82),(.97,1.75),(.99,1.45),(1,.9)],belt=[(0,1.68),(1,1.65)],bot=[(0,.85),(.05,.8),(.95,.8),(1,.85)],
         wid=[(0,1.19),(.05,1.22),(.95,1.21),(1,1.17)],roofw=.95,gh=(.05,.98),screens=[(.875,.985)],side=[(.12,.42),(.48,.84)],crown=.02,extras=[dp_x])
    if id=='tw':   # tow truck with boom
        return V2(6.6,2.4,col=(.9,.9,.88),ohr=1.5,wb=3.9,wr=.52,ww=.34,cam=34,tz=1.4,camh=2.5,loftL=2.9,loftX=6.6/2-1.45,seams=[.3],
         top=[(0,2.55),(.05,2.62),(.3,2.64),(.36,2.56),(.45,1.75),(.5,1.7),(.95,1.62),(.99,1.4),(1,.95)],belt=[(0,1.66),(.45,1.66),(1,1.6)],bot=[(0,.82),(.05,.78),(.95,.78),(1,.82)],
         wid=[(0,1.17),(.05,1.2),(.95,1.18),(1,1.12)],roofw=.9,gh=(.02,.45),screens=[(.36,.45)],side=[(.06,.3)],crown=.02,extras=[tw_x])
    if id=='bs':   # coach bus
        sides=[(.04+i*.105,.04+i*.105+.09) for i in range(8)]
        return V2(8.4,2.45,col=(.85,.68,.08),ohr=2.0,wb=4.9,wr=.5,ww=.32,cam=32,tz=1.5,camh=2.6,seams=[],
         top=[(0,2.9),(.015,3.08),(.05,3.12),(.95,3.12),(.975,3.0),(.992,1.4),(1,.9)],belt=[(0,1.55),(1,1.5)],bot=[(0,.55),(.03,.47),(.97,.47),(1,.55)],
         wid=[(0,1.17),(.03,1.22),(.97,1.22),(1,1.18)],roofw=.96,gh=(.01,.992),screens=[(.965,.992),(.0,.02)],side=sides,crown=.03,extras=[bs_x])
    raise KeyError(id)

def bumpers(S,m,zf,zr,mat,h=.14,d=.12,wf=None):
    L=S['L'];w=(wf or S['W']*.92);box('bumper',d,w,h,(L/2,0,zf),mat,.03);box('bumpr',d,w,h,(-L/2,0,zr),mat,.03)
def rc_x(S,m):
    L=S['L'];xf=L/2;grille(xf-.06,0,.66,1.3,.26,m['CH'],m['TR'],False,6);lamp_pair(xf-.05,.5,.66,.2,.17,m['LH'],m['CH'],True)
    bumpers(S,m,.45,.5,m['CH'],.11,.12,1.72)
    for s in(1,-1):box('tl',.04,.55,.14,(-L/2+.02,s*.5,.7),m['LT'],.02)
    box('spoiler',.18,1.6,.03,(-L/2+.2,0,.87),m['TR'],.01);box('scoop',.45,.4,.06,(xf-.9,0,.89),m['TR'],.03)
    mirrors(.45,.92,.92,m['PA']);handles([-.05],.955,.84,m['CH']);box('stripe',2.2,.22,.004,(.25,0,.905),M('stripe',(.9,.9,.88),0,.3,coat=1),0)
    wipers(S,m);vents(xf-1.05,.9,.08,m,1);box('fuel',.1,.02,.1,(-L/2+.9,-.94,.86),m['CH'],.01)
    for s in(1,-1):cyl('exh',.045,.15,(-L/2-.04,s*.4,.32),(0,math.pi/2,0),m['CH'],16)
def sd_x(S,m):
    L=S['L'];xf=L/2;grille(xf-.03,0,.66,1.2,.26,m['CH'],m['CH'],True,16)
    for s in(1,-1):
        for k in(0,1):box('hl',.05,.17,.13,(xf-.03,s*(.64+k*.2),.67),m['LH'],.015)
    bumpers(S,m,.45,.48,m['CH'],.13,.12,1.98)
    for s in(1,-1):box('tl',.05,.7,.1,(-L/2+.03,s*.55,.72),m['LT'],.015)
    box('vinyl',1.25,1.6,.02,(-.12,0,1.375),M('vinyl',(.02,.02,.02),0,.6),.01)
    mirrors(.95,.98,1.0,m['CH']);handles([.45,-.3],1.0,.88,m['CH']);box('trimline',3.6,2.02,.03,(.1,0,.62),m['CH'],.01)
    wipers(S,m);box('orn',.12,.02,.06,(L/2-.15,0,.94),m['CH'],.008);antenna(-1.4,.7,.94,m)
    for s in(1,-1):box('wframe',1.25,.012,.025,(.05,s*.935,.945),m['CH'],.004)
def ht_x(S,m):
    L=S['L'];xf=L/2;box('frontband',.05,1.6,.24,(xf-.02,0,.69),m['TR'],.02)
    for s in(1,-1):box('hl',.05,.38,.16,(xf+.005,s*.56,.7),m['LH'],.012)
    bumpers(S,m,.45,.48,m['TR'],.16,.14,1.78)
    for s in(1,-1):box('tl',.05,.34,.2,(-L/2+.02,s*.6,.82),m['LT'],.015)
    box('spoil',.12,1.4,.03,(-L/2+.12,0,1.34),m['TR'],.01);mirrors(.6,.88,.98,m['TR']);handles([.12],.91,.86,m['TR'])
    wipers(S,m);box('rwiper',.3,.02,.02,(-L/2+.1,0,1.05),m['TR'],.004,(0,math.radians(70),0))
    for s in(1,-1):cyl('fog',.06,.04,(L/2+.08,s*.55,.48),(0,math.pi/2,0),m['LO'],16)
    for s in(1,-1):box('stripe',S['wb']-1.0,.005,.06,((S['xf']+S['xr'])/2,s*.905,.58),M('red',(.6,.02,.02),0,.3),0)
def wg_x(S,m):
    L=S['L'];xf=L/2;grille(xf-.03,0,.73,.75,.22,m['CH'],m['CH'],True,10)
    for s in(1,-1):box('hl',.05,.36,.2,(xf-.03,s*.62,.74),m['LH'],.015);box('ind',.05,.1,.2,(xf-.03,s*.84,.74),m['LO'],.01)
    bumpers(S,m,.47,.5,m['TR'],.17,.16,1.8)
    for s in(1,-1):box('tl',.05,.16,.62,(-L/2+.03,s*.78,1.05),m['LT'],.015)
    for s in(1,-1):box('rail',2.3,.05,.05,(-.85,s*.72,1.475),m['TR'],.015)
    mirrors(.85,.88,1.05,m['TR']);handles([.2,-.75],.92,.9,m['TR']);box('strip',3.4,1.83,.06,(.05,0,.62),m['TR'],.02)
    wipers(S,m);box('rwiper',.35,.02,.02,(-L/2+.06,0,1.15),m['TR'],.004,(0,math.radians(80),0));antenna(.9,.6,1.46,m)
def x4_x(S,m):
    L=S['L'];xf=L/2;grille(xf-.03,0,.96,1.05,.28,m['CH'],m['CH'],False,4)
    for s in(1,-1):box('hl',.05,.36,.13,(xf-.03,s*.74,.97),m['LH'],.02)
    box('bumper',.2,1.98,.3,(xf+.0,0,.66),m['PA'],.06);box('skid',.08,1.1,.1,(xf+.05,0,.5),m['CH'],.02);box('bumpr',.2,1.98,.28,(-L/2,0,.68),m['PA'],.06)
    for s in(1,-1):box('tl',.05,.12,.3,(-L/2+.03,s*.86,1.32),m['LT'],.015)
    mirrors(.9,.98,1.3,m['PA']);handles([.35,-.55],1.02,1.12,m['CH'])
    for s in(1,-1):box('step',1.9,.12,.05,(-.08,s*1.0,.48),m['CH'],.015)
    wipers(S,m,2,None,.5);sunroof(S,m,.4,.56,.45)
    for s in(1,-1):box('rail',2.6,.04,.04,(-.55,s*.82,1.875),m['CH'],.012)
def flares(S,m,mat,r=None,t=.09):
    for x in S['axles']:
        for s in(1,-1):
            bpy.ops.mesh.primitive_torus_add(major_radius=(r or S['wr']+.09),minor_radius=t,location=(x,s*(S['W']/2-.01),S['wr']+.02),rotation=(math.pi/2,0,0),major_segments=32,minor_segments=8)
            o=bpy.context.object;o.scale=(1,.55,1);o.data.materials.append(mat);bpy.ops.object.shade_smooth()
            c=box('half',3,3,3,(x,s*(S['W']/2),S['wr']+.02-1.5-.02),mat,0);cut(o,c)
def jp_x(S,m):
    L=S['L'];xf=L/2;lamp_pair(xf-.02,.6,1.08,.2,.2,m['LH'],m['CH'],True);grille(xf-.03,0,1.05,.7,.32,m['PA'],m['TR'],True,7)
    box('bumper',.14,1.95,.16,(xf+.04,0,.72),m['TR'],.03);box('bumpr',.12,1.9,.15,(-L/2,0,.75),m['TR'],.03);flares(S,m,m['TR'])
    for s in(1,-1):box('tl',.05,.1,.2,(-L/2+.03,s*.82,1.1),m['LT'],.015)
    spare(-L/2-.16,1.25,S['wr'],S['ww']);mirrors(.5,.94,1.4,m['TR']);handles([.1],.95,1.22,m['TR'])
    for s in(1,-1):box('hinge',.12,.02,.05,(.7,s*.95,1.18),m['TR'],.01)
    wipers(S,m,2,None,.4);box('wsframe',.06,1.74,.06,(ux(S,.7),0,1.3),m['TR'],.01)
    for s in(1,-1):box('latch',.06,.08,.04,(L/2-.25,s*.62,1.27),m['TR'],.008)
def rd_x(S,m):
    L=S['L'];xf=L/2;lamp_pair(xf-.02,.62,1.06,.2,.19,m['LH'],m['CH'],True);grille(xf-.03,0,1.06,.8,.3,m['TR'],m['TR'],False,5)
    box('bumper',.22,1.96,.22,(xf+.06,0,.76),m['TR'],.03);box('winch',.2,.4,.16,(xf+.12,0,.76),m['DK'],.02);box('bumpr',.14,1.9,.16,(-L/2,0,.78),m['TR'],.03)
    for s in(1,-1):box('tl',.05,.1,.2,(-L/2+.03,s*.84,1.1),m['LT'],.015)
    # roof rack with jerrycans + snorkel
    for s in(1,-1):
        box('rr',2.9,.05,.05,(-.45,s*.82,2.06),m['TR'],.01)
        for k in range(4):box('foot',.05,.05,.1,(-1.8+k*.9,s*.82,2.0),m['TR'],.005)
    for k in range(6):box('rrx',.05,1.7,.05,(-1.8+k*.55,0,2.06),m['TR'],.01)
    for k in range(3):box('can',.36,.17,.45,(-1.5+k*.22,.45,2.31),M('can',(.15,.25,.1),0,.5),.02)
    cyl('snork',.055,1.0,(xf-1.0,-.99,1.75),(0,0,0),m['DK'],12);box('snorkh',.18,.12,.12,(xf-1.0,-.99,2.27),m['DK'],.02)
    spare(-L/2-.16,1.35,S['wr'],S['ww']);mirrors(.6,.96,1.45,m['TR']);handles([.25,-.75],.96,1.2,m['TR'])
    wipers(S,m,2,None,.42)
    for k in range(2):cyl('rlamp',.09,.1,(ux(S,.74)-.1,-.35+k*.7,2.12),(0,math.pi/2,0),m['LH'],16)
def spare(x,z,r,w):
    cyl('spare',r*.95,w*.85,(x,0,z),(0,math.pi/2,0),M('rubber',(.03,.03,.03),0,.8),40,.04);cyl('sparec',r*.6,w*.9,(x-.01,0,z),(0,math.pi/2,0),M('chrome',(.9,.9,.92),1,.08),32)
def pk_x(S,m):
    L=S['L'];xf=L/2;grille(xf-.03,0,1.12,1.4,.34,m['TR'],m['TR'],False,3)
    for s in(1,-1):box('hl',.05,.32,.12,(xf-.04,s*.8,1.18),m['LH'],.02)
    for i in range(5):box('amber',.03,.05,.03,(xf-.02,-.3+i*.15,1.32),m['LO'],.005)
    box('bumper',.22,2.0,.22,(xf+.02,0,.75),m['TR'],.05);box('bumpr',.2,2.0,.2,(-L/2,0,.78),m['TR'],.05)
    for s in(1,-1):box('tl',.05,.1,.36,(-L/2+.03,s*.95,1.12),m['LT'],.015)
    flares(S,m,m['TR'],S['wr']+.13,.12);mirrors(.75,1.04,1.45,m['TR']);handles([.5,-.25],1.07,1.25,m['TR'])
    c=box('bedcut',2.1,1.86,.7,(-L/2+1.13,0,1.35),m['DK'],0);cut(S['body'],c);box('bedfloor',2.1,1.86,.04,(-L/2+1.13,0,1.02),m['DK'],0)
    box('rollbar',.08,1.8,.6,(-L/2+2.1,0,1.6),m['TR'],.02)
    wipers(S,m,2,None,.5);vents(L/2-.85,1.36,.5,m,5,.08);box('lbar',.12,1.4,.1,(ux(S,.69),0,1.96),M('lbarm',(.9,.9,.9),0,.2,emit=(1,1,.95),es=.8),.02)
    for k in range(6):box('rib',1.9,.03,.02,(-L/2+1.13,-.75+k*.3,1.05),m['TR'],.005)
    cyl('bedspare',S['wr']*.95,S['ww']*.85,(-L/2+1.5,0,1.25),(math.pi/2,0,0),M('rubber',(.03,.03,.03),0,.8),40,.04);mudflaps(S,m)
def cargo_box(S,m,x0,x1,z0,z1,mat,ribs=True):
    W=S['W']+.06;box('cargo',x1-x0,W,z1-z0,((x0+x1)/2,0,(z0+z1)/2),mat,.03)
    if ribs:
        for k in range(int((x1-x0)/.6)):box('rib',.05,W+.02,z1-z0-.1,(x0+.3+k*.6,0,(z0+z1)/2),mat,.01)
def chassis(S,m,x0,x1,z):
    for s in(1,-1):box('rail',x1-x0,.12,.25,((x0+x1)/2,s*.45,z),m['DK'],.01)
    for x in S['axles'][1:]:
        for s in(1,-1):box('guard',S['wr']*2.3,.45,.04,(x,s*(S['W']/2-.2),S['wr']*2+.12),m['DK'],.01)
def tr_x(S,m):
    L=S['L'];xf=L/2;cab0=xf-1.95;chassis(S,m,-L/2+.2,cab0+.2,.95);cargo_box(S,m,-L/2,cab0-.08,1.08,3.35,M('box',(.92,.92,.9),0,.4,coat=.5))
    for s in(1,-1):box('hl',.05,.3,.18,(xf+.02,s*.85,1.05),m['LH'],.02)
    grille(xf+.01,0,1.25,1.3,.3,m['TR'],m['TR'],False,4);box('bumper',.14,2.36,.3,(xf+.05,0,.85),m['DK'],.03)
    mirrors(xf-.25,1.25,2.2,m['TR']);handles([xf-.85],1.21,1.55,m['TR'])
    wipers(S,m,2,ux(S,.975),.8);box('deflector',.9,2.2,.25,(xf-.75,0,3.05),m['PA'],.04,(0,math.radians(-14),0))
    for k in range(5):beacon(xf-.35,-.8+k*.4,2.93,(1,.55,.1))
    mudflaps(S,m);box('fuelt',.9,.35,.4,(xf-2.4,-1.0,.95),m['CH'],.04)
    for s in(1,-1):box('step',.4,.18,.05,(xf-.75,s*1.15,.65),m['CH'],.01)
def dp_x(S,m):
    L=S['L'];xf=L/2;cab0=xf-2.05;chassis(S,m,-L/2+.2,cab0+.2,1.0)
    BM=M('bed',(.25,.25,.24),.6,.5);x0,x1=-L/2+.1,cab0-.15
    box('bedf',x1-x0,2.4,.1,((x0+x1)/2,0,1.3),BM,.02)
    for s in(1,-1):box('beds',x1-x0,.08,1.0,((x0+x1)/2,s*1.16,1.8),BM,.02)
    box('bedfr',.1,2.4,1.3,(x1,0,1.95),BM,.02);box('canopy',.9,2.4,.08,(x1+.25,0,2.6),BM,.02);box('bedr',.08,2.4,.95,(x0,0,1.8),BM,.02)
    for k in range(5):
        for s in(1,-1):box('rib',.06,.06,.95,(x0+.4+k*.7,s*1.22,1.8),BM,.01)
    for s in(1,-1):box('hl',.05,.3,.18,(xf+.02,s*.85,1.1),m['LH'],.02)
    grille(xf+.01,0,1.3,1.3,.3,m['TR'],m['TR'],False,4);box('bumper',.18,2.4,.32,(xf+.06,0,.9),m['DK'],.03);mirrors(xf-.25,1.27,2.25,m['TR'])
    wipers(S,m,2,ux(S,.975),.8);mudflaps(S,m)
    for k in range(3):beacon(xf-.4,-.5+k*.5,3.0,(1,.55,.1))
    box('gravel',x1-x0-.2,2.2,.25,((x0+x1)/2,0,1.45),M('gravel',(.22,.2,.17),0,.95),.08)
def tw_x(S,m):
    L=S['L'];xf=L/2;cab0=xf-2.9;chassis(S,m,-L/2+.1,cab0+.2,1.0)
    box('deck',cab0+L/2-.1,2.3,.12,((cab0-L/2)/2,0,1.25),M('deckm',(.3,.3,.3),.7,.4),.02)
    box('boombase',.6,.6,.7,(-L/2+.8,0,1.65),m['PA'],.03);box('boom',2.2,.2,.22,(-L/2+.4,0,2.3),M('boomc',(.9,.45,.02),0,.4),.02,(0,math.radians(-18),0))
    cyl('hook',.02,.9,(-L/2-.55,0,1.95),(0,0,0),m['DK'],8);box('lift',.3,1.6,.12,(-L/2-.2,0,.85),m['DK'],.02)
    box('lightbar',.25,1.5,.12,(cab0+.35,0,2.72),M('amberbar',(1,.5,.05),0,.3,emit=(1,.45,.05),es=.8),.03)
    for s in(1,-1):box('hl',.05,.28,.17,(xf-.02,s*.78,1.38),m['LH'],.02)
    grille(xf-.02,0,1.38,1.1,.42,m['CH'],m['CH'],True,12);box('bumper',.16,2.36,.26,(xf+.02,0,.95),m['CH'],.03);mirrors(cab0+1.95,1.22,2.1,m['CH'])
    wipers(S,m,2,None,.55)
    for s in(1,-1):box('toolbox',1.2,.4,.45,(cab0-.9,s*.98,1.05),m['CH'],.03);box('wheelchock',.3,.25,.15,(-L/2+1.6,s*.9,1.38),M('yel',(.9,.7,.05),0,.5),.02)
    for k in range(8):box('plate',.03,2.28,.01,(cab0-.4-k*.5,0,1.315),m['TR'],.003)
def bs_x(S,m):
    L=S['L'];xf=L/2
    for s in(1,-1):box('hl',.05,.32,.16,(xf+.01,s*.85,.95),m['LH'],.02);box('tl',.05,.2,.4,(-L/2-.01,s*.95,1.1),m['LT'],.015)
    box('bumper',.16,2.45,.3,(xf+.04,0,.7),m['DK'],.04);box('bumpr',.16,2.45,.3,(-L/2-.04,0,.72),m['DK'],.04)
    box('sign',.04,1.6,.22,(xf+.005,0,2.85),M('signm',(.05,.05,.05),0,.5,emit=(1,.6,.1),es=.6),.01)
    mirrors(xf-.1,1.28,2.3,m['DK'])
    for s in(1,-1):box('stripe',L*.92,.005,.12,(0,s*1.225,1.25),M('blk',(.02,.02,.02),0,.4),0)
    box('doorframe',.9,.015,1.9,(xf-.95,-1.215,1.4),m['DK'],.005);box('doorglass',.8,.01,.9,(xf-.95,-1.222,1.85),m['GL'],.005)
    wipers(S,m,2,.992,.9);box('ac',1.6,1.3,.25,(-.8,0,3.25),M('acm',(.75,.75,.74),0,.5),.06)
    for x in(-2.8,1.6):box('hatch',.7,.7,.06,(x,0,3.17),m['TR'],.02)
    for k in range(4):beacon(L/2-.2,-.9+k*.6,3.05,(1,.55,.1))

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
    top=lerpf(S['top']);belt=lerpf(S['belt']);bot=lerpf(S['bot']);body=bpy.data.objects['body']
    def ray(x,obj=None,y=0.):
        best=None
        for ob in ([obj] if obj else [o for o in bpy.context.scene.objects if o.type=='MESH' and not o.name.startswith('Plane')]):
            mi=ob.matrix_world.inverted();ok,loc,nor,idx=ob.ray_cast(mi@Vector((x,y,9)),(mi.to_3x3()@Vector((0,0,-1))).normalized(),depsgraph=dg)
            if ok:
                z=(ob.matrix_world@loc).z
                if best is None or z>best:best=z
        return best
    scr=sorted(S.get('screens',[]),key=lambda ab:ab[0]);fr=scr[-1];rr=scr[0] if len(scr)>1 and scr[0][1]<.5 else None
    cabover=vid in('tr','dp','bs')
    roofu=dict(x4=.27,bs=.62,tw=.2,dp=.45,rd=.45).get(vid,(S['gh'][0]+S['gh'][1])/2)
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
    os.makedirs('/home/claude/work/vexp',exist_ok=True)
    open(f'/home/claude/work/vexp/{vid}.json','w').write(json.dumps(meta));open(f'/home/claude/work/vexp/{vid}.bin','wb').write(bytes(bin_))
    tv=sum(g['nv'] for g in out);ti=sum(g['ni'] for g in out)//3
    print('EXPORTED',vid,'verts',tv,'tris',ti,'bytes',len(bin_),'groups',len(out),flush=True)

for vid in WHICH:
    S=SPEC(vid)
    if EXPORT:build(S);export(S,vid)
    else:sc,cam,tgt,dist=build(S);render(sc,cam,tgt,dist,vid)
print('DONE')
