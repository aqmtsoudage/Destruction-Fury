// Mare du Champ de maïs (scripts/arena/mais_decor.gd) : eau trouble qui reflète le ciel affiché (les photos de
// Weather, donc aussi le front et ses éclairs), rides poussées par la rafale. Dès Standard (eau) : rides par plaques, vase vue au
// bord avant que l'eau trouble ne l'avale, ligne sombre du maïs sous le ciel reflété (inc/eau.gdshaderinc). Même calcul que
// la mare de docs/index.html, qui la dessine sans courbe de tons : df_untonemap redonne ses couleurs à l'écran.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, world_vertex_coords;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/sky_pano.gdshaderinc"
#include "res://shaders/inc/front.gdshaderinc"
#include "res://shaders/inc/eau.gdshaderinc"

varying vec3 v_w;
varying float v_edge;

void vertex() {
	v_w = VERTEX;
	v_edge = UV.x;                // 0 au centre, 1 au bord
}

void fragment() {
	vec2 p = v_w.xz;
	float t = TIME;
	vec2 w = df_front2.xy;
	vec3 v = normalize(v_w - CAMERA_POSITION_WORLD);
	if (eau) {
		vec2 a2 = texture(eau_tex, (p - w * t * 0.22) * 0.42 + vec2(t * 0.02, -t * 0.013)).xy, b2 = texture(eau_tex, p.yx * 1.15 - w.yx * t * 0.5).xy;
		float pa = smoothstep(0.42, 0.58, texture(eau_tex, p * 0.055 - w * t * 0.03).x);
		vec2 sl = (vec2(1.0 - 2.0 * a2.x, 2.0 * a2.y - 1.0) * 0.6 + vec2(2.0 * b2.y - 1.0, 1.0 - 2.0 * b2.x) * 0.4) * (0.09 + (0.15 + 0.22 * df_front.w) * pa) * (1.0 - smoothstep(0.93, 1.0, v_edge));
		vec3 n2 = normalize(vec3(-sl.x, 1.0, -sl.y)), r2 = reflect(v, n2);
		r2.y = max(r2.y, 0.02);
		r2 = normalize(r2);
		float f2 = 0.05 + 0.95 * pow(1.0 - clamp(dot(-v, n2), 0.0, 1.0), 3.0), g = mix(1.0, 0.55, df_front2.z);
		float d = 0.34 * (1.0 - smoothstep(0.45, 1.0, v_edge + (a2.x - 0.5) * 0.06));
		vec3 tr = exp(-d * (1.0 / max(-refract(v, n2, 0.752).y, 0.35) + 1.0) * vec3(4.2, 5.4, 8.5));
		vec3 c = (vec3(0.15, 0.105, 0.065) * (0.7 + 0.6 * b2.x) * tr + vec3(0.050, 0.048, 0.022) * (1.0 - tr)) * g;
		c = df_untonemap(pow(c, vec3(0.4545)), df_sky.w);
		float h = 0.09 + 0.10 * textureLod(eau_tex, vec2(atan(r2.x, r2.z) * 1.11408, 0.31), 1.0).y;
		vec3 s = mix(df_untonemap(pow(vec3(0.030, 0.031, 0.012) * g * (0.6 + 3.0 * r2.y), vec3(0.4545)), df_sky.w), df_sky_linear(r2, df_sky.w), smoothstep(h - 0.02, h + 0.03, r2.y));
		ALBEDO = df_out(mix(c, s, f2));
		ALPHA = 1.0 - 0.75 * smoothstep(0.93, 1.0, v_edge);
	} else {
		float a = 0.005 + 0.016 * df_front.w;
		vec3 n = normalize(vec3(
			a * (sin(dot(p, vec2(3.9, 7.3)) - t * 2.3) + sin(dot(p, w) * 13.0 - t * 6.4 + sin(p.x * 2.7)) * 1.2), 1.0,
			a * (cos(dot(p, vec2(-6.7, 4.1)) - t * 2.1) + sin(dot(p, w) * 19.0 - t * 8.2 + sin(p.y * 3.3)) * 0.9)));
		vec3 r = reflect(v, n);
		r.y = max(r.y, 0.02);
		float f = 0.16 + 0.84 * pow(1.0 - clamp(-v.y, 0.0, 1.0), 2.0);
		vec3 mud = vec3(0.030, 0.026, 0.016) * mix(1.0, 0.5, df_front2.z);
		ALBEDO = df_out(mix(mud, df_sky_linear(normalize(r), df_sky.w), f));
		ALPHA = mix(0.94, 0.55, smoothstep(0.82, 1.0, v_edge));
	}
}
