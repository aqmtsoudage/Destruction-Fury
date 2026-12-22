// Ciel photographique (shaders/sky.gdshader, et le fond des halos de shaders/flood_glow.gdshader).
// Photos HDR de ciels sans sol (Poly Haven, CC0) étalonnées une fois pour toutes par
// tools/gen_sky.py : leurs pixels sont déjà les couleurs affichées (tonemap ACES du jeu, sRGB),
// en projection cylindrique équivalente (u = azimut, v = (1 − sin élévation) / (1 − S_MIN)),
// soleil (ou lune) tourné dans la direction de la lumière du jeu, horizon fondu vers sa couleur
// moyenne sous l'horizon (= couleur du brouillard, weather.gd).
// Selon la météo, fondu entre 2 photos (3 au plus pendant un passage au brouillard) ; une seule
// est lue quand le temps est stable. Orage : photo de pluie assombrie. Éclairs : la lumière
// s'ajoute en proportion de la photo, plus fort du côté de l'éclair (les nuages s'éclairent).
// Les nuages défilent : le ciel tourne lentement, d'au plus 8° de part et d'autre (le soleil
// reste près de la direction de la lumière).
// Inclure après untonemap.gdshaderinc.
// df_sky.z négatif : éclair lointain, limité à l'horizon (Champ de maïs).

uniform sampler2D sky_a : filter_linear, repeat_enable;   // dégagé (nuit : nuit claire)
uniform sampler2D sky_b : filter_linear, repeat_enable;   // couvert (nuit : nuit couverte)
uniform sampler2D sky_c : filter_linear, repeat_enable;   // pluie et orage
uniform sampler2D sky_e : filter_linear, repeat_enable;   // brouillard
// Brouillard sans photo (la nuit) : le ciel se fond dans cette couleur (affichée).
uniform vec3 sky_haze = vec3(0.1);
uniform float sky_fog_photo = 1.0;
// Étoiles scintillantes (nuit claire en High et xHigh : la photo a des mipmaps).
uniform float sky_stars = 0.0;
// x : nuages (0 à 1) · y : temps · z : éclair · w : exposition
global uniform vec4 df_sky;
// x : poids de la photo « couvert » · y : de la photo « pluie » · z : du brouillard ·
// w : azimut de l'éclair (radians)
global uniform vec4 df_sky2;

const float DF_SKY_SMIN = -0.1780972;      // 1 − 2π·3/16 : bas de l'image (10,3° sous l'horizon)

vec3 df_sky_tex(sampler2D t, vec2 uv) {
	float h = float(textureSize(t, 0).y);
	return textureLod(t, vec2(uv.x, clamp(uv.y, 0.5 / h, 1.0 - 0.5 / h)), 0.0).rgb;
}

// Couleur affichée (sRGB) du ciel dans la direction d (normée).
vec3 df_sky_display(vec3 d) {
	// Rotation lente : ±8°, une période de 20 minutes.
	float u = 0.5 + atan(d.x, -d.z) * 0.15915494 + 0.0222 * sin(df_sky.y * 0.0052360);
	vec2 uv = vec2(u, (1.0 - d.y) / (1.0 - DF_SKY_SMIN));
	float wb = df_sky2.x;
	float wc = df_sky2.y;
	float we = df_sky2.z;
	float wa = 1.0 - wb - wc;
	vec3 c = vec3(0.0);
	if (we < 0.999) {
		if (wa > 0.001) {
			vec3 ca = df_sky_tex(sky_a, uv);
			if (sky_stars > 0.5) {
				// Étoiles de la photo qui scintillent : ce qui dépasse du fond adouci (mipmap 3),
				// loin de la lune ; chaque case de 3 x 3 pixels a son rythme.
				vec3 cl = textureLod(sky_a, uv, 3.0).rgb;
				float s = max(dot(ca - cl, vec3(0.3333)) - 0.01, 0.0) * step(dot(cl, vec3(0.3333)), 0.2);
				vec2 id = floor(uv * vec2(textureSize(sky_a, 0)) / 3.0);
				float h = fract(sin(dot(id, vec2(127.1, 311.7))) * 43758.5453);
				ca += s * 0.85 * sin(df_sky.y * (1.3 + 3.2 * h) + h * 40.0);
			}
			c += ca * wa;
		}
		if (wb > 0.001) {
			c += df_sky_tex(sky_b, uv) * wb;
		}
		if (wc > 0.001) {
			c += df_sky_tex(sky_c, uv) * wc;
		}
	}
	if (we > 0.001) {
		c = mix(c, sky_fog_photo > 0.5 ? df_sky_tex(sky_e, uv) : sky_haze, we);
	}
	return c;
}

// Valeur linéaire à écrire pour le ciel dans la direction d (exposition e) : la photo réaffichée à
// l'identique, assombrie par l'orage, éclairée par les éclairs.
vec3 df_sky_linear(vec3 d, float e) {
	vec3 l = df_untonemap(df_sky_display(d), e);
	l *= 1.0 - 0.5 * smoothstep(0.82, 1.0, df_sky.x);
	float fl = df_sky.z;
	if (fl > 0.0) {
		// Lobe autour de l'éclair (azimut df_sky2.w), surtout bas sur l'horizon.
		vec2 sd = vec2(sin(df_sky2.w), -cos(df_sky2.w));
		float a = dot(normalize(d.xz + vec2(1e-5)), sd) * 0.5 + 0.5;
		float lobe = a * a * a * a * (1.0 - 0.6 * clamp(d.y, 0.0, 1.0));
		l += l * fl * (1.2 + 7.0 * lobe) + vec3(0.75, 0.8, 1.0) * fl * 0.03;
	} else if (fl < 0.0) {
		// Éclair lointain du Champ de maïs (df_sky.z négatif) : seul un pan d'horizon s'éclaire, avec un trait fin.
		float az = atan(d.x, -d.z) - df_sky2.w;
		az = abs(az) > 3.14159265 ? az - sign(az) * 6.2831853 : az;
		float el = asin(clamp(d.y, -1.0, 1.0)), q = el * 46.0 + df_sky2.w * 31.0, i = floor(q), f = q - i;
		float z0 = fract(sin(i * 12.9898) * 43758.5453), z1 = fract(sin((i + 1.0) * 12.9898) * 43758.5453);
		float b = abs(az - 0.045 * (mix(z0, z1, f) - 0.5) - 0.25 * (el - 0.07) * (fract(df_sky2.w * 7.0) - 0.5));
		l += l * -fl * 2.4 * exp(-az * az * 16.0 - el * el * 70.0);
		l += vec3(0.95, 1.0, 1.25) * -fl * smoothstep(0.0032, 0.0008, b) * smoothstep(0.16, 0.13, el);
	}
	return l;
}
