// Agrandit une image précalculée du sol (couleur, relief) pour la peinture deux fois plus fine
// du réglage xHigh : filtre bicubique Catmull-Rom (16 lectures), qui garde les bords nets
// (lignes blanches, texte, limites de la boue) sans les escaliers du filtre bilinéaire.
shader_type texture_blit;
render_mode blend_mix;

uniform sampler2D source_texture0 : hint_blit_source0;

void blit() {
	ivec2 sz = textureSize(source_texture0, 0);
	vec2 pos = UV * vec2(sz) - 0.5;
	vec2 ip = floor(pos);
	vec2 f = pos - ip;
	vec2 f2 = f * f;
	vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f));
	vec2 w1 = 1.0 + f2 * (-2.5 + 1.5 * f);
	vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f));
	vec2 w3 = f2 * (-0.5 + 0.5 * f);
	float wx[4] = float[4](w0.x, w1.x, w2.x, w3.x);
	float wy[4] = float[4](w0.y, w1.y, w2.y, w3.y);
	ivec2 base = ivec2(ip) - 1;
	ivec2 hi = sz - 1;
	vec4 c = vec4(0.0);
	for (int j = 0; j < 4; j++) {
		vec4 row = vec4(0.0);
		for (int i = 0; i < 4; i++) {
			row += wx[i] * texelFetch(source_texture0, clamp(base + ivec2(i, j), ivec2(0), hi), 0);
		}
		c += wy[j] * row;
	}
	COLOR0 = clamp(c, 0.0, 1.0) * MODULATE;
}
