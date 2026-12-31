// Maïs du Champ de maïs (scripts/arena/corn.gd) sans image : plant proche des petits réglages, plant proche plein au-delà
// du rayon de la découpe, contour lointain et roseaux. Corps commun dans inc/mais.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords;
#include "res://shaders/inc/mais.gdshaderinc"
