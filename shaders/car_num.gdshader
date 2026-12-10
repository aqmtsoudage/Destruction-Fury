// Numéro de course sur le toit (numTex du jeu web) : rond crème, chiffres noirs lus dans
// l'image des chiffres de livery_art.gd (10 cases côte à côte).
shader_type spatial;
render_mode cull_back;

uniform sampler2D digits : source_color, filter_linear;
uniform int num = 1;

float digit(int d, vec2 q) {
	if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) {
		return 0.0;
	}
	return texture(digits, vec2((float(d) + q.x) / 10.0, 1.0 - q.y)).a;
}

void fragment() {
	// Rond de rayon 60/64 de la demi-largeur ; p de -1 à 1 sur le rond, y vers le haut du numéro.
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0) / 0.9375;
	float r = length(p);
	float g;
	if (num < 10) {
		g = digit(num, (p - vec2(-0.435, -0.65)) / vec2(0.87, 1.3));
	} else {
		g = digit(num / 10, (p - vec2(-0.7, -0.525)) / vec2(0.7, 1.05)) + digit(num % 10, (p - vec2(0.0, -0.525)) / vec2(0.7, 1.05));
	}
	ALBEDO = mix(vec3(0.896, 0.823, 0.686), vec3(0.007, 0.006, 0.005), clamp(g, 0.0, 1.0));
	ROUGHNESS = 0.6;
	ALPHA = 1.0 - smoothstep(0.96, 1.0, r);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
