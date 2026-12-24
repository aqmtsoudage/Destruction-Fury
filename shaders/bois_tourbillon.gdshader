// Une promenade dans les bois : feuilles que la rafale soulève, dans une boîte qui suit la caméra (comme la pluie).
// Une instance par feuille, INSTANCE_CUSTOM : tirage. Voir boFx (lf) dans docs/index.html.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://shaders/inc/bois.gdshaderinc"

uniform sampler2D image : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 lo = vec3(0.0);                  // chemin déjà fait par l'air
uniform vec4 cases[4];                        // les quatre feuilles de l'image : x, y, largeur, hauteur

varying vec2 v_uv;
varying vec3 v_l;

void vertex() {
	vec4 a = INSTANCE_CUSTOM;
	vec3 b = vec3(52.0, 13.0, 52.0), c = CAMERA_POSITION_WORLD, w = a.xyz * b + lo * (0.7 + 0.6 * a.w);
	w.y -= b_t * (0.35 + 0.5 * a.w);
	w.xz += vec2(sin(b_t * 1.7 + a.w * 40.0), cos(b_t * 1.3 + a.w * 60.0)) * (0.6 + a.w);
	vec3 p = c + mod(w - c, b) - b * 0.5;
	p.y += 2.5;
	float on = step(a.w, 0.10 + 1.1 * bo_vent(p.xz));
	vec3 e = abs(p - c) / (b * 0.5);
	on *= 1.0 - smoothstep(0.8, 1.0, max(e.x, max(e.y, e.z)));
	float r = b_t * (2.0 + 4.0 * a.w) + a.x * 50.0, z = (0.09 + 0.11 * a.y) * on;
	vec3 x = vec3(cos(r), sin(r * 0.7) * 0.6, sin(r)), y = normalize(cross(x, vec3(sin(r * 1.3), 0.8, cos(r * 0.9))));
	p += (x * VERTEX.x + y * VERTEX.y) * z;
	vec4 k = cases[a.w < 0.3 ? 0 : a.w < 0.55 ? 1 : a.w < 0.75 ? 2 : 3];
	v_uv = k.xy + k.zw * (VERTEX.xy * 0.5 + 0.5);
	v_l = b_am * 0.34 + b_su * 0.34 * (1.0 - bo_ombre(p)) * (0.5 + 0.5 * abs(sin(r)));
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
	POSITION = on <= 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0));
}

void fragment() {
	vec4 c = texture(image, v_uv);
	if (c.a < 0.4) {
		discard;
	}
	ALBEDO = df_out(df_in(c.rgb) * v_l);
}
