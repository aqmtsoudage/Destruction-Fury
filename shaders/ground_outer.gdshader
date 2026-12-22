// Sol autour de l'arène (jeu web : plan de 700 m, couleur 0x2a3419 et petit bruit « grime »
// .15 / .45 qui le salit par plaques).
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 color : source_color = vec3(0.1647, 0.2039, 0.098);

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
	vec2 p = gw.xz + gw.y * 1.7;
	ALBEDO = df_out(df_in(color) * (1.0 - 0.45 * (vn2(p * 0.15) * 0.7 + vn2(p * 0.6) * 0.3)));
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
}
