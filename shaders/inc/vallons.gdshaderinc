// Paysage d'été au loin (tools/gen_vallons.py ; bloc PAY de docs/index.html) : lumière, brume de vallée et fondu dans le
// ciel. Les couleurs sont calculées comme à l'écran (sRGB), puis rendues à l'identique par df_untonemap.
// Réglés par Vallons.light (weather.gd) ; les photos du ciel par Weather._bind_sky.

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"

uniform float v_night = 0.0;
uniform float v_mist = 0.0;        // pluie et brouillard : le lointain disparaît dans le ciel
uniform float v_val = 0.46;        // brume de vallée
uniform vec3 v_sun = vec3(0.0, 1.0, 0.0);

float vl_brume(float h, vec3 p) {
	return h + (1.0 - h) * v_val * (1.0 - smoothstep(4.0, 38.0, p.y)) * smoothstep(180.0, 250.0, length(p.xz));
}

vec3 vl_lumiere(vec3 n, float k) {
	return mix(vec3(1.12, 0.92, 0.66), vec3(0.17, 0.22, 0.35), v_night) * k * (1.0 - 0.7 * df_sky.x)
			+ mix(vec3(0.52, 0.6, 0.74), vec3(0.065, 0.08, 0.13), v_night) * (0.72 + 0.28 * n.y) * (1.0 + 0.1 * df_sky.x);
}

// Couleur du ciel dans la direction v (au ras de l'horizon au plus bas) : le lointain s'y fond sans ligne.
vec3 vl_lointain(vec3 v) {
	vec3 d = normalize(v);
	d.y = max(d.y, 0.012);
	return df_sky_display(normalize(d)) * (1.0 - 0.5 * smoothstep(0.82, 1.0, df_sky.x)) * vec3(0.9, 0.95, 1.03);
}

vec3 vl_voile(vec3 c, vec3 ciel, float h) {
	return mix(c, ciel, h + (1.0 - h) * v_mist);
}
