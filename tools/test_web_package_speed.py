"""Contrôle optionnel avec Chromium headless et Playwright (outil de test, pas une dépendance du jeu).
Depuis la racine du dépôt, placer dans FURY_CHECK_DIR (défaut /tmp/furycheck) :
- chrome-headless-shell-linux64/chrome-headless-shell (Chromium compatible),
- three.min.js (Three.js r128),
- baseline/index.html, baseline/cars.json et baseline/cars_xq.json (git show 08b9784:docs/... avant la migration).
Usage : python3 tools/test_web_package_speed.py ; mesures locales et 10 Mbit/s, 40 ms.
"""
import http.server, threading, time, sys, json, statistics
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path.cwd()/'docs'; tmp=Path(os.environ.get('FURY_CHECK_DIR','/tmp/furycheck')); baseline=tmp/'baseline'; ids=json.loads((root/'veh/std/index.json').read_text())['ids']
class H(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(root),**kwargs)
 def log_message(self,*a):pass
 def do_GET(self):
  path=self.path.split('?')[0]
  if path in ('/old','/new'):
   old=path=='/old';data=((baseline/'index.html') if old else (root/'index.html')).read_text();code=data[data.index('function vScale('):data.index('\nconst ENGB=')];loader='' if old else data[data.index('const VEHP=(()=>'):data.index('\n/* names shown in game:')];types='const TYPES=Object.fromEntries('+json.dumps(ids)+'.map(id=>[id,{}]));const VSC=1.38;'; script="const XQ=false,MOB=false,LDT={add:()=>()=>{}};const t=performance.now();"+code+types+loader+";VEHP.then(v=>window.result={ms:performance.now()-t,count:Object.keys(v||{}).length});";b=('<!doctype html><meta charset=utf-8><script>'+script+'</script>').encode();self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  if path in ('/veh/cars.json','/veh/cars_xq.json'):
   b=(baseline/Path(path).name).read_bytes();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  super().do_GET()
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=s.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{s.server_port}'
with sync_playwright() as pp:
 browser=pp.chromium.launch(executable_path=str(tmp/'chrome-headless-shell-linux64/chrome-headless-shell'),args=['--no-sandbox','--disable-dev-shm-usage'])
 for net in ('local','10Mbit'):
  results={'old':[],'new':[]}
  for trial in range(3 if net=='local' else 2):
   for mode in (('old','new') if trial%2==0 else ('new','old')):
    ctx=browser.new_context();page=ctx.new_page();session=ctx.new_cdp_session(page);session.send('Network.enable');session.send('Network.setCacheDisabled',{'cacheDisabled':True})
    if net=='10Mbit':session.send('Network.emulateNetworkConditions',{'offline':False,'latency':40,'downloadThroughput':1250000,'uploadThroughput':1000000,'connectionType':'cellular4g'})
    page.goto(url+'/'+mode);page.wait_for_function('n=>window.result && window.result.count===n',arg=30 if mode=='old' else len(ids),timeout=120000);x=page.evaluate('window.result');results[mode].append(round(x['ms']));ctx.close();print(net,mode,x,flush=True)
  print('Medians',net,{k:statistics.median(v) for k,v in results.items()},flush=True)
 browser.close()
s.shutdown()
