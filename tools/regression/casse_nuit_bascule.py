"""Casse auto : bascule Jour/Nuit du menu Réglages (version Web).
Sur la Casse auto, la variante de nuit change la géométrie des tribunes : le bouton recharge la page.
Le banc part du jour, ouvre Réglages, touche « Nuit », attend le rechargement, vérifie que le choix est gardé
et que l'écran revient sur Réglages, puis touche « Jour » et vérifie le retour. Captures : <préfixe>_jour.png,
<préfixe>_nuit.png, <préfixe>_retour.png ; sortie standard : une ligne par contrôle (OK / ECHEC).
Prérequis comme casse_nuit_web.py (Chromium headless de Playwright, three.js r128 dans FURY_CHECK_DIR).
Usage : python3 tools/regression/casse_nuit_bascule.py <préfixe>
"""
import os, sys, http.server, threading, pathlib, glob
from playwright.sync_api import sync_playwright

root = pathlib.Path(os.environ.get('FURY_DOCS', pathlib.Path.cwd() / 'docs'))
tmp = pathlib.Path(os.environ.get('FURY_CHECK_DIR', '/tmp/furycheck'))
prefix = sys.argv[1]


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(root), **k)
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_port}/?mob=1'
init = ("if(!sessionStorage.getItem('init')){sessionStorage.setItem('init','1');"
        "localStorage.setItem('bf_qset',JSON.stringify({mat:0}));localStorage.setItem('bf_arena','5');"
        "localStorage.setItem('bf_mode','classic');localStorage.setItem('bf_night','false');}")
exe = glob.glob('/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell')
res = []


def check(name, ok):
    res.append(ok); print('OK   ' if ok else 'ECHEC', name, flush=True)


with sync_playwright() as pp:
    browser = pp.chromium.launch(executable_path=exe[0] if exe else None, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
    page = browser.new_page(viewport={'width': 960, 'height': 540})
    errors = []
    page.on('pageerror', lambda e: errors.append((getattr(e, 'stack', '') or str(e))[:300]))
    page.route('**/three.min.js', lambda r: r.fulfill(path=str(tmp / 'three.min.js'), content_type='text/javascript'))
    page.route('https://fonts.googleapis.com/**', lambda r: r.abort()); page.route('https://fonts.gstatic.com/**', lambda r: r.abort())
    page.add_init_script(init)

    def ready():
        page.wait_for_function("window.__derby", timeout=180000)
        page.wait_for_function("document.getElementById('ld').hidden && !document.getElementById('go').disabled", timeout=300000)

    def seg(v): return page.locator(f'#scSet [data-tod="{v}"]')

    page.goto(url, wait_until='domcontentloaded', timeout=180000); ready()
    page.locator('#scHome [data-go=set]').click(timeout=60000)
    page.locator('#scSet').get_by_text('Jeu', exact=True).click(timeout=60000)      # l'onglet qui porte Jour / Nuit
    page.wait_for_timeout(600); page.screenshot(path=f'{prefix}_jour.png')
    check('jour au départ (bouton Jour actif)', 'on' in (seg(0).get_attribute('class') or ''))
    seg(1).click(timeout=60000)                                   # recharge la page
    page.wait_for_timeout(1500); ready()
    check('choix Nuit gardé après le rechargement', page.evaluate("localStorage.getItem('bf_night')") == 'true')
    page.wait_for_timeout(800); page.screenshot(path=f'{prefix}_nuit.png')
    check('retour sur l\'écran Réglages', page.locator('#scSet').is_visible())
    page.locator('#scSet').get_by_text('Jeu', exact=True).click(timeout=60000)
    check('le bouton Nuit est actif', 'on' in (seg(1).get_attribute('class') or ''))
    seg(0).click(timeout=60000)
    page.wait_for_timeout(1500); ready()
    check('retour sur l\'écran Réglages après le second rechargement', page.locator('#scSet').is_visible())
    check('choix Jour gardé après le second rechargement', page.evaluate("localStorage.getItem('bf_night')") == 'false')
    page.wait_for_timeout(800); page.screenshot(path=f'{prefix}_retour.png')
    # Car.hurtPanels : erreur déjà présente dans la démo du menu (hors périmètre), comptée à part.
    known = [e for e in errors if 'hurtPanels' in e]; other = [e for e in errors if 'hurtPanels' not in e]
    print('INFO  %d erreur(s) Car.hurtPanels (déjà connue)' % len(known))
    check('aucune autre erreur de page pendant la bascule', not other)
    for e in other[:3]: print('ERREUR', e)
    browser.close()
sys.exit(0 if all(res) else 1)
