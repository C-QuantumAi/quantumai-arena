#include "sprite_lib.frag.glsl"
// QuantumAI Arena — motes: floating particles (embers, sparks, dust, stars, rain, blown sand, petals, feathers).
// Space is cut into cells that drift with the wind, one particle per cell, in several depths; each wanders, turns and glows on its own.
// param 0,1 painting size  2,3 wind px/s  4 cell px  5 size px  6 how many (0-1)  7 kind (0 glow, 1 streak along the wind, 2 turning leaf)
//       8-10 colour  11 wander (0-1)  12 twinkle (0-1)  13 depths (1-4)  14 solid (0 light, 1 paint)  15 fades out: >0 towards the top, <0 towards the bottom
vec4 rnd(vec2 c, float k) {
	vec3 p = fract(vec3(c.xyx + k * 7.31) * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((vec4(p.xxyz) + vec4(p.yzzx)) * vec4(p.zyxy));
}
void main(void) {
	float T = sTime / 60.0;
	vec2 uv = ikemenSpriteUV(), S = vec2(param[0], param[1]), P = uv * S, W = vec2(param[2], param[3]);
	vec2 dir = normalize(W + vec2(0.0001, 0.0)), side = vec2(-dir.y, dir.x);
	vec3 rgb = vec3(0.0); float cover = 0.0;
	int n = int(param[13]);
	for (int i = 0; i < n; i++) {
		float near = 1.0 / (1.0 + 0.62 * float(n - 1 - i));                    // 1 = closest, smaller = further away
		vec2 q = P - W * T * (0.45 + 0.55 * near) + vec2(float(i) * 311.0, float(i) * 173.0);
		vec2 cell = vec2(param[4]) * (0.55 + 0.45 * near);
		if (param[7] > 0.5 && param[7] < 1.5) { q = vec2(dot(q, side), dot(q, dir)); cell *= vec2(1.0, 3.4); }
		vec2 id = floor(q / cell); vec4 r = rnd(id, float(i) + 1.0);
		if (r.x > param[6]) continue;
		vec2 c = 0.5 + (vec2(r.y, r.z) - 0.5) * 0.30 + param[11] * 0.17 * vec2(sin(T * (0.6 + r.w) + r.y * 40.0), cos(T * (0.5 + r.y) + r.z * 40.0));
		vec2 d = (q / cell - id - c) * cell;
		float sz = param[5] * (0.45 + 0.55 * near) * (0.55 + 0.9 * r.w * r.w), k;
		vec3 col = vec3(param[8], param[9], param[10]);
		float tw = 1.0 - param[12] * (0.5 + 0.5 * sin(T * (1.7 + 3.3 * r.z) + r.y * 60.0));
		if (param[7] < 0.5) {
			float a = length(d);
			k = smoothstep(sz + 0.8, sz * 0.35, a) + 0.34 * exp(-a * a / (sz * sz * 9.0));
			col = mix(col, vec3(1.0), smoothstep(sz, 0.0, a) * 0.55);
		} else if (param[7] < 1.5) {
			float L = cell.y * (0.10 + 0.12 * r.w), y = abs(d.y);
			k = smoothstep(sz + 0.7, 0.0, abs(d.x)) * smoothstep(L, L * 0.15, y);
		} else {
			float an = T * (r.y - 0.5) * 2.2 + r.z * 6.28, fl = 0.30 + 0.70 * abs(cos(T * (0.8 + r.w) + r.y * 20.0));   // turns and flutters
			vec2 e = vec2(d.x * cos(an) + d.y * sin(an), d.y * cos(an) - d.x * sin(an)) / vec2(sz * 2.3, sz * fl);
			e.y -= 0.30 * e.x * e.x - 0.15;                                      // slightly curled
			k = smoothstep(1.15, 0.75, length(e));
			col *= 0.72 + 0.40 * fl + 0.12 * e.y;
		}
		k *= tw * (0.35 + 0.65 * near);
		rgb += (1.0 - cover * param[14]) * col * k; cover += k * (1.0 - cover);
	}
	float f = param[15] > 0.0 ? smoothstep(0.0, param[15], uv.y) : (param[15] < 0.0 ? smoothstep(0.0, -param[15], 1.0 - uv.y) : 1.0);
	FragColor = vec4(rgb * f * alpha * mult + add * cover * param[14], cover * f * alpha * param[14]);
}
