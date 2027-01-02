// Portique et châssis d'Alaska, dès High sur ordinateur. Écorce partagée avec les sapins.
shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D fir_bark : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 wood_p;
varying vec3 wood_n;
varying float wood_part;

void vertex() {
	wood_p = VERTEX;
	wood_n = NORMAL;
	wood_part = UV.x;
}

vec3 alaska_timber(vec3 p, vec3 n, float part, vec3 base, float distance_m) {
	float detail = 1.0 - smoothstep(13.0, 29.0, distance_m);
	if (part < 0.5 || detail <= 0.0) return base;
	vec2 radial = part < 4.5 ? p.xz : p.xy;
	vec2 norm = part < 4.5 ? n.xz : n.xy;
	float along = part < 4.5 ? p.y : p.z;
	float blend = smoothstep(0.25, 0.75, abs(norm.x) / max(abs(norm.x) + abs(norm.y), 0.001));
	float axis = along * 0.46;
	vec2 u = vec2(radial.x * 1.23, axis);
	vec2 v = vec2(radial.y * 1.23 + 0.27, axis + 0.37);
	vec3 bark = mix(texture(fir_bark, u).rgb, texture(fir_bark, v).rgb, blend);
	float furrows = smoothstep(0.19, 0.54, bark.g);
	base *= mix(1.0, 0.62 + 0.68 * furrows, 0.85 * detail);
	vec3 frost = mix(base * 1.19, vec3(0.32, 0.34, 0.37), 0.28);
	return mix(base, frost, detail * smoothstep(0.50, 0.72, bark.g) * 0.48);
}

void fragment() {
	ALBEDO = df_out(alaska_timber(wood_p, wood_n, wood_part, COLOR.rgb, length(VERTEX)));
	ROUGHNESS = 0.9;
	SPECULAR = 0.3;
}
