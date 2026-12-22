// Parking (ParkingZone) : flaque de lumière d'un lampadaire sur l'enrobé, la nuit. Quad additif au sol,
// dégradé radial légèrement irrégulier : remplace en Low les vraies lumières (réservées à High et xHigh).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec3 col : source_color = vec3(1.0, 0.7, 0.4);
uniform float strength = 0.5;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = length(p);
	float a = pow(clamp(1.0 - d, 0.0, 1.0), 1.8);
	// Grain de l'enrobé : la lumière accroche les gravillons, pas une tache unie.
	float g = fract(sin(dot(floor(UV * 180.0), vec2(12.9898, 78.233))) * 43758.5453);
	ALBEDO = df_out(df_in(col) * a * strength * (0.82 + 0.36 * g));
}
