// Vent et pli des arbres et arbustes (Boisement) ; même calcul que VENT et PLI de BSYL dans docs/index.html.
// Couleur du sommet = données : clarté, souplesse au vent, hasard, matière (0 écorce, 1 feuillage, 0,5 vue de loin).
uniform float haut = 10.0;         // hauteur du modèle (m)
uniform float vent = 1.0;
uniform float wind = 0.3;          // force du vent (météo)
uniform bool arbre = true;         // faux : arbuste, qui plie (INSTANCE_CUSTOM.yz)

vec3 bs_vent(vec3 ip, vec3 q, float k, float h, float y, float hm) {
	float ph = dot(ip.xz, vec2(1.7, 2.3));
	float raf = max(sin(dot(ip.xz, vec2(0.19, 0.11)) - TIME * (1.1 + wind) + sin(ip.z * 0.13 + ip.x * 0.07) * 1.4), 0.0);
	float t = clamp(y / hm, 0.0, 1.0);
	raf *= raf;
	float a = vent * (t * t * hm * 0.006 * (1.0 + wind * 2.0) * (raf + 0.35 * sin(TIME * 1.1 + ph))
		+ k * (0.35 + t) * (raf * (0.05 + wind * 0.16) + sin(TIME * 1.7 + ph + h * 6.28) * (0.018 + wind * 0.05)));
	float b = vent * k * (cos(TIME * 1.3 + ph * 1.7 + h * 9.0) * (0.014 + wind * 0.04) - raf * 0.03);
	float f = vent * k * k * (0.006 + wind * 0.016) * sin(TIME * 7.0 + h * 40.0 + dot(q, vec3(5.0, 7.0, 4.0)));
	return vec3(a + f, -abs(a) * 0.25 + f * 0.6, b - f);
}

vec3 bs_pli(vec2 pli, float y, float s) {
	float l = length(pli);
	if (arbre || l < 0.001) {
		return vec3(0.0);
	}
	float u = clamp(y / haut, 0.0, 1.3), g = min(l * u * (1.3 - 0.3 * u), 1.45);
	return vec3(pli.x / l, 0.0, pli.y / l) * sin(g) * y * s - vec3(0.0, (1.0 - cos(g)) * y * s * 0.92, 0.0);
}
