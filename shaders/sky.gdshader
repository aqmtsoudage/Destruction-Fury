// Ciel du jeu web (sphère « sky », reference/web/index.html l. 437-441) :
// photos de jour et de nuit (pixels bruts, sans tonemap ni brouillard), dessous de l'horizon
// assombri, étoiles (qui scintillent en High et xHigh), lune et son halo, nuages procéduraux,
// éclairs. Couleurs du jeu web, puis df_untonemap pour s'afficher à l'identique.
// Le temps, les nuages et les éclairs sont dans la variable globale df_sky : les changer ne
// relance pas le calcul des reflets du ciel (inutiles : les reflets viennent de Reflections).
shader_type sky;

#include "res://shaders/inc/untonemap.gdshaderinc"

uniform sampler2D tex_day : filter_linear, repeat_disable;
uniform sampler2D tex_night : filter_linear, repeat_disable;
uniform float night = 0.0;
uniform float hq = 0.0;
uniform float exposure = 1.0;
// x : nuages (uC) · y : temps (uT) · z : éclair (uFl)
global uniform vec4 df_sky;

float hs(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y);
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float uC = df_sky.x;
	float uT = df_sky.y;
	float h = d.y;
	// Photo : u autour de l'horizon, v selon la hauteur ; sous l'horizon, la ligne de l'horizon assombrie.
	vec2 uv = vec2(0.5 + atan(d.x, -d.z) * 0.159155, 0.5 - asin(clamp(max(h, 0.012), -1.0, 1.0)) * 0.31831);
	vec3 c = mix(textureLod(tex_day, uv, 0.0).rgb, textureLod(tex_night, uv, 0.0).rgb, night);
	c *= mix(1.0, 0.72, smoothstep(0.0, -0.35, h));
	if (night > 0.0 && h > 0.03) {
		vec2 g = vec2(atan(d.z, d.x) * 130.0, h * 200.0);
		vec2 id = floor(g);
		vec2 f = fract(g) - 0.5;
		float st = step(0.991, hs(id)) * smoothstep(0.03, 0.25, h) * smoothstep(0.45, 0.0, length(f)) * (0.4 + 0.6 * hs(id + 3.0));
		c += vec3(0.9, 0.93, 1.0) * st * night * 1.7 * (hq > 0.5 ? 0.55 + 0.45 * sin(uT * 2.7 + hs(id) * 40.0) : 1.0);
		vec3 md = normalize(vec3(0.35, 0.5, -0.8));
		float mm = dot(d, md);
		c += vec3(0.96, 0.94, 0.86) * smoothstep(0.9993, 0.9996, mm) * night * 1.4 + vec3(0.25, 0.28, 0.38) * pow(max(mm, 0.0), 160.0) * night * 0.6;
	}
	if (uC > 0.01 && h > 0.0) {
		vec2 q = d.xz / (h + 0.12) * 1.6 + vec2(uT * 0.012, uT * 0.004);
		float n = vn(q) * 0.5 + vn(q * 2.3) * 0.3 + vn(q * 5.1) * 0.2;
		float cl = smoothstep(1.02 - uC * 0.75, 1.22 - uC * 0.75, n + uC * 0.35) * smoothstep(0.0, 0.1, h);
		c = mix(c, mix(vec3(0.5, 0.52, 0.56), vec3(0.03, 0.035, 0.05), night), uC * 0.78);
		vec3 cc = mix(mix(vec3(0.8, 0.8, 0.82), vec3(0.34, 0.35, 0.38), uC), vec3(0.06, 0.065, 0.08), night);
		c = mix(c, cc, cl * 0.7);
	}
	c += df_sky.z * vec3(0.75, 0.8, 1.0);
	COLOR = df_untonemap(c, exposure);
}
