// Rochers de l'aire de l'Alaska, modèles détaillés (High et au-delà ; scripts/arena/alaska_decor.gd) : la couleur du
// sommet porte la roche (veines, pied sombre) ; le grain, les fissures, le lichen et la neige posée sur les replats
// sont calculés au pixel, avec leur relief. Même calcul que rockM (akRk) dans docs/index.html. La couleur du sommet
// arrive en sRGB, comme dans le fichier, et passe en linéaire ici (8 bits linéaires marqueraient le pied sombre).
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
#include "res://shaders/inc/rendu.gdshaderinc"

uniform float fresh = 0.0;                    // neige fraîche (Weather.snow) : elle gagne les pentes

varying vec3 v_w;
varying vec3 v_n;
varying vec3 v_c;

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}

// x : relief (fissures en creux), y : fissure (1 au fond), z : grain fin.
vec3 rk(vec3 p) {
	vec2 a = p.xz * 1.7 + p.y * vec2(0.9, 1.4), b = vec2(p.x - p.z * 0.6, p.y * 1.5 + p.z * 0.5);
	float n1 = vn2(a), n2 = vn2(b * 4.3 + 5.0), n3 = vn2(a * 9.1 + 9.0), w = vn2(a * 0.5 + 3.0);
	// Fissures : deux familles de plans presque parallèles, à peine ondulées, interrompues par endroits.
	float cr = max((1.0 - smoothstep(0.0, 0.016, abs(fract(dot(p, vec3(0.33, 0.21, 0.52)) + w * 0.55) - 0.5))) * step(0.42, vn2(b * 0.33 + 31.0)),
			(1.0 - smoothstep(0.0, 0.02, abs(fract(dot(p, vec3(0.62, -0.44, 0.27)) + w * 0.4 + 0.3) - 0.5))) * step(0.5, vn2(a * 0.27 + 17.0)) * 0.8);
	return vec3(n1 * 0.45 + n2 * 0.3 + n3 * 0.25 - cr * 0.6, cr, n2 * 0.5 + n3 * 0.5);
}

void vertex() {
	v_w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
	v_c = mix(pow((COLOR.rgb + 0.055) / 1.055, vec3(2.4)), COLOR.rgb / 12.92, vec3(lessThanEqual(COLOR.rgb, vec3(0.04045))));
}

void fragment() {
	vec3 k = rk(v_w), c = v_c;
	float up = normalize(v_n).y;
	float fd = 1.0 - smoothstep(40.0, 110.0, length(VERTEX));      // au loin, grain et fissures passeraient sous le pixel
	c *= mix(1.03, 0.7 + 0.5 * k.x + 0.2 * k.z, fd) * (1.0 - 0.5 * k.y * fd);
	// Cristaux clairs du granit, de près seulement.
	c *= 1.0 + (step(0.72, hs2(floor(v_w.xz * 46.0 + v_w.y * 31.0))) * 0.5 - 0.12) * fd * (1.0 - smoothstep(8.0, 26.0, length(VERTEX)));
	c = mix(c, c * vec3(1.22, 1.16, 0.82), smoothstep(0.6, 0.8, vn2(v_w.xz * 0.7 + v_w.y * 0.9 + 40.0)) * 0.4 * (1.0 - k.y));
	// Neige : posée sur les replats (bord découpé par le relief), tassée dans les fissures peu pentues, givre sur le grain.
	float sn = smoothstep(0.46, 0.62, up + (k.x - 0.5) * 0.34 * fd + fresh * 0.22);
	sn = max(sn, k.y * smoothstep(0.1, 0.45, up) * 0.7 * fd);
	sn = max(sn, smoothstep(0.3, 0.9, k.z) * smoothstep(-0.1, 0.5, up) * 0.18 + fresh * 0.35 * smoothstep(-0.2, 0.4, up));
	sn = clamp(sn, 0.0, 1.0);
	ALBEDO = df_out(mix(c, vec3(0.245, 0.29, 0.4) * (0.9 + 0.14 * k.z) * mix(0.8, 1.0, smoothstep(0.2, 0.9, sn)), sn));
	ROUGHNESS = mix(0.93, 0.82, sn);
	SPECULAR = 0.3;
	if (fd > 0.0) {
		// Relief : pente de rk entre pixels voisins, appliquée à la normale (vue) ; la neige reste lisse.
		vec3 sx = dFdx(VERTEX), sy = dFdy(VERTEX);
		float hx = rk(v_w + dFdx(v_w)).x - k.x, hy = rk(v_w + dFdy(v_w)).x - k.x;
		vec3 nn = normalize(NORMAL);
		vec3 r1 = cross(sy, nn), r2 = cross(nn, sx);
		float det = dot(sx, r1);
		NORMAL = normalize(abs(det) * nn - sign(det) * (hx * r1 + hy * r2) * 0.13 * fd * (1.0 - sn));
	}
}
