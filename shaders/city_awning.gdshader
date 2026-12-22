// Store en toile des commerces de City : rayures passées, deux faces, et pour quelques stores
// (INSTANCE_CUSTOM.y = 1) le bord libre que le vent soulève un peu. COLOR = teinte de l'instance.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform float t = 0.0;

varying float v_free;

void vertex() {
	v_free = UV.y;
	float ph = INSTANCE_CUSTOM.x * 6.283;
	float w = sin(t * 1.7 + ph) * 0.6 + sin(t * 2.9 + ph * 2.0 + VERTEX.x * 3.0) * 0.4;
	VERTEX.y += UV.y * INSTANCE_CUSTOM.y * (0.05 + 0.05 * w);
}

void fragment() {
	// Rayures larges, toile éclaircie par le soleil vers le bord libre, salie contre la façade.
	float s = step(0.5, fract(UV.x * 5.0));
	vec3 c = mix(COLOR.rgb, mix(COLOR.rgb, vec3(0.62, 0.58, 0.5), 0.75), s);
	c *= mix(0.78, 1.0, v_free);
	ALBEDO = df_out(c);
	ROUGHNESS = 0.95;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
		ALBEDO = df_out(c * 0.8);
	}
}
