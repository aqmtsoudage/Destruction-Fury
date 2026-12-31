// Acier peint usé et rouillé (acier() de docs/index.html). Repère de la pièce en mètres d'après l'échelle de
// l'instance (hf : demi-côtés, axe : axe long), bande de l'atlas struct_acier choisie au pixel : face, assemblage au
// bout, éclisse tous les 6 m. bande 1 : balayage continu (uv en 4 m et en travers) ; 2 : fût rond, cinq tôles soudées.
#include "res://shaders/inc/struct.gdshaderinc"

uniform sampler2D acier_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D acier_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool relief = true;
uniform vec3 hf = vec3(0.25);
uniform int axe = 1;
uniform int bande = 0;
uniform bool phase = false;       // pièces en MultiMesh : décale l'image de l'une à l'autre
uniform vec3 teinte = vec3(1.0);  // peinture (linéaire), par rapport à celle de l'image
uniform float rouille = 1.0;      // assombrie sous les toits sombres
#ifdef ST_FONDU
uniform float opacity = 1.0;
#endif

varying vec4 st;
varying float ph;
varying vec3 sw;

void vertex() {
	sw = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ph = 0.0;
	if (bande == 2) {
		st = vec4(UV.x * 2.25, VERTEX.y, hf.y, 0.45);
	} else if (bande == 1) {
		st = vec4(UV.y, UV.x * 4.0, 1e5, 1.0);
	} else {
		vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
		if (phase) {
			ph = fract(MODEL_MATRIX[3].x * 0.137 + MODEL_MATRIX[3].z * 0.211) * 6.0;
		}
		vec3 q = VERTEX * s;
		vec3 h = hf * s;
		vec3 n = abs(NORMAL);
		// L : long de la pièce ; B, D : ses deux côtés.
		float ql = axe == 0 ? q.x : axe == 1 ? q.y : q.z;
		float qb = axe == 0 ? q.y : q.x;
		float qd = axe == 2 ? q.y : q.z;
		float hl = axe == 0 ? h.x : axe == 1 ? h.y : h.z;
		float hb = axe == 0 ? h.y : h.x;
		float hd = axe == 2 ? h.y : h.z;
		float nl = axe == 0 ? n.x : axe == 1 ? n.y : n.z;
		bool o = (axe == 0 ? n.y : n.x) > 0.5;
		st = vec4(o ? qd + hd : qb + hb, ql, hl, 2.0 * (o ? hd : hb));
		if (nl > 0.5) {
			st.yz = vec2(0.0, qb + hb);
		}
	}
}

void fragment() {
	float x = bande == 2 ? mod(st.x, st.w) : st.x;
	float w = st.w;
	float al = st.y;
	float q = al + ph;
	float de = st.z - abs(al);
	float k6 = mod(q, 6.0) - 3.0;
	float ac = x / w;
	float gk = 0.367 / w;
	vec2 sf = vec2(1.0);
	if (w > 1.2) {
		float t = fract(x / 0.56);
		ac = 0.15 + 0.7 * (1.0 - abs(t * 2.0 - 1.0));
		sf.x = t < 0.5 ? 1.0 : -1.0;
		gk = 0.92;
	}
	vec2 u = vec2(0.004 + ac * 0.367, q * 0.5);
	if (de < 0.5) {
		u = vec2(0.379 + ac * 0.242, clamp(de, 0.0, 0.498) * 0.5);
		sf.y = al > 0.0 ? -1.0 : 1.0;
	} else if (abs(k6) < 0.25 && de > 0.6) {
		u = vec2(0.379 + ac * 0.242, (1.0 + abs(k6)) * 0.5);
		sf.y = k6 > 0.0 ? 1.0 : -1.0;
	}
	// Le bas de l'image est à v = 0 (textures retournées du web).
	vec2 iu = vec2(u.x, 1.0 - u.y);
	vec2 gx = vec2(dFdx(st.x) * gk, -dFdx(q) * 0.5);
	vec2 gy = vec2(dFdy(st.x) * gk, -dFdy(q) * 0.5);
	vec3 t = textureGrad(acier_tex, iu, gx, gy).rgb;
	float rk = smoothstep(0.03, 0.16, t.r - t.b);
	vec3 c = st_lin(t) * mix(teinte, vec3(rouille), rk);
	ALBEDO = df_out(st_sale(c, sw));
	ROUGHNESS = mix(0.5, 0.92, rk);
	METALLIC = 0.2 * (1.0 - rk);
	if (relief) {
		vec3 m = textureGrad(acier_n, iu, gx, gy).xyz * 2.0 - 1.0;
		m.xy *= sf;
		NORMAL = st_normale(NORMAL, VERTEX, vec2(st.x, q) * 0.5, m);
	}
#ifdef ST_FONDU
	ALPHA = opacity;
#endif
}
