// Garnitures, chromes et pièces fixes de la caisse (groupes static et btrim des modèles), avec les
// mêmes déformations que la carrosserie (car_dent.gdshaderinc) : poignées, enjoliveurs, entourages
// de phares et calandres suivent les bosses et la zone de déformation au lieu de rester en l'air.
// Équivaut aux matériaux StandardMaterial3D de CarMats (couleur sRGB, métal, rugosité,
// couleur des sommets = occlusion si occ, émission). Un exemplaire par voiture et par matériau.
// La pièce s'éraille là où la tôle est abîmée (plus mate et plus sombre).
shader_type spatial;

#include "res://shaders/car_dent.gdshaderinc"

uniform vec3 albedo : source_color = vec3(0.5);
uniform float metallic = 0.0;
uniform float roughness = 0.6;
uniform bool occ = true;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform float burn = 0.0;

void vertex() {
	vec2 dmc = dent_vertex(VERTEX, NORMAL, VERTEX);
	v_dmg = dmc.x;
	v_crs = dmc.y;
}

void fragment() {
	float d = clamp(v_dmg, 0.0, 1.0);
	vec3 c = albedo * (occ ? COLOR.rgb : vec3(1.0));
	ALBEDO = c * (1.0 - d * 0.35) * mix(vec3(1.0), vec3(0.06), burn);
	METALLIC = metallic * (1.0 - d * 0.4);
	ROUGHNESS = clamp(roughness + d * 0.3, 0.0, 1.0);
	EMISSION = emission * emission_energy * (1.0 - burn);
}
