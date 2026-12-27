// Ombre des arbres de la Clairière : la même carte, tournée vers le soleil (dessinée seulement dans la carte d'ombre).
shader_type spatial;
render_mode unshaded, cull_disabled, world_vertex_coords;
#include "res://shaders/inc/arbre.gdshaderinc"

varying vec2 v_uv;

void vertex() {
	vec3 rt;
	float hv;
	vec2 uv;
	VERTEX = arbre(MODEL_MATRIX[3].xyz, INSTANCE_CUSTOM, UV, sun_dir.xz, 0.0, MODEL_MATRIX[1].xz, rt, hv, uv);
	v_uv = uv;
}

void fragment() {
	ALPHA = texture(arbres_a, v_uv).a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
}
