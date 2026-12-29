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

varying vec3 v_n;
varying float v_tr;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	mat3 m = mat3(MODEL_MATRIX);
	float f = step(0.5, textureLod(flat_mask, (o.xz + g_origin) / g_size, 0.0).r);
	vec3 v = VERTEX;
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
	vec3 w = m * v + pli;
	vec3 n = m * vec3(0.0, 1.0, 0.0);
	if (f > 0.5) {
		float c = cos(0.9), s = sin(0.9);
		w = vec3(w.x, w.y * c - w.z * s, w.y * s + w.z * c);
		n = vec3(n.x, n.y * c - n.z * s, n.y * s + n.z * c);
		o.y -= 0.04;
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
		c *= mix(0.62, 1.1, smoothstep(0.0, 0.6, h)) * (1.0 + v_tr * v_tr * h * vec3(1.3, 1.45, 0.35));
	}
	ALBEDO = df_out(c * COLOR.rgb);
	// Découpe sur un pixel, répartie sur les échantillons du MSAA (a2c du jeu web) : 0,1 + 0,4 = bord à 0,5.
	// De loin, l'opacité est relevée : les brins fins disparaissaient dans les petites tailles de l'image.
	vec2 e = fwidth(UV) * vec2(textureSize(tuft_tex, 0));
	ALPHA = min(t.a * (1.0 + 0.3 * clamp(log2(max(max(e.x, e.y), 1.0)), 0.0, 5.0)), 1.0);
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;      // sinon découpe franche au bord
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 0.9;
	SPECULAR = 0.5 * reflet;
	METALLIC = 0.0;
	NORMAL = normalize(v_n);
}
