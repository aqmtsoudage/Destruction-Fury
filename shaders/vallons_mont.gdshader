// Montagnes du paysage d'été : panorama sur un anneau qui suit la caméra (scripts/arena/vallons.gd).
// normale : rouge x, vert z, bleu brume.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;

#include "res://shaders/inc/vallons.gdshaderinc"

uniform sampler2D couleur : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normale : filter_linear_mipmap_anisotropic, repeat_enable;

varying vec3 v_dir;

void vertex() {
	VERTEX.xz += CAMERA_POSITION_WORLD.xz;
	v_dir = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - CAMERA_POSITION_WORLD;
}

void fragment() {
	vec4 c = texture(couleur, UV);
	if (c.a < 0.01) {
		discard;
	}
	vec3 m = texture(normale, UV).rgb;
	vec2 q = m.xy * 2.0 - 1.0;
	vec3 n = vec3(q.x, sqrt(max(0.0, 1.0 - dot(q, q))), q.y);
	ALBEDO = df_untonemap(vl_voile(c.rgb * vl_lumiere(n, max(dot(n, v_sun), 0.0)), vl_lointain(v_dir), m.z), df_sky.w);
	ALPHA = c.a;
}
