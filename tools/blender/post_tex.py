import bpy, numpy as np, json, os
from PIL import Image
import os
R=os.environ.get('RAW','/home/claude/tex/raw'); O='/home/claude/tex'; BIG=os.environ.get('BIG')=='1'; PD=16 if BIG else 8; TS=2048 if BIG else 1024
def load_raw(p):
    im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'
    w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4)[::-1,:,:3]; return a
order=['grass','asphalt','mud','sand']; tiles_a={}; tiles_n={}; means=[]
for s in order:
    alb=np.asarray(Image.open(f'{R}/{s}_alb.png').convert('RGB'),np.float32)/255
    nrm=load_raw(f'{R}/{s}_nrm.png'); dat=load_raw(f'{R}/{s}_dat.png')
    ao=np.clip(dat[:,:,2],0,1)[:,:,None]
    lin=alb**2.2*(.5+.5*ao**1.3)
    srgb=np.clip(lin,0,1)**(1/2.2)
    n=nrm*2-1; n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-6
    enc=np.stack([n[:,:,0]*.5+.5,n[:,:,1]*.5+.5,np.clip(dat[:,:,0],0,1)],2)
    srgb=np.pad(srgb,((PD,PD),(PD,PD),(0,0)),mode='wrap'); enc=np.pad(enc,((PD,PD),(PD,PD),(0,0)),mode='wrap')
    tiles_a[s]=srgb; tiles_n[s]=enc; means.append([float(x) for x in (np.clip(srgb,0,1)**2.2).reshape(-1,3).mean(0)])
    print(s,srgb.shape,means[-1])
def atlas(T):
    A=np.zeros((2*TS,2*TS,3),np.float32)
    A[:TS,:TS]=T['grass'];A[:TS,TS:]=T['asphalt'];A[TS:,:TS]=T['mud'];A[TS:,TS:]=T['sand'];return A
for nm,T,q in (('a',tiles_a,88),('n',tiles_n,84)):
    im=Image.fromarray((np.clip(atlas(T),0,1)*255+.5).astype(np.uint8))
    if BIG:im.save(f'{O}/ground_{nm}4k.jpg',quality=q-4,subsampling=0 if nm=='n' else 2)
    else:
        im.save(f'{O}/ground_{nm}2k.jpg',quality=q,subsampling=0 if nm=='n' else 2)
        im.resize((1024,1024),Image.LANCZOS).save(f'{O}/ground_{nm}1k.jpg',quality=q,subsampling=0 if nm=='n' else 2)
if not BIG:json.dump(means,open(f'{O}/means.json','w'))
else:print('means4k',means)
print(os.popen(f'ls -la {O}').read())
