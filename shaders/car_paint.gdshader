// Carrosserie : peinture vernie du jeu web (liveryMat et LIV_GLSL, reference/web/index.html
// l. 1134-1209), déformée et abîmée par les chocs.
// Déformations : voir car_dent.gdshaderinc (bosses, zones de déformation, toit, vrille), calculées
// ici à partir de la position d'origine du sommet (lpos) ; lpos_off rend cette position aux
// panneaux qui pendent ; dent_k = 0 pour les pièces rigides (déplacées par car_damage.gd).
// COLOR.rgb = occlusion du modèle (1 - 0,6 occ, tools/dfv_to_glb.py) ; COLOR.a < 1 marque la tôle
// cachée sous un panneau découpé (capot, portes...) : 1 - a = numéro du panneau / 16 (PanelCut) ; -0,25 au bord de
// la zone (elle ne recule jamais), +0,25 là où le panneau ne la couvre pas (visible tant qu'il est en place). Elle est
// sombre (on la voit dans les jeux quand le panneau s'ouvre) et recule quand le panneau tombe
// (pnl[numéro - 1] : poussée, w = 1 quand il est tombé ; w = 2 : la tôle disparaît, trou sur le moteur).
// Dégâts (v_dmg, tôle abîmée autour des bosses) : rayures du vernis (clair), puis plus profondes,
// peinture écaillée qui laisse voir l'apprêt puis le métal nu, rouille légère sur le métal nu ;
// plis fins en carte de normales (v_crs, Medium et plus), relief des éclats (High et plus).
// Masques : assets/textures/damage/car_dmg_m.png (R rayures, G écaillage, B rouille, A coulures)
// et car_dmg_n.png (tôle froissée), plaqués sur 3 axes (dmg_q 1-2) ou sur l'axe principal (Low).
// Suie autour du moteur (soot, eng), boue (dirt, éclaboussures et coulures en qualité HQ),
// paillettes du vernis (HQ), ombre en bas de caisse et dans les passages de roue (carAO),
// faces arrière sombres. burn noircit l'épave (couleur multipliée vers BURNC), glow la fait rougeoyer.
// Mode Fury (rust_amount = 1) : rouille, coulures et peinture de guerre du jeu web
// (war_style 1 bande sur le dessus, 2 rayures en biais sur les flancs, couleur war_color).
// Décorations du garage (liv_t 1 double bande, 2 bande centrale, 3 bande latérale,
// 4 deux tons, 5 damier ; couleurs liv_c2 et liv_c3), numéro sur les portières (num, lu dans
// l'image des chiffres digits) et skin dessiné sur les flancs (skin_tex, voir livery_art.gd).
// Neige sur le toit, le capot et le coffre en Alaska : car_snow.gdshaderinc.
// tint (par instance, linéaire, a = 1) remplace la couleur : caisson beige des camions.
// Finitions (Shop.FINISHES, posées par Livery.finish) : métal, rugosité, vernis et sa rugosité,
// paillettes (flake, HQ), second ton à l'angle rasant (fin_shift, tone2, HQ : nacre, candy, caméléon),
// faux reflets (env_fin). Le caisson garde la finition Vernie (Patinée en Fury) : cargo_fin.
shader_type spatial;
render_mode cull_disabled;

#define DENT_WRINKLES
#include "res://shaders/car_dent.gdshaderinc"
#include "res://shaders/car_snow.gdshaderinc"
#include "res://shaders/car_env.gdshaderinc"
#include "res://shaders/cockpit_window.gdshaderinc"
// Tôle peinte des montants et des cadres de porte aperçue du siège (vue cockpit) : à la teinte de la garniture.
uniform vec3 ck_tint : source_color = vec3(0.1);
uniform vec3 ck_front = vec3(-1e4, 0.0, 0.0);   // limite avant de l'habitacle : z en bas du pare-brise, recul par mètre, y du bas
uniform float ck_belt = 1e4;

uniform vec3 paint_color : source_color = vec3(0.5, 0.03, 0.02);
uniform float paint_metallic = 0.35;
uniform float paint_roughness = 0.38;
uniform float expo = 1.0;                    // exposition de la peinture : sous 1, le capot ne vire plus au crème sous le soleil
uniform float clearcoat_amount = 0.85;
uniform float coat_rough = 0.12;                // rugosité du vernis
uniform float flake = 0.14;                     // paillettes (HQ) : force du bruit de normale
uniform vec2 fin_shift = vec2(0.0, 1.0);        // second ton (HQ) : quantité, exposant de l'angle rasant
uniform vec3 tone2 : source_color = vec3(0.0);
uniform vec2 env_fin = vec2(1.0, 0.38);         // faux reflets : force du reflet du vernis, rugosité du flou
uniform vec4 cargo_fin = vec4(0.0, 0.45, 1.0, 0.0); // caisson : métal, rugosité, vernis, paillettes
uniform float uni = 1.0;                        // teinte des unies (0,66) : gardée quand leur part de métal est passée au vernis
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
instance uniform float dent_k = 1.0;         // + 4 : tôle de structure d'une coque modelée (demi-bloc, feuillures, doublures) : couleur caisse des deux côtés, sans décor
instance uniform vec4 pfold = vec4(0.0);     // panneau plié (capot, coffre) : z du pli (repère du panneau, < 0 pour le coffre), angle, distance du second pli, son angle
// Panneaux et pièces peintes réunis en un seul dessin (CarLot) : UV2.y = rang + 1 (0 : maillage seul) ; 5 vecteurs par
// pièce : 3 lignes de sa matrice dans le repère de la caisse, lpos_off et dent_k (+ 2 si la pièce projette son ombre), pfold.
uniform vec4 lp[160];
instance uniform float ombre = 0.0;          // 1 : passe d'ombre d'un lot, seulement les pièces qui projettent la leur
uniform sampler2D dmg_m : filter_linear_mipmap, repeat_enable;
uniform sampler2D dmg_n : filter_linear_mipmap, repeat_enable;   // RG pente, B relief (tools/gen_car_crumple.py)
uniform bool wear_on = true;
uniform int dmg_q = 1;                       // 0 Low, 1 Medium, 2 High et plus
uniform vec4 pnl[12];
uniform vec3 primer : source_color = vec3(0.4, 0.4, 0.38);
uniform float soot = 0.0;                    // suie autour du moteur (0 à 1)
uniform vec3 eng = vec3(0.0, 0.9, 1.8);
uniform float dirt = 0.0;                    // boue sur la carrosserie (0 à 1)
uniform float grime = 0.0;                   // salissure de route en bas de caisse, en partie (Livery.apply)
uniform vec3 dirt_col = vec3(0.3, 0.23, 0.15);   // couleur de cette salissure (Alaska : neige collée, voir car.gd)
uniform vec4 arch = vec4(0.0);               // demi-voie, rayon de roue, essieu avant, essieu arrière
uniform bool hq = false;                     // qualité HQ : paillettes et éclaboussures de boue
instance uniform vec4 tint = vec4(0.0);

varying vec3 lpos;
varying vec3 lnrm;
varying flat int v_li;           // pièce d'un lot : rang de son premier vecteur dans lp (< 0 : maillage seul)
varying float v_cov;
varying float v_hole;                        // 1 : tôle sous un capot ouvert ou parti (trou sur le compartiment moteur) ; -1 : tôle de structure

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

// Fait basculer ce qui est au-delà d'un pli (en travers, à la hauteur de la charnière) de l'angle a vers le haut ;
// sg = sens du panneau depuis sa charnière (+1 capot, -1 coffre). Le pli est un peu arrondi.
void fold_rot(inout vec3 v, inout vec3 n, float zc, float sg, float a, float z0) {
	float w = smoothstep(-0.05, 0.1, (z0 - zc) * sg);
	float an = a * w;
	float c = cos(an);
	float s = sin(an);
	float dz = (v.z - zc) * sg;
	float nz = n.z * sg;
	float vy = v.y * c + dz * s;
	float vz = dz * c - v.y * s;
	float ny = n.y * c + nz * s;
	float nz2 = nz * c - n.y * s;
	v.y = vy;
	v.z = zc + sg * vz;
	n.y = ny;
	n.z = sg * nz2;
}

void vertex() {
	int li = int(UV2.y + 0.5) * 5 - 5;
	v_li = li;
	vec4 l3 = li < 0 ? vec4(lpos_off, dent_k) : lp[li + 3];
	vec4 pf = li < 0 ? pfold : lp[li + 4];
	lpos = VERTEX + l3.xyz;
	v_dmg = 0.0;
	v_crs = 0.0;
	if (pf.y != 0.0 || pf.w != 0.0) {
		// Panneau plié : la tôle d'abord (position d'origine), les bosses et le recul par-dessus.
		float sg = pf.x < 0.0 ? -1.0 : 1.0;
		float z0 = VERTEX.z;
		fold_rot(VERTEX, NORMAL, pf.x + sg * pf.z, sg, pf.w, z0);
		fold_rot(VERTEX, NORMAL, pf.x, sg, pf.y, z0);
	}
	if (mod(l3.w, 2.0) > 0.5) {
		vec2 dmc = dent_vertex(VERTEX, NORMAL, lpos);
		v_dmg = dmc.x;
		v_crs = dmc.y;
	}
	// Tôle de la zone d'un panneau découpé (PanelCut.mark) : code = numéro, - 0,25 au bord de la zone, + 0,25 si le
	// panneau ne la couvre pas (elle se voit tant qu'il est en place). Quand il est tombé, elle recule, sauf le bord.
	float pc = (1.0 - COLOR.a) * 16.0;
	int pid = int(pc + 0.5);
	float cd = pc - float(pid);
	v_cov = 0.0;
	v_hole = l3.w > 3.5 ? -1.0 : 0.0;
	if (pid > 0 && pid <= 12) {
		vec4 pp = pnl[pid - 1];
		bool off = pp.w > 1.5 || dot(pp.xyz, pp.xyz) > 4e-4;   // tombé (12 mm : tôle cachée d'un panneau posé au ras)
		v_cov = off || abs(cd) < 0.12 ? 1.0 : 0.0;
		// w = 1 : la tôle recule ; w = 2 : elle disparaît (capot ouvert ou parti : on voit le moteur).
		if (cd > -0.12 && (off || cd < 0.12)) {
			VERTEX += pp.xyz * min(pp.w, 1.0) * step(pp.w, 1.5);
		}
		v_hole = step(1.5, pp.w);
	}
	lnrm = NORMAL;
	v_snow = vec2(0.0);
	if (df_car_snow > 0.0) {
		vec3 up = li < 0 ? vec3(0.0, 1.0, 0.0) : vec3(lp[li].y, lp[li + 1].y, lp[li + 2].y);
		v_snow = vec2(snow_amount(lpos, (MODEL_MATRIX * vec4(up, 0.0)).xyz), NORMAL.y);
	}
	if (li >= 0) {
		vec4 v1 = vec4(VERTEX, 1.0);
		vec4 r0 = lp[li];
		vec4 r1 = lp[li + 1];
		vec4 r2 = lp[li + 2];
		VERTEX = ombre > 0.5 && mod(l3.w, 4.0) < 1.5 ? vec3(0.0) : vec3(dot(r0, v1), dot(r1, v1), dot(r2, v1));
		NORMAL = vec3(dot(r0.xyz, NORMAL), dot(r1.xyz, NORMAL), dot(r2.xyz, NORMAL));
	}
}

// Masques des dégâts : 3 projections mélangées (w = poids), ou l'axe principal seulement (Low).
vec4 tri(sampler2D t, vec3 q, vec3 w) {
	if (dmg_q == 0) {
		return w.x > w.y && w.x > w.z ? texture(t, q.zy) : (w.y > w.z ? texture(t, q.xz) : texture(t, q.xy));
	}
	return texture(t, q.zy) * w.x + texture(t, q.xz) * w.y + texture(t, q.xy) * w.z;
}

// Tôle froissée (repère du véhicule) : normale dans xyz, relief dans w (0 creux, 1 arête).
// Carte plaquée sur 1 axe (Low), 1 axe à deux échelles (Standard) ou 3 axes + une seconde échelle
// (High et xHigh).
vec4 crumple(vec3 q, vec3 n, vec3 w, float k) {
	vec3 t;
	float h;
	vec3 s;
	bool ax = w.x >= w.y && w.x >= w.z;
	bool ay = !ax && w.y >= w.z;
	if (dmg_q >= 2) {
		vec3 sx = texture(dmg_n, q.zy).rgb;
		vec3 sy = texture(dmg_n, q.xz).rgb;
		vec3 sz = texture(dmg_n, q.xy).rgb;
		t = vec3(0.0, sx.g * 2.0 - 1.0, sx.r * 2.0 - 1.0) * w.x
			+ vec3(sy.r * 2.0 - 1.0, 0.0, sy.g * 2.0 - 1.0) * w.y
			+ vec3(sz.r * 2.0 - 1.0, sz.g * 2.0 - 1.0, 0.0) * w.z;
		h = sx.b * w.x + sy.b * w.y + sz.b * w.z;
	} else if (ax) {
		s = texture(dmg_n, q.zy).rgb;
		t = vec3(0.0, s.g * 2.0 - 1.0, s.r * 2.0 - 1.0);
		h = s.b;
	} else if (ay) {
		s = texture(dmg_n, q.xz).rgb;
		t = vec3(s.r * 2.0 - 1.0, 0.0, s.g * 2.0 - 1.0);
		h = s.b;
	} else {
		s = texture(dmg_n, q.xy).rgb;
		t = vec3(s.r * 2.0 - 1.0, s.g * 2.0 - 1.0, 0.0);
		h = s.b;
	}
	if (dmg_q >= 1) {
		// Plis plus petits, par-dessus (autre échelle, autre sens) : la tôle ne se répète plus.
		vec3 q2 = q.zxy * 2.9 + 0.37;
		vec3 s2 = ax ? texture(dmg_n, q2.xz).rgb : (ay ? texture(dmg_n, q2.yx).rgb : texture(dmg_n, q2.zy).rgb);
		vec3 t2 = ax ? vec3(0.0, s2.g * 2.0 - 1.0, s2.r * 2.0 - 1.0) : (ay ? vec3(s2.r * 2.0 - 1.0, 0.0, s2.g * 2.0 - 1.0) : vec3(s2.r * 2.0 - 1.0, s2.g * 2.0 - 1.0, 0.0));
		t += t2 * 0.55;
		h = mix(h, s2.b, 0.3);
	}
	return vec4(normalize(n + t * k), h);
}

// Bord d'une bande : un pixel de fondu à toute distance (fwidth), sinon il fait des escaliers que le MSAA ne voit pas.
float bnd(float v, float a, float b) {
	float e = clamp(fwidth(v) * 0.75, 0.004, 0.08);
	return smoothstep(a - e, a + e, v) - smoothstep(b - e, b + e, v);
}

// Damier (cases de côté 1) moyenné sur le pixel.
float chk(vec2 p) {
	vec2 w = max(fwidth(p), vec2(0.001));
	vec2 i = 2.0 * (abs(fract((p - 0.5 * w) * 0.5) - 0.5) - abs(fract((p + 0.5 * w) * 0.5) - 0.5)) / w;
	return 0.5 - 0.5 * i.x * i.y;
}

// Un chiffre de l'image digits (10 cases côte à côte) ; q de 0 à 1.
float digit(int d, vec2 q) {
	if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) {
		return 0.0;
	}
	return texture(digits, vec2((float(d) + q.x) / 10.0, 1.0 - q.y)).a;
}

// rr : plaques de rouille du mode Fury (mates, sans vernis ni reflet).
vec3 livery(vec3 c, inout float rr) {
	float ax = abs(lpos.x);
	float y = lpos.y;
	float z = lpos.z;
	float hw = liv_l2.x;
	float yl = liv_l2.y;
	float yh = liv_l2.z;
	vec4 u = liv_u;
	float m1 = 0.0;
	float m2 = 0.0;
	bool stru = v_hole < -0.5;      // tôle de structure : ni bande, ni skin, ni numéro
	int lt = stru ? 0 : liv_t;
	if (lt == 1) {
		m1 = bnd(ax, u.y, u.y + u.z);
		m2 = bnd(ax, u.y - u.w, u.y) + bnd(ax, u.y + u.z, u.y + u.z + u.w);
	} else if (lt == 2) {
		m1 = bnd(ax, -1.0, u.y);
		m2 = bnd(ax, u.y, u.y + u.w);
	} else if (lt == 3) {
		float sd = step(hw * 0.8, ax);
		float y0 = mix(yl, yh, 0.4) + max(0.0, -z) * u.z;
		m1 = bnd(y, y0, y0 + u.y) * sd;
		m2 = bnd(y, y0 + u.y + 0.03, y0 + u.y + 0.03 + u.w) * sd;
	} else if (lt == 4) {
		float yb = mix(yl, yh, u.y);
		m1 = bnd(y, -9.0, yb);
		m2 = bnd(y, yb, yb + u.w);
	} else if (lt == 5) {
		float q = u.y;
		float y0 = mix(yl, yh, 0.35);
		float inb = bnd(y, y0, y0 + 2.0 * q) * step(hw * 0.8, ax);
		float ck = chk(vec2(z, y - y0) / q);
		m1 = inb * ck;
		m2 = inb * (1.0 - ck);
	} else if (lt == 6) {
		m1 = bnd(y, u.y, u.z);      // bande de ceinture tout autour de la caisse (livrée d'origine)
	}
	if (lt >= 3 && lt <= 6) {
		// Bandes définies par la hauteur (bande latérale, liseré du deux tons, damier) : effacées sur les faces presque
		// horizontales (dessus d'un caisson, d'un pare-chocs), où la projection les étirerait sur toute la face.
		float fy = 1.0 - smoothstep(0.9, 0.97, abs(normalize(lnrm).y));
		m2 *= fy;
		if (lt != 4) {
			m1 *= fy;
		}
	}
	if (rust_amount > 0.5) {
		// Fury : plaques de rouille, tôle inégale, coulures, puis peinture de guerre.
		float nn = vnoise(lpos * 2.2) * 0.55 + vnoise(lpos * 5.3 + 3.1) * 0.3 + vnoise(lpos * 13.0) * 0.15;
		float r = smoothstep(0.57, 0.72, nn);
		rr = r;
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
		m1 *= stru ? 0.0 : 1.0 - r * 0.7;
		c = mix(c, war_color, clamp(m1, 0.0, 1.0));
	} else {
		c = mix(c, liv_c2, clamp(m1, 0.0, 1.0));
		c = mix(c, liv_c3, clamp(m2, 0.0, 1.0));
	}
	if (skin_on && !stru) {
		// Dessin du skin sur les flancs, lu dans le bon sens des deux côtés.
		float uu = (skin_dir || lpos.x < 0.0) ? (z - skin_rect.x) / (skin_rect.y - skin_rect.x) : (skin_rect.y - z) / (skin_rect.y - skin_rect.x);
		vec2 q = vec2(uu, 1.0 - (y - skin_rect.z) / (skin_rect.w - skin_rect.z));
		if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
			vec4 sk = texture(skin_tex, q);
			c = mix(c, sk.rgb, sk.a * smoothstep(hw * 0.55, hw * 0.85, ax));
		}
	}
	if (num > 0 && !stru) {
		// Rond crème et numéro noir sur chaque portière : tôle au bord de la largeur de caisse, ou face tournée vers son
		// côté (portière d'une cabine plus étroite que la caisse, comme la dépanneuse tw, que le seul critère de largeur
		// privait de numéro).
		vec3 nn = normalize(lnrm);
		float side = max(step(hw * 0.84, ax), step(0.7, abs(nn.x)) * step(0.0, lpos.x * nn.x) * step(hw * 0.5, ax));
		float sd = side * step(y, yh - 0.015) * step(yl + 0.04, y);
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
	if (ck_cut && ck_window(lpos)) {
		discard;
	}
	if (v_hole > 0.2) {
		discard;
	}
	float dmg = clamp(v_dmg, 0.0, 1.5);
	float occ = clamp((1.0 - COLOR.r) / 0.6, 0.0, 1.0);
	bool cargo = tint.a > 0.5;
	vec3 base = cargo ? tint.rgb : paint_color;
	if (hq && !cargo && fin_shift.x > 0.0) {
		// Second ton de la finition à l'angle rasant : nacre, caméléon, fond profond du candy.
		float nv = clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0);
		base = mix(base, tone2, fin_shift.x * pow(1.0 - nv, fin_shift.y));
	}
	float g_rust = 0.0;
	// Livrée (bandes, deux tons, numéro, skin) sur l'extérieur seulement : l'envers de la tôle garde la couleur de base,
	// comme le web (sinon la bande se voyait sur l'intérieur de la caisse à travers la lunette de p9).
	bool stru = v_hole < -0.5;
	bool face = FRONT_FACING || stru;
	vec3 pc = face ? livery(base, g_rust) : base;
	float p_met = cargo ? cargo_fin.x : paint_metallic;
	float p_rgh = cargo ? cargo_fin.y : paint_roughness;
	float p_cc = cargo ? min(cargo_fin.z, clearcoat_amount) : clearcoat_amount;
	float p_fl = cargo ? cargo_fin.w : flake;
	vec2 p_env = cargo ? vec2(1.0, cargo_fin.y) : env_fin;
	float yl = liv_l2.y;
	float yh = liv_l2.z;
	vec3 w = abs(lnrm);
	w *= w;
	w *= w;
	w /= w.x + w.y + w.z + 1e-4;
	// Masques : R rayures, G écaillage, B rouille et grain, A coulures (environ 0,6 m par motif).
	// (Toujours lus, même en Textures « Simples » : une seule lecture en Low, voir tri().)
	// Tôle intacte et propre : les six lectures n'auraient aucun effet, elles sont sautées.
	bool usee = dmg > 0.0 || v_crs > 0.0 || dirt > 0.047 || soot > 0.0 || !FRONT_FACING;
	vec4 M = vec4(0.0);
	float sr = 0.0;
	if (usee) {
		M = tri(dmg_m, lpos * 1.6, w);
		// Rayures dans le sens du frottement : la même carte étirée de 4 fois à l'horizontale (en long sur les flancs,
		// en travers sur le nez et la queue), comme les traces d'un mur ou d'un rail.
		sr = tri(dmg_m, lpos * vec3(0.4, 1.6, 0.4), w).r;
	}
	// Tôle froissée : normale et relief des plis (arêtes qui perdent la peinture, creux sombres).
	vec3 cn = normalize(lnrm);
	float ch = 0.5;
	float cfl = smoothstep(0.03, 0.4, v_crs);
	if (v_crs > 0.03) {
		vec4 c4 = crumple(lpos * 1.7, cn, w, v_crs * (dmg_q >= 2 ? 1.0 : 0.75));
		cn = c4.xyz;
		ch = c4.w;
	}
	float crest = smoothstep(0.72, 0.9, ch) * cfl;
	float vall = (1.0 - smoothstep(0.18, 0.45, ch)) * cfl;
	// Rayures : les plus profondes apparaissent d'abord ; vernis rayé (clair), puis apprêt et métal.
	float sth = 1.0 - smoothstep(0.02, 0.65, dmg) * 0.9;
	float scr = smoothstep(sth, sth + 0.1, sr) * step(0.015, dmg);
	float sdeep = scr * smoothstep(0.55, 0.95, sr) * smoothstep(0.25, 0.8, dmg);
	// Écaillage : surface couverte proportionnelle aux dégâts (G est uniforme de 0 à 1).
	// Les éclats se concentrent dans les plis (v_crs) et au cœur des bosses ; peu de surface en tout.
	float ca = clamp((dmg - 0.35) * 0.25 + v_crs * 0.08, 0.0, 0.16);
	float cb = clamp((dmg - 0.7) * 0.2 + v_crs * 0.03, 0.0, 0.07);
	float aa = 0.012 + fwidth(M.g);
	float chp = smoothstep(1.0 - ca, 1.0 - ca + aa, M.g) * step(0.001, ca);
	float bare = max(smoothstep(1.0 - cb, 1.0 - cb + aa, M.g) * step(0.001, cb), sdeep * 0.8);
	// Les arêtes des plis perdent la peinture : apprêt, puis métal nu quand la tôle est très abîmée.
	chp = max(chp, crest * 0.8);
	bare = max(bare, crest * smoothstep(0.35, 0.85, dmg) * 0.9);
	vec3 metal = vec3(0.6, 0.6, 0.59) * (0.85 + 0.25 * M.b);
	pc = mix(pc, mix(pc, vec3(0.62, 0.61, 0.6), 0.3), scr * (1.0 - chp));
	pc = mix(pc, primer * (0.85 + 0.25 * M.b), chp);
	pc = mix(pc, metal, bare);
	// Rouille légère sur le métal nu très abîmé.
	float rr = bare * smoothstep(0.75, 0.92, M.b) * smoothstep(0.7, 1.2, dmg);
	pc = mix(pc, mix(vec3(0.3, 0.14, 0.06), vec3(0.45, 0.24, 0.1), M.b), rr * 0.8);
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
		gd = max(gd, clamp(dirt * 1.7 - 0.08, 0.0, 1.0) * smoothstep(0.25, 0.6, M.a) * 0.85);
	}
	// Salissure de route en bas de caisse : un dégradé, sans bruit ni lecture de texture.
	gd = max(gd, grime * (1.0 - smoothstep(yl, yl + (yh - yl) * 0.42, lpos.y)));
	pc = mix(pc, dirt_col, gd * 0.9);
	// Suie autour du moteur en feu (plus dense dans les coulures et les plis).
	float so = soot * (1.0 - smoothstep(0.25, 1.6, distance(lpos, eng))) * (0.6 + 0.4 * M.a + 0.3 * v_crs);
	so = clamp(so * 1.4, 0.0, 1.0);
	pc = mix(pc, vec3(0.012, 0.011, 0.01), so * 0.92);
	// Tôle sous un panneau : nue et sombre (vue dans les jeux, puis quand le panneau est tombé).
	pc = mix(pc, vec3(0.07, 0.066, 0.06), v_cov);
	// Neige posée : mate, par-dessus tout le reste ; ni dans les recoins abrités, ni sous un panneau.
	float sn = 0.0;
	float brn = burn;
	if (df_car_snow > 0.0 && FRONT_FACING) {
		sn = snow_cover(lpos, normalize(lnrm).y, v_snow.x, dmg_q >= 1) * (1.0 - v_cov) * (1.0 - smoothstep(0.35, 0.75, occ));
		pc = mix(pc, SNOW_COL, sn);
		gd = max(gd, sn);
		scr *= 1.0 - sn;
		chp *= 1.0 - sn;
		bare *= 1.0 - sn;
		so *= 1.0 - sn;
		brn *= 1.0 - sn;
	}
	float rgh = p_rgh + dirt * 0.05;      // moitié moins : sous un ciel plus clair dans les reflets, les taches de rugosité se lisaient comme un défaut
	rgh = mix(rgh, 0.55, scr * 0.6) + M.b * 0.08 * dmg;
	rgh = mix(rgh, 0.62, chp);
	rgh = mix(rgh, 0.28 + 0.25 * M.b, bare);
	rgh = mix(rgh, 0.88, max(rr, so));
	float met = mix(p_met, 0.0, chp);
	met = mix(met, 0.45, bare * (1.0 - rr));   // peu métallique : sans reflets (Compatibility), le métal nu virerait au noir
	rgh = mix(rgh, 0.95, gd);
	met = mix(met, 0.0, max(gd, so));
	rgh = mix(rgh, 0.8, v_cov);
	met *= 1.0 - v_cov;
	// Rouille du mode Fury : mate et sans vernis, quelle que soit la finition (Patinée inchangée).
	rgh = mix(rgh, max(rgh, 0.7), g_rust);
	met = mix(met, min(met, 0.3), g_rust);
	// Épave brûlée : ni vernis, ni métal, ni reflet net (le web fait de même).
	rgh = mix(rgh, 0.9, brn);
	met *= 1.0 - brn;
	vec3 n_cc = NORMAL;      // normale du vernis (sans les paillettes, qui sont dessous) : faux reflets
	if (stru) {
		rgh = max(rgh, 0.46);      // peinture sans vernis des tôles intérieures
	}
	float cc = (stru ? 0.3 : 1.0) * p_cc * (1.0 - g_rust) * (1.0 - burn) * (1.0 - gd) * (1.0 - max(scr, chp)) * (1.0 - so) * (1.0 - v_cov) * (1.0 - clamp(v_crs * 0.4, 0.0, 0.5));
	if (!face) {
		// Envers de la tôle (panneaux qui pendent) : sombre et mat, un peu de la couleur de la caisse.
		pc = mix(pc * 0.4, vec3(0.11, 0.105, 0.1), 0.5) * (1.0 + 0.3 * M.b);
		rgh = 0.92;
		met = 0.0;
		cc = 0.0;
	} else {
		if (v_crs > 0.03) {
			// Plis fins de la tôle froissée, à tous les niveaux de qualité (voir crumple()).
			vec3 cm = v_li < 0 ? cn : vec3(dot(lp[v_li].xyz, cn), dot(lp[v_li + 1].xyz, cn), dot(lp[v_li + 2].xyz, cn));
			NORMAL = normalize((VIEW_MATRIX * (MODEL_MATRIX * vec4(cm, 0.0))).xyz);
		}
		if (dmg_q >= 2 && ca > 0.0) {
			// Relief des éclats : épaisseur de la peinture au bord (gradient en espace écran).
			float h = -(chp * 0.6 + bare * 0.4);
			vec3 dpx = dFdx(VERTEX);
			vec3 dpy = dFdy(VERTEX);
			vec3 r1 = cross(dpy, NORMAL);
			vec3 r2 = cross(NORMAL, dpx);
			float det = dot(dpx, r1);
			vec3 gr = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2);
			NORMAL = normalize(abs(det) * NORMAL - gr * 0.6);
		}
		if (dmg_q >= 2 && df_car_snow > 0.0) {
			// Épaisseur de la couche de neige (2 cm) : ses bords accrochent la lumière.
			vec3 sx = dFdx(VERTEX);
			vec3 sy = dFdy(VERTEX);
			vec3 q1 = cross(sy, NORMAL);
			vec3 q2 = cross(NORMAL, sx);
			float sd = dot(sx, q1);
			NORMAL = normalize(abs(sd) * NORMAL - sign(sd) * 0.02 * (dFdx(sn) * q1 + dFdy(sn) * q2));
		}
		n_cc = NORMAL;
		if (hq) {
			// Paillettes du vernis : normale un peu bruitée par cellules de 4 mm.
			// (Atténuées quand une cellule devient plus petite qu'un pixel, faute d'anticrénelage.)
			vec3 fc = floor(lpos * 240.0);
			vec3 fl = vec3(hash3(fc), hash3(fc + 7.1), hash3(fc + 3.7)) - 0.5;
			float fa = clamp(1.6 - length(fwidth(lpos * 240.0)), 0.0, 1.0);
			NORMAL = normalize(NORMAL + fl * p_fl * fa * (1.0 - gd) * (1.0 - max(scr, chp)) * (1.0 - burn));
		}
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
	// Creux : la tôle enfoncée est plus sombre (elle reflète le sol et l'ombre de la caisse), ce qui
	// fait ressortir les bosses même sans reflets (Compatibility).
	float cav = smoothstep(0.05, 0.35, dmg) * (1.0 - v_cov);
	ALBEDO = pc * expo * df_k(cargo ? (cargo_fin.x < 0.1 ? 0.66 : 1.0) : uni) * mix(vec3(1.0), vec3(0.0232, 0.0185, 0.016), brn) * dl * (1.0 - 0.16 * cav);
	ao *= max(0.25, 1.0 - v_crs * 0.2 - vall * 0.45 - v_cov * 0.5 - cav * 0.25);
	AO = clamp(ao * (1.0 - occ * 0.85) / dl, 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.0;
	METALLIC = met;
	ROUGHNESS = clamp(rgh, 0.0, 1.0);
	CLEARCOAT = cc;
	CLEARCOAT_ROUGHNESS = coat_rough;
	float sv = cc * (1.0 - met);
	if (env_k > 0.0) {
		SPECULAR = 0.5 * (1.0 - sv);     // sous le vernis, plus d'interface avec l'air : un seul reflet, net (car_env)
	} else {
		// La sonde de reflets n'éclaire que la couche de base, jamais le vernis : le reflet net du vernis passe par elle.
		ROUGHNESS = clamp(mix(rgh, coat_rough, sv), 0.0, 1.0);
		SPECULAR = 0.5 - 0.08 * sv;      // un peu moins fort en rasant : même mesure que env_fin.x
		CLEARCOAT = cc * met;
	}
	vec3 em = vec3(0.9, 0.28, 0.05) * glow;
	if (env_k > 0.0 && face) {
		// Faux reflets (rendu sans sonde, car_env.gdshaderinc) : le vernis reflète le ciel de plus en plus
		// vers l'incidence rasante, le fond métallique reflète l'arène floue en teinte de la peinture. Ni sur la tôle
		// rayée, écaillée, sale ou brûlée (gl), ni dans l'ombre de la caisse. La finition règle la force
		// du reflet du vernis et son flou (env_fin : net sur le vernis, flou sur la satinée, nul sur la mate) ;
		// les dégâts le floutent comme avant (rgh - p_rgh).
		float gl = (1.0 - gd) * (1.0 - max(scr, chp)) * (1.0 - so) * (1.0 - v_cov) * (1.0 - burn) * (1.0 - g_rust);
		float ra = clamp(ao * (1.0 - occ * 0.85), 0.0, 1.0);
		// Le vernis est lisse au-dessus des paillettes : le reflet suit sa normale (n_cc), sans scintillement.
		// (Au plus le ciel lui-même à l'angle rasant : un vernis ne renvoie jamais plus que ce qu'il reçoit.)
		vec3 f = vec3(min(car_fresnel(n_cc, VIEW, 0.04) * p_env.x, 1.0)) * gl;
		vec3 rf = car_env(n_cc, VIEW, INV_VIEW_MATRIX, clamp(rgh - p_rgh + p_env.y, 0.0, 1.0) * 3.0) * f;
		if (met > 0.05) {
			// Fond métallisé : l'arène floue, dans la teinte de la peinture.
			rf += car_env(n_cc, VIEW, INV_VIEW_MATRIX, 2.0 + clamp(rgh, 0.0, 1.0) * 5.0) * df_in(pc) * met * 0.65 * gl;
		}
		em = car_add(em, rf * ra * env_k);
	}
	EMISSION = em;
	if (ck_cut && dent_k > 0.5 && lpos.y > ck_belt && lpos.z < ck_front.x - max(lpos.y - ck_front.z, 0.0) * ck_front.y
			&& abs(lpos.x) < ck_sd.x + ck_sd.y + (lpos.y < ck_belt + 0.16 ? 0.1 : 0.03)) {
		ALBEDO = ck_tint;
		ROUGHNESS = 0.8;
		METALLIC = 0.0;
		CLEARCOAT = 0.0;
		EMISSION = vec3(0.0);
	}
}
