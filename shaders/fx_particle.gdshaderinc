// Particules calculées par la carte graphique (PS du jeu web, mouvement analytique).
// Chaque instance du MultiMesh porte les valeurs de l'émission (écrites une seule fois par
// ParticlePool.emit) ; la position, la taille et l'opacité sont recalculées ici à chaque image :
//   rangée 0 : position de départ (x, y, z), date d'émission
//   rangée 1 : vitesse de départ (x, y, z), durée de vie
//   rangée 2 : taille, croissance, gravité, hauteur du sol (arrêt des particules qui retombent)
//   COLOR : couleur et opacité ; INSTANCE_CUSTOM.x : graine.
// Mouvement du jeu web : la vitesse horizontale s'amortit (drag) ; avec une gravité > 0 la
// particule retombe et s'arrête au sol ; avec une gravité < 0 elle monte en ralentissant.
// Les particules mortes ont une taille nulle (rien n'est dessiné).

#include "res://shaders/inc/untonemap.gdshaderinc"

uniform float now = 0.0;
uniform float drag = 0.5;
// w : exposition de l'Environment (Weather).
global uniform vec4 df_sky;

varying vec2 sd;      // graine, âge (0 à 1)
varying float fade;   // atténuation tout près de la caméra (PVS du jeu web)

// Couleur du jeu web → albédo Godot. Le jeu web affiche ses particules telles quelles (shaders
// bruts : ni tonemap ni encodage sRGB) ; df_untonemap inverse la chaîne d'affichage de Godot
// (exposition, ACES, sRGB) pour que la boue reste brun foncé, la fumée des épaves noire et les
// étincelles orangées.
vec3 fx_web(vec3 d) {
	return df_untonemap(d, df_sky.w);
}

// Calcule la particule : renvoie (position, taille) ; col = couleur et opacité, age01 = âge (0 à 1).
vec4 fx_particle(mat4 m, vec4 c, out vec4 col, out float age01) {
	vec3 p0 = vec3(m[0].x, m[1].x, m[2].x);
	vec3 v0 = vec3(m[0].y, m[1].y, m[2].y);
	float life = m[3].y;
	float age = now - m[3].x;
	col = c;
	age01 = 0.0;
	if (life <= 0.0 || age < 0.0 || age >= life) {
		col.a = 0.0;
		return vec4(p0, 0.0);
	}
	float g = m[2].z;
	float gy = m[3].z;
	float d = max(drag, 1e-4);
	vec3 p = p0;
	if (g > 0.0) {
		// Chute libre jusqu'au sol, où tout s'arrête.
		float ta = 0.0;
		if (p0.y >= gy) {
			float disc = v0.y * v0.y + 2.0 * g * (p0.y - gy);
			ta = min(age, (v0.y + sqrt(max(disc, 0.0))) / g);
		}
		p.xz = p0.xz + v0.xz * (1.0 - exp(-d * ta)) / d;
		p.y = ta < age ? gy : p0.y + v0.y * ta - 0.5 * g * ta * ta;
	} else {
		float fx = (1.0 - exp(-d * age)) / d;
		p.xz = p0.xz + v0.xz * fx;
		if (g < 0.0) {
			float vinf = -g / d;
			p.y = p0.y + vinf * age + (v0.y - vinf) * fx;
		} else {
			p.y = p0.y + v0.y * age;
		}
	}
	float t = age / life;
	age01 = t;
	col.a = c.a * min(1.0, t * 12.0) * (1.0 - t * t);
	return vec4(p, max(0.0, m[0].z + m[1].z * t));
}

// À appeler dans vertex() : calcule la particule et place le carré face à la caméra
// (taille limitée à la moitié de la distance, comme gl_PointSize dans le jeu web).
#define FX_VERTEX \
	vec4 fxc; \
	float fxt; \
	vec4 fxp = fx_particle(MODEL_MATRIX, COLOR, fxc, fxt); \
	float fxd = -(VIEW_MATRIX * vec4(fxp.xyz, 1.0)).z; \
	float fxs = min(fxp.w, max(fxd, 0.0) * 0.5); \
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * fxs, INV_VIEW_MATRIX[1] * fxs, INV_VIEW_MATRIX[2] * fxs, vec4(fxp.xyz, 1.0)); \
	COLOR = vec4(fx_web(fxc.rgb), fxc.a); \
	sd = vec2(INSTANCE_CUSTOM.x, fxt); \
	fade = smoothstep(0.9, 3.2, fxd);
