// Décor de Pacific Fury (scripts/arena/cote_decor.gd, maillages de tools/gen_cote_decor.py) : relief de la baie,
// roche, constructions, toiles, oyats. COLOR : couleur sRGB ; UV.x : prise au vent ; UV.y : matière
// (0 mat, 1 roche, 2 sable et sols, 3 feuillage, 4 toile, 5 banderole, 6 lampe, 7 métal).
// Mêmes formules que COTEG dans docs/index.html. Inclus par cote_decor.gdshader (une face) et
// cote_decor_ds.gdshader (deux faces : toiles et oyats).
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/cote_mer.gdshaderinc"

uniform sampler2D pub : source_color, filter_linear_mipmap, repeat_disable;     // banderoles (cote_pub.webp)
uniform float night = 0.0;                   // 1 : les lampes s'allument
uniform vec2 wind = vec2(0.45, 0.893);       // vent du large
uniform float gust = 1.0;                    // force du vent (météo)
uniform vec3 gain = vec3(0.70, 0.67, 0.62);  // albédo (comme tint de ground_cote.gdshader) : les couleurs sont celles du plein jour
uniform bool hq = false;                     // Standard et au-delà : relief des strates de la roche

varying vec3 v_col;
varying vec3 v_w;
varying flat float v_kind;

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

void vertex() {
	v_kind = UV.y;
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
			VERTEX.xz += wind * k * gust * (0.10 + 0.16 * g) + vec2(sin(TIME * 2.3 + ph), cos(TIME * 1.9 + ph * 1.3)) * k * 0.035 * gust;
			VERTEX.y -= k * k * 0.05 * g * gust;
		}
	}
	v_col = COLOR.rgb;
	v_w = p;
}

void fragment() {
	vec3 c = pow(v_col, vec3(2.2));
	float rough = 0.9, metal = 0.0, spec = 0.3;
	if (v_kind < 0.5) {
		rough = 0.82;
	} else if (v_kind < 1.5) {
		// Roche : strates et grain, fondus au loin (ils passeraient sous le pixel).
		float d = length(v_w - CAMERA_POSITION_WORLD);
		float fd = 1.0 - smoothstep(70.0, 260.0, d);
		float h0 = rock_h(v_w);
		c *= mix(1.0, 0.82 + 0.34 * h0, fd);
		if (hq && fd > 0.0) {
			// Relief : pente de rock_h entre pixels voisins, appliquée à la normale (vue).
			vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
			float hx = rock_h(v_w + dFdx(v_w)) - h0, hy = rock_h(v_w + dFdy(v_w)) - h0;
			vec3 nn = normalize(NORMAL);
			vec3 r1 = cross(sy, nn), r2 = cross(nn, sx);
			float det = dot(sx, r1);
			NORMAL = normalize(abs(det) * nn - sign(det) * (hx * r1 + hy * r2) * 0.12 * fd);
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
		rough = 0.85;
		spec = 0.2;
	} else if (v_kind < 4.5) {
		rough = 0.75;
	} else if (v_kind < 5.5) {
		c = df_in(texture(pub, v_col.rg).rgb) * (0.5 + v_col.b);
		rough = 0.7;
	} else if (v_kind < 6.5) {
		EMISSION = df_out(c * night * 5.0);
		c *= 0.25 + 0.75 * (1.0 - night);
		rough = 0.4;
	} else {
		rough = 0.42;
		metal = 0.6;
		spec = 0.5;
	}
	ALBEDO = df_out(c * (v_kind > 4.5 && v_kind < 6.5 ? vec3(1.0) : gain));
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
}
