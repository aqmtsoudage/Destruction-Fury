// Déformations de la carrosserie calculées par la carte graphique (voir car_damage.gd) :
// - bosses (16 au plus, fusionnées au-delà) : creux net à fond plat et flanc raide, bourrelet
//   au bord, plis autour du creux ;
// - zones de déformation avant et arrière : la caisse raccourcit, le capot (ou le coffre) se plie
//   en toit, les ailes gonflent et se froissent ;
// - toit écrasé (tonneaux) : il descend, les montants plient, il peut partir de côté ;
// - caisse vrillée (gros chocs) : torsion autour de l'axe avant-arrière.
// Tout est exprimé dans le repère du véhicule, à partir de la position d'origine du sommet (p),
// si bien que les panneaux qui pendent et les débris gardent leurs bosses. La normale est
// recalculée par différences finies (deux évaluations de plus), seulement là où la tôle a bougé.
// Le processeur n'a rien à recalculer : un choc ne fait qu'ajouter ou creuser une bosse.

uniform vec4 dent_c[16];                               // centre (m), w = rayon (m)
uniform vec4 dent_v[16];                               // poussée (m), w = graine des plis
uniform int dent_n = 0;
uniform vec4 crush = vec4(0.0);                        // recul de l'avant, de l'arrière, toit écrasé (m), vrille (rad)
uniform vec4 crush_g = vec4(1.0, -1.0, 0.9, 2.5);      // z de début des zones avant et arrière, y de la ceinture, demi-longueur
uniform vec4 crush_h = vec4(1.4, 0.9, -1.0, 1.0);      // y du toit, demi-largeur, z arrière et avant de l'habitacle
uniform float roof_x = 0.0;                            // toit parti de côté (m)
uniform vec3 dent_lim = vec3(0.5, 0.5, 1.2);           // déplacement maximal (m)

varying float v_dmg;    // tôle abîmée (0 à 1,5) : rayures, écaillage
varying float v_crs;    // plis fins (carte de normales)

vec3 dent_disp(vec3 p, vec3 n, inout float dm, inout float cr) {
	vec3 d = vec3(0.0);
	for (int i = 0; i < dent_n; i++) {
		vec4 c = dent_c[i];
		vec3 q = p - c.xyz;
		q.y *= 1.35;                                    // bosses plus larges que hautes (pare-chocs)
		float R = c.w;
		float r2 = dot(q, q);
		if (r2 > R * R * 1.69) {
			continue;
		}
		float s = sqrt(r2) / R;
		vec4 v = dent_v[i];
		float a = length(v.xyz);
		// Creux net : fond presque plat, flanc raide (pli au bord du fond et au bord du creux).
		float f = mix(1.0 - smoothstep(0.32, 1.0, s), clamp((1.0 - s) / 0.68, 0.0, 1.0), 0.55);
		float rim = smoothstep(0.8, 1.02, s) * (1.0 - smoothstep(1.02, 1.3, s));
		float ring = f * (1.0 - f) * 4.0;
		float w = sin(q.x * 21.0 + q.z * 17.0 + v.w) * sin(q.y * 26.0 - q.z * 13.0 + v.w * 1.7)
			+ 0.5 * sin((q.x - q.y + q.z) * 39.0 + v.w * 2.3);
		d += v.xyz * f + n * ((w * ring * 0.2 + rim * 0.09) * a);
		dm += a * (1.0 - smoothstep(0.5, 1.25, s)) * 3.2;
		cr += a * (ring * 5.0 + f * 2.5);
	}
	// Zones de déformation : la tôle se tasse vers le centre, le dessus se plie en toit.
	float hl = crush_g.w;
	if (crush.x > 0.0 && p.z > crush_g.x) {
		float t = clamp((p.z - crush_g.x) / (hl - crush_g.x), 0.0, 1.0);
		float k = crush.x;
		float fold = 1.0 - abs(2.0 * t - 0.9) / 1.1;
		float top = smoothstep(crush_g.z - 0.2, crush_g.z + 0.02, p.y);
		float sd = smoothstep(crush_h.y * 0.55, crush_h.y * 0.92, abs(p.x));
		d.z -= k * t;
		d.y += k * 0.45 * fold * top * (0.75 + 0.25 * sin(p.x * 6.0 + 1.3));
		d.x += sign(p.x) * k * 0.28 * sin(3.1416 * t) * sd * (1.0 + 0.6 * sin(t * 11.0 + p.y * 9.0));
		d += n * k * 0.07 * sin(t * 19.0 + p.x * 5.0 + p.y * 7.0) * sin(3.1416 * t);
		dm += k * t * 1.5;
		cr += k * sin(3.1416 * t) * 4.0;
	}
	if (crush.y > 0.0 && p.z < crush_g.y) {
		float t = clamp((crush_g.y - p.z) / (hl + crush_g.y), 0.0, 1.0);
		float k = crush.y;
		float fold = 1.0 - abs(2.0 * t - 0.9) / 1.1;
		float top = smoothstep(crush_g.z - 0.2, crush_g.z + 0.02, p.y);
		float sd = smoothstep(crush_h.y * 0.55, crush_h.y * 0.92, abs(p.x));
		d.z += k * t;
		d.y += k * 0.4 * fold * top * (0.75 + 0.25 * sin(p.x * 5.0 + 0.4));
		d.x += sign(p.x) * k * 0.26 * sin(3.1416 * t) * sd * (1.0 + 0.6 * sin(t * 10.0 + p.y * 8.0));
		d += n * k * 0.07 * sin(t * 17.0 + p.x * 6.0 + p.y * 5.0) * sin(3.1416 * t);
		dm += k * t * 1.5;
		cr += k * sin(3.1416 * t) * 4.0;
	}
	// Toit écrasé : seulement au-dessus de la ceinture et le long de l'habitacle.
	if (crush.z > 0.0 && p.y > crush_g.z) {
		float k = clamp((p.y - crush_g.z) / max(0.1, crush_h.x - crush_g.z), 0.0, 1.0);
		float zc = smoothstep(crush_h.z - 0.5, crush_h.z + 0.1, p.z) * (1.0 - smoothstep(crush_h.w - 0.1, crush_h.w + 0.5, p.z));
		k *= zc;
		d.y -= crush.z * pow(k, 1.3);
		d.x += roof_x * k + sign(p.x) * crush.z * 0.22 * sin(3.1416 * k);
		d += n * crush.z * 0.1 * sin(p.z * 8.0 + p.x * 5.0) * k;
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
	return clamp(d, -dent_lim, dent_lim);
}

// À appeler dans vertex() : déplace le sommet (vtx) et recalcule sa normale (nrm).
// p = position d'origine du sommet dans le repère du véhicule. Renvoie (tôle abîmée, plis), à
// recopier dans v_dmg et v_crs (une fonction n'a pas le droit d'écrire un varying).
vec2 dent_vertex(inout vec3 vtx, inout vec3 nrm, vec3 p) {
	float dm = 0.0;
	float cr = 0.0;
	vec3 d = dent_disp(p, nrm, dm, cr);
	vec2 res = vec2(clamp(dm, 0.0, 1.5), clamp(cr, 0.0, 1.0));
	if (dot(d, d) < 1e-9) {
		return res;
	}
	vec3 t1 = normalize(cross(nrm, abs(nrm.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
	vec3 t2 = cross(nrm, t1);
	float e = 0.025;
	float x1 = 0.0;
	float x2 = 0.0;
	vec3 d1 = dent_disp(p + t1 * e, nrm, x1, x2);
	vec3 d2 = dent_disp(p + t2 * e, nrm, x1, x2);
	vec3 nn = cross(t1 * e + d1 - d, t2 * e + d2 - d);
	float l = length(nn);
	if (l > 1e-8) {
		nrm = nn / l;
	}
	vtx += d;
	return res;
}
