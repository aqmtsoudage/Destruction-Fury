// Sol de l'arène : mélange terre et goudron selon la couleur rouge des sommets
// (0 = terre, 1 = goudron). La texture est un atlas de 4 cases :
// herbe (haut gauche), goudron (haut droite), terre (bas gauche), sable (bas droite).
shader_type spatial;

uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_enable;
uniform float tile_size = 6.0; // une répétition de texture tous les 6 m

vec3 sample_cell(vec2 uv, vec2 cell) {
	vec2 t = uv / tile_size;
	// Les dérivées viennent des coordonnées non repliées : pas de couture entre les cases.
	vec2 dx = dFdx(t) * 0.5;
	vec2 dy = dFdy(t) * 0.5;
	vec2 p = fract(t) * 0.48 + 0.01 + cell;
	return textureGrad(atlas, p, dx, dy).rgb;
}

void fragment() {
	vec3 dirt = sample_cell(UV, vec2(0.0, 0.5));
	vec3 tar = sample_cell(UV, vec2(0.5, 0.0));
	ALBEDO = mix(dirt, tar, clamp(COLOR.r, 0.0, 1.0));
	ROUGHNESS = mix(0.95, 0.8, COLOR.r);
}
