// Mer de Pacific Fury, partie commune au sol (ground_cote.gdshader) et à l'océan (cote_mer.gdshader) : niveau de
// l'eau qui respire et relief du fond lu dans la carte des hauteurs de l'aire. Mêmes formules que COTEW
// (docs/index.html).
uniform sampler2D sea_h : filter_nearest, repeat_disable;    // carte du fond (CTD1, bloc 2) : 16 bits, R fort, V faible
uniform vec4 sea_map = vec4(-320.0, -140.0, 0.0015625, 0.0078125);     // coin de la carte (m), 1 / largeur, 1 / hauteur
uniform float sea_step = 1.0;                                // pas de la carte (m)
uniform vec4 shore_a = vec4(-60.0, 1.8, 0.071, 0.7);         // rivage : z moyen, première onde (CoteData.SHORE)
uniform vec3 shore_b = vec3(0.9, 0.19, 2.1);                 // seconde onde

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

// z du rivage à l'abscisse x (cote_plan.shore_z, puis la baie qui s'incurve à l'ouest : gen_cote_decor.shore).
float shore_z(float x) {
	float w = clamp(x + 150.0, -1000.0, 0.0);
	return shore_a.x + shore_a.y * sin(x * shore_a.z + shore_a.w) + shore_b.x * sin(x * shore_b.y + shore_b.z) - 0.00042 * w * w;
}

// Niveau de la mer (m) : deux ondes lentes le long du rivage ; la nappe monte et redescend sur le sable.
float sea_level(float x, float t) {
	return 0.034 * sin(t * 0.62 + x * 0.043) + 0.018 * sin(t * 0.97 - x * 0.117 + 1.3);
}

// Tsunami (scripts/arena/tsunami.gd) : niveau devant le front (la mer qui se retire), niveau derrière lui, position du
// front (m au large ; sur la plage, moins le chemin parcouru), bourrelet de la nappe (m). Au repos : (0, 0, 9999, 0), sans écume.
uniform vec4 tsu = vec4(0.0, 0.0, 9999.0, 0.0);
const float TSU_LV = 1.5;                                    // niveau de l'eau au rivage (CoteData.TSU[2])
uniform float tsu_f = 0.0;                                   // écume du tsunami (0 à 1)
uniform float tsu_h = 0.0;                                   // hauteur de la grande vague (m), pour son ombre sur le sable
uniform float tsu_r = 9999.0;                                // queue du reflux (m de chemin)

// Tsunami en mer, à s m au large : x = hauteur ajoutée au niveau de la mer, y = bourrelet du front (0 à 1).
// Le front se raidit en arrivant ; la crête retombe derrière lui. Dès le rivage, la nappe d'inondation prend le relais
// (tsu_land). Même calcul que ctTs (docs/index.html).
vec2 tsu_at(float s) {
	if (tsu.z > 9000.0) {
		return vec2(0.0);                       // mer calme : rien à calculer
	}
	float q = s - tsu.z;
	float fo = max(tsu.z, 0.0);                 // front encore au large : il est plus étalé
	float w = 2.0 + 0.012 * fo;
	float b = smoothstep(-w, w * 0.5, q) * exp(-max(q, 0.0) / (5.0 + 0.05 * fo));
	float sea = smoothstep(-1.5, 0.0, s);
	b *= sea;
	// La mer qui se retire baisse surtout au bord : au large des bouées, il en reste un tiers, le fond ne perce pas.
	float lo = tsu.x - 0.65 * min(tsu.x, 0.0) * smoothstep(13.0, 21.0, s);
	float hi = mix(lo, tsu.y, sea);
	return vec2(mix(lo, hi, smoothstep(-w, w, q)) + tsu.w * b, b);
}

// Tsunami sur la plage : d = épaisseur d'eau au plus fort (négative au sec), a = chemin de l'eau depuis le rivage (m).
// Renvoie l'épaisseur d'eau du moment (négative : pas d'eau) et le bourrelet du front. Au reflux, le fond de la plage se
// vide d'abord (tsu_r). Même calcul que ctTl (docs/index.html).
vec2 tsu_land(float d, float a) {
	float q = -a - tsu.z;
	float b = smoothstep(-2.0, 1.0, q) * exp(-max(q, 0.0) / 6.0) * smoothstep(0.0, 0.4, d);
	return vec2(mix(-0.35, d, smoothstep(-2.0, 2.0, q)) + tsu.w * b - TSU_LV * 1.1 * clamp((a - tsu_r) / 50.0, 0.0, 1.0), b);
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
	vec2 q = clamp(uv / sea_map.zw / sea_step - 0.5, vec2(0.0), 1.0 / (sea_map.zw * sea_step) - 1.001);
	vec2 i = floor(q), f = q - i;
	float h = mix(mix(sea_pt(i), sea_pt(i + vec2(1.0, 0.0)), f.x), mix(sea_pt(i + vec2(0.0, 1.0)), sea_pt(i + vec2(1.0, 1.0)), f.x), f.y) * 1.2;
	if (o > -24.0) {
		float t = p.y - shore_z(p.x);
		float a = -0.55 * (1.0 - smoothstep(-13.0, 0.0, t)) - 3.2 * (1.0 - smoothstep(-70.0, -13.0, t)) + 0.36 * smoothstep(0.0, 15.0, t) + 0.5 * smoothstep(12.0, 26.0, t);
		h = mix(h, clamp(a, -0.6, 1.2), smoothstep(-24.0, 0.0, o));
	}
	return h;
}
