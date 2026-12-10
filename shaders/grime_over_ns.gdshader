// Comme grime_over.gdshader, sans ombres reçues (poutres du toit du Skatepark).
shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_always, depth_prepass_alpha, diffuse_lambert, shadows_disabled;

#define GRIME_FADE
#include "res://shaders/grime.gdshaderinc"
