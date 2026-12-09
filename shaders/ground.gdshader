// Sol des arènes : atlas 2 x 2 (herbe, goudron, boue, sable) mélangé par la couleur des sommets.
// COLOR.r = boue, COLOR.g = goudron, COLOR.b = sable ; le reste est de l'herbe.
shader_type spatial;
render_mode cull_back;

uniform sampler2D atlas_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float tiles_per_meter = 0.22;
uniform vec3 sand_tint = vec3(1.0);   // teinte de la terre battue (Dôme)

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Lit la case (cell) de l'atlas en répétant la texture sans couture de mipmap.
vec4 tile(sampler2D tex, vec2 uv, vec2 cell) {
	vec2 g = uv * 0.5;
	vec2 f = clamp(fract(uv), vec2(0.004), vec2(0.996)) * 0.5 + cell * 0.5;
	return textureGrad(tex, f, dFdx(g), dFdy(g));
}

void fragment() {
	vec2 uv = world_pos.xz * tiles_per_meter;
	float mud = clamp(COLOR.r, 0.0, 1.0);
	float tar = clamp(COLOR.g, 0.0, 1.0);
	float sand = clamp(COLOR.b, 0.0, 1.0);

	vec3 a = tile(atlas_albedo, uv, vec2(0.0, 0.0)).rgb;
	vec3 n = tile(atlas_normal, uv, vec2(0.0, 0.0)).rgb;
	float r = 0.92;
	if (mud > 0.001) {
		a = mix(a, tile(atlas_albedo, uv * 0.7, vec2(0.0, 1.0)).rgb, smoothstep(0.0, 0.6, mud));
		n = mix(n, tile(atlas_normal, uv * 0.7, vec2(0.0, 1.0)).rgb, smoothstep(0.0, 0.6, mud));
		r = mix(r, 0.62, mud);
	}
	if (sand > 0.001) {
		a = mix(a, tile(atlas_albedo, uv, vec2(1.0, 1.0)).rgb * sand_tint, sand);
		n = mix(n, tile(atlas_normal, uv, vec2(1.0, 1.0)).rgb, sand);
	}
	if (tar > 0.001) {
		a = mix(a, tile(atlas_albedo, uv * 1.3, vec2(1.0, 0.0)).rgb, tar);
		n = mix(n, tile(atlas_normal, uv * 1.3, vec2(1.0, 0.0)).rgb, tar);
		r = mix(r, 0.82, tar);
	}
	ALBEDO = a;
	NORMAL_MAP = n;
	ROUGHNESS = r;
}
