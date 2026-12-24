"""City, « Le dernier rayon » : captures, temps par image et trace des voitures de la version Web.
Banc jumeau de tools/regression/city.gd (mêmes vues, 960 x 540, graine fixe ; lumière unique de l'arène : <nuit> est sans effet).
Prérequis (outil de test, pas une dépendance du jeu) : Chromium headless de Playwright, et three.js r128 dans
FURY_CHECK_DIR (défaut /tmp/furycheck/three.min.js, par exemple `npm pack three@0.128.0`).
Usage : python3 tools/regression/city_web.py <qualité 0-3> <nuit 0|1> <préfixe> <vues> [n_images] [sim_s]
Vues (séparées par des virgules) : poursuite, cockpit, place, aerien, rue, rue2, nord, courte, cine, est, ouest, toits.
FURY_DOCS : copie de docs/ à tester (le « avant » : un `git worktree` de main). CITY_OPP : nombre d'adversaires.
CITY_VP : taille de la fenêtre (défaut 960x540) ; 320x180 pour la trace, que le rendu logiciel ne ralentisse pas le jeu.
Sorties : <préfixe>_<vue>.png ; avec sim_s, <préfixe>_sim.csv (t, puis x, z, vitesse de chaque voiture, deux fois par
seconde, joueur à l'arrêt) ; sur la sortie standard CHARGEMENT_MS, TEMPS_IMAGE_MS (moyenne, médiane, pire) — rendu
logiciel SwiftShader : valeurs relatives seulement.
"""
import os, sys, http.server, threading, time, pathlib, glob
from playwright.sync_api import sync_playwright

root = pathlib.Path(os.environ.get('FURY_DOCS', pathlib.Path.cwd() / 'docs'))   # FURY_DOCS : copie de docs/ pour le « avant »
tmp = pathlib.Path(os.environ.get('FURY_CHECK_DIR', '/tmp/furycheck'))
q = int(sys.argv[1]); night = sys.argv[2] == '1'; prefix = sys.argv[3]; views = sys.argv[4].split(',')
n_time = int(sys.argv[5]) if len(sys.argv) > 5 else 0
sim_s = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
CAMS = {'place': [-22, 9, 15, 14, 4, -2], 'aerien': [0, 120, 55, 0, 0, 4], 'rue': [-52, 1.5, 1.5, 0, 4, 0], 'rue2': [-30, 1.5, 39, 40, 3.5, 39.5],
        'nord': [-50, 1.6, -40, 40, 3.5, -39], 'courte': [11, 1.6, -41, 8, 3, 0], 'cine': [-8, 2.2, 3, 23, 7, 0], 'est': [63, 1.6, -36, 63, 3, 30],
        'ouest': [-63, 1.6, 36, -62, 4, -30], 'toits': [-75, 30, 50, 10, 5, 0]}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(root), **k)
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_port}/?{"mob=1" if q == 0 else ""}'
seed = "let s=4242;Math.random=()=>{s=(Math.imul(s,1664525)+1013904223)|0;return(s>>>0)/4294967296};"
init = (seed + f"localStorage.setItem('bf_qset',JSON.stringify({{mat:{q}}}));localStorage.setItem('bf_arena','7');localStorage.setItem('bf_opp','{os.environ.get('CITY_OPP', '7')}');"
        f"localStorage.setItem('bf_mode','classic');localStorage.setItem('bf_night','{'true' if night else 'false'}');"
        "localStorage.setItem('bf_wx','\"clear\"');localStorage.setItem('bf_type','\"jp\"');")
exe = glob.glob('/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell')
with sync_playwright() as pp:
    browser = pp.chromium.launch(executable_path=exe[0] if exe else None, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--disable-dev-shm-usage'])
    vw, vh = [int(v) for v in os.environ.get('CITY_VP', '960x540').split('x')]
    page = browser.new_page(viewport={'width': vw, 'height': vh})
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
    for sel in ['#scHome [data-go=play]', '#bNext1', '#scVeh [data-go=ready]', '#go']:
        page.locator(sel).click(timeout=60000)
    page.wait_for_function("window.__derby && ['count','play'].includes(window.__derby.state) && window.__derby.cars.length>=2", timeout=300000)
    print('CHARGEMENT_MS %d' % ((time.time() - t_load) * 1000), flush=True)
    print('COURSE', page.evaluate('({state:__derby.state,cars:__derby.cars.length})'), flush=True)
    page.evaluate("""()=>{const cv=__derby.renderer.domElement;for(const el of document.body.children)if(el!==cv&&!el.contains(cv))el.style.visibility='hidden'}""")

    if os.environ.get('FURY_EVAL'):
        page.evaluate(os.environ['FURY_EVAL'])   # essai : ajuster une lumière ou un matériau avant les captures

    def shot(name):
        page.wait_for_timeout(400)
        page.screenshot(path=f'{prefix}_{name}.png'); print('CAPTURE', f'{prefix}_{name}.png', flush=True)

    for v in views:
        if v == 'seq':
            continue
        if v in ('poursuite', 'cockpit'):
            page.evaluate('__derby.DBG.cam=null')
            if v == 'cockpit':
                page.keyboard.press('c')
        else:
            page.evaluate(f'__derby.DBG.cam={CAMS[v]}')
        shot(v)
    if n_time:
        page.evaluate('__derby.DBG.cam=null')
        st = page.evaluate("""n=>new Promise(r=>{let k=0,p=0;const d=[];const f=t=>{if(k++)d.push(t-p);p=t;if(k>n){d.sort((a,b)=>a-b);r([d.reduce((a,b)=>a+b,0)/d.length,d[d.length>>1],d[d.length-1]]);return}requestAnimationFrame(f)};requestAnimationFrame(f)})""", n_time)
        print(f'TEMPS_IMAGE_MS moyenne {st[0]:.1f} médiane {st[1]:.1f} pire {st[2]:.1f} ({n_time} images, SwiftShader, q={q}, nuit={night}, voitures={page.evaluate("__derby.cars.length")})', flush=True)
    if sim_s:
        page.evaluate('__derby.DBG.cam=null')
        page.wait_for_function("__derby.state==='play'", timeout=300000)
        with open(prefix + '_sim.csv', 'w') as f:
            t0 = time.time()
            while time.time() - t0 < sim_s:
                row = page.evaluate("__derby.cars.map(c=>[c.x.toFixed(1),c.z.toFixed(1),Math.hypot(c.vx,c.vz).toFixed(1),c.alive?1:0].join(','))")
                f.write('%.1f,' % (time.time() - t0) + ','.join(row) + '\n')
                page.wait_for_timeout(500)
        print('SIM ok', flush=True)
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
