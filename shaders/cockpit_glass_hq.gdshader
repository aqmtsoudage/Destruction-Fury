// Vitres vues de l'intérieur (vue cockpit), High et xHigh : gouttes de pluie qui réfractent.
// Voir cockpit_glass.gdshaderinc.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

#define GLASS_HQ
#include "res://shaders/cockpit_glass.gdshaderinc"
