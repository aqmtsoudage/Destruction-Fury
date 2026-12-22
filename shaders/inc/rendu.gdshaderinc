// Couleurs selon le moteur de rendu. Les shaders du jeu calculent en linéaire (comme three.js). En Mobile et en
// Forward+, Godot attend ALBEDO et EMISSION en linéaire et convertit les « source_color ». En Compatibilité
// (OpenGL, navigateur), il les attend en sRGB et laisse les « source_color » telles quelles. Sans conversion, le sol
// et le décor y sortaient trop sombres et trop saturés.
//   df_in  : couleur « source_color » → linéaire          df_out : linéaire → ALBEDO ou EMISSION
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
vec3 df_in(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, vec3(lessThanEqual(c, vec3(0.04045))));
}
vec3 df_out(vec3 c) {
	c = max(c, vec3(0.0));
	return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}
#else
#define df_in(c) (c)
#define df_out(c) (c)
#endif
