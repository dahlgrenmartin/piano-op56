// The instrument: every part of the library instanced, posed by one kinematic model (keys -> wippens -> hammers -> dampers) and one choreography (explode / isolate).
import * as THREE from 'three';
import type { Pack } from '../core/pack';
import { LAYER } from '../core/pipeline';
import { U } from '../core/glsl';
import { UD } from '../core/materials';
import { Strings } from './Strings';

type V3 = [number, number, number];
export interface PartInfo { mat: string; group: string; label: string; headFaces: number; headTris: number; tris: number; n?: number }
interface Inst { p: V3; q?: [number, number, number, number]; s?: V3; n?: number; l?: V3; ls?: V3; k?: number; j?: number }
export interface StringInfo { n: number; j: number; w: number; r: number; rc: number; L: number; k: number; pin: V3; f: V3; h: V3; b1: V3; b2: V3; hi: V3 }
export interface Layout { KB: number; ax: number[]; wx: number[]; black: boolean[]; names: string[]; angle: number[]; sections: [number, number][]; lastDamper: number; strings: StringInfo[]; occ: { n: V3; lo: V3; hi: V3 } }
/** the lid and what moves with it, in millimetres and degrees, as piano.py modelled it: hinge pin, pivot of the prop with its raised and folded directions, fold of the front lid, music desk */
export interface LidRig { hinge: [number, number]; open: number; under: number; foot: V3; up: V3; stow: V3; arm: number; tip: number; flap: [number, number]; desk: { pin: [number, number]; leg: [number, number]; fold: number } }
export interface PianoHead { parts: Record<string, PartInfo>; inst: Record<string, Inst[]>; layout: Layout; rig: LidRig }

const KB = .671, PK: [number, number] = [.28, KB + .042], PW: [number, number] = [.472, KB + .098], PJ: [number, number] = [.388, KB + .096], PR: [number, number] = [.43, KB + .1155], PH: [number, number] = [.38, KB + .147], PD: [number, number] = [.66, KB + .057];
const ease = (t: number) => t <= 0 ? 0 : t >= 1 ? 1 : t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, sat = (x: number) => Math.min(1, Math.max(0, x)), ss = (a: number, b: number, x: number) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }, rad = THREE.MathUtils.degToRad;

// group -> explode vector (m, piano space), start, end of its window on the 0..1 master timeline
const R = .62;
const EX: Record<string, [V3, number, number]> = {
  lid: [[-.12, 0, 3.05], .02, .52], lidFlap: [[-.12, -.42, 3.30], .0, .50], hinge: [[-.42, 0, 1.95], .05, .52], prop: [[.55, 0, 2.05], .0, .42], propFoot: [[.42, 0, 1.25], .04, .46], desk: [[0, -.42, 2.55], .0, .46],
  damper: [[0, 0, 2.18], .16, .60], strings: [[0, 0, 1.84], .22, .68], tuningPin: [[0, 0, 1.56], .24, .70], agraffe: [[0, 0, 1.47], .26, .72], plateBolt: [[0, 0, 1.66], .20, .66], hitchPin: [[0, 0, 1.44], .26, .72], felt: [[0, 0, 1.36], .27, .73], plate: [[0, 0, 1.24], .28, .76],
  pinblock: [[0, 0, .92], .32, .80], bridgePin: [[0, 0, .86], .33, .81], bridge: [[0, 0, .74], .34, .82], soundboard: [[0, 0, .52], .36, .85], ribs: [[0, 0, .30], .38, .87], rim: [[0, 0, 0], .30, .9], innerRim: [[0, 0, .13], .40, .9], beams: [[0, 0, -.16], .36, .86],
  keybed: [[0, -.42, -.10], .36, .9], leg: [[0, 0, -.36], .34, .84], caster: [[0, 0, -.50], .38, .9], lyre: [[0, -.62, -.34], .30, .82], pedal: [[0, -.86, -.34], .34, .88],
  keyslip: [[0, -1.42, -.02], .06, .50], keyblock: [[0, -1.18, .04], .08, .54], fallboard: [[0, -.62, 1.06], .06, .54], keyframe: [[0, -1.12, -.12], .18, .72], keyPins: [[0, -1.12, -.02], .20, .74], keys: [[0, -1.20, .14], .16, .70], capstan: [[0, -1.20, .24], .20, .74], backcheck: [[0, -1.20, .30], .22, .76],
  wippen: [[0, -1.08, .46], .18, .74], jack: [[0, -1.12, .60], .20, .78], repLever: [[0, -1.08, .72], .21, .80], rails: [[0, -1.0, .88], .22, .82], screws: [[0, -1.04, 1.04], .22, .84], hammer: [[0, -1.02, 1.10], .16, .72], damperAction: [[0, -.10, .22], .30, .86], caseScrew: [[0, 0, 0], .0, .40], bench: [[0, -.42, .16], .10, .66],
};
/** the bench comes apart along with the piano, a little way off: what sits on top rises, legs and shoes stay near the floor */
const BENCH: Record<string, V3> = { benchSeat: [0, 0, .40], benchButton: [0, 0, .54], benchPiping: [0, 0, .33], benchBoard: [0, 0, .25], benchBracket: [0, 0, .19], benchSkirt: [0, 0, .14], benchRing: [0, 0, .07], benchArm: [0, 0, .04], benchRail: [0, 0, 0], benchLeg: [0, 0, -.06], benchShoe: [0, 0, -.13], benchGlide: [0, 0, -.16], benchBlock: [0, 0, -.05], benchKnob: [.17, 0, 0], benchKnobCap: [.25, 0, 0], benchPlate: [.08, 0, 0] };
const FAN = new Set(['keys', 'capstan', 'backcheck', 'keyPins', 'wippen', 'jack', 'repLever', 'hammer', 'rails', 'screws', 'damper']);
const MECH = new Set(['keys', 'capstan', 'backcheck', 'keyPins', 'wippen', 'jack', 'repLever', 'hammer', 'rails', 'screws', 'damper', 'damperAction', 'agraffe', 'tuningPin']);
const HIDDEN_FROM_SHADOW = new Set(['keyPins', 'screws', 'jack', 'repLever', 'wippen', 'rails', 'keyframe', 'ribs', 'capstan', 'backcheck', 'innerRim', 'beams', 'bridgePin']);
const IN_MIRROR = new Set(['rim', 'keybed', 'keyslip', 'keyblock', 'fallboard', 'desk', 'lid', 'lidFlap', 'prop', 'leg', 'caster', 'lyre', 'pedal', 'soundboard', 'ribs', 'innerRim', 'beams', 'keys', 'hinge', 'caseScrew', 'bench']);

/** what the probe above the strings photographs */
const IN_CASE = new Set(['rim', 'innerRim', 'plate', 'plateBolt', 'felt', 'bridge', 'soundboard', 'damper', 'desk', 'prop', 'pinblock', 'tuningPin', 'hammer', 'fallboard']);
const IN_LID = new Set(['rim', 'innerRim', 'strings', 'tuningPin', 'agraffe', 'plate', 'plateBolt', 'hitchPin', 'felt', 'bridge', 'bridgePin', 'soundboard', 'damper', 'desk', 'prop', 'propFoot', 'fallboard', 'keys', 'hammer', 'keyslip', 'keyblock']);

/** where the factory stamps the key number: a patch of uv1 on top of the stick, just in front of the balance pin */
function stamp(g: THREE.BufferGeometry) { const p = g.attributes.position, uv = new Float32Array(p.count * 2); let lo = 1e9, hi = -1e9; for (let i = 0; i < p.count; i++) if (p.getY(i) < .06 && p.getY(i) > -.12) { lo = Math.min(lo, p.getX(i)); hi = Math.max(hi, p.getX(i)); } if (hi < lo) { g.computeBoundingBox(); lo = g.boundingBox!.min.x; hi = g.boundingBox!.max.x; } const c = (lo + hi) / 2, w = .0125; for (let i = 0; i < p.count; i++) { uv[i * 2] = (p.getX(i) - c) / w + .5; uv[i * 2 + 1] = (p.getY(i) + .062) / w + .5; } g.setAttribute('uv1', new THREE.BufferAttribute(uv, 2)); }

export class Part {
  mesh: THREE.InstancedMesh; off: THREE.InstancedBufferAttribute; screw: boolean; group: string; ex: V3[] = []; w: Float32Array; dirty = true; hide = false; byNote = new Map<number, number[]>();
  constructor(public name: string, public info: PartInfo, public inst: Inst[], geo: THREE.BufferGeometry, mat: THREE.Material, seed: number) {
    const n = inst.length; this.group = info.group; this.mesh = new THREE.InstancedMesh(geo, mat, n); this.mesh.name = name; this.mesh.frustumCulled = false; this.mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 100); this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.off = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); this.off.setUsage(THREE.DynamicDrawUsage); geo.setAttribute('iOff', this.off);
    const id = new Float32Array(n); inst.forEach((i, k) => { const base = (i.n ?? 0) * 3.17; id[k] = i.n ? base : seed * .731 + k * 1.37; if (i.n) { const l = this.byNote.get(i.n); if (l) l.push(k); else this.byNote.set(i.n, [k]); } }); geo.setAttribute('iId', new THREE.InstancedBufferAttribute(id, 1)); this.w = new Float32Array(n * 2); this.screw = info.headFaces > 0;
  }
}

export class NoteState { target = 0; key = 0; hv = 0; ham = 0; hvel = 0; damp = 0; tEsc = false; struck = 0; vel = 0; amp = 0; active = true }

export class Piano {
  root = new THREE.Group(); parts: Part[] = []; byName = new Map<string, Part>(); notes = Array.from({ length: 89 }, () => new NoteState()); strings: Strings; layout: Layout;
  explode = 0; over: Record<string, number> = {}; raise = 1; only: Set<string> | null = null; private overKey = ''; iso = 0; isoNote = 40; lid = 1; pedal = [0, 0, 0]; pedalT = [0, 0, 0]; slow = 1; moving = true; onStrike?: (n: number, v: number) => void; private last = { e: -1, iso: -1, lid: -1, ped: -1, n: -1 }; fall = 0; assembled = true;
  constructor(pack: Pack<PianoHead>, mats: Map<string, THREE.MeshPhysicalMaterial>, tick?: () => void) {
    const H = pack.head; this.layout = H.layout; this.g = this.lidRig(H.rig); this.root.rotation.x = -Math.PI / 2; this.root.position.set(0, 0, 1.25); this.root.updateMatrixWorld(true); U.uPianoInv.value.copy(this.root.matrixWorld).invert(); let k = 0;
    for (const [n, info] of Object.entries(H.parts)) {
      const mn = n === 'damperFelt' ? 'feltPale' : /^fallInlay/.test(n) ? 'inlay' : info.mat, mat = mats.get(mn); if (!mat) throw new Error(`no material ${mn}`); const geo = pack.geometry(n); if (/^keyStick/.test(n)) stamp(geo); const p = new Part(n, info, H.inst[n], geo, mat, k++); this.parts.push(p); this.byName.set(n, p); this.root.add(p.mesh); this.prepare(p); this.layers(p, true); tick?.();
    }
    this.pinField(); this.strings = new Strings(H.layout, mats); this.strings.meshes.forEach(m => { this.root.add(m); m.layers.enable(LAYER.SHADOW); m.layers.enable(LAYER.LID); m.layers.enable(LAYER.CASE); }); this.update(0, true);
  }
  /** every tuning pin's own axis and those of its sixteen nearest neighbours: what its polished faces mirror */
  private pinField() {
    const P = this.byName.get('tuningPin')!.inst, K = 17, d = new Float32Array(P.length * K * 4); P.forEach((a, i) => P.map(b => [b.p[0], b.p[1], Math.hypot(b.p[0] - a.p[0], b.p[1] - a.p[1])]).sort((x, y) => x[2] - y[2]).slice(0, K).forEach((b, k) => d.set(b, (i * K + k) * 4)));
    const t = new THREE.DataTexture(d, K, P.length, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; UD.uPins.value = t;
  }
  private layers(p: Part, asm: boolean) { const l = p.mesh.layers; if (asm && HIDDEN_FROM_SHADOW.has(p.group)) l.disable(LAYER.SHADOW); else l.enable(LAYER.SHADOW); if (!asm || IN_MIRROR.has(p.group)) l.enable(LAYER.MIRROR); else l.disable(LAYER.MIRROR); if ((asm ? IN_LID.has(p.group) : p.group !== 'lid') && !/^keyStick|^keyLead|^keyButton|Bushing/.test(p.name)) l.enable(LAYER.LID); else l.disable(LAYER.LID); if (IN_CASE.has(p.group) || p.name === 'lidMain') l.enable(LAYER.CASE); if (p.name === 'plateLetters') l.disable(LAYER.SHADOW); }

  private prepare(p: Part) {
    const g = EX[p.group] ?? [[0, 0, 0] as V3, .3, .8], ax = this.layout.ax, v = new THREE.Vector3(), q = new THREE.Quaternion();
    p.inst.forEach((i, k) => {
      let [x, y, z] = g[0], a = g[1], b = g[2]; const n = i.n ?? 0;
      if (n && FAN.has(p.group)) { const u = (n - 44.5) / 43.5; x += u * .20; a += .06 * Math.abs(u); b = Math.min(1, b + .06 * Math.abs(u)); y -= p.group === 'damper' ? 0 : .10 * (1 - u * u); }
      if (p.group === 'tuningPin' && n) { z += .05 * ((i.j ?? 0)); }
      if (p.group === 'keyblock') x += Math.sign(i.p[0]) * .34; if (p.group === 'leg' || p.group === 'caster') { x += Math.sign(i.p[0]) * (Math.abs(i.p[0]) > .3 ? .12 : 0); }
      if (/^black/.test(p.name)) z += .10; if (/^white/.test(p.name)) z += .06; if (p.name === 'keyLead') z -= .09; if (p.name === 'keyEndFelt') z -= .05; if (p.name === 'keyButton') z += .035;
      if (p.name === 'hammerFelt') z += .20; if (p.name === 'hammerUnderfelt') z += .115; if (p.name === 'hammerStaple') z += .06; if (p.name === 'knuckle') z -= .05; if (/^hammerFlange/.test(p.name)) { z -= .13; } if (p.name === 'repLeather') z += .04; if (p.name === 'repButton') z += .08; if (p.name === 'repSpring') z += .07; if (p.name === 'jackButton') z += .045; if (p.name === 'wippenHeel') z -= .06; if (p.name === 'wippenCushion') z += .04;
      if (p.name === 'damperFelt') z -= .07; if (p.name === 'damperBacking') z -= .035; if (p.name === 'damperWire') z -= .16; if (p.name === 'boltWasher') z -= .13; if (p.name === 'plateLetters') z += .05; if (/Cap$/.test(p.name)) z += .06; if (p.name === 'backcheckLeather') y -= .03; if (p.name === 'punchingFront') z += .05; if (p.name === 'punchingPaper') z += .08; if (p.name === 'punchingBalance') z += .06; if (p.name === 'hitchFelt') z -= .035; if (p.name === 'pinBushing') z -= .20;
      if (p.name === 'fallInlay' || p.name === 'fallInlay2') y -= .10; if (p.name === 'fallKnob') y -= .16; if (p.name === 'nameboardFelt') z -= .10; if (p.name === 'stretcher') { y += .16; z += .10; } if (p.name === 'deskTray') z -= .34; if (p.name === 'deskRail') z -= .46; if (p.name === 'deskRack') z -= .25; if (p.name === 'deskHinge') z -= .20; if (p.name === 'deskHingeLeaf') z -= .10; if (p.name === 'deskLip') { y -= .10; z -= .05; } if (p.name === 'deskProp') { y += .14; }
      if (p.name === 'legPlate') z += .14; if (p.name === 'casterWheel') z -= .055; if (p.name === 'lyreArms') z -= .05; if (p.name === 'lyreBox') z -= .10; if (p.name === 'lyreBrace') { y += .20; } if (p.name === 'braceSocket') { y += .20; z += .10; } if (p.name === 'pedalRod') { y -= .16; } if (p.name === 'pedalCollar') { y -= .16; z += .08; } if (p.name === 'lidPropCup') z -= .16; if (p.name === 'lidPropTip') { x -= .06; y += .09; } if (p.name === 'lidHingeLeaf') x -= .12; if (p.name === 'lidPianoHinge') { y -= .13; z += .08; } if (p.name === 'lidFlapHinge') { y += .13; z -= .08; } if (p.name === 'lidBumper') z += .55; if (p.name === 'damperGuide') z += .22; if (p.name === 'damperLever' || p.name === 'damperFlange' || p.name === 'damperRail') { y += .02; }
      if (p.group === 'bench') { const o = BENCH[p.name] ?? [0, 0, 0]; x += o[0] * Math.sign(i.p[0]); y += o[1]; z += o[2]; if (/^benchRo/.test(p.name)) { v.set(0, 0, .09).applyQuaternion(q.set(...i.q!)); x += v.x; y += v.y; } }
      if (p.screw && i.q) { v.set(0, 0, 1).applyQuaternion(q.set(...i.q)); const s = p.group === 'caseScrew' ? .42 : p.group === 'screws' ? .16 : .06; x += v.x * s; y += v.y * s; z += v.z * s; if (p.group === 'screws' && i.p[1] > .44) z -= .30; }
      if (n && p.group === 'screws' && !p.screw) { z += i.p[2] > .81 ? -.02 : -.36; }
      p.ex.push([x, y, z]); p.w[k * 2] = a; p.w[k * 2 + 1] = b; void ax;
    });
  }

  press(n: number, vel: number) { const s = this.notes[n]; if (!s) return; s.target = 1; s.vel = vel; s.active = true; if (s.key > .6) { this.fire(n); } }
  release(n: number) { const s = this.notes[n]; if (s) { s.target = 0; s.active = true; } }
  releaseAll() { for (let n = 1; n <= 88; n++) this.release(n); }
  private fire(n: number) { const s = this.notes[n]; s.struck = 1; s.hvel = 1; s.ham = 1; s.tEsc = true; this.strings.strike(n, s.vel); this.onStrike?.(n, s.vel); }

  /** advance the mechanism. dt in seconds of mechanism time */
  step(dt: number) {
    for (let i = 0; i < 3; i++) this.pedal[i] += (this.pedalT[i] - this.pedal[i]) * Math.min(1, dt * 16);
    for (let n = 1; n <= 88; n++) {
      const s = this.notes[n]; if (!s.active) continue; const k0 = s.key, sp = s.target ? 9 + 26 * s.vel : 11;
      s.key += Math.sign(s.target - s.key) * Math.min(Math.abs(s.target - s.key), dt * sp);
      if (s.target && k0 < .88 && s.key >= .88) this.fire(n);
      // hammer: follows the key to let-off, flies, rebounds into the backcheck, returns when the key rises
      const follow = s.key / .88 * .90, chk = .62; if (s.struck > 0) { s.struck -= dt * 7; const t = 1 - s.struck; s.ham = s.struck > 0 ? 1 - (1 - chk) * ss(.0, .55, t) : chk; if (s.key < .55) s.struck = 0; } else if (s.tEsc && s.key > .55) s.ham = chk; else { s.tEsc = false; const tgt = Math.min(follow, .9); s.ham += (tgt - s.ham) * Math.min(1, dt * (s.target ? 60 : 22)); }
      s.damp = Math.max(ss(.3, .8, s.key), this.pedal[2]); if (s.damp < .1) this.strings.damp(n, dt); if (!s.target && s.key < 1e-4 && s.ham < 1e-3 && Math.abs(this.pedal[2] - this.pedalT[2]) < 1e-3) { s.ham = 0; s.key = 0; s.damp = this.pedal[2]; s.active = false; }
    }
  }

  private pp = new THREE.Vector3(); private qq = new THREE.Quaternion(); private qx = new THREE.Quaternion(); private sc = new THREE.Vector3(); private m = new THREE.Matrix4(); private lv = new THREE.Vector3(); private vx = new THREE.Vector3(1, 0, 0); private vz = new THREE.Vector3(0, 0, 1); private vy = new THREE.Vector3(0, 1, 0);
  private place(p: Part, k: number) {
    const i = p.inst[k], n = i.n ?? 0, g = p.group, s = n ? this.notes[n] : null, { pp, qq, qx, sc, lv } = this; let ang = 0, py = 0, pz = 0, ang2 = 0, qy = 0, qz = 0, dz = 0;
    if (s) switch (g) {
      case 'keys': case 'capstan': case 'backcheck': ang = Math.asin(.010 * s.key / .275); [py, pz] = PK; break;
      case 'wippen': case 'repLever': case 'jack': { ang = -Math.asin(.0048 * s.key / .060); [py, pz] = PW; if (g === 'jack') { ang2 = .16 * ss(.84, 1, s.key); [qy, qz] = PJ; } else if (g === 'repLever') { ang2 = .035 * ss(.86, 1, s.key); [qy, qz] = PR; } break; }
      case 'hammer': ang = THREE.MathUtils.degToRad(-19.3 * (1 - s.ham)); [py, pz] = PH; break;
      case 'damper': dz = .0072 * s.damp; break;
      case 'damperAction': if (p.name === 'damperLever') { ang = -Math.asin(.0072 * s.damp / .070); [py, pz] = PD; } break;
      case 'screws': if (!p.screw && (Math.abs(i.p[1] - PJ[0]) < .004 || Math.abs(i.p[1] - PR[0]) < .004)) { ang = -Math.asin(.0048 * s.key / .060); [py, pz] = PW; } break;
    }
    if (g === 'pedal') { ang = .075 * this.pedal[i.k ?? 0]; py = .232 + .12; pz = .075; }
    pp.set(...i.p); if (i.q) qq.set(...i.q); else qq.identity(); if (i.l) pp.add(lv.set(...i.l).applyQuaternion(qq));
    if (ang2) { qx.setFromAxisAngle(this.vx, ang2); pp.set(pp.x, pp.y - qy, pp.z - qz).applyQuaternion(qx); pp.y += qy; pp.z += qz; qq.premultiply(qx); }
    if (ang) { qx.setFromAxisAngle(this.vx, ang); pp.set(pp.x, pp.y - py, pp.z - pz).applyQuaternion(qx); pp.y += py; pp.z += pz; qq.premultiply(qx); }
    pp.z += dz; sc.set(1, 1, 1); if (i.s) sc.set(...i.s); if (i.ls) sc.multiply(lv.set(...i.ls));
    // lid family
    const e = this.over[g] ?? this.explode, tw = sat((e - p.w[k * 2]) / (p.w[k * 2 + 1] - p.w[k * 2])), t = ease(tw);
    if (g === 'lid' || g === 'lidFlap') this.lidPose(pp, qq, g === 'lidFlap', 1 - ss(.02, .8, tw)); else if (g === 'prop') this.propPose(pp, qq, this.lidAngle * (1 - ss(.0, .6, tw))); else if (g === 'desk') this.deskPose(pp, qq, p.name, 1 - ss(.0, .6, tw));
    let ox = 0, oy = 0, oz = 0; if (e > 0) { const x = p.ex[k]; ox = x[0] * t; oy = x[1] * t; oz = x[2] * t + (g === 'bench' ? 0 : this.raise * R * ss(0, .55, e)); if (g === 'tuningPin') { qx.setFromAxisAngle(this.vz, -tw * 60); qq.multiply(qx); } if (p.screw) { const spin = -ss(0, .5, tw) * 26; qx.setFromAxisAngle(this.vz, spin); qq.multiply(qx); } }
    if (this.iso > 0) { const u = this.iso; let keep = false; if (n && MECH.has(g)) { const d = n - this.isoNote; keep = d === 0; if (!keep) { const w = ss(0, .75, u - Math.min(.25, Math.abs(d) * .012)); ox += Math.sign(d) * (.25 + 1.6 * w) * w + d * .05 * w; sc.multiplyScalar(1 - ss(.75, 1, u) * .9999); } } if (!keep && !(n && MECH.has(g))) { const w = u * u, up = i.p[2] > .82 || g === 'lid' || g === 'lidFlap' || g === 'desk' || g === 'plate' || g === 'prop'; oz += (up ? 2.6 : -1.5) * w; oy += (g === 'rim' ? .8 : 0) * w; sc.multiplyScalar(1 - ss(.55, .95, u) * .9999); } }
    pp.x += ox; pp.y += oy; pp.z += oz; this.m.compose(pp, qq, sc); p.mesh.setMatrixAt(k, this.m); p.off.setXYZ(k, ox, oy, oz);
  }
  private g: ReturnType<Piano['lidRig']>;
  private lidRig(r: LidRig) {
    const m = (v: number[]) => new THREE.Vector3(...v as V3).multiplyScalar(.001), up = new THREE.Vector3(...r.up), stow = new THREE.Vector3(...r.stow), pin = new THREE.Vector3().crossVectors(up, stow).normalize(), foot = m(r.foot);
    return { hx: r.hinge[0] / 1000, hz: r.hinge[1] / 1000, open: rad(r.open), under: r.under / 1000, foot, up, pin, side: new THREE.Vector3().crossVectors(pin, up), swing: Math.acos(up.dot(stow)), arm: r.arm / 1000, tip: r.tip / 1000, fy: r.flap[0] / 1000, fz: r.flap[1] / 1000, dy: r.desk.pin[0] / 1000, dz: r.desk.pin[1] / 1000, ly: r.desk.leg[0] / 1000, lz: r.desk.leg[1] / 1000, fold: rad(r.desk.fold) };
  }
  /** opening angle now. The front lid folds back first, then the whole lid rises. Just short of the top it lifts a touch past its resting angle, so that the prop can enter or leave its cup, and then settles on it */
  private get lidAngle() { const l = this.lid, t = sat((l - .16) / .74); return this.g.open * t * t * t * (t * (t * 6 - 15) + 10) + rad(.65) * (ss(.60, .87, l) - ss(.91, 1, l)); }
  private lidPose(p: THREE.Vector3, q: THREE.Quaternion, flap: boolean, keep: number) {
    const g = this.g; if (flap) { const u = sat(this.lid / .36), qx = this.qx.setFromAxisAngle(this.vx, -Math.PI * keep * u * u * u * (u * (u * 6 - 15) + 10));      /* up and over, never through the case */ p.set(p.x, p.y - g.fy, p.z - g.fz).applyQuaternion(qx); p.y += g.fy; p.z += g.fz; q.premultiply(qx); }
    const qy = this.qx.setFromAxisAngle(this.vy, -this.lidAngle * keep); p.x -= g.hx; p.z -= g.hz; p.applyQuaternion(qy); p.x += g.hx; p.z += g.hz; q.premultiply(qy);
  }
  /** the music desk folds flat on its tray as the lid comes down, just ahead of it; first its two legs swing into the grooves in its back */
  private deskPose(p: THREE.Vector3, q: THREE.Quaternion, name: string, keep: number) {
    const g = this.g, f = (1 - Math.pow(sat(this.lidAngle / g.open), 1.15)) * keep; if (f < 1e-4 || !/^musicDesk|^deskLip|^deskProp|Leaf$/.test(name)) return;
    const turn = (y: number, z: number, a: number) => { const qx = this.qx.setFromAxisAngle(this.vx, a); p.set(p.x, p.y - y, p.z - z).applyQuaternion(qx); p.y += y; p.z += z; q.premultiply(qx); };
    if (name === 'deskProp') turn(g.ly, g.lz, -g.fold * ss(0, .10, f)); turn(g.dy, g.dz, -rad(66) * f);
  }
  private bas = new THREE.Matrix4(); private dir = new THREE.Vector3(); private vb = new THREE.Vector3();
  /** the prop turns on one tilted pin inside the rim. Raised, it stands square to the lid with its nose in the cup. As the lid (at angle a) sinks, the nose slides along the underside until the prop lies level */
  private propPose(p: THREE.Vector3, q: THREE.Quaternion, a: number) {
    const g = this.g, s = Math.sin(a), c = Math.cos(a), on = (v: THREE.Vector3) => v.z * c - v.x * s, A = on(g.up), B = on(g.side), C = (g.under + (g.foot.x - g.hx) * s - (g.foot.z - g.hz) * c - g.tip - .0003) / g.arm;
    let t = C >= A && a > g.open * .9 ? 0 : Math.atan2(B, A) + Math.acos(THREE.MathUtils.clamp(C / Math.hypot(A, B), -1, 1)); t = Math.hypot(t, rad(9) * ss(.90, .77, this.lid) * ss(.50, .77, this.lid)); t += (g.swing - t) * ss(rad(3), 0, a);
    this.dir.copy(g.up).multiplyScalar(Math.cos(t)).addScaledVector(g.side, Math.sin(t)); const qp = this.qx.setFromRotationMatrix(this.bas.makeBasis(this.vb.crossVectors(g.pin, this.dir), g.pin, this.dir)); p.applyQuaternion(qp).add(g.foot); q.premultiply(qp);
  }

  update(dt: number, force = false) {
    if (dt > 0) this.step(dt); const ok = JSON.stringify(this.over) + this.raise, L = this.last, all = force || ok !== this.overKey || L.e !== this.explode || L.iso !== this.iso || (this.iso > 0 && L.n !== this.isoNote), lidC = L.lid !== this.lid, ped = Math.abs(L.ped - (this.pedal[0] * 7 + this.pedal[1] * 3 + this.pedal[2])) > 1e-5; const act: number[] = []; for (let n = 1; n <= 88; n++) if (this.notes[n].active || ped) act.push(n); this.moving = all || lidC || ped || act.length > 0;
    this.overKey = ok; const asm = this.explode <= 0 && this.iso <= 0 && Object.values(this.over).every(v => v <= 0);
    if (asm !== this.assembled || force) { this.assembled = asm; for (const p of this.parts) { this.layers(p, asm); if (p.screw) p.mesh.geometry.setDrawRange(0, asm ? p.info.headTris * 3 : Infinity); } }
    for (const p of this.parts) {
      let ch = false; if (all || (lidC && (p.group === 'lid' || p.group === 'lidFlap' || p.group === 'prop' || p.group === 'desk')) || (ped && p.group === 'pedal')) { for (let k = 0; k < p.inst.length; k++) this.place(p, k); ch = true; }
      else if (act.length && p.byNote.size && p.group !== 'rails' && p.group !== 'keyPins' && p.group !== 'agraffe' && p.group !== 'tuningPin' && p.group !== 'hitchPin' && p.group !== 'bridgePin') for (const n of act) { const l = p.byNote.get(n); if (l) { for (const k of l) this.place(p, k); ch = true; } }
      if (ch) { p.mesh.instanceMatrix.needsUpdate = true; p.off.needsUpdate = true; } p.mesh.visible = !p.hide && !(this.iso >= .999 && !MECH.has(p.group)) && (!this.only || this.only.has(p.group));
    }
    const se = EX.strings, eS = this.over.strings ?? this.explode, tw = sat((eS - se[1]) / (se[2] - se[1])); this.strings.setOffset(0, 0, se[0][2] * ease(tw) + (eS > 0 ? this.raise * R * ss(0, .55, eS) : 0), this.iso, this.isoNote); for (const m of this.strings.meshes) m.visible = !this.only || this.only.has('strings');
    this.track(); Object.assign(L, { e: this.explode, iso: this.iso, lid: this.lid, ped: this.pedal[0] * 7 + this.pedal[1] * 3 + this.pedal[2], n: this.isoNote });
  }
  /** what turns as one piece when the lid opens: front lid, main lid, prop. A box in its own space and its pose in the world, for the temporal resolve to follow */
  readonly movers = ([['lidFlap', [.01, .012, .006]], ['lidMain', [.01, .012, .014]], ['lidProp', [.004, .004, .024]]] as [string, V3][]).map(([name, pad]) => ({ name, pad: new THREE.Vector3(...pad), box: new THREE.Box3(), m: new THREE.Matrix4() }));
  private track() { for (const v of this.movers) { const M = this.byName.get(v.name)!.mesh; if (v.box.isEmpty()) { if (!M.geometry.boundingBox) M.geometry.computeBoundingBox(); v.box.copy(M.geometry.boundingBox!).expandByVector(v.pad); } M.getMatrixAt(0, v.m); v.m.premultiply(this.root.matrixWorld); } }
  private lidPl = new THREE.Plane(); private lidBox = new THREE.Box3(); private lidFr = new THREE.Frustum(); lidTop = false;
  /** the side of the lid that faces the camera, in world space, for its mirror (null when the lid is hidden or out of the picture). It follows the lid when that leaves the instrument. `lidTop` says which side it is, `lidAway` that it hangs in the hall by itself */
  get lidAway() { return !this.assembled; }
  lidPlane(cam: THREE.PerspectiveCamera): THREE.Plane | null {
    const g = this.g, L = this.byName.get('lidMain')!; if (!L.mesh.visible || (this.only && !this.only.has('lid'))) return null; const G = L.mesh.geometry; if (!G.boundingBox) G.computeBoundingBox(); L.mesh.getMatrixAt(0, this.m); this.m.premultiply(this.root.matrixWorld);
    cam.updateMatrixWorld(); if (!this.lidFr.setFromProjectionMatrix(this.bas.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)).intersectsBox(this.lidBox.copy(G.boundingBox!).applyMatrix4(this.m))) return null;
    const n = new THREE.Vector3(0, 0, 1).transformDirection(this.m), p = new THREE.Vector3(g.hx, 0, G.boundingBox!.max.z).applyMatrix4(this.m); this.lidPl.setFromNormalAndCoplanarPoint(n, p); this.lidTop = this.lidPl.distanceToPoint(cam.position) > 0; if (this.lidTop) return this.lidPl;
    if (this.assembled && this.lidAngle < .035) return null; n.negate(); p.set(g.hx, 0, g.hz + g.under).applyMatrix4(this.m); return this.lidPl.setFromNormalAndCoplanarPoint(n, p);
  }
  /** world position of a point given in piano space (metres) plus its current explode offset */
  anchor(part: string, idx = 0, out = new THREE.Vector3()) { const p = this.byName.get(part); if (!p) return out; p.mesh.getMatrixAt(idx, this.m); const g = p.mesh.geometry; if (!g.boundingBox) g.computeBoundingBox(); g.boundingBox!.getCenter(out).applyMatrix4(this.m); return this.root.localToWorld(out); }
}
