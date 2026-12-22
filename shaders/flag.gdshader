// Drapeaux au bord du toit et drapeaux tenus par le public (MultiMesh) : ondulent au vent,
// couleur par instance. wind = uWd du jeu web (0,3 + nuages x 0,5 + pluie x 0,4), t = temps du public.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, shadows_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform float wind = 0.3;
uniform float t = 0.0;

void vertex() {
	float ph = MODEL_MATRIX[3].x * 0.7 + MODEL_MATRIX[3].z * 0.3;
	VERTEX.z += sin(VERTEX.x * 3.5 - t * (5.0 + wind * 6.0) + ph) * 0.16 * VERTEX.x * (0.5 + wind);
}

void fragment() {
	ALBEDO = df_out(COLOR.rgb);
	ROUGHNESS = 0.8;
}
