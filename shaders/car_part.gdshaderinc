// Corps de car_part.gdshader (une pièce) et de car_lot.gdshader (LOT : toutes les pièces d'une voiture en un seul dessin).
// Lot : UV2.y = rang de la pièce + 1 ; ses réglages sont dans lq (CarLot, 8 vecteurs par pièce) :
//   0 à 2 lignes de sa matrice dans le repère de la caisse (nulle : pièce partie ou cachée, repliée en un point),
//   3 lpos_off et dent_k (+ 2 si la pièce projette son ombre), 4 pfold, 5 couleur et métal, 6 émission (énergie comprise) et rugosité,
//   7 occlusion (0 ou 1), image (0 aucune, 1 phare, 2 feu arrière ; 3 et 4 : les mêmes, ajoutées à l'émission), noircie en
//     brûlant (0 ou 1 ; énergie de l'image si elle s'ajoute), métal des reflets de
//     car_metal.gdshader (-1 : reflets de car_part, -1,25 : de même, et la neige s'y pose ; -2 : sans reflet, StandardMaterial3D peu métallique ou habitacle).
#include "res://shaders/car_dent.gdshaderinc"
#include "res://shaders/car_snow.gdshaderinc"
#include "res://shaders/car_env.gdshaderinc"
#include "res://shaders/car_fold.gdshaderinc"
#ifdef LOT
uniform vec4 lq[512];
instance uniform float ombre = 0.0;            // 1 : passe d'ombre, seulement les pièces qui projettent la leur
uniform float burn = 0.0;
uniform sampler2D tex : source_color, hint_default_white, filter_linear_mipmap;
uniform sampler2D tex2 : source_color, hint_default_white, filter_linear_mipmap;
varying flat vec4 v_col;
varying flat vec4 v_emi;
varying flat vec4 v_opt;
#else
#include "res://shaders/cockpit_window.gdshaderinc"
varying vec3 ck_pos;
uniform bool snowy = false;                    // garniture extérieure : la neige s'y pose (Alaska)

uniform vec3 albedo : source_color = vec3(0.5);
uniform float metallic = 0.0;
uniform float roughness = 0.6;
uniform bool occ = true;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform float burn = 0.0;
uniform bool tex_on = false;                   // matériau à image (verre de phare) : couleur et émission
uniform sampler2D tex : source_color, hint_default_white, filter_linear_mipmap;
#endif

uniform bool snow_fin = true;                  // faux en Low : un seul bruit
uniform float tab_z = -100.0;                  // tablier d'une coque modelée : le moteur (dent_k + 4) s'écrase contre lui, jamais au travers
varying vec3 v_sp;

void vertex() {
#ifdef LOT
	int li = int(UV2.y - 0.5) * 8;
	vec4 l3 = lq[li + 3];
	vec4 pf = lq[li + 4];
	float kd = l3.w;
	float vu = ombre > 0.5 && mod(l3.w, 4.0) < 1.5 ? 0.0 : 1.0;
	vec3 lp = VERTEX + l3.xyz;
	v_col = lq[li + 5];
	v_emi = lq[li + 6];
	v_opt = lq[li + 7];
#else
	vec4 pf = pfold;
	float kd = dent_k;
	vec3 lp = VERTEX + lpos_off;
	ck_pos = lp;
#endif
	fold_vertex(VERTEX, NORMAL, pf);
	v_dmg = 0.0;
	v_crs = 0.0;
	if (mod(kd, 2.0) > 0.5) {
		vec3 vr = VERTEX;
		vec2 dmc = dent_vertex(VERTEX, NORMAL, lp);
		v_dmg = dmc.x;
		v_crs = dmc.y;
		if (kd > 3.5) {
			float x1 = 0.0;
			float x2 = 0.0;
			// Un point retenu suit celui du tablier qu'il avait en face, de côté comme en long (même règle que CH_FW dans le jeu web).
			// Marge : le tablier plie par facettes de 16 cm, sa tôle passe devant le point exact ; nulle au repos.
			vec3 w = dent_disp(vec3(lp.xy, tab_z), x1, x2);
			float z = tab_z + w.z + 0.7 * abs(w.z) + 0.035 * smoothstep(0.0, 0.05, vr.z - VERTEX.z + abs(w.z));
			float t = smoothstep(0.0, 0.35, VERTEX.z - z);
			VERTEX = vec3(mix(vr.xy + w.xy, VERTEX.xy, t), max(VERTEX.z, z));
		}
		// Habitacle d'une coque modelée (UV2.x : 4 + demi-largeur de la caisse, 8 + hauteur du toit) : jamais au travers de la
		// tôle qui le couvre, si enfoncée soit-elle (même règle que CH_MUR dans le jeu web). Marge : 1 cm, un cinquième de l'écart
		// au repos et un huitième de l'enfoncement, car la tôle fait des vagues entre deux points d'un panneau.
		if (UV2.x > 3.0) {
			float x1 = 0.0;
			float x2 = 0.0;
			if (UV2.x > 7.0) {
				float w = UV2.x - 8.0;
				float g = w - lp.y;
				float q = dent_disp(vec3(lp.x, w, lp.z), x1, x2).y;
				VERTEX.y = min(VERTEX.y, vr.y + q + 0.12 * min(q, 0.0) + g - min(g, 0.01 + 0.2 * g));
			} else {
				float s = lp.x < 0.0 ? -1.0 : 1.0;
				float w = UV2.x - 4.0;
				float g = w - abs(lp.x);
				float q = s * dent_disp(vec3(s * w, lp.yz), x1, x2).x;
				VERTEX.x = vr.x + s * min(s * (VERTEX.x - vr.x), q + 0.12 * min(q, 0.0) + g - min(g, 0.01 + 0.2 * g));
			}
		}
		// Petit morceau tout au bout de la voiture (UV2.x : 1 devant, 2 derrière) : tombé quand ce bout est écrasé de plus de 30 cm.
		if (UV2.x > 0.5 && UV2.x < 2.5 && (UV2.x < 1.5 ? crush.x : crush.y) > 0.3) {
			VERTEX = vec3(0.0);
		}
	}
	v_snow = vec2(0.0);
	v_sp = lp;
#ifdef LOT
	if (df_car_snow > 0.0 && v_opt.w < -1.1 && v_opt.w > -1.5) {
		v_snow = vec2(snow_amount(lp, (MODEL_MATRIX * vec4(lq[li].y, lq[li + 1].y, lq[li + 2].y, 0.0)).xyz), NORMAL.y);
	}
#else
	if (snowy && df_car_snow > 0.0) {
		v_snow = vec2(snow_amount(lp, MODEL_MATRIX[1].xyz), NORMAL.y);
	}
#endif
#ifdef LOT
	vec4 v1 = vec4(VERTEX, 1.0);
	vec4 r0 = lq[li];
	vec4 r1 = lq[li + 1];
	vec4 r2 = lq[li + 2];
	VERTEX = vec3(dot(r0, v1), dot(r1, v1), dot(r2, v1)) * vu;
	NORMAL = vec3(dot(r0.xyz, NORMAL), dot(r1.xyz, NORMAL), dot(r2.xyz, NORMAL));
#endif
}

void fragment() {
#ifdef LOT
	vec3 albedo = v_col.rgb;
	float metallic = v_col.a;
	float roughness = v_emi.a;
	bool occ = v_opt.x > 0.5;
	bool lens = v_opt.y > 2.5;                 // feu (StandardMaterial3D) : l'image s'ajoute à l'émission
	float brn = lens ? 0.0 : burn * v_opt.z;
	vec3 ta = texture(tex, UV).rgb;
	vec3 tb = texture(tex2, UV).rgb;
	vec3 tx = v_opt.y < 0.5 ? vec3(1.0) : (int(v_opt.y + 0.5) % 2 == 1 ? ta : tb);
#else
	if (ck_cut && ck_window(ck_pos)) {
		discard;
	}
	float brn = burn;
	vec3 tx = tex_on ? texture(tex, UV).rgb : vec3(1.0);
#endif
	float d = clamp(v_dmg, 0.0, 1.0);
	vec3 c = albedo * tx * (occ ? COLOR.rgb : vec3(1.0));
	float sn = 0.0;
	if (df_car_snow > 0.0 && v_snow.x > 0.0 && FRONT_FACING) {
		sn = snow_cover(v_sp, v_snow.y, v_snow.x, snow_fin);
	}
	ALBEDO = mix(c * (1.0 - d * 0.35) * mix(vec3(1.0), vec3(0.06), brn), SNOW_COL, sn);
	METALLIC = metallic * (1.0 - d * 0.4) * (1.0 - sn);
	ROUGHNESS = mix(clamp(roughness + d * 0.3, 0.0, 1.0), 0.95, sn);
#ifdef LOT
	vec3 em = lens ? v_emi.rgb + tx * v_opt.z : v_emi.rgb * tx * (1.0 - brn);
#else
	vec3 em = emission * tx * emission_energy * (1.0 - brn);
#endif
#ifdef LOT
	if (v_opt.w >= 0.0) {
		// Pièce en métal brillant du rendu Compatibilité : mêmes reflets que car_metal.gdshader.
		if (env_k > 0.0 && FRONT_FACING) {
			float x = 1.0 - clamp(dot(NORMAL, normalize(VIEW)), 0.0, 1.0);
			vec3 f0 = mix(vec3(0.04), df_in(c), v_opt.w);
			vec3 f = (f0 + (vec3(1.0) - f0) * x * x * x * x * x) * (1.0 - clamp(roughness, 0.0, 1.0) * 0.8);
			em = car_add(em, car_env(NORMAL, VIEW, INV_VIEW_MATRIX, clamp(roughness, 0.0, 1.0) * 4.0) * f * env_k);
		}
	}
	if (v_opt.w < 0.0 && v_opt.w > -1.5 && env_k > 0.0 && FRONT_FACING) {
#else
	if (env_k > 0.0 && FRONT_FACING) {
#endif
		// Faux reflets (rendu sans sonde) : le chrome et les garnitures métalliques reflètent le ciel,
		// la teinte du métal ; un peu de vernis sur le reste. Rien sur la pièce brûlée.
		float rg = clamp(roughness + d * 0.3, 0.0, 1.0);
		float m = metallic * (1.0 - d * 0.4);
		float oc = COLOR.a < 0.998 ? COLOR.a : COLOR.r;      // moteur modelé : teinte dans les sommets, occlusion dans l'alpha
		float ra = occ ? clamp(1.0 - (1.0 - oc) / 0.6 * 0.85, 0.0, 1.0) : 1.0;
		vec3 f0 = mix(vec3(0.04), df_in(c), m);
		float x = 1.0 - clamp(dot(NORMAL, normalize(VIEW)), 0.0, 1.0);
		float x5 = x * x * x * x * x;
		vec3 f = (f0 + (vec3(1.0) - f0) * x5) * (1.0 - rg * 0.85) * (1.0 - brn) * ra * (1.0 - sn);
		em = car_add(em, car_env(NORMAL, VIEW, INV_VIEW_MATRIX, rg * 4.0) * f * (m > 0.5 ? 1.0 : ENV_GAIN) * env_k);
	}
	EMISSION = em;
}
