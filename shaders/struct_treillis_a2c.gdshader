// Mât en treillis, découpe lissée par le MSAA.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, alpha_to_coverage;
#define ST_A2C
#include "res://shaders/inc/struct_treillis.gdshaderinc"
