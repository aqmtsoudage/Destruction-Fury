// Eau réaliste, partagée par la mer (cote_mer.gdshader), la rivière (bois_eau.gdshader) et la mare (pond.gdshader).
// Méthode et constantes du labo « Realistic water » de wobble-fx (dxu, licence MIT, texte en fin de fichier : les exports de Godot
// ne contiennent pas docs/licences) ; images calculées par tools/gen_eau.py. Mêmes formules que EAUF (docs/index.html).
// eau : dès Standard, dès High sur téléphone ; sinon l'eau calculée.
uniform bool eau = false;
uniform bool eau_hq = false;                                     // frange colorée des filets de lumière (xHigh)
uniform sampler2D eau_tex : filter_linear_mipmap_anisotropic, repeat_enable;       // pente des rides (r, g), filet de lumière (b)
uniform sampler2D ecume_tex : filter_linear_mipmap_anisotropic, repeat_enable;     // écume : trois tailles de bulles

float eau_h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

// Pente des rides : l'image à deux échelles qui se croisent ; plus fine qu'un pixel, elle s'aplanit d'elle-même.
vec2 eau_rides(vec2 p, float t) {
	vec2 a = texture(eau_tex, p * 0.19 + vec2(t * 0.017, -t * 0.031)).xy, b = texture(eau_tex, p.yx * 0.53 + vec2(-t * 0.047, t * 0.036)).xy;
	return vec2(1.0 - 2.0 * a.x, 2.0 * a.y - 1.0) * 0.6 + vec2(2.0 * b.y - 1.0, 1.0 - 2.0 * b.x) * 0.4;
}

// Lumière que les vagues rassemblent sur le fond : deux filets qui se croisent, seule leur rencontre se voit, les fils
// s'ouvrent et se ferment. Le rouge du fil est moins dévié que son bleu.
vec3 eau_filet(vec2 q, float t) {
	vec2 u = q * 0.29 + vec2(t * 0.012, t * 0.008), w = q.yx * 0.24 - vec2(t * 0.010, t * 0.014);
	float a = texture(eau_tex, u).b, b = texture(eau_tex, w).b;
	if (eau_hq) {
		return min(vec3(texture(eau_tex, u + 0.004).b, a, texture(eau_tex, u - 0.004).b), vec3(b));
	}
	return vec3(min(a, b));
}

// Écume à la présence c : l'image est haute là où les bulles se touchent ; coupée à 1 - c, elle va des fils rompus à une
// nappe percée de trous ronds. y : ombre et lumière des bulles.
vec2 eau_ecume(vec2 p, float c) {
	vec3 a = texture(ecume_tex, p * 0.18).rgb, b = texture(ecume_tex, mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p * 0.47).rgb;
	float h = a.r * 0.34 + b.r * 0.24 + a.g * 0.24 + b.g * 0.10 + b.b * 0.08;
	return vec2(smoothstep(1.0 - c * 0.95, 1.28 - c * 0.95, h + 0.12), 0.6 * b.b + 0.4 * a.g);
}

// Soleil sur l'eau : cœur et halo, puis de petits miroirs, un par case ; la case grandit avec le pixel (fp), deux tailles
// fondues l'une dans l'autre : les éclats gardent la même épaisseur à l'écran de près et de loin.
float eau_miroir(vec2 p, float z, vec3 v, vec3 n, vec3 l, float t, float fp) {
	vec2 c = floor(p / z), h = vec2(eau_h(c + 0.7), eau_h(c + 4.3)), q = p - (c + 0.3 + 0.4 * h) * z;
	float a = 6.2832 * (h.x + t * (0.35 + 0.5 * h.y));
	vec3 m = normalize(n + vec3(cos(a), 0.0, sin(a * 1.31 + h.y * 9.0)) * (0.05 + 0.17 * h.y));
	return smoothstep(0.988, 0.9995, dot(reflect(v, m), l)) * step(0.45, h.x) * (1.0 - smoothstep(0.25, 0.95, length(q) / fp));
}

float eau_soleil(vec2 p, vec3 v, vec3 n, vec3 l, float t, float fp) {
	float d = max(dot(reflect(v, n), l), 0.0), k = 0.2 * pow(d, 147.0) + 2.5 * pow(d, 1540.0);
	if (d < 0.85) {
		return k;                                                // presque aucun miroir n'est penché davantage
	}
	float g = log2(max(fp * 4.0, 0.02)), e = floor(g), f = g - e, z = exp2(e);
	fp = max(fp, 0.0001);
	return k + 3.2 * (eau_miroir(p, z, v, n, l, t, fp) * (1.0 - f) + eau_miroir(p, z * 2.0, v, n, l, t, fp) * f);
}

/*
wobble-fx (https://github.com/dxu/wobble-fx)

MIT License

Copyright (c) 2026 dxu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
