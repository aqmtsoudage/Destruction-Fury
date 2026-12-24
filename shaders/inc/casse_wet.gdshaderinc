// Matières de la Casse auto après la pluie, communes aux épaves (casse_wet.gdshader) et à l'atelier
// (casse_atelier.gdshader). Trois familles qui ne brillent pas pareil :
//   0 : tôle mouillée (peinture ou acier : traînées de ruissellement, zones lisses et zones ternes) ;
//   1 : rouille mate (rugosité haute, plaques de peinture qui restent, bas éclaboussé) ;
//   2 : béton taché (halos d'huile lisses, plaques humides).
// Le bas des objets est détrempé : plus sombre et plus lisse. Les taches viennent de la texture de béton du décor
// (déjà chargée) : R = grandes taches, G et B = grain fin. Deux lectures par pixel, sans bruit calculé.

uniform sampler2D nz_tex : filter_linear_mipmap, repeat_enable;

// Grandes taches ramenées à l'étalement d'un bruit à trois octaves (0 à 1, moyenne 0,5).
float tache(float r) { return clamp(0.5 + (r - 0.5) * 3.2, 0.0, 1.0); }

// Couleur c, rugosité r et part de métal m d'une matière ; rend le petit relief (deux axes de la face).
//   uv : position sur la face (m) ; side : face verticale ; h : hauteur au-dessus du sol ; va : variation de teinte.
vec2 matiere(int mode, vec2 uv, bool side, float h, float va, inout vec3 c, inout float r, inout float m) {
	float damp = side ? 1.0 - smoothstep(0.1, 1.3, h) : 0.0;
	vec3 t1 = texture(nz_tex, uv * 0.23).rgb;
	float n1 = tache(t1.r);
	vec2 grain = t1.gb - 0.5;
	c *= 1.0 - va * 0.5 + va * n1;
	if (mode == 2) {
		float big = tache(texture(nz_tex, uv * 0.07 + 0.4).r);
		float oil = side ? 0.0 : smoothstep(0.7, 0.86, big);
		float wetp = smoothstep(0.36, 0.56, big);
		c *= 0.97 + 2.4 * grain.x;
		c = mix(c, c * vec3(0.5, 0.52, 0.56), wetp * 0.55);
		c = mix(c, vec3(0.03, 0.03, 0.035), oil * 0.7);
		c *= 1.0 - 0.3 * damp;
		r = mix(mix(0.88, 0.32, wetp), 0.12, oil);
		m = 0.0;
		return grain * 0.5;
	}
	float st = tache(texture(nz_tex, vec2(uv.x * 1.5, uv.y * 0.11) + 0.37).r);      // coulures verticales
	if (mode == 0) {
		float wetm = smoothstep(0.35, 0.68, st) * (side ? 1.0 : 0.65) + damp * 0.6;
		c *= 1.0 - 0.22 * smoothstep(0.55, 0.8, st) - 0.28 * damp;
		c *= mix(vec3(1.0), vec3(0.9, 0.96, 1.08), wetm * 0.5);
		r = mix(r + 0.28, max(r * 0.4, 0.1), clamp(wetm, 0.0, 1.0));
		return grain * 0.8;
	}
	// Rouille : orange profond et plaques de peinture écaillée, jamais de brillance franche.
	vec3 rust = mix(vec3(0.15, 0.08, 0.05), vec3(0.26, 0.13, 0.07), clamp(0.5 + grain.y * 8.0, 0.0, 1.0)) * (0.8 + 0.4 * n1);
	c = mix(rust, c, smoothstep(0.42, 0.58, n1) * 0.8);
	c *= 1.0 - 0.35 * damp;
	float streak = smoothstep(0.62, 0.8, st);
	c = mix(c, c * vec3(0.55, 0.5, 0.48), streak * 0.6);
	r = mix(0.93, 0.62, damp * 0.6 + streak * 0.15);
	m = 0.0;
	return grain * 2.0;
}
