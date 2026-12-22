// Éclair de la foudre, anneau de l'onde de choc et traceurs de la mitrailleuse (mode Nawak) :
// aplat additif sans éclairage ni brouillard. col = couleur, l'alpha donne l'intensité (réglée par effet).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec4 col = vec4(1.0);

void fragment() {
	ALBEDO = df_out(col.rgb);
	ALPHA = col.a;
}
