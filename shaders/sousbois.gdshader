// Clairière : sol de la forêt derrière le muret (litière brune, mousse, plaques d'ombre), sans reflet rasant à l'aube.
// Même calcul dans docs/index.html (outer, 'sousbois').
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

varying vec3 gw;

void vertex() {
	gw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 q = gw.xz;
	float a = vn2(q * 0.19 + 2.0), b = vn2(q * 0.83 + 7.0), k = vn2(q * 4.3);
	vec3 c = mix(vec3(0.072, 0.05, 0.029), vec3(0.036, 0.052, 0.018), smoothstep(0.35, 0.7, a * 0.7 + b * 0.3));
	c = mix(c, vec3(0.12, 0.085, 0.045), smoothstep(0.62, 0.9, b) * 0.6) * (0.62 + 0.76 * k);
	ALBEDO = df_out(c);
	ROUGHNESS = 1.0;
	SPECULAR = 0.03;
	METALLIC = 0.0;
}
