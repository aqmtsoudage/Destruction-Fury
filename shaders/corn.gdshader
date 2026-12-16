// Plants de maïs de l'arène Champ de maïs (scripts/arena/corn.gd) : couleur par sommet,
// feuilles à deux faces, balancement au vent qui croît avec la hauteur du plant.
// Un plant couché par une voiture (INSTANCE_CUSTOM.r = 1) ne se balance plus.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert;

uniform float wind = 0.35;

void vertex() {
	float lay = INSTANCE_CUSTOM.r;
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float k = VERTEX.y * VERTEX.y * 0.045 * (1.0 - lay);
	float ph = TIME * 1.7 + o.x * 0.35 + o.z * 0.21;
	VERTEX.x += sin(ph) * k * wind;
	VERTEX.z += cos(ph * 0.83) * k * wind * 0.6;
	COLOR.rgb *= mix(1.0, 0.72, lay);
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.8;
	// Les deux faces d'une feuille reçoivent la lumière du côté éclairé.
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
