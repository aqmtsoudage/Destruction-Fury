// Arbres de la Clairière (scripts/arena/arbres.gd) : une carte de cinq rangs ajustée à la silhouette de l'espèce (hull :
// demi-largeurs gauche et droite, tools/blender/post_arbres.py), tournée vers un point (caméra, ou soleil pour l'ombre).
// INSTANCE_CUSTOM : case de l'atlas (0 à 3 conifères, 4 à 7 feuillus), tirage, hauteur sous laquelle l'arbre est à l'ombre
// des autres, échelle. UV de la carte : côté (0 ou 1), rang (0 à 4). Même calcul dans docs/index.html (TRG, treeSet).
uniform sampler2D arbres_a : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 hull[40];
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);
uniform float t = 0.0;
uniform float wind = 0.3;

// pli : pente donnée à l'arbre (x, z), nulle sauf pour un arbre d'îlot du Parking heurté par une voiture (Arbres.plier).
vec3 arbre(vec3 o, vec4 c, vec2 r, vec2 to, float dy, vec2 pli, out vec3 rt, out float hv, out vec2 uv) {
	int k = int(c.x + 0.5);
	bool cn = k < 4;
	vec2 wh = cn ? vec2(5.0, 11.25) : vec2(6.0, 10.5), h = hull[k * 5 + int(r.y + 0.5)];
	float u = r.x < 0.5 ? h.x : h.y, v = r.y * 0.25, s = c.w, l = length(to) + 0.001, fl = c.y > 0.5 ? -1.0 : 1.0;
	vec2 d = to / l;
	rt = vec3(d.y, 0.0, -d.x);
	hv = v * wh.y - 0.1;
	uv = vec2((float(cn ? k : k - 4) + 0.5 + u) * 0.25, 1.0 - (cn ? 0.4375 + v * 0.5625 : v * 0.4375));
	float a = clamp((dy - 4.0 * s) / l, 0.0, 1.2) * 0.4;          // vue de haut, la carte se couche un peu
	vec3 w = o + (rt * (u * fl * wh.x) + normalize(vec3(-d.x * a + pli.x, 1.0, -d.y * a + pli.y)) * hv) * s;
	float ph = o.x * 0.31 + o.z * 0.17, q = v * v * s * (0.05 + wind * 0.22);
	w.x += sin(t * (1.1 + wind) + ph) * q;
	w.z += cos(t * 0.9 + ph * 1.3) * q * 0.6;
	return w;
}
