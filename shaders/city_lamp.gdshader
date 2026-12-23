// City, crépuscule après l'averse : lanternes, vitrines et cinéma (MultiMesh, une seule commande de dessin). Chaque
// instance porte deux panneaux : un halo doux face à la caméra (UV2.x = 0) et le reflet de la source sur le sol
// mouillé (UV2.x = 1), une bande posée au sol entre la source et la caméra, calculée comme un vrai reflet rugueux
// (GGX, Fresnel) : elle s'étire vers le regard et glisse avec lui. Un immeuble entre les deux l'arrête (canal G de
// ground_rt, gen_ground.py). Même calcul dans docs/index.html (cityGlow).
// Instance : position = la source ; couleur (linéaire) = teinte ; custom = force du reflet, rayon du halo (m), force du halo.
shader_type spatial;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
// L'image y est déjà en sRGB quand la lueur s'y ajoute (tonemap compris si la 3D est à 100 %, fait à la fin sinon) :
// fondu « écran », le fond s'efface d'autant. Une simple addition brûlait au blanc où plusieurs reflets se croisent.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/inc/untonemap.gdshaderinc"
const float EXPO = 1.0185;                    // exposition de City (Weather : 1,1 / 1,08)

// Couleur affichée d'une lumière linéaire (ACES de Godot, puis sRGB).
vec3 shown(vec3 c) {
	c *= 1.8 * EXPO;
	c = vec3(dot(vec3(0.59719, 0.35458, 0.04823), c), dot(vec3(0.076, 0.90834, 0.01566), c), dot(vec3(0.0284, 0.13383, 0.83777), c));
	c = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.432951) + 0.238081);
	c = vec3(dot(vec3(1.60475, -0.53108, -0.07367), c), dot(vec3(-0.10208, 1.10813, -0.00605), c), dot(vec3(-0.00327, -0.07276, 1.07602), c));
	return 1.055 * pow(clamp(c, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.4)) - 0.055;
}
#else
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#endif
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D ground_rt : filter_linear, repeat_disable;
uniform vec2 g_origin = vec2(72.0, 48.0);
uniform vec2 g_size = vec2(144.0, 96.0);
uniform float wet = 0.8;

const float Y = 0.03;                         // hauteur de la bande au-dessus de la chaussée
const float A0 = 0.2;                         // rugosité (alpha GGX) du sol mouillé le plus terne

varying vec3 v_lamp;
varying vec3 v_wp;
varying vec3 v_col;
varying float v_kind;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
// Pente du même bruit.
vec2 vn2_g(vec2 p) {
	vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
	float a = hs2(i), b = hs2(i + vec2(1.0, 0.0)), c = hs2(i + vec2(0.0, 1.0)), d = hs2(i + vec2(1.0, 1.0));
	return 6.0 * f * (1.0 - f) * vec2(mix(b - a, d - c, u.y), mix(c - a, d - b, u.x));
}

void vertex() {
	vec3 lp = MODEL_MATRIX[3].xyz, cam = CAMERA_POSITION_WORLD, q = lp;
	vec2 dv = cam.xz - lp.xz;
	float D = max(length(dv), 0.5);
	vec2 d = dv / D;
	v_kind = UV2.x;
	v_lamp = lp;
	if (UV2.x > 0.5) {
		v_col = COLOR.rgb * INSTANCE_CUSTOM.x;
		// Bande utile : là où le demi-vecteur reste proche de la verticale (plus loin, rien ne se voit).
		float hc = max(cam.y - Y, 0.3), h = lp.y - Y, s = 0.95;
		float ts = D * h / (h + hc);
		float t0 = h / (h / ts + s), t1 = D - hc / (hc / (D - ts) + s), fr = t1;
		for (int i = 1; i <= 10; i++) {
			float t = t1 * float(i) * 0.1;
			if (textureLod(ground_rt, (lp.xz + d * t + g_origin) / g_size, 0.0).g < 0.5) {
				fr = t - t1 * 0.1;
				break;
			}
		}
		t1 = max(min(t1, fr), t0);
		vec2 g = lp.xz + d * mix(t0, t1, UV.y) + vec2(-d.y, d.x) * (UV.x * 2.0 - 1.0) * s * h * hc / (h + hc);
		q = vec3(g.x, Y, g.y);
	} else {
		v_col = COLOR.rgb * INSTANCE_CUSTOM.z;
		vec2 o = (UV * 2.0 - 1.0) * INSTANCE_CUSTOM.y;
		q = lp + INV_VIEW_MATRIX[0].xyz * o.x + INV_VIEW_MATRIX[1].xyz * o.y;
	}
	v_wp = q;
	VERTEX = (VIEW_MATRIX * vec4(q, 1.0)).xyz;
}

void fragment() {
	vec2 u = UV * 2.0 - 1.0;
	float k;
	if (v_kind > 0.5) {
		vec3 l = v_lamp - v_wp, v = CAMERA_POSITION_WORLD - v_wp;
		float l2 = dot(l, l);
		v = normalize(v);
		vec3 h = l / sqrt(l2) + v;
		// Petites vagues du film d'eau ; plaques plus lisses aux mêmes endroits que ground.gdshader (pm).
		h.xz += vn2_g(v_wp.xz * 5.0) * 0.036 * h.y;
		h = normalize(h);
		float a = mix(A0, 0.09, smoothstep(0.52, 0.7, vn2(v_wp.xz * 0.09 + 7.0)) * wet);
		float a2 = a * a, q = h.y * h.y * (a2 - 1.0) + 1.0, f = 1.0 - clamp(dot(v, h), 0.0, 1.0);
		k = a2 / (3.1416 * q * q) * (0.04 + 0.96 * f * f * f * f * f) / (4.0 * max(v.y, 0.06) * l2);
		k *= (1.0 - smoothstep(0.7, 1.0, abs(u.x))) * (1.0 - smoothstep(0.85, 1.0, abs(u.y))) * wet;
	} else {
		k = pow(max(0.0, 1.0 - length(u)), 2.6);
	}
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// Ce que la lumière ajoute à l'écran sur un fond moyen (chaussée ou façade), comme cityGlow du jeu web.
	vec3 b = v_kind > 0.5 ? vec3(0.05, 0.045, 0.05) : vec3(0.1);
	vec3 s = max(shown(b + v_col * k) - shown(b), vec3(0.0));
	ALBEDO = df_out(max(df_untonemap(s, EXPO) - df_untonemap(vec3(0.0), EXPO), vec3(0.0)));      // rien où s est nul
	ALPHA = dot(s, vec3(0.4, 0.4, 0.2));
#else
	ALBEDO = v_col * k;
#endif
}
