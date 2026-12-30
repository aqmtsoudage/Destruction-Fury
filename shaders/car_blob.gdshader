// Ombre de contact sous les voitures (jeu web : BLOBM, MeshBasicMaterial noir avec blob.png
// comme masque alpha, transparent, sans écriture de profondeur, polygonOffset -2).
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, blend_mix, shadows_disabled;
#ifdef CREUX
stencil_mode read, compare_equal, 1;          // sable à grains (Arena.creux) : sur le sol seul, jamais sur un pneu enfoncé
#endif

uniform sampler2D blob : filter_linear_mipmap, repeat_disable;
instance uniform float opacity = 0.72;

void vertex() {
	// Petit décalage vers la caméra (polygonOffset) pour ne pas se mêler au sol.
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	v.xyz *= 0.998;
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = texture(blob, UV).g * opacity;
}
