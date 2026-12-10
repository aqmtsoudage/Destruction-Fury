import bpy, numpy as np
from PIL import Image
R='/home/claude/tex/raw'; O='/home/claude/tex'
def load_raw(p):
    im=bpy.data.images.load(p); im.colorspace_settings.name='Non-Color'
    w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); return a.reshape(h,w,4)[::-1,:,:3]
prev=[]
for nm in ('roof','bale'):
    alb=np.asarray(Image.open(f'{R}/{nm}_alb.png').convert('RGB'),np.float32)/255
    nrm=load_raw(f'{R}/{nm}_nrm.png');dat=load_raw(f'{R}/{nm}_dat.png');ao=np.clip(dat[:,:,2],0,1)
    lin=(alb**2.2)*(.45+.55*ao**1.3)[:,:,None];a=np.clip(lin,0,1)**(1/2.2)
    n=nrm*2-1;n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-6;n=n*.5+.5
    Image.fromarray((a*255+.5).astype(np.uint8)).save(f'{O}/{nm}_a.jpg',quality=88)
    Image.fromarray((np.clip(n,0,1)*255+.5).astype(np.uint8)).save(f'{O}/{nm}_n.jpg',quality=90,subsampling=0)
    prev+= [a[:256,:256],n[:256,:256]]
Image.fromarray((np.concatenate(prev,1)*255).astype(np.uint8)).save('/tmp/decor_prev.png')
