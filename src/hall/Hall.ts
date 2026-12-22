// The rotunda: eight bays of paired columns, tall windows and linen, sculpture, gilding and a crimson carpet.
// Bounced light is path traced and stored per vertex (one set for the afternoon, one for the evening). The sun, the reflections and every surface detail are live.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Pack, Stream } from '../core/pack';
import type { Tex } from '../core/assets';
import { FLOOR_LITE, FLOOR_PATTERN, GRUNGE, SCENE, U } from '../core/glsl';
import { LAYER } from '../core/pipeline';

interface Item { mesh: string; v: number; az: number; r: number; y: number; z: number; turn: number; scale: number; flip: number; mat: string; id: string }
export interface HallHead { maxL: [number, number]; items: Item[]; lights: { id: string; pos: [number, number, number]; w: number }[]; floor: { n: number; R: number; max: [number, number]; data: [Stream, Stream] } }
/** the recital light stands on the cornice of the audience side, low enough to look in under the open lid. Its beam opens from a point inside the lamp house */
export const LANTERN = new THREE.Vector3(8.64, 9.36, 1.37), AIM = new THREE.Vector3(0, .35, -.05);
export const HU = {
  /** the light on the backdrop of the black stage, and where it stands */ uBack: { value: 0 }, uBackAz: { value: 0 },
  uFloorVis: { value: 1 }, uReveal: { value: 1 }, uLamp: { value: 0 }, uSkyW: { value: new THREE.Vector2(1, 0) }, /** the room only ever mirrors itself: its afternoon and its evening capture, never the studio */ uEnvG: { value: null as THREE.Texture | null }, uEnvE: { value: null as THREE.Texture | null } };

// ---- surfaces, by the id stored in every vertex ------------------------------------------------------------------------------
type V3 = [number, number, number];
interface Surf { tint: V3; metal?: number; /** scan: layer, normal strength, tiles per metre */ c?: number; k?: number; n?: number; /** fine relief: layer, tiles per metre, strength */ s?: [number, number, number]; r: [number, number]; dirt?: number; /** ornament height above which leaf is laid */ gild?: number; /** baked normals of a scanned prop */ prop?: number; /** projected from the outside instead of unwrapped */ tri?: boolean }
const LEAF: V3 = [1.0, .745, .345], GILT: Surf = { tint: LEAF, metal: 1, s: [7, 1.6, .55], r: [.20, .48], dirt: 1 };
const SURF: Surf[] = [
  /* 0 stone     */ { tint: [1.26, 1.30, 1.42], c: 0, k: .50, n: .35, s: [5, 1.1, .16], r: [.26, .58], dirt: 1 },
  /* 1 column    */ { tint: [1.10, 1.08, 1.05], c: 8, k: .36, n: .2, r: [.16, .42], dirt: .8 },
  /* 2 wall      */ { tint: [1.32, 1.38, 1.52], c: 1, k: .42, n: .5, s: [5, .9, .25], r: [.42, .80], dirt: 1 },
  /* 3 gilt      */ GILT,
  /* 4 nero      */ { tint: [.9, .88, .86], c: 3, k: .55, n: .15, r: [.07, .30], dirt: .5 },
  /* 5 rosso     */ { tint: [1.1, 1.05, 1.0], c: 4, k: .7, n: .2, r: [.09, .32], dirt: .6 },
  /* 6 bronze    */ { tint: [.20, .135, .078], metal: 1, s: [2, 2.2, .35], r: [.26, .55], dirt: 1 },
  /* 7 frieze    */ { tint: [1.24, 1.26, 1.28], c: 0, k: .5, r: [.35, .60], dirt: 1, gild: .30 },
  /* 8 relief    */ { tint: [1.24, 1.28, 1.36], c: 0, k: .5, r: [.35, .60], dirt: 1, gild: .62 },
  /* 9 strip     */ { tint: [1.24, 1.26, 1.28], c: 0, k: .5, r: [.35, .60], dirt: 1, gild: .34 },
  /* 10 spandrel: carved, but never gilded */ { tint: [.86, .835, .785], c: 2, k: .24, r: [.62, .86], dirt: .22, gild: 9 },
  /* 11 coffer   */ { tint: [1.45, 1.75, 2.35], c: 2, k: .30, n: .5, s: [5, .8, .30], r: [.55, .85], dirt: 1 },
  /* 12 ext      */ { tint: [.80, .82, .80], c: 1, k: .5, n: .8, r: [.6, .9], dirt: 1 },
  /* 13 extfloor */ { tint: [.64, .64, .62], c: 1, k: .5, n: .5, r: [.5, .8], dirt: .6 },
  /* 14 marble   */ { tint: [1.02, .995, .95], c: 8, k: .8, n: .1, s: [5, 3.2, .05], r: [.30, .52], dirt: 1.3, tri: true },
  /* 15 bronze figure */ { tint: [.165, .108, .062], metal: 1, s: [2, 5.0, .25], r: [.22, .50], dirt: 1.2, tri: true },
  /* 16 linen    */ { tint: [1.04, 1.01, .97], c: 10, k: 1.6, n: .6, s: [3, 9, .5], r: [.9, 1], dirt: .5 },
  /* 17 velvet   */ { tint: [.30, .020, .024], s: [0, 9, .5], r: [.9, 1], dirt: .8 },
  /* 18 leather  */ { tint: [.046, .037, .030], s: [4, 3.4, .75], r: [.24, .55], dirt: .5, tri: true },
  /* 19 black    */ { tint: [.0135, .0125, .0112], r: [.05, .24], dirt: .5, tri: true },
  /* 20 wax      */ { tint: [.80, .72, .56], r: [.35, .55], dirt: .2 },
  /* 21-25 gilded props: chandelier, chair, console, candelabrum, vase */
  { ...GILT, prop: 0 }, { ...GILT, prop: 1 }, { ...GILT, prop: 2 }, { ...GILT, prop: 3 }, { ...GILT, prop: 4 },
  /* 26 chair velvet */ { tint: [.34, .024, .027], s: [0, 14, .5], r: [.9, 1], dirt: .8, prop: 1 },
  /* 27 stage black: paint baked on to sheet iron */ { tint: [.030, .029, .028], s: [2, 9, .2], r: [.34, .60], dirt: .8, tri: true },
  /* 28 stucco of the vault: ivory, with no more than a trace of the scan */ { tint: [.86, .835, .785], c: 2, k: .24, n: .08, r: [.62, .86], dirt: .16 },
];
function table() { const d = new Float32Array(SURF.length * 16); SURF.forEach((s, i) => d.set([...s.tint, s.metal ?? 0, s.c ?? -1, s.k ?? 1, s.n ?? 0, s.gild ?? -1, s.s?.[0] ?? -1, s.s?.[1] ?? 1, s.s?.[2] ?? 0, s.dirt ?? 0, s.r[0], s.r[1], s.prop ?? -1, s.tri ? 1 : 0], i * 16)); const t = new THREE.DataTexture(d, 4, SURF.length, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t; }

// ---- shared shading -----------------------------------------------------------------------------------------------------------
const OUT = /* glsl */`layout(location = 1) out highp vec4 gA; layout(location = 2) out highp vec4 gB;`;
/** the glow on the backdrop of the black stage as seen through a point: painted on a cylinder nine metres out, opposite the camera. The hall adds it to its own surfaces while it fades, so nothing pops when they go */
const BACK = /* glsl */`uniform float uBack, uBackAz; vec4 backdrop(vec3 w){ vec3 o = cameraPosition, d = normalize(w - o); float a = dot(d.xz, d.xz), b = dot(o.xz, d.xz), t = (-b + sqrt(max(b * b - a * (dot(o.xz, o.xz) - 81.), 0.))) / max(a, 1e-5); vec3 h = o + d * t; float x = (mod(atan(h.z, h.x) - uBackAz + 9.42477796, 6.28318531) - 3.14159265) * 9., y = h.y - 1.5;
  return vec4(vec3(.84, .92, 1.06) * uBack * (exp(-(x * x / 15. + y * y / 3.6)) + .42 * exp(-(x * x / 60. + y * y / 15.))) * smoothstep(-.35, 1.7, h.y), max(h.y, 0.)); }`;
const ENV = /* glsl */`uniform samplerCube uEnvG, uEnvE; uniform float uReveal, uLamp; uniform vec2 uSkyW;
vec3 envR(vec3 d, float r){ float l = uEnvLod.x * r * (2. - r); return textureLod(uEnvG, d, l).rgb * uSkyW.x + textureLod(uEnvE, d, l).rgb * uSkyW.y; }
vec3 fres(vec3 f0, float nv, float r){ return f0 + (max(vec3(1. - r), f0) - f0) * pow(1. - nv, 5.); }
float ggx(vec3 N, vec3 V, vec3 L, float r){ vec3 H = normalize(L + V); float a = r * r, a2 = a * a, nh = max(dot(N, H), 0.), nl = max(dot(N, L), 1e-3), nv = max(dot(N, V), 1e-3), d = nh * nh * (a2 - 1.) + 1.; return min(a2 / (3.14159 * d * d) * .25 / mix(nl * nv, 1., .25), 60.); }
vec3 bend(vec3 N, vec2 d, vec2 a, vec2 b, vec3 px, vec3 py){ vec3 bp = cross(py, N), ap = cross(N, px), T = bp * a.x + ap * b.x, B = bp * a.y + ap * b.y; float q = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); return normalize(N + T * q * d.x + B * q * d.y); }
float alpha(float y){ return uMirror > .5 ? (uMirror > 1.5 ? 1. : max(y, 0.)) : 1.; }`;
const VERT = /* glsl */`attribute vec4 l0, l1, aux; uniform vec2 uMaxL; flat varying float vId; varying vec3 vGa, vGb, vW, vN, vVN; varying vec2 vU; varying float vAo;
void main(){ vec4 a = l0 * l0, b = l1 * l1; vGa = (a * a).rgb * uMaxL.x; vGb = (b * b).rgb * uMaxL.y; vId = aux.x; vAo = aux.y / 255.; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = transpose(inverse(mat3(modelMatrix))) * normal; vVN = normalMatrix * normal; vU = uv; gl_Position = projectionMatrix * viewMatrix * w; }`;
const FRAG = /* glsl */`${OUT} flat varying float vId; varying vec3 vGa, vGb, vW, vN, vVN; varying vec2 vU; varying float vAo; ${SCENE} ${GRUNGE} ${ENV} ${BACK}
uniform mediump sampler2DArray uC, uD, uP; uniform sampler2D uRel; uniform highp sampler2D uTab; uniform float uBody;
vec2 gU, gX, gY; vec3 A3(mediump sampler2DArray t, float l, float k){ return textureGrad(t, vec3(gU * k, l), gX * k, gY * k).rgb; }
void main(){
  int id = int(vId + .5); if (id == 14) id = int(uBody + .5); vec4 t0 = texelFetch(uTab, ivec2(0, id), 0), t1 = texelFetch(uTab, ivec2(1, id), 0), t2 = texelFetch(uTab, ivec2(2, id), 0), t3 = texelFetch(uTab, ivec2(3, id), 0);
  vec3 px = dFdx(vW), py = dFdy(vW), V = normalize(cameraPosition - vW), Ng = normalize(vN); bool cloth = id == 16; float side = 1.; if (cloth && dot(Ng, V) < 0.) { Ng = -Ng; side = -1.; }
  bool rel = id >= 7 && id <= 10; vec2 ux = dFdx(vU), uy = dFdy(vU); gU = vU; gX = ux; gY = uy; vec3 an = abs(Ng); if (id == 18) an.y *= 2.4; if (t3.w > .5 || rel) { if (an.y > max(an.x, an.z)) { gU = vW.xz; gX = px.xz; gY = py.xz; } else if (an.x > an.z) { gU = vW.zy; gX = px.zy; gY = py.zy; } else { gU = vW.xy; gX = px.xy; gY = py.xy; } }
  // base: scanned stone, metal or cloth
  vec3 col = t0.rgb, N = Ng; float metal = t0.w, ao = vAo, r01 = .5; vec2 bump = vec2(0.); bool plaster = id == 10 || id == 28; if (plaster) ao = mix(ao, 1., .72); if (t1.x >= 0.) { vec3 sc = A3(uC, t1.x, t1.y); col *= plaster ? mix(vec3(1.), sc / vec3(.561, .456, .321), .16) : sc; vec3 q = A3(uD, t1.x, t1.y); r01 = q.b; bump += (q.rg * 2. - 1.) * t1.z; }
  vec3 fine = vec3(.5); if (t2.x >= 0.) { fine = A3(uS, t2.x, t2.y); bump += (fine.rg * 2. - 1.) * t2.z; } vec3 g0 = A3(uG, 0., .55), g1 = A3(uG, 1., .31), g2 = A3(uG, 2., .47);
  if (dot(bump, bump) > 1e-6) N = bend(N, bump, gX, gY, px, py); if (id == 14) col = mix(col, vec3(.745, .70, .625), .66);                                                    // statuary marble: only a trace of the scan's veining
  float leaf = metal > .5 && id != 6 && id != 15 ? 1. : 0., rh = 1.;
  // carved ornament, leaf laid on whatever stands proud
  if (rel) { vec2 q = vU * .125; vec4 k = textureGrad(uRel, q, ux * .125, uy * .125); N = bend(N, (k.rg * 2. - 1.) / max(sqrt(max(1. - dot(k.rg * 2. - 1., k.rg * 2. - 1.), .05)), .3) * 1.15, ux, uy, px, py); ao *= mix(1., k.a, .9); rh = k.b; leaf = smoothstep(t1.w - .06, t1.w + .07, k.b + (g1.g - .5) * .06); if (id == 10) col *= mix(vec3(.80, .765, .72), vec3(1.), smoothstep(.02, .34, rh)); }
  if (t3.z >= 0.) { vec3 k = textureGrad(uP, vec3(vU, t3.z), ux, uy).rgb; N = bend(N, (k.rg * 2. - 1.) * 1.1, ux, uy, px, py); ao *= k.b; }
  // gold leaf over red bole: lifted sheets, rubbed high points, brown glaze left in the hollows
  if (rel) { vec3 lf = A3(uS, 7., 1.9); vec3 gN = bend(N, (lf.rg * 2. - 1.) * .4, gX, gY, px, py); N = normalize(mix(N, gN, leaf)); fine = mix(fine, lf, leaf); }
  if (leaf > 0.) { vec3 au = vec3(1.0, .745, .345) * (.88 + .20 * fine.b) * mix(vec3(1.), vec3(.93, .84, .68), smoothstep(.3, .9, g1.r) * .5); float bole = smoothstep(.74, 1.0, g2.g * .75 + g0.g * .45) * .45; au = mix(au, vec3(.42, .19, .085), bole); float gl = clamp((1. - ao) * 1.25 - .05, 0., 1.); au = mix(au, vec3(.22, .135, .058), gl * .60); float gm = 1. - bole * .7 - gl * .25; col = mix(col, au, leaf); metal = mix(metal, gm, leaf); }
  if (id == 2) { vec2 b = vU / vec2(1.10, .64); b.x += .5 * mod(floor(b.y), 2.); vec2 f = min(fract(b), 1. - fract(b)) * vec2(1.10, .64); float j = min(f.x, f.y), h = h12(floor(b) + 3.), w = max(length(ux), length(uy)); col *= mix(.86, 1.10, h); r01 = mix(r01, h, .3); float J = (1. - smoothstep(.0016, .0040 + w, j)) * min(1., .005 / w + .2); col *= mix(vec3(1.), vec3(.42, .36, .30), J); }
  // age: soot and dust where nobody can reach, streaks down the walls, hand-polished edges
  float dirt = t2.w * clamp((1. - ao) * 1.0 + (g1.r - .62) * .30, 0., 1.); if (metal < .5 && !cloth) { col = mix(col, col * vec3(.56, .46, .35), dirt * .70); float st = textureGrad(uG, vec3(gU * vec2(.55, .07), 2.), gX * vec2(.55, .07), gY * vec2(.55, .07)).b; col *= 1. - .11 * t2.w * smoothstep(.35, .9, st) * step(an.y, .5); col *= .95 + .11 * g1.r; } else if (id == 6 || id == 15) { col = mix(col, vec3(.040, .062, .046), dirt * .55); col *= .75 + .6 * g1.r; metal *= 1. - dirt * .5; col = mix(col, vec3(.42, .27, .13), smoothstep(.55, .95, ao * (.55 + .5 * g2.r)) * .16); }
  float r = mix(t3.x, t3.y, clamp(r01 * .55 + g1.b * .25 + g0.r * .25 + g1.r * .15, 0., 1.)); r = mix(r, .72, dirt * .5); if (leaf > 0.) r = mix(r, mix(.20, .50, clamp(fine.b * .5 + g1.r * .5, 0., 1.)) + (1. - ao) * .25, leaf); float dust = smoothstep(.5, .95, Ng.y) * (.25 + .5 * g0.b) * t2.w; if (!cloth) { col = mix(col, vec3(.40, .355, .29), dust * .55); metal *= 1. - dust * .7; r = mix(r, .9, dust * .7); }
  r = clamp(r, .05, 1.);
  // light: the bake knows how much arrives, the captured room knows from where
  vec3 L = baked(vGa, vGb, vec2(1.75, .60)); L = mix(L, lumi(L) * vec3(1.10, 1., .82), .60 * leaf); vec3 iG = envR(Ng, 1.), iN = envR(N, 1.); vec3 E = L * mix(vec3(1.), clamp(iN / max(iG, vec3(1e-4)), .18, 2.6), .92) * mix(ao, 1., .25);
  float nv = clamp(dot(N, V), 0., 1.), occ = clamp(lumi(L) / max(lumi(iG), 1e-4), 0., 1.5); vec3 R = reflect(-V, N), f0 = mix(vec3(id == 19 ? .082 : .042), col, metal), F = fres(f0, nv, r); R = normalize(mix(R, N, r * r * r)); float so = clamp(pow(nv + ao, exp2(-9. * r - 1.)) - 1. + ao, 0., 1.);
  vec3 sp = envR(parallax(vW, R), r) * mix(occ, 1., .12); sp = mix(sp, lumi(sp) * vec3(1.08, 1., .85), .45 * leaf); sp = mix(sp, E * mix(1.15, 1.55, leaf), smoothstep(.18, .75, r) * mix(.55, .70, leaf)) * F * mix(so, 1., .15 + .25 * leaf); vec3 dif = col * (1. - metal) * E * (1. - F);
  if (cloth) { sp *= .3; dif = col * (E * 1.12 + (vec3(1.05, .90, .70) * uHallW.x + vec3(.050, .055, .075) * uHallW.y) * (.55 + .6 * fine.b) * mix(.55, 1., ao)) + col * E * pow(1. - nv, 3.) * .3; } if (id == 17 || id == 26) { sp *= .2; dif += col * E * (pow(1. - nv, 2.5) * 2.2) + vec3(.02, .008, .007) * E * pow(1. - nv, 2.); } if (id == 14) dif *= mix(vec3(1.), vec3(1.10, .985, .87), clamp(1. - ao, 0., 1.)); if (id == 20) dif += vec3(1., .50, .20) * uLamp * smoothstep(.0, 1., g1.r + .4) * .9;
  // the sun itself
  vec3 key = vec3(0.), Lw, kc = keyLight(vW, Lw); if (lumi(kc) > 1e-4 && id != 12 && id != 13) { float nl = dot(N, Lw), g_ = dot(Ng, Lw); bool thru = cloth && g_ < 0.; float lit = cloth ? abs(g_) * .6 + abs(nl) * .4 : id == 14 ? max((nl + .18) / 1.18, 0.) * smoothstep(-.25, .05, g_) : max(nl, 0.) * smoothstep(-.02, .08, g_);
    if (lit > .001) { float ph = ign(gl_FragCoord.xy, uFrame) * 6.2831853, sh = sunShadow(vW, thru ? -Ng : Ng, ph, uMirror > .5 ? 4 : 12); if (sh > .004) sh *= keyShadow(vW, Ng, ph, uMirror > .5 ? 4 : 8); kc *= sh * lit; if (thru) key = kc * vec3(.86, .74, .56) * .42 * .3183 * (.72 + .5 * fine.b); else { key = kc * (col * (1. - metal) * (cloth ? .58 : 1.) * .3183 + F * ggx(N, V, Lw, max(r, .16)) * (cloth ? .1 : 1.)); if (id == 14) key *= mix(vec3(1.15, .92, .76), vec3(1.), smoothstep(0., .35, nl)); } } }
  vec3 c = (dif + sp + key) * uReveal; if (uBack > 0.) c += backdrop(vW).rgb; gl_FragColor = vec4(c, alpha(vW.y)); gA = vec4(octE(normalize((viewMatrix * vec4(N, 0.)).xyz)), r, 0.); gB = vec4((dif + sp) * .9 * uReveal, 0.);
}`;

/** the hall's textures and numbers, filled in when they have arrived */
const HT = { uC: { value: null as THREE.Texture | null }, uD: { value: null as THREE.Texture | null }, uP: { value: null as THREE.Texture | null }, uRel: { value: null as THREE.Texture | null }, uFAO: { value: null as THREE.Texture | null }, uMaxL: { value: new THREE.Vector2(1, 1) } };
export interface HallMaterials { stone: THREE.ShaderMaterial; bronze: THREE.ShaderMaterial; both: THREE.ShaderMaterial; floor: THREE.ShaderMaterial; uni: Record<string, THREE.IUniform> }
export function hallMaterials(mirror: { value: THREE.Texture | null }, mirrorMat: { value: THREE.Matrix4 }): HallMaterials {
  const { uFAO, ...S } = HT, uni = { ...U, ...HU, ...S, uTab: { value: table() } }, mk = (body: number, side: THREE.Side) => { const m = new THREE.ShaderMaterial({ uniforms: { ...uni, uBody: { value: body } }, vertexShader: VERT, fragmentShader: FRAG, side }); m.name = 'hall'; return m; };
  const floor = new THREE.ShaderMaterial({ uniforms: { ...uni, tMir: mirror, uMir: mirrorMat, tAO: uFAO, uAsm: { value: 1 } }, vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: FLOOR }); floor.name = 'floor';
  return { stone: mk(14, THREE.FrontSide), bronze: mk(15, THREE.FrontSide), both: mk(14, THREE.DoubleSide), floor, uni };
}
export class Hall {
  root = new THREE.Group(); floor: THREE.Mesh; still: THREE.Object3D[] = []; private night: THREE.Object3D[] = []; private back: THREE.Mesh | null = null; private shellOn = true;
  constructor(pack: Pack<HallHead>, tex: Tex, M: HallMaterials, tick?: () => void) {
    const H = pack.head, shell = new THREE.Group(); shell.rotation.x = -Math.PI / 2; this.root.add(shell); const add = (o: THREE.Object3D, ...l: number[]) => { l.forEach(i => o.layers.enable(i)); this.still.push(o); };
    const { stone, bronze, both, uni } = M; HT.uC.value = tex.c; HT.uD.value = tex.d; HT.uP.value = tex.p; HT.uRel.value = tex.relief; HT.uFAO.value = tex.floorAO; HT.uMaxL.value.set(...H.maxL);
    const base = new Map<string, THREE.BufferGeometry>(), geo = (n: string, v = -1) => { let g = base.get(n); if (!g) { g = pack.geometry(n); g.computeBoundingSphere(); base.set(n, g); } if (v < 0) return g; const q = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'uv', 'aux']) q.setAttribute(k, g.attributes[k]); const [a, b] = pack.light(n, v); q.setAttribute('l0', a); q.setAttribute('l1', b); q.setIndex(g.index); q.boundingSphere = g.boundingSphere; return q; };
    const solid = [LAYER.MIRROR, LAYER.PROBE, LAYER.SUN, LAYER.ROOM];
    for (const n of ['bay', 'bayTop']) for (let k = 0; k < 8; k++) { const m = new THREE.Mesh(geo(n, k), stone); m.name = `${n}${k}`; m.rotation.z = k * Math.PI / 4; add(m, ...solid); shell.add(m); tick?.(); }
    { const m = new THREE.Mesh(geo('ring', 0), stone); m.name = 'ring'; add(m, ...solid); shell.add(m); }
    // ---- sculpture, curtains, furniture
    const fx = pack.names.filter(n => n.startsWith('fx:')), D = Math.PI / 180, place = (i: Item) => new THREE.Matrix4().makeRotationZ(i.az * D).multiply(new THREE.Matrix4().makeTranslation(i.r, i.y, i.z)).multiply(new THREE.Matrix4().makeRotationZ(i.turn * D)).multiply(new THREE.Matrix4().makeScale(i.scale, i.scale * i.flip, i.scale * (/^drape/.test(i.mesh) ? .9825 : 1)));      // cloth hangs a hand below the soffit, from its pole
    const glow = this.glow(uni), put = (n: string, M: THREE.Matrix4, id: string) => { const kind = n.split('.')[1].split('#')[0], m = new THREE.Mesh(geo(n), glow[kind]); m.name = `${id}.${kind}`; m.matrixAutoUpdate = false; m.matrix.copy(M); if (kind === 'glass') { m.renderOrder = 5; add(m); } else add(m, LAYER.MIRROR, LAYER.PROBE, LAYER.ROOM); if (kind === 'flame') this.night.push(m); shell.add(m); };
    for (const i of H.items) { const M = place(i); if (pack.head && pack.names.includes(i.mesh)) { const m = new THREE.Mesh(geo(i.mesh, i.v), i.mat === 'darkbronze' ? bronze : /^drape/.test(i.mesh) ? both : stone); m.name = i.id; m.matrixAutoUpdate = false; m.matrix.copy(M); add(m, ...solid); shell.add(m); } for (const n of fx) if (n.startsWith(`fx:${i.mesh}.`)) put(n, M, i.id); tick?.(); }
    { const m = new THREE.Mesh(this.poles(H.items.filter(i => /^drape/.test(i.mesh)).map(i => { const g = geo(i.mesh, i.v); return { M: place({ ...i, flip: 1, mesh: 'pole' }), g, l: ['l0', 'l1'].map(k => g.getAttribute(k) as THREE.BufferAttribute) }; })), stone); m.name = 'poles'; add(m, ...solid); shell.add(m); }
    { const [b, l] = this.lantern(geo('bay', 0)), m = new THREE.Mesh(b, both), e = new THREE.Mesh(l, glow.lens); m.name = 'lantern'; e.name = 'lantern.lens'; for (const o of [m, e]) { add(o, LAYER.MIRROR, LAYER.ROOM); this.night.push(o); this.root.add(o); } }
    for (const n of fx) if (n.startsWith('fx:window.')) for (let k = 0; k < 8; k++) put(n, new THREE.Matrix4().makeRotationZ(k * Math.PI / 4), `window${k}`);
    // ---- the garden and the sky, straight from the HDRIs
    const sky = new THREE.Mesh(new THREE.SphereGeometry(52, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { ...uni, tA: { value: tex.skyGolden }, tB: { value: tex.skyEvening } }, vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * viewMatrix * vec4(position + vec3(0., 1.5, 0.), 1.); gl_Position = p; }',
      fragmentShader: /* glsl */`${OUT} varying vec3 vD; ${SCENE} ${ENV} ${BACK} uniform sampler2D tA, tB; vec3 eq(sampler2D t, vec3 d, float rot){ float az = atan(-d.z, d.x); vec2 u = vec2(.5 - (az - rot) / 6.2831853, asin(clamp(d.y, -1., 1.)) / 3.14159265 + .5); return pow(textureLod(t, u, 0.).rgb, vec3(2.6)) * 16.; }
        void main(){ vec3 d = normalize(vD), c = vec3(0.); if (uSkyW.x > 0.) { vec3 g = eq(tA, d, 2.338741) * 6.2; float hz = exp(-abs(d.y - .03) * 5.); g *= vec3(.86, .97, 1.08); c += mix(g, vec3(5.0, 5.35, 5.3), .16 + .30 * hz) * .86 * uHallW.x; } if (uSkyW.y > 0.) c += eq(tB, d, 2.525) * .42 * uHallW.y; c *= uReveal; if (uBack > 0.) c += backdrop(vD + vec3(0., 1.5, 0.)).rgb; gl_FragColor = vec4(c, 1.); gA = vec4(.5, .5, 1., 0.); gB = vec4(0.); }` })); sky.name = 'sky'; sky.frustumCulled = false; sky.renderOrder = 4; add(sky, LAYER.MIRROR, LAYER.PROBE, LAYER.ROOM); this.root.add(sky);
    // ---- the black stage: a soft light on a distant backdrop, always behind the instrument as one walks round it, and once more in the polish of the floor
    const back = (this.back = new THREE.Mesh(new THREE.SphereGeometry(51, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: uni, vertexShader: 'varying vec3 vW; void main(){ vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }',
      fragmentShader: /* glsl */`${OUT} varying vec3 vW; ${SCENE} ${BACK} void main(){ vec4 g = backdrop(vW); gl_FragColor = vec4(g.rgb, uMirror > .5 ? g.a : 1.); gA = vec4(.5, .5, 1., 0.); gB = vec4(0.); }` }))); back.name = 'backdrop'; back.frustumCulled = false; back.renderOrder = -5; add(back, LAYER.MIRROR); this.root.add(back);
    // ---- floor
    const F = H.floor, px = new Uint16Array(F.n * F.n * 8); F.data.forEach((s, i) => px.set(pack.texels(s, F.n * F.n), i * F.n * F.n * 4)); const half = new Uint16Array(px.length); for (let i = 0; i < px.length; i++) half[i] = THREE.DataUtils.toHalfFloat(px[i] / 65535); const lm = new THREE.DataArrayTexture(half, F.n, F.n, 2); lm.format = THREE.RGBAFormat; lm.type = THREE.HalfFloatType; lm.minFilter = lm.magFilter = THREE.LinearFilter; lm.needsUpdate = true; U.uFloorL.value = lm; U.uFloorM.value.set(...F.max);
    const fm = M.floor, fg = new THREE.CircleGeometry(10.9, 128); fg.rotateX(-Math.PI / 2); this.floor = new THREE.Mesh(fg, fm); this.floor.name = 'floor'; this.floor.frustumCulled = false; this.floor.layers.enable(LAYER.LID); this.floor.layers.enable(LAYER.PROBE); this.root.add(this.floor); this.root.updateMatrixWorld(true);
  }
  /** a gilded pole for every curtain, with rings, brackets and turned finials. It borrows the baked light of the heading it carries. */
  private poles(at: { M: THREE.Matrix4; g: THREE.BufferGeometry; l: THREE.BufferAttribute[] }[]) {
    const H = 7.046, B: THREE.BufferGeometry[] = [], add = (g: THREE.BufferGeometry, x: number, y: number, z: number, flip = false) => { if (flip) g.rotateX(Math.PI); B.push(g.translate(x, y, z)); };
    add(new THREE.CylinderGeometry(.021, .021, 1.02, 18, 1, true), 0, .012, H); const turned = [[0, -.004], [.030, 0], [.035, .008], [.024, .016], [.017, .027], [.031, .037], [.045, .052], [.050, .072], [.043, .094], [.025, .112], [.012, .121], [.015, .131], [.009, .143], [0, .146]].map(([r, y]) => new THREE.Vector2(r, y));
    for (const s of [1, -1]) { add(new THREE.LatheGeometry(turned, 22), 0, .012 + s * .51, H, s < 0); add(new THREE.CylinderGeometry(.011, .015, .25, 10, 1, true).rotateZ(-Math.PI / 2), .125, .012 + s * .455, H); add(new THREE.CylinderGeometry(.058, .066, .018, 22).rotateZ(Math.PI / 2), .240, .012 + s * .455, H); add(new THREE.TorusGeometry(.026, .008, 8, 18).rotateX(Math.PI / 2), 0, .012 + s * .455, H); }
    for (let i = 0; i < 10; i++) add(new THREE.TorusGeometry(.0335, .0048, 7, 22).rotateX(Math.PI / 2 + .10 * Math.sin(i * 2.3)), 0, -.335 + i * .0768 + .006 * Math.sin(i * 5.1), H - .008);
    const one = mergeGeometries(B.map(g => g.index ? g : g))!, n = one.attributes.position.count, out: THREE.BufferGeometry[] = [];
    for (const { M, g, l } of at) {
      const q = one.clone().applyMatrix4(M), p = g.getAttribute('position'), avg = l.map(a => { const s = [0, 0, 0, 0]; let c = 0; for (let i = 0; i < p.count; i++) if (p.getZ(i) > 7.05) { c++; for (let k = 0; k < 4; k++) s[k] += a.array[i * 4 + k]; } return s.map(v => v / Math.max(c, 1)); }), aux = new Uint8Array(n * 4);
      for (let i = 0; i < n; i++) { aux[i * 4] = 3; aux[i * 4 + 1] = 236; } q.setAttribute('aux', new THREE.BufferAttribute(aux, 4)); avg.forEach((s, k) => { const u = new Uint16Array(n * 4); for (let i = 0; i < n * 4; i++) u[i] = s[i & 3]; q.setAttribute(`l${k}`, new THREE.BufferAttribute(u, 4, true)); }); out.push(q);
    }
    return mergeGeometries(out)!;
  }
  /** a theatre lantern: ribbed lamp house, lens tube, barn doors, yoke and cable. It is only there while the lamps are lit, and borrows the light of the ledge it stands on. Returns body and lens */
  private lantern(ledge: THREE.BufferGeometry): [THREE.BufferGeometry, THREE.BufferGeometry] {
    const Y = new THREE.Vector3(0, 1, 0), aim = new THREE.Matrix4().lookAt(AIM, LANTERN, Y).setPosition(LANTERN), stand = new THREE.Matrix4().lookAt(AIM.clone().setY(LANTERN.y), LANTERN, Y).setPosition(LANTERN), B: THREE.BufferGeometry[] = [], put = (g: THREE.BufferGeometry, x = 0, y = 0, z = 0, M = aim) => B.push(g.translate(x, y, z).applyMatrix4(M)), can = (a: number, b: number, l: number, open = false) => new THREE.CylinderGeometry(a, b, l, 28, 1, open).rotateX(Math.PI / 2);
    put(can(.100, .100, .26), 0, 0, -.03); put(can(.100, .058, .045), 0, 0, -.182); for (let i = 0; i < 8; i++) put(can(.113, .113, .005), 0, 0, -.145 + i * .030); put(can(.090, .090, .20, true), 0, 0, .200); put(new THREE.TorusGeometry(.092, .007, 8, 28), 0, 0, .300); put(new THREE.TorusGeometry(.092, .005, 8, 28), 0, 0, .115);
    for (let s = 0; s < 4; s++) { const R = new THREE.Matrix4().makeRotationZ(s * Math.PI / 2); put(new THREE.BoxGeometry(.226, .020, .012).translate(0, .103, .313).applyMatrix4(R)); put(new THREE.PlaneGeometry(s & 1 ? .15 : .20, .135).translate(0, .0675, 0).rotateX(Math.PI / 2 - .42).translate(0, .110, .318).applyMatrix4(R)); }
    for (const s of [1, -1]) { put(new THREE.BoxGeometry(.006, .385, .034), s * .124, -.185, 0, stand); put(new THREE.CylinderGeometry(.020, .024, .030, 14).rotateZ(Math.PI / 2), s * .138, 0, 0, stand); } put(new THREE.BoxGeometry(.254, .008, .034), 0, -.376, 0, stand); put(new THREE.CylinderGeometry(.075, .095, .026, 28), 0, -.394, 0, stand);
    const p = new THREE.Vector3(0, 0, -.20).applyMatrix4(aim), c = new THREE.CatmullRomCurve3([p, p.clone().add(new THREE.Vector3(.10, .015, .04)), new THREE.Vector3(9.02, 9.10, 1.55), new THREE.Vector3(9.10, 8.965, 1.72), new THREE.Vector3(9.35, 8.96, 1.60), new THREE.Vector3(9.58, 8.96, 1.95)]); put(new THREE.TubeGeometry(c, 48, .0065, 7), 0, 0, 0, new THREE.Matrix4());
    const g = mergeGeometries(B)!, n = g.attributes.position.count, q = ledge.getAttribute('position'), L = ['l0', 'l1'].map(k => ledge.getAttribute(k) as THREE.BufferAttribute), s = [0, 0, 0, 0, 0, 0, 0, 0]; let w = 0; for (let i = 0; i < q.count; i++) if (Math.hypot(q.getX(i) - LANTERN.x, q.getY(i) + LANTERN.z, q.getZ(i) - 8.95) < .6) { w++; L.forEach((a, k) => { for (let j = 0; j < 4; j++) s[k * 4 + j] += a.array[i * 4 + j]; }); }
    [0, 1].forEach(k => { const u = new Uint16Array(n * 4); for (let i = 0; i < u.length; i++) u[i] = s[k * 4 + (i & 3)] / Math.max(w, 1); g.setAttribute(`l${k}`, new THREE.BufferAttribute(u, 4, true)); }); const aux = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { aux[i * 4] = 27; aux[i * 4 + 1] = 225; } g.setAttribute('aux', new THREE.BufferAttribute(aux, 4)); return [g, new THREE.CircleGeometry(.088, 32).translate(0, 0, .285).applyMatrix4(aim)];
  }
  /** clear and glowing things carry no baked light */
  private glow(uni: Record<string, THREE.IUniform>): Record<string, THREE.ShaderMaterial> {
    const vs = /* glsl */`varying vec3 vW, vN; varying vec2 vU; varying float vH; uniform float uTime; void main(){ vec3 p = position; FLICK vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; vN = transpose(inverse(mat3(modelMatrix))) * normal; vU = uv; gl_Position = projectionMatrix * viewMatrix * w; }`, head = /* glsl */`${OUT} varying vec3 vW, vN; varying vec2 vU; varying float vH; ${SCENE} ${GRUNGE} ${ENV} ${BACK}`, mk = (f: string, o: Partial<THREE.ShaderMaterialParameters> = {}, flick = 'vH = 0.;') => new THREE.ShaderMaterial({ uniforms: uni, vertexShader: vs.replace('FLICK', flick), fragmentShader: head + f, ...o });
    return {
      // old glass: a faint ripple, a film of dust that catches the low sun, and at night the whole room mirrored
      glass: mk(/* glsl */`void main(){ vec3 V = normalize(cameraPosition - vW), N = normalize(vN); if (dot(N, V) < 0.) N = -N; N = normalize(N + (vec3(vnoise(vW * 2.3), vnoise(vW * 2.3 + 5.), vnoise(vW * 2.3 + 9.)) - .5) * .02); float nv = dot(N, V), F = .08 + .84 * pow(1. - nv, 5.); vec3 R = reflect(-V, N), c = vec3(0.); if (dot(vW.xz, vW.xz) > 0.) c = envR(parallax(vW * vec3(.955, 1., .955), R), .04) * F * step(0., -dot(R.xz, vW.xz)); vec3 L, k = keyLight(vW, L); vec3 g = gr(0., vU * .9), h = gr(2., vU * .6); c += k * (.0025 + .010 * g.b * g.b + .006 * h.b) * (.35 + 2.2 * pow(max(dot(-V, L), 0.), 6.)); gl_FragColor = vec4(c * uReveal, 0.); gA = vec4(0.); gB = vec4(0.); }`, { side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor }),
      crystal: mk(/* glsl */`void main(){ vec3 V = normalize(cameraPosition - vW), N = normalize(vN); if (dot(N, V) < 0.) N = -N; float nv = clamp(dot(N, V), 0., 1.), F = .05 + .95 * pow(1. - nv, 5.); vec3 a = refract(-V, N, .645), b = refract(-V, N, .660), c_ = refract(-V, N, .678); a = reflect(a, normalize(N + vec3(.3, .2, .1))); b = reflect(b, normalize(N + vec3(.3, .2, .1))); c_ = reflect(c_, normalize(N + vec3(.3, .2, .1))); vec3 p = vW; vec3 t = vec3(envR(parallax(p, a), .03).r, envR(parallax(p, b), .03).g, envR(parallax(p, c_), .03).b), c = t * vec3(.90, .92, .92) + envR(parallax(p, reflect(-V, N)), .02) * F; float sp = pow(h12(floor(vW.xy * 90.) + floor(vW.z * 90.) + floor(V.xz * 40.)), 40.); c += (vec3(1., .74, .46) * uLamp * 26. + vec3(1., .85, .6) * uHallW.x * 40.) * sp * step(.55, fract(dot(N, vec3(7.1, 3.3, 5.7)))) ; c += vec3(1., .70, .42) * uLamp * (.25 + 2.6 * pow(1. - abs(dot(N, vec3(0., 1., 0.))), 1.5) * (.35 + .65 * fract(dot(N, vec3(5.3, 9.1, 3.7)) * 2.))); c *= uReveal; if (uBack > 0.) c += backdrop(vW).rgb; gl_FragColor = vec4(c, alpha(vW.y)); gA = vec4(octE(normalize((viewMatrix * vec4(N, 0.)).xyz)), .1, 0.); gB = vec4(0.); }`, { side: THREE.DoubleSide }),
      bulb: mk(/* glsl */`void main(){ vec3 V = normalize(cameraPosition - vW), N = normalize(vN); float nv = abs(dot(N, V)); vec3 c = mix(vec3(1., .42, .12), vec3(1., .72, .40), nv) * uLamp * (uMirror > 2.5 ? 16. : 34.) + vec3(.70, .66, .58) * envR(N, 1.) * .8 + envR(parallax(vW, reflect(-V, N)), .1) * .06; c *= uReveal; if (uBack > 0.) c += backdrop(vW).rgb; gl_FragColor = vec4(c, alpha(vW.y)); gA = vec4(octE(normalize((viewMatrix * vec4(N, 0.)).xyz)), .3, 0.); gB = vec4(0.); }`),
      // the lantern's stepped lens: dull from the side, blinding for whoever stands in the beam
      lens: mk(/* glsl */`void main(){ vec3 V = normalize(cameraPosition - vW), N = normalize(vN); float r = length(vU - .5) * 2.; gl_FragColor = vec4(vec3(1., .80, .55) * uLamp * (2.2 + 70. * pow(max(dot(N, V), 0.), 48.)) * (.72 + .28 * cos(r * 34.)) * uReveal, alpha(vW.y)); gA = vec4(octE(normalize((viewMatrix * vec4(N, 0.)).xyz)), .3, 0.); gB = vec4(0.); }`),
      // three wax candles to a stick: blue root, clear dark heart round the wick, amber body, a tip that never stands still
      flame: mk(/* glsl */`void main(){ float h = clamp(vH, 0., 1.), x = abs(vU.x - .5) / .2077, w = 1.72 * pow(h + .012, .62) * pow(max(1. - h, 0.), .95), body = smoothstep(1., .15, x / max(w, .02)) * smoothstep(1., .90, h); vec3 c = mix(vec3(.05, .10, .42), mix(vec3(1., .60, .22), vec3(1., .40, .09), smoothstep(.55, 1., h)), smoothstep(.04, .26, h)) * body * (.30 + 1.0 * smoothstep(.10, .45, h)); gl_FragColor = vec4(c * uLamp * (uMirror > 2.5 ? 10. : 15.) * uReveal, 0.); gA = vec4(0.); gB = vec4(0.); }`, { side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor },
        /* glsl */`{ float mid = step(abs(p.x), .05), b = mix(.3582, .3772, mid), cx = (1. - mid) * sign(p.x) * .106, s = dot((modelMatrix * vec4(cx, 0., b, 1.)).xyz, vec3(7.1, 3.7, 5.3)); vH = clamp((p.z - b) / .0238, 0., 1.); float k = vH * vH; p = vec3(cx + (p.x - cx) * 1.25, p.y * 1.25, b - .004 + vH * .040); p.x += k * .008 * (sin(uTime * 6.1 + s) * .6 + sin(uTime * 13.7 + s * 2.) * .4); p.y += k * .006 * sin(uTime * 7.3 + s * 1.7); p.z += k * .010 * (sin(uTime * 9.1 + s) * .5 + sin(uTime * 17. + s * 3.) * .5); }`),
    };
  }
  set assembled(k: number) { (this.floor.material as THREE.ShaderMaterial).uniforms.uAsm.value = k; }
  /** the hall can leave the stage altogether */
  set shell(v: boolean) { this.shellOn = v; this.sync(); }
  sync() { const on = this.shellOn && U.uHallW.value.x + U.uHallW.value.y > 1e-5, lit = HU.uLamp.value > .002; for (const m of this.still) m.visible = on; for (const m of this.night) m.visible = on && lit; if (this.back) this.back.visible = HU.uBack.value > .0005; }
}

// ---- floor -------------------------------------------------------------------------------------------------------------------------
const FLOOR = /* glsl */`${OUT} varying vec3 vW; ${SCENE} ${GRUNGE} ${ENV} ${FLOOR_PATTERN} ${FLOOR_LITE}
uniform mediump sampler2DArray uC, uD; uniform sampler2D uRel, tMir, tAO; uniform mat4 uMir; uniform float uAsm, uFloorVis;
vec2 rot(vec2 p, float a){ float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }
void main(){
  vec2 p = vec2(vW.x, -vW.z), dx = dFdx(p), dy = dFdy(p); float R = length(p), th = atan(p.y, p.x); vec3 V = normalize(cameraPosition - vW), up3 = vec3(0., 1., 0.); float fw = (length(dx) + length(dy)) * .5 + 1e-5, kind, jd; vec2 id; pattern(p, kind, jd, id); vec2 h = h22(id + 11.7); bool carpet = kind > 5.5 && kind < 6.5;
  vec3 g0 = texture(uG, vec3(p * .43, 0.)).rgb, g1 = texture(uG, vec3(p * .21 + .3, 1.)).rgb, g2 = texture(uG, vec3(p * .34 + .6, 2.)).rgb; vec3 alb, N = up3; float r, met = 0., J = 0., sheen = 0., ao = 1.;
  { vec2 a = (vec2(p.x, p.y + 1.25) - vec2(-2., -1.2)) / vec2(4., 5.1); if (all(greaterThan(a, vec2(0.))) && all(lessThan(a, vec2(1.)))) ao = texture2D(tAO, a).r; ao = mix(1., ao, uAsm); ao = mix(ao, ao * ao, .7 * min(uHallW.y, 1.)); }                                 // at night most of it falls from the chandelier, straight onto the lid
  if (carpet) {                                                                                       // hand-knotted wool: crimson damask, two woven borders in old gold, pile that remembers every step
    vec3 t = texture(uC, vec3(p * 2.6, 7.)).rgb, q = texture(uD, vec3(p * 2.6, 7.)).rgb, s = texture(uS, vec3(p * 7., 6.)).rgb; alb = t * .55 + vec3(.235, .020, .022) * (.35 + .55 * s.b);
    float bo = R < 4. ? (R - 2.78) / .30 : (5.36 - R) / .34, NB = R < 4. ? 15. : 26.; vec2 uv = vec2(th / TAU * NB * 2., .02 + .40 * clamp(bo, 0., 1.)); vec2 gx = vec2(length(dx) / R * NB * 2. / TAU, length(dx) * 1.2), gy = vec2(length(dy) / R * NB * 2. / TAU, length(dy) * 1.2); float mo = smoothstep(.34, .44, textureGrad(uRel, uv * .5, gx * .5, gy * .5).b) * step(0., bo) * step(bo, 1.), ln = smoothstep(.0, .012, .020 - abs(abs(bo - .5) - .57) * .32) ;
    { float ring = floor((R - 3.16) / .72), cn = 14. + ring * 4., sx = th / TAU * cn + mod(ring, 2.) * .5; vec2 c = vec2(abs(fract(sx) - .5) * 2., fract((R - 3.16) / .72)); float fd = R > 3.12 && R < 4.98 ? 1. : 0.; vec2 q_ = vec2(c.x * .98 + .01, .48 + c.y * 1.48); float da = smoothstep(.36, .48, textureGrad(uRel, q_ * .5, dx * .35, dy * .35).b) * fd; alb = mix(alb, alb * vec3(1.55, 1.5, 1.4) + vec3(.010, .002, .001), da * .55); }
    float gold = max(mo, ln) * (.70 + .5 * s.b) * (1. - smoothstep(.55, .95, g1.r) * .45); alb = mix(alb, vec3(.40, .245, .085) * (.55 + .7 * s.b), gold * .88); float edge = smoothstep(.06, .0, min(abs(R - 2.73), abs(R - 5.42)) - .02); alb *= 1. - .5 * edge;
    vec2 lay = vec2(vnoise(vec3(p * 1.1, 3.)) - .5, vnoise(vec3(p * 1.1, 9.)) - .5) + .5 * vec2(vnoise(vec3(p * 4.3, 1.)) - .5, vnoise(vec3(p * 4.3, 6.)) - .5); float pile = dot(normalize(V.xz + 1e-4) * vec2(1., -1.), lay) * (1. - V.y * .6); alb *= 1. + pile * .75; float tread = exp(-pow((R - 4.2) / .66, 2.)) * smoothstep(.25, .85, g2.b * .6 + g1.b * .5); alb = mix(alb, vec3(lumi(alb)) * vec3(1.62, .92, .74) * 1.12, .16 + smoothstep(.45, .95, g1.r) * .26 + tread * .26); alb += vec3(.12, .10, .08) * smoothstep(.72, 1., g0.b) * .20;
    N = normalize(vec3((q.r * 2. - 1.) * .9 + (s.r * 2. - 1.) * 1.1 + lay.x * .30, 1., -((q.g * 2. - 1.) * .9 + (s.g * 2. - 1.) * 1.1 + lay.y * .30))); r = 1.; sheen = 1.;
  } else {
    float K = kind > 6.5 ? .42 : kind < .5 ? .62 : 1.05, a = h.x * TAU, l = kind < .5 ? 0. : kind < 1.5 ? 4. : kind < 2.5 ? 3. : kind < 3.5 ? 6. : kind < 4.5 ? 9. : kind < 5.5 ? 11. : 3.; vec2 u = rot(p, a) * K + h * 7., gx = rot(dx, a) * K, gy = rot(dy, a) * K; alb = textureGrad(uC, vec3(u, l), gx, gy).rgb; vec3 q = textureGrad(uD, vec3(u, l), gx, gy).rgb;
    alb *= kind > 6.5 ? vec3(1.9, 1.78, 1.56) * mix(.75, 1.30, h.y) : kind > 1.5 && kind < 2.5 ? vec3(.85, .82, .80) : vec3(mix(.88, 1.10, h.y)); if (kind > 6.5) alb += vec3(.034, .032, .026); if (kind > 2.5 && kind < 3.5) { met = 1.; alb = vec3(.78, .52, .215) * (.75 + .4 * q.b) * mix(vec3(1.), vec3(.62, .48, .36), smoothstep(.3, .9, g1.r) * .7); }
    float walk = smoothstep(5.8, 6.7, R) * smoothstep(9.3, 8.0, R), rub = clamp(g2.b * .55 + g1.b * .35 + g1.r * .25, 0., 1.); r = .050 + rub * (.075 + .10 * walk) + g0.g * .11 + g0.r * .05 + (q.b - .4) * .05 + met * .10; alb *= 1. - .10 * g0.g;
    float dst = (g0.b * .5 + .25) * (smoothstep(8.4, 9.9, R) * .9 + smoothstep(.16, .02, abs(R - 5.86)) + smoothstep(.12, .02, abs(R - 2.46)) * .8 + .05); alb = mix(alb, vec3(.36, .315, .25), clamp(dst * .35, 0., .6)); r = mix(r, .75, clamp(dst * .7, 0., .8)); met *= 1. - clamp(dst, 0., .7);
    float jw = kind > 6.5 || R > 5.7 ? .0011 : .0005; J = 1. - smoothstep(jw, jw + max(fw, .0010), jd); J *= min(1., jw * 3.6 / fw + .15); alb = mix(alb, alb * vec3(.30, .25, .20) + vec3(.010, .008, .005), J * .85); r = mix(r, .55, J); N = normalize(vec3((h - .5) * .0036 + (vec2(vnoise(vec3(p * 4., 1.)), vnoise(vec3(p * 4., 7.))) - .5) * .0040 + (q.rg * 2. - 1.) * .012 * vec2(1., -1.), 1.).xzy);
  }
  vec3 L = floorLight(p) * ao; float nv = clamp(dot(N, V), 0., 1.); vec3 f0 = mix(vec3(carpet ? .02 : .046), alb, met), F = fres(f0, nv, r), dif, sp = vec3(0.), key = vec3(0.), Lw, kc = keyLight(vW, Lw); float ph = ign(gl_FragCoord.xy, uFrame) * TAU;
  if (lumi(kc) > 1e-4) { float sh = sunShadow(vW, up3, ph, uMirror > .5 ? 6 : 16); if (sh > .003) sh *= keyShadow(vW, up3, ph, uMirror > .5 ? 6 : 16); if (sh > 0.) { float nl = max(dot(N, Lw), 0.); key = kc * sh * (alb * (1. - met) * .3183 * (carpet ? mix(nl, Lw.y, .4) : nl) + (carpet ? alb * .3183 * pow(1. - nv, 2.) * .8 * Lw.y : F * ggx(N, V, Lw, max(r, .11)) * nl)); } }
  dif = alb * (1. - met) * L * (1. - F); if (carpet) { vec3 rt = clamp(envR(N, 1.) / max(envR(up3, 1.), vec3(1e-4)), .4, 1.6); dif = alb * L * mix(vec3(1.), rt, .6) * (1. + 1.3 * pow(1. - nv, 2.5)); }
  if (!carpet) {
    if (uMirror < .5) { vec4 mc = uMir * vec4(vW + vec3(N.x, 0., N.z) * 2.2, 1.); vec2 mu = mc.xy / mc.w, xi = fract(vec2(ign(gl_FragCoord.xy, 0.), ign(gl_FragCoord.yx + 71., 0.)) + uFrame * vec2(.7548776662, .5698402910)), ig = sqrt(xi.x) * vec2(cos(TAU * xi.y), sin(TAU * xi.y)); float hh = textureLod(tMir, mu, 2.5).a, dist = length(cameraPosition - vW), cone = r * r * 1.9 * clamp(hh + .015, 0., 3.) / (dist + hh + .1); vec2 rad = vec2(.42, 1.) * cone * vec2(uRes.y / uRes.x, 1.); float lod = clamp(log2(max(cone * uRes.y * .22, 1.)), 0., 5.5); sp = min(textureLod(tMir, mu + ig * rad, lod).rgb, 24.) * F * (1. - J * .8) * mix(1., .55, smoothstep(.2, .7, r)); }
    else sp = L * F * .8; }
  float vis = uFloorVis; gl_FragColor = vec4(((dif + key) * vis + sp * mix(.55, 1., vis)) * uReveal, 1.); gA = vec4(octE(normalize((viewMatrix * vec4(up3, 0.)).xyz)), r, 0.); gB = vec4(dif * vis * uReveal, 0.);
}`;
