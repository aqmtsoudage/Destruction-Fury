class_name ArenaData
extends Resource
## Terrain précalculé d'une arène (généré par tools/gen_arenas.py, ne pas modifier à la main).
## Grilles rangées ligne par ligne, de -origin_z à +origin_z, chaque ligne de -origin_x à +origin_x.

@export var kind := 0             ## 0 Stade, 1 Clairière, 2 Skatepark, 3 Dôme, 4 Stade XL, 5 Casse auto, 6 Parking, 7 City, 8 Champ de maïs, 9 Alaska, 10 Pacific Fury, 11 Une promenade dans les bois (4 : ancien Stade XL, supprimé)
@export var title := "Stade"
@export var max_cars := 12
@export var half_x := 75.0          ## demi-longueur de l'arène (m)
@export var half_z := 50.0          ## demi-largeur (m)
@export var corner_r := 21.0        ## rayon des coins (m)
@export var bank := 2.6             ## hauteur du virage relevé au bord (m)
@export var origin_x := 77.0        ## le terrain va de -origin_x à +origin_x
@export var origin_z := 52.0
@export var cells_x := 154          ## grilles boue / goudron : 1 case par mètre
@export var cells_z := 104
@export var height_res := 2         ## points de hauteur par mètre
@export var height_x := 309
@export var height_z := 209
@export var height := PackedFloat32Array()
@export var mud := PackedFloat32Array()
@export var tar := PackedFloat32Array()
@export var ice := PackedFloat32Array()        ## glace, 0 à 1, même grille que mud ; vide hors de l'Alaska
@export var edge := PackedFloat32Array()       ## distance signée au bord (m, négative dans l'aire) aux nœuds des cases, (cells_x + 1) par ligne ; vide quand le bord est le rectangle aux coins ronds
