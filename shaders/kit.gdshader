// Accessoires des modes Fury et Nawak et du garage (béliers, pointes, pots, yeux, missiles...).
// COLOR.rgb = teinte (sRGB, couleurs MAT du jeu web), COLOR.a = rugosité, UV.x = métal.
shader_type spatial;
#include "res://shaders/inc/rendu.gdshaderinc"

void fragment() {
	vec3 c = COLOR.rgb;
	ALBEDO = df_out(mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, step(c, vec3(0.04045))));
	ROUGHNESS = COLOR.a;
	METALLIC = UV.x;
}
