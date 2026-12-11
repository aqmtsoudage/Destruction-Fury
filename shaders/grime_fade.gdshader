// Béton « grime » transparent : pièces du toit pendant leur fondu en vue aérienne. Voir grime.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_never, diffuse_lambert;

#define GRIME_FADE
#include "res://shaders/grime.gdshaderinc"
