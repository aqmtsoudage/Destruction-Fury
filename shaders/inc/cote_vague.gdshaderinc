// La grande vague du tsunami de Pacific Fury, partie commune au ruban d'eau (cote_vague.gdshader) et au voile d'embruns
// (cote_embrun.gdshader) : bruits, tracé du pied, hauteur de la crête, stade du déferlement.
uniform bool lq = false;
uniform vec3 sun_dir = vec3(-0.879, 0.242, -0.410);
uniform vec3 sun_col = vec3(1.0, 0.72, 0.42);
uniform vec3 light = vec3(1.0);
uniform vec4 shore_a = vec4(-60.0, 1.8, 0.071, 0.7);
uniform vec3 shore_b = vec3(0.9, 0.19, 2.1);
// Une colonne tous les 4 m, de x = -124 à 124 : avancée du pied depuis le rivage (m), part de la hauteur (0 à 1),
// hauteur de l'eau ou du sol au pied, puis derrière la vague.
uniform vec4 col[63];
uniform vec4 vg = vec4(0.0);           // hauteur de la crête (m), stade (0 houle à 4 rouleau), part de terre (0 à 1), opacité

// Hasard sans sinus : plus rapide, et le même sur toutes les cartes graphiques (la vague déferle aux mêmes endroits).
float hs2(vec2 p) {
	vec3 q = fract(p.xyx * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
// Bruit en octaves tournées : pas de grille visible.
const mat2 TURN = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
float fbm(vec2 p) {
	float s = vn2(p) * 0.54;
	p = TURN * p * 2.03 + 17.3;
	s += vn2(p) * 0.27;
	if (lq) {
		return s * 1.235;
	}
	p = TURN * p * 2.01 + 5.1;
	s += vn2(p) * 0.135;
	p = TURN * p * 2.02 + 9.7;
	return s + vn2(p) * 0.055;
}

float shore_z(float x) {
	float w = clamp(x + 150.0, -1000.0, 0.0);
	return shore_a.x + shore_a.y * sin(x * shore_a.z + shore_a.w) + shore_b.x * sin(x * shore_b.y + shore_b.z) - 0.00042 * w * w;
}

// Colonne à l'abscisse x : avancée lissée (Catmull-Rom), le reste en droite ligne.
vec4 column(float x) {
	float t = clamp((x + 124.0) * 0.25, 0.0, 61.999);
	int i = int(t);
	float f = t - float(i);
	vec4 a = col[i], b = col[i + 1];
	float p = col[max(i - 1, 0)].x, q = col[min(i + 2, 62)].x;
	vec4 r = mix(a, b, f);
	r.x = a.x + 0.5 * f * (b.x - p + f * (2.0 * p - 5.0 * a.x + 4.0 * b.x - q + f * (3.0 * (a.x - b.x) + q - p)));
	return r;
}

// Hauteur de la crête à l'abscisse x (m) : la ligne ondule.
float crest_h(float x, float k) {
	return vg.x * k * (0.80 + 0.34 * vn2(vec2(x * 0.026 + 4.0, TIME * 0.10)) + 0.10 * vn2(vec2(x * 0.11, TIME * 0.22 + 3.0)));
}

// Stade à l'abscisse x (0 houle à 4 rouleau) : chaque tronçon déferle à son heure, la lèvre court le long de la crête.
float stage_at(float x) {
	float win = smoothstep(0.4, 1.4, vg.y) * (1.0 - smoothstep(3.2, 4.0, vg.y));
	return clamp(vg.y + (vn2(vec2(x * 0.032 + 1.7, 5.0)) - 0.5) * 2.6 * win + (vn2(vec2(x * 0.13, 9.0)) - 0.5) * 0.7 * win, 0.0, 4.0);
}
