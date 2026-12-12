#!/usr/bin/env python3
"""Prépare l'export Web de Godot pour une page hébergée (artefact claude.ai).

Usage : python3 tools/web_pack.py <dossier de l'export Web> <dossier de sortie>

L'hébergeur limite chaque fichier à 32 Mo : le moteur (index.wasm, ~40 Mo) et les données du
jeu (index.pck) sont compressés en gzip puis découpés en morceaux (index.wasm.z0, .z1… ; pas d'extension .gz, que l'hébergeur pourrait
décompresser lui-même).
Un petit script ajouté à index.html intercepte les fetch() du chargeur de Godot pour ces deux
fichiers : il enchaîne les morceaux et les décompresse au fil du téléchargement
(DecompressionStream, Safari 16.4+ / Chrome 80+ / Firefox 113+). La barre de progression de
Godot reste juste (tailles d'origine dans GODOT_CONFIG.fileSizes).
"""
import gzip
import json
import os
import shutil
import sys

PART = 24 * 1024 * 1024
BIG = {"index.wasm": "application/wasm", "index.pck": "application/octet-stream"}
SEARCH = ("Destruction Fury ! est un jeu de destruction derby en 3D : on pilote une voiture dans une "
          "arène et on percute les adversaires jusqu'à être le dernier à rouler. Carrosseries qui se "
          "déforment, pièces qui s'arrachent, météo, jour et nuit, commandes tactiles sur téléphone.")

LOADER = """<script>
// Écrans Retina x3 (iPhone) : la page (interface, texte) est dessinée en pleine définition ; la 3D,
// elle, est rendue à 2 pixels CSS au plus (voir scripts/core/quality.gd) puis étirée.
try { const r = window.devicePixelRatio || 1; if (r > 3) Object.defineProperty(window, 'devicePixelRatio', { get: () => 3, configurable: true }); } catch (e) {}
// Journal de diagnostic (scripts/core/diag.gd) : gardé dans le navigateur ; si la page se relance
// pendant une partie (plantage), les dernières étapes sont affichées au chargement suivant.
(function () {
	const K = 'df_diag';
	const stores = [];
	for (const n of ['localStorage', 'sessionStorage']) { try { const s = window[n]; s.setItem('df_t', '1'); stores.push(s); } catch (e) {} }
	let prev = null;
	for (const s of stores) { try { prev = prev || JSON.parse(s.getItem(K) || 'null'); } catch (e) {} }
	const mem = { trail: [], inMatch: false, at: Date.now() };
	const save = () => { for (const s of stores) { try { s.setItem(K, JSON.stringify(mem)); } catch (e) {} } };
	// Copie dans la base de l'artefact (capacité db), lisible par Claude même si Safari ne garde rien.
	const sid = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
	let doc = null, busy = false, dirty = false;
	const push = () => {
		if (!doc || busy || !dirty) return;
		busy = true; dirty = false;
		Promise.resolve().then(() => doc.set({ at: Date.now(), ua: navigator.userAgent.slice(0, 200),
			scr: screen.width + 'x' + screen.height + ' dpr ' + (window.devicePixelRatio || 1), inMatch: mem.inMatch, trail: mem.trail.slice(-60) }))
			.catch(() => {}).finally(() => { busy = false; setTimeout(push, 1000); });
	};
	const connect = (n) => {
		try {
			if (window.claude && window.claude.use) {
				window.claude.use('db').then((db) => { if (db) { doc = db.doc('diag/' + sid); dirty = true; push(); } }).catch(() => {});
				return;
			}
		} catch (e) {}
		if (n < 40) setTimeout(() => connect(n + 1), 500);
	};
	connect(0);
	window.__dfLog = function (msg, m) {
		mem.trail.push((performance.now() / 1000).toFixed(1) + ' s  ' + msg);
		if (mem.trail.length > 60) mem.trail.shift();
		if (m !== undefined) mem.inMatch = m;
		save();
		dirty = true;
		push();
	};
	window.addEventListener('error', (e) => window.__dfLog('erreur JS : ' + String(e.message || '').slice(0, 160)));
	window.addEventListener('unhandledrejection', (e) => window.__dfLog('erreur JS : ' + String(e.reason).slice(0, 160)));
	window.__dfLog('page chargée (' + (stores.length ? 'journal actif' : 'journal impossible') + ')', false);
	document.addEventListener('DOMContentLoaded', () => {
		const cv = document.getElementById('canvas');
		if (cv) cv.addEventListener('webglcontextlost', () => window.__dfLog('contexte WebGL perdu'));
		if (!prev || !prev.inMatch) return;
		const box = document.createElement('div');
		box.style.cssText = 'position:fixed;left:8px;right:8px;top:8px;max-height:80vh;overflow:auto;z-index:99;background:rgba(0,0,0,.88);color:#f3ead8;font:13px/1.35 system-ui,sans-serif;padding:12px 14px;border:1.5px solid #ff6a13;border-radius:12px;white-space:pre-wrap;-webkit-user-select:text;user-select:text';
		const h = document.createElement('b');
		h.textContent = 'Diagnostic : la page s’est relancée pendant une partie. Fais une capture de ce message.\\n';
		const t = document.createElement('div');
		t.textContent = prev.trail.slice(-25).join('\\n');
		const b = document.createElement('button');
		b.textContent = 'Fermer';
		b.style.cssText = 'margin-top:10px;min-height:40px;padding:0 18px;border-radius:20px;border:0;background:#ff6a13;color:#000;font:700 15px system-ui,sans-serif';
		b.onclick = () => box.remove();
		box.append(h, t, b);
		document.body.appendChild(box);
	});
})();
// Morceaux compressés de index.wasm et index.pck (tools/web_pack.py).
(function () {
	const PARTS = %s;
	const realFetch = window.fetch.bind(window);
	window.fetch = function (input, init) {
		const url = typeof input === 'string' ? input : (input && input.url) || '';
		const name = url.split('?')[0].split('/').pop();
		const p = PARTS[name];
		if (!p) {
			return realFetch(input, init);
		}
		if (typeof DecompressionStream === 'undefined') {
			return Promise.reject(new Error('Navigateur trop ancien : mets à jour Safari (iOS 16.4 ou plus).'));
		}
		let i = 0;
		let reader = null;
		const gz = new ReadableStream({
			async pull(ctrl) {
				for (;;) {
					if (!reader) {
						if (i >= p.n) {
							ctrl.close();
							return;
						}
						const r = await realFetch(name + '.z' + i++ + '.wasm');
						if (!r.ok) {
							throw new Error('Téléchargement impossible : ' + name + ' (' + r.status + ')');
						}
						reader = r.body.getReader();
					}
					const c = await reader.read();
					if (c.done) {
						reader = null;
						continue;
					}
					ctrl.enqueue(c.value);
					return;
				}
			},
		});
		const body = gz.pipeThrough(new DecompressionStream('gzip'));
		return Promise.resolve(new Response(body, {
			status: 200,
			headers: { 'Content-Type': p.type, 'Content-Length': String(p.size) },
		}));
	};
}());
</script>
"""


def main() -> None:
	src, dst = sys.argv[1], sys.argv[2]
	if os.path.isdir(dst):
		shutil.rmtree(dst)
	os.makedirs(dst)
	parts = {}
	for f in sorted(os.listdir(src)):
		path = os.path.join(src, f)
		if f in BIG:
			data = open(path, "rb").read()
			z = gzip.compress(data, compresslevel=9, mtime=0)
			n = (len(z) + PART - 1) // PART
			for k in range(n):
				with open(os.path.join(dst, "%s.z%d.wasm" % (f, k)), "wb") as o:
					o.write(z[k * PART:(k + 1) * PART])
			parts[f] = {"n": n, "type": BIG[f], "size": len(data)}
			print("%s : %.1f Mo -> %.1f Mo en %d morceau(x)" % (f, len(data) / 1e6, len(z) / 1e6, n))
		elif f != "index.html":
			shutil.copy(path, os.path.join(dst, f))
	html = open(os.path.join(src, "index.html"), encoding="utf-8").read()
	html = html.replace("</title>", "</title>\n\t\t<meta name=\"claude:search\" content=\"%s\">" % SEARCH, 1)
	tag = '<script src="index.js"></script>'
	assert tag in html, "balise index.js introuvable"
	html = html.replace(tag, LOADER % json.dumps(parts) + "\t\t" + tag, 1)
	html = html.replace('<html lang="en">', '<html lang="fr">', 1)
	# Page fixe, sans zoom (iOS zoome sur un champ de saisie et garde la page décalée ensuite).
	html = html.replace('content="width=device-width, user-scalable=no, initial-scale=1.0"',
		'content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no"', 1)
	html = html.replace("</style>", "html, body { position: fixed; inset: 0; width: 100%; height: 100%; overflow: hidden; overscroll-behavior: none; }\n#canvas { position: fixed; left: 0; top: 0; }\n</style>", 1)
	if not html.lstrip().lower().startswith("<!doctype html>"):
		html = "<!DOCTYPE html>\n" + html
	with open(os.path.join(dst, "index.html"), "w", encoding="utf-8") as o:
		o.write(html)


if __name__ == "__main__":
	main()
