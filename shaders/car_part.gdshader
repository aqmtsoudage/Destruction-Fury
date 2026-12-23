// Garnitures, chromes et pièces fixes de la caisse (groupes static et btrim des modèles), avec les
// mêmes déformations que la carrosserie (car_dent.gdshaderinc) : poignées, enjoliveurs, entourages
// de phares et calandres suivent les bosses et la zone de déformation au lieu de rester en l'air.
// Équivaut aux matériaux StandardMaterial3D de CarMats (couleur sRGB, métal, rugosité,
// couleur des sommets = occlusion si occ, émission). Un exemplaire par voiture et par matériau.
// La pièce s'éraille là où la tôle est abîmée (plus mate et plus sombre).
shader_type spatial;

#include "res://shaders/car_part.gdshaderinc"
