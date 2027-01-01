// Sable soufflé au ras du sol de Pacific Fury (CoteDecor._build_sable) : traînées qui courent dans des rubans posés sur le
// sable. CUSTOM0 : longueur (m), travers (-1 à 1), place dans le ruban (0 à 1), graine. Même calcul que docs/index.html.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 lum = vec3(1.0);        // lumière du moment
uniform bool calme = true;           // effacé pendant le tsunami
varying vec4 v_r;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	v_r = CUSTOM0;
}

void fragment() {
	float t = TIME, a = v_r.x - t * 7.5, b = v_r.y, n = v_r.w, d = length(VERTEX);
	float m = b * 2.6 + (vn2(vec2(a * 0.16, n)) - 0.5) * 2.6;
	float g = smoothstep(0.34, 0.72, vn2(vec2(v_r.x * 0.05 - t * 0.42, n * 3.1)));
	float k = smoothstep(0.45, 0.9, vn2(vec2(a * 0.22, m * 1.7 + n)) * 0.62 + vn2(vec2(a * 0.7, m * 4.3 + n)) * 0.38);
	ALPHA = calme ? 0.8 * k * g * (1.0 - b * b) * smoothstep(0.0, 0.16, v_r.z) * (1.0 - smoothstep(0.75, 1.0, v_r.z)) * smoothstep(2.0, 6.0, d) * (1.0 - smoothstep(55.0, 95.0, d)) : 0.0;
	ALBEDO = df_out(vec3(0.92, 0.86, 0.75) * lum);
}
