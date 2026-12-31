"""Casse auto, une nuit après la pluie : captures et temps par image de la version Web.
L'arène a une seule lumière : le réglage nuit n'agit plus que sur une version antérieure (FURY_DOCS).
Banc jumeau de tools/regression/casse_nuit.gd (mêmes vues, 960 x 540, graine fixe).
Prérequis (outil de test, pas une dépendance du jeu) : Chromium headless de Playwright, et three.js r128 dans
FURY_CHECK_DIR (défaut /tmp/furycheck/three.min.js, par exemple `npm pack three@0.128.0`).
Usage : python3 tools/regression/casse_nuit_web.py <qualité 0-3> <nuit 0|1> <préfixe> <vues> [n_images]
Vues (séparées par des virgules) : poursuite, entree, atelier, large, pile, bord, bord2, pied (du rempart), aerienne,
haut, vers_est, vers_ouest, seq (séquence de 24 images en course). pied et aerienne n'existent pas encore dans casse_nuit.gd.
Sorties : <préfixe>_<vue>.png, <préfixe>_seq_NN.png, et sur la sortie standard TEMPS_IMAGE_MS (rendu logiciel
SwiftShader : valeurs relatives seulement).
"""
import os, sys, http.server, threading, time, pathlib, glob
from playwright.sync_api import sync_playwright

root = pathlib.Path(os.environ.get('FURY_DOCS', pathlib.Path.cwd() / 'docs'))   # FURY_DOCS : copie de docs/ pour le « avant »
tmp = pathlib.Path(os.environ.get('FURY_CHECK_DIR', '/tmp/furycheck'))
q = int(sys.argv[1]); night = sys.argv[2] == '1'; prefix = sys.argv[3]; views = sys.argv[4].split(',')
n_time = int(sys.argv[5]) if len(sys.argv) > 5 else 0
CAMS = {'entree': [54, 3.2, -9, 78, 2.6, 1], 'atelier': [60, 3, -3, 80, 2, 3], 'large': [-58, 6, 22, 60, 3.5, -2],
        'pile': [-9, 2.4, -5, -17, 1.1, -11.9], 'bord': [30, 3.4, 36, 10, 2.2, 46.5], 'bord2': [-40, 3.4, -33, -52, 2.4, -44],
        'pied': [2, 2.6, 34, 16, 4.0, 52], 'aerienne': [-62, 74, 84, 4, 0, -2],
        # Silhouettes de la zone industrielle au-dessus des tribunes.
        'haut': [-60, 30, 40, 120, 0, -40], 'vers_est': [-62, 4, 0, 200, 12, 0], 'vers_ouest': [62, 4, 0, -200, 12, 0]}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(root), **k)
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_port}/?{"mob=1" if q == 0 else ""}'
seed = "let s=4242;Math.random=()=>{s=(Math.imul(s,1664525)+1013904223)|0;return(s>>>0)/4294967296};"
init = (seed + f"localStorage.setItem('bf_qset',JSON.stringify({{mat:{q}}}));localStorage.setItem('bf_arena','5');"
        f"localStorage.setItem('bf_mode','classic');localStorage.setItem('bf_night','{'true' if night else 'false'}');"
        "localStorage.setItem('bf_wx','\"cloudy\"');")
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
    page.goto(url, wait_until='domcontentloaded', timeout=180000)
    page.wait_for_function("window.__derby", timeout=180000)
    page.wait_for_function("document.getElementById('ld').hidden && !document.getElementById('go').disabled", timeout=300000)
    for sel in ['#scHome [data-go=play]', '#bNext1', '#tabs [data-c=car]', '#cards [data-t=rc]', '#scVeh [data-go=ready]', '#go']:
        page.locator(sel).click(timeout=60000)
    page.wait_for_function("window.__derby && ['count','play'].includes(window.__derby.state) && window.__derby.cars.length>=2", timeout=300000)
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
        if v == 'poursuite':
            page.evaluate('__derby.DBG.cam=null')
        else:
            page.evaluate(f'__derby.DBG.cam={CAMS[v]}')
        shot(v)
    if n_time:
        page.evaluate('__derby.DBG.cam=null')
        ms = page.evaluate("""n=>new Promise(r=>{let k=0,t0=0;const f=t=>{if(k===0)t0=t;if(++k>n){r((t-t0)/n);return}requestAnimationFrame(f)};requestAnimationFrame(f)})""", n_time)
        print(f'TEMPS_IMAGE_MS {ms:.1f} ({n_time} images, SwiftShader, q={q}, nuit={night}, voitures={page.evaluate("__derby.cars.length")})', flush=True)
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
