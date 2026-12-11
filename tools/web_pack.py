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
// Écrans Retina x3 (iPhone) : rendu limité à x2, beaucoup moins de mémoire graphique.
try { const r = window.devicePixelRatio || 1; if (r > 2) Object.defineProperty(window, 'devicePixelRatio', { get: () => 2, configurable: true }); } catch (e) {}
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
