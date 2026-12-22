// Feuilles et paille : tiges cassées au pied du maïs (corn.gd) et feuilles que la rafale pousse au ras du sol
// (mais_decor.gd). Couleur d'instance, deux faces éclairées pareil, ombre du front.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/front.gdshaderinc"

varying vec3 v_c;

void vertex() {
	v_c = COLOR.rgb * front_light(MODEL_MATRIX[3].xz);
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	ALBEDO = df_out(v_c);
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
