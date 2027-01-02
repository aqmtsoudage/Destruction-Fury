shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_lambert, specular_schlick_ggx, shadows_disabled;
// Banque d'usine : treillis de loin (voir inc/batiment.gdshaderinc). L'opacité de l'image est la part du pixel couverte : mêlée au fond,
// la densité ne change pas avec la distance et rien ne clignote. Même calcul que batTre dans docs/index.html.
#define LOT 2
#include "res://shaders/inc/batiment.gdshaderinc"

uniform sampler2D a_c : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 teinte0 = vec3(1.0);                                      // teintes cuites dans l'image, échangées contre celles de la copie
uniform vec3 teinte1 = vec3(1.0);

void fragment() {
	vec4 c = texture(a_c, UV);
	float a = min(c.a * 1.2, 1.0) * v_f;
	if (a < 0.004) {
		discard;
	}
	vec3 b = lineaire(c.rgb), n = normalize(b + 1e-4);
	float ro = smoothstep(0.10, 0.30, b.r - 2.5 * b.g);                  // feu rouge
	vec3 t = mix(b, b * v_v.rgb / teinte1, smoothstep(0.975, 0.992, dot(n, normalize(teinte1))));
	t = mix(t, b * v_m.rgb / teinte0, smoothstep(0.975, 0.992, dot(n, normalize(teinte0))));
	ALBEDO = df_out(mix(t, b, ro));
	ALPHA = a;
	ROUGHNESS = 0.62;
	EMISSION = df_out(b * ro * nuit * 4.0);
}
