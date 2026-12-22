// Flammes : particules additives tirées de l'atlas fx.png (canal R = luminance de flamme,
// 4 variantes en colonnes x 4 étapes de vie en lignes). Repris du jeu web (PFSA, atl = 1).
// Mouvement, taille et opacité : fx_particle.gdshaderinc (sd = graine, âge 0..1).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/fx_particle.gdshaderinc"

uniform sampler2D fx_tex : hint_default_black, filter_linear_mipmap;

varying vec3 hot;     // cœur de la flamme (1, 0,9, 0,7) du jeu web, converti

void vertex() {
	FX_VERTEX
	hot = fx_web(vec3(1.0, 0.9, 0.7));
}

void fragment() {
	float col = floor(sd.x * 3.999);
	float st = clamp(sd.y * 3.2, 0.0, 2.999);
	float r0 = floor(st);
	float f = st - r0;
	float l0 = texture(fx_tex, vec2((col + UV.x) * 0.25, (r0 + UV.y) * 0.25)).r;
	float l1 = texture(fx_tex, vec2((col + UV.x) * 0.25, (r0 + 1.0 + UV.y) * 0.25)).r;
	float l = mix(l0, l1, f);
	float a = l * COLOR.a * fade * 0.72;
	if (a < 0.01) {
		discard;
	}
	ALBEDO = df_out(mix(COLOR.rgb, hot, l * l * 0.3));
	ALPHA = a;
}
