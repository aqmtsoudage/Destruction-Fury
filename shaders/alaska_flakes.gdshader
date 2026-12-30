// Arène Alaska : neige légère (scripts/arena/alaska_decor.gd). Un seul maillage de petits carrés ; chaque flocon a une
// place tirée au hasard dans une boîte qui suit la caméra (VERTEX : place de 0 à 1 ; UV : coin ; UV2 : taille, phase).
// Les grains de neige soufflée du même lot ont une position monde et un dénivelé encodé dans UV2.x (négatif).
// Les flocons dérivent dans le vent, s'allument en traversant les faisceaux des projecteurs (masts) et les phares de
// la voiture suivie (head), restent à peine visibles ailleurs : jamais un rideau. Mêmes formules que AKN (jeu web).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"

uniform vec3 box = vec3(46.0, 24.0, 46.0);
uniform vec3 wind = vec3(1.5, -1.15, 0.45);
uniform vec2 drift_travel;
uniform vec4 masts[4];                        // lampe (xyz)
uniform vec4 head = vec4(0.0);                // phares de la voiture suivie (xyz), w = allumés
uniform vec3 head_dir = vec3(0.0, 0.0, 1.0);
uniform float base = 0.10;                    // éclat hors des faisceaux
uniform float fall = 0.0;                     // 0 : neige légère (un flocon sur quatre) ; 1 : grosses chutes de neige
global uniform vec4 df_sky;

varying vec2 v_uv;
varying float v_a;

void vertex() {
	vec3 cam = CAMERA_POSITION_WORLD;
	float ph = UV2.y;
	bool drift = UV2.x < 0.0;
	float on;
	vec3 p;
	if (drift) {
		float clock = df_sky.y;
		float cycle = fract(clock * (0.52 + 0.38 * fract(ph * 11.0)) + ph * 29.0);
		float flow = cycle - 0.5;
		p = VERTEX + vec3(flow * drift_travel.x, flow * (-1.0 - UV2.x), flow * drift_travel.y);
		p.y += 0.12 + 0.14 * fract(ph * 31.0) + 0.03 * sin(cycle * 6.28 + ph * 17.0);
		float gust = 0.5 + 0.5 * sin(clock * 1.6 + VERTEX.x * 0.18 + VERTEX.z * 0.11);
		on = smoothstep(0.04, 0.23, cycle) * (1.0 - smoothstep(0.72, 0.96, cycle)) * (0.18 + 0.82 * gust);
	} else {
		// Chutes de neige : flocons plus nombreux, plus gros, plus rapides, couchés par le vent.
		vec3 wd = wind * vec3(1.0 + 1.6 * fall, 1.0 + 0.9 * fall, 1.0 + 1.6 * fall);
		p = VERTEX * box + wd * TIME * (0.8 + 0.4 * fract(ph * 7.0));
		p.xz += vec2(sin(TIME * 0.7 + ph * 6.28), cos(TIME * 0.55 + ph * 9.4)) * (0.4 + 0.5 * fall);
		p = mod(p - cam + box * 0.5, box) - box * 0.5 + cam;
		on = step(fract(ph * 13.0), 0.25 + 0.75 * fall);
	}
	float lit = 0.0;
	for (int i = 0; i < 4; i++) {
		vec3 L = masts[i].xyz;
		vec3 ax = normalize(vec3(-L.x * 0.7, -L.y, -L.z * 0.7));
		vec3 d = p - L;
		float t = dot(d, ax);
		float rr = length(d - ax * t);
		float cone = t * 0.5;
		lit += smoothstep(cone, cone * 0.3, rr) * step(0.0, t) / (1.0 + t * t * 0.0004);
	}
	if (head.w > 0.5) {
		vec3 d = p - head.xyz;
		float t = dot(d, head_dir);
		float rr = length(d - head_dir * t);
		lit += smoothstep(t * 0.34 + 0.4, 0.0, rr) * step(0.0, t) * smoothstep(34.0, 6.0, t) * 1.3;
	}
	float dist = length(p - cam);
	float fade = smoothstep(box.x * 0.5, box.x * 0.32, dist) * smoothstep(0.5, 1.8, dist);
	v_uv = UV * 2.0 - 1.0;
	vec4 vp = VIEW_MATRIX * vec4(p, 1.0);
	if (drift) {
		// Traînée mince dans l'axe du vent, raccourcie si l'on regarde face au vent.
		vec2 dir = normalize(drift_travel);
		vec2 trail = (VIEW_MATRIX * vec4(dir.x, 0.0, dir.y, 0.0)).xy;
		vec2 crosswind = vec2(-trail.y, trail.x) / max(length(trail), 0.1);
		vp.xy += trail * v_uv.x * (0.14 + 0.15 * fract(ph * 17.0)) + crosswind * v_uv.y * 0.035;
		v_a = (0.052 + 0.14 * min(lit, 1.4)) * (0.72 + 0.28 * fall) * fade * on;
	} else {
		float sz = max(UV2.x * (1.0 + 0.9 * fall), dist * 0.0013) * on;
		vp.xy += v_uv * sz;
		v_a = (base * (1.0 + 1.6 * fall) + 0.62 * min(lit, 1.4)) * fade * on;
	}
	POSITION = PROJECTION_MATRIX * vp;
}

void fragment() {
	float a = v_a * (1.0 - smoothstep(0.25, 1.0, dot(v_uv, v_uv)));
	ALBEDO = df_out(ak_ajout(vec3(0.92, 0.96, 1.0) * a, df_sky.w));
}
