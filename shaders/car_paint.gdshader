// Carrosserie : peinture vernie qui s'abîme là où la tôle a été enfoncée.
// COLOR.rgb = occlusion du modèle, COLOR.a = 1 - dégâts du sommet (écrit par CarDamage).
// Peu de dégâts : rayures grises ; beaucoup : métal nu sombre. burn noircit l'épave,
// glow la fait rougeoyer pendant qu'elle brûle.
// Mode Fury : rust_amount ajoute des plaques de rouille, war_style une peinture de guerre
// (1 bande centrale, 2 griffures sur les flancs) de couleur war_color.
// Étape 6 : décorations du garage (liv_t 1 double bande, 2 bande centrale, 3 bande latérale,
// 4 deux tons, 5 damier ; couleurs liv_c2 et liv_c3), numéro sur les portières (num, lu dans
// l'image des chiffres digits) et skin dessiné sur les flancs (skin_tex, voir livery_art.gd).
// Les panneaux qui pendent ont leurs sommets décalés : lpos_off rend la position d'origine.
// Étape 8 (rattrapage du jeu web) : texture d'usure carwear.png plaquée sur 3 axes (éraflures
// sur la tôle enfoncée, rouille sur la tôle très abîmée), boue qui salit le bas de caisse au fil
// du match (dirt), tôle enfoncée plus sombre, ombre dans les passages de roue (arch).
shader_type spatial;
render_mode cull_disabled;

uniform vec3 paint_color : source_color = vec3(0.5, 0.03, 0.02);
uniform float paint_metallic = 0.35;
uniform float paint_roughness = 0.32;
uniform float clearcoat_amount = 1.0;
uniform float burn = 0.0;
uniform float glow = 0.0;
uniform float rust_amount = 0.0;
uniform int war_style = 0;
uniform vec3 war_color : source_color = vec3(0.08, 0.07, 0.06);
uniform int liv_t = 0;
uniform vec4 liv_u = vec4(0.0);
uniform vec3 liv_l2 = vec3(0.95, 0.2, 0.84);   // demi-largeur, bas et haut de la caisse
uniform vec3 liv_c2 : source_color = vec3(0.0);
uniform vec3 liv_c3 : source_color = vec3(0.0);
uniform int num = 0;                            // 0 : pas de numéro
uniform vec3 door = vec3(0.0, 0.5, 0.27);       // centre (z, y) et rayon du rond du numéro
uniform sampler2D digits : source_color, filter_linear;
uniform bool skin_on = false;
uniform bool skin_dir = false;               // même sens des deux côtés (flammes)
uniform vec4 skin_rect = vec4(-2.0, 2.0, 0.2, 1.5); // z arrière, z avant, y bas, y haut
uniform sampler2D skin_tex : source_color, filter_linear_mipmap, repeat_disable;
instance uniform vec3 lpos_off = vec3(0.0);
uniform sampler2D wear_tex : filter_linear_mipmap, repeat_enable;
uniform bool wear_on = true;
uniform float dirt = 0.0;                    // boue sur la carrosserie (0 à 1)
uniform vec4 arch = vec4(0.0);               // demi-voie, rayon de roue, essieu avant, essieu arrière

varying vec3 lpos;
varying vec3 lnrm;

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float vnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	lpos = VERTEX + lpos_off;
	lnrm = NORMAL;
}

float bnd(float v, float a, float b) {
	return smoothstep(a - 0.006, a + 0.006, v) - smoothstep(b - 0.006, b + 0.006, v);
}

// Un chiffre de l'image digits (10 cases côte à côte) ; q de 0 à 1.
float digit(int d, vec2 q) {
	if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) {
		return 0.0;
	}
	return texture(digits, vec2((float(d) + q.x) / 10.0, 1.0 - q.y)).a;
}

vec3 livery(vec3 c) {
	float ax = abs(lpos.x);
	float y = lpos.y;
	float z = lpos.z;
	float hw = liv_l2.x;
	float yl = liv_l2.y;
	float yh = liv_l2.z;
	vec4 u = liv_u;
	float m1 = 0.0;
	float m2 = 0.0;
	if (liv_t == 1) {
		m1 = bnd(ax, u.y, u.y + u.z);
		m2 = bnd(ax, u.y - u.w, u.y) + bnd(ax, u.y + u.z, u.y + u.z + u.w);
	} else if (liv_t == 2) {
		m1 = bnd(ax, -1.0, u.y);
		m2 = bnd(ax, u.y, u.y + u.w);
	} else if (liv_t == 3) {
		float sd = step(hw * 0.8, ax);
		float y0 = mix(yl, yh, 0.4) + max(0.0, -z) * u.z;
		m1 = bnd(y, y0, y0 + u.y) * sd;
		m2 = bnd(y, y0 + u.y + 0.03, y0 + u.y + 0.03 + u.w) * sd;
	} else if (liv_t == 4) {
		float yb = mix(yl, yh, u.y);
		m1 = 1.0 - step(yb, y);
		m2 = bnd(y, yb, yb + u.w);
	} else if (liv_t == 5) {
		float q = u.y;
		float y0 = mix(yl, yh, 0.35);
		float inb = bnd(y, y0, y0 + 2.0 * q) * step(hw * 0.8, ax);
		float ck = mod(floor(z / q) + floor((y - y0) / q), 2.0);
		m1 = inb * ck;
		m2 = inb * (1.0 - ck);
	}
	c = mix(c, liv_c2, clamp(m1, 0.0, 1.0));
	c = mix(c, liv_c3, clamp(m2, 0.0, 1.0));
	if (skin_on) {
		// Dessin du skin sur les flancs, lu dans le bon sens des deux côtés.
		float uu = (skin_dir || lpos.x < 0.0) ? (z - skin_rect.x) / (skin_rect.y - skin_rect.x) : (skin_rect.y - z) / (skin_rect.y - skin_rect.x);
		vec2 q = vec2(uu, 1.0 - (y - skin_rect.z) / (skin_rect.w - skin_rect.z));
		if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
			vec4 sk = texture(skin_tex, q);
			c = mix(c, sk.rgb, sk.a * smoothstep(hw * 0.55, hw * 0.85, ax) * smoothstep(0.3, 0.6, abs(lnrm.x)));
		}
	}
	if (num > 0) {
		// Rond crème et numéro noir sur chaque portière.
		float sd = step(hw * 0.84, ax) * step(y, yh - 0.015) * step(yl + 0.04, y);
		vec2 p = vec2((lpos.x > 0.0 ? -1.0 : 1.0) * (z - door.x), y - door.y) / door.z;
		float r = length(p);
		if (sd > 0.5 && r < 1.0) {
			float disc = 1.0 - smoothstep(0.95, 1.0, r);
			c = mix(c, vec3(0.9, 0.83, 0.69), disc);
			float g;
			if (num < 10) {
				g = digit(num, (p - vec2(-0.435, -0.65)) / vec2(0.87, 1.3));
			} else {
				g = digit(num / 10, (p - vec2(-0.7, -0.525)) / vec2(0.7, 1.05))
					+ digit(num % 10, (p - vec2(0.0, -0.525)) / vec2(0.7, 1.05));
			}
			c = mix(c, vec3(0.006, 0.005, 0.004), clamp(g, 0.0, 1.0) * disc);
		}
	}
	return c;
}

void fragment() {
	float dmg = 1.0 - COLOR.a;
	vec3 pc = livery(paint_color);
	float rough = paint_roughness;
	if (war_style == 1 && abs(lpos.x) < 0.2) {
		pc = war_color;
	} else if (war_style == 2 && abs(lpos.x) > 0.55) {
		float cl = fract((lpos.z + lpos.y * 0.9) * 2.2);
		if (cl < 0.12 && lpos.z > -0.4 && lpos.z < 1.0) {
			pc = war_color;
		}
	}
	if (rust_amount > 0.0) {
		// Rouille : plaques irrégulières, plus nombreuses en bas de caisse.
		float rn = vnoise(lpos * 2.6) * 0.65 + vnoise(lpos * 9.0) * 0.35;
		float r = smoothstep(0.6, 0.72, rn + (0.9 - lpos.y) * 0.12) * rust_amount;
		pc = mix(pc, mix(vec3(0.42, 0.18, 0.06), vec3(0.22, 0.1, 0.04), vnoise(lpos * 20.0)), r);
		rough = mix(rough, 0.95, r);
	}
	// Usure (carWear du jeu web) : r = éraflures, g = rouille, b = salissures.
	vec3 wr = vec3(0.0);
	float scr;
	if (wear_on) {
		vec3 w = abs(lnrm);
		w *= w;
		w *= w;
		w /= w.x + w.y + w.z + 1e-4;
		vec3 q = lpos * 0.83;
		wr = texture(wear_tex, q.zy).rgb * w.x + texture(wear_tex, q.xz).rgb * w.y + texture(wear_tex, q.xy).rgb * w.z;
		scr = smoothstep(0.3, 0.7, wr.r) * smoothstep(0.1, 0.5, dmg + wr.r * 0.08);
	} else {
		float n0 = hash3(floor(lpos * vec3(26.0, 60.0, 9.0)));
		scr = smoothstep(0.08, 0.5, dmg + (n0 - 0.5) * 0.45);
	}
	pc = mix(pc, mix(vec3(0.52, 0.51, 0.5), vec3(0.62, 0.6, 0.56), wr.r), scr * 0.75);
	// Boue : surtout en bas de caisse, en taches.
	float yl = liv_l2.y;
	float yh = liv_l2.z;
	float gd = 0.0;
	if (dirt > 0.07) {
		float dn = vnoise(lpos * vec3(3.0, 7.0, 3.0)) * 0.6 + vnoise(lpos * 13.0) * 0.4;
		float low = 1.0 - smoothstep(yl, yl + (yh - yl) * 1.35, lpos.y);
		gd = clamp(dirt * (low * 1.5 + 0.22) * (0.5 + 0.9 * dn) - 0.12, 0.0, 1.0);
	}
	if (wear_on) {
		gd = max(gd, clamp(dirt * 1.7 - 0.08, 0.0, 1.0) * smoothstep(0.25, 0.6, wr.b) * 0.85);
		pc *= 1.0 - wr.b * 0.05;
	}
	pc = mix(pc, vec3(0.3, 0.23, 0.15), gd * 0.9);
	// Tôle enfoncée plus terne, rouille sur la tôle très abîmée.
	pc = mix(pc, vec3(0.3, 0.28, 0.26), dmg * 0.75 * (1.0 - scr * 0.7));
	if (wear_on) {
		float rr = smoothstep(0.3, 0.75, wr.g) * smoothstep(0.62, 0.97, dmg);
		pc = mix(pc, mix(vec3(0.09, 0.045, 0.025), vec3(0.22, 0.1, 0.04), wr.g * wr.g), rr * 0.85);
		gd = max(gd, rr * 0.9);
	}
	// Passages de roue dans l'ombre.
	float ao = 1.0;
	if (arch.y > 0.0 && abs(lpos.x) > arch.x - 0.4) {
		for (int i = 0; i < 2; i++) {
			float za = i == 0 ? arch.z : -arch.w;
			float d = length(vec2(lpos.y - arch.y, lpos.z - za));
			ao *= mix(0.4, 1.0, smoothstep(arch.y * 1.02, arch.y * 1.65, d));
		}
	}
	float n = hash3(floor(lpos * vec3(26.0, 60.0, 9.0)));
	vec3 base = mix(pc, vec3(0.024, 0.019, 0.016), burn);
	ALBEDO = base * COLOR.rgb;
	AO = ao;
	AO_LIGHT_AFFECT = 0.3;
	float rgh = mix(rough, 0.35, scr) + wr.r * 0.12 * (1.0 - scr);
	rgh = mix(rgh, 0.95, gd);
	METALLIC = mix(mix(paint_metallic, 0.85, scr), 0.0, gd) * (1.0 - burn);
	ROUGHNESS = mix(rgh, 0.9, burn);
	CLEARCOAT = clearcoat_amount * (1.0 - scr) * (1.0 - gd) * (1.0 - burn);
	CLEARCOAT_ROUGHNESS = 0.1;
	EMISSION = vec3(0.9, 0.28, 0.05) * glow * (0.4 + 0.6 * n);
}
