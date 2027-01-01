// Pilote de la banque : visage, mains, tissu et mèches. Peau : la lumière déborde dans l'ombre, surtout le rouge.
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/pilote_commun.gdshaderinc"

varying vec3 doux;       // normale adoucie, pour la part diffuse de la peau
varying float peau;

void fragment() {
	vec4 o = texture(to, UV);
	bool meche = dans(UV, vec4(0.6230, 0.4414, 0.8106, 0.5323));
	if (meche && (o.b - 0.38) / max(fwidth(o.b), 0.0001) + 0.5 < 0.5) {
		discard;
	}
	if (meche && IN_SHADOW_PASS) {
		discard;                 // les mèches ne portent pas d'ombre : elle salirait la peau juste dessous
	}
	float p = meche ? 0.0 : o.b;
	vec3 n = NORMAL;
	if (!meche) {
		vec3 t = texture(tn, UV).xyz * 2.0 - 1.0;
		t.z = sqrt(max(0.0, 1.0 - dot(t.xy, t.xy)));
		NORMAL = normalize(TANGENT * t.x + BINORMAL * t.y + n * t.z);
	}
	doux = normalize(mix(NORMAL, n, 0.55));
	peau = p;
	ALBEDO = teinte(UV);
	ROUGHNESS = o.g;
	SPECULAR = 0.5 * (1.0 - 0.28 * p);
	AO = mix(o.r, pow(o.r, 0.72), p);
}

void light() {
	vec3 w = vec3(0.34, 0.13, 0.07) * peau;
	float nl = dot(NORMAL, LIGHT);
	vec3 d = mix(vec3(nl), vec3(dot(doux, LIGHT)), vec3(0.85, 0.5, 0.3) * peau);
	DIFFUSE_LIGHT += clamp((d + w) / ((1.0 + w) * (1.0 + w)), 0.0, 1.0) * LIGHT_COLOR * ATTENUATION / PI;
	vec3 h = normalize(VIEW + LIGHT);
	float a = max(ROUGHNESS * ROUGHNESS, 0.002);
	float a2 = a * a;
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
	float nv = clamp(dot(NORMAL, VIEW), 0.0001, 1.0);
	float c = clamp(nl, 0.0, 1.0);
	float q = nh * nh * (a2 - 1.0) + 1.0;
	float g = 0.5 / max(mix(2.0 * c * nv, c + nv, a), 0.0001);
	float f = 0.04 * (1.0 - 0.28 * peau) + 0.96 * pow(1.0 - clamp(dot(LIGHT, h), 0.0, 1.0), 5.0);
	SPECULAR_LIGHT += a2 / (PI * q * q) * g * f * c * LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT;
}
