// Étincelles et éclats de verre : point lumineux additif (texSpark du jeu web).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/fx_particle.gdshaderinc"

void vertex() {
	FX_VERTEX
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float g = d < 0.2 ? mix(1.0, 0.8, d / 0.2) : mix(0.8, 0.0, clamp((d - 0.2) / 0.8, 0.0, 1.0));
	float a = g * COLOR.a * fade;
	if (a < 0.01) {
		discard;
	}
	ALBEDO = df_out(COLOR.rgb);
	ALPHA = a;
}
