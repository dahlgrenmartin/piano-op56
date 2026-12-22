// Physical materials for the instrument. MeshPhysicalMaterial supplies the BRDF; everything around it is replaced:
// parallax-corrected dual environment, directional occlusion volume, PCSS shaft light, G-buffer outputs and per-substance micro detail.
import * as THREE from 'three';
import { FLOOR_PATTERN, SCENE, U } from './glsl';

export type Tex = Record<'marble_white' | 'marble_white_r' | 'marble_black' | 'marble_grey' | 'spruce' | 'spruce_h' | 'felt_n' | 'felt_h' | 'cast_n' | 'micro' | 'streak' | 'maple' | 'maple_n' | 'walnut', THREE.Texture>;

interface Spec {
  color: [number, number, number]; metal?: number; rough: number; map?: keyof Tex; mapGain?: number; normal?: keyof Tex; nScale?: number; scale?: number; nTile?: number;
  sheen?: [number, number, number]; sheenRough?: number; ior?: number; code?: string; clear?: number; kind?: 'lacquer' | 'metal' | 'wood' | 'felt' | 'key';
}
// `code` runs after the base maps are read. In scope: c (albedo), r (roughness), m (metalness), N offsets via nAdd (tangent xy), uvm (metres), P (piano space, m)
const LACQ = /* glsl */`{
  { float fd = dot(P, uFinP.xyz) + uFinP.w + (vnoise(P * 22.) - .5) * .05; float fk = fd > 0. ? uFin.x : uFin.y; if (fk > .5) { vec3 wl = texture2D(uWal, uvm * vec2(1.15, .8)).rgb; c = fk < 1.5 ? vec3(.56, .545, .51) : pow(wl, vec3(1.75)) * vec3(.46, .315, .215); } totalEmissiveRadiance += exp(-abs(fd) * 80.) * uFin.z * vec3(1., .93, .82) * .9; }
  vec4 mc = texture2D(uMicro, uvm * 1.35), mc2 = texture2D(uMicro, uvm.yx * 3.1 + .37); float sc = mc.r + mc2.r * .5;
  r += sc * .055 + mc.g * .035 * smoothstep(.2, .9, vnoise(P * 3.)) ; float dust = max(mc.b, mc2.b * .7) * uDust * smoothstep(.55, 1., wn.y); c += vec3(.05, .048, .045) * dust; r = mix(r, .8, dust * .6);
  nAdd += (vec2(sc) - .02) * .012 * vec2(sin(uvm.x * 90.), cos(uvm.y * 70.)); nAdd += (vec2(vnoise(P * 34.), vnoise(P * 34. + 9.)) - .5) * .0022; }`;
const METAL = (k: number, tarnish = .5) => /* glsl */`{ float st = texture2D(uStreak, uvm * 9.).r - .5; vec4 mc = texture2D(uMicro, uvm * 4.); float t = vnoise(P * 60.) * .6 + vnoise(P * 17.) * .4; r += st * ${k.toFixed(3)} + mc.r * .10 + mc.g * .10; c *= mix(vec3(1.), vec3(.86, .80, .74), t * ${tarnish.toFixed(2)}); }`;
const WOODV = /* glsl */`{ float v = h12(vec2(vInst * 7.13, 3.1)); c *= mix(vec3(.90, .87, .83), vec3(1.06, 1.05, 1.03), v); }`;
const LAM = (ply: number) => /* glsl */`{ float k = P.z * ${ply.toFixed(1)}; float l = fract(k), e = smoothstep(.0, .06, l) * smoothstep(1., .94, l); float id = h12(vec2(floor(k), 1.7)); c *= mix(vec3(.36, .28, .22), vec3(1.), e) * mix(.78, 1.1, id); }`;
const SPECS: Record<string, Spec> = {
  lacquer: { color: [.0042, .0042, .0046], rough: .045, ior: 1.86, code: LACQ, kind: 'lacquer' },
  lacquerSatin: { color: [.009, .009, .0095], rough: .30, code: LACQ, kind: 'lacquer' },
  brass: { color: [.905, .655, .305], metal: 1, rough: .17, code: METAL(.16, .75), kind: 'metal' },
  steel: { color: [.62, .615, .61], metal: 1, rough: .23, code: METAL(.18, .4), kind: 'metal' },
  steelBright: { color: [.74, .735, .73], metal: 1, rough: .16, code: METAL(.10, .2), kind: 'metal' },
  steelBlue: { color: [.27, .29, .345], metal: 1, rough: .24, code: METAL(.2, .5), kind: 'metal' },
  iron: { color: [.10, .10, .105], metal: 1, rough: .5, normal: 'cast_n', nScale: .4, nTile: 14, kind: 'metal' },
  gold: { color: [.80, .535, .215], metal: 1, rough: .36, normal: 'cast_n', nScale: .20, nTile: 7, kind: 'metal', code: /* glsl */`{ float g = texture2D(uMicro, uvm * 5.).b, f = vnoise(P * 420.); r += (f - .5) * .10; c *= .93 + .14 * f; c = mix(c, c * vec3(.72, .60, .48), (1. - visN) * .55); c += g * .04; }` },
  spruce: { color: [.88, .84, .78], map: 'spruce', rough: .34, scale: 2, kind: 'wood', code: /* glsl */`{ r += (1. - lumi(c)) * .12; }` },
  spruceKey: { color: [.95, .93, .90], map: 'spruce', rough: .55, scale: 5, kind: 'wood', code: WOODV },
  maple: { color: [.83, .73, .60], map: 'maple', normal: 'maple_n', nScale: .35, rough: .52, scale: 5, kind: 'wood', code: WOODV },
  mapleLam: { color: [.72, .56, .40], map: 'maple', rough: .5, scale: 3, kind: 'wood', code: LAM(230) },
  mapleDark: { color: [.34, .22, .13], map: 'maple', rough: .36, scale: 4, kind: 'wood' },
  walnut: { color: [.40, .24, .145], map: 'walnut', rough: .46, scale: 6, kind: 'wood', code: WOODV },
  walnutLam: { color: [.52, .34, .22], map: 'walnut', rough: .5, scale: 4, kind: 'wood', code: LAM(300) },
  felt: { color: [.86, .84, .775], rough: 1, normal: 'felt_n', nScale: .85, nTile: 42, sheen: [.34, .33, .31], sheenRough: .55, kind: 'felt' },
  feltRed: { color: [.36, .012, .018], rough: 1, normal: 'felt_n', nScale: .9, nTile: 38, sheen: [.40, .06, .06], sheenRough: .5, kind: 'felt' },
  feltGreen: { color: [.018, .125, .062], rough: 1, normal: 'felt_n', nScale: .9, nTile: 38, sheen: [.05, .20, .12], sheenRough: .5, kind: 'felt' },
  feltBlue: { color: [.075, .05, .20], rough: 1, normal: 'felt_n', nScale: .8, nTile: 42, sheen: [.12, .10, .25], sheenRough: .5, kind: 'felt' },
  leather: { color: [.52, .355, .20], rough: .84, normal: 'felt_n', nScale: .3, nTile: 60, sheen: [.15, .12, .08], sheenRough: .6, kind: 'felt' },
  ivory: { color: [.835, .805, .735], rough: .155, ior: 1.54, kind: 'key', code: /* glsl */`{ float g = texture2D(uStreak, uvm.yx * vec2(5., 3.)).r - .5, v = h12(vec2(vInst, 5.7)); c *= 1. + g * .055; c *= mix(vec3(.965, .955, .93), vec3(1.), v); vec4 mc = texture2D(uMicro, uvm * 3.5 + v * 7.); r += mc.r * .10 + mc.g * .11 + g * .04; }` },
  ebony: { color: [.0125, .0112, .0105], rough: .30, kind: 'key', code: /* glsl */`{ float g = texture2D(uStreak, uvm * vec2(6., 14.)).r - .5, v = h12(vec2(vInst, 2.7)); c *= 1. + g * 1.3; r += g * .20; vec4 mc = texture2D(uMicro, uvm * 3. + v * 5.); r += mc.g * .13 - .04; nAdd.y += g * .03; }` },
  rubber: { color: [.018, .018, .018], rough: .7 }, castAlu: { color: [.60, .60, .605], metal: 1, rough: .40, normal: 'cast_n', nScale: .22, nTile: 16, kind: 'metal', code: METAL(.1, .3) },
  lead: { color: [.23, .235, .25], metal: 1, rough: .56, normal: 'cast_n', nScale: .3, nTile: 20, kind: 'metal' }, copperDark: { color: [.58, .34, .22], metal: 1, rough: .28, kind: 'metal' },
  bronze: { color: [.80, .47, .24], metal: 1, rough: .22, kind: 'metal' }, paper: { color: [.80, .74, .58], rough: .9 },
  armWhite: { color: [.80, .795, .78], rough: .22, ior: 1.5, code: /* glsl */`{ vec4 mc = texture2D(uMicro, uvm * 3.); r += mc.r * .08 + mc.g * .12; }` }, armDark: { color: [.012, .012, .013], rough: .38 }, armSteel: { color: [.66, .66, .67], metal: 1, rough: .19, kind: 'metal' },
  copper: { color: [.90, .47, .29], metal: 1, rough: .26, kind: 'metal' }, wire: { color: [.78, .775, .77], metal: 1, rough: .20, kind: 'metal' },
};
export const materialNames = Object.keys(SPECS);
export const UD = { uMicro: { value: null as THREE.Texture | null }, uStreak: { value: null as THREE.Texture | null }, uDust: { value: 1 }, uWal: { value: null as THREE.Texture | null }, uFin: { value: new THREE.Vector3(0, 0, 0) }, uFinP: { value: new THREE.Vector4(0, 1, 0, 10) } };

const HEAD = /* glsl */`
layout(location = 1) out highp vec4 gA; layout(location = 2) out highp vec4 gB;
varying vec3 vPiano; varying vec3 vOff; varying float vInst; varying vec3 vWN; varying vec3 vWP; varying vec2 vUvm;
uniform sampler2D uMicro, uStreak, uWal; uniform float uDust; uniform vec3 uFin; uniform vec4 uFinP; uniform samplerCube uEnvB;
${SCENE}
#ifdef TRACE_FLOOR
${FLOOR_PATTERN}
uniform vec3 uFloorAmb;
#endif
#ifdef LID_MIRROR
uniform sampler2D tLid; uniform mat4 uLidM; uniform vec4 uLidP;
#endif
float gLid = 0.;
float visN = 1.; vec4 occV = vec4(1., 0., 0., 0.); vec3 wPos; float gPorc = 0.; vec3 specEnv = vec3(0.);
`;
const ENVF = /* glsl */`
#ifdef USE_ENVMAP
vec3 envL(vec3 d, float lod){ return textureLod(envMap, d, lod).rgb * uEnvW.x + textureLod(uEnvB, d, lod).rgb * uEnvW.y; }
vec3 w2p(vec3 d){ return vec3(d.x, -d.z, d.y); }                       // world -> piano axes
vec3 getIBLIrradiance(const in vec3 normal){ vec3 n = transformNormalByInverseViewMatrix(normal, viewMatrix); return PI * envL(n, ENVMAP_MAX_LOD) * visN; }
#ifdef TRACE_FLOOR
/** the real floor, evaluated analytically where a reflected ray lands: inlay pattern, light pool and the instrument's own shadow */
vec3 floorRad(vec3 h, float fw){ vec2 p = vec2(h.x, -h.z); float kind, jd; vec2 id; pattern(p, kind, jd, id); vec3 a = kind < .5 ? vec3(.62) : kind < 1.5 ? vec3(.40) : kind < 2.5 ? vec3(.035) : vec3(.5, .36, .18); a = mix(a, vec3(.42), smoothstep(.05, .35, fw)); vec3 L, k = keyLight(h, L); float lk = lumi(k);
  if (lk > 1e-4 && uShadowOn > .5) { vec4 c = uKeyVP * vec4(h, 1.); vec3 s = c.xyz / c.w * .5 + .5; float o = 0.; for (int i = 0; i < 4; i++) o += step(c.w - .02, keyLin(textureLod(uShadow, s.xy + (vec2(i & 1, i >> 1) - .5) * .004, 0.).r)); k *= o * .25; } return a * (uFloorAmb + k * .3183); }
#endif
vec3 getIBLRadiance(const in vec3 viewDir, const in vec3 normal, const in float roughness){
  vec3 r = reflect(-viewDir, normal); r = normalize(mix(r, normal, pow4(roughness))); r = transformDirectionByInverseViewMatrix(r, viewMatrix); vec3 wn = normalize(vWN);
  #ifdef LID_MIRROR
  if (uLidP.w > -90. && roughness < .3 && uMirror < .5 && dot(wn, uLidP.xyz) > .9995 && abs(dot(wPos, uLidP.xyz) - uLidP.w) < .004) { vec4 c = uLidM * vec4(wPos, 1.); vec2 u = c.xy / c.w + (normal - normalize((viewMatrix * vec4(wn, 0.)).xyz)).xy * .35; vec4 m = textureLod(tLid, u, roughness * 9.); gLid = 1.; return mix(envL(parallax(wPos, r), roughnessToMip(roughness)) * uEnvW.z, m.rgb / max(m.a, .02), clamp(m.a, 0., 1.)); }
  #endif
  vec3 q = w2p(r); float v = clamp(occV.x + 3. * dot(occV.yzw, q), 0., 1.); v = mix(smoothstep(.10, .62, v), v, roughness); vec3 e = envL(parallax(wPos, r), roughnessToMip(roughness)) * uEnvW.z;
  #ifdef TRACE_FLOOR
  if (r.y < -.02 && roughness < .4) { float t = wPos.y / -r.y; vec3 h = wPos + r * t; float fw = t * (roughness * roughness * 1.6 + .0012 * length(vViewPosition)) / max(-r.y, .1); if (dot(h.xz, h.xz) < 110.) e = mix(floorRad(h, fw), e, smoothstep(.22, .4, roughness)); }
  #endif
  return e * v; }
#ifdef USE_ANISOTROPY
vec3 getIBLAnisotropyRadiance(const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy){ vec3 b = cross(bitangent, viewDir); b = normalize(cross(b, bitangent)); return getIBLRadiance(viewDir, normalize(mix(b, normal, pow2(pow2(1. - anisotropy * (1. - roughness))))), roughness); }
#endif
#endif
`;
const KEY = /* glsl */`
#include <lights_fragment_begin>
{ vec3 Lw, kc = keyLight(wPos, Lw); if (dot(kc, vec3(1.)) > 1e-4) { vec3 wn_ = normalize(vWN); float nl = dot(wn_, Lw); if (nl > -.05) { kc *= keyShadow(wPos, wn_, ign(gl_FragCoord.xy, uFrame) * 6.2831853, 14);
  IncidentLight kl; kl.direction = normalize((viewMatrix * vec4(Lw, 0.)).xyz); kl.color = kc; kl.visible = true; material.multiScatteringCompensation = vec3(1.); RE_Direct(kl, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); } } }
`;

export interface MatOpts { strings?: boolean; side?: THREE.Side }
export function patch(mat: THREE.MeshPhysicalMaterial, spec: Partial<Spec>, extra: { vertPars?: string; vertMain?: string; vertPost?: string; fragPars?: string; normalCode?: string; uniforms?: Record<string, THREE.IUniform>; key?: string } = {}) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, UD, extra.uniforms ?? {});
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vPiano; varying vec3 vOff; varying float vInst; varying vec3 vWN; varying vec3 vWP; varying vec2 vUvm; uniform mat4 uPianoInv;\n#ifdef USE_INSTANCING\nattribute vec3 iOff; attribute float iId;\n#endif\n${extra.vertPars ?? ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${extra.vertMain ?? ''}`)
      .replace('#include <project_vertex>', /* glsl */`#include <project_vertex>
        vec4 wp_ = vec4(transformed, 1.); vec3 on_ = objectNormal;
        #ifdef USE_INSTANCING
          wp_ = instanceMatrix * wp_; mat3 im_ = mat3(instanceMatrix); on_ /= vec3(dot(im_[0], im_[0]), dot(im_[1], im_[1]), dot(im_[2], im_[2])); on_ = im_ * on_; vOff = iOff; vInst = iId;
        #else
          vOff = vec3(0.); vInst = 0.;
        #endif
        wp_ = modelMatrix * wp_; vWP = wp_.xyz; vWN = mat3(modelMatrix) * on_; vPiano = (uPianoInv * wp_).xyz - vOff; vUvm = uv; ${extra.vertPost ?? ''}`);
    let f = s.fragmentShader;
    f = f.replace('#include <common>', `#include <common>\n${HEAD}\n${extra.fragPars ?? ''}`).replace('#include <envmap_physical_pars_fragment>', ENVF).replace('#include <lights_fragment_begin>', KEY);
    f = f.replace('#include <lights_pars_begin>', '#include <lights_pars_begin>\nvec3 rectVis(vec3 p){ vec3 d = normalize(p + vViewPosition); d = transformDirectionByInverseViewMatrix(d, viewMatrix); vec3 q = vec3(d.x, -d.z, d.y); float v = clamp(occV.x + 3. * dot(occV.yzw, q), 0., 1.); return vec3(smoothstep(.04, .6, v)) * (1. + 2.4 * smoothstep(.95, .45, occV.x)); }');
    // piano-space data + micro detail, inserted once albedo / roughness / metalness / normal exist
    f = f.replace('#include <normal_fragment_maps>', /* glsl */`#include <normal_fragment_maps>
      ${extra.normalCode ?? ''}
      { vec3 P = vPiano, wn = normalize(vWN); vec2 uvm = vUvm; wPos = vWP; float ex = max(smoothstep(.0, .30, length(vOff)), uGhost);
        vec3 pn = vec3(wn.x, -wn.z, wn.y); occV = mix(occAt(P + pn * .012), vec4(1., 0., 0., 0.), ex); visN = clamp(occV.x + 2. * dot(occV.yzw, pn), 0., 1.); visN = visN / (1. - .74 * (1. - visN)); // inter-reflection inside the case
        vec3 c = diffuseColor.rgb; float r = roughnessFactor, m = metalnessFactor; vec2 nAdd = vec2(0.);
        ${spec.code ?? ''}
        // porcelain "just printed" state, swept away by a travelling plane
        if (uPorcelain > 0.) { float d = dot(vPiano, uWipe.xyz) + uWipe.w + (vnoise(P * 26.) - .5) * .05; gPorc = uPorcelain * smoothstep(-.006, .006, d); float edge = exp(-abs(d) * 90.) * uPorcelain;
          c = mix(c, vec3(.80, .79, .775), gPorc); r = mix(r, .30, gPorc); m = mix(m, 0., gPorc); nAdd *= 1. - gPorc; totalEmissiveRadiance += edge * vec3(1.0, .96, .9) * .8; }
        diffuseColor.rgb = max(c, 0.); roughnessFactor = clamp(r, .045, 1.); metalnessFactor = m;
        if (dot(nAdd, nAdd) > 0.) { vec3 t = normalize(cross(normal, vec3(.31, .87, .38))), b = cross(normal, t); normal = normalize(normal + t * nAdd.x + b * nAdd.y); } }`);
    f = f.replace('#include <opaque_fragment>', /* glsl */`
      { vec3 Fd = material.specularColorBlended * material.dfg.x + material.specularF90 * material.dfg.y; float keep = (1. - smoothstep(.20, .30, material.roughness));
        vec3 ind = reflectedLight.indirectDiffuse + reflectedLight.indirectSpecular; if (uMirror > .5) outgoingLight *= 1.; 
        gA = vec4(octE(normal), material.roughness, lumi(Fd) * keep * (1. - .75 * metalnessFactor) * (1. - gLid)); gB = vec4(ind, lumi(reflectedLight.indirectSpecular)); }
      #include <opaque_fragment>
      if (uMirror > .5) gl_FragColor.a = uMirror > 1.5 ? 1. : max(wPos.y, 0.);`);
    s.fragmentShader = f;
    // three's area-light loop: apply directional visibility
  };
  mat.customProgramCacheKey = () => (spec.code ?? '') + (extra.key ?? '') + (extra.vertMain ?? '') + (extra.normalCode ?? '');
  return mat;
}

/** Patch the shared area-light chunk once so every material respects the occlusion volume. */
export function installChunks() {
  const c = THREE.ShaderChunk as unknown as Record<string, string>;
  if (!c.lights_fragment_begin.includes('OP56')) c.lights_fragment_begin = c.lights_fragment_begin.replace(/rectAreaLight = rectAreaLights\[ i \];/, 'rectAreaLight = rectAreaLights[ i ]; rectAreaLight.color *= rectVis(rectAreaLight.position); /* OP56 */');
}

export function makeMaterials(tex: Tex, env: THREE.Texture) {
  UD.uMicro.value = tex.micro; UD.uStreak.value = tex.streak; UD.uWal.value = tex.walnut; const lib = new Map<string, THREE.MeshPhysicalMaterial>();
  const tiled = (t: THREE.Texture, k: number) => { const c = t.clone(); c.repeat.set(k, k); c.needsUpdate = true; return c; };
  for (const [name, s] of Object.entries(SPECS)) {
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color().setRGB(...s.color), metalness: s.metal ?? 0, roughness: s.rough, ior: s.ior ?? 1.5, envMap: env });
    if (s.map) m.map = tiled(tex[s.map], s.scale ?? 1);
    if (s.normal) { m.normalMap = tiled(tex[s.normal], s.nTile ?? s.scale ?? 1); m.normalScale.set(s.nScale ?? 1, s.nScale ?? 1); }
    if (s.sheen) { m.sheen = 1; m.sheenColor.setRGB(...s.sheen); m.sheenRoughness = s.sheenRough ?? .5; }
    if (/^lacquer$|^brass$|^ivory$/.test(name)) m.defines = { ...m.defines, TRACE_FLOOR: 1 }; if (name === 'lacquer') m.defines = { ...m.defines, LID_MIRROR: 1 }; m.name = name; patch(m, s); lib.set(name, m);
  }
  return lib;
}
export { SPECS };
