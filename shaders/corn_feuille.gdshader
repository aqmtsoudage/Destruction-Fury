// Maïs du Champ de maïs (scripts/arena/corn.gd), plant proche en image (tools/gen_mais_feuille.py) : contour des feuilles,
// nervures, bords secs, trous et déchirures, épi et panicule. Corps commun dans inc/mais.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords, alpha_to_coverage;
#define FEUILLE
#include "res://shaders/inc/mais.gdshaderinc"
