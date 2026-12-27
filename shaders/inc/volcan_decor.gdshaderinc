// Décor du Réveil du volcan (scripts/arena/volcan_decor.gd, maillages de tools/gen_volcan_decor.py), éclairé par le moteur.
// COLOR : couleur sRGB, a = lumière chaude cuite (lave, lampes) ; UV.x : prise au vent (basalte : place en travers du pan,
// d'une arête à l'autre ; sur une tête, 0 au bord et 1 au centre) ; UV.y : matière (liste dans
// gen_volcan_decor.py) ; UV2.x : numéro au hasard de la pièce. Mêmes formules que volcanDecor dans docs/index.html.
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/volcan.gdshaderinc"

uniform sampler2D pub : source_color, filter_linear_mipmap, repeat_disable;     // panneaux (volcan_pub.webp)
uniform sampler2D mat_tex : filter_linear_mipmap, repeat_enable;                // R gravier, V basalte, B croûte de lave
uniform sampler2D flow : filter_linear_mipmap, repeat_disable;                  // coulées du flanc (volcan_flow.webp)
uniform vec4 flow_map = vec4(-640.0, 190.0, 900.0, 900.0);
uniform vec2 wind = vec2(0.94, -0.34);
uniform vec3 gain = vec3(0.86);
uniform bool hq = false;                                                       // Standard et au-delà : relief de la roche

varying vec4 v_col;
varying vec3 v_w;
varying vec3 v_n;
varying flat float v_kind;
varying flat float v_s;
varying float v_u;

void vertex() {
	v_kind = UV.y;
	v_s = UV2.x;
	v_u = UV.x;
	vec3 p = VERTEX;
	float k = abs(UV.y - 1.0) < 0.5 ? 0.0 : UV.x;      // basalte : cet octet n'est pas un balancement
	if (k > 0.0) {
		float w = p.x * 0.9 + p.z * 0.6;
		if (UV.y > 3.5) {
			float a = sin(t * 6.0 - k * 6.5 + w) * 0.16 + sin(t * 9.7 - k * 11.0 + w * 1.7) * 0.05;
			VERTEX.xz += vec2(-wind.y, wind.x) * a * k;
			VERTEX.y += sin(t * 4.6 - k * 5.0 + w) * 0.05 * k;
		} else {
			VERTEX.xz += wind * k * (0.05 + 0.05 * sin(t * 1.7 + w));
		}
	}
	v_col = COLOR;
	v_w = p;
	v_n = NORMAL;
}

void fragment() {
	vec3 n = normalize(v_n);
	vec3 c = pow(v_col.rgb, vec3(2.2));
	float rough = 0.9, metal = 0.0, spec = 0.3, warm = v_col.a, d = length(v_w - CAMERA_POSITION_WORLD);
	vec3 em = vec3(0.0);
	int k = int(v_kind + 0.5);
	bool rockk = k == 1 || k == 9;
	if (rockk || k == 2 || k == 12) {
		// Roche, sols, lave figée : une lecture de matière sur la face, le long de la colonne quand elle est debout. L'air
		// chaud qui monte de la lave fait onduler la roche placée derrière lui.
		vec3 q = v_w;
		q.xz += sin(q.y * 2.6 - t * 3.4 + q.x * 0.7) * 0.05 * warm * (k == 1 ? 1.0 : 0.0);
		// Colonne : repère de la face (normale constante). Relief : vue de dessus cisaillée par la hauteur, sans couture.
		bool column = k == 1 && v_s > 0.0;
		vec2 uv = !column ? q.xz + q.y * vec2(0.7, 0.5) : abs(n.y) > 0.62 ? q.xz : vec2(dot(q.xz, normalize(vec2(-n.z, n.x) + 0.0001)), q.y);
		float fd = 1.0 - smoothstep(60.0, k == 12 ? 420.0 : 240.0, d);
		vec3 m;
		if (k == 9) {
			m = mix(texture(mat_tex, q.zy / 4.3).rgb, texture(mat_tex, q.zx / 4.3).rgb, smoothstep(0.35, 0.7, abs(n.y)));
		} else {
			m = texture(mat_tex, uv / (k == 12 ? 13.0 : k == 2 ? 3.4 : 3.1) + v_s * 7.3).rgb;
		}
		float h = k == 12 ? smoothstep(0.02, 0.4, m.b) * 0.7 + m.r * 0.3 : k == 2 ? m.r : m.g;
		c *= mix(1.0, k == 12 ? 0.42 + 0.95 * h : 0.55 + 0.9 * h, fd);
		// Grands motifs du relief, seuls visibles au loin : bancs sombres, éboulis clairs.
		if (!column && k != 9) {
			c *= 0.5 + texture(mat_tex, uv / 67.0, 1.2).g;
		}
		if (column) {
			c *= 1.4;
		}
		if (column && abs(n.y) < 0.5) {
			// Le ciel de l'ouest est le plus clair : les pans tournés vers lui sont plus pâles.
			c *= 0.78 + 0.44 * (dot(normalize(n.xz + 0.0001), vec2(-0.645, 0.764)) * 0.5 + 0.5);
			// Joints de retrait : chaque colonne est débitée en tronçons inégaux, chacun de sa teinte ; creux sombre entre
			// deux colonnes.
			float j = q.y * (0.75 + 0.5 * v_s) + v_s * 17.0 + sin(q.y * 1.7 + v_s * 40.0) * 0.3;
			float f = abs(fract(j) - 0.5) * 2.0;
			float jd = 1.0 - smoothstep(18.0, 70.0, d);
			c *= 1.0 - 0.42 * smoothstep(0.9, 0.985, f) * jd;
			c *= mix(1.0, 0.84 + 0.32 * fract(sin(floor(j) * 12.9898 + v_s * 78.233) * 43758.5453), jd);
			c *= 1.0 - 0.5 * smoothstep(0.6, 1.0, abs(v_u * 2.0 - 1.0));
		} else if (column && n.y > 0.62) {
			c *= 0.66 + 0.5 * smoothstep(0.0, 0.6, v_u);       // tête : bord sombre, centre poudré de cendre
		}
		if (hq) {
			// Relief : pente de la matière, au grain près de la caméra puis aux grands motifs ; l'écart entre les lectures suit la
			// taille du pixel, rien ne scintille.
			float lim = k == 12 ? 110.0 : 46.0;
			bool near_ = d < lim;
			vec3 nb = n;
			bool bevel = column && abs(n.y) < 0.5 && d < 150.0;
			if (bevel) {
				// Arêtes arrondies : la normale penche vers le pan voisin.
				float ed = v_u * 2.0 - 1.0;
				nb = normalize(n + normalize(vec3(-n.z, 0.0, n.x) + 0.0001) * ed * smoothstep(0.4, 1.0, abs(ed)) * 0.9 * (1.0 - smoothstep(90.0, 150.0, d)));
				NORMAL = normalize((VIEW_MATRIX * vec4(nb, 0.0)).xyz);
			}
			float amp = near_ ? (k == 12 ? 0.32 : 0.11) * (1.0 - smoothstep(lim * 0.35, lim, d)) : column || k == 9 ? 0.0 : 2.6 * smoothstep(lim, lim * 2.0, d) * (1.0 - smoothstep(700.0, 1700.0, d));
			if (amp > 0.0) {
				float sc = !near_ ? 67.0 : k == 12 ? 13.0 : k == 2 ? 3.4 : k == 9 ? 4.3 : 3.1, e = max(sc * 0.008, d * 0.003);
				vec3 ch = !near_ || rockk ? vec3(0.0, 1.0, 0.0) : k == 2 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0);
				bool side = column && abs(n.y) <= 0.62;
				vec3 du = side ? normalize(vec3(-n.z, 0.0, n.x) + 0.0001) : k == 9 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0), dv = side || k == 9 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0);
				vec2 u0 = k == 9 ? q.zy / sc : uv / sc + (near_ ? v_s * 7.3 : 0.0);
				float h0 = dot(texture(mat_tex, u0).rgb, ch);
				vec2 g = vec2(dot(texture(mat_tex, u0 + vec2(e / sc, 0.0)).rgb, ch), dot(texture(mat_tex, u0 + vec2(0.0, e / sc)).rgb, ch)) - h0;
				NORMAL = normalize((VIEW_MATRIX * vec4(normalize(nb - (du * g.x + dv * g.y) * amp / e), 0.0)).xyz);
			}
		}
		rough = rockk ? 0.8 : k == 12 ? 0.74 : 0.96;       // le basalte, frais et vitrifié, prend un peu les reflets
		spec = rockk ? 0.14 : 0.1;
		if (k == 12) {
			// Champ de lave : loin de l'aire, quelques fissures restent rouges ; elles s'avivent avec le réveil.
			float far_ = smoothstep(112.0, 190.0, v_w.z) * smoothstep(0.5, 0.75, texture(mat_tex, v_w.xz / 170.0).r + 0.12);
			em += AMBER * (1.0 - smoothstep(0.0, 0.16, m.b)) * far_ * (0.5 + 1.6 * ph.w);
		}
		if (k == 9) {
			warm *= 0.97 + 0.03 * sin(t * 11.0 + v_w.z);
		}
	} else if (k == 8) {
		// Flanc du volcan : grain, reflet du cratère, coulées (carte vue de dessus), gerbes qui éclairent la cime.
		vec2 g = v_w.xz - crater.xz;
		float r = length(g), an = atan(g.x, -g.y);
		vec3 m = texture(mat_tex, v_w.xz / 74.0).rgb;
		c *= 0.62 + 0.75 * m.g;
		vec3 f = texture(flow, (v_w.xz - flow_map.xy) / flow_map.zw).rgb;
		float run = texture(mat_tex, vec2(an * 9.0, (r - t * 2.2) / 95.0)).b;
		float go = 1.0 - smoothstep(ph.z - 0.035, ph.z + 0.004, f.b);
		float hot = max(f.r * (0.62 + 0.25 * ph.w), f.g * go * (0.8 + 0.5 * smoothstep(ph.z - 0.16, ph.z, f.b) * (1.0 - step(0.999, ph.z))));
		float gl = clamp(hot * 1.35 - run * 0.5 * (1.0 - hot * 0.4), 0.0, 1.0);
		vec3 lc = pow(lava_ramp(gl), vec3(2.2)) * 2.6;
		em += lc * smoothstep(0.08, 0.3, gl);
		em += AMBER * c * (f.r * 0.5 + f.g * go) * 1.5;                                          // berges éclairées
		em += AMBER * c * ph.w * 7.0 * exp(-r * r / 3000.0) * (0.55 + 0.45 * fl.w);                 // cratère
		em += AMBER * c * ph.y * 2.3 * fl.w * exp(-r / 210.0) * clamp(n.y * 0.8 + 0.3, 0.0, 1.0);        // éruption
		em += vec3(0.5, 0.56, 0.8) * c * (fl.x + fl.y + fl.z) * 0.5 * exp(-r / 260.0);
		rough = 0.95;
		spec = 0.1;
	} else if (k == 5) {
		c = df_in(texture(pub, v_col.rg).rgb);
		em += c * v_col.b * 0.55;
		warm = 0.0;
		rough = 0.7;
	} else if (k == 6 || k == 11) {
		// Verre allumé : la force est dans la lumière cuite.
		em += c * (k == 6 ? 3.2 : 1.25) * v_col.a;
		if (k == 11) {
			em *= 0.75 + 0.35 * smoothstep(0.0, 0.6, fract(v_w.y * 0.31 + v_s * 3.0));
		}
		c *= 0.15;
		warm = 0.0;
		rough = 0.2;
		spec = 0.5;
	} else if (k == 10) {
		// Gyrophares : deux éclats doux par tour ; le balisage du mât (rouge) respire lentement.
		float per = v_col.r > 0.9 && v_col.g < 0.3 ? 0.5 : 1.3;
		float b = pow(max(0.0, sin((t * per + v_col.a) * 6.2832)), 3.0);
		em += c * (0.25 + 3.6 * b);
		c *= 0.3;
		warm = 0.0;
	} else if (k == 7) {
		rough = 0.45;
		metal = 0.55;
		spec = 0.5;
	} else if (k == 3 || k == 4) {
		rough = 0.8;
		spec = 0.2;
		if (k == 4) {
			em += c * v_col.a * 0.9;                       // tentes éclairées de l'intérieur
			warm = 0.0;
		}
	}
	// Lumière chaude cuite (lave, lampes du tunnel) ; la voûte ne reçoit ni ciel ni lueur du volcan.
	em += c * AMBER * warm * 2.6 * (k == 9 ? 1.0 : 0.88 + 0.12 * sin(t * 0.9 + v_w.x * 0.05));
	if (k == 9) {
		// Voûte : aucune lumière du ciel n'y entre, seulement ses lampes cuites et un fond de bleu.
		em += c * vec3(0.05, 0.045, 0.06);
		c = vec3(0.0);
		spec = 0.0;
	} else {
		c *= 1.0 + 0.8 * eye;
	}
	ALBEDO = df_out(c * gain);
	EMISSION = df_out(em);
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
}
