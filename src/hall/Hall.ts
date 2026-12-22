// The rotunda: path-traced vertex light, parallax-corrected reflections and an opus-sectile marble floor with a true planar mirror.
import * as THREE from 'three';
import type { Pack } from '../core/pack';
import { FLOOR_PATTERN, SCENE, U } from '../core/glsl';
import { LAYER } from '../core/pipeline';
import type { Tex } from '../core/materials';

export interface HallHead { maxL: { day: number; sun: number; night: number }; maxWin: number; maxFloor: { day: number; sun: number; night: number }; envHi: number; KS: number }
export const HU = { uEnvA: { value: null as THREE.Texture | null }, uLod: { value: 5 }, uWin: { value: new THREE.Vector2(1, 0) }, uCove: { value: 1 }, uFloorVis: { value: 1 }, uAwe: { value: 0 }, uReveal: { value: 1 } };

const OUT = /* glsl */`layout(location = 1) out highp vec4 gA; layout(location = 2) out highp vec4 gB;`;
const ENV = /* glsl */`uniform samplerCube uEnvA, uEnvB; uniform float uLod;
vec3 envR(vec3 d, float r){ float l = uLod * r * (2. - r); return textureLod(uEnvA, d, l).rgb * uEnvW.x + textureLod(uEnvB, d, l).rgb * uEnvW.y; }
vec3 fres(vec3 f0, float nv, float r){ return f0 + (max(vec3(1. - r), f0) - f0) * pow(1. - nv, 5.); }`;
const VERT = /* glsl */`attribute vec4 l0, l1; varying vec4 vL0, vL1; varying vec3 vW, vN; varying vec2 vU; varying vec3 vVN; void main(){ vL0 = l0 * l0; vL1 = l1 * l1; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = mat3(modelMatrix) * normal; vVN = normalMatrix * normal; vU = uv; gl_Position = projectionMatrix * viewMatrix * w; }`;

type Look = { tex?: keyof Tex; tex2?: keyof Tex; scale: number; tint: [number, number, number]; rough: number; metal?: number; gain?: number; noise?: number; code?: string };
const LOOKS: Record<string, Look> = {
  white: { tex: 'marble_white', scale: .42, tint: [.80, .79, .77], rough: .26 }, column: { tex: 'marble_white', scale: .31, tint: [.80, .785, .765], rough: .20 }, nero: { tex: 'marble_black', scale: .9, tint: [1.1, 1.1, 1.1], rough: .13 },
  wall: { tex: 'marble_white', scale: .30, tint: [.80, .765, .715], rough: .30, code: /* glsl */`{ vec2 g = vU / vec2(1.02, 1.28); vec2 id = floor(g), f = fract(g); float s = h12(id + 3.); alb *= .90 + .16 * s; }` }, niche: { tex: 'marble_grey', scale: .7, tint: [.70, .70, .72], rough: .36 }, frieze: { tex: 'marble_grey', scale: .6, tint: [.52, .52, .54], rough: .3 },
  plaster: { scale: 1, tint: [.75, .735, .70], rough: .78, noise: 1 }, gilt: { scale: 1, tint: [.86, .56, .24], rough: .34, metal: 1 }, bronze: { scale: 1, tint: [.21, .145, .095], rough: .42, metal: 1 }, urn: { tex: 'marble_black', scale: 2.2, tint: [1.4, 1.35, 1.3], rough: .12 },
};

export class Hall {
  root = new THREE.Group(); floor: THREE.Mesh; meshes: THREE.Mesh[] = []; seg = new THREE.Vector4(1, 1, 1, 1);
  constructor(pack: Pack<HallHead>, tex: Tex, light: { day: THREE.Texture; sun: THREE.Texture; night: THREE.Texture; ao: THREE.Texture }, mirror: { value: THREE.Texture | null }, mirrorMat: { value: THREE.Matrix4 }, tick?: () => void) {
    const H = pack.head; const shell = new THREE.Group(); shell.rotation.x = -Math.PI / 2; this.root.add(shell);
    for (const n of pack.names) {
      const g = pack.geometry(n); let m: THREE.ShaderMaterial;
      if (n === 'window') m = new THREE.ShaderMaterial({ uniforms: { ...U, ...HU, uMW: { value: H.maxWin } }, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: /* glsl */`${OUT} varying vec4 vL0, vL1; varying vec3 vW, vN, vVN; varying vec2 vU; ${SCENE} uniform float uMW, uReveal; uniform vec2 uWin;
        void main(){ vec3 c = (vL0.rgb * uWin.x + vL1.rgb * uWin.y) * uMW; float h = clamp((vW.y - 1.) / 4.2, 0., 1.); float n = vnoise(vec3(vU * 1.3, 2.)) * .5 + vnoise(vec3(vU * 5., 5.)) * .25; c *= mix(.52, 1.12, h) * (.82 + .36 * n); gl_FragColor = vec4(c * uReveal, uMirror > .5 ? (uMirror > 1.5 ? 1. : max(vW.y, 0.)) : 1.); gA = vec4(octE(vec3(0., 0., 1.)), 1., 0.); gB = vec4(0.); }` });
      else {
        const L = LOOKS[n] ?? LOOKS.white; m = new THREE.ShaderMaterial({ uniforms: { ...U, ...HU, tM: { value: L.tex ? tex[L.tex] : null }, tR: { value: tex.marble_white_r }, uTint: { value: new THREE.Vector3(...L.tint) }, uML: { value: new THREE.Vector3(H.maxL.day, H.maxL.sun, H.maxL.night) } }, vertexShader: VERT, fragmentShader: /* glsl */`${OUT} varying vec4 vL0, vL1; varying vec3 vW, vN, vVN; varying vec2 vU; ${SCENE} ${ENV} uniform sampler2D tM, tR; uniform vec3 uTint, uML; uniform float uReveal;
        void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vW); vec3 day = vL0.rgb * uML.x, night = vL1.rgb * uML.z; vec3 L = day * uHallW.x + vL0.a * uML.y * vec3(1.06, 1., .90) * uHallW.y + night * uHallW.z;
          vec3 alb = uTint; float r = ${L.rough.toFixed(3)}; ${L.tex ? `{ vec2 u = vU * ${L.scale.toFixed(3)}; vec3 t = texture2D(tM, u).rgb; alb *= t; float rr = texture2D(tR, u * 1.7).r; r *= .72 + .7 * rr; }` : ''} ${L.noise ? `{ float n = vnoise(vW * 1.7) * .5 + vnoise(vW * 7.) * .3 + vnoise(vW * 31.) * .2; alb *= .93 + .12 * n; }` : ''} ${L.code ?? ''}
          vec3 dif, sp; float nv = clamp(dot(N, V), 0., 1.); vec3 R = reflect(-V, N); vec3 e = envR(parallax(vW, R), r); float occ = clamp(lumi(L) / (lumi(envR(N, 1.)) * 1.0 + 1e-3), 0., 1.); occ = mix(occ, 1., .12) * smoothstep(-.35, .15, R.y + .25);
          ${L.metal ? `vec3 F = fres(alb, nv, r); float g = vnoise(vW * 46.); dif = vec3(0.); sp = mix(e * occ, L * 1.25, .55) * F * (.86 + .28 * g);` : `vec3 F = fres(vec3(.045), nv, r); dif = alb * L * (1. - F); sp = e * F * occ;`}
          vec3 c = (dif + sp) * uReveal; gl_FragColor = vec4(c, uMirror > .5 ? (uMirror > 1.5 ? 1. : max(vW.y, 0.)) : 1.); gA = vec4(octE(normalize(vVN)), r, 0.); gB = vec4(c * .8, 0.); }` });
      }
      m.name = 'hall-' + n; const me = new THREE.Mesh(g, m); me.name = n; me.frustumCulled = false; if (!['urn', 'niche', 'bronze'].includes(n)) me.layers.enable(LAYER.MIRROR); if (['column', 'nero', 'wall', 'window', 'white'].includes(n)) me.layers.enable(LAYER.LID); shell.add(me); this.meshes.push(me); tick?.();
    }
    // floor -----------------------------------------------------------------------------------------------------------
    const fm = new THREE.ShaderMaterial({ uniforms: { ...U, ...HU, tW: { value: tex.marble_white }, tG: { value: tex.marble_grey }, tK: { value: tex.marble_black }, tR: { value: tex.marble_white_r }, tMir: mirror, uMir: mirrorMat, tD: { value: light.day }, tS: { value: light.sun }, tN: { value: light.night }, tAO: { value: light.ao }, uMF: { value: new THREE.Vector3(H.maxFloor.day, H.maxFloor.sun, H.maxFloor.night) }, uAsm: { value: 1 } },
      vertexShader: /* glsl */`varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */`${OUT} varying vec3 vW; ${SCENE} ${ENV} uniform sampler2D tW, tG, tK, tR, tMir, tD, tS, tN, tAO; uniform mat4 uMir; uniform vec3 uMF; uniform float uAsm, uFloorVis, uReveal;
        vec2 rot(vec2 p, float a){ float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }
        ${FLOOR_PATTERN}
        void main(){
          vec2 p = vec2(vW.x, -vW.z); vec3 V = normalize(cameraPosition - vW); float kind, jd; vec2 id; pattern(p, kind, jd, id); float fw = length(fwidth(vW.xz)) * .7 + 1e-5; vec2 h = h22(id + 11.7); vec2 u = rot(p, h.x * TAU) * .30 + h * 7.;
          vec3 w = texture2D(tW, u).rgb * .80, g = texture2D(tG, u * 1.1).rgb * 1.35, k = texture2D(tK, u * 1.6).rgb * 1.2; vec3 alb = kind < .5 ? w : kind < 1.5 ? g : kind < 2.5 ? k : vec3(.78, .56, .28); alb *= .92 + .15 * h.y; vec4 rr = texture2D(tR, u * 1.3); float wear = vnoise(vec3(p * .8, 1.)) * .6 + vnoise(vec3(p * 3.1, 4.)) * .4; float r = (kind > 2.5 ? .20 : .055) + rr.r * .10 + wear * .07;
          float J = 1. - smoothstep(.0006, .0006 + max(fw, .0009), jd); J *= min(1., .0022 / fw + .18); alb = mix(alb, alb * vec3(.34, .31, .28), J); r = mix(r, .5, J);
          vec2 lu = p / 22.8 + .5; vec3 day = texture2D(tD, lu).rgb, sun = texture2D(tS, lu).rgb, ni = texture2D(tN, lu).rgb; day *= day * uMF.x; sun *= sun * uMF.y; ni *= ni * uMF.z; vec3 L = day * uHallW.x + sun * uHallW.y + ni * uHallW.z; vec2 au = (vec2(p.x, p.y + 1.25) - vec2(-2., -1.2)) / vec2(4., 5.1); float ao = 1.; if (all(greaterThan(au, vec2(0.))) && all(lessThan(au, vec2(1.)))) ao = texture2D(tAO, au).r; ao = mix(1., ao, uAsm);
          vec3 N = normalize(vec3((h - .5) * .0030 + (vec2(vnoise(vec3(p * 5., 1.)), vnoise(vec3(p * 5., 7.))) - .5) * .0032, 1.).xzy); float nv = clamp(dot(N, V), 0., 1.); vec3 f0 = kind > 2.5 ? alb : vec3(.048); vec3 F = fres(f0, nv, r);
          vec3 dif = kind > 2.5 ? vec3(0.) : alb * L * ao * (1. - F);
          vec4 mc = uMir * vec4(vW + vec3(N.x, 0., N.z) * 2.2, 1.); vec2 mu = mc.xy / mc.w; vec2 ig = vogel(int(ign(gl_FragCoord.xy, uFrame) * 16.), 16, uFrame * 2.4); float hh = textureLod(tMir, mu, 2.5).a; float dist = length(cameraPosition - vW); float cone = r * r * 1.9 * clamp(hh * 1.0 + .015, 0., 3.) / (dist + hh + .1); vec2 rad = vec2(.42, 1.) * cone * vec2(uRes.y / uRes.x, 1.); float lod = clamp(log2(max(cone * uRes.y * .22, 1.)), 0., 5.5); vec3 rf = textureLod(tMir, mu + ig * rad, lod).rgb; rf = min(rf, 24.);
          vec3 sp = rf * F * (1. - J * .8);
          vec3 key = vec3(0.), Lw, kc = keyLight(vW, Lw); if (lumi(kc) > 1e-4) { kc *= keyShadow(vW, vec3(0., 1., 0.), ign(gl_FragCoord.xy, uFrame) * TAU, 16); float nl = max(Lw.y, 0.); vec3 H = normalize(Lw + V); float a2 = pow(max(r, .12), 4.), nh = max(dot(N, H), 0.), dd = nh * nh * (a2 - 1.) + 1.; key = kc * nl * (alb * (kind > 2.5 ? 0. : .3183) + F * min(a2 / (3.1416 * dd * dd) * .25, 40.)); }
          float vis = uFloorVis; gl_FragColor = vec4(((dif + key) * vis + sp * mix(.55, 1., vis)) * uReveal, 1.); gA = vec4(octE(normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz)), r, 0.); gB = vec4(dif * vis * uReveal, 0.);
        }` });
    fm.name = 'floor'; const fg = new THREE.CircleGeometry(11.42, 128); fg.rotateX(-Math.PI / 2); this.floor = new THREE.Mesh(fg, fm); this.floor.name = 'floor'; this.floor.frustumCulled = false; this.floor.layers.enable(LAYER.LID); this.root.add(this.floor);
  }
  set assembled(k: number) { (this.floor.material as THREE.ShaderMaterial).uniforms.uAsm.value = k; }
  set shell(v: boolean) { for (const m of this.meshes) m.visible = v; }
}
