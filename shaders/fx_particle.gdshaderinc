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

uniform float now = 0.0;
uniform float drag = 0.5;
// Rendu de l'image (réglés par Fx d'après l'environnement) : tonemap ACES ou non, exposition,
// blanc ACES (tonemapper_params.x de Godot).
uniform bool tm_aces = true;
uniform float tm_expo = 1.08;
uniform float tm_white = 0.781071;

varying vec2 sd;      // graine, âge (0 à 1)
varying float fade;   // atténuation tout près de la caméra (PVS du jeu web)

// Couleur du jeu web → albédo Godot. Le jeu web affiche ses particules telles quelles (shaders
// bruts : ni tonemap ni encodage sRGB) ; Godot applique l'exposition, l'ACES puis le sRGB à tout
// le rendu. On inverse donc ces étapes (courbe ACES de Godot, résolue canal par canal) pour que
// la boue reste brun foncé, la fumée des épaves noire et les étincelles orangées.
vec3 fx_web(vec3 d) {
	d = clamp(d, 0.0, 1.0);
	vec3 L = mix(d / 12.92, pow((d + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), d));
	if (!tm_aces) {
		return L / tm_expo;
	}
	const mat3 inv_odt = mat3(vec3(0.643038, 0.311187, 0.045775), vec3(0.059269, 0.931436, 0.009295), vec3(0.005962, 0.063929, 0.930118));
	const mat3 inv_rrt = mat3(vec3(0.980412, -0.375432, -0.049424), vec3(-0.081682, 0.644584, -0.007346), vec3(-0.020187, -0.090242, 0.665985));
	vec3 y = clamp((L * tm_white) * inv_odt, 0.0, 1.0);
	// y = (x(x + A) - B) / (x(Cx + D) + E)  →  (Cy - 1)x² + (Dy - A)x + (Ey + B) = 0
	vec3 qa = y * 0.983729 - 1.0;
	vec3 qb = y * 0.432951 - 0.0245786;
	vec3 qc = y * 0.238081 + 0.000090537;
	vec3 x = (-qb - sqrt(max(qb * qb - 4.0 * qa * qc, 0.0))) / (2.0 * qa);
	return max(max(x, 0.0) * inv_rrt, 0.0) / tm_expo;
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
