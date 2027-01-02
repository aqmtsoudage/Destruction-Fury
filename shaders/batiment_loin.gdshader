shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx;
// Banque de bâtiments : boîte de loin, 60 triangles au plus (voir inc/batiment.gdshaderinc).
#define LOT 2
#include "res://shaders/inc/batiment.gdshaderinc"

uniform sampler2D a_c : filter_linear_mipmap_anisotropic, repeat_disable;

void fragment() {
	if (v_f > 0.0 && v_f < 1.0 && fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) >= v_f) {
		discard;
	}
	vec4 c = texture(a_c, UV);
	float a = textureLod(a_c, (floor(UV * 512.0) + 0.5) / 512.0, 0.0).a * 255.0, vitre = step(a, 199.5);      // opacité : teinte du mur, des volets, ou numéro de fenêtre
	vec3 b = lineaire(c.rgb), em = vec3(0.0);
	b *= a > 245.0 ? v_m.rgb : a < 225.0 && a > 205.0 ? v_v.rgb : vec3(1.0);
#ifdef USINE
	em = a > 199.5 && a < 207.0 ? b * nuit * 2.6 : em;
#endif
	if (vitre > 0.5) {
		b = min(b, vec3(0.05));
		float i = floor(a + 0.5), h = hasard(vec2(i, v_d.z * 61.0));
		em = vec3(0.9, 0.62, 0.33) * (0.6 + 0.6 * h) * step(hasard(vec2(i + 7.0, v_d.z * 83.0)), v_v.w) * nuit;
	}
	float d = couche((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz, v_d, 0.5, 0.5) * (1.0 - vitre);
	ALBEDO = df_out(mix(b, depot, d));
	ROUGHNESS = mix(0.9, 0.12, vitre);
	SPECULAR = mix(0.5, 0.9, vitre);
	AO = 1.0;
	EMISSION = df_out(em + vitre * reflet(NORMAL, VIEW, INV_VIEW_MATRIX));
}
