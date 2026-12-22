// Cube de reflets peint à la main du jeu web (envMap ENV, reflets « Simples ») : une boîte vue
// de l'intérieur par la sonde de reflets, loin sous l'arène (scripts/core/reflections.gd).
// Les faces du cube sont en sRGB : on les décode, la sonde garde des valeurs linéaires.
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
	ALBEDO = df_out(mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)));
}
