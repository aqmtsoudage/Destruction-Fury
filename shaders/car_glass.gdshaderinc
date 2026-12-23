// Vitres des modèles (liveryMat du jeu web avec gWin = 1, reference/web/index.html l. 1134-1209) :
// teinte g (rgb + rugosité) qui grisaille avec les dégâts, salissures, tôle enfoncée comme la
// carrosserie (car_dent.gdshaderinc : les vitres suivent les bosses, le toit et la caisse).
// Chaque vitre a son état (car_glass.gd) : pn[vitre] = impact (xy, dans le plan de la vitre), état 0 à 1, graine ;
// UV = position dans le plan (m), UV2 = [vitre × 4 + genre, distance au cadre (m)]. Fissures :
// - genre 1, pare-brise (verre feuilleté) : toile d'araignée autour de l'impact (fissures rayonnantes et
//   cercles brisés, cœur écrasé blanchi) ; les éclats reflètent chacun de travers ; au-delà de 0,85,
//   trou aux bords déchiquetés qui suivent les fissures ;
// - genre 0, vitres trempées (côtés, lunette) : petite étoile, puis la vitre éclate d'un coup : il ne
//   reste que des éclats le long du cadre ;
// - genre 3, cache de phare : jamais brisé.
// Par les trous on voit un faux habitacle (sièges, vitres d'en face) calculé sur le rayon du regard, sans
// géométrie en plus ; en xHigh, la vitre transparente laisse voir le vrai.
// Inclus par car_glass.gdshader (opaque) et car_glass_xq.gdshader (xHigh, ou CarDamage.CLEAR dès Standard : transparente).

#define DENT_WRINKLES   // mêmes plis que la peinture : la vitre suit la tôle sans se décoller
#include "res://shaders/car_dent.gdshaderinc"
#include "res://shaders/car_env.gdshaderinc"
#include "res://shaders/car_fold.gdshaderinc"

uniform vec4 pn[24];
uniform vec4 cab = vec4(0.7, 0.9, 1.4, -1.5);   // habitacle : demi-largeur, bas et haut des vitres, arrière
uniform float cab_z = 0.6;                       // et avant
uniform vec4 g = vec4(0.015, 0.02, 0.028, 0.24);
uniform float metal = 0.25;
uniform vec2 l2 = vec2(0.2, 0.84);            // bas et haut de la caisse
uniform float dirt = 0.0;
uniform float burn = 0.0;
uniform bool hq = false;
uniform float clear_z = 10000.0;                 // verre clair devant ce z (CarDamage.CLEAR)
uniform vec2 tint_a = vec2(0.46, 0.95);          // opacité du verre teinté, de face et en rasant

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

float ell(vec3 o, vec3 d, vec3 c, vec3 s) {
	o = (o - c) / s;
	d /= s;
	float b = dot(o, d);
	vec3 q = o - d * b / dot(d, d);
	return b < 0.0 ? 1.0 - smoothstep(0.9, 1.0, dot(q, q)) : 0.0;
}

// Faux habitacle : rayon du regard jusqu'à la paroi d'en face, vitres opposées et dossiers de sièges.
vec3 cabin() {
	vec3 d = normalize(v_ray);
	vec3 o = lpos;
	vec3 lo = vec3(-cab.x, cab.y - 0.5, cab.w);
	vec3 hi = vec3(cab.x, cab.z + 0.06, cab_z);
	vec3 t3 = (mix(lo, hi, step(0.0, d)) - o) / (d + vec3(1e-5));
	float t = min(t3.x, min(t3.y, t3.z));
	vec3 h = o + d * max(t, 0.0);
	vec3 c = vec3(0.028, 0.027, 0.026);
	if (t3.y > t) {
		float w = smoothstep(cab.y + 0.02, cab.y + 0.05, h.y) * (1.0 - smoothstep(cab.z - 0.07, cab.z - 0.04, h.y));
		if (t3.x <= t) {
			w *= smoothstep(0.05, 0.08, abs(fract((h.z - cab.w) / max(0.9, (cab_z - cab.w) * 0.5)) - 0.5) * 2.0);
		}
		c = mix(c, mix(vec3(0.1, 0.11, 0.09), vec3(0.2, 0.23, 0.25), smoothstep(cab.y, cab.z, h.y)), w);
	} else {
		c *= 1.4;
	}
	float zs = max(cab_z - 1.45, cab.w + 0.35);
	float s = 0.0;
	for (int i = 0; i < 2; i++) {
		float x = (i == 0 ? 0.5 : -0.5) * cab.x;
		s = max(s, max(ell(o, d, vec3(x, cab.y - 0.12, zs), vec3(0.24, 0.38, 0.1)), ell(o, d, vec3(x, cab.y + 0.27, zs - 0.03), vec3(0.12, 0.085, 0.06))));
	}
	return mix(c, vec3(0.05, 0.047, 0.045), s);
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
	bool lam = v_pa.x > 0.5;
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
		c = hol > 0.5 ? cabin() : gc;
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
	ROUGHNESS = mix(mix(g.w, 0.85, brkk), 0.95, gd);
	SPECULAR = 0.5 * (1.0 - hol);
	if (env_k > 0.0) {
		// Faux reflets (rendu sans sonde) : la vitre sombre reflète le ciel, de plus en plus en rasant ;
		// moins quand elle est brisée, sale ou brûlée.
		float gl = (1.0 - hol) * (1.0 - gd * 1.5) * (1.0 - brkk * 0.6) * (1.0 - burn);
		vec3 rc = car_env(NORMAL, VIEW, INV_VIEW_MATRIX, mix(g.w, 0.85, brkk) * 3.0);
		EMISSION = rc * car_fresnel(NORMAL, VIEW, 0.07) * ENV_GAIN * 1.5 * clamp(gl, 0.0, 1.0) * env_k;
	}
#ifdef GLASS_XQ
	float fr = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	vec2 ta = lpos.z > clear_z ? vec2(0.14, 0.8) : tint_a;
	ALPHA = clamp(mix(ta.x, ta.y, fr) + brkk * 0.5 + gd * 0.4, 0.0, 1.0) * (1.0 - hol);
#endif
}
