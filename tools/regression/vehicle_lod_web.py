"""Banc visuel web à qualité fixe, sur les véhicules réels (Three.js r128).
Depuis la racine : FURY_CHECK_DIR=/tmp/furycheck python3 tools/regression/vehicle_lod_web.py /tmp/lod 3
FURY_CHECK_DIR contient three.min.js (r128) et chrome-headless-shell-linux64/chrome-headless-shell.
Option WEB_LOD_HTML : copie de docs/index.html à tester. Pas de modification de la page sur disque.
Le serveur retire seulement la boucle de jeu et le préchauffage, puis dessine une scène de contrôle.
"""
import os, http.server, threading, base64, json, sys, pathlib
from playwright.sync_api import sync_playwright
root=pathlib.Path.cwd()/'docs'
tmp=pathlib.Path(os.environ.get('FURY_CHECK_DIR','/tmp/furycheck'))
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
q=int(sys.argv[2])
hook="""Promise.all([VEHP,CKP]).then(()=>{window.__lodbench=async()=>{
 const sc=new THREE.Scene();sc.background=new THREE.Color(0x536171);
 const light=new THREE.DirectionalLight(0xffffff,1.5);light.position.set(-5,8,6);sc.add(light,new THREE.HemisphereLight(0xffffff,0x444444,0.8));
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(220,220),new THREE.MeshStandardMaterial({color:0x45484b}));floor.rotation.x=-Math.PI/2;sc.add(floor);
 const ca=new THREE.PerspectiveCamera(60,960/540,0.1,300);renderer.setPixelRatio(1);renderer.setSize(960,540,false);
 const rows=[];for(const id of ['ht','x4','tw']){let seed=4242;Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)|0;return (seed>>>0)/4294967296};const c=new Car(id,{name:'',isP:false,liv:mkLiv(false,0x3366a6),kit:[],fury:false,num:7,cargo:0xd2cab6});sc.add(c.root);await new Promise(r=>setTimeout(r,400));
 for(const d of [9,28,65,28,9]){ca.position.set(.72,.25,.65).normalize().multiplyScalar(d).add(new THREE.Vector3(0,1.25,0));ca.lookAt(0,1.25,0);
 if(typeof wheelLod==='function')wheelLod(c,ca);
 renderer.render(sc,ca);const info={id,d,calls:renderer.info.render.calls,tris:renderer.info.render.triangles,tire:c.wheels[0].tm.geometry.index.count/3,png:renderer.domElement.toDataURL('image/png')};rows.push(info);}
 if(typeof wheelLod==='function'){ca.position.set(0,0,65);wheelLod(c,ca);const w=c.wheels[0],near=wheelGeo[id].t,coarse=wheelGeo[id].far;
 if(w.tm.geometry!==coarse)throw Error(id+' LOD lointain absent');c.tire(w.k,2);if(w.tm.geometry!==near||w.tm.parent===w.spn)throw Error(id+' pneu arraché incorrect');
 const w2=c.wheels.find(w=>w.k!==c.wheels[0].k&&!w.lost);c.loseWheel(w2.k,1,0,0);if(w2.tm.geometry!==near||!w2.lost)throw Error(id+' roue arrachée incorrecte');}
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
 for i in range(0,len(result),5):
  rows=result[i:i+5];assert rows[0]['tire']==rows[4]['tire'] and rows[0]['tris']==rows[4]['tris'] and rows[0]['calls']==rows[4]['calls']
  if rows[2]['tire']!=rows[0]['tire']:assert rows[2]['tire']==416 and rows[2]['tris']<rows[0]['tris']
 for row in result:
  png=row.pop('png');(out/f'{row["id"]}-{row["d"]}.png').write_bytes(base64.b64decode(png.split(',')[1]));print(row,flush=True)
 print('ERRORS',errors,flush=True);assert not errors
 browser.close()
server.shutdown()
