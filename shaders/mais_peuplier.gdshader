// Peupliers du Champ de maïs (scripts/arena/mais_decor.gd), au-delà de Low et hors téléphones : touffes de feuilles qui
// montent, clair et sombre par touffe, contour rongé par le même bruit. Mêmes vent et ombre de nuage que
// mais_loin.gdshader. Mêmes calculs que popM() dans docs/index.html.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_disabled, world_vertex_coords, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

#include "res://shaders/inc/front.gdshaderinc"

varying vec3 v_col;
varying vec3 v_w;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	vec3 p = VERTEX;
	float g = df_front.w * front_gust(p.xz);
	if (UV.x > 0.0) {
		float k = UV.x, ph = p.x * 0.9 + p.y * 1.7 + p.z * 0.6;
		VERTEX.xz += df_front2.xy * k * (0.25 * df_front.w + 0.9 * g);
		VERTEX += vec3(sin(TIME * 2.1 + ph), sin(TIME * 7.3 + ph * 1.6) * (UV.y < 1.5 ? k * k : 0.0), cos(TIME * 1.8 + ph)) * k * (0.10 + 0.28 * df_front.w);
	}
	v_col = pow(COLOR.rgb, vec3(2.2)) * (UV.y > 2.5 ? 1.0 + 0.55 * g * step(0.01, UV.x) : 1.0);
	v_w = p;
}

void fragment() {
	vec2 u = vec2(v_w.x * 0.83 + v_w.z * 0.56, v_w.y * 0.55);
	float g = vn2(u * 1.1), b = vn2(u * 2.9 + g), e = vn2(u * 7.3);
	float q = g * 0.3 + b * 0.42 + e * 0.28;
	float a = clamp(0.6 + abs(dot(normalize(NORMAL), VIEW)) - q * 0.95, 0.0, 1.0);
	vec3 c = v_col * (0.35 + 2.4 * q * q) * mix(vec3(1.12, 1.02, 0.7), vec3(0.9, 1.0, 0.95), b);
	ALBEDO = df_out(c * front_light(v_w.xz));
	// Découpe répartie sur les échantillons du MSAA (a2c du jeu web) : bord à 0,5.
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
