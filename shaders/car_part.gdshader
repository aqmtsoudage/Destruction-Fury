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
#include "res://shaders/car_fold.gdshaderinc"
varying vec3 ck_pos;

uniform vec3 albedo : source_color = vec3(0.5);
uniform float metallic = 0.0;
uniform float roughness = 0.6;
uniform bool occ = true;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform float burn = 0.0;
uniform bool tex_on = false;                   // matériau à image (verre de phare) : couleur et émission
uniform sampler2D tex : source_color, hint_default_white, filter_linear_mipmap;
void vertex() {
	vec3 lp = VERTEX + lpos_off;
	ck_pos = lp;
	fold_vertex(VERTEX, NORMAL);
	v_dmg = 0.0;
	v_crs = 0.0;
	if (dent_k > 0.5) {
		vec2 dmc = dent_vertex(VERTEX, NORMAL, lp);
		v_dmg = dmc.x;
		v_crs = dmc.y;
		// Petit morceau tout au bout de la voiture (UV2.x : 1 devant, 2 derrière) : tombé quand ce bout est écrasé de plus de 30 cm.
		if (UV2.x > 0.5 && (UV2.x < 1.5 ? crush.x : crush.y) > 0.3) {
			VERTEX = vec3(0.0);
		}
	}
}

void fragment() {
	if (ck_cut && ck_window(ck_pos)) {
		discard;
	}
	float d = clamp(v_dmg, 0.0, 1.0);
	vec3 tx = tex_on ? texture(tex, UV).rgb : vec3(1.0);
	vec3 c = albedo * tx * (occ ? COLOR.rgb : vec3(1.0));
	ALBEDO = c * (1.0 - d * 0.35) * mix(vec3(1.0), vec3(0.06), burn);
	METALLIC = metallic * (1.0 - d * 0.4);
	ROUGHNESS = clamp(roughness + d * 0.3, 0.0, 1.0);
	vec3 em = emission * tx * emission_energy * (1.0 - burn);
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
