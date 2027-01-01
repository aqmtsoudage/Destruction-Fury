// Décor de Pacific Fury (scripts/arena/cote_decor.gd, maillages de tools/gen_cote_decor.py) : relief de la côte,
// constructions, ville, pinède, base militaire, toiles, oyats. COLOR : couleur sRGB ; UV.x : prise au vent ; UV.y : matière
// (0 mat, 2 sable et sols, 3 feuillage, 4 toile, 5 banderole et panneaux, 6 lampe, 7 métal ; 10 tuiles, 11 planches, 12 pierre et
// enduit : tools/cote_village.py ; 13 façades, UV.x le long du mur, 14 pinède, 15 sol peint de la ville : tools/cote_ville.py).
// Mêmes formules que COTEG dans docs/index.html. Inclus par cote_decor.gdshader (une face) et
// cote_decor_ds.gdshader (deux faces : toiles et oyats).
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/cote_mer.gdshaderinc"

uniform sampler2D pub : source_color, filter_linear_mipmap, repeat_disable;     // banderoles (cote_pub.webp)
uniform vec2 wind = vec2(0.45, 0.893);       // vent du large
uniform float gust = 1.0;                    // force du vent (météo)
uniform vec3 gain = vec3(0.70, 0.67, 0.62);  // albédo (comme tint de ground_cote.gdshader) : les couleurs sont celles du plein jour
uniform bool hq = false;                     // Standard et au-delà : oyats éclairés d'en haut
uniform sampler2D ville : source_color, filter_linear_mipmap_anisotropic, repeat_disable;     // sol peint de la ville (cote_ville.webp)

#ifdef COTE_ARRACHE
uniform vec4 piece[120];                     // pièces arrachées par le tsunami : pivot, heure du front (s)
uniform float tsu_t = 0.0;                   // heure du tsunami (s)
#endif

varying vec3 v_col;
varying vec3 v_w;
varying flat float v_kind;
varying float v_u;                            // façades : place le long du mur (0 à 1)

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	v_u = UV.x;
	v_kind = UV.y;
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
	float k = UV.y < 12.5 ? UV.x : 0.0;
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
	} else if (v_kind > 14.5) {
		c = df_in(texture(ville, v_col.rg).rgb) * (0.9 + 0.2 * vn2(v_w.xz * 1.7));
		spec = 0.07;
	} else if (v_kind > 13.5) {
		// Pinède vue de haut et de loin : houppiers de 6 m environ, creux sombres.
		float px = max(length(dFdx(v_w.xz)), length(dFdy(v_w.xz))) + 0.0001, e = 1.0 - smoothstep(1.2, 4.5, px);
		float n = vn2(v_w.xz * 0.17 + v_w.y * 0.05) * 0.6 + vn2(v_w.xz * 0.43 + 9.0) * 0.4;
		c *= mix(0.72, 0.28 + 1.05 * smoothstep(0.2, 0.8, n), e) * (0.82 + 0.36 * vn2(v_w.xz * 0.013));
		rough = 0.95;
		spec = 0.03;
	} else if (v_kind > 12.5) {
		// Façades : étages de 2,9 m depuis le sol de la ville (12,6 m), travées d'environ 3 m, tout au pixel : vitres, volets d'une
		// couleur par maison, portes ; v_u va de 0 à 1 le long du mur.
		vec3 wx = dFdx(v_w), wy = dFdy(v_w);
		float px = max(length(wx), length(wy)), y = (v_w.y - 12.6) / 2.9, e = 1.0 - smoothstep(0.25, 0.9, px);
#ifdef COTE_ARRACHE
		float L = 3.1, a = dot(v_w.xz, normalize(cross(wx, wy)).zx * vec2(1.0, -1.0) + 0.0001) / 3.1;
#else
		float L = length(vec2(length(wx.xz), length(wy.xz))) / max(length(vec2(dFdx(v_u), dFdy(v_u))), 0.00001);
		float n = max(1.0, floor(L / 3.1)), a = v_u * n;
		L /= n;
#endif
		vec2 id = vec2(floor(a), floor(y)), f = vec2((fract(a) - 0.5) * L, fract(y) * 2.9);
		float r = hs2(id + floor(v_w.xz * 0.02) * 7.0), h = hs2(floor(v_w.xz / 23.0) + 3.0), dr = step(r, 0.16) * step(y, 1.0);
		float w = dr > 0.5 ? 0.5 : 0.55, y0 = dr > 0.5 ? 0.0 : 0.95;
		c *= (0.86 + 0.2 * vn2(vec2(dot(v_w.xz, vec2(0.7)), v_w.y) * 0.6)) * mix(0.8, 1.0, smoothstep(0.0, 0.5, v_w.y - 12.6));
		if (r < 0.86 && y >= 0.0) {
			float q = px * 0.7, hz = smoothstep(y0 - q, y0 + q, f.y) * (1.0 - smoothstep(2.15 - q, 2.15 + q, f.y));
			float in1 = (1.0 - smoothstep(w - q, w + q, abs(f.x))) * hz, in2 = (1.0 - smoothstep(w + 0.5 - q, w + 0.5 + q, abs(f.x))) * hz * (1.0 - dr);
			vec3 vo = h < 0.3 ? vec3(0.33, 0.07, 0.05) : h < 0.5 ? vec3(0.05, 0.15, 0.1) : h < 0.72 ? vec3(0.09, 0.2, 0.33) : vec3(0.6, 0.57, 0.5);
			c = mix(c, vo, in2 * e);
			c = mix(c, dr > 0.5 ? vo * 0.8 : vec3(0.03, 0.045, 0.06), in1 * e);
			rough = mix(0.88, 0.35, in1 * e * (1.0 - dr));
		}
		c *= mix(0.84, 1.0, e);
		spec = 0.1;
	} else {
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
	}
	ALBEDO = df_out(c * (v_kind > 4.5 && v_kind < 6.5 ? vec3(1.0) : gain));
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
	if (brume_n > 0.0) {
		FOG = cote_brume(cote_vers(v_w - CAMERA_POSITION_WORLD), 1.0);
	}
}
