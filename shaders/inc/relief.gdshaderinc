// Relief des sols : la hauteur est dans l'image déjà lue (alpha de ground_a, 0,4 au fond et 1 au sommet ; bleu de sable), voir
// tools/blender/post_tex.py. High et xHigh : le rayon du regard descend dans le relief (rl_steps couches, jusqu'à rl_dist
// mètres), puis le point touché cherche le soleil (rl_sh pas). Standard : une seule lecture vers le soleil. Une seule matière et
// une seule épaisseur sont suivies, celles qui dominent au pixel : le relief s'efface vers leurs coutures. Même calcul dans
// docs/index.html (RELF, SABF). Réglages posés par Arena (Quality.relief).
// Le shader qui l'inclut définit float rl_h(vec2 u, vec2 o, float lod) : hauteur 0 à 1 du carreau o au point u (en carreaux).
uniform int rl_steps = 0;                     // couches de la descente (0 : Low et Standard)
uniform int rl_sh = 0;                        // pas de l'ombre propre (0 : aucune)
uniform float rl_dist = 15.0;                 // le relief s'efface avant cette distance (m)

const mat2 RL_R = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));      // seconde épaisseur du sol : tournée, 1,4 fois plus grande

// Ombre propre au point u de hauteur h0, vers le soleil key ; J : mètres vers carreau, e : épaisseur (m).
float rl_shadow(vec2 u, vec2 o, mat2 J, float e, vec3 key, float h0, float lod) {
	vec2 ld = J * key.xz * (e / max(key.y, 0.3 * length(key)) * (1.0 - h0));
	if (rl_steps == 0) {
		return smoothstep(0.02, 0.3, rl_h(u + ld * 0.45, o, lod) - h0 - (1.0 - h0) * 0.45);
	}
	float s = 0.0;
	for (int i = 1; i <= 8; i++) {
		if (i > rl_sh) break;
		float q = float(i) / float(rl_sh);
		s = max(s, (rl_h(u + ld * q, o, lod) - h0 - (1.0 - h0) * q) * (1.25 - q));
	}
	return smoothstep(0.03, 0.24, s);
}

// Descente du regard (v : du regard vers le sol, normé) : rend le décalage au sol (m) ; u et h ressortent au point touché. Le
// plan du sol est à mi-hauteur du relief : les roues ne flottent pas.
vec2 rl_march(inout vec2 u, vec2 o, mat2 J, float e, vec3 v, float lod, out float h) {
	vec2 of = v.xz / max(-v.y, 0.17) * e, du = J * of;
	u -= du * 0.5;
	float n = ceil(float(rl_steps) * mix(1.0, 0.5, clamp(-v.y * 1.3, 0.0, 1.0)));
	float l = 0.0, pl = 0.0, pd = 0.0, d = 1.0 - rl_h(u, o, lod);
	for (int i = 0; i < 24; i++) {
		if (l >= d || float(i) >= n) break;
		pl = l;
		pd = d;
		l += 1.0 / n;
		d = 1.0 - rl_h(u + du * l, o, lod);
	}
	float a = pd - pl, b = l - d;
	l = mix(pl, l, clamp(a / max(a + b, 0.0001), 0.0, 1.0));
	u += du * l;
	h = 1.0 - l;
	return of * (l - 0.5);
}
