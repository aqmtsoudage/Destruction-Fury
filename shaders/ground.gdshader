// Sol des arènes : atlas 2 x 2 (herbe, goudron, boue, sable) mélangé par la couleur des sommets.
// COLOR.r = boue, COLOR.g = goudron, COLOR.b = sable ; le reste est de l'herbe.
// Étape 7 : sol mouillé par la pluie (plus sombre et brillant), flaques et ronds de gouttes.
shader_type spatial;
render_mode cull_back;

uniform sampler2D atlas_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float tiles_per_meter = 0.22;
uniform vec3 sand_tint = vec3(1.0);   // teinte de la terre battue (Dôme)
uniform float wet = 0.0;              // sol mouillé (0 à 1)
uniform float rain = 0.0;             // force de la pluie (ronds dans les flaques)
uniform float rain_t = 0.0;           // horloge des ronds
uniform sampler2D ripples : filter_linear, repeat_disable;   // 16 images de ronds (4 x 4)

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hs2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hs2(i), hs2(i + vec2(1.0, 0.0)), f.x), mix(hs2(i + vec2(0.0, 1.0)), hs2(i + vec2(1.0, 1.0)), f.x), f.y);
}
vec2 rip_n(vec2 p, float f) {
	f = mod(f, 16.0);
	vec2 u = (vec2(mod(f, 4.0), 3.0 - floor(f * 0.25)) + clamp(fract(p), vec2(0.004), vec2(0.996))) * 0.25;
	return texture(ripples, u).rg * 2.0 - 1.0;
}

// Lit la case (cell) de l'atlas en répétant la texture sans couture de mipmap.
vec4 tile(sampler2D tex, vec2 uv, vec2 cell) {
	vec2 g = uv * 0.5;
	vec2 f = clamp(fract(uv), vec2(0.004), vec2(0.996)) * 0.5 + cell * 0.5;
	return textureGrad(tex, f, dFdx(g), dFdy(g));
}

void fragment() {
	vec2 uv = world_pos.xz * tiles_per_meter;
	float mud = clamp(COLOR.r, 0.0, 1.0);
	float tar = clamp(COLOR.g, 0.0, 1.0);
	float sand = clamp(COLOR.b, 0.0, 1.0);

	vec3 a = tile(atlas_albedo, uv, vec2(0.0, 0.0)).rgb;
	vec3 n = tile(atlas_normal, uv, vec2(0.0, 0.0)).rgb;
	float r = 0.92;
	if (mud > 0.001) {
		a = mix(a, tile(atlas_albedo, uv * 0.7, vec2(0.0, 1.0)).rgb, smoothstep(0.0, 0.6, mud));
		n = mix(n, tile(atlas_normal, uv * 0.7, vec2(0.0, 1.0)).rgb, smoothstep(0.0, 0.6, mud));
		r = mix(r, 0.62, mud);
	}
	if (sand > 0.001) {
		a = mix(a, tile(atlas_albedo, uv, vec2(1.0, 1.0)).rgb * sand_tint, sand);
		n = mix(n, tile(atlas_normal, uv, vec2(1.0, 1.0)).rgb, sand);
	}
	if (tar > 0.001) {
		a = mix(a, tile(atlas_albedo, uv * 1.3, vec2(1.0, 0.0)).rgb, tar);
		n = mix(n, tile(atlas_normal, uv * 1.3, vec2(1.0, 0.0)).rgb, tar);
		r = mix(r, 0.82, tar);
	}
	if (wet > 0.001) {
		// Flaques dans les creux du bruit, sol assombri et lisse (jeu web : uWet, gWt).
		float pm = smoothstep(0.52, 0.7, vn2(world_pos.xz * 0.09 + 7.0)) * wet;
		a *= 1.0 - 0.28 * wet - 0.22 * pm;
		float wt = max(wet * 0.7, pm);
		r = mix(r, 0.13, wt);
		n = mix(n, vec3(0.5, 0.5, 1.0), pm * 0.8);
		if (rain > 0.02 && wt > 0.25) {
			float dc = length(world_pos - CAMERA_POSITION_WORLD);
			if (dc < 32.0) {
				float fr = floor(fract(rain_t * 1.1) * 16.0);
				vec2 rn = rip_n(world_pos.xz / 0.6, fr) + rip_n(world_pos.xz / 0.43 + 7.3, fr + 7.0) * 0.8;
				rn *= 1.3 * rain * smoothstep(0.25, 0.6, wt) * (1.0 - dc / 32.0);
				n.xy += rn * 0.3;
			}
		}
	}
	ALBEDO = a;
	NORMAL_MAP = n;
	ROUGHNESS = r;
}
