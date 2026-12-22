// Bulle d'énergie du bouclier et dôme de l'onde de choc du mode Nawak (SHM du jeu web) :
// liseré brillant sur les bords (Fresnel), presque transparent au centre, additif.
// Les deux côtés sont dessinés : la bulle reste lisible de l'intérieur. tint = couleur, amp = intensité.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 tint = vec3(0.05, 0.45, 1.0);
uniform float amp = 1.0;

void fragment() {
	float f = 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW)));
	float a = (0.05 + pow(f, 2.2) * 0.95) * amp * (0.88 + 0.12 * sin(TIME * 9.0 + VERTEX.y * 3.0));
	ALBEDO = df_out(tint * a);
	ALPHA = a;
}
