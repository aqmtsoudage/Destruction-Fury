// Carrosserie : peinture vernie du jeu web (liveryMat et LIV_GLSL, reference/web/index.html
// l. 1134-1209) qui s'abîme là où la tôle a été enfoncée.
// COLOR.rgb = occlusion du modèle (1 - 0,6 occ, tools/dfv_to_glb.py), COLOR.a = 1 - dégâts du
// sommet (écrit par CarDamage). Peu de dégâts : rayures grises ; beaucoup : métal nu sombre.
// burn noircit l'épave (couleur multipliée vers BURNC), glow la fait rougeoyer.
// Mode Fury (rust_amount = 1) : rouille, coulures et peinture de guerre du jeu web
// (war_style 1 bande sur le dessus, 2 rayures en biais sur les flancs, couleur war_color).
// Décorations du garage (liv_t 1 double bande, 2 bande centrale, 3 bande latérale,
// 4 deux tons, 5 damier ; couleurs liv_c2 et liv_c3), numéro sur les portières (num, lu dans
// l'image des chiffres digits) et skin dessiné sur les flancs (skin_tex, voir livery_art.gd).
// Les panneaux qui pendent ont leurs sommets décalés : lpos_off rend la position d'origine.
// Usure carwear.png plaquée sur 3 axes (éraflures sur la tôle enfoncée, rouille sur la tôle très
// abîmée), boue (dirt, éclaboussures et coulures en qualité HQ), paillettes du vernis (HQ),
// ombre en bas de caisse et dans les passages de roue (carAO), faces arrière sombres.
// tint (par instance, linéaire, a = 1) remplace la couleur : caisson beige des camions.
shader_type spatial;
render_mode cull_disabled;

uniform vec3 paint_color : source_color = vec3(0.5, 0.03, 0.02);
uniform float paint_metallic = 0.35;
uniform float paint_roughness = 0.38;
uniform float clearcoat_amount = 0.85;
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
uniform bool hq = false;                     // qualité HQ : paillettes et éclaboussures de boue
instance uniform vec4 tint = vec4(0.0);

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
	if (rust_amount > 0.5) {
		// Fury : plaques de rouille, tôle inégale, coulures, puis peinture de guerre.
		float nn = vnoise(lpos * 2.2) * 0.55 + vnoise(lpos * 5.3 + 3.1) * 0.3 + vnoise(lpos * 13.0) * 0.15;
		float r = smoothstep(0.57, 0.72, nn);
		vec3 rc = mix(vec3(0.2, 0.09, 0.04), vec3(0.4, 0.19, 0.08), vnoise(lpos * 8.0 + 7.0));
		c = mix(c, rc, r * 0.85);
		c *= 0.82 + 0.18 * vnoise(lpos * 3.7 + 9.0);
		float st = smoothstep(0.6, 0.9, vnoise(lpos * vec3(1.5, 9.0, 1.5))) * step(y, yh) * (1.0 - r);
		c *= 1.0 - st * 0.25;
		if (war_style == 1) {
			m1 = bnd(ax, -1.0, hw * 0.22) * step(yh - 0.06, y);
		} else if (war_style >= 2) {
			m1 = step(0.62, fract((z * 0.85 + y * 0.9) * 1.2)) * step(hw * 0.8, ax) * step(y, yh + 0.02);
		}
		m1 *= 1.0 - r * 0.7;
		c = mix(c, war_color, clamp(m1, 0.0, 1.0));
	} else {
		c = mix(c, liv_c2, clamp(m1, 0.0, 1.0));
		c = mix(c, liv_c3, clamp(m2, 0.0, 1.0));
	}
	if (skin_on) {
		// Dessin du skin sur les flancs, lu dans le bon sens des deux côtés.
		float uu = (skin_dir || lpos.x < 0.0) ? (z - skin_rect.x) / (skin_rect.y - skin_rect.x) : (skin_rect.y - z) / (skin_rect.y - skin_rect.x);
		vec2 q = vec2(uu, 1.0 - (y - skin_rect.z) / (skin_rect.w - skin_rect.z));
		if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
			vec4 sk = texture(skin_tex, q);
			c = mix(c, sk.rgb, sk.a * smoothstep(hw * 0.55, hw * 0.85, ax));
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
	float occ = clamp((1.0 - COLOR.r) / 0.6, 0.0, 1.0);
	vec3 pc = livery(tint.a > 0.5 ? tint.rgb : paint_color);
	float yl = liv_l2.y;
	float yh = liv_l2.z;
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
		scr = step(0.8, vnoise(lpos * vec3(26.0, 26.0, 2.2))) * smoothstep(0.3, 0.85, dmg);
	}
	pc = mix(pc, mix(vec3(0.52, 0.51, 0.5), vec3(0.62, 0.6, 0.56), wr.r), scr * 0.75);
	// Boue : surtout en bas de caisse, en taches.
	float dn = vnoise(lpos * vec3(3.0, 7.0, 3.0)) * 0.6 + vnoise(lpos * 13.0) * 0.4;
	float low = 1.0 - smoothstep(yl, yl + (yh - yl) * 1.35, lpos.y);
	float gd = clamp(dirt * (low * 1.5 + 0.22) * (0.5 + 0.9 * dn) - 0.12, 0.0, 1.0);
	if (hq && dirt > 0.05) {
		// Éclaboussures et coulures (LIVHQ).
		float lv = 1.0 - smoothstep(yl, yl + (yh - yl) * (0.45 + dirt * 2.0), lpos.y);
		float sp = smoothstep(0.56, 0.63, vnoise(lpos * vec3(11.0, 17.0, 11.0)) * 0.7 + vnoise(lpos * 37.0) * 0.45);
		float dr = smoothstep(0.62, 0.7, vnoise(lpos * vec3(28.0, 2.2, 28.0))) * step(lpos.y, yl + (yh - yl) * 1.1);
		gd = max(gd, clamp(dirt * 1.9 - 0.1, 0.0, 1.0) * max(sp, dr * 0.8) * lv);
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
	float rgh = paint_roughness + dirt * 0.1;
	rgh = mix(rgh, 0.35, scr) + wr.r * 0.12 * (1.0 - scr);
	float met = mix(paint_metallic, 0.85, scr);
	rgh = mix(rgh, 0.95, gd);
	met = mix(met, 0.0, gd);
	float cc = clearcoat_amount * (1.0 - gd) * (1.0 - scr);
	if (!FRONT_FACING) {
		// Envers de la tôle (panneaux qui pendent) : sombre et mat.
		pc = vec3(0.032, 0.03, 0.028) * (1.0 + dmg);
		rgh = 0.92;
		met = 0.0;
		cc = 0.0;
	} else if (hq) {
		// Paillettes du vernis : normale un peu bruitée par cellules de 4 mm.
		// (Atténuées quand une cellule devient plus petite qu'un pixel, faute d'anticrénelage.)
		vec3 fc = floor(lpos * 240.0);
		vec3 fl = vec3(hash3(fc), hash3(fc + 7.1), hash3(fc + 3.7)) - 0.5;
		float fa = clamp(1.6 - length(fwidth(lpos * 240.0)), 0.0, 1.0);
		NORMAL = normalize(NORMAL + fl * 0.14 * fa * (1.0 - gd) * (1.0 - scr));
	}
	// Ombre en bas de caisse et dans les passages de roue (carAO), occlusion du modèle :
	// lumière ambiante × carAO × (1 - 0,85 occ), lumière directe × (1 - 0,3 occ).
	float ao = mix(0.4, 1.0, smoothstep(yl * 0.3, yl + 0.5, lpos.y));
	if (arch.y > 0.0 && abs(lpos.x) > arch.x - 0.4) {
		for (int i = 0; i < 2; i++) {
			float za = i == 0 ? arch.z : -arch.w;
			float d = length(vec2(lpos.y - arch.y, lpos.z - za));
			ao *= mix(0.4, 1.0, smoothstep(arch.y * 1.02, arch.y * 1.65, d));
		}
	}
	float dl = 1.0 - occ * 0.3;
	// Épave : couleur multipliée vers BURNC (C3 0x2a2522) en 7 s.
	ALBEDO = pc * mix(vec3(1.0), vec3(0.0232, 0.0185, 0.016), burn) * dl;
	AO = clamp(ao * (1.0 - occ * 0.85) / dl, 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.0;
	METALLIC = met;
	ROUGHNESS = clamp(rgh, 0.0, 1.0);
	CLEARCOAT = cc;
	CLEARCOAT_ROUGHNESS = 0.12;
	EMISSION = vec3(0.9, 0.28, 0.05) * glow;
}
