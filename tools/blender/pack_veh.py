"""Empaquette les véhicules exportés (vexp/<id>.json + .bin) en veh/cars.dat (gz, format DFV1) et veh/cars.json.
Variables : DF_VEXP (dossier d'export), DF_VEH (dossier de sortie), IDS (liste séparée par des virgules, défaut : les 30)."""
import json,gzip,struct,os,base64
HERE=os.path.dirname(os.path.abspath(__file__))
VEXP=os.environ.get('DF_VEXP',HERE+'/vexp');VEH=os.environ.get('DF_VEH',HERE+'/veh')
ids=os.environ.get('IDS','rc,sd,ht,wg,x4,jp,rd,pk,tr,dp,tw,bs,mv,ml,ct,sp,mk,mx,cy,rv,tg,x3,rr,dt,mu,my,cp,rm,ji,ra').split(',')
os.makedirs(VEH,exist_ok=True)
metas=[];bins=[]
for i in ids:
    m=json.load(open(f'{VEXP}/{i}.json'));b=open(f'{VEXP}/{i}.bin','rb').read()
    m['mats']={k:v for k,v in m['mats'].items() if k not in('ground','tyre','rim')}
    metas.append(m);bins.append(b)
# json length padded so that binary starts 4-aligned; offsets 'b' absolute in the decompressed buffer
def build(js_len):
    off=8+js_len;off+=(-off)%4;out=[]
    for m,b in zip(metas,bins):m['b']=off;off+=len(b);off+=(-off)%4
    return json.dumps({'v':metas},separators=(',',':')).encode()
js=build(0)
for _ in range(5):
    L=len(js)+64;js2=build(L)
    js2=js2+b' '*(L-len(js2)) if len(js2)<=L else None
    if js2:js=js2;break
data=bytearray(b'DFV1'+struct.pack('<I',len(js))+js)
while len(data)%4:data.append(0)
for m,b in zip(metas,bins):
    assert len(data)==m['b'],(len(data),m['b']);data+=b
    while len(data)%4:data.append(0)
gz=gzip.compress(bytes(data),9)
open(f'{VEH}/cars.dat','wb').write(gz)
open(f'{VEH}/cars.json','w').write(json.dumps({'gz':base64.b64encode(gz).decode()}))
print('raw',len(data),'gz',len(gz),'ids',','.join(ids))
