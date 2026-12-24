// Une promenade dans les bois : nappes de la cascade. UV : m en travers, m vers le bas ; COLOR : r densité, g écume, b hasard.
// L'eau accélère en tombant : les fils s'étirent. Mêmes formules que boWater (cascade) dans docs/index.html.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
#include "res://shaders/inc/bois.gdshaderinc"

uniform float fv = 0.0;                       // la cascade se dévoile : lumière et brume montent

void fragment() {
	float s = UV.y * 0.16 + sqrt(max(UV.y, 0.0) * 0.35);
	float a = vn2(vec2(UV.x * 1.1 + COLOR.b * 9.0, s * 1.6 - b_t * 2.1)), b = vn2(vec2(UV.x * 3.4 + COLOR.b * 31.0, s * 2.7 - b_t * 3.3)), c = vn2(vec2(UV.x * 9.0, s * 4.2 - b_t * 4.6));
	float d = a * 0.45 + b * 0.35 + c * 0.2, k = COLOR.r * (1.0 - 0.3 * COLOR.g);
	float al = smoothstep(0.72 - 0.62 * k, 0.98 - 0.55 * k, d + 0.18 * COLOR.g) * smoothstep(0.0, 0.12, COLOR.r);
	vec3 li = b_am * 0.5 + b_su * (0.27 + 0.3 * fv);
	float st = smoothstep(0.34, 0.74, d + COLOR.g * 0.16);
	ALBEDO = df_out(mix(vec3(0.2, 0.29, 0.32), vec3(0.84, 0.89, 0.88), st) * li * (0.72 + 0.4 * d));
	ALPHA = clamp(al * 0.97, 0.0, 1.0);
}
