// Le réveil du volcan : cendres fines dans l'air et rares étincelles. Un seul maillage de petits carrés ; chaque grain a une
// place tirée au hasard dans une boîte qui suit la caméra (VERTEX : place de 0 à 1 ; UV : coin ; UV2 : taille, phase), comme
// la neige d'Alaska. Leur nombre suit le panache (ph.x), jamais un rideau ; aucune dans le tunnel. Mêmes formules que le jeu web (volcanDecor).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"
#include "res://shaders/inc/volcan.gdshaderinc"

uniform vec3 box = vec3(44.0, 22.0, 44.0);
global uniform vec4 df_sky;

varying vec2 v_uv;
varying vec3 v_c;

void vertex() {
	vec3 cam = CAMERA_POSITION_WORLD;
	float f = UV2.y, spark = step(0.95, fract(f * 31.0));
	vec3 wd = mix(vec3(1.5, -0.55, -0.55), vec3(1.8, 0.35, -0.7), spark);
	vec3 p = VERTEX * box + wd * t * (0.7 + 0.6 * fract(f * 7.0));
	p += vec3(sin(t * 0.8 + f * 6.28), 0.3 * sin(t * 1.1 + f * 20.0), cos(t * 0.6 + f * 9.4)) * 0.6;
	p = mod(p - cam + box * 0.5, box) - box * 0.5 + cam;
	float d = length(p - cam);
	float on = step(fract(f * 13.0), mix(0.06, 1.0, smoothstep(0.30, 0.95, ph.x)));
	float a = on * smoothstep(box.x * 0.5, box.x * 0.3, d) * smoothstep(0.8, 2.6, d) * (1.0 - in_tun(p.xz)) * step(p.y, 9000.0);
	v_c = mix(vec3(0.25, 0.225, 0.24) + vec3(0.13, 0.05, 0.01) * ph.y * fl.w, vec3(1.0, 0.42, 0.10) * (0.35 + 0.5 * ph.y), spark) * a;
	v_uv = UV * 2.0 - 1.0;
	vec4 vp = VIEW_MATRIX * vec4(p, 1.0);
	vp.xy += v_uv * max(UV2.x * mix(1.0, 0.7, spark), d * 0.0012) * on;
	POSITION = PROJECTION_MATRIX * vp;
}

void fragment() {
	ALBEDO = df_out(ak_ajout(v_c * (1.0 - smoothstep(0.25, 1.0, dot(v_uv, v_uv))), df_sky.w));
}
