// Materials for the instrument, layered the way a texture artist builds them: base, grain, patina, edge wear, cavity grime, scratches, prints, dust.
// MeshPhysicalMaterial supplies the BRDF. Everything around it is ours: the hall captured as light, a second capture from inside the case,
// a visibility volume that decides which of the two a ray meets, the sun through two shadow maps, and G-buffer outputs.
import * as THREE from 'three';
import type { Tex } from './assets';
import { FLOOR_LITE, FLOOR_PATTERN, GRUNGE, SCENE, U } from './glsl';

export interface Spec { color: [number, number, number]; metal?: number; rough: number; sheen?: [number, number, number]; sheenRough?: number; ior?: number; code?: string; coat?: [number, number]; defines?: string[]; /** numbers for a program that several materials share: up to three vec4, uMa, uMb, uMc */ p?: number[][] }

// ---- layers ---------------------------------------------------------------------------------------------------------------
// In scope for `code`: c albedo, r roughness, m metalness, uvm (metres), P / pn position and normal in the assembled piano, vLoc / vLN in the part itself,
// wE worn edge, wA cavity (1 open), up (faces the ceiling), v1 a random number per copy
const LAYERS = /* glsl */`
float wE = 0., wA = 1., v1 = .5, up = 0.; vec2 TU, TX, TY;
void plane(vec3 q, vec3 n){ vec3 a = abs(n), x = dFdx(q), y = dFdy(q); if (a.z >= max(a.x, a.y)) { TU = q.xy; TX = x.xy; TY = y.xy; } else if (a.x > a.y) { TU = q.yz; TX = x.yz; TY = y.yz; } else { TU = q.xz; TX = x.xz; TY = y.xz; } TU += h22(vec2(vInst, 3.7)) * 3.; }
vec3 tG(float l, float k){ return textureGrad(uG, vec3(TU * k, l), TX * k, TY * k).rgb; }
vec3 tS(float l, float k){ vec3 t = textureGrad(uS, vec3(TU * k, l), TX * k, TY * k).rgb; return vec3(t.rg * 2. - 1., t.b); }
vec3 bend(vec3 N, vec2 d, vec2 a, vec2 b){ vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition), bp = cross(py, N), ap = cross(N, px), T = bp * a.x + ap * b.x, B = bp * a.y + ap * b.y; float q = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); return normalize(N + T * q * d.x + B * q * d.y); }
/** bare metal that has been handled for years. k tiles per metre, scr scratches, tar tarnish of colour tc, dirt in the corners */
vec2 metalWear(inout vec3 c, inout float r, inout float m, float k, float scr, float tar, vec3 tc, float dirt){
  vec3 a = tG(0., k), b = tG(1., k * .43), d = tG(2., k * 1.3); float t = clamp(smoothstep(.30, .85, b.r + (1. - wA) * .45) * .75 + b.g * .35, 0., 1.) * tar;
  c = mix(c, c * tc, t); r += t * .15 + a.r * .11 + b.g * .07 + (d.r - .5) * .06; float s = a.g * scr; r += s * .20; c *= 1. - s * .16;
  float w = wE * smoothstep(.15, .75, d.g * .6 + d.b * .5 + .25); c = mix(c, min(c * 1.22 + .02, vec3(.97)), w * .7); r = mix(r, .27, w * .55);
  float g = clamp((1. - wA) * 1.35 * (.45 + b.r) - .12, 0., 1.) * dirt + a.b * a.b * up * .35 * uDust; c = mix(c, vec3(.042, .032, .022), g * .82); r = mix(r, .78, g * .75); m *= 1. - g * .7; return vec2(a.g - .15, d.r - .5) * vec2(.05 * scr, .03); }
`;
const metal = (k: number, scr: number, tar: number, tc: string, dirt: number, extra = '') => /* glsl */`{ plane(vLoc, vLN); vec2 nd = metalWear(c, r, m, ${k.toFixed(2)}, ${scr.toFixed(2)}, ${tar.toFixed(2)}, ${tc}, ${dirt.toFixed(2)}); normal = bend(normal, nd, TX, TY); ${extra} }`;
// Materials of one family share one program and bring their numbers as uniforms. Each program costs a browser on Windows about half a second on the first visit
/** uMa: tiles, scratches, tarnish, dirt. uMb: tarnish colour. uMc: a cast skin (tiles, relief, gloss) and how leaden it is */
const METAL = /* glsl */`{ plane(vLoc, vLN); vec2 nd = metalWear(c, r, m, uMa.x, uMa.y, uMa.z, uMb.rgb, uMa.w); normal = bend(normal, nd, TX, TY);
  if (uMc.x > 0.) { vec3 s = tS(2., uMc.x); normal = bend(normal, s.rg * uMc.y, TX, TY); r += (s.b - .5) * uMc.z; c = mix(c, vec3(.33, .33, .32), smoothstep(.4, .9, s.b) * .3 * uMc.w); m *= 1. - .1 * uMc.w; } }`;
/** wood layer l at `k` tiles per metre, per-copy offset, pores and tone; `own` replaces the scan's roughness by a finish */
const woodOf = (l: string, k: string, n: string, rough: string, extra = '') => /* glsl */`{ vec2 u = uvm * ${k} + h22(vec2(vInst, 1.3)); vec3 w = texture(uW, vec3(u, ${l})).rgb, q = texture(uV, vec3(u, ${l})).rgb; float l0 = lumi(w); c *= w; r = ${rough} + (q.b - .5) * .34; normal = bend(normal, (q.rg * 2. - 1.) * ${n}, dFdx(uvm), dFdy(uvm)); c *= mix(vec3(.88, .85, .80), vec3(1.07, 1.05, 1.02), v1);
  plane(vLoc, vLN); vec3 a = tG(0., 5.), b = tG(1., 2.1), d = tG(2., 6.3); float hold = wE * smoothstep(.2, .8, b.r + d.b * .5); c = mix(c, c * vec3(.62, .52, .42), hold * .5); r = mix(r, r * .74, hold * .6); c *= 1. - a.g * .14; c = mix(c, c * vec3(.80, .74, .66), smoothstep(.45, .95, b.r) * .35); float g = clamp((1. - wA) * 1.2 - .1, 0., 1.); c = mix(c, vec3(.05, .036, .024), g * .55); r = mix(r, .85, g * .5); ${extra} }`;
const PLIES = /* glsl */`float k_ = P.z * uMb.x, f_ = fract(k_), pl = smoothstep(0., .07, f_) * smoothstep(1., .93, f_) + smoothstep(.55, .85, abs(pn.z)); pl = min(pl, 1.); float id_ = h12(vec2(floor(k_), 1.7)); c *= mix(vec3(.30, .21, .15), vec3(1.), pl) * mix(.74, 1.12, mix(id_, .6, smoothstep(.55, .85, abs(pn.z))));`;
/** uMa: layer, tiles, grain, roughness. uMb: plies per metre, the soundboard's dust, the darkened maple */
const WOOD = woodOf('uMa.x', 'uMa.y', 'uMa.z', 'uMa.w', /* glsl */`if (uMb.x > 0.) { ${PLIES} } if (uMb.y > .5) { float du = up * uDust * (smoothstep(.2, .95, a.b) * .6 + .12 + (1. - wA) * .5); c = mix(c, vec3(.40, .365, .31), clamp(du * .30, 0., .45)); r = mix(r, .85, clamp(du * .5, 0., .6)); c = mix(c, c * vec3(1.02, .93, .78), .5); } if (uMb.z > .5) { c = mix(c, vec3(.030, .030, .032), smoothstep(.35, .9, d.b) * .45 * up); }`);
/** felt: matted fibre at two scales, bobbles, dust and moth-grey age */
const feltOf = (n: string, dustK: string, extra = '') => /* glsl */`{ plane(vLoc, vLN); vec3 a = tS(0., 26.), b = tS(0., 9.); float h = a.b * .6 + b.b * .4; normal = bend(normal, (a.rg * .75 + b.rg) * ${n}, TX, TY); c *= .55 + .85 * h; vec3 q = tG(1., 1.9), s = tG(0., 3.1); c = mix(c, c * vec3(.80, .77, .72), smoothstep(.35, .9, q.r) * .5); c *= mix(1., .62, clamp((1. - wA) * 1.2, 0., 1.)); float lint = smoothstep(.55, .95, s.b) * ${dustK} * uDust * (.35 + .65 * up); c = mix(c, vec3(.42, .40, .36), lint * .5); ${extra} }`;

// Piano lacquer: polishing swirls, a wiped haze, prints where hands go, dust that settles and collects, soft worn arrises. Ivory and walnut finishes share every layer.
const LACQ = /* glsl */`{
  float wn_ = gFin.z; vec2 dx_ = dFdx(uvm), dy_ = dFdy(uvm); vec3 px_ = dFdx(P), py_ = dFdy(P); if (gFin.x < .9995) { vec3 c_ = c * gFin.x + vec3(.60, .575, .52) * (gFin.y + gFin.w); if (wn_ > .0005) {
    // black walnut: chocolate heartwood, dark growth streaks that wander along the grain, and a light that moves inside the wood as one walks past
    float q0 = vnoise(vec3(uvm * vec2(.8, 2.1), 3.)), q1 = vnoise(vec3(uvm.x * .7 + q0 * .8, uvm.y * 15. + q0 * 7., 7.)), q2 = vnoise(vec3(uvm.x * 1.9, uvm.y * 47. + q0 * 16., 5.)); vec2 k_ = vec2(1.05, 1.45); vec3 u = vec3(uvm * k_ + vec2(0., q0 * .05), 2.), w_ = textureGrad(uW, u, dx_ * k_, dy_ * k_).rgb; vec2 g_ = textureGrad(uV, u, dx_ * k_, dy_ * k_).rg * 2. - 1.;
    w_ *= mix(vec3(.31, .355, .47), vec3(.84, .93, 1.12), smoothstep(.22, .74, q1 * .72 + q2 * .28));
    vec3 T_ = normalize(px_ * dy_.y - py_ * dx_.y + 1e-9), B_ = normalize(py_ * dx_.x - px_ * dy_.x + 1e-9), v_ = normalize(cameraPosition - vWP); v_ = vec3(v_.x, -v_.z, v_.y); c_ += wn_ * w_ * clamp(1. + 1.5 * dot(g_ * vec2(1.6, 1.), vec2(dot(v_, T_), dot(v_, B_))) + .30 * (q0 - .5) * dot(v_, T_) * 2., .62, 1.55); } c = c_; }
  vec3 a = gr(0., uvm * 1.9), b = gr(1., uvm.yx * 1.3 + .31), d = gr(2., uvm * .83 + .53), e = gr(0., uvm.yx * .71 + .17); float body = lumi(c);
  float hand = smoothstep(.66, .10, P.y) * smoothstep(.56, .68, P.z) + smoothstep(.55, .40, P.y) * smoothstep(1.02, 1.2, P.z), shoe = smoothstep(.22, .05, P.z);
  r += b.b * .034 + d.b * .030 * (.35 + .65 * hand) + a.r * (.028 + .080 * hand) + a.g * (.028 + .10 * shoe) + b.r * .016;
  float ar_ = wE * wE * wE, w = ar_ * smoothstep(.20, .90, d.g * .6 + b.r * .6); r += w * .16 + ar_ * .05; c = mix(c, body < .03 ? c + vec3(.020, .013, .009) : c * vec3(.86, .80, .72), w * .75);                          // rubbed through only on the arris itself
  float gr_ = clamp((1. - wA) * 1.3 - .12, 0., 1.) * (.4 + .8 * b.r); c = mix(c, vec3(.030, .025, .019), gr_ * .55); r = mix(r, .62, gr_ * .6);
  float still = up * (.30 + .70 * smoothstep(.2, 1.7, P.y)) * uDust, dst = still * (smoothstep(.30, .95, a.b) * .50 + smoothstep(.45, 1., e.b) * .55 + .10 * b.r + (1. - wA) * .5); c += vec3(.33, .305, .265) * dst * .16; r = mix(r, .72, clamp(dst * .42, 0., .8));
  float film = (.40 + .85 * smoothstep(.15, .9, d.b)) * (.45 + .75 * b.r) * (.75 + .5 * a.r) * uDust; c += vec3(.0098, .0090, .0078) * film;                     // what hangs in the air of a hall and what the cloth leaves behind
  normal = bend(normal, (vec2(vnoise(P * 31.), vnoise(P * 31. + 9.)) - .5) * .0042 + (vec2(vnoise(P * 9.), vnoise(P * 9. + 4.)) - .5) * .0030, dFdx(uvm), dFdy(uvm)); r += wn_ * .03; }`;
// Bronze powder over sand-cast iron, clear-coated: rubbed ribs, glaze in the corners, rings of grime round every pin and bolt
const PLATE = /* glsl */`{ plane(P, pn); float fl = smoothstep(.35, .75, pn.z); vec3 k = texture2D(uPlateM, vUv1).rgb; k = mix(vec3(0., mix(.55, 1., smoothstep(.0, .05, P.z - .80)), .25), k, fl);
  vec3 s = tS(2., 5.5), s2 = tS(2., 17.), a = tG(0., 3.3), b = tG(1., 1.7), d = tG(2., 4.1); normal = bend(normal, (s.rg * .62 + s2.rg * .42) * (1. - k.r * .75), TX, TY); float gl = s2.b;
  c *= .90 + .20 * gl; c = mix(c, c * vec3(.80, .70, .58), smoothstep(.35, .9, b.r) * .42); r += (gl - .5) * .16 + b.g * .10 + a.r * .06 - .02; c = mix(c, vec3(.93, .72, .39), k.r * smoothstep(.2, .7, d.b + .3) * .62); r = mix(r, .20, k.r * .7);
  float g = clamp(k.b * .95 + (1. - k.g) * .55 - .06, 0., 1.); c = mix(c, vec3(.090, .058, .030), g * .80); r = mix(r, .74, g * .8); m *= 1. - g * .62; float ch = smoothstep(.72, .95, d.g) * (.3 + k.r); c = mix(c, vec3(.045, .040, .038), ch * .85); m *= 1. - ch * .5; r = mix(r, .62, ch);
  float du = up * uDust * (smoothstep(.25, .95, a.b) * .5 + (1. - k.g) * .55 + .08); c = mix(c, vec3(.36, .325, .27), clamp(du * .34, 0., .5)); r = mix(r, .85, clamp(du * .45, 0., .6)); m *= 1. - clamp(du * .4, 0., .5); }`;
const IVORY = /* glsl */`{ plane(vLoc, vLN); vec2 gu = vec2(vLoc.x * 34. + v1 * 7., vLoc.y * 3.1 + v1 * 3.); float g = texture(uG, vec3(gu, 2.)).r - .5; vec3 a = tG(0., 9.), b = tG(1., 3.7), d = tG(2., 7.); float play = smoothstep(-.165, -.215, vLoc.y) * up;
  c *= mix(vec3(.955, .935, .885), vec3(1.), v1); c *= 1. + g * .07; c = mix(c, c * vec3(.94, .885, .76), smoothstep(.35, .9, b.r) * .35 + (1. - wA) * .5); r += g * .06 + b.g * .05 + b.b * .06 + a.r * (.05 + .17 * play) + d.b * .07 * play + a.g * .13; c *= 1. - a.g * .10; r -= play * .025;
  float gm = clamp((1. - wA) * 1.4 - .15, 0., 1.); c = mix(c, vec3(.16, .115, .07), gm * .6); r = mix(r, .7, gm * .6); r += wE * .09; float du = smoothstep(.5, 1., a.b) * up * uDust * (1. - play * .7); c = mix(c, vec3(.55, .52, .46), du * .25); normal = bend(normal, vec2(g * .020, 0.) + (vec2(vnoise(vLoc * 90. + vInst), vnoise(vLoc * 90. + 7.)) - .5) * .008, TX, TY); }`;
const EBONY = /* glsl */`{ plane(vLoc, vLN); vec2 gu = vec2(vLoc.x * 30. + v1 * 9., vLoc.y * 2.2 + vLoc.z * 9. + v1 * 5.); float g = texture(uG, vec3(gu, 2.)).r - .5; vec3 a = tG(0., 9.), b = tG(1., 3.9), q = tS(9., 14.); float play = up * smoothstep(-.13, -.20, vLoc.y);
  c *= 1. + g * 1.5; c += vec3(.010, .007, .005) * smoothstep(.2, .5, g); r += g * .22 + b.g * .08 + a.r * .10 - play * .10 * (.5 + b.b) + a.g * .12; c = mix(c, vec3(.040, .034, .030), wE * .55); r = mix(r, .20, wE * .4); float du = smoothstep(.45, 1., a.b) * up * uDust; c = mix(c, vec3(.30, .28, .25), du * .16); normal = bend(normal, vec2(g * .07, 0.) + q.rg * .12, TX, TY); }`;
// Wool under the string: the crown is packed hard and grooved by one, two or three wires
const HAMMER = /* glsl */`float nt = floor(vInst / 3.17 + .5), cr = smoothstep(-.0085, -.0004, vLoc.z), gp = nt < 13.5 ? .0035 : nt < 20.5 ? .00505 : .00436, x = vLoc.x * .95, gv = 1e3; if (nt < 8.5) gv = abs(x); else if (nt < 13.5) gv = min(abs(x - gp), abs(x + gp)); else gv = min(abs(x), min(abs(x - gp), abs(x + gp))); float gw = nt < 20.5 ? .00115 : .00052, gm = smoothstep(gw * 1.7, gw * .5, gv) * smoothstep(-.0062, -.0012, vLoc.z); c = mix(c, c * vec3(.50, .46, .42), gm * .85); c = mix(c, c * vec3(.90, .86, .78), cr * .5); r = mix(r, .55, gm * .8); normal = bend(normal, vec2(sign(fract(x / gp) - .5) * gm * .35, 0.), TX, TY); c *= mix(.80, 1.06, smoothstep(-.041, -.012, vLoc.z));`;

const TARN = [.70, .53, .37], RUST = [.60, .45, .34], v3 = (a: number[]) => `vec3(${a.join()})`;
/** what is soft. uMa: relief, lint, the hammer's crown, or leather instead */
const CLOTH = /* glsl */`if (uMa.w > .5) { plane(vLoc, vLN); vec3 a = tS(1., 21.), b = tS(4., 13.), q = tG(1., 5.); normal = bend(normal, a.rg * .8 + b.rg * .4, TX, TY); c *= .66 + .62 * a.b; c = mix(c, c * vec3(.62, .54, .46), smoothstep(.3, .9, q.r) * .5); c *= mix(.55, 1., wA); r += (b.b - .5) * .2; float kn = smoothstep(-.0105, -.0140, vLoc.z) * step(vLoc.z, -.004); c = mix(c, vec3(.055, .052, .050), kn * .72 * smoothstep(.1, .6, q.r + a.b * .5)); r = mix(r, .42, kn * .6); } else ${feltOf('uMa.x', 'uMa.y', `if (uMa.z > .5) { ${HAMMER} }`)}`;
/** hide, ebony, rubber and paper, in this order (uMa.x) */
const SKIN = /* glsl */`if (uMa.x < .5) { TU = uvm + h22(vec2(vInst, 3.7)) * 3.; TX = dFdx(uvm); TY = dFdy(uvm); vec3 g = tS(4., 9.), g2 = tS(4., 3.7), a = tG(0., 3.1), b = tG(1., 1.7), d = tG(2., 4.3); float deep = 1. - smoothstep(.22, .90, wA), peb = g.b * .6 + g2.b * .4;
    normal = bend(normal, (g.rg * .62 + g2.rg * .34) * (1. - deep * .5), TX, TY); c *= .74 + .50 * peb; c = mix(c, c * vec3(1.42, 1.16, 1.02), smoothstep(.30, .90, b.r) * .42); c = mix(c, c * vec3(.62, .52, .50), smoothstep(.35, .95, d.b) * .35);
    float rub = up * smoothstep(.86, 1., wA) * smoothstep(.22, .75, d.b * .5 + b.r * .55); c = mix(c, c * vec3(1.62, 1.42, 1.28) + vec3(.010, .0038, .0022), rub * .55); r = mix(r, r * .70, rub * .8);
    c = mix(c, vec3(.0105, .0036, .0032), deep * .86); r += deep * .20 - (peb - .5) * .12 + a.r * .07 + b.g * .09; float s = a.g * (.4 + .6 * up); c += vec3(.030, .011, .008) * s * .7; r += s * .10; float du = up * uDust * (smoothstep(.45, 1., a.b) * .30 + deep * .30); c = mix(c, vec3(.27, .235, .20), du * .10); r = mix(r, .8, du * .35); }
  else if (uMa.x < 1.5) ${EBONY} else if (uMa.x < 2.5) { plane(vLoc, vLN); vec3 a = tG(0., 9.), b = tG(1., 5.); c = mix(c, vec3(.16, .15, .135), smoothstep(.3, .9, a.b) * .4 * uDust + (1. - wA) * .25); r += b.g * .2 - wE * .15; c += wE * .012; } else { plane(vLoc, vLN); vec3 a = tS(9., 18.), q = tG(1., 9.); c *= .84 + .25 * a.b; c = mix(c, c * vec3(.80, .68, .52), smoothstep(.3, .9, q.r) * .5 + (1. - wA) * .4); normal = bend(normal, a.rg * .4, TX, TY); }`;
/** the two that mirror the floor, brass and ivory (uMa.x) */
const BRIGHT = `if (uMa.x > .5) ${IVORY} else ${metal(7, .9, .72, v3(TARN), .85, /* glsl */`if (vLoc.z > .10 && vLoc.y < .061 && abs(vLoc.x) < .0195 && P.z < .2) { float toe = smoothstep(-.02, -.11, vLoc.y) * up; vec3 q = textureGrad(uG, vec3(TU * vec2(26., 5.), 0.), TX * vec2(26., 5.), TY * vec2(26., 5.)).rgb; r = mix(r, .16 + q.g * .34, toe * .8); c = mix(c, vec3(.92, .72, .38), toe * .55); }`)}`;
const SPECS: Record<string, Spec> = {
  lacquer: { color: [.0052, .0050, .0050], rough: .030, ior: 1.80, code: LACQ, defines: ['TRACE_FLOOR', 'LID_MIRROR', 'WOOD', 'POLISH'] },
  lacquerSatin: { color: [.0105, .0100, .0098], rough: .25, code: LACQ, defines: ['WOOD', 'POLISH'] },
  inlay: { color: [1., .77, .40], metal: .72, rough: .40, code: METAL, p: [[7, .5, .5, .3], TARN] },                                              // the maker's name: matt gilt, so that it reads on every finish and in every light
  brass: { color: [.87, .635, .295], metal: 1, rough: .15, defines: ['TRACE_FLOOR'], code: BRIGHT },
  steel: { color: [.66, .645, .62], metal: 1, rough: .22, code: METAL, p: [[13, 1, .42, .9], RUST] },
  steelBright: { color: [.76, .75, .735], metal: 1, rough: .16, code: METAL, p: [[17, .7, .25, .6], RUST] },
  steelBlue: { color: [.72, .705, .68], metal: 1, rough: .10, defines: ['PINFIELD'], code: metal(24, 1.15, .40, v3(RUST), 1.0, /* glsl */`float hd = smoothstep(.0195, .0235, vLoc.z); vec3 q = tG(0., 61.); r += hd * q.g * .22; c = mix(c, c * vec3(.62, .66, .76), (1. - hd) * .75); float cl = smoothstep(.013, .017, vLoc.z) * (1. - hd); c = mix(c, vec3(.30, .275, .27), (1. - smoothstep(.010, .0155, vLoc.z)) * .55); r += (1. - hd) * .08 + cl * .03;`) },
  iron: { color: [.235, .225, .215], metal: 1, rough: .46, code: METAL, p: [[9, .8, .5, .9], RUST, [16, .5, .2, 0]] },
  gold: { color: [.77, .525, .225], metal: 1, rough: .34, coat: [.42, .20], code: PLATE, defines: ['PLATE'] },
  spruce: { color: [1, .97, .93], rough: .30, defines: ['WOOD'], code: WOOD, p: [[0, 2, .16, .30], [0, 1, 0]] },
  spruceKey: { color: [1.06, 1.05, 1.03], rough: .58, defines: ['WOOD', 'STAMP'], code: woodOf('0.', '2.60', '.550', '.600', 'if (all(greaterThan(vUv1, vec2(0.))) && all(lessThan(vUv1, vec2(1.))) && vLN.z > .9) { float nt = floor(vInst / 3.17 + .5) - 1.; vec2 cell = vec2(mod(nt, 11.), 7. - floor(nt / 11.)); float ink = texture2D(uNum, (cell + vUv1) / vec2(11., 8.)).r * (.45 + .6 * smoothstep(.15, .6, d.b + b.r * .6)); c = mix(c, vec3(.030, .022, .045), clamp(ink, 0., 1.) * .86); }') },
  maple: { color: [1.05, 1.02, .97], rough: .50, defines: ['WOOD'], code: WOOD, p: [[1, 3.2, .42, .52]] },
  mapleLam: { color: [.98, .90, .80], rough: .48, defines: ['WOOD'], code: WOOD, p: [[1, 2.4, .35, .48], [230]] },
  mapleDark: { color: [.47, .37, .29], rough: .34, defines: ['WOOD'], code: WOOD, p: [[1, 2.6, .30, .34], [0, 0, 1]] },
  walnut: { color: [1.45, 1.35, 1.22], rough: .46, defines: ['WOOD'], code: WOOD, p: [[2, 3.4, .45, .46]] },
  walnutLam: { color: [1.6, 1.45, 1.3], rough: .46, defines: ['WOOD'], code: WOOD, p: [[2, 2.4, .40, .46], [300]] },
  felt: { color: [.83, .785, .675], rough: 1, sheen: [.30, .285, .25], sheenRough: .5, code: CLOTH, p: [[.95, .35, 1]] },
  feltPale: { color: [.80, .765, .68], rough: 1, sheen: [.30, .285, .25], sheenRough: .5, code: CLOTH, p: [[.9, .4]] },
  feltRed: { color: [.40, .017, .021], rough: 1, sheen: [.34, .050, .045], sheenRough: .48, code: CLOTH, p: [[1, .55]] },
  feltGreen: { color: [.026, .135, .070], rough: 1, sheen: [.06, .19, .11], sheenRough: .48, code: CLOTH, p: [[1, .5]] },
  feltBlue: { color: [.095, .062, .215], rough: 1, sheen: [.13, .10, .24], sheenRough: .48, code: CLOTH, p: [[1, .4]] },
  leather: { color: [.50, .335, .19], rough: .80, sheen: [.16, .12, .08], sheenRough: .6, code: CLOTH, p: [[0, 0, 0, 1]] },
  // full-grain aniline leather, ox-blood: pebbled, darkest where it is tucked in, polished and a shade lighter where people have sat
  hide: { color: [.060, .0098, .0074], rough: .37, code: SKIN },
  ivory: { color: [.80, .755, .655], rough: .145, ior: 1.54, code: BRIGHT, defines: ['TRACE_FLOOR'], p: [[1]] },
  ebony: { color: [.0165, .0140, .0122], rough: .30, code: SKIN, p: [[1]] },
  rubber: { color: [.024, .023, .022], rough: .66, code: SKIN, p: [[2]] },
  castAlu: { color: [.62, .615, .60], metal: 1, rough: .36, code: METAL, p: [[8, .7, .35, .9], RUST, [9, .45, .16, 0]] },
  lead: { color: [.26, .262, .27], metal: 1, rough: .50, code: METAL, p: [[15, 1.1, .8, .7], [.70, .70, .72], [24, .4, 0, 1]] },
  copperDark: { color: [.62, .37, .235], metal: 1, rough: .26, code: METAL, p: [[25, .8, .6, .8], TARN] }, bronze: { color: [.80, .49, .255], metal: 1, rough: .20, code: METAL, p: [[21, .6, .4, .6], TARN] },
  paper: { color: [.74, .66, .49], rough: .92, code: SKIN, p: [[3]] },
  copper: { color: [.86, .475, .305], metal: 1, rough: .25, defines: ['NO_MASK'] }, wire: { color: [.76, .75, .73], metal: 1, rough: .20, defines: ['NO_MASK'] },
};
export const materialNames = Object.keys(SPECS);
export const UD = { uDust: { value: 1 }, uFin: { value: new THREE.Vector4(0, 0, 0, 0) }, uFront: { value: new THREE.Vector3(-9, -9, -9) }, uMask: { value: null as THREE.Texture | null }, uPlateM: { value: null as THREE.Texture | null }, uW: { value: null as THREE.Texture | null }, uV: { value: null as THREE.Texture | null }, uNum: { value: null as THREE.Texture | null }, uPins: { value: null as THREE.Texture | null } };

const HEAD = /* glsl */`
layout(location = 1) out highp vec4 gA; layout(location = 2) out highp vec4 gB;
varying vec3 vPiano, vOff, vWN, vWP, vLoc, vLN; varying float vInst; varying vec2 vUvm, vUv1;
uniform samplerCube uEnvA, uEnvB, uEnvL; uniform vec4 uMa, uMb, uMc; uniform float uDust; uniform vec4 uFin; uniform vec3 uFront;
${SCENE}
${GRUNGE}
#if !defined(NO_MASK) && !defined(PLATE) && !defined(STAMP)
uniform sampler2D uMask;
#endif
#ifdef WOOD
uniform mediump sampler2DArray uW, uV;
#endif
#ifdef PLATE
uniform sampler2D uPlateM;
#endif
#ifdef STAMP
uniform sampler2D uNum;
#endif
#ifdef PINFIELD
uniform highp sampler2D uPins; flat varying int vPin;
#endif
#ifdef TRACE_FLOOR
${FLOOR_PATTERN}
${FLOOR_LITE}
#endif
#ifdef LID_MIRROR
uniform sampler2D tLid; uniform mat4 uLidM; uniform vec4 uLidP; uniform vec2 uLidK;
#endif
#ifdef POLISH
#define CARD uCardP
#else
#define CARD uCard
#endif
float gLid = 0., visN = 1., gWave = 0.; vec4 occV = vec4(1., 0., 0., 0.), gFin = vec4(1., 0., 0., 0.); vec3 wPos;
/** shares of ebony, ivory, walnut and the bare unfinished state at a point: each front lays its finish over what was there, and pushes a low wave of wet varnish before it */
void finishAt(vec3 P){ vec3 w = vec3(0.); if (uFront.x > -1.) { vec3 d = uFront - dot(P, vec3(.05, .99, .09)) - (vnoise(P * 3.7) - .5) * .15 - (vnoise(P * 17.) - .5) * .016; w = smoothstep(-.016, .016, d); d *= 26.; d *= exp(-d * d); gWave = d.x + d.y + d.z; }
  vec3 k = 1. - w; vec4 l = vec4(k.x * k.y * k.z, w.x * k.y * k.z, w.y * k.z, w.z); gFin = vec4(dot(l, vec4(equal(uFin, vec4(0.)))), dot(l, vec4(equal(uFin, vec4(1.)))), dot(l, vec4(equal(uFin, vec4(2.)))), dot(l, vec4(equal(uFin, vec4(3.))))); }
`;
const ENVF = /* glsl */`
vec3 envH(vec3 d, float l){ return textureLod(uEnvA, d, l).rgb * uEnvW.x + textureLod(uEnvB, d, l).rgb * uEnvW.y; }
/** the same as polished lacquer shows it. In the hall its mirror belongs to the room: the studio lamps that model the loose parts would lie on it as white sheets */
vec3 envP(vec3 d, float l){ return textureLod(uEnvA, d, l).rgb * uEnvP.x + textureLod(uEnvB, d, l).rgb * uEnvP.y; }
/** what the case itself shows to a ray that cannot leave it: gilded iron, felt, maple and strings, box-projected */
vec3 envC(vec3 p, vec3 d, float r){ vec3 q = clamp(p, uLB0 + .01, uLB1 - .01), i = 1. / (d + vec3(1e-5)), a = max((uLB0 - q) * i, (uLB1 - q) * i); vec3 h = q + d * min(a.x, min(a.y, a.z)) - uLP; r = max(r, .30) * .55 + r * .45; vec3 e = textureLod(uEnvL, h, uEnvLod.y * r * (2. - r)).rgb; if (uMirror < 2.5) e = mix(lumi(e) * vec3(1.06, 1., .88), e, .50) * uEnvW.w; float lo = smoothstep(.50, .78, p.y); return lo > .99 ? e : mix(envH(vec3(0., -1., 0.), uEnvLod.x) * uEnvW.z * vec3(.34, .26, .19), e, lo); }
vec3 w2p(vec3 d){ return vec3(d.x, -d.z, d.y); }                       // world -> piano axes
#ifdef USE_ENVMAP
vec3 getIBLIrradiance(const in vec3 normal){ vec3 n = transformNormalByInverseViewMatrix(normal, viewMatrix); vec3 e = envH(n, uEnvLod.x) * uEnvW.z * visN; if (visN < .995) e += envC(wPos, n, 1.) * (1. - visN); return PI * e * mix(1., wA, .78); }
#ifdef TRACE_FLOOR
/** the real floor, evaluated where a reflected ray lands: stones, baked light, sun patches, the instrument's own shadow, and the hall mirrored once more in the polish */
vec3 floorRad(vec3 h, float fw, vec3 d){ vec2 p = vec2(h.x, -h.z); float kind, jd; vec2 id; pattern(p, kind, jd, id); vec3 a = mix(stone(kind), dot(p, p) < 6.8 ? vec3(.21, .15, .10) : dot(p, p) < 32.5 ? stone(6.) : vec3(.10, .09, .075), smoothstep(.05, .35, fw)); vec3 L, k = keyLight(h, L);
  vec3 E = floorLight(p); if (lumi(k) > 1e-4) { float s = sunTap(h); if (uShadowOn > .5) { vec4 c = uKeyVP * vec4(h, 1.); vec3 q = c.xyz / c.w * .5 + .5; if (all(greaterThan(q.xy, vec2(.002))) && all(lessThan(q.xy, vec2(.998)))) { float o = 0.; for (int i = 0; i < 4; i++) o += step(c.w - .02, keyLin(textureLod(uShadow, q.xy + (vec2(i & 1, i >> 1) - .5) * .004, 0.).r)); s *= o * .25; } } E += k * s * max(L.y, 0.) * .3183; }
  float q = dot(p, p), pol = 1. - smoothstep(6.6, 7., q) * smoothstep(33., 32., q), F = pol * (.04 + .90 * pow(max(1. + d.y, 0.), 5.)), rf = .10 + .5 * min(fw, .3); vec3 r2 = vec3(d.x, -d.y, d.z); return a * E * (1. - F) + F * envH(parallax(h + vec3(0., .01, 0.), r2), uEnvLod.x * rf * (2. - rf)) * uEnvW.z; }
#endif
vec3 getIBLRadiance(const in vec3 viewDir, const in vec3 normal, const in float roughness){
  vec3 e = vec3(0.), eL = vec3(0.), r = reflect(-viewDir, normal); float kL = 0.; r = normalize(mix(r, normal, pow4(roughness))); r = transformDirectionByInverseViewMatrix(r, viewMatrix); vec3 wn = normalize(vWN); float lod = uEnvLod.x * roughness * (2. - roughness);
  #ifdef LID_MIRROR
  float al = dot(wn, uLidP.xyz), hl = dot(wPos, uLidP.xyz) - uLidP.w; if (uLidP.w > -90. && roughness < .60 && uMirror < .5 && al > .9980 && hl > -.004 && hl < uLidK.x) { vec4 c = uLidM * vec4(wPos, 1.); vec2 u = c.xy / c.w + (normal - normalize((viewMatrix * vec4(uLidP.xyz, 0.)).xyz)).xy * .35; vec4 q = textureLod(tLid, u, roughness * 11.); gLid = kL = (1. - smoothstep(.44, .60, roughness)) * smoothstep(.9980, .9998, al) * uLidK.y; eL = mix(envP(parallax(wPos, r), lod) * uEnvW.z, q.rgb / max(q.a, .02), clamp(q.a, 0., 1.)); }                  // eased out: a hard limit prints the grain of the roughness on to the mirror
  #endif
  if (kL < .999) { vec3 q = w2p(r); float v = clamp(occV.x + 3. * dot(occV.yzw, q), 0., 1.); v = mix(smoothstep(.10, .62, v), v, roughness); 
  #ifdef POLISH
  e = envP(parallax(wPos, r), lod) * uEnvW.z;
  #else
  e = envH(parallax(wPos, r), lod) * uEnvW.z;
  #endif
  #ifdef TRACE_FLOOR
  if (r.y < -.02 && roughness < .4 && uMirror < 2.5) { float t = wPos.y / -r.y; vec3 h = wPos + r * t; float fw = t * (roughness * roughness * 1.6 + .0012 * length(vViewPosition)) / max(-r.y, .1); if (dot(h.xz, h.xz) < 88.) e = mix(floorRad(h, fw, r), e, smoothstep(.22, .4, roughness)); }
  #endif
  #ifdef LID_MIRROR
  e = mix(e, envP(r, uEnvLod.x * .72) * uEnvW.z, .10);                 // buffing haze: a faint wide halo under the sharp image
  #endif
  if (v < .995) e = mix(envC(wPos, r, roughness), e, v);
  #ifdef PINFIELD
  // 243 pins stand 15 to 20 mm apart, so four sideways rays in five meet a neighbour before they leave the field. Trace the sixteen nearest, back to front:
  // shank, coil and tapered head, each mirroring the case or the hall in its turn
  { float K = (1. - smoothstep(0., .25, length(vOff))) * (1. - uGhost); if (K > .01 && uMirror < .5) {
    const vec2 LEAN = vec2(0., .0699); vec3 o = vec3(vPiano.xy, vPiano.z - .859); vec2 a = o.xy - LEAN * o.z, d = q.xy - LEAN * q.z, nn = vec2(0.); float s = max(length(d), 1e-3), climb = q.z / s, cov = 0., zz = 0., wr = 0.; d /= s; vec2 side = vec2(d.y, -d.x);
    for (int i = 16; i > 0; i--) { vec2 c = texelFetch(uPins, ivec2(i, vPin), 0).xy - a; float t = dot(c, d), z = o.z + climb * t;
      float coil = step(.0154, z) * step(z, .0188), R = mix(z < .0166 ? .0035 : mix(.0031, .00255, (z - .0166) / .0145), .0044, coil), b = dot(c, side), w = .00008 + t * (roughness * roughness * 1.2 + .012), k = smoothstep(R + w, R - w, abs(b)) * step(.004, t) * smoothstep(-.0004, .0008, z) * step(z, .0316);
      float x = clamp(-b / R, -1., 1.); nn = mix(nn, x * side - sqrt(1. - x * x) * d, k); zz = mix(zz, z, k); wr = mix(wr, coil, k); cov += (1. - cov) * k; }
    if (cov > .004) { vec3 r2 = reflect(q, normalize(vec3(nn, .05))), w2 = vec3(r2.x, r2.z, -r2.y); float v2 = smoothstep(.10, .62, clamp(occV.x + 3. * dot(occV.yzw, r2), 0., 1.)); vec3 e2 = mix(envC(wPos, w2, .3), envH(w2, uEnvLod.x * .45) * uEnvW.z, v2);
      e2 = mix(vec3(lumi(e2)), e2, .5) * .66 * mix(.40, 1., smoothstep(0., .024, zz)) * mix(1., .45 + .55 * abs(sin(zz * 3490.)), wr); e = mix(e, e2, cov * K); }
  } e = mix(vec3(lumi(e)) * vec3(.97, 1., 1.035), e, .62); }
  #endif
  e *= mix(1., wA, .55); }
  return mix(e, eL, kL); }
#ifdef USE_CLEARCOAT
#endif
#endif
`;
const KEY = /* glsl */`
#include <lights_fragment_begin>
{ vec3 Lw, kc = keyLight(wPos, Lw); if (dot(kc, vec3(1.)) > 1e-4) { vec3 wn_ = normalize(vWN); float nl = dot(wn_, Lw); if (nl > -.05) { float ph_ = ign(gl_FragCoord.xy, uFrame) * 6.2831853, sh_ = sunShadow(wPos, wn_, ph_, uMirror > .5 ? 4 : 10); if (sh_ > .004) sh_ *= keyShadow(wPos, wn_, ph_, uMirror > .5 ? 5 : KEYTAPS); kc *= sh_ * mix(1., wA, .35);
  IncidentLight kl; kl.direction = normalize((viewMatrix * vec4(Lw, 0.)).xyz); kl.color = kc; kl.visible = true; material.multiScatteringCompensation = vec3(1.); RE_Direct(kl, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); } } }
`;

export function patch(mat: THREE.MeshPhysicalMaterial, spec: Partial<Spec>, extra: { vertPars?: string; vertMain?: string; vertPost?: string; fragPars?: string; normalCode?: string; uniforms?: Record<string, THREE.IUniform>; key?: string } = {}) {
  mat.defines = { ...mat.defines, KEYTAPS: 14 }; for (const d of spec.defines ?? []) mat.defines[d] = 1; const v4 = (i: number) => ({ value: new THREE.Vector4(...[0, 0, 0, 0].map((z, k) => spec.p?.[i]?.[k] ?? z)) }), own = { uMa: v4(0), uMb: v4(1), uMc: v4(2) };
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, UD, own, extra.uniforms ?? {});
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vPiano, vOff, vWN, vWP, vLoc, vLN; varying float vInst; varying vec2 vUvm, vUv1; uniform mat4 uPianoInv;\n#ifndef NO_MASK\nattribute vec2 uv1;\n#endif\n#ifdef USE_INSTANCING\nattribute vec3 iOff; attribute float iId;\n#endif\n#ifdef PINFIELD\nflat varying int vPin;\n#endif\n${extra.vertPars ?? ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvLoc = position; vLN = normal;\n${extra.vertMain ?? ''}`)
      .replace('#include <project_vertex>', /* glsl */`#include <project_vertex>
        vec4 wp_ = vec4(transformed, 1.); vec3 on_ = objectNormal;
        #ifdef USE_INSTANCING
          wp_ = instanceMatrix * wp_; mat3 im_ = mat3(instanceMatrix); on_ /= vec3(dot(im_[0], im_[0]), dot(im_[1], im_[1]), dot(im_[2], im_[2])); on_ = im_ * on_; vOff = iOff; vInst = iId;
        #else
          vOff = vec3(0.); vInst = 0.;
        #endif
        #ifdef PINFIELD
          vPin = gl_InstanceID;
        #endif
        #ifndef NO_MASK
          vUv1 = uv1;
        #else
          vUv1 = vec2(0.);
        #endif
        wp_ = modelMatrix * wp_; vWP = wp_.xyz; vWN = mat3(modelMatrix) * on_; vPiano = (uPianoInv * wp_).xyz - vOff; vUvm = uv; ${extra.vertPost ?? ''}`);
    let f = s.fragmentShader;
    f = f.replace('#include <common>', `#include <common>\n${HEAD}\n${extra.fragPars ?? ''}`).replace('#include <envmap_physical_pars_fragment>', `${LAYERS}\n${ENVF}`).replace('#include <lights_fragment_begin>', KEY);
    f = f.replace('#include <lights_pars_begin>', '#include <lights_pars_begin>\nvec3 rectVis(vec3 p){ vec3 d = normalize(p + vViewPosition); d = transformDirectionByInverseViewMatrix(d, viewMatrix); vec3 q = vec3(d.x, -d.z, d.y); float v = clamp(occV.x + 3. * dot(occV.yzw, q), 0., 1.); return vec3(smoothstep(.04, .6, v)) * (1. + 2.4 * smoothstep(.95, .45, occV.x)); }');
    f = f.replace('#include <normal_fragment_maps>', /* glsl */`#include <normal_fragment_maps>
      ${extra.normalCode ?? ''}
      { vec3 P = vPiano, wn = normalize(vWN); vec2 uvm = vUvm; wPos = vWP; float ex = max(smoothstep(.0, .30, length(vOff)), uGhost);
        vec3 pn = vec3(wn.x, -wn.z, wn.y); occV = mix(occAt(P + pn * .012), vec4(1., 0., 0., 0.), ex); visN = clamp(occV.x + 2. * dot(occV.yzw, pn), 0., 1.);
        #if defined(PLATE)
          { vec2 k = texture2D(uPlateM, vUv1).rg; wE = k.r; wA = k.g; }
        #elif !defined(NO_MASK) && !defined(STAMP)
          { vec2 k = texture2D(uMask, vUv1).rg; wE = k.r; wA = k.g; }
        #endif
        finishAt(P); v1 = h12(vec2(vInst * 1.913, 5.7)); up = smoothstep(.55, .97, wn.y); vec3 c = diffuseColor.rgb; float r = roughnessFactor, m = metalnessFactor;
        ${spec.code ?? ''}
        // unfinished: every part in the same bare white, as a model maker would show it
        if (gFin.w > .0005) { float k = gFin.w; c = mix(c, vec3(.76, .735, .69) * (.97 + .06 * vnoise(P * 140.)), k); r = mix(r, .34 + .10 * vnoise(P * 60.), k); m = mix(m, 0., k); normal = normalize(mix(normal, normalize((viewMatrix * vec4(wn, 0.)).xyz) * faceDirection, k * .8)); }
        // the wet edge of a finish on its way: no light of its own, it only bends what the surface mirrors
        #ifdef POLISH
          float wet = 1.;
        #else
          float wet = any(equal(uFin, vec4(3.))) ? .5 : 0.;
        #endif
        if (abs(gWave) * wet > .001) { vec3 t = mat3(viewMatrix) * vec3(.05, .09, -.99); normal = normalize(normal + (t - normal * dot(normal, t)) * gWave * wet * .22); r = mix(r, min(r, .06), min(1., abs(gWave) * 2.) * wet); }
        diffuseColor.rgb = max(c, 0.); roughnessFactor = clamp(r, .032, 1.); metalnessFactor = clamp(m, 0., 1.); }`);
    f = f.replace('#include <opaque_fragment>', /* glsl */`
      { vec3 Fd = material.specularColorBlended * material.dfg.x + material.specularF90 * material.dfg.y; float keep = 1. - smoothstep(.27, .40, mix(roughness, material.roughness, .25));                                    // mostly the paint's own gloss: a cut-off that follows the roughness map would stencil its smudges on to the reflection
       
        vec3 ind = reflectedLight.indirectDiffuse + reflectedLight.indirectSpecular;
        gA = vec4(octE(normal), material.roughness, lumi(Fd) * keep * max(1. - 1.6 * metalnessFactor, 0.) * (1. - gLid)); gB = vec4(ind, lumi(reflectedLight.indirectSpecular)); }
      #include <opaque_fragment>
      if (uMirror > .5) gl_FragColor.a = uMirror > 1.5 ? 1. : max(wPos.y, 0.);`);
    s.fragmentShader = f;
  };
  mat.customProgramCacheKey = () => (spec.code ?? '') + (spec.defines ?? []).join() + (extra.key ?? '') + (extra.vertMain ?? '') + (extra.normalCode ?? '');
  return mat;
}

/** Patch the shared area-light chunk once so every material respects the visibility volume. */
export function installChunks() {
  const c = THREE.ShaderChunk as unknown as Record<string, string>;
  if (!c.lights_fragment_begin.includes('OP56')) c.lights_fragment_begin = c.lights_fragment_begin.replace(/rectAreaLight = rectAreaLights\[ i \];/, 'rectAreaLight = rectAreaLights[ i ]; rectAreaLight.color *= rectVis(rectAreaLight.position); /* OP56 */');
  // Polished things mirror the softboxes with a hot centre that dies away towards the cloth's edge, never as an even white sheet; in the hall only as a wide faint gradient
  const K = 'lights_physical_pars_fragment', S = 'reflectedLight.directSpecular += lightColor * fresnel * LTC_Evaluate', hot = /* glsl */`float hot_ = 1.; { vec3 R_ = reflect(-viewDir, normal), N_ = cross(halfWidth, halfHeight); float d_ = dot(R_, N_); d_ = abs(d_) > 1e-5 ? dot(lightPos - position, N_) / d_ : 0.; R_ = position + R_ * d_ - lightPos; vec2 u_ = vec2(dot(R_, halfWidth) / dot(halfWidth, halfWidth), dot(R_, halfHeight) / dot(halfHeight, halfHeight)); hot_ = mix(1.55, .22, smoothstep(0., 1.25, dot(u_, u_))); }
		`;
  if (!c[K].includes('hot_')) { if (!c[K].includes(S) || !c[K].includes('LTC_Uv( normal, viewDir, roughness )')) console.warn('area light chunk has changed'); c[K] = c[K].replace(S, hot + S.replace('lightColor', 'CARD * hot_ * lightColor')).replace('LTC_Uv( normal, viewDir, roughness )', 'LTC_Uv( normal, viewDir, max(roughness, (1. - CARD) * .70) )'); }
}

/** Key numbers as the factory stamps them: 1 to 88, eleven to a row */
function numbers() { const k = 96, c = document.createElement('canvas'); c.width = 11 * k; c.height = 8 * k; const x = c.getContext('2d')!; x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `600 ${k * .62}px Georgia, "Times New Roman", serif`; for (let i = 0; i < 88; i++) x.fillText(String(i + 1), (i % 11 + .5) * k, (Math.floor(i / 11) + .54) * k); const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t; }

/** The materials exist before their textures have arrived, so that the graphics driver can work on them meanwhile */
export function dressMaterials(tex: Tex) { UD.uMask.value = tex.mask; UD.uPlateM.value = tex.plate; UD.uW.value = tex.w; UD.uV.value = tex.v; U.uG.value = tex.g; U.uS.value = tex.s; }
export function makeMaterials(env: THREE.Texture) {
  UD.uNum.value = numbers(); const lib = new Map<string, THREE.MeshPhysicalMaterial>();
  for (const [name, s] of Object.entries(SPECS)) {
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color().setRGB(...s.color), metalness: s.metal ?? 0, roughness: s.rough, ior: s.ior ?? 1.5, envMap: env }); if (s.sheen) { m.sheen = 1; m.sheenColor.setRGB(...s.sheen); m.sheenRoughness = s.sheenRough ?? .5; } if (s.coat) [m.clearcoat, m.clearcoatRoughness] = s.coat; m.name = name; patch(m, s); lib.set(name, m);
  }
  return lib;
}
export { SPECS };
