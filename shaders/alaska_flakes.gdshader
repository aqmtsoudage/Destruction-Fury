// Arène Alaska : neige légère (scripts/arena/alaska_decor.gd). Un seul maillage de petits carrés ; chaque flocon a une
// place tirée au hasard dans une boîte qui suit la caméra (VERTEX : place de 0 à 1 ; UV : coin ; UV2 : taille, phase).
// Les flocons dérivent dans le vent, s'allument en traversant les faisceaux des projecteurs (masts) et les phares de
// la voiture suivie (head), restent à peine visibles ailleurs : jamais un rideau. Mêmes formules que AKN (jeu web).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"

uniform vec3 box = vec3(46.0, 24.0, 46.0);
uniform vec3 wind = vec3(1.5, -1.15, 0.45);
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
	// Chutes de neige : flocons plus nombreux, plus gros, plus rapides, couchés par le vent.
	vec3 wd = wind * vec3(1.0 + 1.6 * fall, 1.0 + 0.9 * fall, 1.0 + 1.6 * fall);
	vec3 p = VERTEX * box + wd * TIME * (0.8 + 0.4 * fract(ph * 7.0));
	p.xz += vec2(sin(TIME * 0.7 + ph * 6.28), cos(TIME * 0.55 + ph * 9.4)) * (0.4 + 0.5 * fall);
	p = mod(p - cam + box * 0.5, box) - box * 0.5 + cam;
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
	float on = step(fract(ph * 13.0), 0.25 + 0.75 * fall);
	v_a = (base * (1.0 + 1.6 * fall) + 0.62 * min(lit, 1.4)) * fade * on;
	v_uv = UV * 2.0 - 1.0;
	float sz = max(UV2.x * (1.0 + 0.9 * fall), dist * 0.0013) * on;
	vec4 vp = VIEW_MATRIX * vec4(p, 1.0);
	vp.xy += v_uv * sz;
	POSITION = PROJECTION_MATRIX * vp;
}

void fragment() {
	float a = v_a * (1.0 - smoothstep(0.25, 1.0, dot(v_uv, v_uv)));
	ALBEDO = df_out(ak_ajout(vec3(0.92, 0.96, 1.0) * a, df_sky.w));
}
