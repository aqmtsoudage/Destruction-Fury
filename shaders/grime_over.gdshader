// Béton « grime » dessiné après la verrière translucide du Skatepark (poutres, cadre du toit) :
// passe transparente opaque (ALPHA = 1), profondeur écrite, ombres portées grâce au pré-passage.
// Voir ArenaDecor._over_sheet et grime.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_always, depth_prepass_alpha, diffuse_lambert;

#define GRIME_FADE
#include "res://shaders/grime.gdshaderinc"
