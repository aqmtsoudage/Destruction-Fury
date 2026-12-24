// Décor de Pacific Fury, pièces à une face (relief, roche, constructions) : voir inc/cote_decor.gdshaderinc.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx, world_vertex_coords;
#include "res://shaders/inc/cote_decor.gdshaderinc"
