shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
// Casse auto : brasero et arc de soudure de l'atelier, chacun sur un plan tourné vers la caméra par CasseNight.
//   mode 0 : flammes d'un mètre au-dessus de la gueule du fût (v = 0,1 du bas du plan), halo, cinq étincelles qui montent.
//   mode 1 : arc blanc bleuté, halo, six étincelles qui retombent ; k = force de la salve (0 : éteint).
// Mêmes formules que FEUG dans docs/index.html.

uniform int mode = 0;
uniform float k = 1.0;
uniform float t = 0.0;

float f_h(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float f_n(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(f_h(i), f_h(i + vec2(1.0, 0.0)), f.x), mix(f_h(i + vec2(0.0, 1.0)), f_h(i + vec2(1.0, 1.0)), f.x), f.y);
}

vec3 feu(vec2 u) {
	vec2 q = vec2((u.x - 0.5) * 1.8, (u.y - 0.1) * 2.4);
	vec3 c = vec3(0.0);
	if (q.y > 0.0 && q.y < 1.25) {
		float n = f_n(vec2(q.x * 4.0 + sin(t * 2.1) * 0.3, q.y * 3.0 - t * 3.2)) * 0.62 + f_n(vec2(q.x * 9.0, q.y * 6.5 - t * 5.4)) * 0.38;
		float w = 0.27 * (1.0 - q.y / 1.15);
		float s = 1.0 - abs(q.x + (n - 0.5) * 0.22 * q.y) / max(w, 0.001);
		float a = clamp(s, 0.0, 1.0) * smoothstep(1.15, 0.25, q.y + (1.0 - n) * 0.5) * smoothstep(0.0, 0.06, q.y) * (0.55 + 0.9 * n);
		c += mix(vec3(1.0, 0.22, 0.02), vec3(1.0, 0.78, 0.3), clamp(a * 1.3 - 0.25, 0.0, 1.0)) * a * 2.2;
	}
	float d = length(vec2(q.x, (q.y - 0.25) * 0.8));
	c += vec3(1.0, 0.42, 0.1) * exp(-d * d * 3.2) * smoothstep(0.9, 0.5, d) * (0.2 + 0.06 * sin(t * 11.0) + 0.05 * sin(t * 17.3));
	for (int i = 0; i < 5; i++) {
		float fi = float(i), ph = t * (0.33 + 0.07 * fi) + fi * 0.37, kk = fract(ph), sx = sin(fi * 12.9 + floor(ph) * 7.1);
		vec2 p = vec2(sx * 0.12 + sin(kk * 6.0 + fi) * 0.1 * kk, 0.3 + kk * 1.7);
		c += vec3(1.0, 0.6, 0.2) * smoothstep(0.022, 0.006, length(q - p)) * (1.0 - kk) * 1.6;
	}
	return c;
}

vec3 arc(vec2 u) {
	vec2 q = (u - 0.5) * 3.0;
	float d = dot(q, q);
	vec3 c = vec3(0.72, 0.86, 1.0) * (exp(-d * 90.0) * 7.0 + exp(-d * 5.0) * 0.6 + exp(-d * 1.3) * 0.13 * smoothstep(2.2, 1.0, d)) * k;
	if (k > 0.02) {
		for (int i = 0; i < 6; i++) {
			float fi = float(i), ph = t * (1.7 + 0.23 * fi) + fi * 0.41, kk = fract(ph), sd = floor(ph) * 3.7 + fi * 5.3;
			vec2 p = vec2(sin(sd) * 0.7, 0.45 + cos(sd * 1.3) * 0.35) * kk + vec2(0.0, -1.1 * kk * kk);
			c += vec3(1.0, 0.75, 0.4) * smoothstep(0.03, 0.008, length(q - p)) * (1.0 - kk) * 2.0;
		}
	}
	return c;
}

void fragment() {
	vec2 u = vec2(UV.x, 1.0 - UV.y);      // v = 0 en bas du plan, comme dans le jeu web
	// Le jeu web ajoute la couleur à l'image déjà convertie en sRGB : on la repasse en linéaire (comme car_beam.gdshader).
	ALBEDO = df_out(pow(max(mode == 0 ? feu(u) : arc(u), vec3(0.0)), vec3(2.2)));
}
