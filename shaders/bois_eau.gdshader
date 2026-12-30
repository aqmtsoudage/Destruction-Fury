// Une promenade dans les bois : rivière. UV : m en travers, m le long du courant ; COLOR : r profondeur (1,2 m), g remous (rapides,
// blocs, pied de la cascade), b vitesse, a bord de l'eau. Reflet du ciel et de la muraille d'arbres, sans tampon ni sonde.
// Dès Standard (eau) : rides, filets de lumière sur le fond, éclats du soleil et écume de inc/eau.gdshaderinc.
// Mêmes formules que boWater (rivière) dans docs/index.html.
shader_type spatial;
render_mode unshaded, blend_mix, cull_back, depth_draw_never, shadows_disabled, world_vertex_coords;
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/bois.gdshaderinc"
#include "res://shaders/inc/eau.gdshaderinc"

uniform bool lq = false;

varying vec3 v_w;

// Bruit et sa pente.
vec3 vn2d(vec2 p) {
	vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f), d = 6.0 * f * (1.0 - f);
	float a = hs2(i), b = hs2(i + vec2(1.0, 0.0)), c = hs2(i + vec2(0.0, 1.0)), e = hs2(i + vec2(1.0, 1.0));
	return vec3(mix(mix(a, b, u.x), mix(c, e, u.x), u.y), d.x * mix(b - a, e - c, u.y), d.y * mix(c - a, e - b, u.x));
}

// Ciel vu dans l'eau, et muraille d'arbres devant lui (ouverte le long de la vallée).
vec3 bo_ciel(vec3 d) {
	float a = atan(d.x, -d.z) * 7.0, el = asin(clamp(d.y, 0.01, 1.0));
	vec2 dz = normalize(d.xz + 0.0001);
	float h = 0.62 - 0.36 * pow(abs(dot(dz, vec2(0.24, 0.97))), 6.0) + 0.12 * (vn2(vec2(a * 1.7, 3.0)) - 0.5) + 0.1 * abs(fract(a * 2.1) - 0.5) + 0.06 * abs(fract(a * 5.3) - 0.5);
	vec3 tr = (b_am * 0.055 + b_su * 0.02 * max(0.0, dot(dz, -normalize(b_sd.xz)))) * vec3(0.75, 1.0, 0.5) * (0.6 + 0.8 * vn2(vec2(a * 6.0, el * 9.0)));
	return mix(tr, df_sky_linear(d, df_sky.w), smoothstep(h - 0.03, h + 0.03, el));
}

void vertex() {
	v_w = VERTEX;
}

void fragment() {
	float dep = COLOR.r * 1.2, sp = mix(0.7, 2.6, COLOR.b), dc = length(v_w - CAMERA_POSITION_WORLD);
	vec3 v = (v_w - CAMERA_POSITION_WORLD) / dc;
	// Le courant porte deux copies du motif à tour de rôle : rien ne s'étire.
	float f0 = fract(b_t * 0.22), f1 = fract(b_t * 0.22 + 0.5), w = abs(f0 * 2.0 - 1.0);
	vec2 q = vec2(UV.x, UV.y * 0.62), q0 = q - vec2(0.0, sp * f0 * 2.6), q1 = q - vec2(0.0, sp * f1 * 2.6) + 7.3;
	vec3 a = mix(vn2d(q0 * 1.15), vn2d(q1 * 1.15), w);
	vec2 sl = a.yz * 0.05;
	float fn = a.x;
	vec2 ri = vec2(0.0);
	if (eau) {
		ri = mix(eau_rides(q0 * 1.7, b_t * 0.5), eau_rides(q1 * 1.7, b_t * 0.5), w);
		sl += ri * 0.085;
	}
	float fr = lq || eau ? 0.0 : 1.0 - smoothstep(25.0, 95.0, dc);
	if (fr > 0.0) {
		vec3 b = mix(vn2d(q0 * 3.9 + 3.0), vn2d(q1 * 3.9 + 9.0), w);
		sl += b.yz * 0.075 * fr;
		fn = mix(fn, fn * 0.6 + b.x * 0.4, fr);
	}
	sl *= (0.55 + 1.9 * COLOR.g) * smoothstep(0.0, 0.2, dep);
	vec3 n = normalize(vec3(-sl.x, 1.0, -sl.y)), rd = reflect(v, n);
	rd.y = max(rd.y, 0.03);
	rd = normalize(rd);
	float fz = 0.03 + 0.97 * pow(1.0 - clamp(dot(-v, n), 0.0, 1.0), 5.0), sun = 1.0 - bo_ombre(v_w);
	vec3 li = b_am * 0.32 + b_su * 0.3 * sun;
	vec3 body = mix(vec3(0.10, 0.105, 0.045), vec3(0.018, 0.075, 0.06), smoothstep(0.08, 0.75, dep)) * li;
	if (eau) {
		// L'eau prend d'abord le rouge, puis le fond se perd dans son vert.
		body = mix(vec3(0.105, 0.12, 0.06), vec3(0.010, 0.055, 0.048), 1.0 - exp(-dep * 3.4)) * li;
	}
	vec3 c = mix(body, bo_ciel(rd), min(fz * 1.15, 0.85));
	float fp = eau ? max(length(dFdx(v_w.xz)), length(dFdy(v_w.xz))) : 0.0;
	float r = max(dot(rd, b_sd), 0.0), gl = eau ? eau_soleil(v_w.xz + vec2(b_t * 0.02), v, n, b_sd, b_t, fp) * (1.0 - smoothstep(0.35, 0.95, b_cl)) : lq ? pow(r, 70.0) * 0.7 : pow(r, 240.0) * 3.0 + pow(r, 30.0) * 0.12;
	c += b_su * gl * sun * (1.0 - b_cl * 0.85);
	// Écume : rapides et blocs, et un filet au bord.
	float fo = smoothstep(0.74 - 0.22 * COLOR.g, 0.96 - 0.16 * COLOR.g, fn + COLOR.g * 0.1) * smoothstep(0.05, 0.4, COLOR.g) + smoothstep(0.09, 0.0, dep) * smoothstep(0.35, 0.7, fn) * 0.5;
	fo = clamp(fo * (0.35 + 0.9 * fn), 0.0, 1.0);
	if (eau) {
		// Bulles portées par le courant.
		float ec = max(smoothstep(0.04, 0.6, COLOR.g) * (0.42 + 0.62 * fn), (1.0 - smoothstep(0.0, 0.11, dep)) * (0.35 + 0.4 * fn));
		fo = 0.0;
		if (ec > 0.05) {
			vec2 e = mix(eau_ecume(q0 * 1.5, ec), eau_ecume(q1 * 1.5, ec), w);
			fo = e.x;
			fn = 0.35 + 0.7 * e.y;
		}
	}
	c = mix(c, vec3(0.44, 0.5, 0.49) * (0.45 + 0.75 * fn) * (li * 1.4 + b_am * 0.1), fo * 0.85);
	float al = clamp(COLOR.a * (smoothstep(0.0, 0.05, dep) * (0.34 + 0.62 * smoothstep(0.03, 0.7, dep)) + fz * 0.5 + fo * 0.6), 0.0, 1.0);
	if (eau) {
		// Lumière que les rides rassemblent sur les pierres, là où le soleil passe entre les arbres.
		float k = smoothstep(0.02, 0.25, dep) * exp(-dep * 2.1) * (1.0 - smoothstep(0.05, 0.3, fp)) * (1.0 - fo) * (1.0 - fz) * (1.0 - b_cl * 0.85);
		if (k > 0.01) {
			vec3 rf = refract(v, n, 0.752);
			c += vec3(0.15, 0.20, 0.13) * b_su * eau_filet(v_w.xz + rf.xz / max(-rf.y, 0.35) * dep - b_sd.xz / max(b_sd.y, 0.2) * dep + ri * 0.12, b_t * 1.4) * (k * (0.12 + 0.88 * sun) * COLOR.a / max(al, 0.2));
		}
	}
	ALBEDO = df_out(c);
	ALPHA = al;
}
