import bpy, numpy as np
from PIL import Image
R='/home/claude/tex/raw'; O='/home/claude/tex'
im=bpy.data.images.load(f'{R}/rim_nrm.png'); im.colorspace_settings.name='Non-Color'
w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); n=a.reshape(h,w,4)[::-1,:,:3]*2-1
t=np.stack([n[:,:,0],n[:,:,2],-n[:,:,1]],2); t/=np.linalg.norm(t,axis=2,keepdims=True)+1e-6
Image.fromarray(((t*.5+.5)*255+.5).astype(np.uint8)).save(f'{O}/rim_n.jpg',quality=92,subsampling=0)
b=np.asarray(Image.open(f'{R}/rim_beauty.png').convert('RGB'),np.float32)/255
Image.fromarray((b*255+.5).astype(np.uint8)).save(f'{O}/rim_a.jpg',quality=90)
rng=np.random.default_rng(3);f=b*np.array([.36,.31,.27]);sp=(rng.random(b.shape[:2])>.985)[:,:,None]*np.array([.5,.24,.07]);f=np.clip(f+sp*.6,0,1)
Image.fromarray((f*255+.5).astype(np.uint8)).save(f'{O}/rimf_a.jpg',quality=90)
