// Vitres des voitures en qualité xHigh, et dès Standard pour CarDamage.CLEAR : transparentes, plus opaques en incidence rasante et
// quand elles sont fissurées ou sales ; les trous laissent voir l'habitacle (jeu web, XQ).
// Voir car_glass.gdshaderinc.
shader_type spatial;
render_mode blend_mix, cull_back, depth_draw_always;

#define GLASS_XQ
#include "res://shaders/car_glass.gdshaderinc"
