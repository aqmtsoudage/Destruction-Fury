// Traces dessinées dans la peinture du sol pendant le match (jeu web : seg, segB, scorch).
// COLOR0 va dans la couleur du sol, COLOR1 dans le relief (blit_rect_multi). Les traits sont
// composés dans l'ordre, comme des appels stroke() successifs sur le canvas du jeu web : le
// résultat est le même que si chaque trait était posé l'un après l'autre.
shader_type texture_blit;
render_mode blend_mix;

const int MAXS = 20;
uniform vec4 rect;             // rectangle dessiné : x, y, largeur, hauteur (pixels)
uniform int count = 0;
uniform vec4 pts[MAXS];        // trait : x0, y0, x1, y1 (pixels) ; brûlure : cx, cy, rayon
uniform vec4 cols[MAXS];       // couleur (0 à 1) et opacité
uniform vec4 prm[MAXS];        // x : largeur (px) ; y : 0 couleur, 1 relief ; z : 0 bouts plats, 1 bouts ronds, 2 brûlure

// Couverture d'un pixel par une bande de largeur w (d = distance au milieu de la bande).
float cov1d(float d, float w) {
	return clamp(min(d + 0.5, w * 0.5) - max(d - 0.5, -w * 0.5), 0.0, 1.0);
}

void blit() {
	vec2 p = rect.xy + UV * rect.zw;
	vec4 c0 = vec4(0.0);       // couleurs prémultipliées
	vec4 c1 = vec4(0.0);
	for (int i = 0; i < count; i++) {
		vec4 s = pts[i];
		vec4 q = prm[i];
		float cov = 0.0;
		if (q.z > 1.5) {
			// Dégradé radial : opacité de 100 % au centre à 0 au bord.
			cov = max(0.0, 1.0 - length(p - s.xy) / max(s.z, 0.001));
		} else {
			vec2 ab = s.zw - s.xy;
			float len = length(ab);
			vec2 pa = p - s.xy;
			if (q.z > 0.5) {
				float h = len > 0.0001 ? clamp(dot(pa, ab) / (len * len), 0.0, 1.0) : 0.0;
				cov = cov1d(length(pa - ab * h), q.x);
			} else if (len > 0.0001) {
				vec2 u = ab / len;
				float along = dot(pa, u);
				cov = cov1d(abs(pa.x * u.y - pa.y * u.x), q.x) * clamp(along + 0.5, 0.0, 1.0) * clamp(len - along + 0.5, 0.0, 1.0);
			}
		}
		float a = cols[i].a * cov;
		if (q.y < 0.5) {
			c0 = vec4(cols[i].rgb * a, a) + c0 * (1.0 - a);
		} else {
			c1 = vec4(cols[i].rgb * a, a) + c1 * (1.0 - a);
		}
	}
	COLOR0 = vec4(c0.a > 0.0 ? c0.rgb / c0.a : vec3(0.0), c0.a);
	COLOR1 = vec4(c1.a > 0.0 ? c1.rgb / c1.a : vec3(0.0), c1.a);
}
