// Lecture le long du grand axe du pixel : deux prises, quatre quand il dépasse deux fois le petit. Aussi nette qu'une lecture
// anisotrope à dérivées explicites, pour bien moins cher. gx, gy : dérivées de u ; n : côté de l'image (pixels).
// Même calcul dans docs/index.html (TX2).
vec3 tx2(sampler2D img, vec2 u, vec2 gx, vec2 gy, float n) {
	float a = dot(gx, gx), b = dot(gy, gy), len = sqrt(max(a, b));
	float w = abs(gx.x * gy.y - gx.y * gy.x) / max(len, 1e-9);
	vec2 m = a > b ? gx : gy;
	if (len < w * 2.0) {
		float l = log2(max(w, len * 0.5) * n) - 0.25;
		return (textureLod(img, u - m * 0.25, l).rgb + textureLod(img, u + m * 0.25, l).rgb) * 0.5;
	}
	float l = log2(max(w, len * 0.25) * n) - 0.25;
	return (textureLod(img, u - m * 0.375, l).rgb + textureLod(img, u - m * 0.125, l).rgb
		+ textureLod(img, u + m * 0.125, l).rgb + textureLod(img, u + m * 0.375, l).rgb) * 0.25;
}
