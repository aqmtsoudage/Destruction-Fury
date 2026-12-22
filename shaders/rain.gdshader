// Pluie (étape 7) : chaque goutte est un trait (2 sommets). Les sommets contiennent une graine
// (0 à 1) ; le shader les fait tomber dans une boîte de 48 x 28 x 48 m qui suit la caméra.
shader_type spatial;
// Le jeu web la dessine sans tonemap : df_untonemap redonne la même couleur à l'écran.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform, fog_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

#include "res://shaders/inc/untonemap.gdshaderinc"

uniform float t = 0.0;
uniform float amount = 0.0;
uniform vec2 wind = vec2(1.5, 0.6);
uniform bool skate = false;   // Skatepark : pluie seulement au-dessus de la piste centrale
global uniform vec4 df_sky;   // w : exposition

varying float va;

void vertex() {
	vec3 B = vec3(48.0, 28.0, 48.0);
	vec3 o = VERTEX * B;
	o.y -= t * 24.0;
	o.x += t * wind.x * 2.0;
	o.z += t * wind.y * 2.0;
	vec3 cam = INV_VIEW_MATRIX[3].xyz;
	vec3 w = cam + mod(o - cam, B) - B * 0.5;
	w += UV.x * vec3(-wind.x * 0.06, 1.0, -wind.y * 0.06);
	va = amount * 0.45 * (1.0 - UV.x * 0.75);
	if (skate && (abs(w.x) > 56.0 || abs(w.z) > 25.0)) {
		va = 0.0;
	}
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
}

void fragment() {
	ALBEDO = df_out(df_untonemap(vec3(0.78, 0.83, 0.9), df_sky.w));
	ALPHA = va;
}
