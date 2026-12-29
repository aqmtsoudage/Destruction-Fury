shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"
// Parking : panache de la cheminée (plan fixe tourné vers le parking) et filets de fumée au-dessus des épaves brûlées
// (plans tournés vers la caméra, carte = vrai) ; City : cheminées (CityDecor). Le bruit monte, la colonne s'élargit et
// dérive avec la hauteur. Mêmes formules que FUMEE dans docs/index.html.

uniform float t = 0.0;
uniform float k = 0.42;                           // dérive au vent, en demi-largeurs du plan à son sommet
uniform float a = 0.5;                            // opacité
uniform vec3 teinte = vec3(0.55, 0.56, 0.6);      // couleur linéaire (ParkingZone.set_night)
uniform bool carte = false;
uniform vec2 taille = vec2(1.0);                  // largeur et hauteur du plan (m), pour le plan tourné vers la caméra

varying vec2 v_u;

float f_h(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float f_n(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(f_h(i), f_h(i + vec2(1.0, 0.0)), f.x), mix(f_h(i + vec2(0.0, 1.0)), f_h(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	v_u = vec2(UV.x, 1.0 - UV.y);      // v = 0 au pied du plan
	if (carte) {
		vec3 o = MODEL_MATRIX[3].xyz;
		vec2 d = normalize(CAMERA_POSITION_WORLD.xz - o.xz);
		VERTEX = o + vec3(d.y, 0.0, -d.x) * ((UV.x - 0.5) * taille.x) + vec3(0.0, v_u.y * taille.y, 0.0);
	}
}

void fragment() {
	float y = v_u.y, x = (v_u.x - 0.5) * 2.0;
	float n = f_n(vec2(x * 2.2 - t * 0.12, y * 3.2 - t * 0.5)) * 0.6 + f_n(vec2(x * 5.0 + 3.0, y * 7.5 - t * 1.05)) * 0.4;
	float w = mix(0.07, 0.5, pow(max(y, 0.0), 0.8)), s = 1.0 - abs(x - y * y * k + (n - 0.5) * 0.55 * y) / w;
	float al = clamp(s * 1.4, 0.0, 1.0) * smoothstep(0.0, 0.05, y) * (1.0 - smoothstep(0.5, 1.0, y)) * (0.3 + 0.7 * n) * a;
	if (al < 0.004) {
		discard;
	}
	ALBEDO = df_out(teinte * (0.72 + 0.4 * n));
	ALPHA = al;
}
