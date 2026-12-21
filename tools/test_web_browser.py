"""Contrôle optionnel avec Chromium headless et Playwright (outil de test, pas une dépendance du jeu).
Depuis la racine du dépôt, placer dans FURY_CHECK_DIR (défaut /tmp/furycheck) :
- chrome-headless-shell-linux64/chrome-headless-shell (Chromium compatible),
- three.min.js (Three.js r128),
- baseline/index.html, baseline/cars.json et baseline/cars_xq.json (git show 08b9784:docs/... avant la migration).
Usage : python3 tools/test_web_browser.py new 0 full (Low mobile simulé) ;
python3 tools/test_web_browser.py new 3 (xHigh bureau, chargement seul) ;
python3 tools/test_web_browser.py old 0 full (baseline).
Option FURY_LOOP_ONE_FRAME=1 (new) : conserve le chargement, le préchauffage et la simulation,
omet seulement les rendus intermédiaires de la boucle, dessine réellement la première image active.
Contrôle fonctionnel, pas un test FPS ni une mesure comparative du temps de démarrage.
"""
import http.server, threading, time, sys, json
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path.cwd()/'docs'; tmp=Path(os.environ.get('FURY_CHECK_DIR','/tmp/furycheck')); baseline=tmp/'baseline'; mode=sys.argv[1]; q=int(sys.argv[2]); old=mode=='old'; full=len(sys.argv)>3 and sys.argv[3]=='full'
expected=30 if old else len(json.loads((root/'veh/std/index.json').read_text())['ids'])
one_frame=os.environ.get('FURY_LOOP_ONE_FRAME')=='1'
assert not (old and one_frame), 'Option réservée à la page avec LOD des pneus'
class H(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(root),**kwargs)
 def log_message(self,*a):pass
 def do_GET(self):
  path=self.path.split('?')[0]
  if path in ('/','/index.html'):
   data=((baseline/'index.html') if old else (root/'index.html')).read_text(); anchor='async function preload(){await VEHP;'; assert anchor in data
   # Observability only: after the original loader promise, before existing preheat.
   data=data.replace(anchor,"async function preload(){await VEHP;window.__packstatus={ids:Object.keys(VEH||{}).sort(),bytes:[...new Set(Object.values(VEH||{}).map(v=>v.buf))].reduce((a,v)=>a+v.byteLength,0),xq:XQ,mob:MOB,loaded:performance.now()};")
   if one_frame:
    anchor='for(const c of cars)wheelLod(c,camera);renderer.render(scene,camera);'
    assert anchor in data
    data=data.replace(anchor, "for(const c of cars)wheelLod(c,camera);if(state==='play'&&!window.__oneFrame){renderer.render(scene,camera);window.__oneFrame=true;}",1)
   b=data.encode();self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  if old and path in ('/veh/cars.json','/veh/cars_xq.json'):
   b=(baseline/Path(path).name).read_bytes();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  super().do_GET()
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=s.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{s.server_port}/?{"mob=1" if q==0 else ""}'
with sync_playwright() as pp:
 browser=pp.chromium.launch(executable_path=str(tmp/'chrome-headless-shell-linux64/chrome-headless-shell'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox','--disable-dev-shm-usage'])
 page=browser.new_page(viewport={'width':720,'height':405});errors=[];warnings=[];responses=[]
 page.route('**/three.min.js',lambda route:route.fulfill(path=str(tmp/'three.min.js'),content_type='text/javascript'))
 page.route('https://fonts.googleapis.com/**',lambda route:route.abort());page.route('https://fonts.gstatic.com/**',lambda route:route.abort())
 page.on('pageerror',lambda e: errors.append(str(e)));page.on('console',lambda m:warnings.append(m.text[:300]) if ('veh, modèle indisponible' in m.text or 'veh xHigh, repli' in m.text or m.type=='error') else None)
 page.on('response',lambda r:responses.append((r.url,r.status)) if '/veh/' in r.url else None)
 page.add_init_script(f"localStorage.setItem('bf_qset',JSON.stringify({{mat:{q},res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3}}));localStorage.setItem('bf_arena','0');localStorage.setItem('bf_mode','classic');")
 t=time.monotonic();page.goto(url,wait_until='domcontentloaded',timeout=150000);page.wait_for_function('n=>window.__packstatus && window.__packstatus.ids.length === n',arg=expected,timeout=180000)
 stat=page.evaluate('window.__packstatus');print(mode,q,'loaded',round(stat['loaded']/1000,2),'wall',round(time.monotonic()-t,2),'ids',len(stat['ids']),'requests',len(responses),'errors',errors,'warnings',warnings,flush=True)
 assert len(stat['ids'])==expected and not errors and all(status==200 for _,status in responses) and not any('veh, modèle indisponible' in x or 'veh xHigh, repli' in x for x in warnings)
 if full:
  page.wait_for_function("document.getElementById('ld').hidden && !document.getElementById('go').disabled",timeout=240000)
  print('menu prêt',round(time.monotonic()-t,2),flush=True)
  page.screenshot(path=str(tmp/f'{mode}-q{q}-menu.png'),timeout=30000)
  page.locator('#scHome [data-go=play]').click(timeout=60000)
  page.locator('#bNext1').click(timeout=60000)
  page.locator('#tabs [data-c=car]').click(timeout=60000)
  page.locator('#cards [data-t=rc]').click(timeout=60000)
  page.locator('#scVeh [data-go=ready]').click(timeout=60000)
  page.locator('#go').click(timeout=60000)
  page.wait_for_function("window.__derby && ['count','play'].includes(window.__derby.state) && window.__derby.cars.length>=2",timeout=180000)
  print('course',page.evaluate('({ state:window.__derby.state, cars:window.__derby.cars.length, player:window.__derby.player?.T?.id})'), 'wall',round(time.monotonic()-t,2),flush=True)
  page.wait_for_function("window.__derby.state==='play'"+(" && window.__oneFrame" if one_frame else ""),timeout=180000)
  if one_frame:
   page.keyboard.down('ArrowUp');page.wait_for_timeout(1200);page.keyboard.up('ArrowUp')
  page.screenshot(path=str(tmp/f'{mode}-q{q}-race.png'),timeout=30000)
  print('jeu actif',page.evaluate('({state:window.__derby.state,cars:window.__derby.cars.length,simT:window.__derby.simT})'),'errors',errors,'warnings',warnings,flush=True)
  assert not errors and page.evaluate('window.__derby.player.T.id')=='rc'
 browser.close()
s.shutdown()
