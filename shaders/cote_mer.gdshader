// Océan de Pacific Fury (scripts/arena/cote_decor.gd) : une seule nappe, sans simulation ni collision. Mer de
// tempête : rangs de rouleaux blancs du large au rivage, eau laiteuse au bord puis bleu-vert, sombre jusqu'à l'horizon, reflet du ciel affiché (photos de Weather) et scintillement sous le soleil bas.
// La profondeur vient de la carte des hauteurs de l'aire : l'écume suit le vrai bord de l'eau.
// Dès Standard (eau) : fond de sable vu à travers la surface, rouge absorbé en premier, filets de lumière, rides, éclats du soleil
// et écume de inc/eau.gdshaderinc.
// Low (lq) : une octave de vagues, pas de scintillement. Même calcul que COTEW (docs/index.html).
shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/cote_mer.gdshaderinc"
#include "res://shaders/inc/eau.gdshaderinc"

uniform bool lq = false;
uniform vec3 sun_dir = vec3(-0.879, 0.242, -0.410);    // vers le soleil
uniform vec3 sun_col = vec3(1.0, 0.72, 0.42);          // lumière du soleil (0 la nuit et sous la pluie)
uniform sampler2D sable_tex : filter_linear_mipmap_anisotropic, repeat_enable;       // fond : hauteur du sable (b)
uniform float sable_moy = 0.61;               // hauteur moyenne de cette image
uniform vec3 light = vec3(1.0);                        // éclairement de l'eau (soleil et ciel)

varying vec3 v_w;
varying float v_sea;           // surface de la mer, sans la houle (m)
varying vec4 v_r;              // errance des rangs (m), leur horloge, m au large, recul de l'anse : calculés aux sommets

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Errance des rangs (m) à s m au large : chaque tronçon de côte avance ou retarde sur son voisin. Même calcul que ctWr (docs/index.html).
float errance(float s, float a, float t) {
	float q = (sin(a * 0.033 + 1.7) + sin(a * 0.0191)) * 0.2 * min(s * 0.9, 46.0)
		+ (vn2(vec2(a * 0.021, t * 0.03)) - 0.5) * 8.0 + (vn2(vec2(a * 0.013 + 3.0, s * 0.017)) - 0.5) * min(s * 0.7, 64.0);
	return lq ? q : q + (vn2(vec2(a * 0.09 + 7.0, t * 0.05)) - 0.5) * 2.4;
}

// Mer de tempête : rangs de rouleaux du large à la plage, plus serrés près du bord. x : place dans le rang (0 au pied du front,
// croît vers le large), y : écart entre les rangs (m), z : part du rang qui déferle ici (tout l'avant de l'anse), w : taille de la
// vague (vague_taille), inégale le long du rang. Même calcul que ctRk (docs/index.html).
vec4 rangs(float a, vec4 r) {
	float c = r.w, b = r.z - c;
	float s = b + c * (1.0 - smoothstep(10.0, 120.0, b));                  // au large, les rangs ignorent l'anse
	float q = max(s + r.x, 0.0);
	float ph = log(1.0 + q * 0.006875) * 9.0909 + r.y, id = floor(ph);
	float la = a * (0.009 + 0.011 * hs2(vec2(id, 5.0))) + id * 3.37, f = smoothstep(0.0, 1.0, fract(la)), i = floor(la);
	return vec4(fract(ph), 16.0 + 0.11 * q,
		max(smoothstep(0.3, 0.6, mix(hs2(vec2(id, i)), hs2(vec2(id, i + 1.0)), f)), min(c * 0.05, 0.85) * (1.0 - smoothstep(0.0, 40.0, b))),
		vague_taille(id) * (0.7 + 0.6 * mix(hs2(vec2(i, id + 0.5)), hs2(vec2(i + 1.0, id + 0.5)), f)));
}

// La houle que porte ce rang : x hauteur (m), y pente vers le large, z 1 là où le maillage la dresse (au loin, elle n'est que
// peinte). Le front monte en 3 m près du bord, en 9 m au large où les
// mailles sont plus larges (sinon la crête sort en dents de scie), le dos redescend jusqu'au rang suivant. Même calcul que ctHo.
vec3 houle(vec4 k, float s, float a, float c) {
	float g = (1.0 - smoothstep(330.0, 430.0, s)) * (1.0 - smoothstep(230.0, 400.0, abs(a)));
	float h = mix(0.5 * smoothstep(1.0, 10.0, s), 2.7 * (1.0 - 0.35 * smoothstep(120.0, 330.0, s)), smoothstep(7.0, 42.0, s - c))
		* (0.3 + 1.05 * k.w) * mix(0.72, 1.0, k.z) * g;
	float u = k.x * k.y, w = mix(3.0, 9.0, smoothstep(30.0, 110.0, s)), b = 0.92 * k.y - w;
	float x = clamp(u / w, 0.0, 1.0), y = clamp((u - w) / b, 0.0, 1.0), e = 1.0 - y;
	return vec3(h * x * x * (3.0 - 2.0 * x) * e * e, h * (u < w ? 6.0 * x * (1.0 - x) / w : -2.0 * e / b), g);
}

void vertex() {
	vec2 p = VERTEX.xz;
	float s = shore_z(p.x) - p.y;
	v_sea = sea_level(p.x, s);
	VERTEX.y = v_sea;
	v_r = vec4(errance(max(s, 0.0), p.x, mer_t), vague_phase(p.x), s, anse(p.x));
	if (s > 1.0) {
		VERTEX.y += houle(rangs(p.x, v_r), s, p.x, v_r.w).x + 0.16 * sin(p.x * 0.11 + p.y * 0.23 + mer_t * 0.9) * smoothstep(8.0, 50.0, s);
	}
	v_w = VERTEX;
}

// Dentelle d'écume : distance au bord de la maille (0 sur le fil) d'un pavage de points qui tournent sur place.
float cells(vec2 p, float t) {
	vec2 i = floor(p), f = fract(p);
	float d1 = 8.0, d2 = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			float h = hs2(i + g);
			float d = length(g + 0.5 + 0.4 * sin(t + 6.2831 * vec2(h, fract(h * 57.31))) - f);
			if (d < d1) {
				d2 = d1;
				d1 = d;
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return d2 - d1;
}

void fragment() {
	vec2 p = v_w.xz;
	float t = mer_t;
	float s = v_r.z;                                    // m au large
	float so = s - v_r.w;                               // le même sans l'anse : vers la haute mer
	float depth = v_sea - sea_floor(p);                 // épaisseur d'eau (bornée)
	vec3 v = normalize(v_w - CAMERA_POSITION_WORLD);
	float dc = length(v_w - CAMERA_POSITION_WORLD);
	// ---- vagues : pentes de trois trains croisés, puis clapot fin près de la caméra
	float fp = eau ? max(length(dFdx(p)), length(dFdy(p))) : 0.0;
	float gust = 0.0, wa = 0.0;
	if (eau) {
		// Les crêtes de la houle serpentent et se rompent : pas de lignes à la règle jusqu'à l'horizon.
		gust = vn2(p * 0.045 + vec2(t * 0.05, -t * 0.09));
		wa = 11.0 * gust;
	}
	vec2 sl = vec2(0.23, -0.97) * cos(dot(p, vec2(0.23, -0.97)) * 0.42 + t * 1.25 + wa) * 0.050 * (eau ? 0.4 + 1.2 * gust : 1.0);
	if (!lq) {
		sl += vec2(-0.5, -0.87) * cos(dot(p, vec2(-0.5, -0.87)) * 0.83 + t * 1.9 + 1.7 + wa) * 0.036;
		sl += vec2(0.85, -0.52) * cos(dot(p, vec2(0.85, -0.52)) * 1.9 + t * 2.7 + 4.0 - wa) * 0.024;
	}
	if (!lq && !eau) {
		float fr = 1.0 - smoothstep(30.0, 140.0, dc);
		float n0 = vn2(p * 2.3 + vec2(t * 0.6, -t * 0.45));
		sl += vec2(n0 - vn2(p * 2.3 + vec2(t * 0.6 + 0.35, -t * 0.45)), n0 - vn2(p * 2.3 + vec2(t * 0.6, -t * 0.45 + 0.35))) * 0.22 * fr;
	}
	sl *= smoothstep(0.0, 0.25, depth) * (0.4 + 0.6 * smoothstep(2.0, 30.0, s));
	vec2 ri = vec2(0.0);
	if (eau) {
		// Rides, plus fortes sous les rafales qui assombrissent la mer par plaques.
		ri = eau_rides(p, t);
		sl += ri * (0.09 + 0.13 * gust) * smoothstep(0.0, 0.12, depth);
		if (s > 6.0) {
			sl += (texture(eau_tex, p * 0.027 + vec2(t * 0.004, -t * 0.009)).xy - 0.5) * vec2(-0.12, 0.12) * smoothstep(6.0, 40.0, s);
		}
	}
	// La houle : sa pente, et une crête mince qui laisse passer la lumière.
	vec4 k = rangs(p.x, v_r);
	vec3 ho = houle(k, s, p.x, v_r.w);
	sl.y -= ho.y;
	float crete = clamp(ho.x * 0.45, 0.0, 1.0) * (1.0 - k.z);
	vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y));
	// ---- couleur de l'eau
	float big = vn2(p * 0.011 + 3.0) * 0.6 + vn2(p * 0.037 - 1.0) * 0.4;
	float bar = smoothstep(0.36, 0.7, vn2(vec2(p.x * 0.0085 + 4.0, s * 0.021 + 1.0)) * 0.75 + big * 0.25);
	// Tempête : gris-vert laiteux sur les bancs de sable, puis bleu-vert sombre jusqu'à l'horizon.
	vec3 body = mix(vec3(0.135, 0.165, 0.14), mix(vec3(0.026, 0.058, 0.064), vec3(0.058, 0.112, 0.106), bar), smoothstep(3.0, 45.0, so + big * 22.0));
	body = mix(body, vec3(0.007, 0.03, 0.046), smoothstep(110.0, 330.0, s + big * 110.0 - bar * 40.0));
	body *= light;
	if (eau) {
		// Le fond, vu là où le rayon arrive une fois plié par la surface ; à l'aller et au retour l'eau prend d'abord le
		// rouge, puis donne sa propre couleur.
		float dz = max(depth, 0.0) + 2.6 * smoothstep(7.0, 55.0, so + big * 14.0 - 7.0) + 9.0 * smoothstep(45.0, 260.0, so + big * 60.0);
		if (dz < 6.0) {                                     // plus profond, on n'en voit plus rien
			vec3 rf = refract(v, n, 0.752);
			float ry = max(-rf.y, 0.35);
			vec2 b = p + rf.xz / ry * min(dz, 2.5);
			float ca = smoothstep(0.02, 0.4, depth) * exp(-dz * 0.55) * (1.0 - smoothstep(0.12, 0.5, fp));
			float sb = 0.61;                                    // moyenne de l'image : ce qu'il en reste de loin
			if (fp < 0.5 && dz < 3.0) {
				float q = texture(sable_tex, b / 3.1).b - sable_moy + 0.61;
				sb = mix(q, 0.61, smoothstep(0.2, 0.5, fp));
			}
			vec3 bed = vec3(0.36, 0.285, 0.185) * (0.62 + 0.76 * sb) * (light * 0.62 + sun_col * 0.2);
			if (ca > 0.01) {
				vec3 c = eau_filet(b - sun_dir.xz / sun_dir.y * dz * 0.25 + ri * 0.10, t);
				bed *= 1.0 - 0.22 * ca;
				bed += (bed + vec3(0.05, 0.085, 0.075) * sun_col) * vec3(0.95, 1.5, 1.35) * c * (2.2 * ca) * sun_col;
			}
			vec3 tr = exp(-dz * (1.0 / ry + 0.9) * vec3(0.80, 0.50, 0.48));                                     // brassée : elle cache le fond en un pas
			body = mix(body, bed, tr * (1.0 - smoothstep(4.5, 6.0, dz)));
		}
		// Crête mince à contre-jour : la lumière la traverse.
		body += vec3(0.06, 0.19, 0.16) * sun_col * crete * crete * (0.05 + 0.45 * pow(max(dot(v, sun_dir), 0.0), 3.0));
	}
	// ---- reflet du ciel et soleil sur l'eau
	vec3 rd = reflect(v, n);
	rd.y = max(rd.y, 0.02) + 0.22 * smoothstep(30.0, 260.0, dc);
	// Reflet plafonné : à contre-jour, l'eau garde sa couleur au lieu de devenir un miroir blanc.
	float fres = min(0.03 + 0.97 * pow(1.0 - clamp(dot(-v, n), 0.0, 1.0), 5.0), 0.34 - 0.14 * smoothstep(30.0, 260.0, dc));      // au loin, les faces des vagues plus que le miroir
	vec3 sky = df_sky_linear(normalize(rd), df_sky.w);
	vec3 col = mix(body, sky, fres);
	if (eau) {
		col += sun_col * eau_soleil(p, v, n, sun_dir, t, fp);
	} else if (!lq) {
		// Scintillement : petits miroirs tirés au hasard, qui ne brillent que dans le reflet du soleil.
		float sd = max(dot(normalize(rd), sun_dir), 0.0);
		// Miroirs ronds (sinon leurs cases se voient de près).
		vec2 gq = p * 5.0 + vec2(floor(t * 9.0) * 0.37, 0.0);
		float sp = step(0.86, hs2(floor(gq))) * (1.0 - smoothstep(0.15, 0.5, length(fract(gq) - 0.5)));
		col += sun_col * (pow(sd, 260.0) * 1.6 + pow(sd, 36.0) * sp * 1.8 * (1.0 - smoothstep(60.0, 420.0, dc)));
	} else {
		col += sun_col * pow(max(dot(normalize(rd), sun_dir), 0.0), 90.0) * 0.9;
	}
	// ---- écume : liseré de la nappe, dentelle de filaments qui glisse, bandes des rouleaux et leur traîne
	// Mailles d'un pavage de points qui dérivent (cells) : grandes au loin, fines près de la caméra ; le pavage est
	// déformé pour étirer les mailles, les fils changent d'épaisseur et une carte de présence laisse de l'eau libre
	// entre les nappes de dentelle. Au loin les fils s'épaississent et pâlissent au lieu de scintiller.
	vec2 pw = p;
	if (!lq && dc < 200.0) {
		pw += (vec2(vn2(p * 0.45 + vec2(t * 0.05, 3.0)), vn2(p * 0.45 + vec2(7.0, -t * 0.04))) - 0.5) * 1.6;
	}
	float brk = 1.0;
	if (!lq && !eau && dc < 60.0) {
		// De près : fils qui ondulent et se rompent (sinon le pavage se lit comme un vitrail).
		pw += (vec2(vn2(p * 2.6 + vec2(1.0, t * 0.11)), vn2(p * 2.6 + vec2(t * 0.09, 5.0))) - 0.5) * 0.42;
		brk = 0.3 + 0.7 * smoothstep(0.3, 0.62, vn2(p * 1.9 + vec2(-t * 0.07, 3.0)));
	}
	float wv = eau ? 1.0 : 0.5 + vn2(p * 0.9 + 2.0);
	float aa = min(dc * 0.0016, 0.3);
	float cov = eau ? 1.0 : 0.25 + 0.75 * smoothstep(0.38, 0.62, vn2(p * 0.16 + vec2(t * 0.03, t * 0.07) + 5.0));
	float lace = eau ? 0.0 : (1.0 - smoothstep(0.02 * wv, 0.085 * wv + aa * 0.85, cells(pw * 0.85 + vec2(t * 0.02, t * 0.05), t * 0.35))) / (1.0 + aa * 5.0);
	if (!lq && !eau && dc < 60.0) {
		float c2 = cells(pw * 2.7 + vec2(9.0 - t * 0.04, t * 0.07), t * 0.5);
		lace = max(lace, (1.0 - smoothstep(0.03 * wv, 0.13 * wv + aa * 2.7, c2)) * 0.7 * (1.0 - smoothstep(25.0, 60.0, dc)));
	}
	lace *= cov * brk;
	float patch = smoothstep(0.42, 0.68, vn2(p * 0.55 + vec2(-t * 0.05, t * 0.21)));
	float edge = (1.0 - smoothstep(0.0, 0.03, depth)) + (1.0 - smoothstep(0.03, 0.22, depth)) * lace * (0.45 + 0.55 * patch);
	float band = 0.0;
	float relief = 1.0;                                 // creux de l'écume brassée
	// Front blanc, épais, qui s'écroule le long de la face ; derrière lui, l'écume qui s'ouvre ; entre les rangs, l'eau laiteuse. Au-delà
	// du maillage le front est peint : sa largeur sur l'eau croît avec sa hauteur sur la pente du regard.
	float r_fa = 0.0, r_tr = 0.0, r_mi = 0.0, r_re = 1.0;
	{
		float fs = max(abs(dFdx(s)), abs(dFdy(s))), u = k.x * k.y, off = smoothstep(3.0, 34.0, s), ht = max(ho.x, 0.0);
		float hg = mix(0.22, 1.25, off) * (1.0 - 0.62 * smoothstep(170.0, 460.0, s)) * (0.875 + 0.6 * sin(p.x * 0.23 + k.y * 3.0 + 1.4 * sin(p.x * 0.11 + t * 0.3)))
			* (1.1 + 0.34 * sin(p.x * 1.7 + k.y * 5.0 + 1.6 * sin(p.x * 0.71 + t * 0.9))) * (1.0 + 0.3 * sin(p.x * 5.3 + k.y * 9.0 + 2.0 * sin(p.x * 2.3 - t * 1.7)));
		// Bord du déferlement effiloché ; une crête blanche court plus loin que lui.
		float fr = 0.5 + 0.26 * sin(p.x * 2.1 + k.y * 5.0 + 2.0 * sin(p.x * 0.9 + t * 0.8)) + 0.18 * sin(p.x * 5.9 - k.y * 7.0);
		float br = max(smoothstep(0.1, 0.75, k.z + (fr - 0.5) * 0.7 * (1.0 - abs(2.0 * k.z - 1.0))), 0.3 * smoothstep(0.4, 0.9, fr) * ho.z)
			* (1.0 - 0.7 * smoothstep(150.0, 420.0, s));
		float w = min((1.0 + hg) * mix(0.6, 2.6, off) + hg * (1.0 - ho.z) * max(-v.z, 0.0) / max(-v.y, 0.012), 0.5 * k.y) * br;
		float ft = smoothstep(0.0, fs * 1.3 + 0.12, u), far = smoothstep(0.3, 0.9, fs / k.y);
		r_fa = ft * (1.0 - smoothstep(w * 0.9, w + 0.1 + fs * 0.8, u)) * smoothstep(0.08, 0.3, br);
		r_fa = mix(r_fa, min(w / k.y, 1.0) * 0.8, far);
		float y = clamp(u / max(w, 0.05), 0.0, 1.0);
		r_tr = step(w * 0.7, u) * exp(-max(u - w, 0.0) / (k.y * 0.42)) * br * ft * smoothstep(1.0, 12.0, s) * (1.0 - 0.6 * far);
		r_mi = s > 560.0 ? 0.0 : (0.2 + 0.66 * smoothstep(0.3, 0.74, vn2(p * vec2(0.05, 0.11) + vec2(t * 0.02, t * 0.05)))) * smoothstep(1.0, 14.0, s) * (1.0 - smoothstep(150.0, 400.0, s + big * 80.0));
		// Volutes : creux gris-bleu, bosses blanches, pied sombre.
		float yy = mix(y * hg * 2.4, ht * 2.2 - max(u - 3.0, 0.0) * 0.5, ho.z);
		float va = vn2(vec2(p.x * 0.75, yy * 1.1 - t * 0.9)), vb = vn2(vec2(p.x * 1.9 + va * 2.0, yy * 2.1 - t * 1.5)), vc = vn2(vec2(p.x * 4.7 + 3.0, yy * 4.3 - t * 2.2));
		r_re = mix(0.5, 1.0, smoothstep(0.0, 0.9, y)) * (0.42 + 0.3 * va + 0.36 * vb + 0.2 * vc);
		r_fa *= mix(1.0, smoothstep(0.12, 0.5, vb * 0.6 + vc * 0.4 + (1.0 - y) * 0.3 + 0.1), 0.75 * (1.0 - far));
		// Tronçon qui ne déferle pas : la face sombre de la houle.
		col *= 1.0 - 0.26 * (1.0 - smoothstep(0.1, 0.4, br)) * ft * (1.0 - smoothstep(0.02, 0.4, k.x)) * off * (1.0 - far);
		if (!eau) {
			band = max(r_fa * (0.7 + 0.3 * patch), max(r_tr, r_mi) * (lace * (0.5 + 0.5 * patch) + 0.2 * patch));
			relief = mix(1.0, r_re, r_fa);
		}
	}
	if (eau) {
		// Bord de la nappe, dentelle qu'elle laisse derrière elle, rouleaux : une seule présence, une seule image.
		float c = 0.0;
		if (depth < 0.36) {
			float cv = smoothstep(0.36, 0.66, vn2(p * 0.16 + vec2(t * 0.03, t * 0.07) + 5.0));
			c = max((0.74 + 0.3 * patch) * (1.0 - smoothstep(0.004, 0.03 + 0.05 * patch, depth)), (0.4 + 0.42 * cv) * (1.0 - smoothstep(0.04, 0.36, depth)));
		}
		c = max(c, max(r_tr * (0.5 + 0.3 * patch), r_mi * (0.75 + 0.5 * patch)));
		edge = 0.0;
		band = 0.0;
		if (max(c, r_fa) > 0.04) {
			vec2 e = vec2(c * 0.55, 0.5);                       // plus fin qu'un pixel : sa moyenne, sans scintiller
			if (fp < 0.7) {
				e = mix(eau_ecume(pw + vec2(t * 0.05, t * 0.12), c), e, smoothstep(0.12, 0.7, fp));
			}
			edge = max(e.x, r_fa * (0.84 + 0.3 * e.y));
			relief = mix(0.66 + 0.62 * e.y, r_re * (0.8 + 0.4 * e.y), r_fa);
		}
	}
	float foam = clamp(edge + band, 0.0, 1.0) * smoothstep(-0.003, 0.006, depth);
	col = mix(col, vec3(0.93, 0.95, 0.93) * (0.35 + 0.65 * light) * mix(vec3(0.62, 0.86, 0.90), vec3(1.0), relief) * min(relief + 0.12, 1.0), foam * 0.92);
	float al = clamp(smoothstep(0.0, 0.02, depth) * (0.22 + 0.78 * smoothstep(0.0, 0.42, depth)) + foam * 0.75, 0.0, 1.0);
	ALBEDO = df_out(col);
	ALPHA = al;
	if (brume_n > 0.0) {
		vec2 bq = cote_vers(v_w - CAMERA_POSITION_WORLD);
		FOG = cote_brume(bq, mix(0.3, 1.0, max(bq.x, 0.85 * smoothstep(1100.0, 3600.0, bq.y))));      // dos au soleil, la mer reste sombre et nette ; l'horizon fond
	}
}
