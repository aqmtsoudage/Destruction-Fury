// Parking (ParkingZone), nuit : « heure bleue ». Bande cylindrique autour de l'horizon, bleu profond en
// bas, qui s'efface en montant : les hangars et la cheminée s'y découpent en silhouette. Sans brouillard.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 low : source_color = vec3(0.22, 0.33, 0.55);
uniform vec3 high : source_color = vec3(0.07, 0.11, 0.22);
varying float wy;

void vertex() {
	wy = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	float t = clamp(wy / 80.0, 0.0, 1.0);
	ALBEDO = df_out(mix(df_in(low), df_in(high), sqrt(t)));
	ALPHA = (1.0 - smoothstep(0.0, 1.0, t)) * 0.9;
}
