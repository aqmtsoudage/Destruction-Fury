// Gyrophare des voitures de police (arène City) : les deux moitiés de la rampe clignotent
// en bleu, en alternance ; chaque voiture a son propre décalage.
shader_type spatial;
render_mode unshaded;

varying float ph;

void vertex() {
	ph = float(INSTANCE_ID) * 0.37 + step(0.0, VERTEX.x) * 0.5;
}

void fragment() {
	float on = step(0.5, fract(TIME * 2.2 + ph));
	ALBEDO = mix(vec3(0.02, 0.05, 0.22), vec3(0.25, 0.55, 1.0) * 5.0, on);
}
