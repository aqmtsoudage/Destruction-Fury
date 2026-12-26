// Cube des reflets « Simples » (bande précalculée de l'arène, Backdrop.arena_cube) : une boîte vue
// de l'intérieur par la sonde de reflets, loin sous l'arène (scripts/core/reflections.gd).
// Les faces tiennent la racine carrée de la lumière / 4 : on les décode, la sonde garde des valeurs linéaires.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform samplerCube env_cube : filter_linear;

varying vec3 dir;

void vertex() {
	dir = VERTEX;
}

void fragment() {
	vec3 c = texture(env_cube, normalize(dir)).rgb;
	ALBEDO = df_out(c * c * 4.0);
}
