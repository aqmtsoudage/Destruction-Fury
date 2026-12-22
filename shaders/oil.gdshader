// Flaque d'huile du mode Nawak : noire et brillante, reflets irisés, bord irrégulier.
// UV = position dans la flaque (-1 à 1). seed varie d'une flaque à l'autre.
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

instance uniform float seed = 0.0;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vn(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 p = UV;
	float nn = vn(p * 2.3 + seed) * 0.6 + vn(p * 5.1 + seed * 1.7) * 0.4;
	float e = length(p) + (nn - 0.5) * 0.62;
	if (e > 0.97) discard;
	float ndv = abs(dot(NORMAL, VIEW));
	float t = vn(p * 3.4 + seed * 2.3 + vec2(TIME * 0.05, -TIME * 0.03)) * 2.4 + e * 1.7 + ndv * 1.2;
	vec3 ir = 0.5 + 0.5 * cos(6.2832 * (t + vec3(0.0, 0.33, 0.67)));
	float band = smoothstep(0.3, 0.7, vn(p * 1.9 + seed + 5.0)) * smoothstep(0.97, 0.55, e);
	ALBEDO = df_out(vec3(0.012, 0.01, 0.008));
	ROUGHNESS = 0.05;
	METALLIC = 0.0;
	SPECULAR = 0.8;
	EMISSION = df_out(ir * band * 0.05);
}
