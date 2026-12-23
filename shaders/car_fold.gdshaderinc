// Morceau porté par un ouvrant ou une pièce (car_damage.gd : _support), garnitures (car_part) et vitres (car_glass) :
// son nœud est dans le groupe de l'ouvrant ; lpos_off rend la position d'origine du sommet (bosses), pfold le pli du
// capot ou du coffre (comme car_paint), dent_k = 0 sur une pièce rigide (déplacée en bloc par car_damage.gd).
#ifndef LOT
uniform vec3 lpos_off = vec3(0.0);
uniform vec4 pfold = vec4(0.0);
uniform float dent_k = 1.0;
#endif

// Même pli que car_paint.gdshader (fold_rot).
void fold_rot(inout vec3 v, inout vec3 n, float zc, float sg, float a, float z0) {
	float w = smoothstep(-0.05, 0.1, (z0 - zc) * sg);
	float an = a * w;
	float c = cos(an);
	float s = sin(an);
	float dz = (v.z - zc) * sg;
	float nz = n.z * sg;
	float vy = v.y * c + dz * s;
	float vz = dz * c - v.y * s;
	float ny = n.y * c + nz * s;
	float nz2 = nz * c - n.y * s;
	v.y = vy;
	v.z = zc + sg * vz;
	n.y = ny;
	n.z = sg * nz2;
}

void fold_vertex(inout vec3 v, inout vec3 n, vec4 pf) {
	if (pf.y != 0.0 || pf.w != 0.0) {
		float sg = pf.x < 0.0 ? -1.0 : 1.0;
		float z0 = v.z;
		fold_rot(v, n, pf.x + sg * pf.z, sg, pf.w, z0);
		fold_rot(v, n, pf.x, sg, pf.y, z0);
	}
}
