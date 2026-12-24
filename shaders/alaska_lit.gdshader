// Arène Alaska : fenêtres et lampes pleines (pas ajoutées : elles cachent ce qu'il y a derrière), en couleur affichée.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"

global uniform vec4 df_sky;

void fragment() {
	ALBEDO = df_out(df_untonemap(min(COLOR.rgb, vec3(0.95)), df_sky.w));
}
