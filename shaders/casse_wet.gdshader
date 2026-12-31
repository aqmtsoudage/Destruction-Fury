shader_type spatial;
render_mode diffuse_lambert, cull_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/casse_wet.gdshaderinc"
// Épaves de la Casse auto (piles de la piste ; en Low aussi le rempart) : rouille mate, peinture passée d'après la
// couleur de l'instance. Matières : shaders/inc/casse_wet.gdshaderinc.

uniform float var_amt = 0.45;         // variation de teinte d'un endroit à l'autre
uniform float floor_y = 1.4;          // hauteur du sol local (début des éclaboussures)

varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
}

void fragment() {
	vec3 an = abs(normalize(wn));
	bool side = an.y <= 0.6;
	// Plan de la face : dessus (xz), est-ouest (zy) ou nord-sud (xy).
	vec2 uv = side ? (an.x > an.z ? wp.zy : wp.xy) : wp.xz;
	vec3 c = COLOR.rgb;
	float r = 0.93, m = 0.0;
	vec2 b = matiere(1, uv, side, wp.y - floor_y, var_amt, c, r, m);
	ALBEDO = df_out(clamp(c, 0.0, 1.0));
	ROUGHNESS = r;
	METALLIC = 0.0;
	NORMAL = normalize(NORMAL + vec3(b * 0.5, 0.0));
}
