"""Parking : captures, partie d'essai et temps par image de la version Web.
Banc jumeau de tools/regression/parking.gd (mêmes vues, 960 x 540, graine fixe).
Prérequis (outil de test, pas une dépendance du jeu) : Chromium headless de Playwright, et three.js r128 dans
FURY_CHECK_DIR (défaut /tmp/furycheck/three.min.js, par exemple `npm pack three@0.128.0`).
Usage : python3 tools/regression/parking_web.py <qualité 0-3> <nuit 0|1> <préfixe> <vues> [n_images]
Vues (séparées par des virgules) : poursuite, cockpit (relance la page en vue intérieure), ensemble, portail, ilot,
rangee, choc (joueur lancé contre un îlot : bilan CHOC), partie (20 s de course : bilan PARTIE, voitures bloquées, hauteur maximale), seq (24 images en course).
Vues côté est (zone industrielle) : est, est_nord, est_sud, est_large, est_pres, jeu_est (caméra de poursuite,
joueur tourné vers l'est). Vues nord et sud : nord, sud, nord_large, sud_large.
Chaque capture est suivie de STATS <vue> : dessins et triangles de l'image.
FURY_SCALE=2 : captures en 1920 x 1080.
Sorties : <préfixe>_<vue>.png, <préfixe>_seq_NN.png, et sur la sortie standard TEMPS_IMAGE_MS (rendu logiciel
SwiftShader : valeurs relatives seulement).
"""
import os, sys, http.server, threading, time, pathlib, glob
from playwright.sync_api import sync_playwright

root = pathlib.Path(os.environ.get('FURY_DOCS', pathlib.Path.cwd() / 'docs'))   # FURY_DOCS : copie de docs/ pour le « avant »
tmp = pathlib.Path(os.environ.get('FURY_CHECK_DIR', '/tmp/furycheck'))
q = int(sys.argv[1]); night = sys.argv[2] == '1'; prefix = sys.argv[3]; views = sys.argv[4].split(',')
n_time = int(sys.argv[5]) if len(sys.argv) > 5 else 0
CAMS = {'ensemble': [-96, 26, 70, 20, 0, -6], 'portail': [30, 3, 6, 100, 4, -2], 'ilot': [-6, 2.2, 6, -30, 1, 22], 'rangee': [20, 2.6, 26, -10, 1.2, 42], 'abri': [13, 2.6, 7, 24, 1, 16.5], 'epave': [34, 2.2, 8, 28.5, .6, 15.7],
        # zone industrielle, côté est (depuis la piste, puis en hauteur et de près)
        'est': [34, 4.2, 4, 120, 8, -2], 'est_nord': [46, 3.6, 16, 132, 9, -46], 'est_sud': [46, 3.6, -18, 132, 8, 46],
        'est_large': [-24, 30, 12, 136, 0, 0], 'est_pres': [88, 7, -20, 128, 7, 8],
        # côtés nord et sud (depuis la piste, puis en hauteur)
        'nord': [6, 4.2, 6, -8, 7, -100], 'sud': [-6, 4.2, -6, 8, 7, 100],
        'nord_large': [0, 34, 40, 0, 0, -100], 'sud_large': [0, 34, -40, 0, 0, 100],
        # côté ouest (depuis la piste, puis en hauteur)
        'ouest': [-34, 4.2, -4, -120, 8, 2], 'ouest_large': [24, 30, -12, -136, 0, 0]}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(root), **k)
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_port}/?{"mob=1" if q == 0 else ""}'
seed = "let s=4242;Math.random=()=>{s=(Math.imul(s,1664525)+1013904223)|0;return(s>>>0)/4294967296};"
init = (seed + f"localStorage.setItem('bf_qset',JSON.stringify({{mat:{q}}}));localStorage.setItem('bf_arena','6');"
        f"localStorage.setItem('bf_cam','{3 if 'cockpit' in views else 1}');"
        f"localStorage.setItem('bf_mode','classic');localStorage.setItem('bf_night','{'true' if night else 'false'}');"
        "localStorage.setItem('bf_wx','\"cloudy\"');")
exe = glob.glob('/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell')
with sync_playwright() as pp:
    browser = pp.chromium.launch(executable_path=exe[0] if exe else None, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width': 960, 'height': 540}, device_scale_factor=float(os.environ.get('FURY_SCALE', '1')))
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
    print('COURSE', page.evaluate('({state:__derby.state,cars:__derby.cars.length})'), flush=True)
    page.evaluate("""()=>{const cv=__derby.renderer.domElement;for(const el of document.body.children)if(el!==cv&&!el.contains(cv))el.style.visibility='hidden'}""")

    if os.environ.get('FURY_EVAL'):
        page.evaluate(os.environ['FURY_EVAL'])   # essai : ajuster une lumière ou un matériau avant les captures

    def shot(name):
        page.wait_for_timeout(400)
        page.screenshot(path=f'{prefix}_{name}.png', timeout=180000); print('CAPTURE', f'{prefix}_{name}.png', flush=True)
        st = page.evaluate("""()=>new Promise(r=>{const I=__derby.renderer.info;requestAnimationFrame(()=>{I.autoReset=false;I.reset();requestAnimationFrame(()=>{const o={dessins:I.render.calls,triangles:I.render.triangles};I.autoReset=true;r(o)})})})""")
        print('STATS', name, st, flush=True)

    for v in views:
        if v in ('seq', 'partie', 'traverse', 'arbre') or v.startswith('choc'):
            continue
        if v == 'jeu_est':   # caméra de jeu : le joueur placé sur l'allée centrale, tourné vers l'est
            page.evaluate('()=>{__derby.DBG.cam=null;const c=__derby.player;c.x=26;c.z=-6;c.h=Math.PI/2;c.vx=0;c.vz=0;c.w=0}')
            page.wait_for_timeout(2500)
        elif v in ('poursuite', 'cockpit'):
            page.evaluate('__derby.DBG.cam=null')
        else:
            page.evaluate(f'__derby.DBG.cam={CAMS[v]}')
        shot(v)
    if n_time:
        page.evaluate('__derby.DBG.cam=null')
        ms, mx, p90 = page.evaluate("""n=>new Promise(r=>{let k=0,t0=0,tp=0;const D=[];const f=t=>{if(k===0)t0=t;else D.push(t-tp);tp=t;if(++k>n){D.sort((a,b)=>a-b);r([(t-t0)/n,D[D.length-1],D[D.length*.9|0]]);return}requestAnimationFrame(f)};requestAnimationFrame(f)})""", n_time)
        print(f'TEMPS_IMAGE_MS {ms:.1f} ({n_time} images, SwiftShader, q={q}, nuit={night}, voitures={page.evaluate("__derby.cars.length")}) max {mx:.1f} p90 {p90:.1f}', flush=True)
    if 'choc' in views:
        page.evaluate('__derby.DBG.cam=null')
        r = page.evaluate("""()=>new Promise(res=>{const c=__derby.player;c.x=4;c.z=18.5;c.h=Math.PI/2;c.vx=12;c.vz=0;c.w=0;let xm=-1e9,t0=performance.now();
          const f=()=>{xm=Math.max(xm,c.x);if(performance.now()-t0>2500){res({xmax:+xm.toFixed(2),x:+c.x.toFixed(2),z:+c.z.toFixed(2),alive:c.alive});return}requestAnimationFrame(f)};requestAnimationFrame(f)})""")
        print('CHOC', r, flush=True)
        shot('choc')
    for v in ('choc_abri', 'choc_epave'):
        if v not in views:
            continue
        page.evaluate('__derby.DBG.cam=null')
        x = 22.3 if v == 'choc_abri' else 28.55
        r = page.evaluate("""x=>new Promise(res=>{const D=__derby,c=D.player;c.x=x;c.z=4;c.h=0;c.vx=0;c.vz=14;c.w=0;let zm=-1e9;const t0=performance.now();
          const f=()=>{zm=Math.max(zm,c.z);if(performance.now()-t0>1600){const fr=D.PROPS.filter(p=>!p.fix&&['srail','spost','sroof'].includes(p.k)).length;res({z_max:+zm.toFixed(2),liberes:fr,hp:+c.hp.toFixed(1)});return}requestAnimationFrame(f)};requestAnimationFrame(f)})""", x)
        print('CHOC', v, r, flush=True)
        shot(v)
    for v in ('traverse', 'arbre'):
        if v not in views:
            continue
        page.evaluate('__derby.DBG.cam=null')
        r = page.evaluate("""v=>new Promise(res=>{const D=__derby,c=D.player,hp0=c.hp;if(v==='traverse'){c.x=5;c.z=18.4;c.h=Math.PI/2;c.vx=14;c.vz=0}else{c.x=15.3;c.z=32;c.h=Math.PI;c.vx=0;c.vz=-14}c.w=0;let xm=-1e9,zm=1e9;const t0=D.simT;
          const f=()=>{xm=Math.max(xm,c.x);zm=Math.min(zm,c.z);if(D.simT-t0>1.4){const I=D.PZ.isl,b=I.bend[6];res({x_max:+xm.toFixed(2),z_min:+zm.toFixed(2),pv:[+hp0.toFixed(1),+c.hp.toFixed(1)],touffes:I.tuf.filter(t=>t.f).length,haies:I.hed.filter(h=>h.h<.25).length,pli:+Math.hypot(b.t[0],b.t[1]).toFixed(2),pli_garde:+Math.hypot(b.pm[0],b.pm[1]).toFixed(2)});return}requestAnimationFrame(f)};requestAnimationFrame(f)})""", v)
        print(v.upper(), r, flush=True)
        shot(v)
    if 'partie' in views:
        page.evaluate('__derby.DBG.cam=null')
        page.keyboard.down('ArrowUp')
        r = page.evaluate("""()=>new Promise(res=>{const D=__derby,n=D.cars.length,last=D.cars.map(c=>[c.x,c.z]),st=D.cars.map(()=>0);let hy=0,t0=performance.now(),k=0;
          const f=()=>{const t=(performance.now()-t0)/1000;for(let i=0;i<n;i++){const c=D.cars[i];hy=Math.max(hy,c.y-D.hgt(c.x,c.z))}
          if(t>(k+1)*4){k++;D.cars.forEach((c,i)=>{if(Math.hypot(c.x-last[i][0],c.z-last[i][1])<1&&c.alive)st[i]++;last[i]=[c.x,c.z]})}
          if(t>20){res({n,alive:D.cars.filter(c=>c.alive).length,st,hy:+hy.toFixed(2),sim:+D.simT.toFixed(1)});return}requestAnimationFrame(f)};requestAnimationFrame(f)})""")
        page.keyboard.up('ArrowUp')
        print('PARTIE', r, flush=True)
    if 'seq' in views:
        page.evaluate('__derby.DBG.cam=null')
        page.keyboard.down('ArrowUp')
        page.wait_for_function("__derby.state==='play'", timeout=300000)
        for k in range(24):
            page.wait_for_timeout(250)
            page.screenshot(path=f'{prefix}_seq_{k:02d}.png')
        page.keyboard.up('ArrowUp'); print('SEQ ok', flush=True)
    print('ERREURS', errors[:3], flush=True)
    browser.close()
