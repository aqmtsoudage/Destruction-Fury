// Une promenade dans les bois : cervidés (pattes : alpha 50 et 200 ensemble, puis 100 et 150 ; tête et cou : 250) et oiseaux
// (ailes : alpha 128 et 255). Une instance par bête ; INSTANCE_CUSTOM.x - 1 : sa phase. Voir boDur (k = 2) dans docs/index.html.
shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/inc/bois.gdshaderinc"

uniform float aile = 0.0;              // 0 : cervidé ; sinon ampleur du battement d'ailes
uniform float marche = 1.0;            // cervidé : 1 au pas, 0 à l'arrêt, tête levée puis baissée

varying vec3 v_c;
varying vec3 v_w;
varying float v_s;

void vertex() {
	float a = COLOR.a * 255.0, h = INSTANCE_CUSTOM.x - 1.0, w = b_t * 7.0 + h * 40.0;
	if (aile > 0.0) {
		float f = sin(b_t * (9.0 + h * 4.0) + h * 50.0) * (0.75 + 0.25 * sin(b_t * 0.9 + h * 9.0));
		VERTEX.y += (a > 100.0 ? (a > 200.0 ? 0.62 : 0.24) : 0.0) * f * aile;
		VERTEX.x *= 1.0 - 0.12 * abs(f) * step(200.0, a);
	} else {
		float p = w + (a < 75.0 || a > 175.0 ? 0.0 : 3.14), g = a < 25.0 || a > 225.0 ? 0.0 : sin(p) * max(0.0, 1.0 - VERTEX.y / 1.05);
		VERTEX.z += g * 0.34 * marche;
		VERTEX.y += max(0.0, -cos(p)) * 0.16 * marche * step(0.01, abs(g)) * max(0.0, 1.0 - VERTEX.y);
		if (a > 225.0) {
			VERTEX.y -= (1.0 - marche) * 0.42 * max(0.0, VERTEX.z - 0.55) * (1.0 + 0.3 * sin(b_t * 0.7 + h * 20.0));
		}
		VERTEX.y += abs(sin(w)) * 0.05 * marche;
	}
	v_c = pow(COLOR.rgb, vec3(2.2)) * mix(vec3(0.84, 0.86, 0.9), vec3(1.16, 1.1, 1.02), h);
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	v_s = 1.0 - bo_ombre(v_w);
	ALBEDO = df_out(v_c);
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
}

void light() {
	float k = max(dot(NORMAL, LIGHT), 0.0);
	if (LIGHT_IS_DIRECTIONAL && dot(LIGHT, normalize((VIEW_MATRIX * vec4(b_sd, 0.0)).xyz)) > 0.999) {
		k *= v_s;
	}
	DIFFUSE_LIGHT += k * ATTENUATION * LIGHT_COLOR / PI;
}
