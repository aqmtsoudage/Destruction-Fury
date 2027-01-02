// Mer de Pacific Fury, partie commune au sol (ground_cote.gdshader) et à l'océan (cote_mer.gdshader) : niveau de
// l'eau qui respire et relief du fond lu dans la carte des hauteurs de l'aire. Mêmes formules que COTEW
// (docs/index.html).
uniform sampler2D sea_h : filter_nearest, repeat_disable;    // carte du fond (CTD1, bloc 2) : 16 bits, R fort, V faible
uniform vec4 sea_map = vec4(-320.0, -140.0, 0.0015625, 0.0078125);     // coin de la carte (m), 1 / largeur, 1 / hauteur
uniform float sea_step = 1.0;                                // pas de la carte (m)
uniform vec4 shore_a = vec4(-60.0, 1.8, 0.071, 0.7);         // rivage : z moyen, première onde (CoteData.SHORE)
uniform vec3 shore_b = vec3(0.9, 0.19, 2.1);                 // seconde onde
uniform vec4 anse_a = vec4(-97.0, -125.0, -206.0, -238.0);   // anse de l'hôtel (CoteData.COVE) : début, plein, fin du plein, fin
uniform float anse_r = 40.0;                                 // son recul (m)
uniform float mer_t = 0.0;                                   // horloge de la mer (CoteEau.t), la même que pour les voitures

// Brume de l'éclaircie : bleu-gris au large, crème et plus épaisse vers le soleil (embruns). v : du regard au point ; k : part
// de la distance comptée. Mêmes valeurs que FGF, FGC et FGD (docs/index.html).
uniform vec3 brume_a = vec3(0.3, 0.4, 0.5);                  // couleurs linéaires (CoteDecor.set_haze)
uniform vec3 brume_b = vec3(0.6, 0.5, 0.4);
uniform float brume_n = 0.0;                                 // densité ; 0 : brume du moteur
vec2 cote_vers(vec3 v) { return vec2(pow(max(dot(normalize(v.xz + vec2(0.0001)), vec2(-0.906, -0.4227)), 0.0), 2.0), length(v)); }
vec4 cote_brume(vec2 q, float k) {
	float d = q.y * (0.55 + 0.95 * q.x) * k;
	return vec4(mix(brume_a, brume_b, q.x), brume_n * (1.0 - pow(1.0 - smoothstep(90.0, 2000.0, d), 1.77)));
}

// Recul du rivage dans l'anse (m).
float anse(float x) {
	return x > anse_a.x ? 0.0 : anse_r * (1.0 - smoothstep(anse_a.y, anse_a.x, x)) * smoothstep(anse_a.w, anse_a.z, x);
}

// z du rivage à l'abscisse x (cote_plan.shore_z) : la plage file droit des deux côtés.
float shore_z(float x) {
	return anse(x) + shore_a.x + shore_a.y * sin(x * shore_a.z + shore_a.w) + shore_b.x * sin(x * shore_b.y + shore_b.z);
}

// Les vagues arrivent par séries, grosses ou petites. Taille de la vague i (0 à 1) ; horloge du rang qui touche le rivage en x.
float vague_taille(float i) { return clamp(0.5 + 0.3 * sin(i * 0.7) + 0.3 * sin(i * 2.399), 0.0, 1.0); }
float vague_phase(float x) { return mer_t * 0.19 + 0.5 * sin(x * 0.017 + 1.0) + 0.3 * sin(x * 0.041); }

// Niveau de la mer (m), s m au large : deux houles lentes, puis la vague elle-même, qui monte sur le sable aussi loin que sa taille
// le permet et redescend. Mêmes formules que CoteEau.level, que lisent les voitures, et que ctLvl (docs/index.html).
float sea_level(float x, float s) {
	float l = 0.05 * sin(mer_t * 0.62 + x * 0.043) + 0.025 * sin(mer_t * 0.97 - x * 0.117 + 1.3);
	if (s < 16.0) {
		float h = vague_phase(x), f = fract(h), z = vague_taille(floor(h));
		l += (0.05 + 0.47 * z * z) * smoothstep(0.0, 0.28, f) * (1.0 - smoothstep(0.34, 1.0, f)) * (1.0 - smoothstep(0.0, 16.0, s));
	}
	return l;
}

// Un point de la carte (-1 à 1), i en points.
float sea_pt(vec2 i) {
	vec2 c = texture(sea_h, (i + 0.5) * sea_map.zw * sea_step).rg;
	return (c.r * 65280.0 + c.g * 255.0) / 65535.0 * 2.0 - 1.0;
}

// Hauteur du fond (m), bornée de -0,6 à 1,2 m : carte du relief autour de l'aire, puis le profil de la plage au-delà.
float sea_floor(vec2 p) {
	vec2 uv = (p - sea_map.xy) * sea_map.zw;
	vec2 e = (abs(uv - 0.5) - 0.5) / sea_map.zw;             // m hors de la carte (négatif dedans)
	float o = max(e.x, e.y);
	// Interpolation faite ici, entre quatre points lus tels quels : le filtrage de la carte graphique arrondit
	// parfois à 8 bits, et le bord de la nappe dessinait des paliers.
	float h = 0.0;
	if (o < 0.0) {
		vec2 q = clamp(uv / sea_map.zw / sea_step - 0.5, vec2(0.0), 1.0 / (sea_map.zw * sea_step) - 1.001);
		vec2 i = floor(q), f = q - i;
		h = mix(mix(sea_pt(i), sea_pt(i + vec2(1.0, 0.0)), f.x), mix(sea_pt(i + vec2(0.0, 1.0)), sea_pt(i + vec2(1.0, 1.0)), f.x), f.y) * 1.2;
	}
	if (o > -24.0) {
		float t = p.y - shore_z(p.x);
		float tb = t + anse(p.x);
		float a = -0.33 * (1.0 - smoothstep(-13.0, 0.0, t)) - 0.22 * (1.0 - smoothstep(-13.0, 0.0, tb)) - 3.2 * (1.0 - smoothstep(-70.0, -13.0, tb)) + 0.36 * smoothstep(0.0, 15.0, t) + 0.5 * smoothstep(12.0, 26.0, t);
		h = mix(h, clamp(a, -0.6, 1.2), smoothstep(-24.0, 0.0, o));
	}
	return h;
}
