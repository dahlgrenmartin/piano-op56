// 243 strings built as real wire: hitch loop, bridge crossing, speaking length, agraffe, and three close coils on the tuning pin.
// Bass strings carry a copper winding. Vibration is a modal sum evaluated in the vertex shader.
import * as THREE from 'three';
import type { Layout, StringInfo } from './Piano';
import { patch, SPECS } from '../core/materials';

const V = (a: number[]) => new THREE.Vector3(a[0], a[1], a[2]);
interface Node { p: THREE.Vector3; t: number }          // t: 0..1 on the speaking length, -1 elsewhere

function wirePath(s: StringInfo): Node[] {
  const out: Node[] = [], pin = V(s.pin), f = V(s.f), h = V(s.h), b1 = V(s.b1), b2 = V(s.b2), hi = V(s.hi), rp = 3.55 + s.rc; let d = f.clone().sub(pin); d.z = 0; d.normalize(); const px = new THREE.Vector3(d.y, -d.x, 0);        // px: right-hand side of the pin
  const turns = 3.15, pitch = s.rc * 2.06, z0 = pin.z + (f.z - pin.z) * .2, n = 58, a1 = Math.atan2(px.y, px.x);
  // tail of the wire pushed into the eye of the pin
  const top = z0 + turns * pitch; { const a = a1 - turns * Math.PI * 2; out.push({ p: new THREE.Vector3(pin.x + Math.cos(a) * rp * .1, pin.y + Math.sin(a) * rp * .1, top + 1.2), t: -1 }); out.push({ p: new THREE.Vector3(pin.x + Math.cos(a) * rp * .85, pin.y + Math.sin(a) * rp * .85, top + .5), t: -1 }); }
  for (let i = 0; i <= n; i++) { const u = i / n, a = a1 - (1 - u) * turns * Math.PI * 2; out.push({ p: new THREE.Vector3(pin.x + Math.cos(a) * rp, pin.y + Math.sin(a) * rp, z0 + (1 - u) * turns * pitch), t: -1 }); }
  out.push({ p: f.clone().addScaledVector(f.clone().sub(pin).normalize(), -5), t: -1 }); const N = Math.round(THREE.MathUtils.clamp(s.L / 26, 14, 60)); void h;
  for (let i = 0; i <= N; i++) { const t = i / N; out.push({ p: f.clone().lerp(b1, t), t }); } out.push({ p: b2.clone(), t: -2 });
  // eye loop round the hitch pin
  const rl = 2.5 + s.rc, e = hi.clone().sub(b2), len = Math.hypot(e.x, e.y), u = new THREE.Vector3(e.x / len, e.y / len, 0), w = new THREE.Vector3(-u.y, u.x, 0), tw = hi.clone().addScaledVector(u, -rl - 9); tw.z = hi.z; out.push({ p: tw.clone(), t: -2 });
  for (let i = 0; i <= 14; i++) { const a = -Math.PI * .72 + (i / 14) * Math.PI * 1.44; out.push({ p: hi.clone().addScaledVector(u, Math.cos(a) * rl).addScaledVector(w, Math.sin(a) * rl), t: -2 }); } out.push({ p: tw.clone().add(new THREE.Vector3(0, 0, s.rc * 1.9)), t: -2 });
  for (let i = 1; i <= 16; i++) { const a = i / 16 * Math.PI * 6; out.push({ p: tw.clone().addScaledVector(u, -i * s.rc * .42).addScaledVector(w, Math.sin(a) * s.rc * 1.95).add(new THREE.Vector3(0, 0, Math.cos(a) * s.rc * 1.95)), t: -2 }); }
  return out;
}
function tube(list: { path: Node[]; r: (i: number, s: number, L: number) => number; note: number; pitch: number; j: number }[], seg: number) {
  let nv = 0, ni = 0; for (const l of list) { nv += l.path.length * (seg + 1); ni += (l.path.length - 1) * seg * 6; }
  const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), A = new Float32Array(nv * 4), B = new Float32Array(nv * 3), I = new Uint32Array(ni); let v = 0, q = 0;
  for (const l of list) {
    const p = l.path, n = p.length, T: THREE.Vector3[] = []; for (let i = 0; i < n; i++) { const a = p[Math.max(0, i - 1)].p, b = p[Math.min(n - 1, i + 1)].p; T.push(b.clone().sub(a).normalize()); }
    let nr = new THREE.Vector3(0, 0, 1); nr.addScaledVector(T[0], -nr.dot(T[0])).normalize(); let S = 0, tot = 0; for (let i = 1; i < n; i++) tot += p[i].p.distanceTo(p[i - 1].p);
    for (let i = 0; i < n; i++) {
      if (i) S += p[i].p.distanceTo(p[i - 1].p); nr.addScaledVector(T[i], -nr.dot(T[i])).normalize(); const bi = T[i].clone().cross(nr), r = l.r(i, S, tot);
      for (let k = 0; k <= seg; k++) { const a = k / seg * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), nx = nr.x * c + bi.x * s, ny = nr.y * c + bi.y * s, nz = nr.z * c + bi.z * s, o = v * 3; P[o] = (p[i].p.x + nx * r) / 1000; P[o + 1] = (p[i].p.y + ny * r) / 1000; P[o + 2] = (p[i].p.z + nz * r) / 1000; N[o] = nx; N[o + 1] = ny; N[o + 2] = nz; A[v * 4] = p[i].t; A[v * 4 + 1] = l.note + l.j * .1; A[v * 4 + 2] = r / 1000; A[v * 4 + 3] = l.pitch > 0 ? S / l.pitch + k / seg : 0; B[o] = T[i].x; B[o + 1] = T[i].y; B[o + 2] = T[i].z; if (i < n - 1 && k < seg) { const a0 = v, b0 = v + seg + 1; I[q++] = a0; I[q++] = a0 + 1; I[q++] = b0; I[q++] = a0 + 1; I[q++] = b0 + 1; I[q++] = b0; } v++; }
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(nv * 2), 2)); g.setAttribute('aS', new THREE.BufferAttribute(A, 4)); g.setAttribute('aT', new THREE.BufferAttribute(B, 3)); g.setIndex(new THREE.BufferAttribute(I, 1)); return g;
}

const SU = { uVib: { value: null as THREE.Texture | null }, uSOff: { value: new THREE.Vector4() }, uIsoS: { value: new THREE.Vector2(0, 0) }, uClock: { value: 0 }, uDraw: { value: new THREE.Vector4(-1, 1, 0, 0) } };
/** gives steel and copper wire their vibration and their winding */
export function stringMaterials(mats: Map<string, THREE.MeshPhysicalMaterial>) {
  const vertPars = /* glsl */`attribute vec4 aS; attribute vec3 aT; uniform sampler2D uVib; uniform vec4 uSOff; uniform vec2 uIsoS; uniform float uClock; uniform vec4 uDraw; uniform vec2 uRes; varying vec4 vS; varying vec3 vT; varying float vCov;
    vec2 vib(float t, float note, float j){ vec4 d = texelFetch(uVib, ivec2(int(note), 0), 0); if (t <= 0. || d.x < 1e-6) return vec2(0.); float w = 0., tm = d.y * uClock; for (int m = 1; m <= 9; m++){ float f = float(m), a = sin(f * 3.14159265 * d.w) / f; w += a * sin(f * 3.14159265 * t) * sin(6.2831853 * d.z * f * sqrt(1. + .0004 * f * f) * tm + j * .35) * exp(-tm * (.35 + .10 * f * f)); } float pr = .55 * sin(tm * 1.7 + j * 2.); return w * d.x * vec2(sin(pr), cos(pr)); }`;
  const vertMain = /* glsl */`{ float nt = floor(aS.y + .001), j = fract(aS.y + .001) * 10.; vec3 c_ = position - normal * aS.z; vec2 vb = vib(aS.x, nt, j); c_.xz += vb; float r_ = aS.z; if (uIsoS.x > .5 && abs(nt - uIsoS.y) > .5) r_ = 0.; if (uDraw.x > 0.) { bool on = uDraw.z > .5 ? nt >= uDraw.x : abs(nt - uDraw.x) < .5; float dt_ = uDraw.y - (uDraw.z > .5 ? (nt - uDraw.x) * uDraw.w : 0.); if (on && (aS.x >= 0. ? aS.x > dt_ : aS.x < -1.5 && dt_ < 1.)) r_ = 0.; } vec4 mv_ = modelViewMatrix * vec4(c_, 1.); float mp = .62 * max(-mv_.z, .01) / (projectionMatrix[1][1] * uRes.y * .5); float re = max(r_, r_ > 0. ? mp : 0.); vCov = r_ > 0. ? pow(clamp(r_ / re, .0, 1.), .62) : 0.; transformed = c_ + normal * re; vS = aS; vT = normalize(normalMatrix * aT); }`;
  const vertPost = 'vOff = uSOff.xyz; vPiano -= uSOff.xyz; vInst = aS.y; vLoc = position; vLN = normal;';
  const mk = (name: string, code: string, normalCode: string) => { const m = mats.get(name)!; m.userData.single = true; patch(m, { ...SPECS[name], code }, { vertPars, vertMain, vertPost, fragPars: 'varying vec4 vS; varying vec3 vT; varying float vCov;', normalCode, uniforms: SU, key: 'str' + name }); };
  // steel: drawing lines along the wire, a breath of rust near the pins where hands have been. copper: every string has aged differently
  const fade = 'if (vCov < .999 && ign(gl_FragCoord.xy + floor(vS.y * 10.) * 3.1, uFrame) > vCov * 1.15) discard;';
  mk('wire', /* glsl */`{ float sn = floor(vS.y * 10. + .5), a = vnoise(vec3(P.xy * 38., sn)), b = vnoise(P * vec3(900., 160., 900.)), pinZ = smoothstep(.36, .22, P.y); float ru = smoothstep(.60, .92, a * .7 + b * .3) * (.22 + .55 * pinZ); c = mix(c, vec3(.36, .235, .15), ru * .6); m *= 1. - ru * .35; r += (b - .5) * .10 + ru * .28 + (h12(vec2(sn, 2.)) - .5) * .06; c *= .92 + .12 * h12(vec2(sn, 7.)); }`, fade);
  mk('copper', /* glsl */`{ float sn = floor(vS.y * 10. + .5), age = h12(vec2(sn, 4.1)), a = vnoise(vec3(P.xy * 7., sn)), b = vnoise(P * vec3(420., 70., 420.)), f = vnoise(vec3(P.xy * 46., sn + 3.)); float tn = clamp(smoothstep(.30, .85, a) * .55 + age * .45 + smoothstep(.75, .95, f) * .5, 0., 1.); c = mix(c, vec3(.40, .205, .125), tn * .72); c = mix(c, vec3(.10, .062, .042), smoothstep(.78, .98, f * .6 + b * .4) * .55); r += tn * .16 + (b - .5) * .10 + (1. - wFine) * .10; float gr_ = abs(fract(vS.w) * 2. - 1.); c *= mix(1., .38 + .62 * smoothstep(0., .55, 1. - gr_), wFine); }`, /* glsl */`${fade} float wW = fwidth(vS.w), wFine = 1. - smoothstep(.22, .62, wW); { float ph = fract(vS.w) * 2. - 1.; normal = normalize(normal * sqrt(max(1. - ph * ph * .86, .0)) + normalize(vT) * ph * .92 * wFine); }`);
}
export class Strings {
  meshes: THREE.Mesh[] = []; data = new Float32Array(89 * 4); tex: THREE.DataTexture; u = SU; clockRate = 1; any = false;
  constructor(L: Layout, mats: Map<string, THREE.MeshPhysicalMaterial>) {
    this.tex = new THREE.DataTexture(this.data, 89, 1, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true; this.u.uVib.value = this.tex; for (let n = 1; n <= 88; n++) { this.data[n * 4 + 1] = 99; this.data[n * 4 + 2] = 7.5 + n * .13; this.data[n * 4 + 3] = L.strings.find(s => s.n === n)!.k; }
    const core = tube(L.strings.map(s => ({ path: wirePath(s), r: () => s.rc, note: s.n, j: s.j, pitch: 0 })), 8), bass = L.strings.filter(s => s.w), wind = tube(bass.map(s => {
      const f = V(s.f), b = V(s.b1), d = b.clone().sub(f), len = d.length(), a0 = 24 / len, a1 = 1 - 20 / len, N = Math.round(s.L / 22), path: Node[] = []; for (let i = 0; i <= N; i++) { const e = i / N, t = a0 + (a1 - a0) * (e < .06 ? e * e / .06 * .5 + e * .5 : e > .94 ? 1 - ((1 - e) * (1 - e) / .06 * .5 + (1 - e) * .5) : e); path.push({ p: f.clone().addScaledVector(d, t), t }); }
      return { path, r: (_i: number, S: number, T: number) => { const e = Math.min(S, T - S); return s.rc + (s.r - s.rc) * (.55 * Math.min(1, e / 1.2) + .45 * THREE.MathUtils.smoothstep(e, 1, 16)) + .02; }, note: s.n, j: s.j, pitch: Math.max(.42, (s.r - s.rc) * .92) };
    }), 12);
    this.meshes = [new THREE.Mesh(core, mats.get('wire')!), new THREE.Mesh(wind, mats.get('copper')!)]; this.meshes[0].name = 'wire'; this.meshes[1].name = 'winding'; this.meshes.forEach(m => (m.frustumCulled = false));
  }
  strike(n: number, vel: number) { const o = n * 4, bass = 1 - (n - 1) / 87; this.data[o] = (.00035 + .0046 * bass * bass) * (.35 + vel); this.data[o + 1] = 0; this.any = true; }
  damp(n: number, dt: number) { const o = n * 4; if (this.data[o] > 0) { this.data[o] *= Math.exp(-dt * 13); if (this.data[o] < 4e-6) this.data[o] = 0; } }
  tick(dt: number) { let any = false; for (let n = 1; n <= 88; n++) { const o = n * 4; if (this.data[o] > 0) { this.data[o + 1] += dt; if (this.data[o + 1] > 14) this.data[o] = 0; any = true; } } if (any || this.any) this.tex.needsUpdate = true; this.any = any; this.u.uClock.value = this.clockRate; }
  setOffset(x: number, y: number, z: number, iso: number, note: number) { this.u.uSOff.value.set(x, y, z, 0); for (const m of this.meshes) { m.position.set(x, y, z); m.updateMatrixWorld(true); } this.u.uIsoS.value.set(iso, note); }
}
