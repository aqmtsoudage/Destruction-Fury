// Océan de Pacific Fury (scripts/arena/cote_decor.gd) : une seule nappe, sans simulation ni collision. Houle et
// rouleaux qui déferlent en fines bandes d'écume sur le rivage, eau transparente au bord puis turquoise puis bleu
// profond, reflet du ciel affiché (photos de Weather) et scintillement sous le soleil bas.
// La profondeur vient de la carte des hauteurs de l'aire : l'écume suit le vrai bord de l'eau.
// Low (lq) : une octave de vagues, pas de scintillement. Même calcul que COTEW (docs/index.html).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/cote_mer.gdshaderinc"

uniform bool lq = false;
uniform vec3 sun_dir = vec3(-0.879, 0.242, -0.410);    // vers le soleil
uniform vec3 sun_col = vec3(1.0, 0.72, 0.42);          // lumière du soleil (0 la nuit et sous la pluie)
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

// Rouleaux : s m au large, a le long du rivage. Renvoie (crête 0 à 1, traîne d'écume derrière elle).
vec2 roller(float s, float a, float t) {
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
	vec2 ts = tsu_at(s, p.x);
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
	vec2 sl = vec2(0.0);
	sl += vec2(0.23, -0.97) * cos(dot(p, vec2(0.23, -0.97)) * 0.42 + t * 1.25) * 0.050;
	if (!lq) {
		sl += vec2(-0.5, -0.87) * cos(dot(p, vec2(-0.5, -0.87)) * 0.83 + t * 1.9 + 1.7) * 0.036;
		sl += vec2(0.85, -0.52) * cos(dot(p, vec2(0.85, -0.52)) * 1.9 + t * 2.7 + 4.0) * 0.024;
		float fr = 1.0 - smoothstep(30.0, 140.0, dc);
		float n0 = vn2(p * 2.3 + vec2(t * 0.6, -t * 0.45));
		sl += vec2(n0 - vn2(p * 2.3 + vec2(t * 0.6 + 0.35, -t * 0.45)), n0 - vn2(p * 2.3 + vec2(t * 0.6, -t * 0.45 + 0.35))) * 0.22 * fr;
	}
	sl *= smoothstep(0.0, 0.25, depth) * (0.4 + 0.6 * smoothstep(2.0, 30.0, s));
	vec2 r0 = roller(s, p.x, t);
	sl.y += (v_crest - 0.5) * v_crest * 0.5;
	// Tsunami : la face de la vague prend sa pente (elle regarde la plage : moins de reflet, plus de couleur d'eau).
	if (tsu.w + abs(tsu.y - tsu.x) > 0.001) {
		sl.y -= (tsu_at(s + 0.5, p.x).x - tsu_at(s - 0.5, p.x).x) * (1.0 - land);
		sl += normalize(v_fl.zw + vec2(0.0, 0.001)) * (tsu_land(v_fl.x, v_fl.y + 0.5).x - tsu_land(v_fl.x, v_fl.y - 0.5).x) * land;
	}
	vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y));
	// ---- couleur de l'eau : transparente au bord, turquoise, puis bleu profond ; taches plus claires des hauts-fonds
	float big = vn2(p * 0.011 + 3.0) * 0.6 + vn2(p * 0.037 - 1.0) * 0.4;
	vec3 body = mix(vec3(0.085, 0.47, 0.44), vec3(0.020, 0.265, 0.38), smoothstep(5.0, 55.0, s + big * 26.0));
	body = mix(body, vec3(0.006, 0.075, 0.20), smoothstep(60.0, 520.0, s + big * 170.0));
	// Tsunami : la face d'une haute vague est sombre et profonde (tall : crête de plus de 1,5 m).
	float tall = tsu_f * smoothstep(0.3, 1.5, tsu.w);
	body = mix(body, vec3(0.010, 0.15, 0.21), 0.75 * tall * smoothstep(0.08, 0.6, v_tsu));
	// Sur la plage, l'eau brassée se charge de sable.
	body = mix(body, vec3(0.13, 0.30, 0.25), 0.55 * land);
	body *= light;
	// ---- reflet du ciel et soleil sur l'eau
	vec3 rd = reflect(v, n);
	rd.y = max(rd.y, 0.02);
	// Reflet plafonné : à contre-jour, l'eau garde sa couleur au lieu de devenir un miroir blanc.
	float fres = min(0.03 + 0.97 * pow(1.0 - clamp(dot(-v, n), 0.0, 1.0), 5.0), 0.62);
	vec3 sky = df_sky_linear(normalize(rd), df_sky.w);
	vec3 col = mix(body, sky, fres);
	if (!lq) {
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
	if (!lq && dc < 60.0) {
		// De près : fils qui ondulent et se rompent (sinon le pavage se lit comme un vitrail).
		pw += (vec2(vn2(p * 2.6 + vec2(1.0, t * 0.11)), vn2(p * 2.6 + vec2(t * 0.09, 5.0))) - 0.5) * 0.42;
		brk = 0.3 + 0.7 * smoothstep(0.3, 0.62, vn2(p * 1.9 + vec2(-t * 0.07, 3.0)));
	}
	float wv = 0.5 + vn2(p * 0.9 + 2.0);
	float aa = min(dc * 0.0016, 0.3);
	float cov = 0.25 + 0.75 * smoothstep(0.38, 0.62, vn2(p * 0.16 + vec2(t * 0.03, t * 0.07) + 5.0));
	float lace = (1.0 - smoothstep(0.02 * wv, 0.085 * wv + aa * 0.85, cells(pw * 0.85 + vec2(t * 0.02, t * 0.05), t * 0.35))) / (1.0 + aa * 5.0);
	if (!lq && dc < 60.0) {
		float c2 = cells(pw * 2.7 + vec2(9.0 - t * 0.04, t * 0.07), t * 0.5);
		lace = max(lace, (1.0 - smoothstep(0.03 * wv, 0.13 * wv + aa * 2.7, c2)) * 0.7 * (1.0 - smoothstep(25.0, 60.0, dc)));
	}
	lace *= cov * brk;
	if (tsu_f > 0.0) {
		// Dans la vague du tsunami, l'eau brassée remplace la dentelle : filets couchés dans le sens de la course.
		float q = s - tsu.z;
		float ch = smoothstep(0.36, 0.7, vn2(vec2(p.x * 1.7, q * 0.7 - t * 1.3)) * 0.6 + vn2(p * 3.3 + vec2(t * 0.4, t * 0.9)) * 0.4);
		lace = mix(lace, ch * 0.8, 0.9 * tsu_f * smoothstep(-3.0, 0.0, q) * (1.0 - smoothstep(12.0, 40.0, q)));
	}
	float patch = smoothstep(0.42, 0.68, vn2(p * 0.55 + vec2(-t * 0.05, t * 0.21)));
	float edge = (1.0 - smoothstep(0.0, 0.03, depth)) + (1.0 - smoothstep(0.03, 0.22, depth)) * lace * (0.45 + 0.55 * patch);
	float band = r0.x * (1.0 - smoothstep(18.0, 40.0, s)) * (0.55 + 0.45 * lace)
		+ r0.y * (lace * (0.4 + 0.6 * patch) + patch * 0.18) * (1.0 - smoothstep(0.1, 0.6, depth) * 0.35);
	band *= 1.0 - land * (0.55 + 0.45 * smoothstep(0.35, 0.6, vn2(p * 0.06 + vec2(t * 0.05, 9.0))));      // plage inondée : quelques remous, pas de rouleaux
	// Tsunami : la haute vague porte une crête blanche et des filets d'écume sur sa face ; en courant sur le sable
	// elle n'est plus qu'écume, et la nappe bouillonne derrière le front.
	float surge = 0.0;
	if (tsu_f > 0.0) {
		float q = s - tsu.z;
		float nr = 1.0 - smoothstep(0.0, 40.0, tsu.z);          // 1 quand le front touche au rivage
		float cap = smoothstep(0.62, 0.95, v_tsu) + v_tsu * 0.35 * lace;
		float bore = v_tsu * (0.55 + 0.45 * lace) * smoothstep(0.0, 0.25, tsu.w + 0.25 * nr);
		surge = tsu_f * (mix(bore, cap, smoothstep(0.3, 1.5, tsu.w))
			+ step(0.0, q) * (1.0 - smoothstep(0.0, 26.0, q)) * (0.25 + 0.5 * lace) * nr);
	}
	float foam = clamp(edge + band + surge, 0.0, 1.0) * smoothstep(-0.003, 0.006, depth);
	foam *= 1.0 - smoothstep(260.0, 520.0, abs(p.x));          // au loin, l'écume est peinte sur le rivage
	col = mix(col, vec3(0.93, 0.95, 0.93) * (0.35 + 0.65 * light), foam * 0.92);
	float al = clamp(smoothstep(0.0, 0.02, depth) * (0.22 + 0.78 * smoothstep(0.0, 0.42, depth)) + foam * 0.75, 0.0, 1.0);
	// Sable mouillé là où l'eau est passée ; il sèche à la fin du reflux.
	float wet = 0.34 * land * min(tsu_f * 2.5, 1.0) * smoothstep(-2.0, 2.0, -v_fl.y - tsu.z) * smoothstep(-0.12, 0.0, v_fl.x);
	if (wet > al) {
		col = mix(vec3(0.05, 0.036, 0.022) * light, col, al / wet);
		al = wet;
	}
	ALBEDO = df_out(col);
	ALPHA = al;
}
