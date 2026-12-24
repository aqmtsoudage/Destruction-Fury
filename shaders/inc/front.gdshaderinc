// Passage du front orageux du Champ de maïs (scripts/arena/weather.gd, Weather._front_step) : ombre du nuage qui
// traverse l'arène et rafales par vagues. Mêmes formules que FRONTG dans docs/index.html. Ailleurs, df_front.z
// et df_front.w restent à 0 : aucun effet.
global uniform vec4 df_front;    // bord avant et bord arrière de l'ombre (m le long du vent), force de l'ombre, force des rafales
global uniform vec4 df_front2;   // sens du vent (x, z), part d'ombre appliquée au soleil (à la caméra), temps des rafales (s)

const vec3 FRONT_TINT = vec3(0.32, 0.39, 0.54);     // lumière qui reste sous le nuage : froide

// 0 au soleil, 1 sous le nuage ; bord large et ondulé.
float front_shade(vec2 p) {
	float u = dot(p, df_front2.xy), s = dot(p, vec2(-df_front2.y, df_front2.x));
	u += 7.0 * sin(s * 0.055 + 1.0) + 3.0 * sin(s * 0.13);
	return df_front.z * (1.0 - smoothstep(df_front.x - 13.0, df_front.x + 13.0, u)) * smoothstep(df_front.y - 13.0, df_front.y + 13.0, u);
}

// Correction de couleur : le soleil suit déjà l'ombre à la caméra, chaque pixel rattrape l'écart.
vec3 front_light(vec2 p) {
	return mix(vec3(1.0), FRONT_TINT, front_shade(p)) / mix(vec3(1.0), FRONT_TINT, df_front2.z);
}

// Vague de vent (0 à 1) au point p : crêtes tous les 40 m, 13 m/s.
float front_gust(vec2 p) {
	float u = dot(p, df_front2.xy), s = dot(p, vec2(-df_front2.y, df_front2.x));
	float w = smoothstep(0.35, 1.0, sin(u * 0.155 - df_front2.w * 2.0 + 1.6 * sin(s * 0.045 + 0.7)) * 0.5 + 0.5);
	return w * (0.75 + 0.25 * sin(s * 0.11 + df_front2.w * 0.6));
}
