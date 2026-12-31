// Touffes d'herbe (jeu web : 3 quads croisés, alphaTest .5, normales vers le haut, balancement
// au vent « sway »). Une touffe se couche là où la terre est retournée ou creusée
// (flat_mask, tenu à jour par scripts/arena/ground_marks.gd) : abaissée de 4 cm, penchée de
// 0,9 rad, hauteur × 0,35 (tuftUpd du jeu web).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx, skip_vertex_transform, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D tuft_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D flat_mask : filter_nearest, repeat_disable, hint_default_black;      // sans image : aucune couchée
uniform vec2 g_origin = vec2(77.0, 52.0);
uniform vec2 g_size = vec2(154.0, 104.0);
uniform float wind = 0.3;
uniform vec4 pied = vec4(0.0);    // bois : couleur linéaire du sol peint que prend le pied de la touffe (a : force)
uniform float feuille = 0.0;      // au-delà de Low : lumière qui traverse le brin à contre-jour, pied à l'ombre, vagues de rafale
uniform float soleil = 1.0;       // sa force : 0 la nuit, moins sous les nuages
uniform vec3 key_dir = vec3(0.0, 1.0, 0.0);      // vers le soleil (Weather)
uniform float reflet = 1.0;       // Stade, Clairière : soleil bas, le reflet rasant blanchissait l'herbe sèche
uniform bool pied_dechire = false; // cartes simples (îlots du Parking) : bords fondus et pied déchiqueté
uniform bool lumiere_haut = false; // cartes couchées des îlots : éclairées comme une carte droite, sinon elles noircissent
uniform float base_ombre = 0.62;  // ombre du pied (0,85 pour la pelouse dense : ses cartes basses restent claires)
uniform bool use_on = false;      // pelouse dense : usure d'après le creux des ornières (tuftUpd du jeu web)
uniform sampler2D rut_tex : filter_linear, repeat_disable, hint_default_black;      // profondeur d'ornière (1 = 255 mm)
uniform bool sur_vert = false;    // bois : aucune touffe là où le sol peint est de la terre (pistes, traces)
uniform sampler2D sol_col : source_color, filter_linear, repeat_disable;

varying vec3 v_n;
varying float v_tr;
varying flat vec3 v_use;          // teinte de la touffe foulée, jaunie puis brunie

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	mat3 m = mat3(MODEL_MATRIX);
	float f = step(0.5, textureLod(flat_mask, (o.xz + g_origin) / g_size, 0.0).r);
	// Pelouse dense : trois paliers d'usure d'après le creux le plus profond au pied (centre et deux points à 30 cm) et
	// la terre retournée ; la touffe se penche, raccourcit, se serre et brunit. Seule l'image change, pas l'adhérence.
	int n_use = 0;
	v_use = vec3(1.0);
	if (use_on) {
		vec2 u = (o.xz + g_origin) / g_size;
		vec2 du = vec2(0.21) / g_size;
		float dp = 0.255 * max(textureLod(rut_tex, u, 0.0).r, max(textureLod(rut_tex, u + du, 0.0).r, textureLod(rut_tex, u - du, 0.0).r));
		n_use = dp > 0.016 ? 3 : dp > 0.01 ? 2 : dp > 0.003 || f > 0.5 ? 1 : 0;
		f = 0.0;
	}
	vec3 v = VERTEX;
	if (sur_vert) {
		vec3 gp = textureLod(sol_col, (o.xz + g_origin) / g_size, 0.0).rgb;
		v *= smoothstep(0.65, 0.83, gp.g / max(gp.r, 0.002));
	}
	float ph = o.x * 0.31 + o.z * 0.17;
	float k = max(v.y + 1.0, 0.0) * (0.012 + wind * 0.05);
	v.x += sin(TIME * (1.1 + wind) + ph) * k;
	v.z += cos(TIME * 0.9 + ph * 1.3) * k * 0.6;
	vec3 pli = vec3(0.0);
	if (feuille > 0.5) {      // fronts de rafale qui traversent la pelouse, tous les brins du même côté
		float gu = max(sin(dot(o.xz, vec2(0.094, -0.034)) * 2.2 - TIME * 0.79 + sin(o.z * 0.11) * 1.3), 0.0);
		gu *= gu * max(v.y, 0.0) * (0.12 + wind * 0.55);
		pli = vec3(gu, -gu * 0.3, -gu * 0.36);
	}
	v.y *= mix(1.0, 0.35, f);
	float tilt = f > 0.5 ? 0.9 : 0.0;
	float drop = f > 0.5 ? 0.04 : 0.0;
	if (n_use > 0) {
		float tw = n_use == 1 ? 0.98 : n_use == 2 ? 0.82 : 0.55;
		v *= vec3(tw, n_use == 1 ? 0.6 : n_use == 2 ? 0.4 : 0.22, tw);
		tilt = n_use == 1 ? 0.06 : n_use == 2 ? 0.1 : 0.12;
		drop = 0.012 * float(n_use);
		v_use = n_use == 1 ? vec3(0.93, 0.86, 0.66) : n_use == 2 ? vec3(0.98, 0.82, 0.55) : vec3(1.0, 0.78, 0.5);
	}
	vec3 w = m * v + pli;
	vec3 n = lumiere_haut ? vec3(0.0, 1.0, 0.0) : m * vec3(0.0, 1.0, 0.0);
	if (tilt > 0.0) {
		float c = cos(tilt), s = sin(tilt);
		w = vec3(w.x, w.y * c - w.z * s, w.y * s + w.z * c);
		n = vec3(n.x, n.y * c - n.z * s, n.y * s + n.z * c);
		o.y -= drop;
	}
	VERTEX = (VIEW_MATRIX * vec4(o + w, 1.0)).xyz;
	v_n = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	NORMAL = v_n;
	v_tr = max(dot(normalize(o + w - CAMERA_POSITION_WORLD), key_dir), 0.0) * sqrt(soleil);
}

void fragment() {
	vec4 t = texture(tuft_tex, UV);
	vec3 c = df_in(t.rgb);
	c = mix(c, mix(pied.rgb, c, 0.45 + 0.55 * smoothstep(0.0, 0.55, 1.0 - UV.y)), pied.a);
	if (feuille > 0.5) {
		float h = 1.0 - UV.y;
		c *= mix(base_ombre, 1.1, smoothstep(0.0, 0.6, h)) * (1.0 + v_tr * v_tr * h * vec3(1.3, 1.45, 0.35));
	}
	ALBEDO = df_out(c * COLOR.rgb * v_use);
	// Découpe sur un pixel, répartie sur les échantillons du MSAA (a2c du jeu web) : 0,1 + 0,4 = bord à 0,5.
	// De loin, l'opacité est relevée : les brins fins disparaissaient dans les petites tailles de l'image.
	vec2 e = fwidth(UV) * vec2(textureSize(tuft_tex, 0));
	ALPHA = min(t.a * (1.0 + 0.3 * clamp(log2(max(max(e.x, e.y), 1.0)), 0.0, 5.0)), 1.0);
	if (pied_dechire) {
		ALPHA *= smoothstep(0.0, 0.3, min(UV.x, 1.0 - UV.x))
			* smoothstep(0.0, 0.05, 1.0 - UV.y - 0.17 * fract(sin(floor(UV.x * 53.0) * 12.9898) * 43758.5453));
	}
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;      // sinon découpe franche au bord
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 0.9;
	SPECULAR = 0.5 * reflet;
	METALLIC = 0.0;
	NORMAL = normalize(v_n);
}
