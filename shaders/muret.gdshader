// Muret du Stade, du Stade XL (blocs de béton peints, écaillés) et de la Clairière (madriers) : tools/gen_barriere.py.
// Dès Standard, images usées, aussi au Dôme, à la Casse auto et au Parking.
// COLOR : teinte du bloc (0,5 : neutre).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D image : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D bosses : hint_normal, filter_linear_mipmap, repeat_disable;
uniform float roughness = 0.82;
uniform bool relief = true;

void fragment() {
	ALBEDO = df_out(df_in(texture(image, UV).rgb) * COLOR.rgb * 2.0);
	ROUGHNESS = roughness;
	if (relief) {
		NORMAL_MAP = texture(bosses, UV).rgb;
	}
}
