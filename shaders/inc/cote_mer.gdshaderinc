// Mer de Pacific Fury, partie commune au sol (ground_cote.gdshader) et à l'océan (cote_mer.gdshader) : niveau de
// l'eau qui respire et relief du fond lu dans la carte des hauteurs de l'aire. Mêmes formules que COTEW
// (docs/index.html).
uniform sampler2D sea_h : filter_nearest, repeat_disable;    // carte du fond (CTD1, bloc 2) : 16 bits, R fort, V faible
uniform vec4 sea_map = vec4(-320.0, -140.0, 0.0015625, 0.0078125);     // coin de la carte (m), 1 / largeur, 1 / hauteur
uniform float sea_step = 1.0;                                // pas de la carte (m)
uniform vec4 shore_a = vec4(-60.0, 1.8, 0.071, 0.7);         // rivage : z moyen, première onde (CoteData.SHORE)
uniform vec3 shore_b = vec3(0.9, 0.19, 2.1);                 // seconde onde

// z du rivage à l'abscisse x (cote_plan.shore_z, puis la baie qui s'incurve à l'ouest : gen_cote_decor.shore).
float shore_z(float x) {
	float w = clamp(x + 150.0, -1000.0, 0.0);
	return shore_a.x + shore_a.y * sin(x * shore_a.z + shore_a.w) + shore_b.x * sin(x * shore_b.y + shore_b.z) - 0.00042 * w * w;
}

// Niveau de la mer (m) : deux ondes lentes le long du rivage ; la nappe monte et redescend sur le sable.
float sea_level(float x, float t) {
	return 0.034 * sin(t * 0.62 + x * 0.043) + 0.018 * sin(t * 0.97 - x * 0.117 + 1.3);
}

// Un point de la carte (-1 à 1), i en points.
float sea_pt(vec2 i) {
	vec2 c = texture(sea_h, (i + 0.5) * sea_map.zw * sea_step).rg;
	return (c.r * 65280.0 + c.g * 255.0) / 65535.0 * 2.0 - 1.0;
}

// Hauteur du fond (m), bornée à ±0,6 m : carte du relief autour de l'aire, puis le profil de la plage au-delà.
float sea_floor(vec2 p) {
	vec2 uv = (p - sea_map.xy) * sea_map.zw;
	vec2 e = (abs(uv - 0.5) - 0.5) / sea_map.zw;             // m hors de la carte (négatif dedans)
	float o = max(e.x, e.y);
	// Interpolation faite ici, entre quatre points lus tels quels : le filtrage de la carte graphique arrondit
	// parfois à 8 bits, et le bord de la nappe dessinait des paliers.
	vec2 q = clamp(uv / sea_map.zw / sea_step - 0.5, vec2(0.0), 1.0 / (sea_map.zw * sea_step) - 1.001);
	vec2 i = floor(q), f = q - i;
	float h = mix(mix(sea_pt(i), sea_pt(i + vec2(1.0, 0.0)), f.x), mix(sea_pt(i + vec2(0.0, 1.0)), sea_pt(i + vec2(1.0, 1.0)), f.x), f.y) * 0.6;
	if (o > -24.0) {
		float t = p.y - shore_z(p.x);
		float a = -0.55 * (1.0 - smoothstep(-13.0, 0.0, t)) - 3.2 * (1.0 - smoothstep(-70.0, -13.0, t)) + 0.36 * smoothstep(0.0, 15.0, t) + 0.5 * smoothstep(12.0, 26.0, t);
		h = mix(h, clamp(a, -0.6, 0.6), smoothstep(-24.0, 0.0, o));
	}
	return h;
}
