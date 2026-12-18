// Garnitures, chromes et pièces fixes de la caisse (groupes static et btrim des modèles), avec les
// mêmes déformations que la carrosserie (car_dent.gdshaderinc) : poignées, enjoliveurs, entourages
// de phares et calandres suivent les bosses et la zone de déformation au lieu de rester en l'air.
// Équivaut aux matériaux StandardMaterial3D de CarMats (couleur sRGB, métal, rugosité,
// couleur des sommets = occlusion si occ, émission). Un exemplaire par voiture et par matériau.
// La pièce s'éraille là où la tôle est abîmée (plus mate et plus sombre).
shader_type spatial;

#include "res://shaders/car_dent.gdshaderinc"
#include "res://shaders/car_env.gdshaderinc"
#include "res://shaders/cockpit_window.gdshaderinc"
varying vec3 ck_pos;

uniform vec3 albedo : source_color = vec3(0.5);
uniform float metallic = 0.0;
uniform float roughness = 0.6;
uniform bool occ = true;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform float burn = 0.0;
// Paramètres du matériau partagé des pièces fixes, ou de la copie propre à un ouvrant.
// Morceau porté par un ouvrant ou une pièce (car_damage.gd : _support) : son nœud est dans le groupe de l'ouvrant ;
// lpos_off rend la position d'origine du sommet (bosses), pfold le pli du capot ou du coffre (comme car_paint),
// dent_k = 0 sur une pièce rigide (déplacée en bloc par car_damage.gd).
uniform vec3 lpos_off = vec3(0.0);
uniform vec4 pfold = vec4(0.0);
uniform float dent_k = 1.0;

// Même pli que car_paint.gdshader (fold_rot).
void fold_rot(inout vec3 v, inout vec3 n, float zc, float sg, float a, float z0) {
	float w = smoothstep(-0.05, 0.1, (z0 - zc) * sg);
	float an = a * w;
	float c = cos(an);
	float s = sin(an);
	float dz = (v.z - zc) * sg;
	float nz = n.z * sg;
	float vy = v.y * c + dz * s;
	float vz = dz * c - v.y * s;
	float ny = n.y * c + nz * s;
	float nz2 = nz * c - n.y * s;
	v.y = vy;
	v.z = zc + sg * vz;
	n.y = ny;
	n.z = sg * nz2;
}

void vertex() {
	vec3 lp = VERTEX + lpos_off;
	ck_pos = lp;
	if (pfold.y != 0.0 || pfold.w != 0.0) {
		float sg = pfold.x < 0.0 ? -1.0 : 1.0;
		float z0 = VERTEX.z;
		fold_rot(VERTEX, NORMAL, pfold.x + sg * pfold.z, sg, pfold.w, z0);
		fold_rot(VERTEX, NORMAL, pfold.x, sg, pfold.y, z0);
	}
	v_dmg = 0.0;
	v_crs = 0.0;
	if (dent_k > 0.5) {
		vec2 dmc = dent_vertex(VERTEX, NORMAL, lp);
		v_dmg = dmc.x;
		v_crs = dmc.y;
	}
}

void fragment() {
	if (ck_cut && ck_window(ck_pos)) {
		discard;
	}
	float d = clamp(v_dmg, 0.0, 1.0);
	vec3 c = albedo * (occ ? COLOR.rgb : vec3(1.0));
	ALBEDO = c * (1.0 - d * 0.35) * mix(vec3(1.0), vec3(0.06), burn);
	METALLIC = metallic * (1.0 - d * 0.4);
	ROUGHNESS = clamp(roughness + d * 0.3, 0.0, 1.0);
	vec3 em = emission * emission_energy * (1.0 - burn);
	if (env_k > 0.0 && FRONT_FACING) {
		// Faux reflets (rendu sans sonde) : le chrome et les garnitures métalliques reflètent le ciel,
		// la teinte du métal ; un peu de vernis sur le reste. Rien sur la pièce brûlée.
		float rg = clamp(roughness + d * 0.3, 0.0, 1.0);
		float m = metallic * (1.0 - d * 0.4);
		float ra = occ ? clamp(1.0 - (1.0 - COLOR.r) / 0.6 * 0.85, 0.0, 1.0) : 1.0;
		vec3 f0 = mix(vec3(0.04), c, m);
		float x = 1.0 - clamp(dot(NORMAL, normalize(VIEW)), 0.0, 1.0);
		float x5 = x * x * x * x * x;
		vec3 f = (f0 + (vec3(1.0) - f0) * x5) * (1.0 - rg * 0.85) * (1.0 - burn) * ra;
		em += car_env(NORMAL, VIEW, INV_VIEW_MATRIX, rg * 4.0) * f * (m > 0.5 ? 1.6 : ENV_GAIN * 0.5) * env_k;
	}
	EMISSION = em;
}
