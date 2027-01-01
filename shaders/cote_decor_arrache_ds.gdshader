// Décor de Pacific Fury, pièces que le tsunami arrache (deux faces) : voir inc/cote_decor.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;
#define COTE_ARRACHE
#define COTE_DS
#include "res://shaders/inc/cote_decor.gdshaderinc"
