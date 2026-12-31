// Même atlas et même projection de part et d'autre de la rubalise.
// Les lentilles d'air et la base des fractures sont vues à travers la glace (indice 1,31).
uniform sampler2D ice_depth_map : filter_linear_mipmap, repeat_enable;

vec3 ice_layers(vec2 p, vec3 eye, float open_water, out vec3 relief) {
	vec2 uv = p / 12.0;
	vec2 ray = eye.xz * inversesqrt(0.7161 + eye.y * eye.y);
	vec2 offset = ray * mix(0.27, 0.11, open_water) / 12.0;
	vec3 face = texture(ice_depth_map, uv).rgb;
	vec3 deep = texture(ice_depth_map, uv - offset).rgb;
	vec3 mid = texture(ice_depth_map, uv - 0.41 * offset).rgb;
	vec2 rotated = vec2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8);
	vec3 fog_ice = texture(ice_depth_map, rotated / 33.0 + 0.37).rgb;
	float cloud = smoothstep(0.24, 0.82, fog_ice.b * 0.72 + deep.b * 0.28);
	float gas = mid.g + 0.46 * deep.g + 0.15 * fog_ice.g;
	float fissure = face.r + 0.54 * mid.r + 0.28 * deep.r + 0.32 * fog_ice.r;
	float frost = clamp(0.85 * gas + fissure * (0.54 + 0.53 * cloud), 0.0, 1.0);
	vec3 bed = mix(vec3(0.025, 0.145, 0.235), vec3(0.018, 0.055, 0.095), open_water);
	vec3 water = mix(bed, vec3(0.28, 0.59, 0.66), cloud * (0.64 - 0.37 * open_water));
	relief = vec3((vec2(face.b, fog_ice.b) - 0.5) * 0.108, frost);
	return mix(water, vec3(0.79, 0.94, 0.99), frost);
}

// Reflet du front du glacier à 198 m, adouci par la diffusion sous la surface.
vec3 ice_sky(vec3 sky, vec3 p, vec3 reflected, float frost) {
	float t = (198.0 - p.z) / max(reflected.z, 0.01);
	float x = p.x + t * reflected.x;
	float h = 29.0 + 4.0 * sin(x * 0.19) + 2.0 * sin(x * 0.68);
	float front = (1.0 - smoothstep(76.0, 100.0, abs(x - 8.0))) * step(0.0, t) * step(0.0, reflected.z);
	float base = 1.0 - smoothstep(h - 6.0, h + 4.0, t * reflected.y);
	return sky * mix(vec3(1.0), vec3(0.46, 0.73, 0.94), front * base) * (1.0 - frost * 0.58);
}

vec3 blue_wall(vec3 p, vec3 n, vec3 albedo) {
	vec2 uv = vec2(dot(p.xz, vec2(0.052, 0.034)), p.y * 0.014);
	vec3 vein = texture(ice_depth_map, uv).rgb;
	vec3 bands = texture(ice_depth_map, vec2(uv.x * 0.18, p.y * 0.049 + vein.b * 0.07 + 0.08 * sin(p.x * 0.11))).rgb;
	float light = clamp(0.56 + 0.34 * n.x + 0.37 * n.y + 0.72 * (vein.b - 0.5) + 0.56 * (bands.b - 0.5), 0.0, 1.0);
	vec3 crystal = mix(vec3(0.07, 0.26, 0.43), vec3(0.82, 1.07, 1.09), light);
	crystal *= 0.81 + 0.34 * smoothstep(-1.0, 12.0, p.y);
	return mix(albedo, crystal + vec3(0.38, 0.35, 0.27) * vein.r, 0.9 * (1.0 - smoothstep(0.38, 0.89, n.y)));
}
