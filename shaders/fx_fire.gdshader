// Flammes : particules additives tirées de l'atlas fx.png (canal R = luminance de flamme,
// 4 variantes en colonnes x 4 étapes de vie en lignes). Repris du jeu web (PFSA, atl = 1).
// Données par particule : COLOR = couleur et opacité, INSTANCE_CUSTOM = (graine, âge 0..1, taille).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;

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
	float col = floor(sd.x * 3.999);
	float st = clamp(sd.y * 3.2, 0.0, 2.999);
	float r0 = floor(st);
	float f = st - r0;
	float l0 = texture(fx_tex, vec2((col + UV.x) * 0.25, (r0 + UV.y) * 0.25)).r;
	float l1 = texture(fx_tex, vec2((col + UV.x) * 0.25, (r0 + 1.0 + UV.y) * 0.25)).r;
	float l = mix(l0, l1, f);
	float a = l * COLOR.a * fade * 0.72;
	if (a < 0.01) {
		discard;
	}
	ALBEDO = mix(COLOR.rgb, vec3(1.0, 0.9, 0.7), l * l * 0.3);
	ALPHA = a;
}
