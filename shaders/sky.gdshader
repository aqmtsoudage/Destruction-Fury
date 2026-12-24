// Ciel du jeu : photos de ciels réels étalonnées par tools/gen_sky.py, fondues selon la météo
// (voir shaders/inc/sky_pano.gdshaderinc), sans tonemap ni brouillard : df_untonemap les
// réaffiche à l'identique. Sous l'horizon, le ciel prend la couleur du brouillard.
// Le temps, la météo et les éclairs sont dans les variables globales df_sky et df_sky2 : les
// changer ne relance pas le calcul des reflets du ciel (inutiles : les reflets viennent de
// Reflections).
shader_type sky;

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/aurora.gdshaderinc"

// Alaska : force de l'aurore (0 dans les autres arènes : rien n'est calculé).
uniform float aurora_k = 0.0;

void sky() {
	if (aurora_k > 0.0) {
		vec3 d = normalize(EYEDIR);
		COLOR = df_untonemap(min(df_sky_display(d) + ak_aurora(d, df_sky.y) * aurora_k, vec3(0.95)), df_sky.w);
	} else {
		COLOR = df_sky_linear(normalize(EYEDIR), df_sky.w);
	}
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// En Compatibility (export Web), le fond reconvertit la sortie du ciel de sRGB en linéaire
	// avant le tonemap (mesuré : 0,5 donne l'affichage de 0,214) : on l'encode d'abord en sRGB.
	if (!AT_CUBEMAP_PASS) {
		COLOR = max(1.055 * pow(COLOR, vec3(1.0 / 2.4)) - 0.055, vec3(0.0));
	}
#endif
}
