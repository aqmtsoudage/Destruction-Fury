// Clairière à l'aube : rayons de soleil dans la trouée de la forêt (ArenaDecor._build_dawn).
// Un quad par rayon (MultiMesh), tourné autour de l'axe du rayon vers la caméra ; l'origine de
// l'instance est le haut du rayon, INSTANCE_CUSTOM = (longueur, largeur, intensité, phase).
// Additif, sans brouillard ; plus fort face au soleil, effacé de près (< 10 m), fondu en haut
// et avant le sol (le rayon s'arrête à la lisière, jamais sur l'arène).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 ray_dir = vec3(-0.876, -0.26, -0.409);   // sens de la lumière (-DAWN_SUN normé)
uniform vec3 tint : source_color = vec3(1.0, 0.7, 0.42);
uniform float k = 1.0;                                  // 1 - nuages (Weather.c)
uniform float t = 0.0;

varying float v_i;
varying float v_f;
varying float v_ph;

void vertex() {
	vec3 p0 = MODEL_MATRIX[3].xyz;
	float len = INSTANCE_CUSTOM.x;
	vec3 a = normalize(ray_dir);
	vec3 mid = p0 + a * len * 0.5;
	vec3 cam = INV_VIEW_MATRIX[3].xyz;
	vec3 side = normalize(cross(a, mid - cam));
	vec3 w = p0 + a * (UV.y * len) + side * ((UV.x - 0.5) * INSTANCE_CUSTOM.y);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	vec3 vd = normalize(w - cam);
	v_f = 0.25 + 0.75 * pow(max(dot(vd, -a), 0.0), 3.0);
	v_f *= smoothstep(10.0, 22.0, length(w - cam));
	v_i = INSTANCE_CUSTOM.z;
	v_ph = INSTANCE_CUSTOM.w;
}

void fragment() {
	float x = abs(UV.x * 2.0 - 1.0);
	float e = (1.0 - x * x) * (1.0 - x * x);
	float l = smoothstep(0.0, 0.22, UV.y) * (1.0 - smoothstep(0.55, 0.95, UV.y));
	float s = 0.72 + 0.28 * sin(UV.x * 7.0 + t * 0.21 + v_ph) * sin(UV.x * 3.1 - t * 0.13 + v_ph * 2.0);
	ALBEDO = df_out(df_in(tint) * (e * l * s * v_f * v_i * k * 0.35));
}
