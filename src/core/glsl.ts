// Shared GLSL: scene uniforms, noise, grunge layers, sun and key shadows, parallax-corrected room, the inlaid floor.
import * as THREE from 'three';

/** One uniform block shared (by reference) with every material in the scene. */
export const U = {
  uTime: { value: 0 }, uFrame: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) },
  // the key: sun in the golden hall, a theatre lantern on the cornice in the evening. Its own shadow map follows the instrument
  uShadow: { value: null as THREE.Texture | null }, uKeyVP: { value: new THREE.Matrix4() }, uKeyPos: { value: new THREE.Vector3(20, 18, -36) }, uKeyDir: { value: new THREE.Vector3(0, -1, 0) }, uKeyColor: { value: new THREE.Color(0, 0, 0) }, uKeyCone: { value: new THREE.Vector4(.99, .995, 14, 32) }, uKeySize: { value: .7 }, uShadowOn: { value: 1 }, uKeyFall: { value: 0 },   // cone: cosines of outer and inner edge, near, far. fall: squared distance at which a near source has its full strength, 0 for the sun
  // the hall seen from the sun: orthographic, static. x on, y half extent (m), z depth range (m), w apparent size of the sun
  uSunMap: { value: null as THREE.Texture | null }, uSunVP: { value: new THREE.Matrix4() }, uSunK: { value: new THREE.Vector4(0, 12, 40, .016) },
  // reflections: two room captures with weights, overall gain, and the capture taken inside the case (gain in w)
  uEnvA: { value: null as THREE.Texture | null }, uEnvB: { value: null as THREE.Texture | null }, uEnvL: { value: null as THREE.Texture | null }, uEnvW: { value: new THREE.Vector4(1, 0, 1, 1) }, uEnvP: { value: new THREE.Vector2(1, 0) }, uEnvLod: { value: new THREE.Vector2(6, 5) }, uLB0: { value: new THREE.Vector3(-.74, .86, -1.42) }, uLB1: { value: new THREE.Vector3(.76, 1.75, 1.08) }, uLP: { value: new THREE.Vector3(-.02, 1.03, .22) },
  uHallW: { value: new THREE.Vector2(1, 0) }, uFloorL: { value: null as THREE.Texture | null }, uFloorM: { value: new THREE.Vector2(1, 1) },   // baked light: golden, evening
  uG: { value: null as THREE.Texture | null }, uS: { value: null as THREE.Texture | null },
  uOcc: { value: null as THREE.Texture | null }, uOccLo: { value: new THREE.Vector3() }, uOccHi: { value: new THREE.Vector3(1, 1, 1) }, uPianoInv: { value: new THREE.Matrix4() },
  uCardP: { value: 1 }, uCard: { value: 1 },                                                                                         // how plainly polished things mirror the softboxes: 1 on the black stage, a trace in the hall
  uFill: { value: new THREE.Vector4(0, 3, 6, 0) },                                                              // the bounce card beside the camera: position, power
  uGhost: { value: 0 }, uMirror: { value: 0 }, tLid: { value: null as THREE.Texture | null }, uLidM: { value: new THREE.Matrix4() }, uLidP: { value: new THREE.Vector4(0, 1, 0, -99) }, uLidK: { value: new THREE.Vector2(.004, 1) },      // mirror of the lid, on whichever side one is looking at. lidK: how far above the plane it still holds (the front lid folded back lies on top), and its share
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

/** wear and dirt, painted as layers of masks. g0: prints, scratches, dust. g1: patina clouds, pits, swirls. g2: brushed grain, chips, smears */
export const GRUNGE = /* glsl */`
uniform mediump sampler2DArray uG, uS;
vec3 gr(float l, vec2 u){ return texture(uG, vec3(u, l)).rgb; }
vec3 gr3(float l, vec3 p, vec3 n){ vec3 w = pow(abs(n), vec3(6.)); w /= w.x + w.y + w.z; return gr(l, p.yz) * w.x + gr(l, p.xz + .37) * w.y + gr(l, p.xy + .71) * w.z; }
/** tangent xy, height */
vec3 sf(float l, vec2 u){ vec3 t = texture(uS, vec3(u, l)).rgb; return vec3(t.rg * 2. - 1., t.b); }
mat3 cotan(vec3 N, vec3 p, vec2 uv){ vec3 a = dFdx(p), b = dFdy(p); vec2 da = dFdx(uv), db = dFdy(uv); vec3 bp = cross(b, N), ap = cross(N, a), T = bp * da.x + ap * db.x, B = bp * da.y + ap * db.y; float m = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); return mat3(T * m, B * m, N); }
`;

export const SCENE = /* glsl */`
uniform float uTime, uFrame, uKeySize, uShadowOn, uKeyFall, uGhost, uMirror; uniform vec2 uRes, uHallW, uEnvLod;
uniform highp sampler2D uShadow, uSunMap; uniform mat4 uKeyVP, uSunVP; uniform vec3 uKeyPos, uKeyDir, uKeyColor; uniform vec4 uKeyCone, uSunK, uEnvW; uniform vec2 uEnvP;
uniform vec4 uFill; uniform float uCard, uCardP; uniform vec3 uOccLo, uOccHi, uLB0, uLB1, uLP; uniform highp sampler3D uOcc;
${NOISE}
/** bounce cards: darker corners are printed up, hot spots held back, and the warm cast of so many bounces is eased towards neutral */
vec3 fill(vec3 l, float k, float n){ float y = dot(l, vec3(.2126, .7152, .0722)); l = mix(l, y * vec3(1.05, 1., .90), n); return l * pow(max(y, .015) * 1.05, -k); }
/** k: the stone was cleaned to three quarters white after the bake, so much more of the afternoon comes back off it. At night the walls are held down and the instrument keeps the light;
    what is left of the day still comes in through the same windows, cool against the candles */
vec3 baked(vec3 a, vec3 b, vec2 k){ return fill(a, .30, .30) * k.x * uHallW.x + (fill(b, .02, .24) * k.y + a * vec3(.30, .43, .78) * .07) * uHallW.y; }
float keyLin(float d){ float n = uKeyCone.z, f = uKeyCone.w; return n * f / (f - d * (f - n)); }
/** soft shadow of the instrument at world position p */
float keyShadow(vec3 p, vec3 n, float phi, int taps){
  if (uShadowOn < .5) return 1.;
  vec4 c = uKeyVP * vec4(p + n * .0022, 1.); vec3 s = c.xyz / c.w * .5 + .5; if (any(lessThan(s.xy, vec2(.002))) || any(greaterThan(s.xy, vec2(.998))) || c.w <= 0.) return 1.;
  float z = c.w, halfW = c.w / KEYFOV; float block = 0., cnt = 0.; float sr = uKeySize * .06 / halfW * clamp(20. / z, .5, 2.);
  for (int i = 0; i < 10; i++){ vec2 o = vogel(i, 10, phi) * sr; float d = keyLin(textureLod(uShadow, s.xy + o, 0.).r); if (d < z - .004){ block += d; cnt += 1.; } }
  if (cnt < .5) return 1.; block /= cnt; float pen = clamp(uKeySize * (z - block) / block, .0016, .14) / (2. * halfW), lit = 0.;
  float bias = .0025 + pen * halfW * .35;
  for (int i = 0; i < taps; i++){ vec2 o = vogel(i, taps, phi) * pen; lit += step(z - bias, keyLin(textureLod(uShadow, s.xy + o, 0.).r)); }
  return lit / float(taps); }
/** sun through the windows: percentage-closer soft shadow of the whole hall. Most of the room is in the umbra, which ends the search early */
float sunShadow(vec3 p, vec3 n, float phi, int taps){
  if (uSunK.x < .5) return 1.;
  vec3 s = (uSunVP * vec4(p + n * .014, 1.)).xyz * .5 + .5; if (any(lessThan(s, vec3(.001))) || any(greaterThan(s, vec3(.999)))) return 1.;
  float block = 0., cnt = 0., sr = .085 / (2. * uSunK.y), eps = .016 / uSunK.z; for (int i = 0; i < 8; i++){ float d = textureLod(uSunMap, s.xy + vogel(i, 8, phi) * sr, 0.).r; if (d < s.z - eps) { block += d; cnt += 1.; } }
  if (cnt < .5) return 1.; if (cnt > 7.5) return 0.; float pen = clamp((s.z - block / cnt) * uSunK.z * uSunK.w * .5, .004, .085) / (2. * uSunK.y), lit = 0.;
  for (int i = 0; i < taps; i++) lit += step(s.z - eps, textureLod(uSunMap, s.xy + vogel(i, taps, phi + .7) * pen, 0.).r); return lit / float(taps); }
float sunTap(vec3 p){ if (uSunK.x < .5) return 1.; vec3 s = (uSunVP * vec4(p, 1.)).xyz * .5 + .5; return any(lessThan(s.xy, vec2(.001))) || any(greaterThan(s.xy, vec2(.999))) ? 1. : step(s.z - .0004, textureLod(uSunMap, s.xy, 0.).r); }
vec3 keyLight(vec3 p, out vec3 L){ vec3 d = uKeyPos - p; float l2 = dot(d, d); L = d * inversesqrt(l2); return uKeyColor * smoothstep(uKeyCone.x, uKeyCone.y, dot(-L, uKeyDir)) * (uKeyFall > 0. ? min(uKeyFall / l2, 60.) : 1.); }
/** the room was captured at (0, 1.3, 0): intersect rotunda, dome and floor so reflections slide correctly */
vec3 parallax(vec3 p, vec3 d){
  const float R = 9.55, YD = 13.2, SY = 1.75; vec2 q = p.xz; float a = max(dot(d.xz, d.xz), 1e-6), b = dot(q, d.xz), k = min(dot(q, q) - R * R, -1e-3); float t = (-b + sqrt(max(b * b - a * k, 0.))) / a; vec3 h = p + d * t;
  if (d.y < -1e-4) { float tf = -p.y / d.y; if (tf > 0. && tf < t) h = p + d * tf; }
  if (h.y > YD) { vec3 o = (p - vec3(0., YD, 0.)) * vec3(1., SY, 1.), e = d * vec3(1., SY, 1.); float A = dot(e, e), B = dot(o, e), C = dot(o, o) - R * R; h = p + d * (-B + sqrt(max(B * B - A * C, 0.))) / A; }
  return normalize(h - vec3(0., 1.3, 0.)); }
/** SH-L1 ambient visibility of the assembled instrument. p in piano space (m), n in piano space */
vec4 occAt(vec3 p){ vec3 u = (p - uOccLo) / (uOccHi - uOccLo); vec3 e = min(u, 1. - u); float in_ = smoothstep(-.02, .04, min(e.x, min(e.y, e.z))); vec4 o = texture(uOcc, clamp(u, 0., 1.)); return mix(vec4(1., 0., 0., 0.), vec4(o.r, o.gba - .5), in_); }
`.replace('KEYFOV', '(uKeyVP[1][1] == 0. ? 1. : length(vec3(uKeyVP[0][0], uKeyVP[1][0], uKeyVP[2][0])))');

/** the floor, inside out: compass star in five stones, gilded ring, crimson carpet, gilded egg-and-dart ring, dark slabs with pale joints.
    kind: 0 cream 1 rosso 2 nero 3 brass 4 giallo 5 verde 6 carpet 7 slab */
export const FLOOR_PATTERN = /* glsl */`
const float TAU = 6.2831853;
void pattern(vec2 p, out float kind, out float jd, out vec2 id){
  float r = length(p), th = atan(p.y, p.x) / TAU + .5; kind = 2.; jd = 1.; id = vec2(floor(r * 3.), 0.);
  if (r < .20) { kind = 4.; jd = .20 - r; }
  else if (r < .225) { kind = 3.; jd = min(r - .20, .225 - r); }
  else if (r < 1.52) { float s = th * 16., a = fract(s) - .5, m = mod(floor(s), 2.), f = 1. - abs(a) * 2., e = m < .5 ? .34 + 1.12 * f : .30 + .62 * f, d = (e - r) * .62; if (d > 0.) { kind = a > 0. ? (m < .5 ? 0. : 4.) : (m < .5 ? 1. : 0.); id = vec2(floor(s * 2.), 1.); } jd = min(abs(d), d > 0. ? min(abs(a), .5 - abs(a)) * TAU / 16. * r : 1.); }
  else if (r < 1.545) { kind = 3.; jd = min(r - 1.52, 1.545 - r); }
  else if (r < 1.86) { float s = th * 40.; vec2 q = vec2((fract(s) - .5) * TAU / 40. * r, r - 1.7025); float d = 1. - abs(q.x) / .112 - abs(q.y) / .135; kind = d > .16 ? 0. : d > .07 ? 3. : 2.; id = vec2(floor(s), 2.); jd = abs(d - .11) * .08; }
  else if (r < 1.885) { kind = 3.; jd = min(r - 1.86, 1.885 - r); }
  else if (r < 2.245) { float s = th * 24., w = TAU / 24. * r; vec2 q = abs(vec2((fract(s) - .5) * w, r - 2.065)); float d = min(w * .5 - .055 - q.x, .115 - q.y); kind = d > .012 ? 5. : d > 0. ? 3. : 1.; id = vec2(floor(s), 3.); jd = min(abs(d), .5 * w - q.x); }
  else if (r < 2.27) { kind = 3.; jd = min(r - 2.245, 2.27 - r); }
  else if (r < 2.60) { float s = th * 32.; kind = 2.; id = vec2(floor(s), 4.); jd = min(fract(s), 1. - fract(s)) * TAU / 32. * r; }
  else if (r < 5.70) { kind = 6.; }
  else { float q = (r - 5.70) / 1.36, row = floor(q), N = 24. + row * 6., s = th * N + mod(row, 2.) * .5, w = TAU / N * r; vec2 f = vec2(min(fract(s), 1. - fract(s)) * w, min(fract(q), 1. - fract(q)) * 1.36); float e = min(f.x, f.y), c = f.x + f.y; id = vec2(floor(s), row + 5.); kind = e < .034 ? 0. : 7.; if (c < .15) { kind = c < .135 ? 1. : 3.; id.y += 9.; jd = abs(c - .1425); } else jd = abs(e - .034); }
}
`;
/** cheap version for reflections of the floor in lacquer */
export const FLOOR_LITE = /* glsl */`
uniform mediump sampler2DArray uFloorL; uniform vec2 uFloorM;
vec3 floorLight(vec2 p){ vec2 u = p / 21.4 + .5; vec3 a = texture(uFloorL, vec3(u, 0.)).rgb, b = texture(uFloorL, vec3(u, 1.)).rgb; a *= a; b *= b; return baked(a * a * uFloorM.x, b * b * uFloorM.y, vec2(1.27, .80)); }
vec3 stone(float k){ return k < .5 ? vec3(.62, .54, .42) : k < 1.5 ? vec3(.25, .10, .06) : k < 2.5 ? vec3(.035) : k < 3.5 ? vec3(.62, .42, .17) : k < 4.5 ? vec3(.52, .345, .155) : k < 5.5 ? vec3(.055, .072, .055) : k < 6.5 ? vec3(.235, .02, .022) : vec3(.135, .125, .11); }
`;
