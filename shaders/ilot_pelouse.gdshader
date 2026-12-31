// Parking, au-delà de Low : herbe des îlots et des bandes plantées, même tapis que la pelouse du Stade
// (pelouse.webp), usée sous les roues (pkHerbe du jeu web). UV : case de l'usure, une par îlot (x < 0 : pas d'usure,
// bandes le long de la clôture) ; UV2.x : herbe sèche.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D pel_tex : filter_linear_mipmap_anisotropic, repeat_enable;     // lu sans conversion
uniform sampler2D use_tex : filter_linear, repeat_disable, hint_default_black;   // usure sous les roues (rouge)

varying vec3 wp;
varying vec3 wn;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
}

void fragment() {
	vec2 p = wp.xz, dx = dFdx(p), dy = dFdy(p);
	const mat2 RP = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));
	bool k = vn2(p * 0.6 + 5.0) > 0.5;
	vec3 t = textureGrad(pel_tex, k ? RP * p / 1.5 + 0.37 : p, k ? RP * dx / 1.5 : dx, k ? RP * dy / 1.5 : dy).rgb;
	float d = UV2.x;
	vec3 c = mix(t * t * (0.7 + 0.3 * t), vec3(0.033, 0.065, 0.008), 0.18) * vec3(0.82, 1.02, 0.46)
		* vec3(1.2 + 0.6 * d, 1.02 + 0.12 * d, 0.86 - 0.16 * d) * mix(0.85, 1.25, smoothstep(7.0, 34.0, distance(wp, CAMERA_POSITION_WORLD)));
	if (UV.x >= 0.0) {
		float u = texture(use_tex, UV).r, g = vn2(p * 9.0) * 0.5 + vn2(p * 23.0) * 0.5;
		c *= mix(vec3(1.0), vec3(1.25, 0.95, 0.62), smoothstep(0.08, 0.45, u));
		c = mix(c, vec3(0.085, 0.058, 0.034) * (0.6 + 0.8 * g), smoothstep(0.45, 0.95, u + (g - 0.5) * 0.6));
	}
	if (wn.y < 0.5) {
		c = vec3(0.03, 0.024, 0.016);
	}
	ALBEDO = df_out(c);
	ROUGHNESS = 1.0;
}
