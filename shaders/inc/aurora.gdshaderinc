// Aurore boréale de l'arène Alaska : trois voiles calculés dans l'espace des directions (aucun maillage, aucune
// texture), ajoutés au ciel affiché (shaders/sky.gdshader) et au reflet de la glace (shaders/ground_snow.gdshader).
// Un voile = un bord bas qui ondule lentement en azimut (le drapé), très lumineux, puis des rayons verticaux qui
// s'éteignent vers le haut : turquoise au bord, émeraude au-dessus, une pointe de violet tout en haut.
// Mêmes formules que AUR dans docs/index.html. Le temps vient de df_sky.y : rien ne clignote, rien ne se répète
// à l'échelle d'un match (périodes de une à trois minutes, incommensurables).

float ak_h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ak_n(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(ak_h(i), ak_h(i + vec2(1.0, 0.0)), f.x), mix(ak_h(i + vec2(0.0, 1.0)), ak_h(i + vec2(1.0, 1.0)), f.x), f.y);
}

// q : azimut du milieu (0 = nord, vers l'est), demi-étendue, élévation du bord bas, hauteur (radians).
// s : amplitude du drapé, vitesse, phase, force.
vec3 ak_veil(float az, float el, float t, vec4 q, vec4 s) {
	float a = (az - q.x) / q.y;
	float win = 1.0 - smoothstep(0.5, 1.0, abs(a));
	if (win <= 0.0) {
		return vec3(0.0);
	}
	float fold = sin(a * 4.3 + t * s.y + s.z) * 0.55 + sin(a * 9.7 - t * s.y * 0.63 + s.z * 2.3) * 0.3 + sin(a * 21.0 + t * s.y * 0.41 + s.z * 4.1) * 0.15;
	float h = (el - q.z - s.x * fold) / q.w;
	if (h < -0.1 || h > 1.25) {
		return vec3(0.0);
	}
	float u = a * 46.0 + fold * 2.6;
	float rays = 0.5 + 0.5 * ak_n(vec2(u, t * 0.05 + s.z)) * (0.55 + 0.9 * ak_n(vec2(u * 3.3 + 7.0, t * 0.08)));
	float prof = smoothstep(-0.07, 0.02, h) * exp(-h * 2.7) * (1.0 - smoothstep(0.85, 1.25, h));
	float breath = 0.78 + 0.22 * sin(t * 0.045 + s.z * 3.0);
	vec3 col = mix(vec3(0.16, 1.0, 0.66), vec3(0.05, 0.78, 0.42), smoothstep(0.0, 0.35, h));
	col = mix(col, vec3(0.30, 0.34, 0.86), smoothstep(0.4, 1.05, h) * 0.75);
	return col * (win * prof * rays * breath * s.w);
}

// Couleur affichée ajoutée au ciel dans la direction d (normée), au temps t (secondes).
vec3 ak_aurora(vec3 d, float t) {
	if (d.y < 0.02) {
		return vec3(0.0);
	}
	float az = atan(d.x, d.z);
	float el = asin(clamp(d.y, 0.0, 1.0));
	vec3 c = ak_veil(az, el, t, vec4(0.10, 1.25, 0.40, 0.50), vec4(0.085, 0.060, 0.0, 0.62));
	c += ak_veil(az, el, t, vec4(-0.95, 0.95, 0.60, 0.44), vec4(0.070, 0.047, 2.1, 0.44));
	c += ak_veil(az, el, t, vec4(1.15, 0.80, 0.30, 0.36), vec4(0.060, 0.073, 4.4, 0.36));
	return c * smoothstep(0.02, 0.16, d.y);
}
