// Neige posée sur la carrosserie (arène Alaska) : toit, capot, coffre et garnitures du dessus. Aucun objet en plus :
// la couche est calculée dans le matériau (SNV et SNF de docs/index.html, mêmes formules).
// df_car_snow : neige tombée depuis le début (Weather.car_snow), commune à toutes les voitures ; 0 hors d'Alaska, le calcul
// est alors sauté. snow_off : ce que chaque coin a perdu aux chocs (avant +x, avant -x, arrière +x, arrière -x ;
// CarDamage.snow_hit). À inclure après car_dent.gdshaderinc (dimensions de la voiture : crush_g, crush_h).
global uniform float df_car_snow;
uniform vec4 snow_off = vec4(0.0);
varying vec2 v_snow;      // couche (0 à 1), inclinaison de la tôle (y de sa normale)

const vec3 SNOW_COL = vec3(0.84, 0.88, 0.95);

float sn_hash(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float sn_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(sn_hash(i), sn_hash(i + vec3(1, 0, 0)), f.x), mix(sn_hash(i + vec3(0, 1, 0)), sn_hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(sn_hash(i + vec3(0, 0, 1)), sn_hash(i + vec3(1, 0, 1)), f.x), mix(sn_hash(i + vec3(0, 1, 1)), sn_hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// Couche au sommet p (position d'origine, repère de la voiture) ; up = haut de la pièce dans le monde : rien ne tient sur
// une voiture couchée.
float snow_amount(vec3 p, vec3 up) {
	vec2 q = clamp(p.xz / vec2(crush_h.y, crush_g.w) * 0.5 + 0.5, 0.0, 1.0);
	float off = mix(mix(snow_off.w, snow_off.z, q.x), mix(snow_off.y, snow_off.x, q.x), q.y);
	return clamp(df_car_snow - off, 0.0, 1.0) * smoothstep(0.35, 0.75, normalize(up).y);
}

// Neige visible au point p : grains, puis plaques qui se rejoignent, puis couche pleine ; ny = normale vers le haut.
// fin = faux : un seul bruit (Low).
float snow_cover(vec3 p, float ny, float a, bool fin) {
	float flat_k = smoothstep(0.62, 0.93, ny);
	float t = 1.06 - a * 1.3 + (1.0 - flat_k) * 1.6;
	// Aucun bruit à calculer sur les flancs ni sous une couche pleine : le résultat est connu.
	if (a <= 0.0 || t > 1.0) {
		return 0.0;
	}
	if (t < -0.2) {
		return 1.0;
	}
	p += 40.0;
	if (!fin) {
		return smoothstep(t, t + 0.24, sn_noise(p * 4.3));
	}
	float n = sn_noise(p * 3.1) * 0.62 + sn_noise(p * 9.7) * 0.38;
	float s = smoothstep(t, t + 0.2, n);
	return s > 0.5 ? s : max(s, min(a * 1.7, 0.5) * flat_k * smoothstep(0.45, 0.85, sn_noise(p * 47.0)));
}
