shader_type spatial;
render_mode cull_back;

// Silhouettes hautes de la Casse auto : treillis découpés.
#define LOIN
#define DECOUPE
#include "res://shaders/inc/zone_indus.gdshaderinc"
