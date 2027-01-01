// Décor de Pacific Fury (scripts/arena/cote_decor.gd, maillages de tools/gen_cote_decor.py) : relief de la baie,
// roche, constructions, toiles, oyats. COLOR : couleur sRGB ; UV.x : prise au vent ; UV.y : matière
// (0 mat, 1 roche, 2 sable et sols, 3 feuillage, 4 toile, 5 banderole, 6 lampe, 7 métal, 8 falaise : roche aux strates
// calculées au pixel, 9 rocher de l'aire : rouge = ombrage, vert = rang du banc / 16, bleu = sable déposé ; 10 tuiles, 11 planches, 12 pierre et enduit : tools/cote_village.py).
// Mêmes formules que COTEG dans docs/index.html. Inclus par cote_decor.gdshader (une face) et
// cote_decor_ds.gdshader (deux faces : toiles et oyats).
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/cote_mer.gdshaderinc"

uniform sampler2D pub : source_color, filter_linear_mipmap, repeat_disable;     // banderoles (cote_pub.webp)
uniform vec2 wind = vec2(0.45, 0.893);       // vent du large
uniform float gust = 1.0;                    // force du vent (météo)
uniform vec3 gain = vec3(0.70, 0.67, 0.62);  // albédo (comme tint de ground_cote.gdshader) : les couleurs sont celles du plein jour
uniform bool hq = false;                     // Standard et au-delà : relief de la roche
uniform bool scan = false;                   // et, sur téléphone, à partir de High seulement : roche photographiée
uniform bool hq2 = false;                    // High et au-delà : seconde taille de la roche, strates calculées
uniform sampler2D roche : filter_linear_mipmap_anisotropic, repeat_enable;      // falaise1k.webp (tools/gen_falaise.py) : couleur / 3 fois la moyenne, relief dans l'alpha

#ifdef COTE_ARRACHE
uniform vec4 piece[100];                     // pièces arrachées par le tsunami : pivot, heure du front (s)
uniform float tsu_t = 0.0;                   // heure du tsunami (s)
#endif

varying vec3 v_col;
varying vec3 v_w;
varying flat float v_kind;
varying float v_cliff;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Relief de la roche : bancs en saillie d'épaisseur inégale (un tous les 90 cm, ondulés), puis grain.
float rock_h(vec3 p) {
	float s = p.y * 1.1 + vn2(p.xz * 0.11) * 3.0 + vn2(p.xz * 0.5 + p.y * 0.3) * 0.5;
	float f = fract(s);
	float th = 0.3 + 0.5 * hs2(vec2(floor(s), 3.0));
	float ledge = smoothstep(0.0, 0.1, f) * (1.0 - smoothstep(th, th + 0.14, f));
	return ledge * 0.5 + vn2(vec2(p.x + p.z * 0.7, p.y * 1.9 + p.z * 0.4) * 2.3) * 0.5;
}

// Falaise (matière 8, dalles fines à partir de High) : bancs calculés au pixel selon l'altitude (les couleurs de sommets
// s'étiraient sur les grandes facettes). cliff_y : altitude déformée, les bancs ondulent et leur épaisseur varie ;
// cliff_strata : teinte des bancs massifs (2,5 m), des bancs minces et des lamines, trait d'ombre au pied d'un banc,
// diaclases, coulures ; le relief vient de l'image. La couleur du sommet ne porte que la patine.
// Mêmes calculs que ctCy et ctSt dans docs/index.html.
float cliff_y(vec3 p) {
	float y = p.y + vn2(p.xz * 0.013) * 7.0 + vn2(p.xz * 0.08) * 1.1;
	return y + 1.5 * vn2(vec2(y * 0.31, 5.0));
}

float cliff_h(vec3 p, float md) {
	// Profil continu d'un banc à l'autre : une marche franche donnait un pixel de pente sur deux (pointillés).
	float yw = cliff_y(p), q = yw * 0.4, f = fract(q), m = yw * 1.7, j = floor(m);
	return smoothstep(0.0, 0.06, f) * (1.0 - smoothstep(0.93, 1.0, f)) * (0.6 + 0.4 * hs2(vec2(floor(q), 41.0)))
			+ (mix(hs2(vec2(j, 29.0)), hs2(vec2(j + 1.0, 29.0)), smoothstep(0.8, 1.0, m - j)) - 0.5) * 0.35 * md
			+ vn2(vec2(p.x + p.z * 0.7, p.y * 1.9 + p.z * 0.4) * 2.3) * 0.4;
}

vec3 cliff_strata(vec3 p, float d) {
	float yw = cliff_y(p), q = yw * 0.4, i = floor(q), f = q - i;
	float nr = 1.0 - smoothstep(30.0, 110.0, d), md = 1.0 - smoothstep(120.0, 300.0, d);
	float t = mix(hs2(vec2(i, 83.0)), hs2(vec2(i + 1.0, 83.0)), smoothstep(0.85, 1.0, f));
	t = clamp(0.5 + (t - 0.5) * 0.7 + (hs2(vec2(floor(yw * 1.7), 29.0)) - 0.5) * 0.3 * md + (hs2(vec2(floor(yw * 6.3), 17.0)) - 0.5) * 0.16 * nr, 0.0, 1.0);
	vec3 s = (t < 0.5 ? mix(vec3(0.5, 0.375, 0.29), vec3(0.7, 0.53, 0.375), t * 2.0) : mix(vec3(0.7, 0.53, 0.375), vec3(0.88, 0.735, 0.545), t * 2.0 - 1.0)) / vec3(0.66, 0.515, 0.375);
	s *= 1.0 - 0.2 * (1.0 - smoothstep(0.0, 0.07 + d * 0.002, f));
	s *= 1.0 - 0.24 * (1.0 - smoothstep(0.0, 0.03 + d * 0.0015, abs(vn2(vec2(dot(p.xz, vec2(0.07, 0.26)) + i * 5.7, p.y * 0.05)) - 0.5))) * step(0.45, hs2(vec2(i, 57.0))) * (1.0 - smoothstep(25.0, 75.0, d));
	float v = scan ? 0.95 + 0.1 * vn2(vec2(dot(p.xz, vec2(0.05, 0.18)), p.y * 0.09)) : 0.86 + 0.28 * vn2(vec2(dot(p.xz, vec2(0.25, 0.9)), p.y * 0.06));
	return pow(s * v, vec3(2.2));
}

// Rocher de l'aire (matière 9, High et au-delà) : bancs au pixel dans le pendage de chaque rocher (vert du sommet =
// rang du banc / 16). bloc_h : profil d'un banc pour la normale ; bloc_g : grain ; bloc_col : teinte des bancs et de
// leurs lamines, ombre au pied d'un banc, patine. Mêmes calculs que ctBh, ctBg et ctBc dans docs/index.html.
float bloc_h(float q) {
	float i = floor(q), f = q - i;
	return smoothstep(0.0, 0.08, f) * (1.0 - smoothstep(0.9, 1.0, f)) * (0.5 + 0.5 * hs2(vec2(i, 41.0)));
}

float bloc_g(vec3 p) {
	return vn2(vec2(p.x + p.z * 0.7, p.y * 1.9 + p.z * 0.4) * 2.3) * 0.4 + vn2(p.xz * 6.0 + p.y * 4.0) * 0.15;
}

vec3 bloc_col(float q, vec3 p, float d) {
	float i = floor(q), f = q - i, nr = 1.0 - smoothstep(25.0, 90.0, d), m = q * 3.0, j = floor(m), l = q * 13.0, e = floor(l);
	float t = clamp(0.5 + (mix(hs2(vec2(i, 71.0)), hs2(vec2(i + 1.0, 71.0)), smoothstep(0.88, 1.0, f)) - 0.5) * 0.6
			+ (mix(hs2(vec2(j, 13.0)), hs2(vec2(j + 1.0, 13.0)), smoothstep(0.8, 1.0, m - j)) - 0.5) * 0.5
			+ (mix(hs2(vec2(e, 7.0)), hs2(vec2(e + 1.0, 7.0)), smoothstep(0.6, 1.0, l - e)) - 0.5) * 0.2 * nr, 0.0, 1.0);
	vec3 s = t < 0.5 ? mix(vec3(0.5, 0.375, 0.29), vec3(0.7, 0.53, 0.375), t * 2.0) : mix(vec3(0.7, 0.53, 0.375), vec3(0.88, 0.735, 0.545), t * 2.0 - 1.0);
	s *= 1.0 - 0.22 * (1.0 - smoothstep(0.0, 0.06, f));
	return pow(s * (0.84 + 0.3 * vn2(vec2(p.x + p.z * 0.7, p.y * 1.9 + p.z * 0.4) * 1.3)), vec3(2.2));
}

// Roche photographiée, lue sur les deux plans debout (n : normale dans le monde, t : côté du carreau en m). Le v suit la
// pente : pas d'étirement sur les éboulis. Mêmes calculs que ctTx, ctTc et ctDh dans docs/index.html.
vec4 roche_lue(vec3 p, vec3 n, float t) {
	vec2 w = n.xz * n.xz + 0.001;
	w *= w;
	w /= w.x + w.y;
	vec2 o = p.xz * clamp(n.xz * 4.0, -1.0, 1.0) * 0.7 - p.y;
	return texture(roche, vec2(p.z, o.x) / t) * w.x + texture(roche, vec2(p.x, o.y) / t + vec2(0.37, -0.37)) * w.y;
}
vec3 roche_col(vec4 t) { return pow(t.rgb, vec3(2.2)) * 3.0; }

// Normale penchée par la hauteur h (m). Pente bornée : la hauteur saute d'une facette à l'autre.
vec3 roche_n(vec3 n, vec3 sx, vec3 sy, vec2 dh, float k) {
	vec2 l = vec2(length(sx), length(sy)) + 0.001, g = dh / l;
	g /= 1.0 + abs(g) * 1.7;
	dh = g * l;
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float det = dot(sx, r1);
	return normalize(abs(det) * n - sign(det) * (dh.x * r1 + dh.y * r2) * k);
}

void vertex() {
	v_cliff = UV.y > 7.5 && UV.y < 8.5 ? 1.0 : 0.0;
	v_kind = v_cliff > 0.5 ? 1.0 : UV.y;
#ifdef COTE_ARRACHE
	// Ce que le tsunami arrache : UV.x = numéro de la pièce, piece = son pivot et l'heure du front. Elle bascule dans le sens du
	// flot, tourne, dérive vers les terres et s'enfonce. Même calcul que uPv dans docs/index.html.
	int id = int(UV.x * 255.0 + 0.5);
	if (id > 0) {
		vec4 pv = piece[id];
		float k = tsu_t - pv.w;
		if (k > 0.0) {
			float r1 = fract(float(id) * 0.618), r2 = fract(float(id) * 0.377);
			float s = smoothstep(0.0, 3.5, k), a = (0.3 + 0.9 * r1) * s, b = (r2 - 0.5) * 1.8 * s;
			mat3 m = mat3(vec3(cos(b), 0.0, -sin(b)), vec3(0.0, 1.0, 0.0), vec3(sin(b), 0.0, cos(b)))
				* mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, cos(a), sin(a)), vec3(0.0, -sin(a), cos(a)));
			VERTEX = k > 7.0 ? vec3(pv.x, -60.0, pv.z) : pv.xyz + m * (VERTEX - pv.xyz)
				+ vec3((r2 - 0.5) * 10.0 * s, 1.1 * smoothstep(0.0, 0.6, k) - 19.0 * smoothstep(1.2, 7.0, k), 26.0 * (1.0 - exp(-k * 0.45)));
			NORMAL = m * NORMAL;
		}
	}
	vec3 p = VERTEX;
#else
	float k = UV.x;
	vec3 p = VERTEX;
	if (k > 0.0) {
		// Rafales : une onde lente qui traverse la baie dans le sens du vent, puis le frémissement propre à chaque brin.
		float g = 0.55 + 0.45 * sin(dot(p.xz, wind) * 0.09 - TIME * 1.3 + sin(p.x * 0.031) * 2.0);
		float ph = p.x * 0.9 + p.z * 0.6;
		if (UV.y > 3.5) {
			// Toile : l'onde court de la hampe vers le bord de fuite.
			float a = sin(TIME * 7.0 - k * 6.5 + ph) * 0.16 + sin(TIME * 11.3 - k * 11.0 + ph * 1.7) * 0.05;
			VERTEX.xz += vec2(-wind.y, wind.x) * a * k * gust;
			VERTEX.y += sin(TIME * 5.1 - k * 5.0 + ph) * 0.05 * k * gust;
		} else {
			VERTEX.xz += wind * k * gust * (0.24 + 0.16 * g) + vec2(sin(TIME * 2.3 + ph), cos(TIME * 1.9 + ph * 1.3)) * k * 0.035 * gust;
			VERTEX.y -= k * k * 0.05 * g * gust;
		}
	}
#endif
	v_col = COLOR.rgb;
	v_w = p;
}

void fragment() {
	vec3 c = pow(v_col, vec3(2.2));
	float rough = 0.9, metal = 0.0, spec = 0.3;
	if (v_kind < 0.5) {
		rough = 0.82;
	} else if (v_kind < 1.5) {
		float d = length(v_w - CAMERA_POSITION_WORLD);
		if (scan) {
			// Roche photographiée à deux tailles ; sur la falaise, les strates calculées gardent les teintes des bancs.
			vec3 wn = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
			vec3 wo = vec3(0.0, vn2(v_w.xz * 0.055) * 6.0, 0.0);      // bancs ondulés : le carreau ne se lit pas de loin
			vec4 t = roche_lue(v_w + wo, wn, 11.0);
			float h = t.a * 0.8;
			c *= mix(vec3(1.0), roche_col(t), 0.9 * (1.0 - 0.62 * smoothstep(35.0, 130.0, d)));
			if (hq2) {
				t = roche_lue(v_w + wo + 17.0, wn, 37.0);
				h += t.a * 2.2;
				c *= mix(vec3(1.0), roche_col(t), 0.75);
				if (v_cliff > 0.001) {
					c *= mix(vec3(1.0), cliff_strata(v_w, d), smoothstep(0.5, 0.95, v_cliff) * 0.8);
				}
			}
			vec2 dh = vec2(dFdx(h), dFdy(h));
			vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
			NORMAL = roche_n(normalize(NORMAL), sx, sy, dh, 1.0 - smoothstep(25.0, 190.0, d));
		} else {
			// Roche : strates et grain, fondus au loin (ils passeraient sous le pixel).
			float fd = 1.0 - smoothstep(70.0, 260.0, d);
			bool cf = v_cliff > 0.001;      // triangle de roche qui touche la falaise : relief des bancs partout (la teinte, elle, se fond)
			float md = 1.0 - smoothstep(120.0, 300.0, d);
			float h0 = cf ? cliff_h(v_w, md) : rock_h(v_w);
			c *= mix(1.0, 0.82 + 0.34 * h0, fd);
			if (cf) {
				c *= mix(vec3(1.0), cliff_strata(v_w, d), smoothstep(0.5, 0.95, v_cliff));
			}
			if (hq && fd > 0.0) {
				// Relief : pente de rock_h (des bancs de la falaise : cliff_h) entre pixels voisins, appliquée à la normale (vue).
				vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
				float hx = (cf ? cliff_h(v_w + dFdx(v_w), md) : rock_h(v_w + dFdx(v_w))) - h0, hy = (cf ? cliff_h(v_w + dFdy(v_w), md) : rock_h(v_w + dFdy(v_w))) - h0;
				vec3 nn = normalize(NORMAL);
				vec3 r1 = cross(sy, nn), r2 = cross(nn, sx);
				float det = dot(sx, r1);
				NORMAL = normalize(abs(det) * nn - sign(det) * (hx * r1 + hy * r2) * (cf ? 0.25 : 0.12) * fd);
			}
		}
		rough = 0.95;
		spec = 0.2;
	} else if (v_kind < 2.5) {
		// Sable et sols : nuages de teinte, grain près de la caméra ; au bord de l'eau, sable humide puis nappe
		// qui se retire (comme ground_cote.gdshader, dont ce sable prolonge la plage).
		float d = length(v_w - CAMERA_POSITION_WORLD);
		c *= 0.93 + 0.14 * vn2(v_w.xz * 0.23) + (vn2(v_w.xz * 7.0) - 0.5) * 0.12 * (1.0 - smoothstep(20.0, 70.0, d));
		float damp = 1.0 - smoothstep(0.03, 0.34, v_w.y);
		float film = 1.0 - smoothstep(0.0, 0.085, v_w.y - sea_level(v_w.x, TIME));
		c *= mix(vec3(1.0), vec3(0.80, 0.78, 0.75), damp) * mix(vec3(1.0), vec3(0.86, 0.89, 0.91), film);
		rough = mix(mix(1.0, 0.7, damp * 0.75), 0.45, film);
		spec = mix(0.08, 0.2, max(damp * 0.6, film));
	} else if (v_kind < 3.5) {
		rough = 0.92;
		spec = 0.07;
#ifdef COTE_DS
		if (hq) {
			// Oyats : éclairés d'en haut et par le soleil bas sur leurs deux faces (un brin vu de dos virait au noir).
			NORMAL = normalize((VIEW_MATRIX * vec4(-0.528, 0.813, -0.246, 0.0)).xyz);
		}
#endif
	} else if (v_kind < 4.5) {
		rough = 0.75;
	} else if (v_kind < 5.5) {
		c = df_in(texture(pub, v_col.rg).rgb) * (0.5 + v_col.b);
		rough = 0.7;
	} else if (v_kind < 6.5) {
		rough = 0.4;
	} else if (v_kind < 8.0) {
		rough = 0.42;
		metal = 0.6;
		spec = 0.5;
	} else if (v_kind > 9.5) {
		// Front de mer (tools/cote_village.py) : 10 tuiles, 11 planches ensablées, 12 pierre et enduit ; le motif se fond avant de
		// passer sous le pixel.
		vec3 wn = normalize(cross(dFdx(v_w), dFdy(v_w)));
		vec2 hd = wn.xz / max(length(wn.xz), 0.001);
		float u = dot(v_w.xz, vec2(hd.y, -hd.x)), px = max(length(dFdx(v_w)), length(dFdy(v_w)));
		if (v_kind < 10.5) {
			vec2 q = vec2(u / 0.24, v_w.y / max(length(wn.xz), 0.2) / 0.36), f = fract(q);
			float r = hs2(floor(q)), e = 1.0 - smoothstep(0.05, 0.2, px);
			c *= mix(vec3(0.9), (0.5 + 0.5 * smoothstep(0.0, 0.16, f.y)) * (0.66 + 0.44 * sin(f.x * 3.1416)) * (0.78 + 0.4 * r)
				* mix(vec3(1.0), vec3(1.12, 1.0, 0.86), step(0.8, r)), e) * (0.8 + 0.36 * vn2(v_w.xz * 0.5 + v_w.y));
			rough = 0.78;
		} else if (v_kind < 11.5) {
			bool tp = abs(wn.y) > 0.5;
			float q = (tp ? v_w.z : u) / 0.145, e = 1.0 - smoothstep(0.03, 0.12, px);
			float j = hs2(vec2(floor(q), floor((tp ? v_w.x : v_w.y) / 3.1 + hs2(vec2(floor(q), 3.0)) * 3.0)));
			c *= mix(1.0, (0.5 + 0.5 * smoothstep(0.0, 0.09, fract(q))) * (0.74 + 0.46 * j), e);
			if (tp) {
				c = mix(c, vec3(0.60, 0.51, 0.38) * pow(v_col.r / 0.62, 2.2), 0.7 * smoothstep(0.48, 0.72, vn2(v_w.xz * vec2(0.16, 0.1)) * 0.7 + vn2(v_w.xz * 0.9) * 0.3));
			}
			rough = 0.85;
		} else {
			c *= 0.82 + 0.2 * vn2(vec2(u * 0.5, v_w.y * 0.4)) + 0.12 * vn2(vec2(u * 3.1, v_w.y * 0.3)) + 0.1 * (vn2(vec2(u * 9.0, v_w.y * 9.0)) - 0.5) * (1.0 - smoothstep(0.04, 0.15, px));
			rough = 0.88;
		}
		spec = 0.08;
	} else {
		// Rocher de l'aire : ses bancs, puis le sable que le vent a laissé sur les replats et au pied.
		float d = length(v_w - CAMERA_POSITION_WORLD);
		float g = vn2(v_w.xz * 3.1 + v_w.y * 1.7);
		float sd = smoothstep(0.42, 0.6, v_col.b + (g - 0.5) * 0.4);
		float q = v_col.g * 16.0;
		c = mix(bloc_col(q, v_w, d) * pow(v_col.r, 2.2), vec3(0.49, 0.35, 0.18) * (0.85 + 0.3 * g), sd);
		float fd = 1.0 - smoothstep(40.0, 140.0, d);
		vec2 dh = vec2(0.0);
		if (scan) {
			vec4 t = roche_lue(v_w, normalize(mat3(INV_VIEW_MATRIX) * NORMAL), 4.5);
			c *= mix(vec3(1.0), roche_col(t), 0.85 * (1.0 - sd));
			dh = vec2(dFdx(t.a), dFdy(t.a)) * 0.3;
		}
		if (hq && fd > 0.0) {
			vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX), wx = dFdx(v_w), wy = dFdy(v_w);
			float h0 = bloc_h(q) + bloc_g(v_w);
			float hx = bloc_h(q + dFdx(q)) + bloc_g(v_w + wx) - h0, hy = bloc_h(q + dFdy(q)) + bloc_g(v_w + wy) - h0;
			vec2 l = vec2(length(sx), length(sy)) + 0.001;
			dh /= l + abs(dh) * 1.7;
			dh = dh * l + vec2(hx, hy) * 0.1;
			vec3 nn = normalize(NORMAL);
			vec3 r1 = cross(sy, nn), r2 = cross(nn, sx);
			float det = dot(sx, r1);
			NORMAL = normalize(abs(det) * nn - sign(det) * (dh.x * r1 + dh.y * r2) * fd * (1.0 - sd));
		}
		rough = 0.95;
		spec = 0.2;
	}
	ALBEDO = df_out(c * (v_kind > 4.5 && v_kind < 6.5 ? vec3(1.0) : gain));
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
	if (brume_n > 0.0) {
		FOG = cote_brume(cote_vers(v_w - CAMERA_POSITION_WORLD), 1.0);
	}
}
