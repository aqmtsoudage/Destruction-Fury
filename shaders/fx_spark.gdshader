// Étincelles et éclats de verre : point lumineux additif (texSpark du jeu web).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;

varying float fade;

void vertex() {
	float sz = INSTANCE_CUSTOM.z;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * sz, INV_VIEW_MATRIX[1] * sz, INV_VIEW_MATRIX[2] * sz, MODEL_MATRIX[3]);
	fade = smoothstep(0.9, 3.2, -(MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).z);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float g = d < 0.2 ? mix(1.0, 0.8, d / 0.2) : mix(0.8, 0.0, clamp((d - 0.2) / 0.8, 0.0, 1.0));
	float a = g * COLOR.a * fade;
	if (a < 0.01) {
		discard;
	}
	ALBEDO = COLOR.rgb;
	ALPHA = a;
}
