// Caisse de TNT du mode Nawak (texture « tnt » du jeu web, 128 x 128) : bois, quatre lattes,
// cadre sombre, bandeau rouge et « TNT » crème. Clignote en rouge (flash, par caisse).
// UV de 0 à 1 sur chaque face, haut de la face à v = 0.
shader_type spatial;
render_mode cull_back;
#include "res://shaders/inc/rendu.gdshaderinc"

instance uniform float flash = 0.0;

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a, ba = b - a;
	return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

// Lettres en traits épais (Anton gras, 44 px centré en 64, 66) : distance au trait.
float letters(vec2 p) {
	float y0 = 50.0, y1 = 82.0;
	float d = 1e3;
	// T, N, T
	for (int i = 0; i < 2; i++) {
		float x = i == 0 ? 43.0 : 85.0;
		d = min(d, seg(p, vec2(x - 8.5, y0 + 3.0), vec2(x + 8.5, y0 + 3.0)));
		d = min(d, seg(p, vec2(x, y0 + 3.0), vec2(x, y1 - 1.0)));
	}
	d = min(d, seg(p, vec2(57.0, y0 + 1.0), vec2(57.0, y1 - 1.0)));
	d = min(d, seg(p, vec2(71.0, y0 + 1.0), vec2(71.0, y1 - 1.0)));
	d = min(d, seg(p, vec2(57.0, y0 + 1.0), vec2(71.0, y1 - 1.0)));
	return d - 3.4;
}

vec3 lin(vec3 c) {
	return pow(c, vec3(2.2));
}

void fragment() {
	vec2 p = UV * 128.0;
	vec3 col = vec3(0.710, 0.396, 0.114);                       // #b5651d
	for (int i = 0; i < 4; i++) {
		float y = float(i) * 32.0 + 29.0;
		if (p.y >= y && p.y < y + 4.0) col = vec3(0.541, 0.271, 0.075);   // #8a4513
	}
	if (min(min(p.x, 128.0 - p.x), min(p.y, 128.0 - p.y)) < 8.0) col = vec3(0.353, 0.176, 0.047);   // #5a2d0c
	if (p.x > 14.0 && p.x < 114.0 && p.y > 40.0 && p.y < 88.0) {
		col = vec3(0.816, 0.110, 0.110);                         // #d01c1c
		float l = letters(p);
		col = mix(col, vec3(1.0, 0.953, 0.816), 1.0 - smoothstep(-0.6, 0.6, l));   // #fff3d0
	}
	ALBEDO = df_out(lin(col));
	ROUGHNESS = 0.8;
	EMISSION = df_out(vec3(1.0, 0.0232, 0.0) * flash);                  // émissif #ff2a00
}
