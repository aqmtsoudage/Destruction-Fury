import bpy, numpy as np
from PIL import Image
import os
R=os.environ.get('RAW','/home/claude/tex/raw'); O='/home/claude/tex'; SUF=os.environ.get('SUF','')
def load_raw(p):
    im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'
    w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); return a.reshape(h,w,4)[::-1,:,:3]
# concrete: R = albedo luminance detail (mean .5), G,B = normal xy ; plus preview
alb=np.asarray(Image.open(f'{R}/concrete_alb.png').convert('RGB'),np.float32)/255
nrm=load_raw(f'{R}/concrete_nrm.png'); dat=load_raw(f'{R}/concrete_dat.png')
ao=np.clip(dat[:,:,2],0,1)
lum=(alb**2.2)@np.array([.3,.59,.11])*(.55+.45*ao**1.2); lum=lum/lum.mean()*.5
n=nrm*2-1; n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-6
enc=np.stack([np.clip(lum,0,1),n[:,:,0]*.5+.5,n[:,:,1]*.5+.5],2)
Image.fromarray((enc*255+.5).astype(np.uint8)).save(f'{O}/concrete{SUF}.jpg',quality=88,subsampling=0)
print('concrete',enc.shape,float(lum.std()))
if SUF: raise SystemExit(0)
# ripples: 4x4 atlas of normal xy
A=np.zeros((512,512,3),np.float32)
for f in range(16):
    r=load_raw(f'{R}/rip_{f:02d}.png'); r=r*2-1; r/=np.linalg.norm(r,axis=2,keepdims=True)+1e-6
    y,x=divmod(f,4); A[y*128:(y+1)*128,x*128:(x+1)*128]=np.stack([r[:,:,0]*.5+.5,r[:,:,1]*.5+.5,np.full(r.shape[:2],.5)],2)
Image.fromarray((A*255+.5).astype(np.uint8)).save(f'{O}/ripples.png',optimize=True)
prev=np.concatenate([np.repeat(enc[:512,:512,0:1],3,2),A],1)
Image.fromarray((prev*255).astype(np.uint8)).save('/tmp/more_prev.png')
