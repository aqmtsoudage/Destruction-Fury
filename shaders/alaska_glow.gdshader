// Arène Alaska : lumières en couleur affichée (scripts/arena/alaska_decor.gd), ajoutées telles quelles à l'image.
// mode 0 : surface qui émet (fenêtres, lampes, panneaux des projecteurs) ; mode 1 : halo rond face à la caméra
// (une instance par lampe : INSTANCE_CUSTOM.x = taille en mètres, .y = nature : 2 = balise rouge au battement lent, 3 à 6 = phases de la cheminée).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"

uniform int mode = 0;
uniform float gain = 1.0;
global uniform vec4 df_sky;

varying vec2 v_uv;
varying float v_k;

void vertex() {
	v_uv = UV * 2.0 - 1.0;
	v_k = 1.0;
	if (mode == 1) {
		vec3 c = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float sz = INSTANCE_CUSTOM.x;
		if (INSTANCE_CUSTOM.y > 2.5) {
			float t = fract(TIME * 0.13 + (INSTANCE_CUSTOM.y - 3.0) * 0.25);
			c.y += t * 3.85;
			c.z += t * (2.05 + 0.43 * sin(TIME * 1.2 + 5.0 * t));
			sz = 0.82 + 1.78 * t;
			v_k = smoothstep(0.0, 0.11, t) * (1.0 - smoothstep(0.28, 1.0, t));
		} else if (INSTANCE_CUSTOM.y > 1.5) {
			v_k = 0.35 + 0.65 * smoothstep(0.2, 1.0, sin(TIME * 1.1 + c.x));
		}
		vec4 vp = VIEW_MATRIX * vec4(c, 1.0);
		// Loin, le halo garde une taille visible (les chalets de la station restent des points de lumière chaude).
		sz = max(sz, -vp.z * 0.004);
		vp.xy += v_uv * sz;
		POSITION = PROJECTION_MATRIX * vp;
	}
}

void fragment() {
	float a = gain * v_k;
	if (mode == 1) {
		float d = dot(v_uv, v_uv);
		a *= exp(-d * 5.5) * (1.0 - smoothstep(0.7, 1.0, d));
	}
	ALBEDO = df_out(ak_ajout(min(COLOR.rgb * a, vec3(0.95)), df_sky.w));
}
