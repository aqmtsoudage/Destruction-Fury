// Banque de pilotes (guides/pilotes.md) : même calcul que docs/pilotes/pilotes.js.
// Atlas de 2048 : couleur, normales, (occlusion, rugosité, peau ou couverture des mèches ou métal), masque des couleurs
// du joueur (combinaison, détails, casque). Plis, usure et taches restent quand la tenue change.
uniform sampler2D tc : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tn : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D to : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 combinaison : source_color;
uniform vec3 details : source_color;
uniform vec3 casque : source_color;
uniform int motif = 0;

bool dans(vec2 u, vec4 r) {
	return u.x > r.x && u.y > r.y && u.x < r.z && u.y < r.w;
}

float bord(float v, float l, float w) {
	return smoothstep(l - w, l + w, v);
}

// Motifs de CarPilot.MOTIFS, tracés sur la coque.
float trace_motif(vec2 u) {
	float x = sin((0.5 - (u.y * 2048.0 - 6.0) / 588.0) * 3.14159);
	float t = -98.0 + 360.0 * (u.x * 2048.0 - 1114.0) / 928.0;
	float e = max(fwidth(x), 0.002);
	float g = max(fwidth(t), 0.2);
	float a = abs(x);
	if (motif == 0 || !dans(u, vec4(0.5410, 0.0, 1.0, 0.2930))) {
		return 0.0;
	}
	if (motif == 1) {
		return 1.0 - bord(a, 0.39, e);
	}
	if (motif == 2) {
		return bord(a, 0.15, e) * (1.0 - bord(a, 0.39, e));
	}
	if (motif == 3) {
		return a > 0.64 ? 0.0 : step(0.5, fract((floor(x / 0.256 + 0.5) + floor(t / 14.0)) * 0.5));
	}
	if (motif == 4) {
		return 1.0 - bord(t, -17.0, g) * (1.0 - bord(t, 173.0, g));
	}
	return step(0.5, fract(floor((t - 20.0) / 25.6) * 0.5));
}

vec3 teinte(vec2 u) {
	vec3 m = texture(tm, u).rgb;
	return texture(tc, u).rgb * (1.0 - min(1.0, m.r + m.g + m.b) + m.r * combinaison + m.g * details + m.b * mix(casque, details, trace_motif(u)));
}
