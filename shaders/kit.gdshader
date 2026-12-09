// Accessoires des modes Fury et Nawak (béliers, pointes, pots, yeux, missiles...).
// COLOR.rgb = teinte (sRGB), COLOR.a = rugosité ; peu rugueux = métal (chrome, acier).
shader_type spatial;

void fragment() {
	ALBEDO = COLOR.rgb * COLOR.rgb;
	ROUGHNESS = COLOR.a;
	METALLIC = COLOR.a < 0.4 ? 0.9 : 0.3;
}
