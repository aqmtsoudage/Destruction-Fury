// Une promenade dans les bois, pièces pleines : écorce, roche, bois, humus (COLOR : couleur sRGB, alpha : mousse ; image de
// détail : r clarté, g et b relief), ou teintes unies (uni : alpha = lumière propre, lanternes et fenêtres).
// Lumières du moteur ; le soleil est retenu par l'ombre des houppiers. Mêmes formules que boDur dans docs/index.html.
shader_type spatial;
render_mode cull_back, world_vertex_coords;
#include "res://shaders/inc/bois.gdshaderinc"

uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool uni = false;
uniform bool hq = true;                // Standard et au-delà : relief de l'image de détail
uniform float recv = 0.0;              // 1 : l'ombre des houppiers vient déjà de la carte d'ombres (tablier du pont)
uniform float lp = 0.3;                // lanternes

varying vec4 v_c;
varying vec3 v_w;
varying vec3 v_n;
varying float v_s;

void vertex() {
	v_c = vec4(pow(COLOR.rgb, vec3(2.2)), COLOR.a);
	if (INSTANCE_CUSTOM.x > 0.5) {
		v_c.rgb *= mix(vec3(0.84, 0.86, 0.9), vec3(1.16, 1.1, 1.02), INSTANCE_CUSTOM.x - 1.0);
	}
	v_w = VERTEX;
	v_n = normalize(NORMAL);
}

void fragment() {
	vec3 c = v_c.rgb;
	float rough = 0.95;
	v_s = 1.0;
	if (recv < 0.5) {
		v_s = 1.0 - bo_ombre(v_w);
	}
	if (uni) {
		EMISSION = df_out(v_c.rgb * v_c.a * v_c.a * lp * 3.0);
	} else {
		vec3 d = texture(detail, UV).rgb;
		c *= mix(1.0, d.r * 2.0, 1.2);
		c *= 0.86 + 0.28 * vn2(vec2(v_w.x + v_w.z * 0.6, v_w.y * 0.7 + v_w.z * 0.5) * 0.23);
		float ms = smoothstep(0.5, 0.74, v_c.a * 0.72 + v_n.y * 0.2 + (d.r - 0.5) * 0.55 + (vn2(v_w.xz * 0.55 + v_w.y * 0.4) - 0.5) * 0.42);
		c = mix(c, vec3(0.074, 0.098, 0.026) * (0.45 + 1.15 * d.r) * (0.8 + 0.5 * vn2(v_w.xz * 1.7 + v_w.y)), ms);
		c *= 1.0 - 0.38 * b_wet * (1.0 - ms * 0.6);
		rough = mix(0.96, mix(0.38, 0.7, ms), b_wet * smoothstep(-0.3, 0.6, v_n.y));
		float fd = 1.0 - smoothstep(60.0, 220.0, -VERTEX.z);
		if (hq && fd > 0.0) {
			vec3 q0 = dFdx(VERTEX), q1 = dFdy(VERTEX);
			vec2 s0 = dFdx(UV), s1 = dFdy(UV);
			vec3 a = q0 * s1.y - q1 * s0.y, b = q1 * s0.x - q0 * s1.x;
			float k = max(dot(a, a), dot(b, b));
			if (k > 0.0) {
				k = inversesqrt(k) * (s0.x * s1.y - s0.y * s1.x < 0.0 ? -1.0 : 1.0);
				NORMAL = normalize(NORMAL + (a * (d.g * 2.0 - 1.0) + b * (d.b * 2.0 - 1.0)) * k * fd * (1.0 - 0.55 * ms) * 0.95);
			}
		}
	}
	if (!uni && b_go.y > 0.0) {                // vague dorée : les fûts s'allument à son passage
		EMISSION = df_out(max(c, vec3(0.0)) * b_su * vec3(0.5, 0.36, 0.14) * min(1.0, bo_or(v_w.xz)) * (0.2 + 0.8 * smoothstep(1.0, 16.0, v_w.y)));
	}
	ALBEDO = df_out(max(c, vec3(0.0)));
	ROUGHNESS = rough;
	SPECULAR = 0.25;
}

void light() {
	float k = max(dot(NORMAL, LIGHT), 0.0);
	if (LIGHT_IS_DIRECTIONAL && dot(LIGHT, normalize((VIEW_MATRIX * vec4(b_sd, 0.0)).xyz)) > 0.999) {
		k *= v_s;
	}
	DIFFUSE_LIGHT += k * ATTENUATION * LIGHT_COLOR / PI;
	if (ROUGHNESS < 0.85) {
		float h = max(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0);
		SPECULAR_LIGHT += pow(h, mix(90.0, 8.0, ROUGHNESS)) * (0.85 - ROUGHNESS) * 0.35 * k * ATTENUATION * LIGHT_COLOR / PI * SPECULAR_AMOUNT;
	}
}
