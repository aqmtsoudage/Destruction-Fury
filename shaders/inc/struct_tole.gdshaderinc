// Tôle salie selon la position : sous-faces et dessus de toit, plafond du Dôme (salir() de docs/index.html).
#include "res://shaders/inc/struct.gdshaderinc"

uniform sampler2D tole_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tole_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool relief = false;
uniform float relief_k = 1.0;
uniform vec3 teinte = vec3(1.0);      // linéaire
uniform float rugosite = 0.8;
uniform float metal = 0.0;
uniform float lueur = 0.0;            // part de la couleur rendue en lumière propre (elle en reçoit peu)
uniform bool doux = true;
uniform vec2 uv_k = vec2(1.0);        // y < 0 : image retournée, comme sur le web
uniform float alpha_k = 1.0;
#ifdef ST_FONDU
uniform float opacity = 1.0;
#endif

varying vec3 sw;

void vertex() {
	sw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 u = UV * uv_k;
	vec3 c = st_lin(texture(tole_tex, u).rgb) * teinte;
	c = doux ? st_sale_doux(c, sw) : st_sale(c, sw);
	ALBEDO = df_out(c);
	ROUGHNESS = rugosite;
	METALLIC = metal;
	EMISSION = df_out(c * lueur);
	if (relief) {
		vec3 m = texture(tole_n, u).xyz * 2.0 - 1.0;
		m.xy *= relief_k;
		NORMAL = st_normale(NORMAL, VERTEX, vec2(u.x, -u.y), m);
	}
#ifdef ST_FONDU
	ALPHA = opacity * alpha_k;
#endif
}
