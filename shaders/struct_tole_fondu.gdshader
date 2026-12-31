// Tôle salie transparente : toit pendant son fondu en vue aérienne.
shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_never, diffuse_lambert;
#define ST_FONDU
#include "res://shaders/inc/struct_tole.gdshaderinc"
