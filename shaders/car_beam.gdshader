// Faisceau d'un phare la nuit (BEAMM du jeu web) : cône additif, lumineux près du phare
// (UV.y = 1 à la pointe) et sur les bords vus de face.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

void fragment() {
	float e = abs(dot(NORMAL, VIEW));
	float a = pow(UV.y, 2.4) * e * e * 0.32;
	// Le jeu web ajoute la couleur à l'image déjà convertie en sRGB : on la repasse en linéaire.
	ALBEDO = df_out(pow(vec3(1.0, 0.93, 0.78) * a, vec3(2.2)));
}
