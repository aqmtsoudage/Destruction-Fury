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
uniform sampler2D ville : source_color, filter_linear_mipmap_anisotropic, repeat_disable;     // sol peint de la ville (cote_ville.webp)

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

//<SABLE
// Sable autour de l'arène : trois tailles de mottes, grains près de la caméra, plaques de sable nu dans l'herbe rase, rides de vent.
// Images du sol de l'aire (inc/sable_grain.gdshaderinc), aucune de plus ; sans elles (Low, textures « Simples », téléphone en
// Standard) : plaques et rides seules. c : couleur linéaire ; d : distance ; sec : 0 sur le sable mouillé. Rend la pente (x, z).
// Mêmes formules que CTSAB dans docs/index.html.
uniform sampler2D mottes_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D grains_tex : filter_linear_mipmap, repeat_enable;
uniform bool grains = false;
uniform bool leger = false;                    // téléphone : mottes à moins de 45 m, ni grains ni rides

vec3 lu(sampler2D t, vec2 u, float l) { return textureLod(t, vec2(u.x, -u.y), l).rgb; }
vec2 sable_decor(inout vec3 c, vec2 p, float d, float sec) {
	float lo = log2(max(length(dFdx(p)), length(dFdy(p))) * 0.7 * float(textureSize(mottes_tex, 0).x) + 0.0001);
	vec3 q = sqrt(max(c, vec3(0.0)));
	float rg = q.r - q.g, sa = clamp(rg * 14.0, 0.0, 1.0), ga = clamp(rg * -14.0, 0.0, 1.0), K = clamp((q.r - q.b) * 8.0 - 0.3, 0.0, 1.0) * clamp(2.7 - rg * 14.0, 0.0, 1.0) * (1.0 - 0.65 * ga) * sec;
	if (K < 0.01) {
		return vec2(0.0);
	}
	vec2 sl = vec2(0.0);
	float m, n1, n2, h, hb;
	if (grains) {
		mat2 R1 = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));
		vec3 b = lu(mottes_tex, R1 * p * 0.115 + 0.37, lo - 3.12);
		float s1 = sin(p.x * 0.061 + p.y * 0.023), s2 = sin(p.y * 0.053 - p.x * 0.031 + 2.0 * s1);
		hb = b.z - 0.434;
		h = hb * 0.3;
		n1 = 0.5 + 0.35 * s1 * s2;
		n2 = 0.5 + hb;
		m = 0.5 + 0.25 * (s1 + s2);
		sl = (b.xy - 0.5) * R1 * 0.5 * K;
		float da = leger ? 45.0 : 90.0;
		if (d < da) {
			vec3 a = lu(mottes_tex, p * 0.52632, lo - 0.93);
			float ak = K * min(3.0 - 3.0 * d / da, 1.0) * clamp(0.6 + hb * 1.8, 0.1, 1.0);
			h += (a.z - 0.434) * 0.3 * ak;
			sl += (a.xy - 0.5) * 0.55 * ak;
		}
		if (d < (leger ? 0.0 : 32.0)) {
			vec3 g = lu(grains_tex, p * 1.35, lo + 0.43);
			float gk = K * min(2.0 - d / 16.0, 1.0);
			h += (g.z - 0.471) * 0.5 * gk;
			sl += (g.xy - 0.5) * 0.5 * gk;
		}
	} else {
		m = vn2(p * 0.02 + 7.0);
		n1 = vn2(p * 0.11 + 3.0);
		n2 = 0.5;
		h = (n1 - 0.5) * 0.1;
		hb = 0.0;
	}
	float nu = clamp((n1 * 0.6 + n2 * 0.25 + hb * 0.5) * 4.0 - 0.95, 0.0, 1.0);
	c = mix(c, vec3(0.66, 0.52, 0.31), nu * (1.0 - sa) * (1.0 - ga) * 0.8 * K);
	c *= (1.0 + K * (h + (m - 0.5) * 0.34)) * mix(vec3(1.0), mix(vec3(1.05, 1.0, 0.92), vec3(0.97, 1.0, 1.06), m), K);
	if (grains && d < (leger ? 0.0 : 30.0)) {
		sl += vec2(0.45, 0.893) * smoothstep(0.35, 0.6, m) * max(sa, nu) * K * (1.0 - ga) * cos(dot(p, vec2(17.67, 35.07)) + n1 * 14.0 + n2 * 16.0) * 0.12 * min(2.0 - d / 15.0, 1.0);
	}
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	c *= mix(vec3(1.0), vec3(0.57, 0.68, 0.95), 0.85 * K * max(sa, nu * (1.0 - ga)));      // comme pale dans ground_cote.gdshader
#endif
	return sl;
}
//SABLE>

void vertex() {
	v_u = UV.x;
	v_kind = UV.y;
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
	v_col = COLOR.rgb;
	v_w = p;
}

void fragment() {
	vec3 c = pow(v_col, vec3(2.2));
	float rough = 0.9, metal = 0.0, spec = 0.3;
	vec2 pente = vec2(0.0);
	if (v_kind < 0.5) {
		rough = 0.82;
	} else if (v_kind < 2.5) {
		// Sable et sols : nuages de teinte, grain près de la caméra ; au bord de l'eau, sable humide puis nappe
		// qui se retire (comme ground_cote.gdshader, dont ce sable prolonge la plage).
		float d = length(v_w - CAMERA_POSITION_WORLD);
		c *= grains ? 0.99 : 0.93 + 0.14 * vn2(v_w.xz * 0.23) + (vn2(v_w.xz * 7.0) - 0.5) * 0.12 * (1.0 - smoothstep(20.0, 70.0, d));
		float damp = 1.0 - smoothstep(0.04, 0.5, v_w.y);
		float film = 1.0 - smoothstep(0.0, 0.085, v_w.y - sea_level(v_w.x, shore_z(v_w.x) - v_w.z));
		pente = sable_decor(c, v_w.xz, d, 1.0 - max(damp, film));
		c *= mix(vec3(1.0), vec3(0.80, 0.78, 0.75), damp) * mix(vec3(1.0), vec3(0.86, 0.89, 0.91), film);
		rough = mix(mix(1.0, 0.7, damp * 0.75), 0.45, film);
		spec = mix(0.08, 0.2, max(damp * 0.6, film));
	} else if (v_kind < 3.5) {
		rough = 0.92;
		spec = 0.07;
#ifdef COTE_DS
		// Oyats : éclairés d'en haut et par le soleil bas sur leurs deux faces (un brin vu de dos virait au noir).
		NORMAL = normalize((VIEW_MATRIX * vec4(-0.528, 0.813, -0.246, 0.0)).xyz);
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
		c = df_in(texture(ville, v_col.rg).rgb) * (grains ? 1.0 : 0.9 + 0.2 * vn2(v_w.xz * 1.7));
		pente = sable_decor(c, v_w.xz, length(v_w - CAMERA_POSITION_WORLD), 1.0);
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
		float L = length(vec2(length(wx.xz), length(wy.xz))) / max(length(vec2(dFdx(v_u), dFdy(v_u))), 0.00001);
		float n = max(1.0, floor(L / 3.1)), a = v_u * n;
		L /= n;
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
	#ifndef COTE_DS
	if (pente != vec2(0.0)) {
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(pente.x, 0.0, pente.y, 0.0)).xyz);
	}
	#endif
	ALBEDO = df_out(c * (v_kind > 4.5 && v_kind < 6.5 ? vec3(1.0) : gain));
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
	if (brume_n > 0.0) {
		FOG = cote_brume(cote_vers(v_w - CAMERA_POSITION_WORLD), 1.0);
	}
}
