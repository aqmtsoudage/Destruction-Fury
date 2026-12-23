// Pièces d'une voiture réunies en un seul dessin (scripts/vehicle/car_lot.gd) : même rendu que car_part.gdshader,
// les réglages de chaque pièce viennent d'un tableau (voir car_part.gdshaderinc).
shader_type spatial;

#define LOT
#include "res://shaders/car_part.gdshaderinc"
