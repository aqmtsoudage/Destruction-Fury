// Halos des projecteurs et des lampadaires du Skatepark (MultiMesh) : disque doux, additif, toujours face à la
// caméra. Couleur par instance ; on : allumage avant le départ. Volontairement faible : il n'éblouit pas.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform float on = 1.0;

void vertex() {
	float s = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * s, INV_VIEW_MATRIX[1] * s, INV_VIEW_MATRIX[2] * s, MODEL_MATRIX[3]);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float a = pow(max(0.0, 1.0 - d), 2.4);
	ALBEDO = df_out(COLOR.rgb * a * on * 0.5);
}
