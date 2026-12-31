shader_type spatial;
// Sol du Skatepark à partir de Standard : béton coulé lissé, mêmes calculs que le bloc BTG de docs/index.html.
// Le Low garde ground.gdshader et ses anciennes images.
// - peinture (tools/gen_ground.py beton) : teinte, taches, huile, gomme ; mat_tex : R reprise d'asphalte, V rugosité, B dalles à joints ;
// - détail (tools/gen_beton.py) : chaque dalle de 6 m lit son propre endroit des deux images, tourné d'un quart de tour une fois
//   sur deux : une lecture de chaque, pas de motif répété, les ruptures tombent dans les joints ;
// - joints sciés de 3 cm calculés au pixel ;
// - textures « Simples » : grain calculé d'avant, à 0,35, avec les joints et la rugosité de la peinture.
render_mode cull_back;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap, repeat_disable;
uniform sampler2D mat_tex : filter_linear_mipmap, repeat_disable;
// Compatibility : pas d'anisotropie avec textureGrad (points noirs sur llvmpipe, voir ground.gdshader).
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform sampler2D grain_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D usure_tex : filter_linear_mipmap, repeat_enable;
#else
uniform sampler2D grain_tex : filter_linear_mipmap_anisotropic, repeat_enable;      // R, V normale (x, z), B ton ; 3 m. « Simples » : grain de l'enrobé
uniform sampler2D usure_tex : filter_linear_mipmap_anisotropic, repeat_enable;      // R fissures, V taches, B gravillon ; 6 m
#endif
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 g_origin = vec2(94.0, 68.0);
uniform vec2 g_size = vec2(188.0, 136.0);
uniform bool hq = true;
uniform bool pbr = true;
uniform bool traits = false;                   // High et au-delà : bord des lignes peintes recoupé de près

uniform float reflet = 0.5;                     // 0 : pas de sonde sur le sol (reflets « Simples » : sa bande peinte y mettait un voile bleu, absent du jeu web)

varying vec3 wp;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
vec3 srgb_lin(vec3 c) {
	return mix(pow(c * 0.9478672986 + 0.0521327014, vec3(2.4)), c * 0.0773993808, vec3(lessThanEqual(c, vec3(0.04045))));
}

const vec3 W = vec3(0.9, 0.3, -0.6);
// Bord des lignes peintes recoupé entre les deux couleurs les plus opposées à 17 cm autour (trait_net de ground.gdshader).
vec3 trait_net(vec3 c, float gl, vec2 uv, vec2 ex, vec2 ey, vec2 p, float px, float d0) {
	vec3 hi = c, lo = c;
	float l = dot(c, W), lh = l, ll = l;
	for (int i = 0; i < 4; i++) {
		vec2 o = i < 2 ? vec2(float(i) * 2.0 - 1.0, 0.0) : vec2(0.0, float(i) * 2.0 - 5.0);
		vec3 q = srgb_lin(textureGrad(ground_col, uv + o * 0.17 / g_size, ex, ey).rgb);
		float lq = dot(q, W);
		if (lq > lh) { lh = lq; hi = q; }
		if (lq < ll) { ll = lq; lo = q; }
	}
	float k = gl * smoothstep(0.05, 0.16, lh - ll) * (1.0 - smoothstep(20.0, 34.0, d0));
	if (k <= 0.0) {
		return c;
	}
	float f = clamp(px * 4.0, 0.07, 0.5);
	return mix(c, mix(lo, hi, smoothstep(0.5 - f, 0.5 + f, (l - ll) / (lh - ll) + (vn2(p * 47.0) - 0.5) * 0.2 + (vn2(p * 13.0) - 0.5) * 0.06)), k);
}

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float gb = hq ? 0.0 : 0.585;                   // Standard : peinture lue un peu plus floue (ground.gdshader)
	vec2 p = wp.xz, uvg = (p + g_origin) / g_size;
	vec2 ddx = dFdx(p), ddy = dFdy(p);
	vec3 m = texture(mat_tex, uvg).rgb;
	vec3 c = srgb_lin(texture(ground_col, uvg, gb).rgb);
	float dist = length(VERTEX);
	if (traits) {
		float l0 = dot(c, W), lx = length(ddx), ly = length(ddy);
		float gl = smoothstep(0.07, 0.15, max(abs(dFdx(l0)) / max(lx, 1e-5), abs(dFdy(l0)) / max(ly, 1e-5)));
		if (gl > 0.0 && dist < 34.0) {
			c = trait_net(c, gl, uvg, ddx / g_size, ddy / g_size, p, max(lx, ly), dist);
		}
	}
	float rf = m.g, ton = 0.5, gh = 0.0;
	vec2 pn = vec2(0.0);
	if (pbr) {
		float fdd = 1.0 - smoothstep(30.0, 90.0, dist), as = m.r;
		vec2 ce = floor((p + vec2(303.0, 300.0)) / 6.0), h = vec2(hs2(ce), hs2(ce + 19.0));
		bool tq = fract(h.x * 7.3) > 0.5;
		vec2 q = tq ? vec2(p.y, -p.x) : p, dx = tq ? vec2(ddx.y, -ddx.x) : ddx, dy = tq ? vec2(ddy.y, -ddy.x) : ddy;
		vec3 al = textureGrad(grain_tex, q / 3.0 + h, dx / 3.0, dy / 3.0).rgb;
		vec3 us = textureGrad(usure_tex, q / 6.0 + h.yx, dx / 6.0, dy / 6.0).rgb;
		vec2 n2 = al.rg * 2.0 - 1.0;
		pn = (tq ? vec2(-n2.y, n2.x) : n2) * (0.42 + 0.7 * as) * fdd;
		ton = al.b;
		float ck = us.r * (1.0 - as) * (0.2 + 0.8 * smoothstep(0.4, 0.5, h.y));      // toutes les dalles ne sont pas fissurées
		c *= mix(1.0, al.b * 2.0, (1.0 - as) * 0.85 * fdd) * mix(1.0, us.g * 2.0, (1.0 - as) * 0.8) * mix(1.0, us.b * 2.0, as * 0.9 * fdd) * (1.0 - 0.8 * ck);
		vec2 mc = texture(macro_tex, p * 0.0208).rg - 0.5;
		c *= 1.0 + mc.r * 0.3;
		c *= mix(vec3(1.0), vec3(1.05, 1.01, 0.95), mc.g);
		rf += (0.5 - al.b) * 0.3 * fdd + (0.5 - us.g) * 0.5 * (1.0 - as) + ck * 0.3;
	} else {
		float db = hq ? 0.0 : 1.0;
		vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p, r2 = mat2(vec2(0.6, 0.8), vec2(-0.8, 0.6)) * p;
		float as = texture(grain_tex, p / 1.7, db).r * 0.6 + texture(grain_tex, q / 4.3, db).r * 0.4;
		float am = texture(grain_tex, r2 / 0.55 + 0.71, db).r;
		float fd = 1.0 - smoothstep(5.0, 24.0, dist);
		c *= mix(1.0, 0.62 + 0.76 * as, 0.35) * mix(1.0, 0.75 + 0.5 * am, fd * 0.28);
		gh = as * 0.5 + am * 0.4 * fd;
		if (hq) {                                  // plaques un peu plus sombres, grains clairs qui brillent
			float ga = step(0.92, am) * fd;
			c = c * (1.0 - smoothstep(0.62, 0.8, vn2(p * 0.37 + 9.0)) * 0.2) + vec3(0.05) * ga;
			rf = mix(rf, 0.42, ga);
		}
	}
	// Joints sciés, sur la grille de paint_skate : jamais plus fins qu'un pixel, pâlis d'autant, donc sans scintillement ; bord un
	// peu ébréché par le grain, creux visible à moins de 20 m.
	if (m.b > 0.02) {
		vec2 a = mod(p + vec2(306.0, 303.0), 6.0) - 3.0;
		vec2 f = max(abs(ddx) + abs(ddy), vec2(0.0005)), w = max(vec2(0.03 + (ton - 0.5) * 0.03), f);
		vec2 k = clamp(0.5 + (w * 0.5 - abs(a)) / f, 0.0, 1.0) * min(vec2(1.0), 0.03 / w);
		float j = max(k.x, k.y) * smoothstep(0.3, 0.7, m.b);
		c *= 1.0 - 0.72 * j;
		rf += 0.3 * j;
		pn -= sign(a) * k * (1.0 - k) * 2.4 * m.b * (1.0 - smoothstep(0.004, 0.02, f));
	}
	ALBEDO = df_out(c);
	ROUGHNESS = clamp(rf, 0.2, 1.0);
	METALLIC = 0.0;
	SPECULAR = reflet;                           // la sonde seulement ; le reflet direct est dans light()

	// Relief : carte de bosses (bumpScale 0,05) comme three.js, puis le grain.
	vec2 dstx = ddx / g_size, dsty = ddy / g_size;
	float hll = 0.05 * texture(ground_bump, uvg, gb).r;
	float dbx = 0.05 * texture(ground_bump, uvg + dstx, gb).r - hll + dFdx(gh) * (hq ? 0.036 : 0.022);
	float dby = 0.05 * texture(ground_bump, uvg + dsty, gb).r - hll + dFdy(gh) * (hq ? 0.036 : 0.022);
	vec3 n = normalize(NORMAL), sx = dFdx(VERTEX), sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, n), r2 = cross(n, sx);
	float fdet = dot(sx, r1);
	n = normalize(abs(fdet) * n - sign(fdet) * (dbx * r1 + dby * r2));
	NORMAL = normalize(n + (VIEW_MATRIX * vec4(pn.x * 1.1, 0.0, pn.y * 1.1, 0.0)).xyz);
}

// Mêmes lois que le moteur (Lambert, GGX, Schlick), mais le reflet direct plafonne en douceur : face au couchant, le béton
// poli brûlait à blanc et effaçait le marquage. Même formule dans docs/index.html.
void light() {
	float nl = max(dot(NORMAL, LIGHT), 0.0);
	if (nl > 0.0) {
		vec3 e = LIGHT_COLOR * ATTENUATION * nl;
		DIFFUSE_LIGHT += e / PI;
		vec3 h = normalize(VIEW + LIGHT);
		float nv = max(dot(NORMAL, VIEW), 1e-4), nh = max(dot(NORMAL, h), 0.0), lh = max(dot(LIGHT, h), 0.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
		float g = 0.5 / max(mix(2.0 * nl * nv, nl + nv, a), 1e-4);
		vec3 s = e * (a2 / (PI * d * d) * g * (0.04 + 0.96 * pow(1.0 - lh, 5.0)) * SPECULAR_AMOUNT);
		SPECULAR_LIGHT += s / (1.0 + dot(s, vec3(0.3333)) * 9.0);
	}
}
