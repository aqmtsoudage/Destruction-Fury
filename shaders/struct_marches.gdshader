// Marches des escaliers : béton et nez jaunes usés au centre (struct_marches), salis selon la position.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert;

#include "res://shaders/inc/struct.gdshaderinc"

uniform sampler2D marches_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D marches_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool relief = true;
uniform float pente = 1.0;     // inclinaison des contremarches de l'image (réduite au Dôme)

varying vec3 sw;

void vertex() {
	sw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = df_out(st_sale(st_lin(texture(marches_tex, UV).rgb), sw));
	ROUGHNESS = 0.9;
	if (relief) {
		vec3 m = texture(marches_n, UV).xyz * 2.0 - 1.0;
		m.y *= pente;
		NORMAL = st_normale(NORMAL, VERTEX, vec2(UV.x, -UV.y), m);
	}
}
