shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
// Banque de bâtiments : menuiseries, garde-corps, petites pièces et vitres (voir inc/batiment.gdshaderinc).
#define LOT 1
#include "res://shaders/inc/batiment.gdshaderinc"

uniform sampler2D a_c : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D a_n : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 pieces[4];                                                // place des quatre intérieurs dans l'atlas

void fragment() {
	if (v_f > 0.0 && v_f < 1.0 && fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) < v_f) {
		discard;
	}
	vec4 c = texture(a_c, UV), n = texture(a_n, UV);
	vec2 fw = fwidth(UV);
	// Pièces ajourées ; au loin, un pixel sur deux.
	if (n.b < 0.17 + 0.16 * mod(floor(FRAGCOORD.x) + floor(FRAGCOORD.y), 2.0) * smoothstep(0.0008, 0.003, max(fw.x, fw.y))) {
		discard;
	}
	float vitre = step(0.8, n.a), ru = c.a;
	vec3 n0 = NORMAL, b = lineaire(c.rgb), em = vec3(0.0);
#ifdef USINE
	vitre = step(0.85, n.a);
	float me = (1.0 - smoothstep(0.06, 0.14, n.a)) * (1.0 - smoothstep(0.48, 0.62, c.a)) * 0.85, lampe = step(0.62, n.a) * (1.0 - vitre) * step(v_b.g, 0.002);
	b *= mix(vec3(1.0), v_b.g > 0.994 && v_b.g < 0.998 ? v_m.rgb : v_v.rgb, smoothstep(0.25, 0.5, n.a) * (1.0 - vitre) * v_b.b);
#else
	b *= mix(vec3(1.0), v_v.rgb, smoothstep(0.25, 0.5, n.a) * (1.0 - vitre) * v_b.b);
#endif
	vec3 nn = relief ? bosse(n0, VERTEX, UV * vec2(1.0, -1.0), (n.xy * 2.0 - 1.0) * (1.0 - vitre)) : n0;
	vec2 dec = vec2(0.0);
	vec3 q0 = dFdx(VERTEX), q1 = dFdy(VERTEX), a1 = cross(q1, n0), a0 = cross(n0, q0);
	vec2 s0 = dFdx(v_k), s1 = dFdy(v_k);
	if (vitre > 0.5) {
		float i = floor(v_b.g * 255.0 + 0.5), h = hasard(vec2(i, v_d.z * 61.0));
		vec4 r = h < 0.25 ? pieces[0] : h < 0.5 ? pieces[1] : h < 0.75 ? pieces[2] : pieces[3];
		vec2 l = v_k;
		float sm = fract(h * 7.0) > 0.5 ? -1.0 : 1.0;
		l.x = sm < 0.0 ? 1.0 - l.x : l.x;
		if (hq) {
			vec3 gu = a1 * s0.x + a0 * s1.x, gv = a1 * s0.y + a0 * s1.y;
			float d = dot(n0, cross(q0, q1));
			vec3 t = -(VIEW - n0 * dot(VIEW, n0)) / max(dot(VIEW, n0), 0.3);
			if (abs(d) > 1e-12) {
				dec = vec2(dot(gu, t) * sm, dot(gv, t)) / d;
			}
			nn = normalize(n0 + sign(d) * (gu / max(length(gu), 1e-9) * (h - 0.5) + gv / max(length(gv), 1e-9) * (fract(h * 13.0) - 0.5)) * 0.035);
		}
		vec4 f = texture(a_c, r.xy + r.zw * vec2(clamp(l.x + dec.x * 0.10, 0.01, 0.99), 1.0 - clamp(l.y + dec.y * 0.10, 0.01, 0.99)));
		if (hq && f.a < 0.5) {
			vec4 s = texture(a_c, r.xy + r.zw * vec2(clamp(l.x + dec.x * 0.7, 0.01, 0.99), 1.0 - clamp(l.y + dec.y * 0.7, 0.01, 0.99)));
			f = s.a < 0.5 ? s : f;
		}
		float p = min(c.g * c.g * 3.0, 1.0);
		vec3 fl = lineaire(f.rgb);
		b = fl * mix(0.03, 0.42, f.a) * (1.0 - p * 0.8) + b * 0.55;
		em = fl * mix(vec3(1.25, 0.98, 0.66), vec3(1.1, 1.02, 0.9), step(0.8, fract(h * 29.0))) * mix(3.2, 2.0, f.a) * (1.0 - p * 0.6) * step(hasard(vec2(i + 7.0, v_d.z * 83.0)), v_v.w) * nuit;
		ru = min(c.a, 0.35);
	}
#ifdef USINE
	if (vitre < 0.5 && lampe < 0.5) {
		vec2 p = UV * 9.0;
		rouiller(b, ru, me, vec4(1.0, 0.0, 0.5 * exp(-max(v_d.w, 0.0) / 0.3), 0.12 + 0.7 * (0.6 * bruit_doux(p * 2.1 + v_b.g * 99.0 + v_d.z * 31.0) + 0.4 * bruit_doux(p * 9.0))), v_m.w * 0.9, 0.85, 0.5, p / 2.2);
	}
	em += lineaire(c.rgb) * lampe * nuit * (lineaire(c.rgb).r > 0.4 && c.g < 0.3 ? 4.0 : 2.6);          // feu rouge de balisage
#endif
	float d = couche((INV_VIEW_MATRIX * vec4(nn, 0.0)).xyz, v_d, 0.5, 0.5) * (1.0 - vitre);
	ALBEDO = df_out(mix(b, depot, d));
	ROUGHNESS = mix(ru, 0.95, d);
#ifdef USINE
	me *= 1.0 - d;
	em += reflet_metal(nn, VIEW, INV_VIEW_MATRIX, b * 1.35, me, ROUGHNESS, v_b.a * mix(1.0, n.b, 0.8)) * (1.0 - vitre);
	ALBEDO = df_out(mix(b, depot, d) * (1.0 - 0.88 * me));
#endif
	SPECULAR = mix(0.5, 0.9, vitre);
	AO = v_b.a * mix(1.0, n.b, 0.8);
	AO_LIGHT_AFFECT = 0.3;
	NORMAL = nn;
	EMISSION = df_out(em + vitre * reflet(nn, VIEW, INV_VIEW_MATRIX));
}
