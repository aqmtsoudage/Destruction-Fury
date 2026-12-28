// Sable du Dôme et de Pacific Fury, neige d'Alaska : une seule image tirée d'un scan (rouge et vert : pentes, bleu : hauteur ;
// tools/gen_sols_scans.py), carreau lu à deux échelles qui ne se croisent que sur une couture étroite, avec le relief de
// relief.gdshaderinc ; au ras des roues, la même image cinq fois plus petite donne le grain (High et plus). Même calcul dans
// docs/index.html (SABF, SABM). Le shader qui l'inclut définit vn2.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform sampler2D sable_tex : filter_linear_mipmap, repeat_enable;      // voir ground.gdshader : points noirs de l'anisotrope
#else
uniform sampler2D sable_tex : filter_linear_mipmap_anisotropic, repeat_enable;
#endif
float rl_h(vec2 u, vec2 o, float lod) { return textureLod(sable_tex, vec2(u.x, -u.y), lod).b; }
#include "res://shaders/inc/relief.gdshaderinc"
#include "res://shaders/inc/deux_lectures.gdshaderinc"

uniform vec3 sab = vec3(1.9, 0.0242, 0.61);    // carreau (m), épaisseur du relief (m), hauteur moyenne (SABLES de arena.gd)
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform float macro_on = 0.0;                  // variation large (macro.webp, comme le sol commun) : 0 en Low
uniform bool macro_2 = false;                  // seconde lecture : High et plus, hors téléphones
uniform bool sab_leger = false;                // neige sur téléphone : sable_leger

// Variation large : ton (x), sec ou humide (y), écarts à la moyenne.
vec2 sab_mac(vec2 p) {
	vec2 m = texture(macro_tex, p * 0.0208).rg - 0.5;
	if (macro_2) {
		m += (texture(macro_tex, RL_R * p * 0.079 + 0.31).rg - 0.5) * 0.55;
	}
	return m;
}

// Rend la pente (x, z), la hauteur (écart à la moyenne) et l'ombre propre ; p suit le relief. v : regard vers le sol (m),
// k : force (0 sur la roche, dans les traces, sous l'eau), gx et gy : dérivées du sol non déplacé.
vec4 sable(inout vec2 p, vec3 v, float k, vec2 gx, vec2 gy, vec3 key) {
	float dc = length(v), bl = smoothstep(0.41, 0.59, vn2(p * 0.09 + 3.0)), sh = 0.0, h0;
	float fd = k * (1.0 - smoothstep(28.0, 80.0, dc));
	float kr = k * (1.0 - smoothstep(rl_dist * 0.45, rl_dist, dc)) * smoothstep(0.0, 0.5, abs(bl * 2.0 - 1.0));
	v /= dc;
	float t = 1.0 / sab.x;
	mat2 R = RL_R * (0.71 * t);
	mat2 J = bl < 0.5 ? mat2(vec2(t, 0.0), vec2(0.0, t)) : R;
	vec2 c = bl < 0.5 ? vec2(0.0) : vec2(0.37), u = J * p + c;
	float px = float(textureSize(sable_tex, 0).x), lod = log2(sqrt(length(gx) * length(gy)) * length(J[0]) * px);
	if (rl_steps > 0 && kr > 0.01) {
		p += rl_march(u, vec2(0.0), J, sab.y * kr, v, lod, h0);
		if (rl_sh > 0) {
			sh = rl_shadow(u, vec2(0.0), J, sab.y, key, h0, lod) * kr;
		}
	}
	vec3 n = vec3(0.0);
	vec2 fk = vec2(1.0, -1.0);
	if (bl < 0.996) {
		n += tx2(sable_tex, p * t * fk, gx * t * fk, gy * t * fk, px) * (1.0 - bl);
	}
	if (bl > 0.004) {
		vec3 m = tx2(sable_tex, (R * p + 0.37) * fk, R * gx * fk, R * gy * fk, px);
		m.xy = (m.xy - 0.5) * RL_R + 0.5;
		n += m * bl;
	}
	// Grain au ras des roues : la même image, cinq fois plus petite.
	float fg = rl_steps > 0 ? 1.0 - smoothstep(5.0, 14.0, dc) : 0.0;
	if (fg > 0.0) {
		vec3 g = textureLod(sable_tex, R * p * 7.3 * fk, lod + log2(bl < 0.5 ? 5.183 : 7.3)).rgb - vec3(0.5, 0.5, sab.z);
		n += vec3((g.xy * RL_R) * 0.8, g.z * 0.45) * fg;
	}
	if (rl_steps == 0 && rl_sh > 0 && kr > 0.01) {
		sh = rl_shadow(u, vec2(0.0), J, sab.y, key, n.z, lod) * kr;
	}
	return vec4((n.xy * 2.0 - 1.0) * fd, (n.z - sab.z) * fd, sh);
}

// Téléphones, neige : pas de relief à suivre, une lecture par échelle, couture bl tirée de macro.webp, déjà lue ; à peu près le
// coût du grain calculé qu'elle remplace. Même calcul dans docs/index.html (SABL).
vec4 sable_leger(vec2 p, float dc, float k, vec2 gx, vec2 gy, float bl) {
	float fd = k * (1.0 - smoothstep(28.0, 80.0, dc)), t = 1.0 / sab.x, px = t * float(textureSize(sable_tex, 0).x);
	float l = 0.5 * log2(length(gx) * length(gy) * px * px);
	vec2 fk = vec2(1.0, -1.0);
	vec3 n = vec3(0.0);
	if (bl < 0.996) {
		n += textureLod(sable_tex, p * t * fk, l).rgb * (1.0 - bl);
	}
	if (bl > 0.004) {
		vec3 m = textureLod(sable_tex, (RL_R * (0.71 * t) * p + 0.37) * fk, l - 0.494).rgb;
		m.xy = (m.xy - 0.5) * RL_R + 0.5;
		n += m * bl;
	}
	return vec4((n.xy * 2.0 - 1.0) * fd, (n.z - sab.z) * fd, 0.0);
}
