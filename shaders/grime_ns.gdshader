// Béton « grime » à deux faces qui ne reçoit pas d'ombre (objets sans receiveShadow dans le
// jeu web : poteaux, poutres, dirigeable, Dôme…). Voir grime.gdshaderinc.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, shadows_disabled;

#include "res://shaders/grime.gdshaderinc"
