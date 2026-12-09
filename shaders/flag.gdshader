// Drapeaux au bord du toit (MultiMesh) : ondulent au vent, couleur par instance.
shader_type spatial;
render_mode cull_disabled;

uniform float wind = 0.3;

void vertex() {
	float ph = MODEL_MATRIX[3].x * 0.7 + MODEL_MATRIX[3].z * 0.3;
	VERTEX.z += sin(VERTEX.x * 3.5 - TIME * (5.0 + wind * 6.0) + ph) * 0.16 * VERTEX.x * (0.5 + wind);
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.8;
}
