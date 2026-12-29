// City au crépuscule : vitrines éclairées et marquise du cinéma (MultiMesh de boîtes de 1 m, CityDecor « bg »).
// Vitrine (boîte de plus d'un mètre de haut) : deux spots au plafond, la lumière tombe vers le bas ; objets exposés et
// montants en silhouette. Vitrine en veilleuse (rouge de la couleur d'instance sous 0,5) : même intérieur, faiblement
// éclairé à la teinte de l'instance. Marquise : lumière unie en Low, ampoules qui courent sinon (anime).
// Même calcul dans docs/index.html (cityBuild, « glow »).
shader_type spatial;
render_mode unshaded, shadows_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform float t = 0.0;
uniform bool anime = false;

varying vec3 v_q;                 // m : écart au milieu, hauteur au-dessus du bas ; demi-largeur
varying vec2 v_s;                 // hasard de la vitrine ; 1 = vitrine, 0 = marquise
varying float v_z;                // m : profondeur sous la marquise

float hs1(float x) { return fract(sin(x * 127.1) * 43758.5453); }

void vertex() {
	vec3 sc = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	v_q = vec3(VERTEX.x * sc.x, (VERTEX.y + 0.5) * sc.y, sc.x * 0.5);
	v_s = vec2(mod(floor(MODEL_MATRIX[3].x * 3.0) + floor(MODEL_MATRIX[3].z * 7.0), 61.0), step(1.0, sc.y));
	v_z = VERTEX.z * sc.z;
}

void fragment() {
	vec3 c = COLOR.rgb * 1.35;
	if (v_s.y > 0.5) {
		vec2 d = vec2(abs(v_q.x) - v_q.z * 0.5, 2.15 - v_q.y);
		float l = 0.2 + 1.35 * exp(-d.x * d.x * 2.2 - d.y * d.y * 0.75);
		float u = v_q.x / 0.52 + 20.0, i = floor(u) + floor(v_s.x + 0.5), f = abs(fract(u) - 0.5);
		float o = 1.0 - smoothstep(0.0, 0.02, v_q.y - 0.42);
		o += (1.0 - smoothstep(0.0, 0.02, v_q.y - 0.42 - 0.85 * hs1(i))) * (1.0 - smoothstep(0.0, 0.03, f - 0.2 - 0.2 * hs1(i + 3.0)));
		float m = max(1.0 - smoothstep(0.035, 0.045, abs(v_q.x)), 1.0 - smoothstep(0.06, 0.07, v_q.z - abs(v_q.x)));
		float dim = step(COLOR.r, 0.5);
		c = mix(vec3(1.0, 0.58, 0.22) * l, COLOR.rgb * (0.3 + 0.55 * l), dim) * mix(1.0, 0.16 + 0.2 * hs1(i + 7.0), min(o, 1.0)) * (1.0 - 0.9 * m);
	} else if (anime) {
		// Sous-face de la marquise : ampoules tous les 42 cm, une sur quatre plus vive, et la vague avance.
		vec2 g = vec2(v_q.x, v_z) / 0.42, f = fract(g) - 0.5;
		float b = 1.0 - smoothstep(0.1, 0.34, length(f)), ph = fract((floor(g.x) + floor(g.y)) * 0.25 - t * 0.9);
		c *= 0.3 + b * (0.7 + 1.5 * smoothstep(0.55, 0.75, ph) * (1.0 - smoothstep(0.9, 1.0, ph)));
	}
	ALBEDO = df_out(c);
}
