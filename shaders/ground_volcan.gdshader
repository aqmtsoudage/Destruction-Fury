// Sol du Réveil du volcan : gravier compact, scories rouges, cendre et dalles de basalte. Le jeu web porte les mêmes
// formules (volcanGround dans docs/index.html).
// - macro : peinture du sol (tools/gen_ground.py, paint_volcan) et traces du match (GroundMarks) ;
// - micro : volcan_mat.webp (R scories, V croûte de basalte, tirés de scans : tools/gen_sols_scans.py), lu à deux échelles ;
//   relief au toucher et parallaxe en High et xHigh, ombre propre dès Standard (rl_*, comme inc/relief.gdshaderinc) ;
// - lumière : ground_rt.b porte la lumière chaude de la lave et des lampes du tunnel, cuite ; les nappes des projecteurs
//   sont calculées quand les vraies lampes n'existent pas (Low, Standard) ; sous la voûte, le ciel n'éclaire presque plus ;
// - effondrements (VolcanPits) : le maillage descend comme la collision ; fissures qui rougeoient, paroi rompue éclairée par
//   le fond, puis la lave qui monte. Rien n'est calculé loin des trous ni avant les premières fissures.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/volcan.gdshaderinc"

uniform sampler2D ground_col : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ground_bump : filter_linear_mipmap, repeat_disable;
uniform sampler2D ground_rt : filter_linear_mipmap, repeat_disable;   // R rugosité, V dalles de basalte, B lumière chaude
uniform sampler2D mat_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 g_origin = vec2(108.0, 80.0);
uniform vec2 g_size = vec2(216.0, 160.0);
uniform bool hq = true;
uniform vec4 pools[6];                        // nappes des projecteurs : x, z, rayon, force
uniform float pool_k = 0.0;
uniform vec3 tint = vec3(0.92);
uniform vec3 key_dir = vec3(-0.545, 0.751, -0.370);      // vers le soleil (ombre propre du relief)

global uniform vec4 df_sky;

varying vec3 wp;
varying float y0;                             // hauteur du sol d'origine

void vertex() {
	y0 = VERTEX.y;
	for (int i = 0; i < PIT_N; i++) {
		if (pit_s[i].x > 0.0 && distance(VERTEX.xz, pits[i].xy) < pits[i].z * 1.25) {
			VERTEX.y = max(y0 - PIT_D * pit_s[i].x * (1.0 - smoothstep(PIT_W, 1.0, pit_r(pits[i], VERTEX.xz))), pit_s[i].z);
		}
	}
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 srgb_lin(vec3 c) {
	return mix(pow(c * 0.9478672986 + 0.0521327014, vec3(2.4)), c * 0.0773993808, vec3(lessThanEqual(c, vec3(0.04045))));
}

// Hauteur de la matière au point u (o.x : part de basalte), pour le relief commun.
float rl_h(vec2 u, vec2 o, float lod) {
	vec2 m = textureLod(mat_tex, u, lod).rg;
	return clamp((mix(m.r, m.g, o.x) - 0.1) * 1.25, 0.0, 1.0);
}
#include "res://shaders/inc/relief.gdshaderinc"
#include "res://shaders/inc/deux_lectures.gdshaderinc"

void fragment() {
	vec2 p = wp.xz, uvg = (p + g_origin) / g_size;
	float d = length(wp - CAMERA_POSITION_WORLD);
	vec3 c = srgb_lin(texture(ground_col, uvg).rgb);
	vec4 rt = texture(ground_rt, uvg);
	float slab = smoothstep(0.35, 0.65, rt.g);
	// Deux échelles non multiples et tournées : le pavage de la matière ne se lit pas.
	vec2 q = p / 2.3, q2 = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p / 7.9;
	vec2 gx = dFdx(q), gy = dFdy(q);
	float px_n = float(textureSize(mat_tex, 0).x), lod = max(log2(sqrt(length(gx) * length(gy)) * px_n), 0.0);
	vec3 m = texture(mat_tex, q).rgb;                 // Standard et Low : le point ne bouge pas
	// Relief (4 cm pour les scories, 7 cm pour le basalte) : parallaxe et ombre propre, comme les autres sols.
	float vsh = 0.0, kr = (1.0 - smoothstep(rl_dist * 0.45, rl_dist, d)) * smoothstep(0.0, 0.5, abs(slab * 2.0 - 1.0)) * step(y0 - wp.y, 0.02);
	kr *= smoothstep(0.8, 0.96, (INV_VIEW_MATRIX * vec4(normalize(NORMAL), 0.0)).y);      // à plat seulement : pas d'étirement sur les rampes
	if (rl_sh > 0 && kr > 0.01) {
		mat2 J = mat2(vec2(1.0 / 2.3, 0.0), vec2(0.0, 1.0 / 2.3));
		vec2 o = vec2(slab, 0.0);
		float e = mix(0.04, 0.07, slab) * kr, h0;
		if (rl_steps > 0) {
			rl_march(q, o, J, e, (wp - CAMERA_POSITION_WORLD) / d, lod, h0);
		} else {
			h0 = rl_h(q, o, lod);
		}
		vsh = rl_shadow(q, o, J, e, key_dir, h0, lod) * kr;
	}
	float tu = in_tun(p);
	vsh *= 1.0 - tu;                          // sous la voûte, pas de soleil
	if (rl_steps > 0) {
		m = tx2(mat_tex, q, gx, gy, px_n);
	}
	vec3 m2 = texture(mat_tex, q2).rgb;
	float fd = 1.0 - smoothstep(22.0, 75.0, d);
	float h = mix(m.r, m.g, slab);
	c *= (1.0 + (h - 0.5) * (rl_sh > 0 ? 1.15 : 0.95) * fd) * (0.80 + 0.40 * mix(m2.r, m2.g, slab)) * (1.0 - 0.5 * vsh);
	vec2 px = 1.0 / vec2(textureSize(ground_bump, 0));
	vec2 sl = vec2(texture(ground_bump, uvg + vec2(px.x, 0.0)).r - texture(ground_bump, uvg - vec2(px.x, 0.0)).r,
		texture(ground_bump, uvg + vec2(0.0, px.y)).r - texture(ground_bump, uvg - vec2(0.0, px.y)).r) * 0.025 / (g_size * px);
	vec2 tn = -sl * 1.7;
	if (hq && fd > 0.0) {
		// Pentes : trois lectures au même niveau, celui de la moitié du grand axe (plus bas, elles scintilleraient au loin).
		float lx = max(length(gx), length(gy)), ls = log2(max(abs(gx.x * gy.y - gx.y * gy.x) / max(lx, 1e-9), lx * 0.5) * px_n);
		vec2 e0 = textureLod(mat_tex, q, ls).rg, e1 = textureLod(mat_tex, q + vec2(0.004, 0.0), ls).rg, e2 = textureLod(mat_tex, q + vec2(0.0, 0.004), ls).rg;
		float hs = mix(e0.r, e0.g, slab);
		tn += vec2(hs - mix(e1.r, e1.g, slab), hs - mix(e2.r, e2.g, slab)) * mix(2.6, 2.2, slab) * fd;
	}
	NORMAL = normalize(normalize(NORMAL) + (VIEW_MATRIX * vec4(tn.x, 0.0, tn.y, 0.0)).xyz);

	vec3 em = c * AMBER * rt.b * 3.1 * (1.0 - 0.1 * (1.0 - tu) * (1.0 - sin(t * 0.9 + p.x * 0.05)));
	if (pool_k > 0.0) {
		float s = 0.0;
		for (int i = 0; i < 6; i++) {
			float r = length(p - pools[i].xy) / pools[i].z;
			s += pools[i].w * exp(-r * r * 2.2);
		}
		em += c * vec3(1.0, 0.94, 0.84) * s * pool_k * (1.0 - tu);
	}
	c *= mix(1.0 + 0.8 * eye, 0.30, tu);
	float lava = 0.0;
	for (int i = 0; i < PIT_N; i++) {
		vec4 s = pit_s[i];
		vec2 o = p - pits[i].xy;
		float l = length(o), R = pits[i].z;
		if (s.y <= 0.0 || l > R * 2.4) {
			continue;
		}
		float r = pit_r(pits[i], p), far = max(length(vec2(l, wp.y - s.z)) - R * 0.8, 0.0);
		// Fissures : elles s'ouvrent du centre vers le bord, puis restent autour du trou.
		float cr = texture(mat_tex, p / 4.3 + pits[i].w).b;
		float open = s.y * (1.0 - smoothstep(0.55 + 0.6 * s.y, 0.75 + 0.6 * s.y, r + (m2.r - 0.5) * 0.3));
		float g = (1.0 - smoothstep(0.0, 0.05 + 0.30 * open, cr)) * open;
		float edge = 1.0 - smoothstep(0.0, 0.05, abs(r - 1.0 + (h - 0.5) * 0.10));
		g = max(g, edge * smoothstep(0.35, 1.0, s.y) * (1.0 - s.x));
		// Paroi rompue : roche sombre en lits, plus claire sur les arêtes ; la lave l'éclaire par-dessous.
		float wall = smoothstep(0.03, 0.22, y0 - wp.y) * s.x;
		vec3 rock = srgb_lin(vec3(0.21, 0.175, 0.17)) * (0.35 + 1.5 * texture(mat_tex, p / 1.7 + wp.y * 0.4).g) * (0.7 + 0.3 * sin(wp.y * 11.0 + m2.r * 9.0));
		c = mix(c, rock, wall);
		if (wall > 0.0) {
			vec3 gn = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
			NORMAL = normalize(mix(NORMAL, gn * (dot(gn, VERTEX) > 0.0 ? -1.0 : 1.0), wall));
		}
		float lit = s.x * (0.85 + 0.15 * sin(t * 1.7 + pits[i].w * 3.0));
		em += (c + 0.012) * AMBER * lit * (wall * 9.0 * exp(-max(wp.y - s.z, 0.0) * 1.5) + 2.6 * exp(-far * 0.42) * (1.0 - wall));
		em *= 1.0 - g;
		// Lave au fond : vive d'abord, puis des plaques de croûte y dérivent.
		float in_l = s.x * smoothstep(-0.05, 0.05, s.z - (y0 - PIT_D * s.x * (1.0 - smoothstep(PIT_W, 1.0, r))));
		if (in_l > 0.0) {
			float f0 = fract(t / 7.0), f1 = fract(t / 7.0 + 0.5);
			vec2 dir = vec2(cos(pits[i].w * 2.0), sin(pits[i].w * 2.0)) * 0.22, b = o / 9.0 + vec2(sin(o.y * 0.6 + t * 0.7), cos(o.x * 0.5 - t * 0.6)) * 0.012;
			float k = mix(texture(mat_tex, b - dir * f0).b, texture(mat_tex, b - dir * f1 + vec2(0.37, 0.19)).b, abs(f0 * 2.0 - 1.0));
			float z = texture(mat_tex, o / 31.0 + dir * t * 0.05).r;
			float he = mix(1.05, 0.62, smoothstep(3.0, 14.0, s.w)) + (z - 0.5) * 0.9 + 0.35 * smoothstep(0.62, 0.95, r);
			float lg = 1.0 - smoothstep(0.0, mix(0.16, 1.15, clamp(he, 0.0, 1.0)), k);
			lg = clamp(lg * (0.82 + 0.4 * he) + 0.30 * clamp(he - 0.35, 0.0, 1.0), 0.0, 1.05);
			g = mix(g, max(lg, 0.30 * (1.0 - smoothstep(0.0, 0.62, k))), in_l);
			lava = max(lava, in_l);
		}
		float hot = max(lava, smoothstep(0.02, 0.3, g));
		em = mix(em, df_untonemap(lava_ramp(g), df_sky.w), hot);
		c *= 1.0 - hot;
	}
	ALBEDO = df_out(c * tint);
	EMISSION = df_out(em);
	float rf = mix(rt.r, rt.r - 0.12 * (1.0 - h), slab);
	ROUGHNESS = clamp(rf, 0.48, 1.0);
	METALLIC = 0.0;
	SPECULAR = 0.05 + 0.05 * slab * smoothstep(0.66, 0.46, rt.r);        // seuls les pavés vitrifiés accrochent le couchant
}
