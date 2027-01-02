// Banque de bâtiments (guides/batiments.md ; scripts/arena/batiments.gd) : même calcul que batMat dans docs/index.html.
// LOT vaut 0 (murs et toit, trois matières répétables et le masque du bâtiment), 1 (menuiseries et vitres, atlas commun)
// ou 2 (boîte de loin). Toutes les couleurs se calculent en linéaire ; les images sont lues sans conversion.
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D copies : filter_nearest, repeat_disable;             // trois points par copie : mur et usure ; volets et fenêtres allumées ; dépôt, pied, graine
uniform vec3 depot = vec3(0.6, 0.66, 0.76);
uniform float nuit = 0.0;
uniform vec2 fondu = vec2(40.0, 0.2);                                  // distance du passage à la boîte de loin, raideur
uniform bool relief = false;                                           // dès Standard
uniform bool hq = false;                                               // dès High : pièce vue en profondeur derrière la vitre
uniform vec3 ciel = vec3(0.45, 0.55, 0.72);                            // reflet des vitres
uniform vec3 terre = vec3(0.16, 0.15, 0.13);

varying flat vec4 v_m;
varying flat vec4 v_v;
varying vec4 v_d;
varying vec4 v_b;
varying vec2 v_k;
varying flat float v_f;

float hasard(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

vec3 lineaire(vec3 c) {
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

vec3 usee(vec3 b, vec4 k, float u, bool toit, vec3 mo) {
	b *= 1.0 + (k.a - 0.5) * (0.55 + 0.6 * u);
	b *= 1.0 - clamp(k.g * u * 2.2, 0.0, 0.9) * (1.0 - (toit ? vec3(0.62, 0.60, 0.56) : vec3(0.50, 0.46, 0.40)));
	float s = clamp(k.b * (0.3 + 1.3 * u), 0.0, 1.0);
	return toit ? mix(b, mo, s * 0.6) : b * (1.0 - s * (1.0 - vec3(0.56, 0.49, 0.40)));
}

float couche(vec3 w, vec4 d, float g, float t) {
	return max(smoothstep(0.0, 0.32, w.y - 0.30 + (g - 0.5) * 0.35 + (t - 0.5) * 0.5 - (1.0 - d.x) * 0.95) * step(0.001, d.x),
			smoothstep(-0.12, 0.20, d.y * 1.1 - d.w * 1.5 + (t - 0.5) * 0.7 + (g - 0.5) * 0.3 + w.y * 0.1 - 0.1) * step(0.001, d.y));
}

// Normale de la matière, sans tangentes : axes de l'image tirés des dérivées (sens de l'écran compris).
vec3 bosse(vec3 n, vec3 p, vec2 uv, vec2 t) {
	vec3 q0 = dFdx(p), q1 = dFdy(p), a1 = cross(q1, n), a0 = cross(n, q0);
	vec2 s0 = dFdx(uv), s1 = dFdy(uv);
	vec3 gu = a1 * s0.x + a0 * s1.x, gv = a1 * s0.y + a0 * s1.y;
	float d = max(dot(gu, gu), dot(gv, gv));
	if (d <= 0.0) {
		return n;
	}
	return normalize((gu * t.x + gv * t.y) * inversesqrt(d) * sign(dot(n, cross(q0, q1))) + n * sqrt(max(1.0 - dot(t, t), 0.05)));
}

vec3 reflet(vec3 n, vec3 vue, mat4 inv) {
	vec3 r = reflect(-vue, n);
	float y = (inv * vec4(r, 0.0)).y, e = 0.13 + 0.87 * pow(1.0 - max(dot(n, vue), 0.0), 5.0);
	return mix(terre, ciel, smoothstep(-0.02, 0.06, y)) * e * 0.5 * (1.0 - 0.9 * nuit);
}

void vertex() {
	int i = int(INSTANCE_CUSTOM.x + 0.5) * 3;
	v_m = texelFetch(copies, ivec2(i, 0), 0);
	v_v = texelFetch(copies, ivec2(i + 1, 0), 0);
	v_d = texelFetch(copies, ivec2(i + 2, 0), 0);
	v_d.w = VERTEX.y * length(MODEL_MATRIX[0].xyz);
	v_b = COLOR;
	v_k = UV2;
	v_f = clamp((distance(CAMERA_POSITION_WORLD, MODEL_MATRIX[3].xyz) - fondu.x) * fondu.y + 0.5, 0.0, 1.0);
}
