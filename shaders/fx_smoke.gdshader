// Fumée : bouffées de l'atlas fx.png (canal G = teinte, B = densité, 16 bouffées en 4 x 4),
// tournées selon la graine et l'âge. Repris du jeu web (PFSA, atl = 2).
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform sampler2D fx_tex : hint_default_black, filter_linear_mipmap;

varying vec2 sd;
varying float fade;

void vertex() {
	float sz = INSTANCE_CUSTOM.z;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * sz, INV_VIEW_MATRIX[1] * sz, INV_VIEW_MATRIX[2] * sz, MODEL_MATRIX[3]);
	sd = INSTANCE_CUSTOM.xy;
	fade = smoothstep(0.9, 3.2, -(MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).z);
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
	ALBEDO = COLOR.rgb * (0.5 + 0.8 * t.g);
	ALPHA = min(a, 1.0);
}
