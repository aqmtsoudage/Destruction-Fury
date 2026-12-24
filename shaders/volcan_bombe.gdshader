// Le réveil du volcan : bombes de lave en vol (VolcanBombs), lumière ajoutée à l'image. Deux carrés par bombe : UV2.y = 0 la
// tête incandescente, 1 la traînée étirée entre sa place et celle qu'elle occupait un instant plus tôt. UV2.x : emplacement ;
// UV : côté (-1 à 1), avancée le long de la traînée. Même vol que VolcanData.bomb_at ; mêmes formules que le jeu web (VOB).
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled, blend_add, depth_draw_never;
#include "res://shaders/inc/rendu.gdshaderinc"
#include "res://shaders/inc/untonemap.gdshaderinc"
#include "res://shaders/inc/alaska_ajout.gdshaderinc"

uniform vec4 bomb[32];      // place de l'impact, instant (s)
uniform vec4 fly[32];       // durée du vol (s), taille (m)
uniform float now = 0.0;
uniform float g = 17.0;
uniform vec3 crater = vec3(-170.0, 262.0, 1030.0);
global uniform vec4 df_sky;

varying vec2 v_uv;
varying vec4 v_c;           // couleur, 1 pour la traînée

vec3 at(vec3 to, float d, float s) {
	return mix(crater, to, s / d) + vec3(0.0, 0.5 * g * s * (d - s), 0.0);
}

void vertex() {
	int i = int(UV2.x + 0.5);
	vec4 b = bomb[i];
	float d = fly[i].x, sz = fly[i].y, s = now - (b.w - d);
	float on = step(0.0, s) * step(s, d);
	vec4 a = VIEW_MATRIX * vec4(at(b.xyz, d, s), 1.0);
	float z = max(-a.z, 0.1);
	vec4 q = VIEW_MATRIX * vec4(at(b.xyz, d, max(s - 0.32 - 0.6 * smoothstep(150.0, 700.0, z), 0.0)), 1.0);
	float k = on * smoothstep(0.0, 0.2, s) * smoothstep(1.0, 5.0, z) * (1.0 - 0.35 * clamp((z - 160.0) / 1400.0, 0.0, 1.0));
	vec4 p = a;
	v_uv = UV;
	if (UV2.y < 0.5) {
		v_uv.y = UV.y * 2.0 - 1.0;
		p.xy += v_uv * max(sz * 2.6, z * 0.0062);
		v_c = vec4(vec3(1.0, 0.60, 0.22) * k, 0.0);
	} else {
		on *= step(q.z, -1.0);
		vec2 n = q.xy / max(-q.z, 0.1) - a.xy / z;
		n = normalize(vec2(-n.y, n.x) + vec2(1e-6, 0.0));
		p = mix(a, q, UV.y);
		p.xy += n * UV.x * max(sz * 1.2, -p.z * 0.0026) * mix(1.0, 0.35, UV.y);
		v_c = vec4(mix(vec3(1.0, 0.58, 0.20), vec3(0.85, 0.14, 0.03), UV.y) * k * on, 1.0);
	}
	POSITION = on > 0.5 ? PROJECTION_MATRIX * p : vec4(2.0, 2.0, 2.0, 1.0);
}

void fragment() {
	float d = dot(v_uv, v_uv);
	float a = v_c.a < 0.5 ? exp(-d * 5.0) * (1.0 - smoothstep(0.7, 1.0, d)) : exp(-v_uv.x * v_uv.x * 4.0) * (1.0 - smoothstep(0.6, 1.0, abs(v_uv.x))) * pow(1.0 - v_uv.y, 1.3);
	ALBEDO = df_out(ak_ajout(min(v_c.rgb * a, vec3(0.95)), df_sky.w));
}
