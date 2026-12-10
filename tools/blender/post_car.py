import bpy, numpy as np
from PIL import Image, ImageFilter
import os,sys
R=os.environ.get('RAW','/home/claude/tex/raw/car'); O='/home/claude/tex'; SUF=os.environ.get('SUF','')
def load_raw(p,ch=3):
    im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'
    w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); return a.reshape(h,w,4)[::-1,:,:ch]
# --- tyre: albedo * AO, normal = Blender normal + height-derived detail (raised letters), roughness in alpha-free jpg
alb=np.asarray(Image.open(f'{R}/tire_alb.png').convert('RGB'),np.float32)/255
nrm=load_raw(f'{R}/tire_nrm.png');dat=load_raw(f'{R}/tire_dat.png')
h=dat[:,:,0];ao=np.clip(dat[:,:,1],0,1)
lin=(alb**2.2)*(.35+.65*ao**1.4)[:,:,None];lin*=1+.25*np.clip(h*4,0,1)[:,:,None]   # lug tops slightly lighter (worn rubber)
a_out=np.clip(lin,0,1)**(1/2.2)
n=nrm*2-1
gy,gx=np.gradient(h*.02*40*(2048/alb.shape[1]))  # height in metres-ish -> slope per pixel
n[:,:,0]-=gx*6;n[:,:,1]+=gy*6
n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-6
n_out=np.stack([n[:,:,0]*.5+.5,n[:,:,1]*.5+.5,n[:,:,2]*.5+.5],2)
Image.fromarray((a_out*255+.5).astype(np.uint8)).save(f'{O}/tire_a{SUF}.jpg',quality=90)
Image.fromarray((np.clip(n_out,0,1)*255+.5).astype(np.uint8)).save(f'{O}/tire_n{SUF}.jpg',quality=92,subsampling=0)
if SUF: raise SystemExit(0)
# --- wear atlas: R scratches, G rust (inverted render), B grime streaks (inverted render)
scr=np.asarray(Image.open(f'{R}/wear_scratch.png').convert('L'),np.float32)/255
rust=1-np.asarray(Image.open(f'{R}/wear_rust.png').convert('L'),np.float32)/255
gri=1-np.asarray(Image.open(f'{R}/wear_grime.png').convert('L'),np.float32)/255
rust=np.asarray(Image.fromarray((rust*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),np.float32)/255
gri=np.asarray(Image.fromarray((gri*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)),np.float32)/255
W=np.stack([scr,rust,gri],2)
Image.fromarray((np.clip(W,0,1)*255+.5).astype(np.uint8)).save(f'{O}/carwear.png',optimize=True)
prev=np.concatenate([np.repeat(W[:512,:512,i:i+1],3,2) for i in range(3)],1)
Image.fromarray((prev*255).astype(np.uint8)).save('/tmp/wear2.png')
pt=np.concatenate([a_out[:,:1024],n_out[:,:1024]],0);Image.fromarray((np.clip(pt,0,1)*255).astype(np.uint8)).save('/tmp/tire2.png')
print(scr.mean(),rust.mean(),gri.mean())
