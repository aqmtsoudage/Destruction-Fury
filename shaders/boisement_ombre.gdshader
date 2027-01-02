// Ombre des arbres et arbustes (Boisement) : maillage de Low, troué comme la couronne ; le feuillage est reculé vers l'ombre pour ne
// pas se masquer lui-même. Au loin : la carte de loin, une seule couche, tournée vers le soleil et trouée par ses creux. Même calcul que l'ombre de BSYL dans docs/index.html.
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/inc/boisement.gdshaderinc"
uniform sampler2D atlas : filter_linear_mipmap, repeat_disable;
uniform bool loin = false;
varying float v_f;

void vertex() {
	vec3 ip = MODEL_MATRIX[3].xyz;
	mat3 m = mat3(MODEL_MATRIX);
	float s = length(m[0]);
	float k = COLOR.g, h = COLOR.b;
	if (loin) {
		vec3 v = INV_VIEW_MATRIX[2].xyz;       // vers le soleil
		vec2 l = normalize(vec2(dot(vec3(v.x, 0.0, v.z), m[0]), dot(vec3(v.x, 0.0, v.z), m[2])) + 1e-5);
		bool a = h < 0.5;
		float sg = (a ? l.y : l.x) < 0.0 ? -1.0 : 1.0;
		VERTEX = (abs(l.y) > abs(l.x)) == a ? vec3(l.y, 0.0, -l.x) * VERTEX.x * sg + vec3(0.0, VERTEX.y, 0.0) : vec3(0.0);
		k = 0.35 * clamp(VERTEX.y / haut, 0.0, 1.0);
		h = 0.5;
	}
	vec3 w = bs_vent(ip, VERTEX, k, h, VERTEX.y * s, haut * s) + bs_pli(INSTANCE_CUSTOM.yz, VERTEX.y, s);
	v_f = loin ? (arbre ? VERTEX.y / haut : 0.0) : COLOR.a;
	w += loin ? vec3(0.0) : INV_VIEW_MATRIX[2].xyz * step(0.25, v_f) * (arbre ? -1.3 : -0.6);
	VERTEX += (w * m) / (s * s);
}

void fragment() {
	// un point sans filtrage, dans l'image réduite à 1 024 : la lecture filtrée coûte plus que le reste de l'ombre
	int t = textureSize(atlas, 0).x, n = t > 1024 ? 1 : 0;
	ivec2 p = ivec2(UV * float(t >> n));
	vec4 c = texelFetch(atlas, p, n);
	if ((loin || v_f > 0.25) && (c.a < 0.42 || (loin && v_f > 0.3 && c.g < texelFetch(atlas, p >> 3, n + 3).g * 0.93))) {
		discard;
	}
}
