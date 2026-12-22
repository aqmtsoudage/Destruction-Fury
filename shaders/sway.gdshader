// Arbres et forêt qui se balancent au vent (sway() du jeu web, qualité HQ). Le haut de l'arbre
// bouge plus que le pied ; phase propre à chaque instance (MultiMesh). wind = uWd, t = temps du public.
// Couleur : albedo x couleur de sommet ou d'instance (linéaire).
shader_type spatial;
render_mode diffuse_lambert;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float wind = 0.3;
uniform float t = 0.0;

void vertex() {
	float ph = MODEL_MATRIX[3].x * 0.31 + MODEL_MATRIX[3].z * 0.17;
	float k = max(VERTEX.y + 1.0, 0.0) * (0.012 + wind * 0.05);
	VERTEX.x += sin(t * (1.1 + wind) + ph) * k;
	VERTEX.z += cos(t * 0.9 + ph * 1.3) * k * 0.6;
}

void fragment() {
	ALBEDO = df_out(df_in(albedo.rgb) * COLOR.rgb);
	ROUGHNESS = roughness;
}
