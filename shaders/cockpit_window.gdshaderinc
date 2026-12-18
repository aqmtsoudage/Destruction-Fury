// Ouverture de pare-brise des anciens modèles à vitrage posé sur une coque pleine.
// Profondeur du vitrage projetée sur XY, en mètres dans le repère du véhicule.
uniform bool ck_cut = false;
uniform sampler2D ck_depth : filter_nearest, repeat_disable;
uniform vec4 ck_rect = vec4(0.0, 0.0, 1.0, 1.0);

bool ck_window(vec3 p) {
	vec2 uv = (p.xy - ck_rect.xy) / ck_rect.zw;
	if (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
		return false;
	}
	float z = texture(ck_depth, uv).r;
	return abs(p.z - z) < 0.10;
}
