"""Blender: (1) corrugated galvanised roof sheet with rust/dirt run-off streaks (tile: 4 corrugations across, full slope along),
(2) straw bale face (compressed straw flakes + two twine strings)."""
import sys
src=open('/home/claude/work/blend_tex.py').read().split('\nfor w in which:')[0]
exec(src)
import numpy as np, bpy, math

def make_roof():
    T=1.0;rng=np.random.default_rng(71);sc=reset(T);sc.render.resolution_x=sc.render.resolution_y=512
    streak=fbm(256,2.4,rng);st2=fbm(128,3.2,rng);fine=fbm(512,1.2,rng)
    def H(u,v):
        return .022*np.sin(2*np.pi*4*u)+sample(fine,u,v)*.0002
    def colf(u,v,z):
        # galvanised zinc, darker run-off streaks running down the slope (along v), rust near the bottom edge of each sheet
        s=np.clip(sample(streak,u*1.0,v*.08)*.5+.1,0,1)            # stretched along v
        sheet=(v*9)%1.0;rustb=np.clip((sheet-.82)/.18,0,1)*np.clip(sample(st2,u*3,v*.5)*.6+.5,0,1)
        g=np.stack([.52+.03*sample(fine,u,v),.535+.03*sample(fine,u,v),.55+.03*sample(fine,u,v)],1)
        g*=(1-.45*s)[:,None]
        valley=np.clip(-np.sin(2*np.pi*4*u),0,1)[:,None]          # dirt collects in the valleys
        g*=1-.18*valley
        rust=np.array([.33,.16,.06]);g=g*(1-rustb[:,None]*.8)+rust*rustb[:,None]*.8
        return np.clip(g,0,1)
    ground(T,H,colf,lambda u,v,z:np.full(len(u),.4),n=384)
    render_all('roof',-.025,.025,.02)

def make_bale():
    T=.5;rng=np.random.default_rng(83);sc=reset(T);sc.render.resolution_x=sc.render.resolution_y=512
    h1=fbm(128,3.0,rng)
    H=lambda u,v:sample(h1,u,v)*.004
    ground(T,H,lambda u,v,z:np.stack([.46+0*u,.36+0*u,.15+0*u],1),lambda u,v,z:np.full(len(u),.9),n=200)
    def col(r):
        k=r.random()
        if k<.65:return np.array([.62,.5,.24])*r.uniform(.8,1.15)
        if k<.9:return np.array([.74,.64,.35])*r.uniform(.85,1.1)
        return np.array([.4,.32,.15])*r.uniform(.8,1.1)
    # compressed straw: mostly horizontal stalks, some random
    Vs=[];F0=[]
    sticks('straw',T,2600,H,rng,(.04,.16),.0016,col,.8)
    # twine: two dark strings across
    for u0 in (.28,.69):
        x=-T/2+u0*T
        for k in range(3):
            pass
    def twine(name,x):
        V=[];F=[];C=[];R=[]
        n=60;r=.0035
        for i in range(n+1):
            y=-T/2-.02+(T+.04)*i/n
            for a in range(6):
                th=a/6*2*np.pi;V.append((x+np.cos(th)*r,y,H((x+T/2)/T,(y+T/2)/T)+.006+np.sin(th)*r));C.append((.16,.12,.07));R.append(.7)
        for i in range(n):
            for a in range(6):
                p=i*6+a;q=i*6+(a+1)%6;F+= [(p,q,q+6),(p,q+6,p+6)]
        mesh_obj(name,np.array(V,np.float32),np.array(F,np.int32),np.array(C,np.float32),np.array(R,np.float32))
    twine('tw1',-T/2+.28*T);twine('tw2',-T/2+.69*T)
    render_all('bale',-.01,.012,.01)

for w in which:
    globals()['make_'+w]();print('DONE',w,flush=True)
