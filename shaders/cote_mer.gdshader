// Océan de Pacific Fury (scripts/arena/cote_decor.gd) : une seule nappe, sans simulation ni collision. Mer de
// tempête : rangs de rouleaux blancs du large au rivage, eau laiteuse au bord puis bleu-vert, sombre jusqu'à l'horizon, reflet du ciel affiché (photos de Weather) et scintillement sous le soleil bas.
// La profondeur vient de la carte des hauteurs de l'aire : l'écume suit le vrai bord de l'eau.
// Dès Standard (eau) : fond de sable vu à travers la surface, rouge absorbé en premier, filets de lumière, rides, éclats du soleil
// et écume de inc/eau.gdshaderinc.
// Low (lq) : une octave de vagues, pas de scintillement. Même calcul que COTEW (docs/index.html).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, unshaded, world_vertex_coords;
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
varying float v_crest;
varying float v_tsu;           // bourrelet du tsunami (0 à 1)
varying float v_sea;           // surface de la mer, sans la nappe d'inondation (m)
varying vec4 v_fl;             // zone inondée : épaisseur d'eau au plus fort, chemin de l'eau, sens du courant (x < -8 : hors tsunami)

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Mer de tempête (tous sauf Low) : rangs de rouleaux du large à la plage, plus serrés près du bord. x : place dans le rang (0 au
// pied du front, croît vers le large), y : écart entre les rangs, z : part du rang qui déferle ici. Même calcul que ctRk.
vec3 rangs(float s, float a, float t) {
	float q = max(s + (vn2(vec2(a * 0.0105, 9.0)) - 0.5) * min(s * 0.9, 46.0)      // chaque tronçon de côte avance ou retarde sur son voisin
		+ (vn2(vec2(a * 0.021, t * 0.03)) - 0.5) * 8.0 + (vn2(vec2(a * 0.09 + 7.0, t * 0.05)) - 0.5) * 2.4
		+ (vn2(vec2(a * 0.013 + 3.0, s * 0.017)) - 0.5) * min(s * 0.7, 64.0), 0.0);
	float ph = log(1.0 + q * 0.00909) * 10.0 + t * 0.135, id = floor(ph);
	float la = a * (0.011 + 0.014 * hs2(vec2(id, 5.0))) + id * 3.37;
	return vec3(fract(ph), 11.0 + 0.1 * q, smoothstep(0.44, 0.7, mix(hs2(vec2(id, floor(la))), hs2(vec2(id, floor(la) + 1.0)), smoothstep(0.0, 1.0, fract(la)))));
}

// Rouleaux de Low : s m au large, a le long du rivage. Renvoie (crête 0 à 1, traîne d'écume derrière elle).
vec2 roller(float s, float a, float t) {
	if (!lq) {
		vec3 k = rangs(s, a, t);
		return vec2(smoothstep(0.0, 0.07, k.x) * (1.0 - smoothstep(0.09, 0.34, k.x)), 0.0);
	}
	float wob = (vn2(vec2(a * 0.021, t * 0.03)) - 0.5) * 9.0 + (vn2(vec2(a * 0.09 + 7.0, t * 0.05)) - 0.5) * 2.4;
	float lam = 11.0 + 5.0 * smoothstep(10.0, 70.0, s);          // les crêtes se resserrent vers la plage
	float ph = (s + wob) / lam + t * 0.135;
	float f = fract(ph), id = floor(ph);
	float life = step(0.28, hs2(vec2(id, floor(a * 0.012 + id * 0.37))));      // certaines vagues ne déferlent pas ici
	float crest = smoothstep(0.80, 0.97, f) * (1.0 - smoothstep(0.97, 1.0, f));
	float trail = smoothstep(0.25, 0.9, f) * (1.0 - smoothstep(0.9, 1.0, f));
	float brk = (1.0 - smoothstep(16.0, 34.0, s)) * mix(0.35, 1.0, life);
	return vec2(crest, trail * brk);
}

void vertex() {
	vec2 p = VERTEX.xz;
	float gy = VERTEX.y;                                // sol sous la nappe d'inondation
	float s = shore_z(p.x) - p.y;
	float lvl = sea_level(p.x, TIME);
	vec2 r = roller(s, p.x, TIME);
	// La crête se gonfle au large de la plage, puis s'efface en arrivant : la nappe reste plate au bord.
	float sw = smoothstep(1.5, 9.0, s) * (1.0 - smoothstep(40.0, 120.0, s));
	vec2 ts = tsu_at(s);
	VERTEX.y = lvl + ts.x + r.x * 0.26 * sw + 0.05 * sin(p.x * 0.11 + p.y * 0.23 + TIME * 0.9) * smoothstep(6.0, 40.0, s);
	v_crest = r.x * sw;
	v_tsu = ts.y;
	v_fl = vec4(-9.0, 0.0, 0.0, 1.0);
	if (tsu.z < 9000.0) {
		// Nappe d'inondation, posée sur le sol (gy) ; un film de 5 cm porte le sable mouillé derrière l'eau.
		v_fl = vec4(UV, UV2);
		vec2 tl = tsu_land(UV.x, UV.y);
		float film = smoothstep(-2.0, 2.0, -UV.y - tsu.z) * smoothstep(-0.5, -0.25, UV.x);
		v_sea = VERTEX.y;
		VERTEX.y = max(VERTEX.y, gy + max(tl.x, mix(-0.4, 0.05, film)));
		v_tsu = max(v_tsu, tl.y);
	} else {
		v_sea = VERTEX.y;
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
	float t = TIME;
	float s = shore_z(p.x) - p.y;                       // m au large
	float depth = v_sea - sea_floor(p);                 // épaisseur d'eau (bornée)
	depth -= 0.35 * min(tsu.x, 0.0) * smoothstep(13.0, 21.0, s);        // mer retirée : au large, même teinte qu'au repos
	float land = 0.0;                                   // 1 sur la nappe d'inondation
	if (v_fl.x > -8.0) {
		depth = max(depth, tsu_land(v_fl.x, v_fl.y).x);
		land = smoothstep(0.0, 1.5, -s) * step(-0.49, v_fl.x);
		s = mix(s, -v_fl.y, land);                      // l'écume suit le chemin de l'eau, pas la distance au rivage
	}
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
	vec2 r0 = roller(s, p.x, t);
	sl.y += (v_crest - 0.5) * v_crest * 0.5;
	// Tsunami : la face de la vague prend sa pente (elle regarde la plage : moins de reflet, plus de couleur d'eau).
	if (tsu.w + abs(tsu.y - tsu.x) > 0.001) {
		sl.y -= (tsu_at(s + 0.5).x - tsu_at(s - 0.5).x) * (1.0 - land);
		sl += normalize(v_fl.zw + vec2(0.0, 0.001)) * (tsu_land(v_fl.x, v_fl.y + 0.5).x - tsu_land(v_fl.x, v_fl.y - 0.5).x) * land;
	}
	vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y));
	// ---- couleur de l'eau : laiteuse au bord, plaques turquoise et vertes étirées le long du rivage (bancs de sable), puis bleu profond
	float big = vn2(p * 0.011 + 3.0) * 0.6 + vn2(p * 0.037 - 1.0) * 0.4;
	float bar = smoothstep(0.36, 0.7, vn2(vec2(p.x * 0.0085 + 4.0, s * 0.021 + 1.0)) * 0.7 + vn2(vec2(p.x * 0.026, s * 0.05 + 7.0)) * 0.3);
	vec3 body = mix(vec3(0.125, 0.18, 0.15), mix(vec3(0.012, 0.085, 0.088), vec3(0.036, 0.2, 0.165), bar), smoothstep(3.0, 30.0, s + big * 22.0));
	body = mix(body, vec3(0.0035, 0.024, 0.05), smoothstep(80.0, 300.0, s + big * 130.0 - bar * 40.0));
	// Sur la plage, l'eau brassée se charge de sable.
	body = mix(body, mix(vec3(0.115, 0.135, 0.090), vec3(0.075, 0.20, 0.165), big), 0.86 * land);
	body *= light;
	if (eau) {
		// Le fond, vu là où le rayon arrive une fois plié par la surface ; à l'aller et au retour l'eau prend d'abord le
		// rouge, puis donne sa propre couleur.
		float dz = max(depth, 0.0) + 2.6 * smoothstep(7.0, 55.0, s + big * 14.0 - 7.0) + 9.0 * smoothstep(45.0, 260.0, s + big * 60.0);
		dz = mix(dz, max(depth, 0.0), land);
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
		vec3 tr = exp(-dz * (1.0 / ry + 0.9) * mix(vec3(0.80, 0.50, 0.48), vec3(1.5, 1.5, 2.1), land));
		vec3 hz = body;                                     // brassée : elle cache le fond en un pas
		hz = mix(hz, vec3(0.105, 0.118, 0.075) * light, 0.86 * land);
		body = bed * tr + hz * (1.0 - tr);
		// Crête mince à contre-jour : la lumière la traverse.
		body += vec3(0.05, 0.33, 0.26) * sun_col * v_crest * v_crest * (0.10 + 0.5 * pow(max(dot(v, sun_dir), 0.0), 3.0));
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
	if (!lq) {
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
	float band = r0.x * (1.0 - smoothstep(18.0, 40.0, s)) * (0.55 + 0.45 * lace)
		+ r0.y * (lace * (0.4 + 0.6 * patch) + patch * 0.18) * (1.0 - smoothstep(0.1, 0.6, depth) * 0.35);
	band *= 1.0 - 0.94 * land;                          // plage inondée : pas de rouleaux
	// Tsunami : derrière la grande vague, l'eau est couverte d'écume brassée, qui se troue puis se défait en réseaux
	// étirés par le courant ; le bourrelet du front reste blanc.
	float surge = 0.0;
	float relief = 1.0;                                 // creux de l'écume brassée
	// Front blanc de chaque rang : il se dresse, donc, vu de la plage, il cache l'eau derrière lui (sa largeur sur l'eau croît avec
	// sa hauteur sur la pente du regard) ; derrière, l'écume qui s'ouvre ; entre les rangs, l'eau laiteuse. Ni maillage ni image.
	float r_fa = 0.0, r_tr = 0.0, r_mi = 0.0, r_re = 1.0;
	if (!lq && land < 0.99) {
		vec3 k = rangs(s, p.x, t);
		float fs = max(abs(dFdx(s)), abs(dFdy(s))), u = k.x * k.y, off = smoothstep(3.0, 34.0, s);
		float hg = mix(0.22, 1.25, off) * (1.0 - 0.62 * smoothstep(170.0, 460.0, s)) * (0.2 + 1.35 * vn2(vec2(p.x * 0.05 + k.y * 2.0, t * 0.06)))
			* (0.7 + 0.8 * vn2(vec2(p.x * 0.4, k.y * 3.0 + t * 0.4))) * (0.6 + 0.8 * vn2(vec2(p.x * 1.5, k.y * 9.0 + t * 1.1)));
		float br = k.z * (1.0 - 0.88 * smoothstep(100.0, 290.0, s));
		float w = min((0.5 + hg) * mix(0.6, 1.5, off) + hg * max(-v.z, 0.0) / max(-v.y, 0.012), 0.46 * k.y) * br;
		float ft = smoothstep(0.0, fs * 1.3 + 0.12, u), far = smoothstep(0.3, 0.9, fs / k.y);
		r_fa = ft * (1.0 - smoothstep(w * 0.9, w + 0.1 + fs * 0.8, u)) * smoothstep(0.08, 0.3, br);
		r_fa = mix(r_fa, min(w / k.y, 1.0) * 0.8, far);
		float y = clamp(u / max(w, 0.05), 0.0, 1.0);
		r_tr = step(w * 0.7, u) * exp(-max(u - w, 0.0) / (k.y * 0.3)) * br * ft * smoothstep(1.0, 12.0, s) * (1.0 - 0.6 * far);
		r_mi = (0.06 + 0.62 * smoothstep(0.36, 0.78, vn2(p * vec2(0.05, 0.11) + vec2(t * 0.02, t * 0.05)))) * smoothstep(1.0, 14.0, s) * (1.0 - smoothstep(110.0, 330.0, s + big * 80.0));
		float yy = y * hg * 2.4;
		r_re = mix(0.62, 1.0, smoothstep(0.0, 0.8, y)) * (0.62 + 0.34 * vn2(vec2(p.x * 1.7, yy * 1.6 - t * 1.4)) + 0.34 * vn2(vec2(p.x * 4.7 + 3.0, yy * 3.7 - t * 2.2)));
		// Tronçon qui ne déferle pas : la face sombre de la houle.
		col *= 1.0 - 0.42 * (1.0 - smoothstep(0.1, 0.4, br)) * ft * (1.0 - smoothstep(0.02, 0.4, k.x)) * off * (1.0 - far);
		float du = (1.0 - 0.9 * tsu_f * smoothstep(-6.0, 4.0, s - tsu.z)) * (1.0 - land);        // la grande vague les efface
		r_fa *= du;
		r_tr *= du;
		r_mi *= du;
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
			vec2 e = eau_ecume(pw + vec2(t * 0.05, t * 0.12), c);
			e.x = mix(e.x, c * 0.55, smoothstep(0.12, 0.7, fp));      // plus fin qu'un pixel : sa moyenne, sans scintiller
			edge = max(e.x, r_fa * (0.84 + 0.3 * e.y));
			relief = mix(0.66 + 0.62 * e.y, r_re * (0.8 + 0.4 * e.y), r_fa);
		}
	}
	float q = s - tsu.z;                                // m derrière le front
	if (tsu_f > 0.0 && tsu.z < 60.0 && q > -8.0 && q < 180.0) {
		vec2 fl = mix(vec2(0.0, 1.0), normalize(v_fl.zw + vec2(0.0, 0.001)), land);
		vec2 pf = vec2(dot(p, vec2(fl.y, -fl.x)), dot(p, fl) * 0.55 - t * 1.1);
		pf += (vec2(vn2(p * 0.35 + t * 0.12), vn2(p * 0.35 + vec2(7.0, -t * 0.10))) - 0.5) * 3.4;
		float age = exp(-max(q, 0.0) / 40.0);           // l'écume se troue en s'éloignant du front
		float cv = vn2(pf * 0.20) * 0.50 + vn2(pf * 0.55 + 4.0) * 0.32 + vn2(pf * 1.6 + 8.0) * 0.18;
		float sheet = smoothstep(0.0, 0.20, cv - mix(0.56, 0.20, age));
		// Réseau aux mailles déformées et aux fils inégaux : ni carreaux, ni vitrail.
		vec2 pn = pw + (vec2(vn2(p * 0.95 + vec2(t * 0.16, 2.0)), vn2(p * 0.95 + vec2(6.0, -t * 0.14))) - 0.5) * 1.25;
		float w1 = eau ? 1.0 : (0.06 + 0.44 * age) * (0.45 + 1.1 * vn2(p * 0.8 + 6.0));
		vec2 eb = eau ? eau_ecume(pn * 0.9 + vec2(0.0, -t * 0.5), 0.42 + 0.4 * age) : vec2(0.0);
		float fo = eau ? eb.x : 1.0 - smoothstep(w1 * 0.25, w1 + aa + 0.05, cells(pn * 0.80 + vec2(0.0, -t * 0.45), t * 0.6) + (vn2(p * 4.0 - t * 0.5) - 0.5) * 0.16);
		if (!lq && !eau) {
			fo = max(fo, (1.0 - smoothstep(w1 * 0.3, w1 * 1.2 + aa * 2.0 + 0.05, cells(pn * 2.3 + vec2(3.0, -t * 0.8), t * 0.9) + (vn2(p * 8.0 + t * 0.4) - 0.5) * 0.2)) * 0.8);
			fo *= mix(0.55 + 0.65 * vn2(p * 13.0 + t * 0.4), 0.88, smoothstep(12.0, 40.0, dc));
		}
		fo = fo * (0.14 + 0.86 * sheet);
		// Bourrelet de la nappe : écume épaisse, creusée, déchirée vers l'arrière.
		float bub = vn2(pf * 1.1 + 2.0) * 0.6 + vn2(p * 3.1 - t * 0.7) * 0.4;
		float bore = v_tsu * smoothstep(0.0, 0.25, tsu.w);
		relief = mix(1.0, 0.66 + 0.42 * smoothstep(0.22, 0.7, bub), max(bore, 0.5 * sheet));
		if (eau) {
			relief *= mix(1.0, 0.62 + 0.7 * eb.y, max(bore, fo));      // bulles de l'écume épaisse
		}
		surge = tsu_f * (smoothstep(0.10, 0.62, bore + (bub - 0.5) * 0.7 * step(0.01, bore))
			+ smoothstep(-1.0, 1.0, q) * (1.0 - smoothstep(70.0, 180.0, q)) * fo * (1.0 - smoothstep(20.0, 60.0, tsu.z)));
	}
	float foam = clamp(edge + band + surge, 0.0, 1.0) * smoothstep(-0.003, 0.006, depth);
	col = mix(col, vec3(0.93, 0.95, 0.93) * (0.35 + 0.65 * light) * mix(vec3(0.62, 0.86, 0.90), vec3(1.0), relief) * min(relief + 0.12, 1.0), foam * 0.92);
	float al = clamp(smoothstep(0.0, 0.02, depth) * (0.22 + 0.78 * smoothstep(0.0, 0.42, depth)) + foam * 0.75, 0.0, 1.0);
	// Sable mouillé là où l'eau est passée ; il sèche à la fin du reflux.
	float wet = 0.34 * land * min(tsu_f * 2.5, 1.0) * smoothstep(-2.0, 2.0, -v_fl.y - tsu.z) * smoothstep(-0.12, 0.0, v_fl.x);
	if (wet > al) {
		col = mix(vec3(0.05, 0.036, 0.022) * light, col, al / wet);
		al = wet;
	}
	ALBEDO = df_out(col);
	ALPHA = al;
	if (brume_n > 0.0) {
		vec2 bq = cote_vers(v_w - CAMERA_POSITION_WORLD);
		FOG = cote_brume(bq, mix(0.3, 1.0, max(bq.x, 0.85 * smoothstep(1100.0, 3600.0, bq.y))));      // dos au soleil, la mer reste sombre et nette ; l'horizon fond
	}
}
