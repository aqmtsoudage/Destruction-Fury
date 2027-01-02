// Neige repoussée. Les deux maillages échantillonnent le même carreau
// en coordonnées monde. La coupure de l'azimut est dans la falaise sud.
uniform sampler2D bank_tex : filter_linear_mipmap_anisotropic, repeat_enable;

vec2 bank_uv(vec3 p) {
	vec2 a = p.xz / vec2(100.0, 78.0);
	return vec2(20.0 * atan(a.x, a.y), (0.87 * p.y + 0.59 * length(p.xz)) / 4.2);
}

// Lumière diffuse de la neige à l'abri du talus, en couleur affichée.
// Le grain rompt le front du dépôt des deux côtés de la jonction.
vec4 bank_powder(vec3 texel, float weight, float day, float detail) {
	float light = texel.b - 0.52;
	float edge = weight + (light * 1.65 + texel.g - 0.5) * detail * weight * (1.0 - weight);
	vec3 sky = mix(vec3(0.47, 0.59, 0.74), vec3(0.70, 0.75, 0.85), day);
	vec3 grain = vec3(1.0, 0.8, 0.54) * (light * 0.41 + (texel.g - 0.5) * 0.26);
	return vec4(sky + grain * detail, smoothstep(0.0, 1.0, edge));
}
