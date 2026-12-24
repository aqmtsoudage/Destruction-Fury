// Alaska, glace fragile (scripts/arena/alaska_thin.gd) : fissures qui s'ouvrent sous une voiture et trous où elle coule.
// Un carré posé sur la glace par marque ; INSTANCE_CUSTOM : x 0 fissure, 1 trou ; y force, 0 à 1 ; z tirage ;
// w date de naissance (horloge now). Couleurs affichées, comme shaders/alaska_far.gdshader ; mêmes formules que
// AKTH dans docs/index.html.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never, blend_mix;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"

uniform sampler2D ice_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 amb_sky = vec3(0.33, 0.40, 0.62);
uniform vec3 moon_c = vec3(0.26, 0.30, 0.38);
uniform vec3 moon_dir = vec3(0.5, 0.47, 0.73);
uniform float now = 0.0;
global uniform vec4 df_sky;

varying vec2 v_p;
varying vec3 v_w;
varying flat vec4 v_k;

float hs1(float n) { return fract(sin(n * 127.1) * 43758.5453); }

void vertex() {
	v_p = VERTEX.xz * 2.0;
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_k = INSTANCE_CUSTOM;
}

// Écart d'une cassure à sa droite : segments droits de longueur inégale.
float jag(float r, float s) {
	float t = r * 8.0, i = floor(t);
	return mix(hs1(i * 1.7 + s), hs1((i + 1.0) * 1.7 + s), t - i) - 0.5;
}

// Rayons brisés partant du centre, longueur len : 0 à 1.
float rays(vec2 p, float r, float a, float sd, float len, float aa) {
	float l = 0.0;
	for (int i = 0; i < 9; i++) {
		float f = float(i);
		float h = hs1(sd * 91.0 + f);
		float an = (f + h * 0.8) * 0.6981317 + sd * 6.28 + 0.16 * jag(r, h * 50.0 + f) / (0.18 + r);
		float dl = a - an;
		float along = r * cos(dl), off = abs(r * sin(dl));
		float ln = len * (0.55 + 0.45 * hs1(sd * 37.0 + f * 3.1));
		float w = 0.009 * max(1.0 - r / ln, 0.0);
		l = max(l, (1.0 - smoothstep(w, w + aa, off)) * step(0.0, along) * step(r, ln));
	}
	return l;
}

void fragment() {
	float r = length(v_p), a = atan(v_p.y, v_p.x);
	float sd = v_k.z, k = v_k.y;
	float age = max(now - v_k.w, 0.0);
	float aa = max(fwidth(r) * 1.2, 0.004);
	vec3 L = amb_sky + moon_c * 0.45;
	vec3 white = vec3(0.86, 0.93, 0.98) * L;
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_w);
	vec3 c;
	float al;
	float tx = texture(ice_tex, v_p * 0.33 + sd * 7.0).r;
	if (v_k.x < 0.5) {
		float len = 0.25 + 0.75 * k;
		al = rays(v_p, r, a, sd, len, aa);
		// Étoile de plaques brisées sous la voiture, deux anneaux qui les relient, glace mouillée.
		al = max(al, tx * 1.3 * (1.0 - smoothstep(0.35 * len, 0.8 * len, r)));
		float ring = (r + 0.09 * jag(abs(a) * 0.8, sd * 60.0)) / len;
		al = max(al, (1.0 - smoothstep(0.006, 0.006 + aa / len, abs(ring - 0.42))) * step(0.35, k) * 0.8);
		al = max(al, (1.0 - smoothstep(0.006, 0.006 + aa / len, abs(ring - 0.7))) * step(0.65, k) * 0.7);
		float wet = (1.0 - smoothstep(0.1 * len, 0.6 * len, r)) * k * 0.5;
		al = clamp(al, 0.0, 1.0) * smoothstep(0.02, 0.2, k);
		c = mix(vec3(0.02, 0.05, 0.08), white, al / max(al + wet * (1.0 - al), 0.001));
		al = al + wet * (1.0 - al);
	} else {
		// Trou : bord en éclats, liseré de glace pilée, eau noire qui clapote, écume qui se calme.
		float s = a / 6.2831853 * 17.0;
		float i = floor(s), f = s - i;
		float jg = mix(hs1(mod(i, 17.0) + sd * 53.0), hs1(mod(i + 1.0, 17.0) + sd * 53.0), f);
		float R = (0.50 + 0.30 * jg) * mix(0.45, 1.0, 1.0 - exp(-age * 5.0)) * k;
		float e = r - R;
		float inside = 1.0 - smoothstep(-aa, aa, e);
		float rp = sin(r * 34.0 - age * 9.0) * exp(-age * 0.9) + 0.35 * sin(v_w.x * 3.1 + age * 1.7) * sin(v_w.z * 2.7 - age * 1.3);
		vec3 n = normalize(vec3(v_p.x * rp * 0.25, 1.0, v_p.y * rp * 0.25));
		vec3 rw = reflect(-vw, n);
		float fr = 0.03 + 0.7 * pow(1.0 - clamp(dot(n, vw), 0.0, 1.0), 4.0);
		vec3 wt = vec3(0.006, 0.018, 0.028) + amb_sky * mix(0.9, 0.35, clamp(rw.y, 0.0, 1.0)) * fr + moon_c * pow(max(dot(rw, normalize(moon_dir)), 0.0), 60.0);
		float fo = smoothstep(0.42, 0.8, texture(ice_tex, v_p * 0.55 + vec2(age * 0.03, -age * 0.02) + sd).b + 0.5 * exp(-age * 0.8) - 0.12) * exp(-age * 0.45);
		wt = mix(wt, white * 0.95, fo * 0.8);
		float rim = 1.0 - smoothstep(0.0, 0.006 + aa, abs(e) - 0.006 - 0.035 * tx);
		c = mix(white, wt, inside * (1.0 - rim));
		al = max(max(inside, rim), max(rays(v_p, r, a, sd, 1.0, aa), tx * (1.0 - smoothstep(R, 1.0, r))) * 0.95);
	}
	ALPHA = clamp(al, 0.0, 1.0) * (1.0 - smoothstep(0.93, 1.0, r));
	ALBEDO = df_out(df_untonemap(min(c, vec3(0.95)), df_sky.w));
}
