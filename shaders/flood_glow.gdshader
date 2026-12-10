// Halo d'un projecteur du stade (glowM du jeu web) : panneau toujours face à la caméra (Sprite de
// three.js) de « size » mètres (13, 26 la nuit), dégradé radial du canvas 64 x 64 : blanc chaud
// au centre, (255, 210, 140, 0,6) au quart du rayon, transparent au bord. Additif, sans brouillard.
// Le jeu web le dessine avec tonemap puis l'ajoute à l'image affichée (sRGB, plafonnée à 1).
// Godot additionne avant le tonemap : en ajoutant simplement la couleur, le bord du halo
// s'éclaircissait la nuit (halo trop grand) et le halo disparaissait sur le ciel clair du jour.
// On refait donc l'addition du web sur la couleur affichée du fond B : le ciel, recalculé comme
// sky.gdshader (photo, horizon, nuages, éclair) ; le halo est presque toujours vu sur le ciel
// (le toit, devant, le cache ailleurs). Au Dôme (sky = 0), le fond est le plafond sombre : B = 0.
// Au Dôme, le jeu web rend le plafond transparent (toit qui s'efface) : trié avec les sprites du
// plus loin au plus proche, il est dessiné après tout halo plus éloigné que son centre et l'efface
// partout où il est derrière (le sprite n'écrit pas la profondeur). On reproduit ce résultat :
// dome_ceil = (demi-largeur, hauteur, demi-profondeur) du plafond, (0, 0, 0) hors du Dôme.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://shaders/inc/untonemap.gdshaderinc"

uniform float size = 13.0;
uniform float sky = 1.0;
uniform float night = 0.0;
uniform sampler2D tex_day : filter_linear, repeat_disable;
uniform sampler2D tex_night : filter_linear, repeat_disable;
uniform vec3 dome_ceil = vec3(0.0);
// x : nuages · z : éclair · w : exposition
global uniform vec4 df_sky;

// 1 si le halo est dessiné avant le plafond dans le jeu web (plus loin que son centre).
varying float v_under;

// Tonemap ACES de Godot (tonemap_white 14,2611, voir untonemap.gdshaderinc) = celui du jeu web.
vec3 df_aces(vec3 c) {
	c = vec3(dot(vec3(0.59719, 0.35458, 0.04823), c), dot(vec3(0.07600, 0.90834, 0.01566), c),
			dot(vec3(0.02840, 0.13383, 0.83777), c)) * 1.8;
	vec3 t = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.432951) + 0.238081);
	return vec3(dot(vec3(1.60475, -0.53108, -0.07367), t), dot(vec3(-0.10208, 1.10813, -0.00605), t),
			dot(vec3(-0.00327, -0.07276, 1.07602), t));
}

float hs(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Couleur affichée du ciel dans la direction d (même calcul que sky.gdshader, sans les étoiles).
vec3 sky_color(vec3 d) {
	float uC = df_sky.x;
	float h = d.y;
	vec2 uv = vec2(0.5 + atan(d.x, -d.z) * 0.159155, 0.5 - asin(clamp(max(h, 0.012), -1.0, 1.0)) * 0.31831);
	vec3 c = mix(textureLod(tex_day, uv, 0.0).rgb, textureLod(tex_night, uv, 0.0).rgb, night);
	c *= mix(1.0, 0.72, smoothstep(0.0, -0.35, h));
	if (uC > 0.01 && h > 0.0) {
		vec2 q = d.xz / (h + 0.12) * 1.6 + vec2(df_sky.y * 0.012, df_sky.y * 0.004);
		float n = vn(q) * 0.5 + vn(q * 2.3) * 0.3 + vn(q * 5.1) * 0.2;
		float cl = smoothstep(1.02 - uC * 0.75, 1.22 - uC * 0.75, n + uC * 0.35) * smoothstep(0.0, 0.1, h);
		c = mix(c, mix(vec3(0.5, 0.52, 0.56), vec3(0.03, 0.035, 0.05), night), uC * 0.78);
		vec3 cc = mix(mix(vec3(0.8, 0.8, 0.82), vec3(0.34, 0.35, 0.38), uC), vec3(0.06, 0.065, 0.08), night);
		c = mix(c, cc, cl * 0.7);
	}
	return c + df_sky.z * vec3(0.75, 0.8, 1.0);
}

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(MAIN_CAM_INV_VIEW_MATRIX[0], MAIN_CAM_INV_VIEW_MATRIX[1],
			MAIN_CAM_INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
	VERTEX.xy *= size;
	v_under = 0.0;
	if (dome_ceil.x > 0.0) {
		v_under = step((VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).z, (VIEW_MATRIX * vec4(0.0, dome_ceil.y, 0.0, 1.0)).z);
	}
}

void fragment() {
	// Dégradé du canvas (couleurs 0..1 lues telles quelles par three.js, sans conversion sRGB).
	float r = min(length(UV - 0.5) * 2.0, 1.0);
	vec4 g = r < 0.25
			? mix(vec4(1.0, 240.0 / 255.0, 200.0 / 255.0, 1.0), vec4(1.0, 210.0 / 255.0, 140.0 / 255.0, 0.6), r / 0.25)
			: mix(vec4(1.0, 210.0 / 255.0, 140.0 / 255.0, 0.6), vec4(1.0, 200.0 / 255.0, 120.0 / 255.0, 0.0), (r - 0.25) / 0.75);
	if (g.a < 0.002) {
		discard;
	}
	if (v_under > 0.5) {
		// Le rayon de la caméra passe par ce point du halo puis touche-t-il le plafond ?
		vec3 p = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
		vec3 d = p - CAMERA_POSITION_WORLD;
		if (d.y > 0.0) {
			vec3 h = p + d * max(dome_ceil.y - p.y, 0.0) / d.y;
			if (abs(h.x) < dome_ceil.x && abs(h.z) < dome_ceil.z) {
				discard;
			}
		}
	}
	float e = df_sky.w;
	// Couleur que le sprite ajoute à l'image affichée dans le jeu web.
	vec3 tm = clamp(df_aces(g.rgb * e), vec3(0.0), vec3(1.0));
	vec3 add = (1.055 * pow(tm, vec3(1.0 / 2.4)) - 0.055) * g.a;
	vec3 b = vec3(0.0);
	if (sky > 0.5) {
		b = clamp(sky_color(normalize(mat3(INV_VIEW_MATRIX) * VERTEX)), vec3(0.0), vec3(1.0));
	}
	// Le tampon couleur du rendu Mobile plafonne à 2,0 (RGB10A2, multiplicateur 2) : le blanc le
	// plus fort qu'il puisse afficher est aces(2·e). Une cible plus claire saturait le vert et le
	// bleu avant le rouge, d'où un anneau cyan autour du cœur du halo sur le ciel clair.
	float tmx = df_aces(vec3(2.0 * e)).x;
	tmx = 1.055 * pow(clamp(tmx, 0.0, 1.0), 1.0 / 2.4) - 0.055;
	ALBEDO = max(df_untonemap(min(b + add, vec3(tmx)), e) - df_untonemap(b, e), vec3(0.0));
}
