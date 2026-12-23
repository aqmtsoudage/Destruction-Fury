// Vitres des voitures en qualité xHigh, et dès Standard pour CarDamage.CLEAR : transparentes devant, teintées à 70 %
// derrière, plus opaques en incidence rasante et quand elles sont fissurées ou sales ; elles et leurs trous laissent voir
// l'habitacle modélisé (jeu web, GXQ). Voir car_glass.gdshaderinc.
shader_type spatial;
render_mode blend_premul_alpha, cull_back, depth_draw_always;

#define GLASS_XQ
#include "res://shaders/car_glass.gdshaderinc"
