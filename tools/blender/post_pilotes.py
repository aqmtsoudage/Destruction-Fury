"""Pilotes : occlusion, peinture de l'atlas, cuisson, niveaux de détail et fichiers (guides/pilotes.md).

Usage : MH=… MPFB=… python tools/blender/post_pilotes.py <numéro> <assis|pied>   (une à deux minutes par version)
Sorties, dans OUT (docs/pilotes par défaut) : <id>_<version>.glb (2K, PC) et <id>_<version>_tel.glb (1K, téléphone et Standard).
CACHE garde le tissu simulé (à vider si la morphologie ou la pose change) ; REPRISE=1 repart des formes déjà faites.
"""
import tempfile
from blend_pilotes import *

# ================================================================ peinture
"""Un pilote complet : formes, cuisson, fichiers."""
import sys,time,os
NET=('V','N','UV','F')
def occlusion(parts,cibles,portee=.16,rayons=40,sol=None):
    """Occlusion ambiante par sommet (rayons), sur les morceaux posés."""
    from mathutils.bvhtree import BVHTree
    P=[];T=[];n=0
    for m in parts:P.append(m['V']);T.append(tri(m['F'])+n);n+=len(m['V'])
    B=BVHTree.FromPolygons(np.concatenate(P).tolist(),np.concatenate(T).tolist());k=np.arange(rayons)+.5;ph=np.pi*(1+5**.5)*k;ct=np.sqrt(1-k/rayons);st=np.sqrt(1-ct*ct);D=np.stack([st*np.cos(ph),st*np.sin(ph),ct],1);R=[]
    for m in cibles:
        l=soude(m['V']);_,pr=np.unique(l,return_index=True);V,N=m['V'][pr],m['N'][pr];a=norm(np.cross(N,np.where(np.abs(N[:,:1])<.8,np.array([[1,0,0.]]),np.array([[0,1,0.]]))));b=np.cross(N,a);o=np.zeros(len(V));rc=B.ray_cast
        for i in range(len(V)):
            W=D@np.stack([a[i],b[i],N[i]]);p=V[i]+N[i]*.0012;s=0.
            for w in W:
                h=rc(p,w,portee)
                if h[3] is not None:s+=(1-h[3]/portee)**1.3
            o[i]=1-s/rayons
        R.append(np.clip(o,0,1)[l])
    return R
def moyen(M,n):
    """Version allégée pour l'occlusion."""
    m=simplifie({k:M[k] for k in ('V','N','UV','F')},n,wn=.2,wuv=0.);return m
def reporte(m,ms,val):
    d,i=cKDTree(ms['V']).query(m['V'],k=3);w=1/(d+1e-4)**2;w/=w.sum(1,keepdims=True);return (val[i]*w).sum(1)
def tache(c,M,p,s):
    """Recouvre la couleur c (masques M) par la salissure s, part p : la teinte du joueur reste dessous."""
    p=np.asarray(p)[...,None];a=c*(1-p);n=a+np.array(s)*p;return n,M*(a.mean(-1,keepdims=True)/np.maximum(n.mean(-1,keepdims=True),1e-4))
def peint_combi(M,f,fen=ZS):
    """Couleur, masques, rugosité et relief de la combinaison, d'après la position au repos."""
    x0,y0,x1,y1=fen;pl,(P,za,zj,zt,nm),_=trame(M['UV'],M['F'],[M['P'],M['za'],M['zj'],M['zt'],M['nm']],*fen,marge=8);d=distance_transform_edt(trame(M['UV'],M['F'],[M['sx']],*fen,marge=0)[0])*M['mm'];x,y,z=P[...,0],P[...,1],P[...,2];ax=np.abs(x);za,zj,zt,nm=(q[...,0] for q in (za,zj,zt,nm));b=lambda e,g,o=1:bruit(P,e,f['graine']*13+g,o);t=f['tenue'];JT=M['JT'];H=np.zeros(x.shape,'f');br,ja,to=np.abs(nm)==1,np.abs(nm)==2,np.abs(nm)==3;av=nm>0
    ny=JT['neck01'][0][1];hy=JT['upperleg01.L'][0][1];wy=hy+.15;sh=JT['upperarm01.L'][0];kn=JT['lowerleg01.L'][0];el=JT['lowerarm01.L'][0]
    # trame du tissu
    H+=.00006*bruit(P,.0035,f['graine']+1)+.00010*b(.010,2,2)*t.get('froisse',1)
    # coutures : sillon au bord du patron, double piqûre à 6 mm
    def couture(dd,p=.0011):return -p*np.exp(-(dd/1.9)**2)
    def piq(dd,o=6.,l=1.3):return np.exp(-((dd-o)/l)**2)
    H+=couture(d)+.0007*sm(8.5,3.,d)*sm(.5,2.,d);pq=piq(d)*.9
    # rabat de la fermeture, devant
    fr=to&av;zx=x-.004;r=fr&(y>hy-.02);rab=sm(.021,.0175,np.abs(zx))*r;H+=.0013*rab;pq=np.maximum(pq,(np.exp(-((np.abs(zx)-.0145)/.0011)**2))*r);H-=.0011*np.exp(-((zx-.0195)/.0016)**2)*r
    def boite(cx,cy,w,h,cote,zone,rab_=.0):
        u=(x*cote-cx) if cote else ax-cx;v=y-cy;q=np.maximum(np.abs(u)-w,np.abs(v)-h)*1000;o=zone*(sm(1.,-1.,q));return q,o
    def poche(cx,cy,w,h,cote,zone,ep=.0011,rabat=True):
        nonlocal H,pq
        cy=ny-.185 if cy is None else cy
        q,o=boite(cx,cy,w,h,cote,zone);H=H+ep*o;pq=np.maximum(pq,np.exp(-((q+4.5)/1.1)**2)*zone)
        if rabat:
            q2,o2=boite(cx,cy+h-.018,w+.003,.020,cote,zone);H=H+.0013*o2;pq=np.maximum(pq,np.exp(-((q2+4)/1.1)**2)*zone)
    for p in t.get('poches',()):poche(*p[1:],{'torse':fr,'cuisse':ja&av,'dos':to&~av}[p[0]])
    rap=np.zeros_like(x);rtn=np.ones_like(x)
    for zone,cx,cy,w_,h_,ro_,te in t.get('pieces',()):       # pièces cousues : tissu d'une autre teinte, gros points
        zo={'torse':fr,'cuisse':ja&av,'dos':to&~av,'bras':br&av,'brasd':br&~av}[zone];sg=np.sign(cx) if cx else 1;o_=np.array({'torse':(0,ny),'dos':(0,ny),'cuisse':(kn[0],kn[1]),'bras':(el[0],el[1]),'brasd':(el[0],el[1])}[zone]);u=x*sg-o_[0]-abs(cx);v=y-o_[1]-cy;c_,s_=np.cos(np.radians(ro_)),np.sin(np.radians(ro_));q=np.maximum(np.abs(u*c_+v*s_)-w_,np.abs(-u*s_+v*c_)-h_)*1000+.9*b(.012,int(abs(cy)*1000)%40+40);o=zo*(x*sg>0)*sm(.8,-.8,q);H+=.0013*o;rap=np.maximum(rap,o);rtn=rtn*(1-o)+te*o;pq=np.maximum(pq,np.exp(-((q+4)/1.5)**2)*zo*(x*sg>0)*1.3)
    # ceinture
    ce=sm(.0215,.0195,np.abs(y-wy))*to;H+=.0022*ce;pq=np.maximum(pq,np.exp(-((np.abs(y-wy)-.0165)/.0011)**2)*to)
    pat=sm(.002,-.002,np.maximum(np.abs(x+.030)-.045,np.abs(y-wy)-.0195))*fr;H+=.0012*pat
    # détails : épaulettes, bandes latérales
    A=np.zeros_like(x);ep=sm(.030,.027,np.abs(z-sh[2]-.002))*sm(.085,.088,ax)*sm(ny-.105,ny-.09,y)*(to|br)*sm(sh[0]+.030,sh[0]+.026,ax);A=np.maximum(A,ep*t.get('epaulettes',1));H+=.0012*ep*t.get('epaulettes',1)
    la=t.get('bande',.018);ext=(br&(y+ax*.9>el[1]+el[0]*.9-.0+0*y));cote=ja&(ax>np.interp(y,[kn[1],hy],[kn[0],JT['upperleg01.L'][0][0]]));A=np.maximum(A,sm(la+.0015,la-.0015,np.abs(zj))*cote)
    ua=norm(JT['wrist.L'][0]-sh);pv=np.stack([ax,y,z],-1)-sh;out=(pv@np.cross(np.cross(ua,(0,1,0.)),ua));A=np.maximum(A,sm(la+.0015,la-.0015,np.abs(za))*br*(out>-.005))
    if t.get('flancs'):A=np.maximum(A,to*sm(.030,.027,np.abs(zt)-.004)*sm(ny-.20,ny-.215,y)*(1-ce))
    if t.get('dos_haut'):A=np.maximum(A,(to&~av)*sm(ny-.150,ny-.1485,y)*(1-ep))
    e=np.abs(np.gradient(A,axis=0))+np.abs(np.gradient(A,axis=1));bd=gaussian_filter(e,1.);pq=np.maximum(pq,np.clip(gaussian_filter(e,2.2)*6-bd*4,0,1)*.7)
    # genoux et coudes renforcés
    gen=ja&av;q=np.maximum(np.abs(ax-kn[0])-.058,np.abs(y-kn[1])-.085)*1000;H+=.0010*sm(1,-1,q)*gen*t.get('genoux',1);pq=np.maximum(pq,np.exp(-((q+4.5)/1.1)**2)*gen*t.get('genoux',1))
    co_=br*np.exp(-np.sum((np.stack([ax,y,z],-1)-el)**2,-1)/.055**2);fil=pq*(.55+.45*np.sign(np.sin((x+y*1.3+z*.7)*2*np.pi/.0034)));H-=.00035*pq;H+=.00030*fil
    # faux plis : taille, aine, aisselle, saignée
    pl_=lambda e,g,sx:np.exp(-(bruit(P*sx,e,f['graine']*3+g,2)/.42)**2);ais=np.exp(-np.sum((np.stack([ax,y,z*.5],-1)-(sh+(-.015,-.07,0))*(1,1,.5))**2,-1)/.065**2);z1=np.exp(-((y-wy-.045)/.035)**2)*to;z2=np.exp(-((y-hy+.01)/.05)**2)*(ja|to)
    H+=t.get('plis',1.)*(.0016*z1*pl_(.030,31,(.45,1.5,.45))+.0017*z2*pl_(.032,32,(.6,1.3,.6))+.0016*ais*pl_(.030,33,(1.2,.7,.8))+.0012*co_*pl_(.022,34,(1,1,1)))
    # usure : teinte passée, poussière, taches
    us=t.get('usure',.3);g=.66*(1+.05*b(.05,5,3)+.030*b(.004,6)+.030*b(.0016,7));g=g*(1+us*.07*b(.09,8,2));pass_=np.clip(b(.035,9,3)*.5+.2,0,1)*us;c=np.repeat((g*(1+.16*pass_))[...,None],3,-1);c=c*(1-pass_[...,None]*.10*np.array([0,.1,.3]));c*=(1-.18*np.exp(-(d/2.2)**2)*(1-us*.3))[...,None];c*=rtn[...,None]*(1+rap[...,None]*np.array([.06,0,-.10]));c*=(1-.10*pq)[...,None];c*=(1+.20*fil)[...,None]
    bas=sm(.16,0,y-JT['foot.L'][0][1]);ge=np.exp(-(((ax-kn[0])/.05)**2+((y-kn[1])/.07)**2))*gen;co=br*np.exp(-np.sum((np.stack([ax,y,z],-1)-el)**2,-1)/.055**2);cu=br*sm(.06,0,np.linalg.norm(np.stack([ax,y,z],-1)-JT['wrist.L'][0],axis=-1)-.02);as_=(to&~av)*np.exp(-((y-hy+.02)/.10)**2)
    po=np.clip((.75*bas+.5*ge+.55*co+.5*cu+.4*as_+.10)*(.75+.5*b(.018,10,3)),0,1)*t.get('poussiere',.4);hu=np.zeros_like(x)
    g2=np.random.default_rng(f['graine']+9)
    if t.get('huile'):
        dev=np.argwhere((fr|gen|(cu>.3))&pl&(d>6));ce_=P[tuple(dev[g2.integers(0,len(dev),t.get('nhuile',16))].T)];ra=g2.uniform(.006,.030,len(ce_));dd,ii=cKDTree(ce_).query(P.reshape(-1,3),k=1);hu=sm(1.05,.55,(dd/ra[ii]).reshape(x.shape)+.30*b(.008,11,3))*t['huile']*np.clip(.65+.3*b(.02,12,2),0,1)
        hu=np.maximum(hu,np.clip(cu*(.5+.5*b(.01,13,3)),0,1)*t['huile']*.6)
    Mk=np.stack([1-A,A,0*A],-1)
    c,Mk=tache(c,Mk,po*.62,(.30,.25,.185));c,Mk=tache(c,Mk,hu*.93,(.022,.018,.014))
    R=.86+.03*b(.01,14)-.30*hu+.06*po;R=np.where(ce>.5,R-.06,R);return pl,c,Mk,np.clip(R,.35,1),H
def peint_casque(f):
    """Coque : laque, rayures, éclats ; motifs et couleurs viennent du jeu (masque bleu)."""
    x0,y0,x1,y1=ZC;h,w=y1-y0,x1-x0;yy,xx=np.mgrid[0:h,0:w];u=(xx+.5-6)/(w-12);v=(yy+.5-6)/(h-12);th=np.radians(TH0+(TH1-TH0)*u);s=np.sin((.5-v)*np.pi);rr=np.cos((.5-v)*np.pi);P=np.stack([s*.128,rr*np.sin(th)*.137,rr*np.cos(th)*.14],-1);g=np.random.default_rng(f['graine']+21);us=f['casque'].get('usure',.4);H=np.zeros((h,w),'f');b=lambda e,k,o=1:bruit(P,e,f['graine']*7+k,o)
    n=int(40+260*us);from PIL import ImageDraw
    S=Image.new('L',(w,h),0);dr=ImageDraw.Draw(S)
    for i in range(n):
        a,c=g.uniform(0,w),g.uniform(h*.08,h*.92);L=g.exponential(26)+5;t=g.normal(0,.5)+(0 if g.random()<.7 else 1.5);dr.line([(a,c),(a+L*.5*math.cos(t),c+L*.5*math.sin(t)+g.normal()*2),(a+L*math.cos(t),c+L*math.sin(t))],fill=int(g.uniform(50,230)),width=1)
    ra=np.asarray(S,'f')/255;ra=np.maximum(ra*.9,gaussian_filter(ra,.6));ec=sm(2.35-us*.45,2.6-us*.45,b(.010,1,3)+.5*b(.05,2));ec*=us>.25
    c=np.full((h,w,3),.86)*(1+.02*b(.03,3,2)[...,None]);c*=(1-.35*ra*us)[...,None];M=np.zeros((h,w,3));M[...,2]=1;M[...,2]*=1-.55*ra*us;po=np.clip(.22+.20*b(.03,4,3)+.5*sm(.0,-.10,P[...,1]),0,1)*f['casque'].get('poussiere',.3);c,M=tache(c,M,.45*po,(.33,.28,.21))
    c,M=tache(c,M,ec,(.20,.19,.175));R=np.clip(f['casque'].get('brillant',.14)+.10*ra+.30*ec+.34*po+.02*b(.004,5),.06,.9);H-=.00022*ra+.0005*ec+0
    return c,M,R,H,P
def peint_pieces(f,A):
    """Cases des petites pièces, gants, bottes, maille du col et de la cagoule."""
    gr=f['graine'];t=f['tenue']
    def zone(z,c,r,m,mk=(0,0,0),gra=.06,e=.01,bump=0.,motif=None):
        x0,y0,x1,y1=z;h,w=y1-y0,x1-x0;yy,xx=np.mgrid[0:h,0:w];P=np.stack([xx*.001,yy*.001,0*xx],-1);q=bruit(P,e,gr+x0,3);q2=bruit(P,.0022,gr+y0+x1);c=np.asarray(c,float)*(1+gra*q+gra*.6*q2)[...,None];H=bump*q2
        if motif:c,H=motif(c,H,xx,yy,P)
        A['c'][y0:y1,x0:x1]=np.clip(c,0,1);A['o'][y0:y1,x0:x1]=np.stack([np.ones((h,w)),np.clip(r+.05*q,.04,1),np.full((h,w),m)],-1);A['m'][y0:y1,x0:x1]=mk;hx,hy=np.gradient(H,axis=1)/.001,np.gradient(H,axis=0)/.001;A['n'][y0:y1,x0:x1]=norm(np.stack([-hx,hy,np.ones_like(hx)],-1))
    C={k:(a-4,b-4,c+4,d+4) for k,(a,b,c,d) in CASES.items()}
    sang=lambda c,H,x,y,P:(c*(1+.20*np.sign(np.sin(y*1.05))*np.sin(x*.55))[...,None],H+.00022*np.sin(y*1.05))
    zone(C['mousse'],(.030,.030,.033),.95,0,bump=.0003);zone(C['gomme'],(.016,.016,.017),.62,0,bump=.0001);zone(C['sangle'],f['casque'].get('sangle',(.05,.05,.055)),.80,0,motif=sang);zone(C['verre'],f['casque'].get('verre',(.02,.022,.025)),.05,0,gra=.0);zone(C['metal'],(.55,.53,.50),.32,1);zone(C['cuir'],(.032,.031,.033),.74,0,bump=.0003);x0,y0,x1,y1=C['cuir'];A['c'][y0+18:y0+62,x0:x1]=.60;A['m'][y0+18:y0+62,x0:x1]=(0,1,0);zone(C['plastique'],(.020,.020,.022),.42,0)
    ch=f.get('cheveux',{}).get('teinte',(.05,.04,.03));bro=lambda c,H,x,y,P:(c*(1+.45*bruit(P*(1,.03,1),.0011,gr+5,2))[...,None],H+.00016*bruit(P*(1,.03,1),.0011,gr+5,2));zone(C['tresse'],ch,.42,0,motif=bro)
    cot=lambda c,H,x,y,P:(c*(1+.22*np.sin(x*.84))[...,None],H+.00045*np.sin(x*.84));zone(C['maille'],(.62,.62,.62),.9,0,mk=(0,1,0),motif=cot)
    mai=lambda c,H,x,y,P:(c*(1+.10*np.sin(x*.9)*np.sin(y*.45+np.pi*(x*.9//(2*np.pi)%2)))[...,None],H+.00030*np.sin(x*1.25))
    x0,y0,x1,y1=ZX;zone((x0,y0,x1,y0+158),(.80,.80,.80),.86,0,mk=(1,0,0),bump=.0001);zone((x0,y0+158,x1,y1),t.get('cagoule',(.62,.58,.52)),.93,0,motif=mai)
    # liseré du col
    A['m'][y0+96:y0+122,x0:x1]=(0,1,0)
def peint_gants(G,f):
    """Gants : maille, paume de daim, piqûres, galon ; mêmes zones que la vue cockpit."""
    m=G[0];pl,(P,N),_=trame(m['UV'],m['F'],[m['V'],m['N']],*ZG,marge=5);d=distance_transform_edt(trame(m['UV'],m['F'],[m['V']],*ZG,marge=0)[0]);w=m['JT'];wr=w['wrist.L'][0];k2,k5,k3=(w['finger%d-1.L'%i][0] for i in (2,5,3));y=norm(k3-wr);x=norm(k2-k5-y*((k2-k5)@y));z=np.cross(x,y);q=P-wr;v=q@y;u=q@x;dos=np.einsum('...i,i',N,z);dos=dos*1.;b=lambda e,g,o=1:bruit(P,e,f['graine']+g,o)
    pa=sm(.10,-.10,dos);c=np.array([.030,.030,.033])*(1-pa[...,None])+np.array([.045,.042,.040])*pa[...,None];c=c*(1+.10*b(.01,1,3)+.10*b(.0015,2))[...,None];H=.00010*b(.0014,3)*(1-pa)+.00012*b(.004,4,2)*pa;li=np.exp(-(dos/.05)**2);H-=.0005*li;kn=np.exp(-((v-.088)/.014)**2)*sm(.35,.6,dos);H+=.0016*sm(.35,.6,kn+.15*np.sin(u*2*np.pi/.022));
    for a in (.012,-.006,-.022):H-=.0006*np.exp(-((u-a)/.0012)**2)*(v>.03)*(v<.075)*(dos>.4)
    A=sm(.0125,.0115,np.abs(v-.022))*1.;M=np.stack([0*A,A*.0+A*(dos>-2),0*A],-1);c=c*(1-A[...,None])+.78*A[...,None]*(1+.06*b(.003,7))[...,None];H+=.0009*A;us=f['tenue'].get('usure',.3);ta=np.clip(pa*(.3+.4*b(.012,9,2)),0,1)*us*.6;c=c*(1-ta[...,None])+np.array([.11,.085,.06])*ta[...,None];return pl,c,M,np.clip(.80-.14*pa+.04*b(.006,8),.4,1),H
def peint_bottes(B,f):
    m=B[0];pl,(P,N),_=trame(m['UV'],m['F'],[m['V'],m['N']],*ZB,marge=5);an=m['JT']['foot.L'][0];y=P[...,1]-P[pl][:,1].min();z=P[...,2]-an[2];x=P[...,0]-an[0];b=lambda e,g,o=1:bruit(P,e,f['graine']+g+40,o);se=sm(.0155,.0140,y);us=f['tenue'].get('usure',.3);c=np.array(f['tenue'].get('bottes',(.028,.027,.028)))*(1+.12*b(.02,1,3)+.06*b(.003,2))[...,None];H=.00016*b(.0025,3)*(1-se);pli=np.exp(-((z-.115)/.022)**2)*sm(.03,.05,y);H+=.0008*pli*np.sin(z*2*np.pi/.0085+2*b(.02,4));
    for k in range(6):
        t=z-(.035+.013*k)+.55*(y-.075);H+=.0011*np.exp(-(t/.0022)**2)*np.exp(-(x/.022)**4)*(N[...,1]>.25)*(y>.045)
    H-=.0006*(np.exp(-((y-.032-.25*np.maximum(0,z-.09))/.0011)**2));c=c*(1-se[...,None])+np.array([.055,.045,.035])*se[...,None];H+=.0009*se*np.sin(z*2*np.pi/.006)*(np.abs(N[...,1])<.5);po=np.clip((sm(.05,.0,y)*.55+.08)*(.7+.5*b(.006,6,3)),0,1)*(.10+us*.30);c=c*(1-po[...,None])+np.array([.30,.245,.18])*po[...,None];return pl,c,0*c,np.clip(.50+.06*b(.01,7)+.34*po+.2*se,.25,1),H
def harnais(C,F,W):
    """Sangles du harnais posées sur la combinaison (pose assise)."""
    from mathutils.bvhtree import BVHTree
    o_=skel()[0];wi=lambda *k:W[:,[i for i,b in enumerate(o_) if b.startswith(k)]].sum(1);br=wi('upperarm','lowerarm','wrist','hand','finger');F=tri(F);F=F[br[F].max(1)<.45];lo=wi('upperleg','lowerleg');haut_=F[lo[F].max(1)<.5];B=BVHTree.FromPolygons(C.tolist(),haut_.tolist());R=[];boucle=np.array((0,-.475,.2));h=B.ray_cast((0,-.475,.6),(0,0,-1));boucle=np.array(h[0]) if h[0] else boucle
    def pose(P,w,ep=.0045,tour=None):
        P=np.array(P,float);Q=[];N=[]
        if tour is not None:                       # autour de l'épaule, puis devant
            for a in np.radians(np.arange(-70,90,5)):d=np.array((0,np.cos(a),np.sin(a)));l,n,i,_=B.ray_cast(tour+d*.4,-d);l is not None and (Q.append(np.array(l)),N.append(np.array(n)))
        P,u=echant(P,.012)
        for p in P:
            h=B.ray_cast((p[0],p[1],.6),(0,0,-1)) if p[2]>.14 else (None,);l,n,i,d=h if h[0] is not None else B.find_nearest(p);Q.append(np.array(l));N.append(np.array(n))
        N=lisse_boucle(np.array(N),8);N=norm(N);Q=np.array(Q)+N*ep;Q=lisse_boucle(Q,10)
        for k,(q,n) in enumerate(zip(Q,N)):
            l,nn,i,d=B.find_nearest(q);s=(q-np.array(l))@np.array(nn)
            if s<ep*.8:Q[k]=q+np.array(nn)*(ep*.8-s)
        R.append(profil(Q,N,[(-w,-.001),(-w,.0013),(w,.0013),(w,-.001)],'sangle',.10))
    for s in (1,-1):
        pose([(s*.088,-.245,.2),(s*.080,-.31,.2),(s*.055,-.40,.2),(s*.018,-.468,.2)],.0235,tour=np.array((s*.088,-.24,-.05)))
        pose([(s*.20,-.64,-.05),(s*.175,-.55,.0),(s*.12,-.505,.06),(s*.06,-.485,.10),(s*.02,-.477,.12)],.0235)
    n=20;V=[];z=boucle+(0,0,.006);
    for r,d in ((.0,.016),(.018,.016),(.026,.012),(.029,.004),(.029,-.004)):
        for k in range(n):a=2*np.pi*k/n;V.append(z+(r*np.cos(a),r*np.sin(a),d))
    V=np.array(V);f=np.array([(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(4) for j in range(n)]);k=piece(V,plan_uv(V-z,'plastique',(1,0,0),(0,1,0),.07,.07),f,z-(0,0,.03));R.append(k);o=joint(R);return o

# ================================================================ fabrication
import struct,json
CACHE=os.environ.get('CACHE',os.path.join(tempfile.gettempdir(),'pilotes'));OUT=os.environ.get('OUT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','docs','pilotes'))
LOD={'assis':(15000,5000,1500),'pied':(40000,15000)}
PO={'tete':.30,'combi':.33,'gants':.10,'bottes':.045,'coque':.10,'doublure':.035,'col':.02,'cagoule':.05,'harnais':.03,'monture':.03,'visiere':.02,'reste':.06,'bord':.03}
def enveloppe():
    """Plans de l'enveloppe convexe du buste et des bras de pilote.glb (lu, jamais modifié)."""
    from scipy.spatial import ConvexHull
    b=open(os.environ.get('PILOTE',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','vehicles','cockpit','pilote.glb')),'rb').read();n=struct.unpack('<I',b[12:16])[0];J=json.loads(b[20:20+n]);P=[]
    for d in J['nodes']:
        if d.get('name') in('buste','bras'):
            for p in J['meshes'][d['mesh']]['primitives']:a=J['accessors'][p['attributes']['POSITION']];v=J['bufferViews'][a['bufferView']];P.append(np.frombuffer(b,'f4',a['count']*3,28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3))
    return ConvexHull(np.concatenate(P)).equations
def serre_env(Q,lim=.007,mou=.0075):
    """Épaules et haut du dos : 2 cm au plus hors de l'ancien pilote, sans cassure."""
    E=enveloppe();Q=np.array(Q,float);w=sm(-.42,-.35,Q[:,1])*sm(-.10,-.16,Q[:,1])*sm(.18,.13,Q[:,2])
    for _ in range(4):x=Q@E[:,:3].T+E[:,3];i=x.argmax(1);x=x.max(1);c=np.maximum(0,x-lim);Q=Q-E[i,:3]*((c-mou*np.tanh(c/mou))*w)[:,None]
    return Q
def prepare(k,ver):
    """Corps, pose et tissu (gardés en cache)."""
    f=FICHES[k];V=mh.morph(**f['corps']);JT=joints(V);t=f['tenue'];pose=assis(JT) if ver=='assis' else debout(JT,POSES[k]);n='%s/%d_%s.npz'%(CACHE,k,ver);os.makedirs(CACHE,exist_ok=True)
    g=None
    if os.path.exists(n):z=np.load(n);Q,P,F,W=z['Q'],z['P'],z['F'],z['W']
    else:
        wy=JT['upperleg01.L'][0][1]+.15
        am=t.get('ample',.015);g=etoffe(V,JT,lambda P,G,J:am*np.interp(J['neck01'][0][1]-P[:,1],(0,.05,.12,.24),(.22,.34,.62,1.))*(1-.12*(G['bras']+G['avant'])),maille=.0098);Q,F,W,_,_,P=simule(V,JT,pose,g,iters=int(os.environ.get('ITERS',800)),aise=t.get('aise',(1.06,1.045)),grav=3.2e-5,plier=.045,serre=lambda P:-.16*np.exp(-((P[:,1]-wy)/.020)**2)*(np.abs(P[:,0])<.24)*(1 if t.get('ceinture',1) else 0));np.savez(n,Q=Q,P=P,F=F,W=W)
    e=f.get('epaules') if ver=='assis' else None
    if e:a=np.abs(Q[:,0]);w=sm(-.46,-.32,Q[:,1])*sm(.16,.08,Q[:,2]);Q=Q.copy();Q[:,0]=np.sign(Q[:,0])*(a-np.maximum(0,a-.10)*(1-e)*w)   # carrure tenue dans l'enveloppe du siège
    if ver=='assis':                               # dos plaqué au siège, à la place de l'ancien pilote
        lim=-.158;k=(Q[:,2]<lim)&(Q[:,1]<-.12)&(Q[:,1]>-.75);Q=Q.copy();Q[k,2]=lim-.016*np.tanh((lim-Q[k,2])/.016)
        Q=serre_env(Q);a=np.abs(Q[:,0]);w=sm(-.50,-.60,Q[:,1])*sm(.10,.25,Q[:,2]);c=np.maximum(0,a-.17);Q[:,0]=np.sign(Q[:,0])*(a-(c-.05*np.tanh(c/.05))*w);Q[:,1]=np.maximum(Q[:,1],-.985);lb=-.72;c=np.maximum(0,lb-Q[:,1]);Q[:,1]+=(c-.05*np.tanh(c/.05))*sm(.26,.16,Q[:,2])   # sous l'assise, rien ne pend ; genoux et ourlets : entre la porte et la console
    return f,V,JT,pose,Q,P,F,W
def poids_paupieres(V,JT,h):
    """Part de chaque sommet dans la rotation de la paupière haute (34 degrés fermée), d'après la cible de fermeture du modèle."""
    from scipy.spatial import cKDTree
    R=[];F,_=faces_corps()
    for c,n in (('L','left'),('R','right')):
        i,d=mh.target('expression/units/caucasian/eye-%s-closure'%n);k=i<NB;i,d=i[k],d[k];w=np.zeros(NB);w[i]=np.maximum(0,-d[:,1])/(.0135*math.sin(math.radians(34)));dd,ix=cKDTree(V[:NB]).query(h['V'],k=3);q=1/(dd+2e-4)**2;q/=q.sum(1,keepdims=True);R.append(np.clip((w[ix]*q).sum(1),0,1))
    return np.stack(R,1)
def cuir_chevelu(P,c):
    """Distance (m) à l'intérieur de la ligne de cheveux, part d'oreille, angle de mèche ; P : position neutre."""
    i,d=mh.target('ears/l-ear-wing-incr');V0=mh.base()[0][:NB];k=i<NB;e=np.zeros(NB);e[i[k]]=np.linalg.norm(d[k],axis=1);e/=e.max();Q=P*(1,1,1);Q=Q.reshape(-1,3).copy();Q[:,0]=np.abs(Q[:,0]);a=np.degrees(np.arctan2(Q[:,0],Q[:,2]-.045));v=c.get('recul',0.)
    yh=np.interp(a,(0,12,25,45,60,72,80,88,100,112,130,180),(.803+v*.2,.803+v*.5,.802+v,.790+v,.770+.5*v,.748,.722,.738,.735,.700,.682,.668));dd,ix=cKDTree(V0).query(Q,k=1,distance_upper_bound=.02);ok=np.isfinite(dd);o=np.zeros(len(Q));o[ok]=sm(.02,.12,e[ix[ok]])
    if 'ligne' in c:yh=np.interp(a,*c['ligne'])
    yh=yh-c.get('bas',0.)*sm(85,60,a);s=Q[:,1]-yh+.0016*bruit(Q,.004,31,2);q=Q-(0,.745,0);f=np.arctan2(P.reshape(-1,3)[:,0],q[:,1]);z=P.shape[:-1];return s.reshape(z),o.reshape(z),f.reshape(z)
def meches_libres(H,c,f,g):
    """Mèches groupées : chaque groupe suit un guide qui part de la racine, se soulève, ondule puis retombe sur le crâne et le haut des oreilles ; ses cartes se rejoignent vers la pointe."""
    P0=H['P0'];VV=H['V'];K=cKDTree(VV);s,o,_=cuir_chevelu(P0,c);rg=6;ns=15;up=np.array((0,1.,0))
    def peau_(X):
        d,i=K.query(X,k=5);N=norm(H['N'][i].mean(1));return ((X-VV[i].mean(1))*N).sum(1),N,P0[i].mean(1),s[i].mean(1)
    def sens(p):                                   # sens de pousse : épi à l'arrière du sommet, tout part de là ; devant, balayé vers sa gauche
        x,y,z=p.T;ha=sm(.800,.832,y)[:,None];av=(sm(.040,.068,z)*sm(.760,.788,y)*sm(.066,.046,np.abs(x)))[:,None];dr=sm(-.026,-.045,x)[:,None];ar=sm(.00,-.045,z)[:,None]
        cote=np.stack([0*x,-1+0*x,np.where(z>.035,.18,-.42)],1)*(1-ar)+np.array((0,-1.,.02))*ar;rad=norm(np.stack([x*1.0+.006,0*x,z+.030],1))+np.array((.42,0,.25))*sm(-.01,.03,z)[:,None]
        d=cote*(1-ha)+rad*ha;front=np.array((1.,-.10,.22))*(1-dr)+np.array((-.55,-.80,.15))*dr;return norm(d*(1-av)+front*av)
    w=sm(-.001,.003,s)*(1-o)*(1+1.3*np.exp(-((s-.008)/.009)**2)*(P0[:,2]>.03))*(1+.7*sm(.80,.83,P0[:,1]))*(1+1.2*((P0[:,1]>.738)&(P0[:,1]<.795)&(P0[:,2]>-.02)&(P0[:,2]<.066)))*np.where((P0[:,2]>.066)&(P0[:,1]<.742),0,1)
    ng,nc=c.get('groupes',250),c.get('cartes',6);_,_,p0=semis(H,w,ng,g);X0=VV[cKDTree(P0).query(p0)[1]];ng=len(X0);nf=c.get('folles',110);_,_,pf=semis(H,w*sm(.77,.82,P0[:,1]),nf,g);nf=len(pf);p0=np.r_[p0,pf];X0=np.r_[X0,VV[cKDTree(P0).query(pf)[1]]];n=ng+nf;fol=np.arange(n)>=ng
    y=p0[:,1];z=p0[:,2];ha=sm(.795,.835,y);nu=sm(.735,.690,y);co=(1-ha)*(1-nu)
    lon=(.074*ha+.061*co+.030*nu)*g.uniform(.72,1.18,n)*np.where(fol,1.1,1);vol=(.0145*ha+.0085*co+.0035*nu)*g.uniform(.45,1.15,n)*np.where(fol,1.7,1);ph=g.uniform(0,6.28,n);am=(.85*ha+.85*co+.5*nu)*g.uniform(.5,1.3,n);fr=g.uniform(.8,1.5,n);bas=g.uniform(.692,.724,n);tor=g.normal(size=(n,3))*.26;reb=g.uniform(.0,1.,n)*(co*.45+nu*.8)
    X=X0.copy();_,N,q,_=peau_(X);d=norm(sens(q)+N*.9);G=[X.copy()];NN=[N];vif=np.ones(n)
    for k in range(1,ns):                          # le guide avance pas à pas : sens de pousse, ondulation, pesanteur, jamais dans la peau
        t=k/(ns-1);h,N,q,sq=peau_(X);S=norm(np.cross(N,d)+1e-9);but=vol*np.sin(np.pi*min(.86,.18+.80*t));e=np.clip((but-h)/.006,-1,1)
        v=sens(q)+tor+S*(am*np.sin(ph+6.28*fr*t))[:,None]+N*(np.where(e<0,1.5,.75)*e*(1-.35*t))[:,None]-up*(.35*t)+N*(reb*sm(.62,1.,t)*1.1)[:,None];d=norm(.52*d+.48*norm(v))
        devant=(q[:,2]>.045)&(sq<-.0015);trop=devant|(q[:,1]<bas)&(q[:,2]>-.035)&(y>.735)|(sq<-.010)&(q[:,2]<-.02);vif=vif*np.where(trop,.25,1);X=X+d*(lon/(ns-1)*vif)[:,None];h,N,_,_=peau_(X);X=X+N*np.maximum(0,.0016-h)[:,None];G.append(X.copy());NN.append(N)
    G=np.stack(G,1);NN=np.stack(NN,1)
    i=np.r_[np.repeat(np.arange(ng),nc),np.arange(ng,n)];m=len(i);so=i>=ng;r=.0085*np.sqrt(g.random(m))*(~so);a=g.uniform(0,6.28,m);N0=NN[i,0];A=norm(np.cross(N0,up+1e-3));B=np.cross(N0,A);D=(A*np.cos(a)[:,None]+B*np.sin(a)[:,None])*r[:,None];t=np.linspace(0,1,rg);L_=g.uniform(.70,1.0,m);u=t[None]*L_[:,None]*(ns-1);k=np.minimum(u.astype(int),ns-2);fx=(u-k)[...,None];ii=i[:,None]
    X=G[ii,k]*(1-fx)+G[ii,k+1]*fx;Nn=norm(NN[ii,k]*(1-fx)+NN[ii,k+1]*fx);X=X+D[:,None]*(1-.72*t**.8)[None,:,None]+g.normal(size=(m,1,3))*.0032*(t**1.6)[None,:,None];lg=np.where(so,g.uniform(.0016,.0030,m),g.uniform(.0050,.0100,m)*(1-.25*nu[i]))
    for j in range(rg):h,N,_,_=peau_(X[:,j]);X[:,j]+=N*np.maximum(0,(.0004 if j==0 else .0018)+.0009*g.random(m)-h)[:,None]
    X[:,0]-=N0*.0010;LX=[(X,Nn,lg)];av=P0[:,2]>.05;k2=cKDTree(P0[av][:,:2]);VA=VV[av];NA=H['N'][av]
    for pts,nb,la,hb,disp in c.get('dessin',()):   # mèches dessinées : points en position neutre (x, y) sur le front
        pts=np.array(pts,float);uu=np.linspace(0,1,len(pts));cx,cy=np.interp(t,uu,pts[:,0]),np.interp(t,uu,pts[:,1]);e=g.normal(size=(nb,2))*disp;e[:,1]=np.maximum(e[:,1],-.005);hb_=hb*g.uniform(.3,1,nb);ond=g.uniform(0,6.28,nb);R_=[];M_=[]
        for j in range(rg):
            q=np.array((cx[j],cy[j]))+e*(1-.75*t[j])+np.c_[np.sin(ond+5*t[j]),np.cos(ond+4*t[j])]*.0016*t[j];_,ix=k2.query(q,k=4);N=norm(NA[ix].mean(1));R_.append(VA[ix].mean(1)+N*(np.full(nb,-.001) if j==0 else hb_*np.sin(np.pi*(.05+.80*t[j])))[:,None]);M_.append(N)
        LX.append((np.stack(R_,1),np.stack(M_,1),np.full(nb,la)*g.uniform(.7,1.4,nb)))
    X=np.concatenate([a for a,_,_ in LX]);N=np.concatenate([b for _,b,_ in LX]);lg=np.concatenate([b for _,_,b in LX]);m=len(X)
    for _ in range(1):X[:,1:-1]=.6*X[:,1:-1]+.2*(X[:,:-2]+X[:,2:])
    T_=norm(np.gradient(X,axis=1));S=norm(np.cross(T_,N)+1e-9);S=norm(S+N*g.normal(size=(m,1,1))*.42);x0,y0,x1,y1=ZM;cw=(x1-x0)//8;ca=g.integers(5,8,m);la=lg[:,None]*np.interp(t,(0,.25,.6,1),(.75,1.,.85,.30))[None];V=np.stack([X-S*la[...,None]*.5,X+S*la[...,None]*.5],2);C=np.stack([norm(N-S*.45),norm(N+S*.45)],2)
    U=np.stack([np.stack([x0+(ca[:,None]+b*.92+.04)*cw+0*t[None],np.broadcast_to(y0+1+t*(y1-y0-2),(m,rg))],-1) for b in(0,1)],2);F=(np.arange(m)[:,None,None]*2*rg+np.array([(2*r,2*r+1,2*r+3,2*r+2) for r in range(rg-1)])[None]).reshape(-1,4)
    return dict(V=V.reshape(-1,3),UV=U.reshape(-1,2)/TA,N=C.reshape(-1,3),F=F)
def cheveux(T,f,g,casque_):
    """Cheveux tirés vers la nuque (volume, mèches peintes, cartes au bord, chignon) ou coupés ras."""
    c=f.get('cheveux')
    if not c:return []
    H=T['haut'];ras=c.get('type')=='ras';fou=c.get('type')=='epis';s,o,fi=cuir_chevelu(H['P0'],c);l=soude(H['V']);k=(1-o)*sm(0,.004 if ras else .024,s);N=H['N'];ep=(.0012 if ras else .0150 if fou else .0085)*((.15 if fou else .3) if casque_ else 1)
    rel=lambda fi,P,e:bruit(np.stack([np.cos(fi)*.08,np.sin(fi)*.08,P[...,2]*.05],-1),e,f['graine']+61,2)
    if fou:                                        # volume : côtés pleins, nuque et pattes courtes, sommet modéré
        p_=H['P0'];k=(1-o)*sm(.004,.015+.013*((p_[:,2]>.035)&(p_[:,1]<.79)),s)*np.interp(p_[:,1],(.65,.69,.735,.76,.79,.825,.86),(.20,.26,.46,.58,.66,.74,.78))*np.where((p_[:,2]>.066)&(p_[:,1]<.745),.18,1)*(1+.16*bruit(p_,.018,f['graine']+70,2)*(1-casque_*.8))
        rel=lambda fi,P,e:bruit(np.stack([np.cos(np.arctan2(P[...,0],P[...,2]-.01))*.08,np.sin(np.arctan2(P[...,0],P[...,2]-.01))*.08,P[...,1]*.06],-1),e,f['graine']+61,2)
    elif not ras:k=k*(1+.10*rel(fi,H['P0'],.009))
    d=(k*ep);_,pr=np.unique(l,return_index=True);H['V']=H['V']+N*d[pr][l][:,None];H['N']=nrm(H['V'],H['F'],l)
    Q0=T['Q0'];s,o,fi=cuir_chevelu(Q0,c);m=(1-o)*T['plein'];t=np.array(c['teinte'])
    if ras:n=np.abs(bruit(Q0*(1,.35,1),.0007,f['graine']+62));m=m*sm(-.002,.010,s)*np.clip(.42+.45*n,0,.92);br=.6+.5*n;h=.00012*n
    else:
        n=rel(fi,Q0,.0008);n2=rel(fi,Q0,.0032);m=m*np.clip(sm(-.0035,.0005,s+.0022*n) if fou else sm(-.0015,.0065,s+.0022*n),0,1);br=np.clip(1+.38*n+.28*n2,.3,2.2);h=(.00006 if fou else .00013)*n+(.00005 if fou else .00035)*n2
    T['col']=T['col']*(1-m[...,None])+t*(br*m*(.5 if fou else 1))[...,None];T['rug']=T['rug']*(1-m)+(.62 if ras or fou else .40)*m;T['relief']=T['relief']*(1-m)+h*m;T['poil_']=m
    if ras or casque_:return []
    if fou:T['cartes'].append((meches_libres(H,c,f,g),c['teinte']));return []
    s,o,_=cuir_chevelu(H['P0'],c);w=np.exp(-((s-.0025)/.0028)**2)*(1-o);p,n,p0=semis(H,w*sm(.25,.6,H['N'][:,2]),c.get('n',260),g);q=norm((p0-(0,.745,0))*(1,1,0));a=np.clip(n[:,2:],0,1);d=q*a+np.array((0,0,-1.))*(1-a*.8);d=norm(d-n*(d*n).sum(1)[:,None]);T['cartes'].append((cartes(p+n*.0002,n,d,g.uniform(.009,.017,len(p)),g.uniform(.0035,.006,len(p)),g.integers(5,8,len(p)),g,3,.13,.10),c['teinte']))
    r=c.get('chignon')
    if not r:return []
    i=np.argmin(np.linalg.norm(H['P0']-(0,c.get('haut_chignon',.748),-.05),axis=1));A=H['V'][i];n=norm(np.array((0,.15,-1.)));x=np.array((1.,0,0));y=np.cross(n,x);nt,nf=22,72;th=np.linspace(.0,np.pi*.80,nt);ph=np.linspace(0,2*np.pi,nf+1);Th,Ph=np.meshgrid(th,ph,indexing='ij');sw=Ph+1.9*Th;R_=r*(1+.085*np.cos(3*sw)+.03*np.cos(7*sw+1))*(1-.16*np.exp(-(Th/.35)**2));V=A+n*r*.42+(np.sin(Th)*np.cos(Ph)*R_)[...,None]*x*1.05+(np.sin(Th)*np.sin(Ph)*R_)[...,None]*y+(np.cos(Th)*R_*.78)[...,None]*n
    x0,y0,x1,y1=CASES['tresse'];u=np.abs((sw/(2*np.pi)*8)%2-1);U=np.stack([x0+(x1-x0)*u,y0+(y1-y0)*(.03+.94*Th/th[-1])],-1)/TA;m_=nf+1;F=np.array([(a*m_+b,a*m_+b+1,(a+1)*m_+b+1,(a+1)*m_+b) for a in range(nt-1) for b in range(nf)]);return [piece(V.reshape(-1,3),U.reshape(-1,2),F,A+n*r*.42)]
def manchette(V,c,u,sel,rangs,case,n=32):
    """Manchette modelée au repos sur le membre : section du corps à chaque hauteur t, puis écart. Poids du corps : elle suit le pli."""
    u=norm(u);a=norm(np.cross(u,(0,0,1.) if abs(u[2])<.8 else (0,1.,0)));b=np.cross(u,a);q=V[:NB][sel]-c;t=q@u;g=2*np.pi*np.arange(n)/n;R_=[];C=[]
    for h,e in rangs:
        k=np.abs(t-h)<max(.012,np.sort(np.abs(t-h))[16]+1e-6);p=np.stack([q[k]@a,q[k]@b],1);m=(p.max(0)+p.min(0))/2;f=np.arctan2(p[:,1]-m[1],p[:,0]-m[0]);r=np.hypot(*(p-m).T);o=np.argsort(f);z=np.interp(g,f[o],r[o],period=2*np.pi)
        for _ in range(3):z=.5*z+.25*(np.roll(z,1)+np.roll(z,-1))
        R_.append(z);C.append(m)
    W_=[1,2,1]
    for _ in range(2):R_=[R_[0]]+[(R_[i-1]+2*R_[i]+R_[i+1])/4 for i in range(1,len(R_)-1)]+[R_[-1]];C=[C[0]]+[(C[i-1]+2*C[i]+C[i+1])/4 for i in range(1,len(C)-1)]+[C[-1]]
    G=np.r_[g,2*np.pi];x0,y0,x1,y1=CASES[case];P=[];U=[]
    for i,((h,e),r,m) in enumerate(zip(rangs,R_,C)):r=np.r_[r,r[0]]+e;P.append(c+u*h+(m[0]+np.cos(G)*r)[:,None]*a+(m[1]+np.sin(G)*r)[:,None]*b);U.append(np.stack([x0+(x1-x0)*np.abs((G/(2*np.pi)*4)%2-1),np.full(n+1,y0+(y1-y0)*i/(len(rangs)-1))],1))
    m=n+1;F=np.array([(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(len(rangs)-1) for j in range(n)]);k=piece(np.concatenate(P),np.concatenate(U)/TA,F,c);k['W']=proche(V,k['V'],12);return k
def serre_manche(X,t,k,Cs,Ns,bas,haut,deb,Xr,pente=.6):
    """Plaque le bas de la manche (cote au repos t) contre le membre posé, sous la manchette."""
    i=np.nonzero(k&(t>deb-.09))[0];X=X.copy();w=sm(deb-.075,deb-.005,t[i])[:,None];X[i]=X[i]*(1-w)+Xr[i]*w;d,ix=cKDTree(Cs).query(X[i],k=4);w=1/(d+1e-4)**2;w/=w.sum(1,keepdims=True);n=norm(np.einsum('nk,nkj->nj',w,Ns[ix]));q=np.einsum('nk,nkj->nj',w,Cs[ix]);h=((X[i]-q)*n).sum(1);X=X.copy();X[i]=q+(X[i]-q)-n*h[:,None]+n*np.clip(h,bas,haut+np.maximum(0,deb-t[i])*pente)[:,None];return X
def fabrique(k,ver,nm_only=False):
    t0=time.time();f,V,JT,pose,Q,P,F,W=prepare(k,ver);g=np.random.default_rng(f['graine']);B=fk(JT,pose);bpy.ops.wm.read_factory_settings(use_empty=True);M0=reduit();surtete=ver=='assis' or not POSES[k].get('casque')
    T=construire_tete(V,JT,f if ver=='pied' and POSES[k].get('casque') else {**f,'gorge':0});barbe(T,g);chig=cheveux(T,f,g,surtete);pc=T['pieces'];oT=lambda n:os_seul(n,'head');L={}          # L : nom -> (morceau au repos avec poids, matière, noeud, catégorie)
    def met(n,m,mat,noeud,cat,monde=False):
        if 'W' not in m:m['W']=oT(len(m['V']))
        m={q:m[q] for q in m if isinstance(m[q],np.ndarray)};m['F']=tri(m['F'])
        if not monde:
            n_=len(m['V']);A=np.array([np.c_[B[b][0],B[b][1]] for b in skel()[0]]);K=np.einsum('nk,kij->nij',m['W'],A);m['N']=norm(np.einsum('nij,nj->ni',K[:,:,:3],m['N']));m['V']=np.einsum('nij,nj->ni',K[:,:,:3],m['V'])+K[:,:,3]
        L[n]=(m,mat,noeud,cat)
    h=T['haut'];ce=np.array((0,(JT['eye.L'][0][1]+JT['eye.R'][0][1])/2-.002,(JT['eye.L'][0][2]+JT['eye.R'][0][2])/2-.068))
    tete={**{q:h[q] for q in NET},'W':h['Wm'],'P0':h['P0'],'paup':poids_paupieres(V,JT,h)};met('tete',tete,'peau','tete','tete')
    for i,c in enumerate('LR'):
        for a,nom,mat in ((pc['globe'],'globe','peau'),(pc['cornee'],'cornee','verre')):
            m={q:a[i][q] for q in NET};m['W']=os_seul(len(m['V']),'eye.'+c);met(nom+c,m,mat,'tete','fixe')
    met('mouille',joint(pc['mouille']),'verre','tete','fixe');met('cils',joint(pc['cils']),'peau','tete','cartes')
    for i,(m,_) in enumerate(T['cartes']):met('poil%d'%i,m,'peau','tete','cartes')
    for m in chig:met('chignon',m,'peau','tete','reste')
    # casque
    R,MC,c=casque(f['casque']['type'],f)
    if f['casque'].get('lunettes'):l=lunettes(c['k']);R['monture']=l['monture'];R['lverre']=l['verre'];R['lsangle']=l['sangle']
    if f['casque'].get('casquette'):R['casquette']=casquette(c['k'])
    if 'visiere' in f['casque']:a,b=visiere(c,c['k'],f['casque']['visiere']);R['visiere']=a;R['pivot']=b
    if surtete:
        D=R['doublure'];hp=h['V']-ce;dd,ii=cKDTree(hp).query(D['V']);x_,y_=np.abs(D['V'][:,0]),D['V'][:,1];bo=cKDTree(R['joint']['V']).query(D['V'])[0];w=sm(.045,.075,x_)*sm(.045,.0,y_)*sm(.001,.016,bo);D['V']=D['V']+(hp[ii]-D['V'])/np.maximum(dd,1e-6)[:,None]*(np.clip(dd-.003,0,.034)*w)[:,None];l=soude(D['V']);n_=nrm(D['V'],D['F'],l);D['N']=n_*np.sign((n_*D['N']).sum())   # mousses de joue
        R['jugulaire']=jugulaire(h['V']-ce)
        for n,m in R.items():m=dict(m);m['V']=m['V']+ce;met('c_'+n,m,'verre' if n in('visiere','lverre') else 'casque','tete',{'coque':'coque','doublure':'doublure','monture':'monture','visiere':'visiere'}.get(n,'reste'))
    else:
        q=POSES[k]['casque'];sh=at(B,JT['upperarm01.L'][0],'upperarm01.L');
        for n,m in R.items():
            m=dict(m);m['V']=m['V']@q['rot'].T+sh+np.array(q['pos']);m['N']=m['N']@q['rot'].T;m['W']=os_seul(len(m['V']),'spine04');met('c_'+n,m,'verre' if n in('visiere','lverre') else 'casque','buste',{'coque':'coque','doublure':'doublure','monture':'monture','visiere':'visiere'}.get(n,'reste'),True)
    if f.get('masque'):                            # cagoule portée : seuls les yeux restent découverts
        q=T['Q0'];a=np.abs(q[...,0]);e=sm(1.1,.9,np.sqrt((a/.060)**4+((q[...,1]-.737)/.021)**4))*(q[...,2]>.05);m=(1-e)*T['plein'];T['col']=T['col']*(1-m[...,None])+np.array(f['masque'])*(1+.10*np.sin(q[...,0]*6000))[...,None]*m[...,None];T['rug']=T['rug']*(1-m)+.92*m
    # combinaison
    R_=patrons(P,F,W,[Q],JT);e=deplie(R_);bpy.ops.wm.read_factory_settings(use_empty=True);code={'bras':1,'jambe':2,'torse':3};ns=normales(Q,F);KQ=cKDTree(Q)
    for m in R_:m['nm']=np.full((len(m['V']),1),float(code[m['nom'][0]]*m['nom'][1]));m['V']=m['Q0']
    for nom,no in (('torse','buste'),('bras','bras'),('jambe','jambes')):pass
    for m in R_:m['gr']=np.full((len(m['V']),1),{'torse':0.,'bras':1.,'jambe':2.}[m['nom'][0]])
    S=joint([{q:v for q,v in m.items() if isinstance(v,np.ndarray)} for m in R_]);
    CP=lbs(V[:NB],B,skel()[3][:NB]);G=gants(V);G[0]['JT']=JT;Bo=bottes(V,JT);Bo[0]['JT']=JT
    for m in G:met('gant%d'%m['s'],{q:m[q] for q in (*NET,'W')},'peau','bras','gants')
    for m in Bo:met('botte%d'%m['s'],{q:m[q] for q in (*NET,'W')},'peau','jambes','bottes')
    FC,_=faces_corps();Cs,Fs,_=subdiv(CP,FC);Ns=normales(Cs,Fs);o_=skel()[0];gr_=S['gr'][:,0];PM=S['P']*(1,1,1);PM=np.c_[np.abs(PM[:,0]),PM[:,1:]];gg=groupes();so_=np.zeros(len(gr_));Xr=lbs(S['P'],B,S['W'])
    for a_,b_,g_,no,nm_ in (('lowerarm01','wrist',1.,'bras','poignet'),('lowerleg01','foot',2.,'jambes','cheville')):
        if g_==2 and not f['tenue'].get('chevilles',1):continue
        A0,B0=JT[a_+'.L'][0],JT[b_+'.L'][0];u=norm(B0-A0);t=(PM-B0)@u
        for c,sg in (('L',1),('R',-1)):            # la manche ne glisse pas au-delà du poignet
            ua=norm(at(B,JT[b_+'.'+c][0],b_+'.'+c)-at(B,JT[a_+'.'+c][0],a_+'.'+c));k_=(gr_==g_)&(np.sign(S['P'][:,0])==sg);S['V'][k_]+=np.outer(((Xr-S['V'])[k_]@ua)*sm(-.26,-.09,t[k_]),ua)
        S['V']=serre_manche(S['V'],t,gr_==g_,Cs,Ns,*((.0012,.0030,-.050) if g_==1 else (.0066,.0078,-.085)),Xr);so_=np.maximum(so_,(gr_==g_)*sm(-.10,-.07,t)*.8)
        for c,sg in (('L',1),('R',-1)):
            c0=JT[b_+'.'+c][0];u_=norm(c0-JT[a_+'.'+c][0]);se=np.nonzero(((gg['avant']+gg['main'] if g_==1 else gg['tibia']+gg['pied'])>.5)&(np.sign(V[:NB,0])==sg)&(np.linalg.norm(V[:NB]-c0,axis=1)<.15))[0]
            rg=[(-.0575,.0040),(-.060,.0078),(-.057,.0088),(-.038,.0066),(-.016,.0048),(.004,.0040),(.016,.0036),(.019,.0020)] if g_==1 else [(-.092,.007),(-.094,.0098),(-.090,.0108),(-.072,.0104),(-.054,.0100),(-.040,.0094),(-.038,.006)]
            met(nm_+c,manchette(V,c0,u_,se,rg,'cuir' if g_==1 else 'maille'),'peau',no,'bord')
    l=soude(S['P'],1e-6)
    S['V']=S['V']*(1-so_[:,None])+lisse_l(S['V'],np.c_[tri(S['F']),tri(S['F'])[:,2]],l,3)*so_[:,None];l=soude(S['V'],1e-6);S['N']=nrm(S['V'],S['F'],l);SM=dict(S);SM['mm']=1000/e;SM['JT']=JT;met('combi',{q:S[q] for q in ('V','N','UV','F','W','gr')},'peau','combi','combi',True)
    co,cc,rr,D,a=col(V,JT,f);met('col',co,'peau','buste','col');X=L['col'][0]['V'];nr=len(X)//7;d,ix=cKDTree(S['V']).query(X[:nr],k=6);p=S['V'][ix].mean(1)+S['N'][ix].mean(1)*.0016;X[nr:2*nr]+=(p-X[:nr])*.35;X[:nr]=p
    for _ in range(3):                             # le col reste au-dessus du tissu, sans trou
        Y=X[nr:4*nr];d,ix=cKDTree(S['V']).query(Y,k=6);n_=norm(S['N'][ix].mean(1));e=np.clip(.0022-((Y-S['V'][ix].mean(1))*n_).sum(1),0,.012)*(d[:,0]<.02);e=e.reshape(3,nr);e=np.maximum(e,.5*(np.roll(e,1,1)+np.roll(e,-1,1)));Y+=n_*e.reshape(-1,1)
    L['col'][0]['N']=nrm(X,L['col'][0]['F'],soude(X,1e-5))
    if f['tenue'].get('cagoule'):met('cagoule',cagoule(V,JT,cc,rr,D,a,f),'peau','buste','cagoule')
    if ver=='assis':
        x=harnais(Q,F,W);x['V']=serre_env(x['V'],.014,.003);x['W']=os_seul(len(x['V']),'spine02');met('harnais',x,'peau','buste','harnais',True)
    # le tissu passe sous la ceinture du col ; manchettes des gants et tiges des bottes sous la combinaison
    print('formes %.0fs'%(time.time()-t0),{n:len(v[0]['F']) for n,v in L.items()},flush=True)
    if ver=='pied':
        y0=min(L[n]['V'][:,1].min() if 0 else L[n][0]['V'][:,1].min() for n in ('botte1','botte-1'));X=L['combi'][0]['V'];X[:,1]=np.maximum(X[:,1],y0+.004);dz=np.array((0,-y0,0));z=at(B,JT['root'][0],'root');dz[0],dz[2]=-z[0],-z[2]
        for v in L.values():v[0]['V']=v[0]['V']+dz
    else:dz=np.zeros(3)
    return f,V,JT,B,T,L,SM,G,Bo,dz,ce,t0
def soude_poles(m,tout):
    """Réunit les sommets confondus aux pôles de la coque (ou partout) : sans cela la forme réduite garde 360 triangles."""
    l=soude(m['V'],1e-5);c=np.bincount(l)[l];k=np.ones(len(l),bool) if tout else c>20;i=np.arange(len(l));_,p=np.unique(l,return_index=True);i[k]=p[l[k]];F=i[tri(m['F'])];F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0])];return compacte({**m,'F':F})
def coupe_cachee(m,garde):
    F=m['F'];k=garde[F].any(1);return compacte({**m,'F':F[k]})
def morceaux(k,ver):
    """Formes posées, occlusion et niveaux de détail."""
    f,V,JT,B,T,L,SM,G,Bo,dz,ce,t0=fabrique(k,ver)
    if ver=='assis' or not POSES[k].get('casque'):   # sous le casque : on ne garde que le visage
        m,mat,no,ca=L['tete'];p=m['P0'];a=np.degrees(np.arctan2(np.abs(p[:,0]),p[:,2]-.055));ga=(a<97)&(p[:,1]<(.800 if f['casque']['type']=='jet' else .790))|(p[:,1]<.66);L['tete']=(coupe_cachee(m,ga),mat,no,ca)
    # occlusion
    ob={n:moyen(v[0],{'tete':7000,'combi':9000,'coque':4000,'doublure':3000}.get(v[3],3000)) if v[3] not in('cartes','fixe') else None for n,v in L.items()};cl=[n for n in ob if ob[n] is not None and L[n][1]!='verre'];pr=[ob[n] for n in cl]
    for n,o in zip(cl,occlusion(pr,pr,.14 if ver=='pied' else .16)):L[n][0]['ao']=reporte(L[n][0],ob[n],o)[:,None]
    for n,v in L.items():
        if 'ao' not in v[0]:v[0]['ao']=np.ones((len(v[0]['V']),1))
    i=cKDTree(ob['tete']['V'])
    for n in L:
        if L[n][3]=='cartes':L[n][0]['ao']=.25+.75*L['tete'][0]['ao'][cKDTree(L['tete'][0]['V']).query(L[n][0]['V'])[1]]
    print('occlusion %.0fs'%(time.time()-t0),flush=True)
    # budgets
    res=[]
    for bud in LOD[ver]:
        r={};haut_=bud>=12000;tout={n:v for n,v in L.items()};fixe=0;red=[]
        for n,(m,mat,no,ca) in tout.items():
            if n=='mouille' and bud<12000 or n.startswith('cornee') and bud<4000 or n in('c_pivot','c_joint','c_jugulaire','c_lsangle','mouille') and bud<4000 or ca=='bord' and bud<4000:continue
            if ca=='cartes':
                rg=round(1/(1-len(m['F'])/len(m['V'])));ix=m['F'][:,0]//(2*rg);nc=ix.max()+1;long_=rg>3            # rangs par carte : chaque carte est gardée ou retirée entière
                q={40000:1.,15000:(.36 if long_ else .34 if nc<2400 else .2) if ver=='pied' else .28,5000:.10,1500:0}[bud]
                if n=='cils':q=min(1,q*2.2) if bud>=12000 else 0
                if q==0:continue
                m=compacte({**m,'F':m['F'][np.isin(ix,np.random.default_rng(3).permutation(nc)[:int(nc*q)])]})
                r[n]=m;fixe+=len(m['F'])
            elif ca=='fixe':
                x=simplifie(m,{40000:len(m['F']),15000:220,5000:90,1500:40}[bud],wn=.02,wuv=.2) if not(haut_ and ver=='pied' and bud==40000) else m;r[n]=x;fixe+=len(x['F'])
            else:red.append(n)
        pd=np.array([PO[L[n][3]]/sum(L[z][3]==L[n][3] for z in red) for n in red]);rest=bud-fixe-(1800 if bud==40000 and f.get('barbe',{}).get('trace') else 0);cib=pd/pd.sum()*rest;nmax=np.array([len(L[n][0]['F']) for n in red])
        for _ in range(6):
            tr=cib>nmax;ex=(cib-nmax)[tr].sum();cib[tr]=nmax[tr]
            if ex<1:break
            li=~tr;cib[li]+=ex*pd[li]/pd[li].sum()
        for tour_ in range(4):
            for n,ci in zip(red,cib):
                m=L[n][0];ca=L[n][3];m=soude_poles(m,ca=='doublure') if bud<=5000 and ca in('coque','doublure') else soude_poles(m,True) if ca=='visiere' else m;x=simplifie(m,int(ci)*.995,wn={'tete':.02,'combi':.03,'gants':.01}.get(ca,.02),wuv={'combi':.02}.get(ca,.05) if bud>5000 else .004,opt=0 if bud>5000 else 32)
                x['N']=nrm(x['V'],x['F'],soude(x['V'],1e-6));r[n]=x
            ob_=np.array([len(r[n]['F']) for n in red]);dep=sum(len(m['F']) for m in r.values())-bud
            if dep<=0:break
            dur=ob_>cib*1.15;li=~dur;cib[li]-=(dep+4)*cib[li]/cib[li].sum()
        res.append(r);print(ver,bud,sum(len(m['F']) for m in r.values()),{n:len(m['F']) for n,m in r.items()} if 1 else '',flush=True)
    return V,JT,B,T,L,SM,G,Bo,dz,res,t0
def finit(k,ver):
    import pickle;pk='%s/%d_%s.pkl'%(CACHE,k,ver);os.makedirs(OUT,exist_ok=True)
    if os.environ.get('REPRISE') and os.path.exists(pk):V,JT,B,T,L,SM,G,Bo,dz,res=pickle.load(open(pk,'rb'));f=FICHES[k];t0=time.time()
    else:V,JT,B,T,L,SM,G,Bo,dz,res,t0=morceaux(k,ver);f=FICHES[k];pickle.dump((V,JT,B,T,L,SM,G,Bo,dz,res),open(pk,'wb'))
    b0=res[0];A=dict(c=np.full((TA,TA,3),.1,'f'),n=np.tile(np.array((0,0,1.),'f'),(TA,TA,1)),o=np.tile(np.array((1,.8,0.),'f'),(TA,TA,1)),m=np.zeros((TA,TA,3),'f'))
    # cuisson
    T['col']=T['col']*np.array(f.get('ton',(1,1,1)));atlas_visage(T,A)
    def cuis(fen,hi,bas,Hm,plein=None,marge=6):
        pl,(Ph,Nh,ao),_=trame(hi['UV'],hi['F'],[hi['V'],hi['N'],hi['ao']],*fen,marge=marge);x0,y0,x1,y1=fen;n=cuire(Ph,norm(Nh),Hm,bas,fen,pl);A['n'][y0:y1,x0:x1]=np.where(pl[...,None],n,A['n'][y0:y1,x0:x1]);A['o'][y0:y1,x0:x1,0]=np.where(pl,ao[...,0],A['o'][y0:y1,x0:x1,0]);return pl
    def pose_(fen,pl,c,M,r,b=0.):
        x0,y0,x1,y1=fen;q=pl[...,None];A['c'][y0:y1,x0:x1]=np.where(q,c,A['c'][y0:y1,x0:x1]);A['m'][y0:y1,x0:x1]=np.where(q,M,A['m'][y0:y1,x0:x1]);A['o'][y0:y1,x0:x1,1]=np.where(pl,r,A['o'][y0:y1,x0:x1,1]);A['o'][y0:y1,x0:x1,2]=np.where(pl,b,A['o'][y0:y1,x0:x1,2])
    peint_pieces(f,A)
    cuis(ZT,L['tete'][0],b0['tete'],T['relief'])
    pl,c,M,r,H=peint_combi(SM,f);hi=L['combi'][0];cuis(ZS,hi,b0['combi'],H,marge=8);pose_(ZS,pl,c,M,r)
    for z,pf,ms,nom in ((ZG,peint_gants,G,'gant1'),(ZB,peint_bottes,Bo,'botte1')):pl,c,M,r,H=pf(ms,f);cuis(z,L[nom][0],b0[nom],H,marge=5);pose_(z,pl,c,M,r)
    c,M,r,H,_=peint_casque(f);pl=cuis(ZC,L['c_coque'][0],b0['c_coque'],H*0);tot=np.ones(c.shape[:2],bool);pose_(ZC,tot,c,M,r)
    gx,gy=np.gradient(H,axis=1)/.0008,np.gradient(H,axis=0)/.0006;x0,y0,x1,y1=ZC;n=A['n'][y0:y1,x0:x1];n[...,0]-=gx;n[...,1]+=gy;A['n'][y0:y1,x0:x1]=norm(n)
    A['o'][...,0]=.18+.82*np.clip(A['o'][...,0],0,1)**.9
    print('cuisson %.0fs'%(time.time()-t0),flush=True)
    ecrit(k,ver,f,JT,B,dz,A,res,L,t0)
def red_w(W):
    R=W@reduit();i=np.argsort(-R,1)[:,:4];w=np.take_along_axis(R,i,1);w/=w.sum(1,keepdims=True);q=np.floor(w*255+.5).astype(int);q[:,0]+=255-q.sum(1);return i,q
def part(m,no,V):
    y=V[:,1]
    if no=='tete':return 0*y
    if no=='buste':return sm(-.10,-.19,y)
    if no=='bras':return sm(.02,.30,V[:,2])*sm(.14,.30,V[:,2]+np.maximum(0,V[:,2]))*1.
    return np.clip((V[:,2]-.02)/.42,0,1)**1.2
def ecrit(k,ver,f,JT,B,dz,A,res,L,t0):
    for tel in (0,1):
        n=TA//(2 if tel else 1);im={};z=lambda a:a if not tel else a.reshape(n,2,n,2,3).mean((1,3))
        im['c']=jpg(image(srgb(z(A['c']))),86 if tel or ver=='assis' else 83-18*(f.get('cheveux',{}).get('type')=='epis'));im['n']=jpg(image(norm(z(A['n']))*.5+.5),86 if tel else 84 if ver=='assis' else 79-20*(f.get('cheveux',{}).get('type')=='epis'));im['o']=jpg(image(z(A['o'])),80-25*(ver=='pied' and not tel and f.get('cheveux',{}).get('type')=='epis'));im['m']=jpg(image(z(A['m'])).resize((n//2,n//2),Image.LANCZOS),86)
        if ver=='assis':lots=[('',res[0]),('_1',res[1]),('_2',res[2])] if not tel else [('_2',res[2])]
        else:lots=[('',res[0])] if not tel else [('',res[1])]
        nd=[]
        for suf,r in lots:
            no={}
            for nom,m in r.items():
                _,mat,noe,ca=L[nom];par=[(noe,m)]
                if ver=='pied':par=[('corps',m)]
                elif noe=='combi':
                    gr=m['gr'][:,0][m['F'][:,0]];par=[(q,compacte({**m,'F':m['F'][gr==i]})) for i,q in enumerate(('buste','bras','jambes')) if (gr==i).any()]
                for q,x in par:
                    x=dict(x);i,w=red_w(x['W'])
                    if nom=='tete':i,w=paupieres(x,i,w,f,JT,V=None)
                    z_=np.linalg.norm(x['N'],axis=1)<.5
                    if z_.any():x['N']=x['N'].copy();x['N'][z_]=L[nom][0]['N'][cKDTree(L[nom][0]['V']).query(x['V'][z_])[1]] if nom in L else (0,1,0);y_=np.linalg.norm(x['N'],axis=1)<.5;x['N'][y_]=(0,1,0)
                    x['J'],x['W']=i,w;p=part(x,q,x['V']) if ver=='assis' else np.zeros(len(x['V']));x['C']=np.stack([np.ones(len(p)),p,np.zeros(len(p)),np.ones(len(p))],1)
                    no.setdefault(q,{}).setdefault('peau' if mat=='peau' else 'casque',[[],[]])[1 if mat=='verre' else 0].append({a:x[a] for a in (*NET,'J','W','C')})
            for q,ms in no.items():nd.append((q+suf,[(a,joint(b[0]+b[1])) for a,b in sorted(ms.items(),reverse=True)]))
        tete_=lambda b:JT[b][0]
        SRC={'bassin':'root','ventre':'spine03','poitrine':'spine02','cou':'neck01','tete':'head','oeil_G':'eye.L','oeil_D':'eye.R','paup_G':'eye.L','paup_D':'eye.R'};
        for s,c in (('G','L'),('D','R')):
            for a,b in (('bras','upperarm01'),('avant','lowerarm01'),('main','wrist'),('cuisse','upperleg01'),('tibia','lowerleg01'),('pied','foot')):SRC[a+'_'+s]=b+'.'+c
        os_=[[n_,p]+[round(float(v),5) for v in at(B,tete_(SRC[n_]),SRC[n_])+dz] for n_,p in zip(OS,PERE)]
        ex=dict(id=f['id'],nom=f['nom'],version=ver,os=os_,tenue=f['look'],**({'fume':f['casque']['fume']} if 'fume' in f['casque'] else {}));fn='%s/%s_%s%s.glb'%(OUT,f['id'],ver,'_tel' if tel else '');glb(fn,nd,im,ex);print(os.path.basename(fn),os.path.getsize(fn)//1024,'Kio',{a:len(b)//1024 for a,b in im.items()},{a:sum(len(x['F']) for _,x in b) for a,b in nd},'%.0fs'%(time.time()-t0),flush=True)
def paupieres(x,i,w,f,JT,V=None):
    if 'paup' not in x:return i,w
    p=x['paup'];r=OS.index('tete');R=np.zeros((len(p),len(OS)));np.put_along_axis(R,i,w/255.,1);
    for c,s in ((0,'paup_G'),(1,'paup_D')):R=R*(1-p[:,c:c+1]);R[:,OS.index(s)]+=p[:,c]
    i=np.argsort(-R,1)[:,:4];q=np.floor(np.take_along_axis(R,i,1)*255+.5).astype(int);q[:,0]+=255-q.sum(1);return i,q
if __name__=='__main__':finit(int(sys.argv[1]),sys.argv[2]);os._exit(0)
