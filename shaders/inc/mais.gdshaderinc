// Corps commun du maïs (corn.gdshader, corn_feuille.gdshader) : couleur par sommet, normales tournées vers le ciel (les
// deux faces d'une feuille reçoivent la même lumière), pied sombre, rafales qui couchent les cimes par vagues et
// montrent le dessous pâle des feuilles. INSTANCE_CUSTOM : r couché par une voiture, g teinte, b plant sec (lisière).
// Contre-jour : ce que la feuille laisse passer quand on regarde vers le soleil, calculé au sommet (ni lampe ni passe) ;
// soleil_c, réglé par corn.gd, est nul la nuit. Même construction que CORNF dans docs/index.html.
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/front.gdshaderinc"

// Plant plein à moins de rayon m de repere (la caméra, à plat) : le lot des plants découpés le dessine déjà (corn.gd),
// ses sommets sont réunis en un point. Rayon un peu différent d'un plant à l'autre : pas d'anneau visible.
uniform float rayon = 0.0;
uniform vec2 repere = vec2(1e9);
uniform float contre = 0.0;                     // part du contre-jour du plant sans image (épaisseur moyenne)
uniform vec3 soleil_dir = vec3(0.0, 1.0, 0.0);
uniform vec3 soleil_c = vec3(0.0);
#ifdef FEUILLE
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)
// Données, pas des couleurs : rouge la clarté (0,5 = ×1), vert le sec, bleu la lumière traversante, alpha la découpe.
uniform sampler2D image : filter_linear_mipmap_anisotropic, repeat_disable;
#endif

varying vec3 v_tint;
varying vec3 v_tr;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float lay = INSTANCE_CUSTOM.r;
	float y = max(VERTEX.y - o.y, 0.0), k = y * y * (1.0 - lay);
	float g = df_front.w * front_gust(o.xz), ph = o.x * 0.35 + o.z * 0.21;
	VERTEX.xz += df_front2.xy * k * (0.02 * df_front.w + 0.085 * g);
	VERTEX.x += sin(TIME * 1.7 + ph) * k * 0.011;
	VERTEX.z += cos(TIME * 1.4 + ph) * k * 0.008;
	VERTEX.y -= k * 0.035 * g;
	vec3 dry = vec3(dot(COLOR.rgb, vec3(0.5))) * vec3(1.75, 1.3, 0.72);
	v_tint = mix(COLOR.rgb, dry, INSTANCE_CUSTOM.b) * (0.8 + 0.4 * INSTANCE_CUSTOM.g);
	v_tint *= mix(1.0, 0.72, lay) * (1.0 + 0.55 * g * smoothstep(0.9, 2.0, y));
	v_tint *= vec3(1.10, 0.97, 0.78) * front_light(o.xz);       // fin d'été : le vert tire sur la paille
	float c = max(dot(normalize(VERTEX - CAMERA_POSITION_WORLD), soleil_dir), 0.0);
	v_tr = soleil_c * (c * c * c) * (1.0 - lay);
	if (distance(o.xz, repere) * (0.9 + 0.2 * INSTANCE_CUSTOM.g) < rayon) {
		VERTEX = o;
	}
}

void fragment() {
	vec3 teinte = v_tint;
#ifdef FEUILLE
	vec4 lf = texture(image, UV);
	vec2 q = UV * 512.0;
	float l = 0.5 * log2(max(max(dot(dFdx(q), dFdx(q)), dot(dFdy(q), dFdy(q))), 1.0));
	teinte = mix(v_tint, vec3(dot(v_tint, vec3(0.5))) * vec3(1.75, 1.3, 0.72), lf.g) * (lf.r * 2.0);
	// Le seuil de découpe baisse avec les mipmaps : les feuilles ne s'amincissent pas au loin.
	ALPHA = min(lf.a * (1.0 + 0.3 * l), 1.0);
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	EMISSION = df_out(teinte * v_tr * lf.b);
#else
	EMISSION = df_out(teinte * v_tr * contre);
#endif
	ALBEDO = df_out(teinte);
	ROUGHNESS = 0.9;
	SPECULAR = 0.0;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;       // le moteur a retourné la normale de la face arrière : on garde celle du sommet
	}
}
