// Vitres vues de l'intérieur (vue cockpit, car_cockpit.gd) : le même maillage que les vitres de la
// voiture (car_damage.gd le déforme), rentré de 3 mm vers l'habitacle.
// Les vitres du modèle ne se voient pas de dedans (cull_back) : cette face donne le verre vu du pilote.
// - fissures au même endroit que dehors (mêmes cellules de Voronoï que car_glass.gdshaderinc, même
//   état par vitre : pn et UV2, voir car_glass.gd), éclat laiteux autour, trous (vitre éclatée) ;
// - voile de poussière et de boue (dirt), reflets rasants ;
// - pluie (rain) : gouttes de ck_drops.png qui apparaissent avec l'averse et ruissellent avec la
//   vitesse (flow) ; en High et plus (GLASS_HQ), elles réfractent l'image derrière la vitre.
// Inclus par cockpit_glass.gdshader et cockpit_glass_hq.gdshader.

#include "res://shaders/cockpit_window.gdshaderinc"
varying vec3 ck_pos;

uniform vec4 pn[24];
uniform vec3 win = vec3(0.6, -99.0, 0.0);
uniform float dirt = 0.0;
uniform mat4 loc = mat4(1.0);   // repère du maillage -> repère de la voiture
uniform float axis_y = 1.0;     // hauteur de l'axe de l'habitacle (repère de la voiture)
uniform float rain = 0.0;
uniform vec2 flow = vec2(0.0);       // défilement des gouttes : pare-brise (x), vitres latérales (y)
uniform sampler2D drops_tex : filter_linear_mipmap, repeat_enable;
#ifdef GLASS_HQ
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
#endif

varying vec3 lpos;
varying float v_b;

float hs3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

float vn3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hs3(i), hs3(i + vec3(1, 0, 0)), f.x), mix(hs3(i + vec3(0, 1, 0)), hs3(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hs3(i + vec3(0, 0, 1)), hs3(i + vec3(1, 0, 1)), f.x), mix(hs3(i + vec3(0, 1, 1)), hs3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// Bords des cellules de Voronoï, comme vor_e de car_glass.gdshaderinc (mêmes cellules).
float vor_e(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float d2 = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 gg = vec2(float(x), float(y));
			vec2 o = vec2(hs3(vec3(i + gg, 1.3)), hs3(vec3(i + gg, 7.1)));
			float d = length(gg + o - f);
			if (d < d1) {
				d2 = d1;
				d1 = d;
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return 1.0 - smoothstep(0.0, 0.07, d2 - d1);
}

void vertex() {
	lpos = VERTEX;
	int k = int(UV2.x + 0.5);
	v_b = k % 4 == 3 ? 0.0 : pn[k / 4].z;
	// Rentrée de 3 mm vers l'habitacle, quel que soit le sens des normales du modèle.
	vec3 cp = (loc * vec4(VERTEX, 1.0)).xyz;
	ck_pos = cp;
	vec3 dc = transpose(mat3(loc)) * vec3(-cp.x, axis_y - cp.y, 0.0);
	VERTEX += NORMAL * (dot(NORMAL, dc) >= 0.0 ? 0.003 : -0.003);
}

void fragment() {
	if (ck_cut && !ck_window(ck_pos)) {
		discard;
	}
	if (dot(NORMAL, VIEW) < 0.0) {
		NORMAL = -NORMAL;
	}
	float b = v_b;
	vec2 p;
	bool front = false;
	if (lpos.z > win.x - 0.02) {
		p = lpos.xy;
		front = true;
	} else if (win.z > 0.5 && lpos.z < win.y + 0.02) {
		p = lpos.xy;
	} else {
		p = lpos.zy;
	}
	float cr = 0.0;
	if (b > 0.01) {
		cr = vor_e(p * (5.0 + b * 9.0)) * smoothstep(0.0, 0.25, b);
		float hole = smoothstep(0.82, 0.95, b) * (1.0 - cr * 0.6);
		if (hole > 0.5) {
			discard;
		}
	}
	float fres = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	vec3 col = vec3(0.03, 0.035, 0.04);
	float a = 0.025 + fres * 0.3;
	// Verre feuilleté fissuré : lignes qui diffusent la lumière, voile laiteux qui grandit avec les dégâts.
	float milk = b * 0.22 * (0.6 + 0.4 * vn3(vec3(p * 3.0, 0.0)));
	col = mix(col, vec3(0.72, 0.75, 0.78), max(cr * 0.9, milk));
	a = max(a, max(cr * 0.75, milk));
	// Poussière, boue : plus épaisse en bas, en traînées.
	float dn = vn3(lpos * vec3(4.0, 9.0, 4.0)) * 0.6 + vn3(lpos * 23.0) * 0.4;
	float haze = clamp(dirt * (0.35 + 0.65 * dn) * 0.55, 0.0, 0.5);
	col = mix(col, vec3(0.36, 0.3, 0.22), haze);
	a = max(a, haze);
	float rough = mix(0.04, 0.55, max(cr, haze));
	// Le verre fissuré diffuse un peu la lumière du dehors (vue de dedans, la vitre est à contre-jour).
	vec3 em = vec3(0.16, 0.17, 0.18) * max(cr * 0.8, milk);
	if (rain > 0.01) {
		vec2 du = front ? vec2(p.x * 3.2, p.y * 3.2 + flow.x) : vec2(p.x * 3.2 + flow.y, p.y * 3.2);
		vec4 d = texture(drops_tex, du);
		float on = step(d.a, rain * 0.6) * smoothstep(0.02, 0.12, d.b);
		vec2 sl = (d.rg - 0.5) * on;
#ifdef GLASS_HQ
		// Goutte = petite lentille : l'image de derrière, décalée et un peu assombrie au bord.
		vec3 bg = textureLod(screen_tex, SCREEN_UV - sl * 0.03, 0.0).rgb;
		float rim = clamp(length(sl) * 2.2, 0.0, 1.0);
		col = mix(col, vec3(0.0), on);
		em = mix(em, bg * (1.0 - rim * 0.45), on);
		a = mix(a, 1.0, on * 0.9);
#else
		col = mix(col, vec3(0.3, 0.33, 0.36), on);
		em = mix(em, vec3(0.2, 0.22, 0.25) * (0.7 + sl.y * 1.5), on);
		a = max(a, on * 0.3);
#endif
		rough = mix(rough, 0.02, on);
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(sl.x, sl.y, 0.0, 0.0)).xyz * 1.5);
	}
	EMISSION = em;
	ALBEDO = col;
	ALPHA = clamp(a, 0.0, 0.96);
	ROUGHNESS = rough;
	METALLIC = 0.0;
	SPECULAR = 0.55;
}
