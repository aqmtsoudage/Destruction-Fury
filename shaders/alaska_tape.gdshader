// Alaska : rubalise et panneaux « Attention glace fragile » (scripts/arena/alaska_thin.gd, alaska_rubalise.webp).
// Lumière du moteur, plus une petite part propre (tissu clair, lisible la nuit). UV2.x : prise au vent (0 aux piquets,
// 1 au milieu d'un brin), UV2.y : 1 pour la bande (le texte se lit à l'endroit des deux côtés).
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D tape_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;

varying vec2 v_k;

void vertex() {
	v_k = UV2;
	float k = UV2.x;
	if (k > 0.0) {
		float x = VERTEX.x;
		VERTEX.z += k * (0.05 * sin(TIME * 5.3 + x * 1.9) + 0.03 * sin(TIME * 11.0 + x * 4.3));
		VERTEX.y += k * 0.02 * sin(TIME * 7.1 + x * 2.7);
	}
}

void fragment() {
	vec2 uv = UV;
	if (v_k.y > 0.5 && !FRONT_FACING) {
		uv.x = -uv.x;
	}
	vec3 c = df_in(texture(tape_tex, uv).rgb);
	ALBEDO = df_out(c * 0.72);
	EMISSION = df_out(c * 0.16);
	ROUGHNESS = 0.7;
	SPECULAR = 0.3;
	NORMAL = normalize(mix(FRONT_FACING ? NORMAL : -NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.35));
}
