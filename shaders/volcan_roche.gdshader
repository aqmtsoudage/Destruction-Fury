// Le réveil du volcan : bloc de lave qui tombe (VolcanBombs) : croûte sombre et creux incandescents, couleurs affichées
// portées par les sommets.
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"

global uniform vec4 df_sky;

void fragment() {
	ALBEDO = df_out(df_untonemap(COLOR.rgb * (0.72 + 0.28 * NORMAL.y), df_sky.w));
}
