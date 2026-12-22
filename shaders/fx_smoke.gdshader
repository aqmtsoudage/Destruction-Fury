// Fumée : bouffées de l'atlas fx.png (canal G = teinte, B = densité, 16 bouffées en 4 x 4),
// tournées selon la graine et l'âge. Repris du jeu web (PFSA, atl = 2).
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/fx_particle.gdshaderinc"

uniform sampler2D fx_tex : hint_default_black, filter_linear_mipmap;

void vertex() {
	FX_VERTEX
}

void fragment() {
	float tl = floor(sd.x * 15.999);
	float an = sd.x * 40.0 + sd.y * 1.2;
	float cs = cos(an);
	float sn = sin(an);
	vec2 q = UV - 0.5;
	q = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs) + 0.5;
	if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) {
		discard;
	}
	vec4 t = texture(fx_tex, vec2((mod(tl, 4.0) + q.x) * 0.25, (floor(tl * 0.25) + q.y) * 0.25));
	float a = t.b * COLOR.a * fade * 1.15;
	if (a < 0.01) {
		discard;
	}
	// Teinte de la bouffée : appliquée à la valeur affichée dans le jeu web (≈ puissance 2,2 ici).
	ALBEDO = df_out(COLOR.rgb * pow(0.5 + 0.8 * t.g, 2.2));
	ALPHA = min(a, 1.0);
}
