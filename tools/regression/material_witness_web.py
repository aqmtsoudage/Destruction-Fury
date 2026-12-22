"""Témoin ht sous éclairage nominal harmonisé (Three.js r128, rendu des matériaux réels).
FURY_CHECK_DIR=/tmp/furycheck python3 tools/regression/material_witness_web.py /tmp/temoin 3
Remplacer 3 par 0 pour Low. Le serveur retire la boucle et le préchauffage, conserve les vrais matériaux.
"""
import os, http.server, threading, base64, json, sys, pathlib
from playwright.sync_api import sync_playwright
root=pathlib.Path.cwd()/'docs'
tmp=pathlib.Path(os.environ.get('FURY_CHECK_DIR','/tmp/furycheck'))
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
q=int(sys.argv[2])
hook="""Promise.all([VEHP,CKP]).then(()=>{window.__lodbench=async()=>{
 const sc=new THREE.Scene();sc.background=new THREE.Color(.8,.8,.8);
 const light=new THREE.DirectionalLight(0xffffff,1.5);light.position.set(.412,.695,.589);sc.add(light,new THREE.AmbientLight(0xffffff,.8));
 for(const c of ENV.cv){const ctx=c.getContext("2d");ctx.fillStyle="#e7e7e7";ctx.fillRect(0,0,c.width,c.height)}ENV.needsUpdate=true;renderer.toneMappingExposure=1;
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(120,120),new THREE.MeshStandardMaterial({color:new THREE.Color(.3,.3,.3),roughness:.9}));floor.rotation.x=-Math.PI/2;sc.add(floor);
 const ca=new THREE.PerspectiveCamera(60,960/540,0.1,300);renderer.setPixelRatio(1);renderer.setSize(960,540,false);
 const rows=[];for(const id of ['ht']){let seed=4242;Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)|0;return (seed>>>0)/4294967296};const c=new Car(id,{name:'',isP:false,liv:{base:new THREE.Color(.02,.07,.34).convertLinearToSRGB().getHex(),t:0,c2:0,c3:0},kit:[],fury:false,num:7,cargo:0xd2cab6});sc.add(c.root);await new Promise(r=>setTimeout(r,400));
 for(const [v,az,el,dm] of [["q",35,18,1.9],["s",90,5,1.7],["rq",145,18,1.9]]){const a=az*Math.PI/180,e=el*Math.PI/180,d=4.176*dm;ca.position.set(-Math.sin(a)*Math.cos(e),Math.sin(e),Math.cos(a)*Math.cos(e)).multiplyScalar(d).add(new THREE.Vector3(0,.68,0));ca.lookAt(0,.68,0);
 if(typeof wheelLod==='function')wheelLod(c,ca);
 renderer.render(sc,ca);const info={id,d:v,calls:renderer.info.render.calls,tris:renderer.info.render.triangles,tire:c.wheels[0].tm.geometry.index.count/3,png:renderer.domElement.toDataURL('image/png')};rows.push(info);}

 sc.remove(c.root);disp(c.root);}
 return rows;};});"""
class Handler(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*a,**k):super().__init__(*a,directory=str(root),**k)
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path.split('?')[0] in ('/','/index.html'):
   s=pathlib.Path(os.environ.get('WEB_LOD_HTML',str(root/'index.html'))).read_text()
   assert 'newMatch(true);requestAnimationFrame(loop);' in s
   s=s.replace('newMatch(true);requestAnimationFrame(loop);','',1)
   a='preload().catch(e=>{console.error(e);go.disabled=false;go.textContent="Entrer dans l\'arène"}).then(ldDone);'
   assert a in s
   s=s.replace(a,hook,1)
   b=s.encode();self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  return super().do_GET()
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pp:
 browser=pp.chromium.launch(executable_path=str(tmp/'chrome-headless-shell-linux64/chrome-headless-shell'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--disable-dev-shm-usage'])
 page=browser.new_page(viewport={'width':960,'height':540})
 page.route('**/three.min.js',lambda route:route.fulfill(path=str(tmp/'three.min.js'),content_type='text/javascript'))
 page.route('https://fonts.googleapis.com/**',lambda route:route.abort())
 page.route('https://fonts.gstatic.com/**',lambda route:route.abort())
 errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 page.on('console',lambda msg: print('console',msg.text[:200],flush=True) if msg.type=='error' and 'ERR_' not in msg.text else None)
 page.add_init_script(f"localStorage.setItem('bf_qset',JSON.stringify({{mat:{q}}}));localStorage.setItem('bf_arena','0');localStorage.setItem('bf_mode','classic');let seed=4242;Math.random=()=>{{seed=(Math.imul(seed,1664525)+1013904223)|0;return (seed>>>0)/4294967296}};")
 page.goto(f'http://127.0.0.1:{server.server_port}/',wait_until='domcontentloaded',timeout=120000)
 page.wait_for_function('window.__lodbench',timeout=180000)
 result=page.evaluate('window.__lodbench()')
 for row in result:
  png=row.pop('png');(out/f'{row["id"]}-{row["d"]}.png').write_bytes(base64.b64decode(png.split(',')[1]));print(row,flush=True)
 print('ERRORS',errors,flush=True);assert not errors
 browser.close()
server.shutdown()
