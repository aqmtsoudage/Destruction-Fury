// Métaux des voitures qui ne passent pas par la peinture ni car_part (jantes, moyeux, disques de
// frein, chromes des pièces) : équivaut à un StandardMaterial3D métallique (couleur, texture,
// normale, métal, rugosité) mais avec les faux reflets de car_env.gdshaderinc, car en rendu
// Compatibilité (navigateur, téléphone) il n'y a pas de sonde de reflets et un métal sans reflet
// est noir. trous = 1 : les pixels très sombres de la texture sont des vides (jante à 6 trous : on
// voit le disque de frein derrière). disc = 1 : stries concentriques du disque de frein (UV du fond
// d'un cylindre, voir WheelMesh).
shader_type spatial;
render_mode cull_back;

#include "res://shaders/car_env.gdshaderinc"

uniform vec3 albedo : source_color = vec3(0.7);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform bool use_tex = false;
uniform bool use_nrm = false;
uniform bool occ = false;        // la couleur des sommets est l'occlusion du modèle
uniform float metallic = 0.5;    // métal pour la lumière directe (assez bas pour que la teinte reste visible à l'ombre)
uniform float rmet = 0.9;        // métal pour les reflets (celui du matériau d'origine)
uniform float roughness = 0.3;
uniform float trous = 0.0;
uniform float disc = 0.0;
uniform float rusty = 0.0;
uniform float shade = 1.0;       // 0 : sombre (intérieur d'une roue arrachée), 1 : normal

void fragment() {
	vec3 c = albedo;
	float rg = roughness;
	if (use_tex) {
		vec3 t = texture(albedo_tex, UV).rgb;
		if (trous > 0.5 && dot(t, vec3(0.3333)) < 0.085) {
			discard;
		}
		c *= t;
	}
	if (disc > 0.5) {
		// Disque de frein : stries fines et bande de moyeu sombre au centre.
		float r = length(UV - 0.5) * 2.0;
		float st = 0.5 + 0.5 * sin(r * 140.0);
		c *= mix(0.78, 1.08, st) * (1.0 - 0.55 * (1.0 - smoothstep(0.26, 0.34, r)));
		rg = mix(roughness, roughness + 0.25, st);
	}
	if (occ) {
		c *= COLOR.rgb;
	}
	c *= shade;
	ALBEDO = c;
	METALLIC = metallic;
	ROUGHNESS = clamp(rg, 0.0, 1.0);
	if (use_nrm) {
		// Relief de la jante : la normale est calculée ici (et pas par NORMAL_MAP) pour que les
		// reflets en profitent aussi.
		vec3 nm = texture(normal_tex, UV).rgb * 2.0 - 1.0;
		NORMAL = normalize(TANGENT * nm.x + BINORMAL * nm.y + NORMAL * nm.z);
	}
	vec3 em = vec3(0.0);
	if (env_k > 0.0 && FRONT_FACING) {
		float x = 1.0 - clamp(dot(NORMAL, normalize(VIEW)), 0.0, 1.0);
		float x5 = x * x * x * x * x;
		vec3 f0 = mix(vec3(0.04), df_in(c), rmet);
		vec3 f = (f0 + (vec3(1.0) - f0) * x5) * (1.0 - clamp(rg, 0.0, 1.0) * 0.8) * shade;
		em = df_out(car_env(NORMAL, VIEW, INV_VIEW_MATRIX, clamp(rg, 0.0, 1.0) * 4.0) * f * env_k);
	}
	EMISSION = em;
}
