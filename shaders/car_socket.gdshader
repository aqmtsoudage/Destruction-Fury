// Logement vide d'un phare ou d'un feu arraché (car_damage.gd), dessiné sur la boîte du bloc
// optique d'origine : la face avant montre une cavité (rendu « intérieur » : le rayon de vue est
// suivi dans la boîte jusqu'au fond ou aux parois), avec le réflecteur cabossé au fond, la douille
// de l'ampoule, des parois sombres qui s'assombrissent avec la profondeur, et des éclats de verre
// restés sur le bord. Les autres faces sont le boîtier, en plastique noir.
// hs = demi-dimensions du bloc (repère du bloc), fz = +1 si la face avant regarde vers +z,
// -1 vers -z ; rnd = bloc rond (cylindre d'axe z).
shader_type spatial;
render_mode cull_back;

#include "res://shaders/car_socket.gdshaderinc"
