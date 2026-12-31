// Sapins de piste, variantes 8 à 11. Cartes Fir Tree 01, Poly Haven, CC0.
// La valeur de UV2.x distingue le tronc, les coussins de neige et les rameaux.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D fir_bark : filter_linear_mipmap, repeat_enable;
uniform sampler2D fir_grain : filter_linear_mipmap, repeat_enable;
uniform sampler2D fir_twigs : filter_linear_mipmap, repeat_disable;
uniform float fresh = 0.0;
varying vec3 fir_p;
varying float fir_id;

vec3 fir_wind(vec3 p, vec3 origin, float time_s, float snowfall) {
	float wind = origin.x * 0.37 + origin.z * 0.23 + time_s * 0.85;
	float tip = length(p.xz) * smoothstep(0.25, 1.4, p.y);
	p.y += tip * (0.023 * sin(wind + p.y * 0.8 + tip) - snowfall * 0.052);
	p.xz += vec2(1.0, 0.32) * sin(wind + p.y * 0.38) * (tip * 0.02 + p.y * 0.002);
	return p;
}

void vertex() {
	fir_p = VERTEX;
	fir_id = UV2.x;
	VERTEX = fir_wind(VERTEX, MODEL_MATRIX[3].xyz, TIME, fresh);
}

// Couleurs linéaires. L'écorce n'est poudrée qu'au pied, les pousses extérieures
// retiennent davantage la neige que les aiguilles protégées près du tronc.
vec3 fir_surface(vec3 p, vec2 st, float layer, float snowfall) {
	if (layer < 0.5) {
		vec3 bark = texture(fir_bark, st).rgb;
		float foot = 1.0 - smoothstep(0.18, 0.68 + snowfall * 0.23, p.y + bark.g * 0.45);
		return mix(bark * bark * vec3(0.62, 0.56, 0.51), vec3(0.28, 0.32, 0.41), foot);
	}
	if (layer > 127.5) {
		vec4 twig = texture(fir_twigs, st);
		if (twig.a < 0.32) discard;
		float exposure = (layer - 128.0) / 127.0;
		float ice = smoothstep(0.48, 0.91, twig.g + 0.28 * exposure + snowfall * 0.21);
		vec3 pine = twig.rgb * twig.rgb * vec3(0.16, 0.46, 0.66);
		return mix(pine, vec3(0.33, 0.39, 0.51), ice * (0.18 + 0.46 * snowfall)) * (0.36 + 0.74 * exposure);
	}
	float sky = layer / 127.0;
	float bank = smoothstep(0.0, 0.22, min(st.y, 1.0 - st.y));
	return mix(vec3(0.105, 0.145, 0.21), vec3(0.39, 0.44, 0.54), sky * (0.77 + 0.23 * bank)) * (0.91 + 0.16 * snowfall);
}

void fragment() {
	vec3 base = fir_surface(fir_p, UV, fir_id, fresh);
	if (fir_id < 0.5) {
		vec2 grain = texture(fir_grain, UV).rg * 2.0 - 1.0;
		vec3 tangent = normalize(vec3(-fir_p.z, 0.0, fir_p.x));
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * MODEL_MATRIX * vec4(tangent * grain.x + vec3(0.0, grain.y, 0.0), 0.0)).xyz * 0.65);
	}
	ALBEDO = df_out(base);
	EMISSION = df_out(base * vec3(0.055, 0.073, 0.12));
	ROUGHNESS = 0.96;
	SPECULAR = 0.16;
}
