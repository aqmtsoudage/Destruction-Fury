// Le réveil du volcan : rivière et chutes de lave (rubans de tools/gen_volcan_decor.py). Couleur affichée, sans lumière du
// moteur. UV : longueur (m), travers (-1 à 1) ; UV2 : chaleur, vitesse. Des plaques de croûte noire dérivent sur la lave :
// deux copies de la même carte, décalées d'une demi-période, se relaient pour que le courant n'étire jamais le dessin.
// Mêmes formules que le jeu web (LV, dans volcanDecor).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/volcan.gdshaderinc"

uniform sampler2D mat_tex : filter_linear_mipmap, repeat_enable;
uniform bool hq = false;
uniform vec3 haze = vec3(0.4078, 0.3216, 0.3922);
global uniform vec4 df_sky;

varying vec3 v_w;

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float v = UV.y, heat = UV2.x, d = length(v_w - CAMERA_POSITION_WORLD);
	float sp = (0.12 + UV2.y * 5.0) * (1.0 - 0.8 * v * v);              // le milieu va plus vite que les bords
	const float T = 9.0;
	float f0 = fract(t / T), f1 = fract(t / T + 0.5);
	vec2 b = vec2(UV.x, v * 11.0) / 17.0;
	b += vec2(sin(UV.x * 0.31 + t * 1.9), cos(UV.x * 0.43 - t * 2.3)) * 0.004;       // air chaud
	vec2 q0 = b - vec2(sp * T * f0 / 17.0, 0.0), q1 = b - vec2(sp * T * f1 / 17.0, 0.0) + vec2(0.37, 0.19);
	float cr = mix(texture(mat_tex, q0).b, texture(mat_tex, q1).b, abs(f0 * 2.0 - 1.0));
	if (hq) {
		cr = cr * 0.72 + 0.28 * mix(texture(mat_tex, q0 * 2.7).b, texture(mat_tex, q1 * 2.7).b, abs(f0 * 2.0 - 1.0));
	}
	// Zones plus chaudes qui voyagent avec le courant, bords refroidis.
	float z = texture(mat_tex, vec2(UV.x - t * sp * 0.6, v * 14.0) / 71.0).r;
	float h = heat + 0.08 + (z - 0.5) * 1.1 + 0.12 * ph.y - 0.42 * smoothstep(0.62, 1.0, abs(v));
	float g = 1.0 - smoothstep(0.0, mix(0.16, 1.15, clamp(h, 0.0, 1.0)), cr);
	g = clamp(g * (0.82 + 0.4 * h) + 0.26 * clamp(h - 0.45, 0.0, 1.0), 0.0, 1.05);
	g = max(g, 0.25 * (1.0 - smoothstep(0.0, 0.62, cr)) * clamp(0.45 + h, 0.0, 1.0));      // la croûte rougeoie autour des fissures
	vec3 c = lava_ramp(g);
	c = mix(c, haze, clamp((d - 160.0) / 2400.0, 0.0, 1.0));
	ALBEDO = df_out(df_untonemap(c, df_sky.w));
}
