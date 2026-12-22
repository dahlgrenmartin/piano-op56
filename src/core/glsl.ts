// Shared GLSL: scene uniforms, noise, parallax-corrected environment, percentage-closer soft shadows.
import * as THREE from 'three';

/** One uniform block shared (by reference) with every material in the scene. */
export const U = {
  uTime: { value: 0 }, uFrame: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) },
  uShadow: { value: null as THREE.Texture | null }, uKeyVP: { value: new THREE.Matrix4() }, uKeyPos: { value: new THREE.Vector3(1.2, 27, 1) }, uKeyDir: { value: new THREE.Vector3(0, -1, 0) },
  uKeyColor: { value: new THREE.Color(0, 0, 0) }, uKeyCone: { value: new THREE.Vector4(0.99, 0.995, 14, 32) }, uKeySize: { value: 0.9 }, uShadowOn: { value: 1 },
  uEnvB: { value: null as THREE.Texture | null }, uEnvW: { value: new THREE.Vector3(1, 0, 1) },        // day, night, overall reflection gain
  uHallW: { value: new THREE.Vector3(1, 1, 0) },                                                      // baked light weights: day, shaft bounce, night
  uOcc: { value: null as THREE.Texture | null }, uOccLo: { value: new THREE.Vector3() }, uOccHi: { value: new THREE.Vector3(1, 1, 1) }, uPianoInv: { value: new THREE.Matrix4() },
  uPorcelain: { value: 0 }, uWipe: { value: new THREE.Vector4(0, 1, 0, -10) },                           // finish wipe: plane normal + offset
  uGhost: { value: 0 }, uMirror: { value: 0 }, uFloorAmb: { value: new THREE.Vector3() }, tLid: { value: null as THREE.Texture | null }, uLidM: { value: new THREE.Matrix4() }, uLidP: { value: new THREE.Vector4(0, 1, 0, -99) },
};

export const NOISE = /* glsl */`
float ign(vec2 p, float f){ p += 5.588238 * mod(f, 64.0); return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
float h12(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec2 h22(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
float vnoise(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec2 s = vec2(0., 113.);
  #define HN(o) fract(sin(dot(i + o, vec3(127.1, 311.7, 74.7))) * 43758.5453)
  return mix(mix(mix(HN(vec3(0,0,0)), HN(vec3(1,0,0)), f.x), mix(HN(vec3(0,1,0)), HN(vec3(1,1,0)), f.x), f.y), mix(mix(HN(vec3(0,0,1)), HN(vec3(1,0,1)), f.x), mix(HN(vec3(0,1,1)), HN(vec3(1,1,1)), f.x), f.y), f.z); }
vec2 vogel(int i, int n, float phi){ float r = sqrt((float(i) + .5) / float(n)), t = float(i) * 2.39996323 + phi; return r * vec2(cos(t), sin(t)); }
vec2 octE(vec3 n){ n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 e = n.z >= 0. ? n.xy : (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); return e * .5 + .5; }
vec3 octD(vec2 e){ e = e * 2. - 1.; vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); return normalize(n); }
float lumi(vec3 c){ return dot(c, vec3(.2126, .7152, .0722)); }
`;

export const SCENE = /* glsl */`
uniform float uTime, uFrame, uKeySize, uShadowOn, uPorcelain, uGhost, uMirror; uniform vec2 uRes;
uniform highp sampler2D uShadow; uniform mat4 uKeyVP; uniform vec3 uKeyPos, uKeyDir, uKeyColor; uniform vec4 uKeyCone, uWipe;
uniform vec3 uEnvW, uHallW, uOccLo, uOccHi; uniform highp sampler3D uOcc;
${NOISE}
float keyLin(float d){ float n = uKeyCone.z, f = uKeyCone.w; return n * f / (f - d * (f - n)); }
/** soft shadow of the oculus shaft at world position p */
float keyShadow(vec3 p, vec3 n, float phi, int taps){
  if (uShadowOn < .5) return 1.;
  vec4 c = uKeyVP * vec4(p + n * .0022, 1.); vec3 s = c.xyz / c.w * .5 + .5; if (any(lessThan(s.xy, vec2(0.))) || any(greaterThan(s.xy, vec2(1.)))) return 1.;
  float z = c.w, halfW = c.w / uKeyVP_f(); float block = 0., cnt = 0.; float sr = uKeySize * .06 / halfW;
  for (int i = 0; i < 10; i++){ vec2 o = vogel(i, 10, phi) * sr; float d = keyLin(textureLod(uShadow, s.xy + o, 0.).r); if (d < z - .004){ block += d; cnt += 1.; } }
  if (cnt < .5) return 1.; block /= cnt; float pen = clamp(uKeySize * (z - block) / block, .0016, .14) / (2. * halfW), lit = 0.;
  float bias = .0025 + pen * halfW * .35;
  for (int i = 0; i < taps; i++){ vec2 o = vogel(i, taps, phi) * pen; lit += step(z - bias, keyLin(textureLod(uShadow, s.xy + o, 0.).r)); }
  return lit / float(taps); }
vec3 keyLight(vec3 p, out vec3 L){ L = normalize(uKeyPos - p); float c = dot(-L, uKeyDir); return uKeyColor * smoothstep(uKeyCone.x, uKeyCone.y, c); }
/** probe was captured at (0,1.15,0): intersect the rotunda (cylinder + dome + floor) so reflections slide correctly */
vec3 parallax(vec3 p, vec3 d){
  const float R = 9.6, YD = 9.1, RD = 8.6; vec2 q = p.xz; float a = max(dot(d.xz, d.xz), 1e-6), b = dot(q, d.xz), k = dot(q, q) - R * R; float t = (-b + sqrt(max(b * b - a * k, 0.))) / a; vec3 h = p + d * t;
  if (d.y < -1e-4) { float tf = -p.y / d.y; if (tf > 0. && tf < t) h = p + d * tf; }
  if (h.y > YD) { vec3 o = p - vec3(0., YD, 0.); float bb = dot(o, d), cc = dot(o, o) - RD * RD; h = p + d * (-bb + sqrt(max(bb * bb - cc, 0.))); }
  return normalize(h - vec3(0., 1.15, 0.)); }
/** SH-L1 ambient visibility of the assembled instrument. p in piano space (m), n in piano space */
vec4 occAt(vec3 p){ vec3 u = (p - uOccLo) / (uOccHi - uOccLo); vec3 e = min(u, 1. - u); float in_ = smoothstep(-.02, .04, min(e.x, min(e.y, e.z))); vec4 o = texture(uOcc, clamp(u, 0., 1.)); return mix(vec4(1., 0., 0., 0.), vec4(o.r, o.gba - .5), in_); }
`.replace('uKeyVP_f()', '(uKeyVP[1][1] == 0. ? 1. : length(vec3(uKeyVP[0][0], uKeyVP[1][0], uKeyVP[2][0])))');

export const FLOOR_PATTERN = /* glsl */`
const float TAU = 6.2831853;
// returns kind (0 white, 1 grey, 2 nero, 3 brass) + distance to nearest joint (m) + slab id
void pattern(vec2 p, out float kind, out float jd, out vec2 id){
  float r = length(p), th = atan(p.y, p.x); float t16 = (th / TAU + .5) * 16.; kind = 0.; jd = 1.; id = vec2(0.);
  if (r < 1.02) { float k = 8.; float a = fract((th / TAU) * k) - .5; float edge = .42 + .56 * (1. - abs(a) * 2.); float d = (edge - r) * .7; kind = r < .16 ? 3. : (d > 0. ? (a > 0. ? 2. : 0.) : 1.); jd = min(abs(d), min(abs(r - .16), min(abs(a), .5 - abs(a)) * TAU / k * r)); jd = min(jd, 1.02 - r); id = vec2(floor(th / TAU * 16.) + 60., d > 0. ? 1. : 2.); }
  else if (r < 1.10) { kind = 3.; jd = min(r - 1.02, 1.10 - r); }
  else if (r < 1.46) { kind = 2.; jd = min(min(r - 1.10, 1.46 - r), abs(fract(t16) - .5) < .5 ? min(fract(t16), 1. - fract(t16)) * TAU / 16. * r : 1.); id = vec2(floor(t16), 9.); }
  else if (r < 2.98) { float N = 32., K = N / TAU; float a = N * th / TAU + K * log(r / 1.46), b = N * th / TAU - K * log(r / 1.46); vec2 c = floor(vec2(a, b)); float par = mod(c.x + c.y, 2.); kind = par < .5 ? 0. : 1.; vec2 f = vec2(fract(a), fract(b)); f = min(f, 1. - f); jd = min(min(f.x, f.y) * TAU * r / N * .7071, min(r - 1.46, 2.98 - r)); id = c + 200.; }
  else if (r < 3.02) { kind = 3.; jd = min(r - 2.98, 3.02 - r); }
  else if (r < 3.42) { float s = th / TAU * 32.; kind = 2.; jd = min(min(r - 3.02, 3.42 - r), min(fract(s), 1. - fract(s)) * TAU / 32. * r); id = vec2(floor(s), 30.); }
  else if (r < 3.46) { kind = 3.; jd = min(r - 3.42, 3.46 - r); }
  else if (r < 6.72) { float N = 48., K = N / TAU; float a = N * th / TAU + K * log(r / 3.46), b = N * th / TAU - K * log(r / 3.46); vec2 c = floor(vec2(a, b)); float par = mod(c.x + c.y, 2.); kind = par < .5 ? 0. : 1.; vec2 f = vec2(fract(a), fract(b)); f = min(f, 1. - f); jd = min(min(f.x, f.y) * TAU * r / N * .7071, min(r - 3.46, 6.72 - r)); id = c + 500.; }
  else if (r < 6.76) { kind = 3.; jd = min(r - 6.72, 6.76 - r); }
  else if (r < 7.22) { float s = th / TAU * 64.; kind = 2.; jd = min(min(r - 6.76, 7.22 - r), min(fract(s), 1. - fract(s)) * TAU / 64. * r); id = vec2(floor(s), 72.); }
  else if (r < 9.18) { float s = t16; float f = fract(s); kind = 0.; float w = TAU / 16. * r; float e = min(f, 1. - f) * w; jd = min(e, min(r - 7.22, 9.18 - r)); id = vec2(floor(s), 80.); if (e < .24 && r > 7.4 && r < 9.0) { kind = 2.; jd = min(jd, .24 - e); id.y = 81.; } }
  else { float s = th / TAU * 96. , q = (r - 9.18) / .74; float o = mod(floor(q), 2.) * .5; float f = fract(s + o), g = fract(q); kind = mod(floor(s + o) + floor(q), 2.) < .5 ? 1. : 0.; jd = min(min(f, 1. - f) * TAU / 96. * r, min(g, 1. - g) * .74); id = vec2(floor(s + o), floor(q) + 90.); }
}
`;
