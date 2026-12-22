// Vitres ouvertes vues du siège, sur les modèles à vitrage posé sur une coque pleine (car_cockpit.gd, _window ; même
// principe que ckOpen du jeu web). Vitrage projeté dans une texture, en mètres dans le repère du véhicule : rg =
// pare-brise sur XY (profondeur z, présence), ba = vitres latérales sur ZY (profondeur |x|, présence).
uniform bool ck_cut = false;
uniform sampler2D ck_win : hint_default_black, filter_linear, repeat_disable;
uniform vec4 ck_rect = vec4(1e4, 1e4, 1.0, 1.0);     // pare-brise : origine et taille
uniform vec4 ck_rect_s = vec4(1e4, 1e4, 1.0, 1.0);   // côtés
uniform vec2 ck_fd = vec2(0.0);                      // profondeurs : mini, étendue
uniform vec2 ck_sd = vec2(0.0);

// Tolérance en profondeur : 22 cm devant le pare-brise et 40 cm derrière (très incliné et bombé au bord) ; sur les
// côtés, 16 cm vers l'intérieur et 2,5 cm dehors, pour garder les rétroviseurs entiers.
bool ck_window(vec3 p) {
	vec2 a = (p.xy - ck_rect.xy) / ck_rect.zw;
	vec2 b = (p.zy - ck_rect_s.xy) / ck_rect_s.zw;
	vec4 f = textureLod(ck_win, a, 0.0);
	vec4 s = textureLod(ck_win, b, 0.0);
	vec2 ia = step(abs(a - 0.5), vec2(0.5));
	vec2 ib = step(abs(b - 0.5), vec2(0.5));
	float c = p.z - ck_fd.x - f.r * ck_fd.y;
	float d = abs(p.x) - ck_sd.x - s.b * ck_sd.y;
	return (ia.x * ia.y > 0.5 && f.g > 0.5 && c > -0.4 && c < 0.22) || (ib.x * ib.y > 0.5 && s.a > 0.5 && d > -0.16 && d < 0.025);
}
