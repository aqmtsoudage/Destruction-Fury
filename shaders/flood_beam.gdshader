// Faisceau d'un projecteur du stade (BEAMM2 du jeu web) : cône additif, plus fort près de la
// lampe et là où la surface fait face à la caméra. Le jeu web l'ajoute après le tonemap :
// df_untonemap redonne la même lumière à l'écran (exact sur un fond sombre).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"

uniform float intensity = 0.13;
// Alaska (alaska_decor.gd) : 1 là où l'image est convertie après le mélange. Le noir affiché vaut une petite lumière
// (df_untonemap(0) > 0) ; sur les montagnes sombres elle dessinait tout le cône. 0 : comportement des autres arènes.
uniform float post = 0.0;
global uniform vec4 df_sky;

void fragment() {
	float e = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float a = pow(UV.y, 1.6) * e * e * intensity;
	ALBEDO = df_out(max(df_untonemap(vec3(1.0, 0.95, 0.85) * a, df_sky.w) - post * df_untonemap(vec3(0.0), df_sky.w), vec3(0.0)));
}
