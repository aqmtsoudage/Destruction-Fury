// Maïs du Champ de maïs au loin (scripts/arena/corn.gd, _card_mesh), au-delà de Low et hors téléphones : image des plants
// du jeu (tools/gen_mais_carte.py) sur deux plans croisés. Mêmes vent, teintes et ombre de nuage que corn.gdshader.
// Le seuil de découpe baisse avec les mipmaps : les feuilles ne s'amincissent pas au loin.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

#include "res://shaders/inc/front.gdshaderinc"

uniform sampler2D image : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// Contre-jour, comme le plant proche (inc/mais.gdshaderinc) ; soleil_c, réglé par corn.gd, est nul la nuit.
uniform vec3 soleil_dir = vec3(0.0, 1.0, 0.0);
uniform vec3 soleil_c = vec3(0.0);

varying vec3 v_tint;
varying float v_sec;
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
	v_sec = INSTANCE_CUSTOM.b;
	v_tint = vec3(0.8 + 0.4 * INSTANCE_CUSTOM.g);
	v_tint *= mix(1.0, 0.72, lay) * (1.0 + 0.55 * g * smoothstep(0.9, 2.0, y));
	v_tint *= vec3(1.10, 0.97, 0.78) * front_light(o.xz);       // fin d'été : le vert tire sur la paille
	float e = max(dot(normalize(VERTEX - CAMERA_POSITION_WORLD), soleil_dir), 0.0);
	v_tr = soleil_c * (e * e * e) * (1.0 - lay) * 0.7;
}

void fragment() {
	vec4 t = texture(image, UV);
	vec2 q = UV * 256.0;
	float l = 0.5 * log2(max(max(dot(dFdx(q), dFdx(q)), dot(dFdy(q), dFdy(q))), 1.0));
	float a = min(t.a * (1.0 + 0.45 * l), 1.0);
	vec3 c = df_in(t.rgb) * 1.22;
	c = mix(c, vec3(dot(c, vec3(0.5))) * vec3(1.75, 1.3, 0.72), v_sec) * v_tint;
	ALBEDO = df_out(c);
	EMISSION = df_out(c * v_tr);
	// Découpe répartie sur les échantillons du MSAA (a2c du jeu web) : bord à 0,5.
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 0.9;
	SPECULAR = 0.0;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;       // le moteur a retourné la normale de la face arrière : on garde celle du sommet
	}
}
