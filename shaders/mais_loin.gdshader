// Lointain du Champ de maïs (scripts/arena/mais_decor.gd, données de tools/gen_mais_loin.py) : un seul maillage pour
// la campagne, les masses de maïs, les arbres et la ferme. COLOR : couleur sRGB ; UV.x : prise au vent ; UV.y :
// matière (0 sol peint, 1 mat, 2 tôle, 3 masse de maïs). Mêmes formules que LOING dans docs/index.html.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/front.gdshaderinc"

uniform sampler2D ground : source_color, filter_linear_mipmap_anisotropic, repeat_disable;     // alpha : ombre du soir
uniform float shade_k = 1.0;                 // part de soleil (0 la nuit et sous le nuage)

varying vec3 v_col;
varying vec3 v_w;
varying flat float v_kind;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	v_kind = UV.y;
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
	vec3 c = v_col;
	if (v_kind < 0.5) {
		vec4 t = texture(ground, v_w.xz / 700.0 + 0.5);
		c = df_in(t.rgb) * (0.44 + 0.22 * vn2(v_w.xz * 1.3)) * mix(vec3(1.0), FRONT_TINT, (1.0 - t.a) * 1.6 * shade_k);
	}
	ALBEDO = df_out(c * front_light(v_w.xz));
	bool tin = v_kind > 1.5 && v_kind < 2.5;
	ROUGHNESS = tin ? 0.46 : 1.0;
	METALLIC = tin ? 0.35 : 0.0;
	SPECULAR = tin ? 0.5 : 0.0;
}
