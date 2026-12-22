// Caisse bonus du mode Nawak : dégradé arc-en-ciel, bord blanc et gros « ? » blanc cerné de noir.
// BoxMesh range ses 6 faces dans une grille 3 x 2 de la texture : on retrouve les UV de chaque face.
shader_type spatial;
render_mode cull_back;
#include "res://shaders/inc/rendu.gdshaderinc"

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a, ba = b - a;
	return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

// Distance au point d'interrogation (uv de 0 à 1, haut de la face à v = 0).
float qmark(vec2 p) {
	vec2 c = vec2(0.5, 0.36);
	vec2 d = p - c;
	float ang = atan(d.y, d.x);
	// Arc du haut : de la gauche, par le haut, jusqu'en bas à droite.
	float arc = (ang < 1.2 && ang > -3.14) || ang > 2.9 ? abs(length(d) - 0.17) : 1.0;
	float stem = seg(p, vec2(0.56, 0.5), vec2(0.5, 0.58));
	float stem2 = seg(p, vec2(0.5, 0.58), vec2(0.5, 0.66));
	float dot_ = length(p - vec2(0.5, 0.8)) - 0.025;
	return min(min(arc, min(stem, stem2)) - 0.055, dot_ - 0.03);
}

void fragment() {
	vec2 uv = fract(UV * vec2(3.0, 2.0));
	float g = (uv.x + uv.y) * 0.5;
	vec3 c1 = vec3(1.0, 0.18, 0.66), c2 = vec3(1.0, 0.88, 0.1), c3 = vec3(0.22, 0.9, 0.1), c4 = vec3(0.0, 0.78, 1.0), c5 = vec3(0.65, 0.3, 1.0);
	vec3 col = g < 0.25 ? mix(c1, c2, g * 4.0) : g < 0.5 ? mix(c2, c3, g * 4.0 - 1.0) : g < 0.75 ? mix(c3, c4, g * 4.0 - 2.0) : mix(c4, c5, g * 4.0 - 3.0);
	float border = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
	if (border < 0.06) col = vec3(1.0);
	float q = qmark(uv);
	if (q < 0.035) col = vec3(0.05);
	if (q < 0.0) col = vec3(1.0);
	ALBEDO = df_out(col * col);
	EMISSION = df_out(col * col * 0.45);
	ROUGHNESS = 0.3;
}
