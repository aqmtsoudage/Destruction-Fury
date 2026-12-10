// Halo d'un projecteur du stade (glowM du jeu web) : panneau toujours face à la caméra (Sprite de
// three.js) de « size » mètres (13, 26 la nuit), dégradé radial du canvas 64 x 64 : blanc chaud
// au centre, (255, 210, 140, 0,6) au quart du rayon, transparent au bord. Additif, sans brouillard.
// Le jeu web le dessine avec tonemap puis l'ajoute à l'image affichée (sRGB) : on calcule cette
// couleur affichée, puis df_untonemap donne la lumière qui s'affiche pareil (exact sur un fond
// sombre). Sans cela, l'addition en linéaire éclaircit beaucoup le bord du halo, qui paraît plus grand.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://shaders/inc/untonemap.gdshaderinc"

uniform float size = 13.0;
global uniform vec4 df_sky;

// Tonemap ACES de Godot (tonemap_white 14,2611, voir untonemap.gdshaderinc) = celui du jeu web.
vec3 df_aces(vec3 c) {
	c = vec3(dot(vec3(0.59719, 0.35458, 0.04823), c), dot(vec3(0.07600, 0.90834, 0.01566), c),
			dot(vec3(0.02840, 0.13383, 0.83777), c)) * 1.8;
	vec3 t = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.432951) + 0.238081);
	return vec3(dot(vec3(1.60475, -0.53108, -0.07367), t), dot(vec3(-0.10208, 1.10813, -0.00605), t),
			dot(vec3(-0.00327, -0.07276, 1.07602), t));
}

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(MAIN_CAM_INV_VIEW_MATRIX[0], MAIN_CAM_INV_VIEW_MATRIX[1],
			MAIN_CAM_INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
	VERTEX.xy *= size;
}

void fragment() {
	// Dégradé du canvas (couleurs 0..1 lues telles quelles par three.js, sans conversion sRGB).
	float r = min(length(UV - 0.5) * 2.0, 1.0);
	vec4 g = r < 0.25
			? mix(vec4(1.0, 240.0 / 255.0, 200.0 / 255.0, 1.0), vec4(1.0, 210.0 / 255.0, 140.0 / 255.0, 0.6), r / 0.25)
			: mix(vec4(1.0, 210.0 / 255.0, 140.0 / 255.0, 0.6), vec4(1.0, 200.0 / 255.0, 120.0 / 255.0, 0.0), (r - 0.25) / 0.75);
	float e = df_sky.w;
	vec3 tm = clamp(df_aces(g.rgb * e), vec3(0.0), vec3(1.0));
	vec3 shown = (1.055 * pow(tm, vec3(1.0 / 2.4)) - 0.055) * g.a;
	ALBEDO = df_untonemap(shown, e);
}
