// Vitres des modèles (liveryMat du jeu web avec gWin = 1, reference/web/index.html l. 1134-1209) :
// teinte g (rgb + rugosité) qui grisaille avec les dégâts, salissures, tôle enfoncée comme la
// carrosserie (car_dent.gdshaderinc : les vitres suivent les bosses, le toit et la caisse).
// Chaque vitre a son état (car_glass.gd) : pn[vitre] = impact (xy, dans le plan de la vitre), état 0 à 1, graine ;
// UV = position dans le plan (m), UV2 = [vitre × 4 + genre, distance au cadre (m)]. Fissures :
// - genre 1, pare-brise (verre feuilleté) : toile d'araignée autour de l'impact (fissures rayonnantes et
//   cercles brisés, cœur écrasé blanchi) ; les éclats reflètent chacun de travers ; au-delà de 0,85,
//   trou aux bords déchiquetés qui suivent les fissures ;
// - genre 0, vitres trempées à côté des places avant, et genre 2, celles de derrière (côtés, lunette, toit) : petite
//   étoile, puis la vitre éclate d'un coup : il ne reste que des éclats le long du cadre ;
// - genre 3, cache de phare : jamais brisé.
// Opacité (gVit du jeu web) : 14 % devant (genres 0 et 1), 70 % derrière (genre 2) ; le verre grisaille avec les dégâts.
// En dessous de xHigh la vitre reste un dessin opaque : l'habitacle (sièges, banquette, pilote, planche de bord, vitres
// d'en face) est calculé sur le rayon du regard et paraît au travers et par les trous, sans géométrie ni transparence.
// En xHigh, et dès Standard pour CarDamage.CLEAR, la vitre est vraiment transparente et laisse voir l'habitacle modélisé.
// Inclus par car_glass.gdshader (opaque) et car_glass_xq.gdshader (transparente).

#define DENT_WRINKLES   // mêmes plis que la peinture : la vitre suit la tôle sans se décoller
#include "res://shaders/car_dent.gdshaderinc"
#include "res://shaders/car_env.gdshaderinc"
#include "res://shaders/car_fold.gdshaderinc"

uniform vec4 pn[24];
uniform vec4 cab = vec4(0.7, 0.9, 1.4, -1.5);   // habitacle : demi-largeur (< 0 : conduite à droite), bas et haut des vitres, arrière
uniform vec3 cab_z = vec3(0.6, -1.2, 1.0);       // avant, bout arrière des vitres latérales, lunette (1) ou non
uniform int cab_n = 18;                          // pas du regard dans l'habitacle (12 en Low)
uniform vec4 crew[3];                            // tenue du pilote (CarPilot.tints) : combinaison, casque (w : motif), détails
uniform vec4 g = vec4(0.015, 0.02, 0.028, 0.07);
uniform float metal = 0.0;
uniform vec2 l2 = vec2(0.2, 0.84);            // bas et haut de la caisse
uniform float dirt = 0.0;
uniform float burn = 0.0;
uniform bool hq = false;

varying vec3 lpos;
varying vec4 v_pn;
varying vec4 v_pa;       // genre, distance au cadre, position dans le plan
varying vec3 v_ray;      // rayon du regard, repère de la voiture

float hs3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float h1(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float vn3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hs3(i), hs3(i + vec3(1, 0, 0)), f.x), mix(hs3(i + vec3(0, 1, 0)), hs3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hs3(i + vec3(0, 0, 1)), hs3(i + vec3(1, 0, 1)), f.x), mix(hs3(i + vec3(0, 1, 1)), hs3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// Bords des cellules de Voronoï (vorE du jeu web) : 1 sur une fissure. Sert au verre écrasé.
float vor_e(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float d2 = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 gg = vec2(float(x), float(y));
			vec2 o = vec2(hs3(vec3(i + gg, 1.3)), hs3(vec3(i + gg, 7.1)));
			float d = length(gg + o - f);
			if (d < d1) {
				d2 = d1;
				d1 = d;
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return 1.0 - smoothstep(0.0, 0.07, d2 - d1);
}

// Toile d'araignée autour de l'impact : q = point - impact (m), R = étendue (m), nr = nombre de
// fissures rayonnantes, sd = graine. Renvoie l'intensité de la fissure ; cell = éclat (secteur,
// anneau) pour les reflets et les trous.
float web(vec2 q, float R, float nr, float sd, out vec2 cell) {
	float r = length(q);
	float a = atan(q.y, q.x) + 3.14159265;
	float sec = a / 6.2831853 * nr;
	float i0 = floor(sec);
	float aw = fwidth(r) * 1.2 + 1e-4;
	float cr = 0.0;
	float lo = -1.0;          // angle du rayon juste avant (pour l'identifiant de l'éclat)
	float ia = i0;
	for (int k = -1; k <= 1; k++) {
		float ii = i0 + float(k);
		float im = mod(ii, nr);
		float th = (ii + 0.15 + 0.7 * h1(im + sd)) / nr * 6.2831853;
		th += sin(r * 23.0 + im * 1.7 + sd) * 0.025;
		float len = R * (0.4 + 0.6 * h1(im * 3.1 + sd * 1.3));
		float da = a - th;
		float dp = r * abs(sin(da));
		float wl = mix(0.0045, 0.0016, clamp(r / max(len, 1e-3), 0.0, 1.0));
		if (cos(da) > 0.0 && r < len) {
			cr = max(cr, 1.0 - smoothstep(wl, wl + aw, dp));
		}
		if (da >= 0.0) {
			ia = im;
		}
	}
	// Cercles brisés : rayon tremblé par secteur, certains morceaux manquent.
	float ring = 0.0;
	float rk = 0.0;
	for (int k = 1; k <= 5; k++) {
		float fk = float(k);
		float rr = R * pow(fk / 5.5, 1.45) * (0.85 + 0.3 * h1(ia * 7.3 + fk * 3.1 + sd));
		if (r > rr) {
			rk = fk;
		}
		if (h1(ia * 5.1 + fk * 1.9 + sd) < 0.72) {
			ring = max(ring, 1.0 - smoothstep(0.0014, 0.0014 + aw, abs(r - rr)));
		}
	}
	cell = vec2(ia, rk);
	cr = max(cr, ring * step(r, R));
	// Cœur écrasé : verre blanchi par une multitude d'éclats.
	float core = 1.0 - smoothstep(R * 0.05, R * 0.14 + 0.01, r);
	return max(cr, core * (0.55 + 0.45 * vor_e(q * 180.0)));
}

// Habitacle vu au travers (gIn et gCab du jeu web, cotes réelles : les modèles sont agrandis de 1,38). Distance à la pièce la
// plus proche : sièges et appuis-tête, banquette, planche de bord, pilote. x est plié : deux sièges pour le prix d'un.
// cq : rang du pilote, hauteur de tête, ceinture de caisse, arrière ; cw : demi-largeur, avant, place du pilote (1 à gauche).
// mt : matière touchée (0 garniture, 1 combinaison, 2 casque). Teintes plus claires que sur le web : le rendu de Godot, plus
// contrasté, écrase les tons sombres.
const float SC = 1.38;

float bx(vec3 p, vec3 b, float r) {
	p = abs(p) - b + r;
	return length(max(p, vec3(0.0))) + min(max(p.x, max(p.y, p.z)), 0.0) - r;
}

float seat(vec3 q, float w) {
	return min(bx(q + vec3(0.0, 0.44, 0.0), vec3(w, 0.31, 0.06), 0.055), bx(q + vec3(0.0, 0.02, 0.0), vec3(0.13, 0.085, 0.045), 0.04));
}

float inside(vec3 p, vec4 cq, vec3 cw, out float mt) {
	float x0 = cw.x * 0.47;
	float h = p.y - cq.y;
	float ln = (h + 0.8) * 0.24;          // dossiers inclinés
	float b2 = p.z - cq.x + 0.86;
	float d = min(seat(vec3(abs(p.x) - x0, h, p.z - cq.x + ln), 0.23), bx(vec3(abs(p.x) - x0, h + 0.8, p.z - cq.x - 0.24), vec3(0.23, 0.08, 0.25), 0.06));
	if (cq.x - cq.w > 1.05) {
		if (cw.x > 1.0) {
			b2 += 0.9 * clamp(floor(0.5 - b2 / 0.9), 0.0, floor((cq.x - cq.w - 1.1) / 0.9));   // car : une rangée tous les 90 cm
		}
		d = min(d, min(bx(vec3(p.x, h + 0.46, b2 + ln), vec3(cw.x * 0.8, 0.29, 0.07), 0.06), bx(vec3(abs(p.x) - x0, h + 0.03, b2 + ln), vec3(0.12, 0.08, 0.045), 0.04)));
	}
	d = min(d, bx(p - vec3(0.0, cq.z - 0.1, cw.y - 0.36), vec3(cw.x * 0.88, 0.1, 0.22), 0.07));
	// Pilote : casque à mentonnière avancée, buste aux épaules tombantes, bras pliés au coude, col.
	vec3 q = vec3(p.x - cw.z * x0, h - 0.02, p.z - cq.x - 0.12);
	float c = length(q - vec3(0.0, 0.0, 0.026 * clamp(-q.y * 11.0, 0.0, 1.0))) - 0.133;
	vec3 a = vec3(abs(q.x) - 0.2, q.y + 0.47 - 0.55 * abs(q.z - 0.1), q.z - 0.12);
	a.z -= clamp(a.z, -0.25, 0.25);
	float b = min(bx(q + vec3(0.0, 0.46 - 0.3 * abs(q.x), 0.06 + ln), vec3(0.2, 0.28, 0.13), 0.11), (length(a) - 0.054) * 0.87);
	b = min(b, max(length(q.xz + vec2(0.0, 0.045)) - 0.088, abs(q.y + 0.15) - 0.07));
	mt = c < min(b, d) ? 2.0 : (b < d ? 1.0 : 0.0);
	return min(d, min(b, c));
}

// Couleur du pilote, au point touché seulement (gPl du jeu web) : q depuis le centre du casque, w : un pixel, m : 1 combinaison,
// 2 casque. Visière, motif (CarPilot.MOTIFS) et reflet du casque ; col, épaulettes, liseré des manches, harnais, gants.
float edg(float x, float to, float w) {
	return smoothstep(-w, w, to - x);
}

vec3 pilot(vec3 q, float m, float w) {
	vec3 s = crew[0].rgb;
	vec3 a = crew[2].rgb;
	float x = abs(q.x);
	if (m > 1.5) {
		vec3 n = normalize(q);
		float t = crew[1].w;
		float v = edg(-0.04, q.y, w) * edg(0.045, q.z, w);
		float k = mod(floor(atan(n.y, n.z) * 2.228 + 7.0), 2.0);
		float j = 0.0;
		if (t > 4.5) {
			j = k;
		} else if (t > 3.5) {
			j = edg(q.y, -0.02 - 0.02 * step(0.0, q.z), w);
		} else if (t > 2.5) {
			j = abs(k - mod(floor((x + 0.013) * 31.0), 2.0)) * edg(x, 0.083, w);
		} else if (t > 1.5) {
			j = edg(abs(x - 0.035), 0.016, w);
		} else if (t > 0.5) {
			j = edg(x, 0.051, w);
		}
		s = mix(crew[1].rgb, a, j);
		s = mix(s, a, v * edg(q.y, 0.05, w));
		s = mix(s, vec3(0.02) + 0.16 * smoothstep(-0.01, 0.04, q.y), v * edg(q.y, 0.03, w));
		return s + 0.4 * pow(max(dot(n, vec3(0.0, 0.78, 0.62)), 0.0), 20.0);
	}
	s = mix(s, a, max(edg(-0.14, q.y, w) * edg(x, 0.095, w), edg(-0.305, q.y, w) * edg(q.y, -0.24, w)));
	s = mix(s, a, edg(0.235, x, w) * step(q.z, 0.3) * step(q.x * v_ray.x, -0.05 * length(v_ray)));
	s = mix(s, vec3(0.045), edg(abs(x - 0.12 - 0.12 * min(q.y + 0.2, 0.0)), 0.022, w) * edg(q.y, -0.15, w) * step(x, 0.16) * step(q.z, 0.16));
	return mix(s, vec3(0.045), edg(0.32, q.z, w));
}

vec3 cabin() {
	vec3 d = normalize(v_ray);
	vec3 o = lpos / SC;
	vec3 P = cab.yzw / SC;
	float zf = cab_z.x / SC;
	vec3 cw = vec3(abs(cab.x) / SC, zf, cab.x < 0.0 ? -1.0 : 1.0);
	vec4 cq = vec4(max(zf - 1.05, P.z + 0.3), min(P.y - 0.15, P.x + 0.4), P.x, P.z);
	vec3 lo = vec3(-cw.x, P.x - 0.62, P.z);
	vec3 hi = vec3(cw.x, P.y + 0.05, zf);
	vec3 t3 = (mix(lo, hi, step(0.0, d)) - o) / (d + vec3(1e-5));
	float tm = max(min(t3.x, min(t3.y, t3.z)), 0.0);
	float t = 0.02;
	float k = 1.0;
	float m = 0.0;
	for (int i = 0; i < 18; i++) {
		if (i >= cab_n) {
			break;
		}
		k = inside(o + d * t, cq, cw, m);
		if (k < 0.008 || t > tm) {
			break;
		}
		t += k;
	}
	if (t < tm && k < 0.03) {
		vec3 p = o + d * t;
		float mu;
		float l = 0.5 + 0.9 * clamp((inside(p + vec3(0.0, 0.06, 0.045), cq, cw, mu) - k) / 0.075, 0.0, 1.0);   // éclairé d'en haut
		l *= mix(0.45, 1.0, smoothstep(P.x - 0.3, P.x + 0.2, p.y));
		vec3 cm = vec3(0.17, 0.165, 0.16);
		if (m > 0.5) {
			cm = pilot(vec3(p.x - cw.z * cw.x * 0.47, p.y - cq.y - 0.02, p.z - cq.x - 0.12), m, 0.002 + 0.0008 * length(v_ray));
		}
		return cm * l;
	}
	// Rien touché : la paroi d'en face et ses vitres (dehors : sol et ciel, assombris derrière), le pavillon ou le plancher.
	vec3 h = o + d * tm;
	vec3 c = vec3(0.065, 0.063, 0.061);
	if (t3.y > tm) {
		float v = smoothstep(P.x + 0.01, P.x + 0.03, h.y) * (1.0 - smoothstep(P.y - 0.05, P.y - 0.03, h.y));
		float av = step(cq.x - 0.12, h.z);
		if (t3.x <= tm) {
			v *= step(cab_z.y / SC, h.z) * smoothstep(0.04, 0.07, abs(h.z - cq.x + 0.12));
			if (h.z < cq.x - 0.12) {
				v *= smoothstep(0.04, 0.07, abs(fract((h.z - cq.x + 0.12) / 0.95) - 0.5) * 1.9);
			}
		} else if (d.z < 0.0) {
			v *= cab_z.z;
		}
		return mix(c, mix(vec3(0.4, 0.4, 0.35), vec3(0.8, 0.86, 0.92), smoothstep(-0.12, 0.06, d.y)) * mix(0.3, 0.86, av), v);
	}
	return c * (d.y > 0.0 ? 1.6 : 0.8);
}

void vertex() {
	int k = int(UV2.x + 0.5);
	v_pa = vec4(float(k % 4), UV2.y, UV);
	v_pn = k % 4 == 3 ? vec4(0.0) : pn[k / 4];
	vec3 v0 = VERTEX;
	lpos = VERTEX + lpos_off;
	fold_vertex(VERTEX, NORMAL, pfold);
	v_dmg = 0.0;
	v_crs = 0.0;
	if (dent_k > 0.5) {
		vec2 dmc = dent_vertex(VERTEX, NORMAL, lpos);
		v_dmg = dmc.x;
		v_crs = dmc.y;
	}
	v_ray = ((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - CAMERA_POSITION_WORLD) * mat3(MODEL_MATRIX);
	// Tôle bosselée juste derrière : la vitre reste devant.
	float gb = min(0.09, length(VERTEX - v0) * 0.6);
	vec4 mv = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec4 cp = PROJECTION_MATRIX * mv;
	if (gb > 0.004) {
		vec4 gp = PROJECTION_MATRIX * (mv + vec4(0.0, 0.0, gb, 0.0));
		cp.z = gp.z / gp.w * cp.w;
	}
	// État 2 : vitre partie entière avec son cadre (hayon).
	POSITION = v_pn.z > 1.5 ? vec4(2.0, 2.0, 2.0, 1.0) : cp;
}

void fragment() {
	float dmg = clamp(v_dmg, 0.0, 1.0);
	float occ = clamp((1.0 - COLOR.r) / 0.6, 0.0, 1.0);
	float edge = v_pa.y;                      // distance au cadre (m)
	vec3 c = g.rgb;
	float b = v_pn.z;
	vec2 p = v_pa.zw;
	bool lam = v_pa.x > 0.5 && v_pa.x < 1.5;
	float al = 0.46;                          // opacité du verre (cache de phare)
	vec3 cb = vec3(0.03);                     // habitacle
	if (v_pa.x < 2.5) {
		al = max(v_pa.x > 1.5 ? 0.7 : 0.14, 0.6 * clamp((g.r - 0.03) * 2.6, 0.0, 1.0));
#ifndef GLASS_XQ
		cb = cabin();
		c = mix(cb, c, al);
#endif
	}
	float brkk = 0.0;
	float hol = 0.0;
	vec2 tilt = vec2(0.0);
	if (b > 0.01) {
		vec2 q = p - v_pn.xy;
		float sd = v_pn.w;
		vec2 cell;
		float cr;
		float shat = smoothstep(0.84, 0.86, b);
		if (lam) {
			// Pare-brise feuilleté : la toile s'étend, puis un trou s'ouvre autour de l'impact.
			float R = mix(0.06, 1.5, smoothstep(0.0, 0.8, b));
			cr = web(q, R, 15.0, sd, cell);
			// Éclats qui reflètent chacun de travers.
			float fr = step(length(q), R) * smoothstep(0.1, 0.5, b);
			tilt = (vec2(h1(cell.x * 3.7 + cell.y * 11.3 + sd), h1(cell.x * 5.9 + cell.y * 2.1 + sd * 1.3)) - 0.5) * 0.2 * fr;
			float hp = shat * (1.0 - cell.y / mix(3.0, 7.5, smoothstep(0.85, 1.0, b)));
			hol = step(h1(cell.x * 1.3 + cell.y * 9.7 + sd * 0.7) * 0.8 + 0.1, hp) * step(0.03, edge);
		} else {
			// Verre trempé : petite étoile, puis la vitre éclate ; restes de verre émietté, blanchi, le long du cadre.
			cr = web(q, mix(0.04, 0.34, smoothstep(0.0, 0.8, b)), 9.0, sd, cell) * (1.0 - shat);
			float n = vn3(vec3(p * vec2(17.0, 13.0), sd));
			float rim = 0.008 + 0.085 * n * n + 0.02 * vn3(vec3(p * 60.0, sd));
			hol = shat * step(rim, edge);
			cr = max(cr, shat * (1.0 - hol) * (0.45 + 0.55 * vor_e(p * 70.0)));
		}
		vec3 gc = mix(c, vec3(0.78, 0.8, 0.82), cr * 0.85);
		gc = mix(gc, vec3(0.6, 0.62, 0.64), lam ? b * 0.16 : 0.0);
		al = max(al, lam ? b * 0.3 : 0.0);
		c = hol > 0.5 ? cb : gc;
		brkk = max(cr * 0.8, hol);
	}
	float yl = l2.x;
	float yh = l2.y;
	float dn = vn3(lpos * vec3(3.0, 7.0, 3.0)) * 0.6 + vn3(lpos * 13.0) * 0.4;
	float low = 1.0 - smoothstep(yl, yl + (yh - yl) * 1.35, lpos.y);
	float gd = clamp(dirt * (low * 1.5 + 0.22) * (0.5 + 0.9 * dn) - 0.12, 0.0, 1.0) * 0.4;
	if (hq && dirt > 0.05) {
		float lv = 1.0 - smoothstep(yl, yl + (yh - yl) * (0.45 + dirt * 2.0), lpos.y);
		float sp = smoothstep(0.56, 0.63, vn3(lpos * vec3(11.0, 17.0, 11.0)) * 0.7 + vn3(lpos * 37.0) * 0.45);
		float dr = smoothstep(0.62, 0.7, vn3(lpos * vec3(28.0, 2.2, 28.0))) * step(lpos.y, yl + (yh - yl) * 1.1);
		gd = max(gd, clamp(dirt * 1.9 - 0.1, 0.0, 1.0) * max(sp, dr * 0.8) * lv * 0.65);
	}
	gd *= 1.0 - hol;
	c = mix(c, vec3(0.3, 0.23, 0.15), gd * 0.9);
	c = mix(c, vec3(0.3, 0.28, 0.26), dmg * 0.3 * (1.0 - hol));
	if (dot(tilt, tilt) > 0.0) {
		NORMAL = normalize(NORMAL + vec3(tilt, 0.0));
	}
	float dl = 1.0 - occ * 0.3;
	ALBEDO = c * mix(vec3(1.0), vec3(0.0232, 0.0185, 0.016), burn) * dl;
	AO = clamp((1.0 - occ * 0.85) / dl, 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.0;
	METALLIC = mix(metal, 0.0, max(max(gd, hol), brkk));
#ifndef GLASS_XQ
	METALLIC *= al;                           // l'habitacle vu au travers n'est pas du verre
#endif
	ROUGHNESS = mix(mix(g.w, 0.85, brkk), 0.95, gd);
	SPECULAR = 0.8 * (1.0 - hol);          // le vitrage renvoie le ciel plus nettement que la peinture
	if (env_k > 0.0) {
		// Faux reflets (rendu sans sonde) : la vitre sombre reflète le ciel, de plus en plus en rasant ;
		// moins quand elle est brisée, sale ou brûlée.
		float gl = (1.0 - hol) * (1.0 - gd * 1.5) * (1.0 - brkk * 0.6) * (1.0 - burn);
		vec3 rc = car_env(NORMAL, VIEW, INV_VIEW_MATRIX, mix(g.w, 0.85, brkk) * 3.0);
		EMISSION = df_out(rc * car_fresnel(NORMAL, VIEW, 0.08) * ENV_GAIN * clamp(gl, 0.0, 1.0) * env_k);
	}
#ifdef GLASS_XQ
	// Mélange prémultiplié : le verre voile le fond selon son opacité, les reflets s'y ajoutent sans pâlir avec elle.
	float fr = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	ALPHA = clamp(mix(al, max(0.7, al + 0.2), fr) + brkk * 0.45 + gd * 0.4, 0.0, 1.0) * (1.0 - hol);
	ALBEDO *= ALPHA;
#endif
}
