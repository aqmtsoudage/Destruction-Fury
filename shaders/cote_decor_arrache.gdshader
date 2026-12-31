// Décor de Pacific Fury, pièces que le tsunami arrache (une face) : voir inc/cote_decor.gdshaderinc.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;
#define COTE_ARRACHE
#include "res://shaders/inc/cote_decor.gdshaderinc"
