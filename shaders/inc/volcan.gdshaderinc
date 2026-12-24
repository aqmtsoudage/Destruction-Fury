// Le réveil du volcan : état commun du décor, du sol, de la lave et des fumées. scripts/arena/volcan_decor.gd règle ces
// valeurs à chaque image à partir du temps du match (VolcanData.phase) ; mêmes formules que VOG dans docs/index.html.
uniform vec4 ph = vec4(0.28, 0.0, 0.0, 0.22);   // réveil : x panache, y éruption, z descente de la coulée neuve, w lueur du cratère
uniform float t = 0.0;                          // horloge des mouvements (s)
uniform vec4 fl = vec4(0.0);                    // xyz : les trois éclairs du panache ; w : scintillement de l'éruption
uniform vec4 crater = vec4(-170.0, 262.0, 1030.0, 46.0);
uniform vec4 tun = vec4(-91.5, 6.5, -4.0, 34.0);        // axe du tunnel : x = tun.x + tun.y * ((z - tun.z) / tun.w)²
uniform vec4 tun2 = vec4(-34.0, 26.0, 7.2, 8.4);        // portails sud et nord, demi-largeur, voûte
uniform float eye = 0.0;                        // caméra dans le tunnel (0 à 1) : les lumières du ciel y baissent (Weather)
// Effondrements du sol (VolcanPits) : place, rayon, forme du bord ; état : chute (0 à 1), fissures, niveau de la lave (m),
// secondes depuis la chute. PIT_D : profondeur du trou ; PIT_W : départ de la paroi, en part du rayon.
const int PIT_N = 5;
const float PIT_D = 3.0;
const float PIT_W = 0.76;
uniform vec4 pits[5];
uniform vec4 pit_s[5];
const vec3 AMBER = vec3(1.0, 0.40, 0.13);       // lave et lampes de chantier, en linéaire

// Distance au centre de l'effondrement q, 1 sur son bord irrégulier (VolcanData.pit_r).
float pit_r(vec4 q, vec2 p) {
	vec2 d = p - q.xy;
	float a = atan(d.y, d.x);
	return length(d) / q.z * (1.0 + 0.11 * sin(3.0 * a + q.w) + 0.06 * sin(7.0 * a - 2.0 * q.w));
}

// Intérieur du tunnel, 0 à 1.
float in_tun(vec2 p) {
	float q = (p.y - tun.z) / tun.w;
	float d = abs(p.x - tun.x - tun.y * q * q);
	return (1.0 - smoothstep(tun2.z + 0.2, tun2.z + 1.8, d)) * smoothstep(tun2.x - 1.0, tun2.x + 5.0, p.y) * (1.0 - smoothstep(tun2.y - 5.0, tun2.y + 1.0, p.y));
}

// Couleur affichée de la lave : croûte noire, fissure rouge sombre, orange, puis jaune clair au plus chaud.
vec3 lava_ramp(float g) {
	vec3 c = mix(vec3(0.085, 0.066, 0.072), vec3(0.42, 0.045, 0.02), smoothstep(0.04, 0.26, g));
	c = mix(c, vec3(0.93, 0.26, 0.03), smoothstep(0.2, 0.52, g));
	c = mix(c, vec3(1.0, 0.56, 0.12), smoothstep(0.48, 0.8, g));
	return mix(c, vec3(1.0, 0.86, 0.46), smoothstep(0.78, 1.05, g));
}
