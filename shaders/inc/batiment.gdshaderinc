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

#ifdef USINE
// Banque d'usine (guides/industrie.md) : métal nu qui reflète le ciel, rouille vraie sous la peinture et le zinc ; même calcul que BAT_IN dans docs/index.html.
uniform sampler2D r_c : filter_linear_mipmap_anisotropic, repeat_enable;

float bruit_doux(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hasard(i), hasard(i + vec2(1.0, 0.0)), f.x), mix(hasard(i + vec2(0.0, 1.0)), hasard(i + vec2(1.0, 1.0)), f.x), f.y);
}

void rouiller(inout vec3 b, inout float ru, inout float me, vec4 k, float u, float ro, float hn, vec2 uv) {
	vec4 r = texture(r_c, uv);
	if (ro <= 0.0) {
		return;
	}
	vec3 c = lineaire(r.rgb);
	float t = (k.a - 0.5) * 1.1 + k.g * 0.55 + k.b * 0.42 + (c.r * 3.0 - 0.5) * 0.35 + (0.5 - hn) * 0.15, h = 0.82 - 0.67 * u + (1.0 - ro) * 0.35;
	float e = smoothstep(h, h + 0.10, t), a = smoothstep(h - 0.45, h, t) * (1.0 - e);
	b = mix(b * mix(vec3(1.0), vec3(0.86, 0.72, 0.58), a * 0.7), c, e);
	ru = mix(mix(ru, 0.7, a * 0.5), max(r.a, 0.8), e);
	me *= (1.0 - e) * (1.0 - 0.5 * a);
}

// Peinture passée du côté où le soleil tape.
vec3 passee(vec3 b, vec3 w, float u) {
	return mix(b, mix(b, vec3(dot(b, vec3(0.3, 0.59, 0.11))), 0.45) * 1.12 + 0.025, clamp(dot(w, vec3(-0.48, 0.60, 0.64)), 0.0, 1.0) * u * 0.75);
}

// Ciel et sol vus dans la tôle peinte ou le métal nu.
vec3 reflet_metal(vec3 n, vec3 vue, mat4 inv, vec3 f0, float me, float ru, float o) {
	vec3 r = reflect(-vue, n);
	float y = (inv * vec4(r, 0.0)).y, s = 0.03 + 0.55 * ru * ru, f = pow(1.0 - max(dot(n, vue), 0.0), 5.0);
	vec3 fr = mix(vec3(0.04), f0, me);
	fr += (max(vec3(1.0 - ru), fr) - fr) * f;
	vec3 e = mix(terre, mix(ciel * 1.35, ciel * 0.75, smoothstep(0.0, 0.75, y)), smoothstep(-s, s, y - 0.02));
	return e * fr * o * (1.0 - 0.6 * ru * (1.0 - me)) * (1.0 - 0.9 * nuit);
}
#endif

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
