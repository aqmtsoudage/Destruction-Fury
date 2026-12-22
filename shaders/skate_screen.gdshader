// Écrans géants du Skatepark : deux visuels de l'atlas (tuiles 2-3 et 4-5 de la rangée 7) qui se relaient par un
// balayage, un reflet lent en biais. on : allumage avant le départ (l'image monte du bas) ; gain : force lumineuse.
// COLOR.r : phase de l'écran. Aucune image du jeu n'y est retransmise.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform float t = 0.0;
uniform float on = 1.0;
uniform float gain = 1.5;

void fragment() {
	float cyc = fract(t / 16.0 + COLOR.r);
	float wipe = smoothstep(0.44, 0.5, cyc) - smoothstep(0.94, 1.0, cyc);
	vec2 uv = vec2((2.0 + clamp(UV.x, 0.004, 0.996) * 2.0) / 8.0, (7.0 + clamp(UV.y, 0.008, 0.992)) / 8.0);
	float sel = step(UV.x, wipe * 1.02 - 0.01);
	vec3 c = df_in(mix(texture(atlas, uv).rgb, texture(atlas, uv + vec2(0.25, 0.0)).rgb, sel));
	float edge = (1.0 - smoothstep(0.0, 0.012, abs(UV.x - wipe * 1.02 + 0.01))) * step(0.01, wipe) * step(wipe, 0.99);
	float sheen = 0.9 + 0.1 * sin((UV.x + UV.y * 0.35) * 5.0 - t * 0.5);
	float rev = clamp((on * 1.3 - (1.0 - UV.y)) / 0.3, 0.0, 1.0);
	ALBEDO = df_out((c * sheen + vec3(1.0, 0.72, 0.35) * edge * 0.6) * gain * rev + vec3(0.012, 0.016, 0.028));
}
