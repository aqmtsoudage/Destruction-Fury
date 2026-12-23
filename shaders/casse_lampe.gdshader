shader_type spatial;
render_mode unshaded, shadows_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
// Ce qui brille dans l'atelier de la Casse auto : tubes, vitre du bureau, projecteur, ampoule de la baladeuse.
//   COLOR.rgb : couleur (racine carrée du linéaire) ; UV.x : force ; UV.y = 1 : le tube qui hoquette.

uniform float flick = 1.0;

void fragment() {
	ALBEDO = df_out(COLOR.rgb * COLOR.rgb * UV.x * mix(1.0, flick, UV.y));
}
