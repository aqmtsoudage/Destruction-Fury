// Mare du Champ de maïs (scripts/arena/mais_decor.gd) : eau trouble qui reflète le ciel affiché (les photos de
// Weather, donc aussi le front et ses éclairs), rides poussées par la rafale. Même calcul que PONDG (docs/index.html).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/front.gdshaderinc"

varying vec3 v_w;
varying float v_edge;

void vertex() {
	v_w = VERTEX;
	v_edge = UV.x;                // 0 au centre, 1 au bord
}

void fragment() {
	vec2 p = v_w.xz;
	float t = TIME, a = 0.005 + 0.016 * df_front.w;
	vec2 w = df_front2.xy;
	vec3 n = normalize(vec3(
		a * (sin(dot(p, vec2(3.9, 7.3)) - t * 2.3) + sin(dot(p, w) * 13.0 - t * 6.4 + sin(p.x * 2.7)) * 1.2), 1.0,
		a * (cos(dot(p, vec2(-6.7, 4.1)) - t * 2.1) + sin(dot(p, w) * 19.0 - t * 8.2 + sin(p.y * 3.3)) * 0.9)));
	vec3 v = normalize(v_w - CAMERA_POSITION_WORLD);
	vec3 r = reflect(v, n);
	r.y = max(r.y, 0.02);
	float f = 0.16 + 0.84 * pow(1.0 - clamp(-v.y, 0.0, 1.0), 2.0);
	vec3 mud = vec3(0.030, 0.026, 0.016) * mix(1.0, 0.5, df_front2.z);
	ALBEDO = df_out(mix(mud, df_sky_linear(normalize(r), df_sky.w), f));
	ALPHA = mix(0.94, 0.55, smoothstep(0.82, 1.0, v_edge));
}
