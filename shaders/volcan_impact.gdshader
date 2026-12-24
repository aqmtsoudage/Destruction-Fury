// Le réveil du volcan : lueur qui annonce une bombe de lave au sol, puis impact qui refroidit (VolcanBombs). UV : place dans
// le disque du souffle, 1 au bord ; a : secondes depuis l'impact, négatif avant. Mêmes formules que le jeu web (VOB).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"

uniform sampler2D mat_tex : filter_linear_mipmap, repeat_enable;
uniform float a = -9.0;
global uniform vec4 df_sky;

varying vec2 v_w;

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float r = length(UV);
	vec3 c = vec3(0.0);
	if (a < 0.0) {
		float u = clamp(1.0 + a / 2.6, 0.0, 1.0);
		// Tache qui s'échauffe, bord du souffle, anneau qui se referme sur le point d'impact.
		c = vec3(1.0, 0.36, 0.08) * (0.55 * u * u * exp(-r * r * mix(9.0, 3.0, u)));
		c += vec3(1.0, 0.42, 0.10) * smoothstep(0.0, 0.2, u) * (0.34 * smoothstep(0.86, 0.93, r) * (1.0 - smoothstep(0.94, 1.0, r))
			+ 0.50 * exp(-pow((r - 0.92 * (1.0 - u)) * 16.0, 2.0)));
	} else {
		float f = exp(-a / 2.4) * (1.0 - smoothstep(4.5, 6.0, a));
		float cr = texture(mat_tex, v_w / 5.0).b;
		c = mix(vec3(0.85, 0.16, 0.03), vec3(1.0, 0.52, 0.14), f) * f * (1.0 - smoothstep(0.10, 0.45 + 0.5 * f, cr)) * exp(-r * r * 5.0) * 1.5;
	}
	// Mélange avant la conversion de l'image (post = 1) : la même couleur ajoutée à un sol déjà clair s'y voyait à peine.
	// On ajoute donc l'écart entre un sol moyen (0,38) et ce sol éclairé, comme le jeu web, qui mélange les couleurs affichées.
	vec3 sol = vec3(0.38 * post);
	ALBEDO = df_out(max(df_untonemap(min(sol + c, vec3(0.95)), df_sky.w) - post * df_untonemap(sol, df_sky.w), vec3(0.0)));
}
