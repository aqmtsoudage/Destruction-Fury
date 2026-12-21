"""Stade : captures, départ groupé, croisement, choc près du muret, partie d'essai et temps par image (version Web).
Banc jumeau de tools/regression/stade.gd (mêmes vues, mêmes positions, 960 x 540, graine fixe).
Prérequis (outil de test, pas une dépendance du jeu) : Chromium headless de Playwright, et three.js r128 dans
FURY_CHECK_DIR (défaut /tmp/furycheck/three.min.js, par exemple `npm pack three@0.128.0`).
Usage : python3 tools/regression/stade_web.py <qualité 0-3> <nuit 0|1> <préfixe> <vues> [n_images]
Vues (séparées par des virgules) : ensemble, aerien, repere, tunnel, bouche, virage, technique, depart, poursuite, cockpit
(relance la page en vue intérieure), peloton (bilan PELOTON), croisement (bilan CROISEMENT), muret (captures 0,4 s
et 1,5 s après le choc, bilan MURET), partie (20 s de course : bilan PARTIE).
Les essais sont comptés en temps de simulation (__derby.simT) : le rendu logiciel n'avance pas en temps réel.
Sorties : <préfixe>_<vue>.png, et sur la sortie standard CHARGEMENT_S, TEMPS_IMAGE_MS (SwiftShader : valeurs
relatives seulement), les bilans et ERREURS (erreurs de la page).
"""
import os, sys, http.server, threading, time, pathlib, glob
from playwright.sync_api import sync_playwright

root = pathlib.Path(os.environ.get('FURY_DOCS', pathlib.Path.cwd() / 'docs'))   # FURY_DOCS : copie de docs/ pour le « avant »
tmp = pathlib.Path(os.environ.get('FURY_CHECK_DIR', '/tmp/furycheck'))
q = int(sys.argv[1]); night = sys.argv[2] == '1'; prefix = sys.argv[3]; views = sys.argv[4].split(',')
n_time = int(sys.argv[5]) if len(sys.argv) > 5 else 0
CAMS = {'ensemble': [-40, 58, -78, 4, 0, 4], 'aerien': [0, 175, -.1, 0, 0, 0], 'repere': [-6, 1.15, 8, 0, 6, 70],
        'tunnel': [14, 2.4, 40, 0, 2.5, 62], 'virage': [42, 2.2, -10, 80, 3, 30], 'technique': [-30, 9, 48, -6, 1, 80], 'bouche': [0, 3.6, 42, 0, 3.4, 70],
        'depart': [0, 7, -47, 0, 0, 0], 'peloton': [0, 62, -70, 0, 0, 0]}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(root), **k)
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_port}/?{"mob=1" if q == 0 else ""}'
seed = "let s=4242;Math.random=()=>{s=(Math.imul(s,1664525)+1013904223)|0;return(s>>>0)/4294967296};"
init = (seed + f"localStorage.setItem('bf_qset',JSON.stringify({{mat:{q}}}));localStorage.setItem('bf_arena','0');"
        f"localStorage.setItem('bf_cam','{3 if 'cockpit' in views else 1}');"
        f"localStorage.setItem('bf_mode','classic');localStorage.setItem('bf_night','{'true' if night else 'false'}');"
        "localStorage.setItem('bf_wx','\"clear\"');")
exe = glob.glob('/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell')
with sync_playwright() as pp:
    browser = pp.chromium.launch(executable_path=exe[0] if exe else None, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width': 960, 'height': 540})
    errors = []
    page.on('pageerror', lambda e: errors.append((getattr(e, 'stack', '') or str(e))[:500]))
    page.on('console', lambda m: errors.append(m.text[:300]) if m.type == 'error' else None)
    page.route('**/three.min.js', lambda r: r.fulfill(path=str(tmp / 'three.min.js'), content_type='text/javascript'))
    page.route('https://fonts.googleapis.com/**', lambda r: r.abort()); page.route('https://fonts.gstatic.com/**', lambda r: r.abort())
    page.add_init_script(init)
    t_load = time.time()
    page.goto(url, wait_until='domcontentloaded', timeout=180000)
    page.wait_for_function("window.__derby", timeout=180000)
    page.wait_for_function("document.getElementById('ld').hidden && !document.getElementById('go').disabled", timeout=300000)
    print(f'CHARGEMENT_S {time.time() - t_load:.1f} (page jusqu\'au menu prêt, SwiftShader)', flush=True)
    for sel in ['#scHome [data-go=play]', '#bNext1', '#tabs [data-c=car]', '#cards [data-t=rc]', '#scVeh [data-go=ready]', '#go']:
        page.locator(sel).click(timeout=60000)
    page.wait_for_function("window.__derby && ['count','play'].includes(window.__derby.state) && window.__derby.cars.length>=2", timeout=300000)
    print('VEHICULES', page.evaluate("__derby.cars.map(c=>c.T.name+'('+c.T.cat+')').join(', ')"), flush=True)
    page.evaluate("""()=>{const cv=__derby.renderer.domElement;for(const el of document.body.children)if(el!==cv&&!el.contains(cv))el.style.visibility='hidden'}""")
    if os.environ.get('FURY_EVAL'):
        page.evaluate(os.environ['FURY_EVAL'])   # essai : ajuster une lumière ou un matériau avant les captures

    def shot(name):
        page.wait_for_timeout(400)
        page.screenshot(path=f'{prefix}_{name}.png'); print('CAPTURE', f'{prefix}_{name}.png', flush=True)

    def sim(code, arg=None):
        return page.evaluate(code, arg)

    if 'depart' in views:
        page.evaluate(f"__derby.DBG.cam={CAMS['depart']}"); shot('depart')
    if 'peloton' in views:
        page.evaluate('__derby.DBG.cam=null')
        page.keyboard.down('ArrowUp')
        r = sim("""()=>new Promise(res=>{const D=__derby;let w=0,f=0,t0=null;const g=()=>{if(D.state!=='play'){requestAnimationFrame(g);return}if(t0===null)t0=D.simT;
          for(const c of D.cars){if(D.sdf(c.x,c.z)>-2.2)w++;if(c.up!==undefined&&c.up<.2)f++}if(D.simT-t0>3){res({pres_du_muret:w,retournees:f});return}requestAnimationFrame(g)};requestAnimationFrame(g)})""")
        page.keyboard.up('ArrowUp')
        print('PELOTON', r, flush=True)
        page.evaluate(f"__derby.DBG.cam={CAMS['peloton']}"); shot('peloton')
    page.evaluate('__derby.DBG.cam=null')
    page.keyboard.down('ArrowUp')
    sim("()=>new Promise(res=>{const D=__derby;const g=()=>{if(D.state==='play'&&D.simT>1.5){res(1);return}requestAnimationFrame(g)};requestAnimationFrame(g)})")
    page.keyboard.up('ArrowUp')
    for v in views:
        if v in ('depart', 'peloton', 'croisement', 'muret', 'partie'):
            continue
        page.evaluate('__derby.DBG.cam=null' if v in ('poursuite', 'cockpit') else f'__derby.DBG.cam={CAMS[v]}')
        shot(v)
    page.evaluate('__derby.DBG.cam=null')
    if 'croisement' in views:
        page.keyboard.down('ArrowUp')
        r = sim("""()=>new Promise(res=>{const D=__derby,p=D.player,o=D.cars.find(c=>c!==p);
          const put=(c,x,z,h,v)=>{c.x=x;c.z=z;c.h=h;c.vx=Math.sin(h)*v;c.vz=Math.cos(h)*v;c.w=0;c.y=D.hgt(x,z)+.15;c.vy=0};put(p,-34,-48.5,Math.PI/2,17);put(o,-4,-18,Math.PI,10);
          const t0=D.simT;let dm=1e9,shot=false;const g=()=>{dm=Math.min(dm,Math.hypot(p.x-o.x,p.z-o.z));if((D.simT-t0>1.58||D.state!=='play')&&!shot){shot=true;res({distance_min:+dm.toFixed(1),joueur:[+p.x.toFixed(1),+p.z.toFixed(1)],adversaire:[+o.x.toFixed(1),+o.z.toFixed(1)]});return}requestAnimationFrame(g)};requestAnimationFrame(g)})""")
        page.screenshot(path=f'{prefix}_croisement.png'); print('CAPTURE', f'{prefix}_croisement.png', flush=True)
        page.keyboard.up('ArrowUp')
        print('CROISEMENT', r, flush=True)
    if 'muret' in views:
        page.keyboard.down('ArrowUp')
        r = sim("""()=>new Promise(res=>{const D=__derby,p=D.player,o=D.cars.filter(c=>c!==p)[1];
          const put=(c,x,z,h,v)=>{c.x=x;c.z=z;c.h=h;c.vx=Math.sin(h)*v;c.vz=Math.cos(h)*v;c.w=0;c.y=D.hgt(x,z)+.15;c.vy=0};put(p,8,26,0,14);put(o,13,25,-.15,14);
          const t0=D.simT;let hit=null,hy=0;const g=()=>{hy=Math.max(hy,p.y-D.hgt(p.x,p.z));if(hit===null&&D.sdf(p.x,p.z)>-3)hit=D.simT;if((hit!==null&&D.simT-hit>.4)||D.simT-t0>5||D.state!=='play'){res({contact:hit!==null,haut_max:+hy.toFixed(2),pv:+p.hp.toFixed(1)});return}requestAnimationFrame(g)};requestAnimationFrame(g)})""")
        page.keyboard.up('ArrowUp')
        page.screenshot(path=f'{prefix}_muret_04.png'); print('CAPTURE', f'{prefix}_muret_04.png', flush=True)
        sim("()=>new Promise(res=>{const D=__derby,t0=D.simT;const g=()=>{if(D.simT-t0>1.1||D.state!=='play'){res(1);return}requestAnimationFrame(g)};requestAnimationFrame(g)})")
        page.screenshot(path=f'{prefix}_muret_15.png'); print('CAPTURE', f'{prefix}_muret_15.png', flush=True)
        print('MURET', r, flush=True)
    if n_time:
        page.evaluate('__derby.DBG.cam=null')
        ms, mx, p90 = page.evaluate("""n=>new Promise(r=>{let k=0,t0=0,tp=0;const D=[];const f=t=>{if(k===0)t0=t;else D.push(t-tp);tp=t;if(++k>n){D.sort((a,b)=>a-b);r([(t-t0)/n,D[D.length-1],D[D.length*.9|0]]);return}requestAnimationFrame(f)};requestAnimationFrame(f)})""", n_time)
        print(f'TEMPS_IMAGE_MS {ms:.1f} ({n_time} images, SwiftShader, q={q}, nuit={night}, voitures={page.evaluate("__derby.cars.length")}) max {mx:.1f} p90 {p90:.1f}', flush=True)
        print('DESSIN', page.evaluate("({appels:__derby.renderer.info.render.calls,triangles:__derby.renderer.info.render.triangles,geometries:__derby.renderer.info.memory.geometries,textures:__derby.renderer.info.memory.textures})"), flush=True)
    if 'partie' in views:
        page.keyboard.down('ArrowUp')
        r = sim("""()=>new Promise(res=>{const D=__derby,n=D.cars.length,last=D.cars.map(c=>[c.x,c.z]),st=D.cars.map(()=>0);let hy=0,t0=D.simT,k=0;
          const f=()=>{const t=D.simT-t0;for(let i=0;i<n;i++){const c=D.cars[i];hy=Math.max(hy,c.y-D.hgt(c.x,c.z))}
          if(t>(k+1)*4){k++;D.cars.forEach((c,i)=>{if(Math.hypot(c.x-last[i][0],c.z-last[i][1])<1&&c.alive)st[i]++;last[i]=[c.x,c.z]})}
          if(t>20){res({n,alive:D.cars.filter(c=>c.alive).length,st,hy:+hy.toFixed(2),sim:+D.simT.toFixed(1)});return}requestAnimationFrame(f)};requestAnimationFrame(f)})""")
        page.keyboard.up('ArrowUp')
        print('PARTIE', r, flush=True)
    print('ERREURS', errors[:3], flush=True)
    browser.close()
