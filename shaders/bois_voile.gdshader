// Une promenade dans les bois : lanternes (0), rayons de soleil (1), brume (2) et son arc-en-ciel, lucioles (3), fumée du refuge (4).
// Une instance par carré, un seul dessin. INSTANCE_CUSTOM : nature, hasard, sorte de brume, place dans le cycle ; COLOR : taille x 1/4.
// Mélange prémultiplié : la lumière s'ajoute (alpha 0), les voiles recouvrent. Voir boFx dans docs/index.html.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/bois.gdshaderinc"

global uniform vec4 df_sky;
uniform float sh = 1.0;                       // rayons
uniform float fy = 0.0;                       // lucioles
uniform float mi = 0.35;                      // brume au sol
uniform float lp = 0.3;                       // lanternes
uniform float fv = 0.0;                       // cascade qui se dévoile
// 1 : l'image est convertie après le mélange, voiles et lumières s'écrivent en linéaire ; 0 (Compatibilité à pleine résolution) :
// chaque fragment est converti avant, il faut les composer en couleurs affichées, comme dans le jeu web.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform float post = 0.0;
#else
const float post = 1.0;
#endif

varying vec2 v_q;
varying vec4 v_k;
varying vec3 v_d;
varying vec3 v_c;

// Couleur affichée d'une lumière : l'aller dont df_untonemap est le retour.
vec3 bv_vue(vec3 c) {
	c *= 1.8 * df_sky.w;
	vec3 x = vec3(dot(vec3(0.59719, 0.35458, 0.04823), c), dot(vec3(0.076, 0.90834, 0.01566), c), dot(vec3(0.0284, 0.13383, 0.83777), c));
	x = (x * (x + 0.0245786) - 0.000090537) / (x * (0.983729 * x + 0.432951) + 0.238081);
	x = vec3(dot(vec3(1.60475, -0.53108, -0.07367), x), dot(vec3(-0.10208, 1.10813, -0.00605), x), dot(vec3(-0.00327, -0.07276, 1.07602), x));
	return clamp(1.055 * pow(clamp(x, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.4)) - 0.055, vec3(0.0), vec3(1.0));
}

void vertex() {
	vec2 q = VERTEX.xy, z = COLOR.rg * 4.0;
	float k = INSTANCE_CUSTOM.x, s = INSTANCE_CUSTOM.y, al = 0.0;
	vec3 o = MODEL_MATRIX[3].xyz, cam = CAMERA_POSITION_WORLD, p = o, vr = INV_VIEW_MATRIX[0].xyz, vu = INV_VIEW_MATRIX[1].xyz;
	float ds = distance(cam, o), g = bo_vent(o.xz);
	v_c = vec3(0.0);
	v_q = q;
	if (k < 0.5) {
		al = lp * (0.88 + 0.12 * sin(b_t * 7.0 + s * 40.0) * sin(b_t * 2.3 + s * 9.0));
		p = o + (vr * q.x + vu * q.y) * (1.5 * z.x);
		v_c = vec3(1.0, 0.56, 0.2) * al;
	} else if (k < 1.5) {
		vec3 c = cam - o, x = normalize(cross(b_sd, c));
		p = o - b_sd * 2.0 + x * (q.x * 1.5 * z.x * (1.0 + 0.12 * sin(b_t * 0.31 + s * 20.0)) + g * sin(b_t * 0.9 + s * 30.0) * 0.5) + b_sd * ((q.y * 0.5 + 0.5) * 34.0 * z.y);
		float ph = max(dot(normalize(p - cam), b_sd), 0.0);
		al = sh * (0.2 + 1.25 * ph * ph) * (0.55 + 0.45 * sin(b_t * 0.23 + s * 50.0)) * (1.0 + 4.2 * bo_or(o.xz)) * smoothstep(3.0, 16.0, length(cross(c, b_sd)));
		v_c = b_su * al * 0.085;
	} else if (k < 2.5) {
		float w = step(0.5, INSTANCE_CUSTOM.z);
		vec3 d = vec3(sin(b_t * 0.11 + s * 9.0), 0.25 * sin(b_t * 0.17 + s * 17.0), cos(b_t * 0.09 + s * 23.0)) * (1.2 + w * 1.6);
		p = o + d + vr * q.x * (w > 0.5 ? 7.0 : 4.2) * z.x + (w > 0.5 ? vec3(0.0, 1.0, 0.0) : vu) * q.y * (w > 0.5 ? 3.2 : 4.2) * z.y;
		al = (w > 0.5 ? mi * 0.34 : 0.3 + 0.22 * fv) * smoothstep(4.0, 22.0, ds);
		v_c = b_am * 0.42 + b_su * (w > 0.5 ? 0.12 : 0.3);
	} else if (k < 3.5) {
		p = o + vec3(sin(b_t * 0.43 + s * 31.0), 0.5 * sin(b_t * 0.71 + s * 57.0), cos(b_t * 0.37 + s * 73.0)) * 1.5;
		al = fy * pow(max(0.5 + 0.5 * sin(b_t * (1.1 + s) + s * 90.0), 0.0), 2.2);
		p += (vr * q.x + vu * q.y) * (0.17 + 0.0055 * ds);
		v_c = vec3(0.85, 1.0, 0.28) * al * 2.2;
	} else {
		float a = fract(b_t * 0.055 + s);
		p = o + vec3(b_gv.x, 0.0, b_gv.y) * a * a * 9.0 * (1.0 + g) + vec3(0.0, a * 11.0, 0.0) + (vr * q.x + vu * q.y) * (0.5 + 3.4 * a);
		al = 0.2 * smoothstep(0.0, 0.08, a) * (1.0 - a);
		v_c = b_am * 0.5 + b_su * 0.12;
	}
	v_k = vec4(k, s, INSTANCE_CUSTOM.z, al);
	v_d = p - cam;
	POSITION = al <= 0.001 ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0));
}

void fragment() {
	float k = v_k.x, r = length(v_q), a = 0.0;
	vec3 ad = vec3(0.0);                      // lumière ajoutée, en couleur affichée
	vec3 arc = vec3(0.0);                     // arc-en-ciel : il teinte ce qu'il couvre, car un simple ajout ne se verrait pas sur la cascade claire
	float am = 0.0;
	if (k < 0.5) {
		float h = max(0.0, 1.0 - r);
		ad = v_c * (h * h * h * 0.8 + h * h * 0.1);
	} else if (k < 1.5) {
		float v = v_q.y * 0.5 + 0.5, e = 1.0 - v_q.x * v_q.x;
		ad = v_c * e * e * (0.55 + 0.9 * vn2(vec2(v_q.x * 3.0 + v_k.y * 40.0, b_t * 0.07 + v_k.y * 9.0))) * smoothstep(0.0, 0.14, v) * pow(max(1.0 - v, 0.0), 0.7) * 1.6;
	} else if (k < 2.5) {
		float n = vn2(v_q * 1.6 + vec2(b_t * 0.07 + v_k.y * 30.0, v_k.y * 11.0)) * 0.6 + vn2(v_q * 3.7 - vec2(b_t * 0.05, v_k.y * 50.0)) * 0.4;
		a = v_k.w * smoothstep(1.0, 0.15, r) * smoothstep(0.22, 0.72, n + 0.25 * (1.0 - r));
		if (v_k.z < 0.5) {                    // arc-en-ciel dans la brume de la cascade, à 42° du point opposé au soleil
			float x = degrees(acos(clamp(dot(normalize(v_d), -b_sd), -1.0, 1.0)));
			vec3 e = (vec3(x) - vec3(42.6, 41.4, 40.2)) / 0.8;
			arc = exp(-e * e);
			am = min(0.6, 1.5 * a) * max(arc.r, max(arc.g, arc.b)) * (1.0 - b_cl) * (1.0 - b_nt);
			arc = (arc + 0.12) * b_su * 0.4;
		}
	} else if (k < 3.5) {
		float h = max(0.0, 1.0 - r);
		ad = v_c * (h * h * h + smoothstep(0.3, 0.1, r));
	} else {
		float n = vn2(v_q * 1.5 + v_k.y * 30.0) * 0.6 + vn2(v_q * 4.0 + v_k.y * 70.0) * 0.4;
		a = v_k.w * smoothstep(1.0, 0.2, r) * smoothstep(0.2, 0.7, n);
	}
	if (a + max(ad.r, max(ad.g, ad.b)) < 0.004) {
		discard;
	}
	float vo = a * step(1.5, k) * (1.0 - step(2.5, k) * step(k, 3.5)) * (1.0 - am);
	ad = min(ad, vec3(0.95));
	if (post > 0.5) {
		vec3 l = max(df_untonemap(ad, df_sky.w) - df_untonemap(vec3(0.0), df_sky.w), vec3(0.0));
		ALBEDO = df_out(v_c * vo + arc * am + l * 1.5);
	} else {
		ALBEDO = df_out(df_untonemap(min((vo > 0.0 ? bv_vue(v_c) * vo : ad) + (am > 0.0 ? bv_vue(arc) * am : vec3(0.0)), vec3(0.98)), df_sky.w));
	}
	ALPHA = 1.0 - (1.0 - a) * (1.0 - am);
}
