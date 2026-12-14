// Carrosserie sans « instance uniform » (Mac Intel, rendu Compatibilité : 64 maillages au plus
// avec des valeurs par instance sur l'Iris 540). Voir car_paint.gdshaderinc et CarDamage.no_inst.
shader_type spatial;
render_mode cull_disabled;

#define DF_NO_INST
#include "res://shaders/car_paint.gdshaderinc"
