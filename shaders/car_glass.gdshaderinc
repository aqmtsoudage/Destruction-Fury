// Vitres des modèles (liveryMat du jeu web avec gWin = 1, reference/web/index.html l. 1134-1209) :
// teinte g (rgb + rugosité) qui grisaille avec les dégâts, fissures de Voronoï qui s'étendent,
// puis trous ; salissures et tôle enfoncée comme la carrosserie.
// brk = état des vitres (avant, arrière, gauche, droite) de 0 à 1 ; le pare-brise et la lunette
// sont reconnus à leur position (zwf, zwr), les vitres latérales au côté (x).
// Inclus par car_glass.gdshader (opaque) et car_glass_xq.gdshader (xHigh : transparente).

uniform vec4 brk = vec4(0.0);
uniform vec4 g = vec4(0.015, 0.02, 0.028, 0.24);
uniform vec3 win = vec3(0.6, -99.0, 0.0);     // zWF, zWR, lunette arrière (1) ou non (0)
uniform vec2 l2 = vec2(0.2, 0.84);            // bas et haut de la caisse
uniform float dirt = 0.0;
uniform float burn = 0.0;
uniform bool hq = false;

varying vec3 lpos;

float hs3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float vn3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hs3(i), hs3(i + vec3(1, 0, 0)), f.x), mix(hs3(i + vec3(0, 1, 0)), hs3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hs3(i + vec3(0, 0, 1)), hs3(i + vec3(1, 0, 1)), f.x), mix(hs3(i + vec3(0, 1, 1)), hs3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// Bords des cellules de Voronoï (vorE du jeu web) : 1 sur une fissure.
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

void vertex() {
	lpos = VERTEX;
}

void fragment() {
	float dmg = 1.0 - COLOR.a;
	float occ = clamp((1.0 - COLOR.r) / 0.6, 0.0, 1.0);
	vec3 c = g.rgb;
	float b;
	vec2 p;
	if (lpos.z > win.x - 0.02) {
		b = brk.x;
		p = lpos.xy;
	} else if (win.z > 0.5 && lpos.z < win.y + 0.02) {
		b = brk.y;
		p = lpos.xy;
	} else {
		b = lpos.x > 0.0 ? brk.z : brk.w;
		p = lpos.zy;
	}
	float brkk = 0.0;
	float hol = 0.0;
	if (b > 0.01) {
		float cr = vor_e(p * (5.0 + b * 9.0)) * smoothstep(0.0, 0.25, b);
		float hole = smoothstep(0.82, 0.95, b) * (1.0 - cr * 0.6);
		vec3 gc = mix(c, vec3(0.8, 0.82, 0.84), cr * 0.85);
		gc = mix(gc, vec3(0.6, 0.62, 0.64), b * 0.22);
		c = mix(gc, vec3(0.02, 0.02, 0.025), hole);
		brkk = max(b * 0.6, hole);
		hol = hole * (1.0 - cr * 0.5);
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
	c = mix(c, vec3(0.3, 0.23, 0.15), gd * 0.9);
	c = mix(c, vec3(0.3, 0.28, 0.26), dmg * 0.3);
	float dl = 1.0 - occ * 0.3;
	ALBEDO = c * mix(vec3(1.0), vec3(0.0232, 0.0185, 0.016), burn) * dl;
	AO = clamp((1.0 - occ * 0.85) / dl, 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.0;
	METALLIC = mix(0.25, 0.0, gd);
	ROUGHNESS = mix(mix(g.w, 0.85, brkk), 0.95, gd);
#ifdef GLASS_XQ
	float fr = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	ALPHA = clamp(mix(0.46, 0.95, fr) + brkk * 0.5 + gd * 0.4, 0.0, 1.0) * (1.0 - hol);
#endif
}
