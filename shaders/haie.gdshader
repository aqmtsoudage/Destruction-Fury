// Haie de buis des îlots du Parking (haie.glb) : feuilles découpées vues des deux faces, creux assombris (couleur
// par sommet), teinte par bouquet (couleur d'instance). Même dessin que haieMk du jeu web.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, alpha_to_coverage;
#include "res://shaders/inc/rendu.gdshaderinc"
global uniform float df_a2c;       // 1 : découpe répartie sur les échantillons du MSAA (Quality.a2c)

uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;

void fragment() {
	vec4 t = texture(tex, UV);
	ALBEDO = df_out(df_in(t.rgb) * COLOR.rgb * 1.05);
	// De loin, l'opacité est relevée : les petites feuilles disparaissaient.
	vec2 e = fwidth(UV) * vec2(textureSize(tex, 0));
	ALPHA = min(t.a * (1.0 + 0.3 * clamp(log2(max(max(e.x, e.y), 1.0)), 0.0, 4.0)), 1.0);
	ALPHA_SCISSOR_THRESHOLD = df_a2c > 0.5 ? 0.1 : 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.4;
	ALPHA_TEXTURE_COORDINATE = vec2(0.0);
	ROUGHNESS = 1.0;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;      // l'envers reçoit la lumière de l'endroit (normales tournées hors du bouquet)
	}
}
