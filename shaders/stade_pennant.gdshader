// Stade (StadeDecor) : fanions des guirlandes sur les rambardes. Chaque triangle pivote autour de sa cordelette
// (axe x local) à son propre rythme : fréquence et phase tirées de sa position (hasard fixe). Couleur par instance.
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, shadows_disabled;

uniform float t = 0.0;

float hs(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void vertex() {
	vec2 w = MODEL_MATRIX[3].xz;
	float h = hs(w), h2 = hs(w + 7.1);
	float a = 0.22 * sin(t * (1.6 + 2.2 * h) + h2 * 6.283) + 0.1 * sin(t * (3.7 + 2.0 * h2) + h * 6.283);
	float y = VERTEX.y, z = VERTEX.z;
	VERTEX.y = y * cos(a) - z * sin(a);
	VERTEX.z = y * sin(a) + z * cos(a);
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.9;
}
