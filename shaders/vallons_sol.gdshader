// Vallons et coteaux du paysage d'été (scripts/arena/vallons.gd). COLOR : couleur des fermes (UV.x < 0) ;
// UV2 : brume, lueur des fenêtres la nuit.
shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;

#include "res://shaders/inc/vallons.gdshaderinc"

uniform sampler2D sol : filter_linear_mipmap_anisotropic, repeat_enable;

varying float v_h;
varying vec3 v_n;
varying vec3 v_ciel;

void vertex() {
	VERTEX.y += 0.15;      // au-dessus du sol extérieur de l'arène, sans scintillement
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_h = vl_brume(UV2.x, w);
	v_ciel = vl_lointain(w - CAMERA_POSITION_WORLD);
	v_n = mat3(MODEL_MATRIX) * NORMAL;
}

void fragment() {
	vec3 n = normalize(v_n);
	vec3 c = UV.x < -0.5 ? COLOR.rgb : texture(sol, UV).rgb;
	c = vl_voile(c * vl_lumiere(n, max(dot(n, v_sun), 0.0)), v_ciel, v_h) + vec3(1.0, 0.7, 0.34) * UV2.y * v_night;
	ALBEDO = df_untonemap(c, df_sky.w);
}
