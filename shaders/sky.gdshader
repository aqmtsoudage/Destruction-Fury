// Ciel du jeu : photos de ciels réels étalonnées par tools/gen_sky.py, fondues selon la météo
// (voir shaders/inc/sky_pano.gdshaderinc), sans tonemap ni brouillard : df_untonemap les
// réaffiche à l'identique. Sous l'horizon, le ciel prend la couleur du brouillard.
// Le temps, la météo et les éclairs sont dans les variables globales df_sky et df_sky2 : les
// changer ne relance pas le calcul des reflets du ciel (inutiles : les reflets viennent de
// Reflections).
shader_type sky;

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"

void sky() {
	COLOR = df_sky_linear(normalize(EYEDIR), df_sky.w);
}
