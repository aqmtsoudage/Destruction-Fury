// Une promenade dans les bois : plan de l'ombre des houppiers (y = 22 m), qui n'existe que dans la carte d'ombres.
shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D ombre : filter_linear, repeat_disable;
uniform vec2 glisse = vec2(0.0);              // les cimes bougent un peu dans le vent

void fragment() {
	if (texture(ombre, UV + glisse).r < 0.5) {
		discard;
	}
	ALBEDO = vec3(0.0);
}
