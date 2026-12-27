// Décor de Pacific Fury, pièces à deux faces (toiles, oriflammes, oyats) : voir inc/cote_decor.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;
#define COTE_DS
#include "res://shaders/inc/cote_decor.gdshaderinc"
