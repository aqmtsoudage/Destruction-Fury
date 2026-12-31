// Arbres en cartes du paysage d'été (scripts/arena/vallons.gd). COLOR : brume, droite de la carte (x, z), silhouette ;
// la carte est retournée selon le côté du soleil.
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;

#include "res://shaders/inc/vallons.gdshaderinc"

uniform sampler2D arbres : filter_linear_mipmap, repeat_disable;

varying vec2 v_uv;
varying float v_h;
varying vec3 v_ciel;

void vertex() {
	float f = step(0.0, (COLOR.g - 0.5) * v_sun.x + (COLOR.b - 0.5) * v_sun.z);
	v_uv = vec2((floor(COLOR.a * 255.0 + 0.5) + mix(UV.x, 1.0 - UV.x, f)) / 8.0, UV.y);
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_h = vl_brume(COLOR.r, w);
	v_ciel = vl_lointain(w - CAMERA_POSITION_WORLD);
}

void fragment() {
	vec4 t = texture(arbres, v_uv);
	ALBEDO = df_untonemap(vl_voile(t.rgb * vl_lumiere(vec3(0.0, 0.4, 0.0), 0.55), v_ciel, v_h), df_sky.w);
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
}
