// Déformations de la carrosserie calculées par la carte graphique (voir car_damage.gd) :
// - bosses (24 au plus, fusionnées au-delà) : creux à fond presque plat, flanc raide, contour
//   irrégulier, plus large dans le sens de la tôle touchée, bourrelet au bord, plis en V le long
//   du flanc (bruit en crêtes, dans le sens du choc) ;
// - zones de déformation avant et arrière : la caisse raccourcit, le capot (ou le coffre) se plie
//   en toit et se plisse en travers, les ailes gonflent et se froissent, le bout est déchiqueté ;
// - toit écrasé (tonneaux) : il descend, les montants plient, il peut partir de côté ;
// - caisse vrillée et châssis fléchi (bend) : la caisse se tord, s'affaisse au milieu ou du côté
//   du choc, le nez et la queue piquent.
// Tout est exprimé dans le repère du véhicule, à partir de la position d'origine du sommet (p),
// si bien que les panneaux qui pendent et les débris gardent leurs bosses. Le déplacement ne
// dépend que de la position, jamais de la normale : les sommets doublés par une arête vive du
// modèle bougent ensemble et la tôle ne s'ouvre pas. La normale est recalculée par différences
// finies (deux évaluations de plus), seulement là où la tôle a bougé.
// Les plis (bruit en crêtes) ne sont calculés que si le shader définit DENT_WRINKLES : les pièces
// à maillage grossier (poignées, calandre) suivent la forme d'ensemble sans eux.
// Le processeur n'a rien à recalculer : un choc ne fait qu'ajouter ou creuser une bosse.

uniform vec4 dent_c[24];                               // centre (m), w = rayon (m)
uniform vec4 dent_v[24];                               // poussée (m), w = graine des plis
uniform int dent_n = 0;
uniform vec4 crush = vec4(0.0);                        // recul de l'avant, de l'arrière, toit écrasé (m), vrille (rad)
uniform vec4 crush_g = vec4(1.0, -1.0, 0.9, 2.5);      // z de début des zones avant et arrière, y de la ceinture, demi-longueur
uniform vec4 crush_h = vec4(1.4, 0.9, -1.0, 1.0);      // y du toit, demi-largeur, z arrière et avant de l'habitacle
uniform float frame_y = -10.0; // dessus du châssis : au-dessous, un choc de côté enfonce moins que la tôle
uniform float roof_front = 100.0; // traverse du pare-brise, hors caisse par défaut
uniform float roof_x = 0.0;                            // toit parti de côté (m)
uniform vec3 dent_lim = vec3(0.5, 0.5, 1.2);           // déplacement maximal (m)
uniform vec4 bend = vec4(0.0);                         // châssis : creux au milieu (m), banane latérale (m), nez qui pique (m), queue qui pique (m)
uniform vec3 dent_wr = vec3(4.0, 1.0, 0.0);            // plis : fréquence (1/m), force (0 : aucun), second niveau (0 ou 1)

varying float v_dmg;    // tôle abîmée (0 à 1,5) : rayures, écaillage
varying float v_crs;    // plis fins (carte de normales)

// Bruit de valeur sans sinus (même résultat sur toutes les cartes graphiques).
float dh(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float dn(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(dh(i), dh(i + vec3(1.0, 0.0, 0.0)), f.x), mix(dh(i + vec3(0.0, 1.0, 0.0)), dh(i + vec3(1.0, 1.0, 0.0)), f.x), f.y),
		mix(mix(dh(i + vec3(0.0, 0.0, 1.0)), dh(i + vec3(1.0, 0.0, 1.0)), f.x), mix(dh(i + vec3(0.0, 1.0, 1.0)), dh(i + vec3(1.0, 1.0, 1.0)), f.x), f.y), f.z);
}

// Crêtes : 1 sur l'arête (pli vif), 0 au creux.
float dr(vec3 p) {
	return 1.0 - abs(2.0 * dn(p) - 1.0);
}

vec3 dent_disp(vec3 p, inout float dm, inout float cr) {
	vec3 d = vec3(0.0);
	// En tonneau, réserver les bosses locales du dessus au pavillon. La baie suit le cadre.
	// Le verre et sa coque doivent suivre le même déplacement linéaire entre les montants.
	float pane = crush.z > 0.0 ? smoothstep(roof_front - 0.32, roof_front, p.z) : 0.0;
	float panel = crush.z > 0.0 ? smoothstep(0.76, 1.0, (p.y - crush_g.z) / max(0.1, crush_h.x - crush_g.z)) * (1.0 - pane) : 1.0;
	for (int i = 0; i < dent_n; i++) {
		vec4 c = dent_c[i];
		vec4 v = dent_v[i];
		vec3 q = p - c.xyz;
		float a = length(v.xyz);
		vec3 vn = v.xyz / max(a, 1e-4);
		vec3 an = abs(vn);
		float R = c.w;
		float sw = smoothstep(0.2, 0.7, an.x);          // poussée en travers : choc de côté (même formule dans car_damage.gd)
		float sz = smoothstep(0.5, 0.85, an.z);         // poussée dans le sens de la caisse : choc de face ou d'arrière
		q.y *= mix(1.35, 0.9, sw);                      // bosses plus larges que hautes (pare-chocs) ; de côté, l'habitacle suit
		q.x *= mix(1.0, mix(0.72, 0.5, smoothstep(0.6, 1.2, R)), an.z);   // de face ou d'arrière : large en travers, toute la largeur pour un gros choc
		q.z *= mix(1.0, mix(0.72, 0.36, smoothstep(0.5, 1.1, R)), sw);   // de côté : long dans le sens de la caisse, toute la longueur du flanc pour un gros choc
		float r2 = dot(q, q);
		if (r2 > R * R * 2.9) {
			continue;
		}
		float r = sqrt(r2);
		vec3 u = q / max(r, 1e-4);
		// Contour irrégulier : le rayon varie de ±25 % selon la direction (même formule dans car_damage.gd).
		float lob = 1.0 + 0.17 * sin(dot(u, vec3(2.9, 1.7, 3.3)) * 2.2 + v.w) + 0.1 * sin(dot(u, vec3(-1.3, 3.1, 2.1)) * 2.9 + v.w * 1.7);
		float s = r / (R * lob);
		// Creux à fond presque plat : plateau jusqu'à la moitié du rayon, flanc raide ensuite. Un grand choc de
		// côté (R > 0,5 m) devient une cloche allongée, comme dans le jeu HTML : le flanc s'enfonce sur toute sa
		// longueur (portières, ailes avant et arrière), le plus au point d'impact, de moins en moins vers les bouts ;
		// un grand choc de face ou d'arrière, une cloche large : toute la face s'enfonce.
		float f = 1.0 - smoothstep(0.58, 0.95, s);          // bord net : flanc raide
		f = mix(f, pow(1.0 - min(s, 1.0), 1.5), max(sw, sz) * smoothstep(0.45, 1.0, R) * 0.4);
		float ring = f * (1.0 - f) * 4.0;
		float rim = smoothstep(0.8, 1.0, s) * (1.0 - smoothstep(1.0, 1.5, s));   // tôle tendue qui bombe autour du creux
		float wr = 0.0;
#ifdef DENT_WRINKLES
		if (dent_wr.y > 0.0 && ring > 0.01) {
			// Plis en V le long du flanc, dans le sens du choc (chevrons dont la pointe regarde le point d'impact,
			// comme sur un capot qui s'est plié) : crêtes vives en triangle, plus un peu de désordre.
			vec3 qq = q * dent_wr.x + v.w;
			vec3 up = abs(vn.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
			vec3 tl = normalize(cross(vn, up));
			vec3 th = cross(tl, vn);
			float ph = (dot(q, th) + abs(dot(q, tl)) * 0.9) * dent_wr.x * 0.62 + v.w;
			float chev = 1.0 - abs(2.0 * fract(ph) - 1.0);
			wr = (chev - 0.5) * 0.95 + (dr(qq) - 0.5) * 0.3;
			if (dent_wr.z > 0.5) {
				wr += (dr(qq * 2.3 + 3.7) - 0.5) * 0.4;
			}
			wr *= dent_wr.y;
			// Le fond n'est pas parfaitement plat non plus.
			// Fond froissé : le creux n'est pas lisse, ses plis restent vifs.
			wr += ((dn(qq * 0.6 + 9.0) - 0.5) * 0.35 + (dr(qq * 1.9 + 9.0) - 0.5) * 0.45) * dent_wr.y * f * (1.0 - ring);
		}
#endif
		vec3 local_dent = v.xyz * f + vn * (min(a, 0.3) * (0.7 * wr * (ring + 0.25 * f) - rim * (0.18 + 0.1 * dn(u * 5.0 + v.w))));
		// Sous le plancher, le châssis cède moins que la tôle : il ne recule qu'au gros choc, assez pour que le bas de
		// caisse ne le traverse pas ; tenu aux essieux, il plie au point d'impact (même formule dans car_damage.gd).
		float lo = 1.0;
		float depth = a * f;
		if (sw > 0.0 && p.y < frame_y + 0.25) {
			float e = crush_h.y + sign(v.x) * p.x;
			lo = mix(1.0, depth > 1e-3 ? min(1.0, max(depth - max(e - 0.1, 0.0), 0.45 * max(depth - 0.1, 0.0)) / depth) * (1.0 - 0.8 * smoothstep(0.2, 0.8, abs(p.z - c.z) / crush_g.w)) : 0.0, sw * (1.0 - smoothstep(frame_y, frame_y + 0.25, p.y)));
		}
		d += lo * local_dent * (vn.y < -0.9 ? panel : 1.0);
		// Même un petit creux écaille le vernis (rayures dès 2 cm) : sinon un choc léger ne se lit pas.
		// Sur une grande cloche de côté, la peinture n'est abîmée qu'autour du point d'impact.
		float sp = s * (1.0 + 0.5 * max(sw, sz) * smoothstep(0.45, 1.0, R));
		// Petite bosse de flanc (une ou deux sections, _flank_r) : peinture moins usée, sans rouille.
		float kd = 3.2 * (1.0 - 0.35 * sw * (1.0 - smoothstep(0.5, 1.0, R)));
		dm += (a + 0.04 * (1.0 - exp(-a * 40.0))) * (1.0 - smoothstep(0.5, 1.25, sp)) * kd;
		cr += a * (ring * 5.0 + f * 2.5);
	}
	// Zones de déformation : la tôle se tasse vers le centre, le dessus se plie en toit.
	float hl = crush_g.w;
	if (crush.x > 0.0 && p.z > crush_g.x) {
		float k = crush.x;
		float rg = dn(vec3(p.x * 2.4, p.y * 2.4, 1.7)) - 0.5;
		float t = clamp((p.z - crush_g.x) / (hl - crush_g.x), 0.0, 1.0);
		float tt = clamp(t * (1.0 + 0.3 * rg), 0.0, 1.0);         // le front de la zone avance de façon irrégulière
		float fold = (1.0 - abs(2.0 * tt - 0.9) / 1.1) * smoothstep(0.0, 0.12, tt);
		float top = smoothstep(crush_g.z - 0.2, crush_g.z + 0.02, p.y);
		float sd = smoothstep(crush_h.y * 0.55, crush_h.y * 0.92, abs(p.x));
		d.z -= k * t * (1.0 + 0.16 * rg);                        // bout déchiqueté
		d.y += k * 0.45 * fold * top * (0.8 + 0.5 * (dn(vec3(p.x * 2.2, 3.3, 0.7)) - 0.5));
		d.x += sign(p.x) * k * 0.28 * sin(3.1416 * tt) * sd * (0.6 + 0.9 * dn(vec3(tt * 5.0, p.y * 4.0, 2.2)));
#ifdef DENT_WRINKLES
		if (dent_wr.y > 0.0) {
			// Plis en travers du capot (arêtes tous les 30 cm environ) et froissement de la tôle.
			float pl = abs(fract(tt * 3.2 + 0.35 * rg + p.x * 0.4) - 0.5) * 2.0;
			d.y += k * 0.16 * (pl - 0.5) * fold * top * dent_wr.y;
			d.z += k * 0.05 * (pl - 0.5) * fold * dent_wr.y;
			vec3 qc = vec3(p.x, p.y, tt * 3.0) * dent_wr.x * 0.9;
			d.z += k * 0.07 * (dr(qc + 4.0) - 0.5) * sin(3.1416 * tt) * dent_wr.y;
			d.y += k * 0.04 * (dr(qc * 1.9 + 8.0) - 0.5) * sin(3.1416 * tt) * dent_wr.y * dent_wr.z;
		}
#endif
		dm += k * t * 1.5;
		cr += k * sin(3.1416 * tt) * 4.0;
	}
	if (crush.y > 0.0 && p.z < crush_g.y) {
		float k = crush.y;
		float rg = dn(vec3(p.x * 2.4, p.y * 2.4, 5.9)) - 0.5;
		float t = clamp((crush_g.y - p.z) / (hl + crush_g.y), 0.0, 1.0);
		float tt = clamp(t * (1.0 + 0.3 * rg), 0.0, 1.0);
		float fold = (1.0 - abs(2.0 * tt - 0.9) / 1.1) * smoothstep(0.0, 0.12, tt);
		float top = smoothstep(crush_g.z - 0.2, crush_g.z + 0.02, p.y);
		float sd = smoothstep(crush_h.y * 0.55, crush_h.y * 0.92, abs(p.x));
		d.z += k * t * (1.0 + 0.16 * rg);
		d.y += k * 0.4 * fold * top * (0.8 + 0.5 * (dn(vec3(p.x * 2.2, 7.3, 4.1)) - 0.5));
		d.x += sign(p.x) * k * 0.26 * sin(3.1416 * tt) * sd * (0.6 + 0.9 * dn(vec3(tt * 5.0, p.y * 4.0, 8.2)));
#ifdef DENT_WRINKLES
		if (dent_wr.y > 0.0) {
			float pl = abs(fract(tt * 3.2 + 0.35 * rg + p.x * 0.4 + 0.5) - 0.5) * 2.0;
			d.y += k * 0.16 * (pl - 0.5) * fold * top * dent_wr.y;
			d.z -= k * 0.05 * (pl - 0.5) * fold * dent_wr.y;
			vec3 qc = vec3(p.x, p.y, tt * 3.0) * dent_wr.x * 0.9;
			d.z -= k * 0.07 * (dr(qc + 14.0) - 0.5) * sin(3.1416 * tt) * dent_wr.y;
			d.y += k * 0.04 * (dr(qc * 1.9 + 18.0) - 0.5) * sin(3.1416 * tt) * dent_wr.y * dent_wr.z;
		}
#endif
		dm += k * t * 1.5;
		cr += k * sin(3.1416 * tt) * 4.0;
	}
	// Toit écrasé : seulement au-dessus de la ceinture et le long de l'habitacle.
	if (crush.z > 0.0 && p.y > crush_g.z) {
		float k = clamp((p.y - crush_g.z) / max(0.1, crush_h.x - crush_g.z), 0.0, 1.0);
		float zc = smoothstep(crush_h.z - 0.5, crush_h.z + 0.1, p.z) * (1.0 - smoothstep(crush_h.w - 0.1, crush_h.w + 0.5, p.z));
		k *= zc;
		// Le panneau de toit s'affaisse entre les montants : creux au milieu, bords moins enfoncés.
		float mid = 1.0 - smoothstep(0.0, crush_h.y * 0.9, abs(p.x));
		d.y -= crush.z * mix(pow(k, 1.3) + 0.45 * mid * k * k, k, pane);
		d.x += roof_x * k + (1.0 - pane) * sign(p.x) * (1.0 - mid) * crush.z * 0.3 * sin(3.1416 * k) * (0.7 + 0.6 * dn(vec3(p.z * 2.0, 1.1, 6.4)));
#ifdef DENT_WRINKLES
		if (dent_wr.y > 0.0) {
			// Le toit se plisse : arêtes en travers et en long, qui suivent l'écrasement.
			float rw = dr(vec3(p.x * 1.6, p.z * dent_wr.x * 0.8, 2.0)) - 0.5;
			rw += (dr(vec3(p.x * dent_wr.x * 0.9, p.z * 1.3, 5.0)) - 0.5) * 0.6;
			d.y += crush.z * 0.3 * rw * k * dent_wr.y * panel;
		}
#endif
		dm += crush.z * k * 1.2;
		cr += crush.z * k * 3.5;
	}
	// Caisse vrillée : torsion autour de l'axe avant-arrière (angle proportionnel à z).
	if (crush.w != 0.0) {
		float th = crush.w * p.z / hl;
		float yc = crush_g.z;
		d.x -= (p.y - yc) * th;
		d.y += p.x * th;
	}
	// Châssis fléchi : creux ou bosse au milieu, banane vue de dessus, nez et queue qui piquent.
	if (dot(bend, bend) > 0.0) {
		float zn = clamp(p.z / hl, -1.0, 1.0);
		float mid = 1.0 - zn * zn;
		float zp = max(zn, 0.0);
		float zm = max(-zn, 0.0);
		d.y += bend.x * mid - bend.z * zp * zp - bend.w * zm * zm;
		d.x += bend.y * mid;
	}
	return clamp(d, -dent_lim, dent_lim);
}

// À appeler dans vertex() : déplace le sommet (vtx) et recalcule sa normale (nrm).
// p = position d'origine du sommet dans le repère du véhicule. Renvoie (tôle abîmée, plis), à
// recopier dans v_dmg et v_crs (une fonction n'a pas le droit d'écrire un varying).
vec2 dent_vertex(inout vec3 vtx, inout vec3 nrm, vec3 p) {
	float dm = 0.0;
	float cr = 0.0;
	vec3 d = dent_disp(p, dm, cr);
	vec2 res = vec2(clamp(dm, 0.0, 1.5), clamp(cr, 0.0, 1.0));
	if (dot(d, d) < 1e-9) {
		return res;
	}
	vec3 t1 = normalize(cross(nrm, abs(nrm.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
	vec3 t2 = cross(nrm, t1);
	float e = 0.02;
	float x1 = 0.0;
	float x2 = 0.0;
	vec3 d1 = dent_disp(p + t1 * e, x1, x2);
	vec3 d2 = dent_disp(p + t2 * e, x1, x2);
	vec3 nn = cross(t1 * e + d1 - d, t2 * e + d2 - d);
	float l = length(nn);
	if (l > 1e-8) {
		nrm = nn / l;
	}
	vtx += d;
	return res;
}
