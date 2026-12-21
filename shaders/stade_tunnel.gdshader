// Stade (StadeDecor) : murs, plafond et occupants du tunnel des stands. Couleur par sommet, éclairés en plus par les
// réglettes ambrées et le fond lumineux du tunnel (émission proportionnelle à la couleur, plus forte vers le fond) :
// le tunnel reste chaud et lisible en Low, où il n'y a pas de vraie lumière.
shader_type spatial;
render_mode diffuse_lambert, cull_disabled;

uniform vec3 glow : source_color = vec3(1.0, 0.62, 0.3);
uniform float k = 2.0;
uniform float z0 = 58.0;
uniform float z1 = 76.0;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.85;
	EMISSION = COLOR.rgb * glow * k * (0.45 + 0.55 * smoothstep(z0, z1, wp.z));
}
