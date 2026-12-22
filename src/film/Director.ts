// The film: a portrait of the instrument. Every shot is set up the way a photographer would do it: one lens, one place to stand, one move of the camera.
// First light alone draws it in a dark studio, then the hall opens up around it, then it is looked at closely. All of it is live geometry, so it can be left at any moment.
import * as THREE from 'three';
import type { Pipeline } from '../core/pipeline';
import { type Finish, layFinish, reach } from '../core/finish';
import { UD } from '../core/materials';
import { type Lights, type Mood, mixMood, MOODS } from '../core/moods';
import { HU, type Hall } from '../hall/Hall';
import type { Piano } from '../piano/Piano';
import type { Dust } from '../hall/Dust';
import { BAR } from '../audio/score';

export interface Stage { piano: Piano; hall: Hall; lights: Lights; pipe: Pipeline; cam: THREE.PerspectiveCamera; dust: Dust }
export interface Frame { fade: number; caption: string; capA: number; title: number; bars: number; look: THREE.Vector3 }
/** a place in the instrument's own millimetres: bass to treble, keyboard to tail, up from the floor */
type P3 = readonly [number, number, number];
/** how a camera stands: its place, what it points at, the focal length and what is sharp (what it points at, if not given) */
interface Pose { p: P3; q: P3; mm: number; f?: P3 }
/** `a` to `b` in bars of the music. `round`: the camera walks round this point instead of straight. `roll`: the camera turns about its own axis (radians). `pull`: when the focus is pulled from one pose's subject to the other's */
interface Shot { a: number; b: number; from: Pose; to: Partial<Pose>; stop: number; cap?: string; in?: number; out?: number; ease?: (u: number) => number; pull?: readonly [number, number]; round?: readonly [number, number]; roll?: readonly [number, number]; set?: () => void; run: (u: number, t: number) => void }

const sat = (x: number) => Math.min(1, Math.max(0, x)), ss = (a: number, b: number, x: number) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }, sm = (t: number) => t * t * t * (t * (t * 6 - 15) + 10), mix = (a: number, b: number, t: number) => a + (b - a) * t;
const W = (v: P3, o = new THREE.Vector3()) => o.set(v[0] / 1000, v[2] / 1000, 1.25 - v[1] / 1000), mix3 = (a: P3, b: P3, t: number): P3 => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
/** a dolly under way: it never quite stops, so that cuts fall into the movement */
const glide = (u: number) => .74 * u + .26 * sm(u), settle = (u: number) => 1 - Math.pow(1 - u, 2.4);

export class Director {
  shots: Shot[]; cur = -1; end = 24 * BAR; f: Frame = { fade: 0, caption: '', capA: 0, title: 0, bars: 1, look: new THREE.Vector3() };
  /** behind the title: the keyboard, playing to itself */
  title: Shot;
  /** the light the film stands in now, and whether this is its last shot: whoever leaves then goes on in the evening it has arrived at */
  light: Mood = MOODS.day; get closing() { return this.cur === this.shots.length - 1; }
  constructor(private s: Stage) {
    const { piano, lights } = s, soft = (l: THREE.RectAreaLight, p: P3, q: P3, w: number, h: number) => { W(p, l.position); l.width = w; l.height = h; l.lookAt(W(q)); }, { a: A, b: B } = lights;
    const dark = (o: Partial<Mood>) => this.mood(MOODS.void, { meter: 0, exposure: 1.1, contrast: .30, ...o }), day = (o: Partial<Mood> = {}) => this.mood(MOODS.day, o), lid = (l: number) => { piano.lid = l; };
    const studio = () => { this.reset(); lid(0); s.hall.shell = false; UD.uDust.value = .3; s.dust.amount = 0; }, hall = () => { this.reset(); s.dust.amount = .6; }, macro = () => { this.reset(); s.dust.amount = 0; };

    this.title = { a: 0, b: 1, stop: 3.2, from: { p: [-630, -105, 965], q: [-220, 125, 735], mm: 46, f: [-280, 60, 735] }, to: { p: [-20, -150, 925], q: [420, 115, 735], f: [260, 60, 735] }, ease: u => u, set: () => { studio(); lid(1); soft(A, [350, 900, 2350], [-50, 100, 750], 1.5, .7); soft(B, [2200, -350, 1350], [0, 100, 750], .5, 1.6); }, run: () => this.mood(MOODS.void, { softA: 11.5, softB: 17, exposure: 1.02, env: [.8, 0, 0] }) };
    this.shots = [
      // ---- I. light draws the instrument
      { a: 0, b: 1.5, in: .5, stop: 5.6, cap: 'Eighteen sheets of maple, bent as one', from: { p: [900, 4700, 1500], q: [230, 2150, 960], mm: 85 }, to: { q: [40, 1700, 970] }, set: () => { studio(); soft(A, [0, -3200, 4200], [0, 1500, 1000], 5, .5); },
        run: (u, t) => { soft(B, [3400, mix(-2600, 2300, u), 700], [600, 1500, 850], .75, 2.6); dark({ env: [.03, 0, 0], softA: 40 * ss(.3, 2.4, t), softB: 20 * ss(.7, 2, t) }); } },
      { a: 1.5, b: 2.75, stop: 4, from: { p: [1500, -1300, 250], q: [640, 122, 80], mm: 100 }, to: { p: [1500, -1300, 330], q: [670, 128, 640] }, set: () => { studio(); piano.only = new Set(['rim', 'leg', 'caster', 'lyre', 'pedal', 'keybed', 'keyslip', 'keyblock', 'fallboard', 'keys', 'lid', 'lidFlap', 'hinge']); soft(A, [2300, 1000, 900], [640, 128, 300], .4, 2.4); soft(B, [-900, -1400, 900], [640, 128, 300], .3, 2); },
        run: u => dark({ env: [.08, 0, 0], softA: 60, softB: mix(40, 5, ss(.5, .85, u)) }) },
      { a: 2.75, b: 4, stop: 2.8, from: { p: [-260, -820, 960], q: [0, 157, 850], mm: 100, f: [0, 157, 832] }, to: { q: [-60, 60, 742], f: [-70, 50, 735] }, pull: [.35, .75], set: () => { studio(); lid(1); soft(A, [-900, -700, 1900], [0, 150, 800], 1.6, .3); soft(B, [1500, 200, 1300], [0, 100, 760], .4, 1.2); },
        run: () => dark({ env: [.10, 0, 0], softA: 19, softB: 14, exposure: .92 }) },
      { a: 4, b: 5, stop: 5.6, cap: 'Eighty-eight keys', roll: [-.42, .06], from: { p: [-330, 70, 1700], q: [-330, 74, 735], mm: 78 }, to: { p: [-60, 70, 1640], q: [-60, 74, 735] }, set: () => { studio(); lid(1); soft(A, [-1500, 60, 1100], [0, 70, 735], .3, 1.2); soft(B, [1500, 300, 1300], [0, 100, 740], .5, 1.2); },
        run: () => dark({ env: [.08, 0, 0], softA: 34, softB: 2, exposure: .86 }) },
      // ---- II. the hall
      { a: 5, b: 6.5, stop: 4, from: { p: [2050, -2800, 380], q: [40, 600, 930], mm: 35 }, to: { p: [1800, -2500, 640], q: [0, 600, 1000] }, set: hall, run: (_u, t) => { lid(.36 * sat((t - .5) / 4.2)); this.lightsUp(t); } },
      { a: 6.5, b: 8, stop: 4, cap: 'Forty kilos of lid on one slim prop', from: { p: [4300, 500, 900], q: [-60, 900, 1000], mm: 50 }, to: { p: [3900, 1500, 1750], q: [-160, 1000, 1080] }, set: hall, run: (_u, t) => { lid(.36 + .64 * sat(t / 4.6)); day(); } },
      // ---- III. its voice
      { a: 8, b: 9.5, stop: 2.4, from: { p: [-430, -350, 945], q: [420, 120, 775], mm: 85, f: [310, 30, 735] }, to: { p: [-800, -330, 960], q: [120, 130, 782], f: [40, 30, 735] }, set: macro, run: () => day() },
      { a: 9.5, b: 11, stop: 5.6, cap: 'One iron casting holds twenty-three tonnes', from: { p: [1000, 700, 1330], q: [-160, 1000, 870], mm: 28 }, to: { p: [850, 2700, 1750], q: [-120, 900, 850] }, set: hall, run: () => day() },
      // ---- IV. closer
      { a: 11, b: 12, stop: 3.2, cap: 'Two hundred and forty-three strings', from: { p: [-610, 640, 992], q: [-475, 325, 882], mm: 85, f: [-470, 330, 880] }, to: { p: [-565, 640, 1000], q: [-435, 310, 884], f: [-420, 240, 885] }, pull: [.3, .75], set: macro, run: () => day() },
      { a: 12, b: 13, stop: 4, from: { p: [-400, 330, 1130], q: [-370, 512, 862], mm: 70 }, to: { p: [-150, 330, 1130], q: [-120, 512, 862] }, set: () => { macro(); this.strike('desk'); }, run: () => day() },
      { a: 13, b: 13.5, stop: 2.8, from: { p: [560, -420, 230], q: [-20, 110, 140], mm: 100, f: [72, 60, 140] }, to: { p: [520, -430, 235], q: [-40, 110, 140] }, set: macro, run: () => day() },
      { a: 13.5, b: 14, stop: 2.8, from: { p: [640, -120, 1350], q: [150, 692, 1640], mm: 135 }, to: { q: [110, 692, 1700] }, set: macro, run: () => day() },
      { a: 14, b: 14.5, stop: 4, from: { p: [-1400, 40, 880], q: [-790, 500, 985], mm: 135 }, to: { p: [-1400, 80, 880], q: [-790, 610, 992] }, set: macro, run: () => day() },
      { a: 14.5, b: 15, stop: 2.8, from: { p: [-620, -1000, 760], q: [-60, -440, 478], mm: 100, f: [-150, -540, 488] }, to: { p: [-540, -1040, 760], q: [0, -450, 478], f: [-60, -480, 488] }, set: macro, run: () => { day({ softA: 16 }); soft(A, [1100, 300, 1250], [0, -450, 480], .9, .5); } },
      { a: 15, b: 15.5, stop: 2.8, from: { p: [900, -1000, 520], q: [250, -480, 400], mm: 100, f: [300, -450, 372] }, to: { p: [860, -1040, 500], q: [280, -470, 375] }, set: macro, run: () => day() },
      { a: 15.5, b: 16, stop: 2.8, from: { p: [1500, -900, 230], q: [640, 120, 150], mm: 85 }, to: { p: [1440, -960, 200], q: [640, 120, 110] }, set: macro, run: () => day() },
      // ---- V. the whole of it
      { a: 16, b: 18, stop: 5.6, from: { p: [-700, -4700, 260], q: [0, 1700, 6200], mm: 21 }, to: { p: [-500, -4300, 420], q: [0, 900, 1500] }, ease: u => settle(sat(u * 1.15)), set: hall, run: () => day() },
      { a: 18, b: 20, stop: 4, cap: 'In ebony, ivory or walnut', round: [0, 900], from: { p: [-2900, -2800, 1450], q: [-60, 700, 1100], mm: 37 }, to: { p: [-3800, -950, 1350], q: [-60, 850, 1150] }, set: hall, run: (_u, t) => { day(); this.change(t, [['ivory', .1], ['walnut', BAR + .1]], 2.6); } },
      // the piano moves over to make room for its name
      { a: 20, b: 24, stop: 2, round: [0, 900], from: { p: [2950, -3060, 700], q: [0, 700, 1040], mm: 35 }, get to(): Partial<Pose> { return { p: [1450, -3850, 1060], q: [s.cam.aspect > 1.2 ? -1330 : 0, 700, 1010] }; }, set: hall, run: (_u, t) => { const k = ss(.2, 4.6, t); this.mood(mixMood(MOODS.day, MOODS.evening, k)); } },
    ];
  }

  // ---- lights, camera ---------------------------------------------------------------------------------------------------
  private reset() {
    const { piano, lights, hall, pipe } = this.s; lights.stage = false; HU.uBack.value = 0; HU.uReveal.value = 1; piano.explode = 0; piano.over = {}; piano.only = null; piano.raise = 1; piano.lid = 1; piano.iso = 0; for (const p of piano.parts) p.hide = false; piano.strings.u.uDraw.value.set(-1, 1, 0, 0); layFinish('ebony'); UD.uDust.value = 1; hall.shell = true; lights.home(); pipe.look.fade = 1; pipe.reset = true;
  }
  /** what a set dresser carries off so that the lens can stand there */
  private strike(...groups: string[]) { for (const p of this.s.piano.parts) if (groups.includes(p.group)) p.hide = true; }
  private mood(m: Mood, o: Partial<Mood> = {}) { const { lights, hall, pipe, cam } = this.s, x = { ...m, ...o }; this.light = x; if (x.env[1] + x.env[2] > 0) lights.home(x, cam.position); lights.apply(x, pipe, 0); hall.sync(); }
  /** the first sun falls into a dark hall, then the hall answers */
  private lightsUp(t: number) { const D = MOODS.day, r = ss(.5, 4.6, t); this.mood(mixMood(MOODS.void, D, ss(0, 2.2, t)), { key: 'sun', keyI: ss(-.15, 1.0, t), hall: [D.hall[0] * mix(.05, 1, r), 0], env: [.02 * (1 - r), mix(.06, 1, r), 0], fog: mix(2.4, 1, r), floor: 1, softA: 0, softB: mix(6, 2.8, r), exposure: mix(1.5, D.exposure, r) }); }
  /** new finishes drawn over the instrument, each from its own second on */
  private change(t: number, l: readonly (readonly [Finish, number])[], T: number) { layFinish('ebony', l.filter(x => t > x[1]).map(([f, a]) => ({ f, at: reach((t - a) / T) }))); }
  /** one frame of a shot: u runs from 0 to 1, t in seconds */
  play(S: Shot, u: number, t: number) {
    const { cam, pipe } = this.s, k = (S.ease ?? glide)(u), a = S.from, b = { ...a, f: undefined, ...S.to }, p = new THREE.Vector3(), d = new THREE.Vector3(), v = new THREE.Vector3(), c = S.round;
    if (c) { const A = [Math.hypot(a.p[0] - c[0], a.p[1] - c[1]), Math.atan2(a.p[1] - c[1], a.p[0] - c[0])], B = [Math.hypot(b.p[0] - c[0], b.p[1] - c[1]), Math.atan2(b.p[1] - c[1], b.p[0] - c[0])], w = A[1] + Math.atan2(Math.sin(B[1] - A[1]), Math.cos(B[1] - A[1])) * k, r = mix(A[0], B[0], k); W([c[0] + Math.cos(w) * r, c[1] + Math.sin(w) * r, mix(a.p[2], b.p[2], k)], p); } else W(mix3(a.p, b.p, k), p);
    // on tracks the aim follows the subject; on a fixed head the camera pans and tilts at an even rate
    if (c) d.copy(W(mix3(a.q, b.q, k))).sub(p).normalize(); else { const g = (x: Pose) => { const e = W(x.q).sub(W(x.p)).normalize(); return [Math.atan2(e.x, -e.z), Math.asin(e.y)]; }, A = g(a), B = g(b as Pose), pan = A[0] + Math.atan2(Math.sin(B[0] - A[0]), Math.cos(B[0] - A[0])) * k, tilt = mix(A[1], B[1], k); d.set(Math.sin(pan) * Math.cos(tilt), Math.sin(tilt), -Math.cos(pan) * Math.cos(tilt)); }
    const at = (x: P3) => Math.max(.05, W(x, v).sub(p).dot(d)), fa = at(a.f ?? mix3(a.q, b.q, k)), fb = at(b.f ?? a.f ?? mix3(a.q, b.q, k)), focus = 1 / mix(1 / fa, 1 / fb, S.pull ? ss(S.pull[0], S.pull[1], u) : k), mm = a.mm * Math.pow(b.mm / a.mm, k);
    cam.position.copy(p); this.f.look.copy(p).addScaledVector(d, focus); cam.fov = THREE.MathUtils.radToDeg(Math.atan(12 / mm * THREE.MathUtils.clamp(1.3 / cam.aspect, 1, 1.9))) * 2; cam.lookAt(this.f.look); if (S.roll) cam.rotateZ(mix(S.roll[0], S.roll[1], k)); pipe.lens.fstop = S.stop; pipe.lens.focus = focus; S.run(u, t);
  }

  begin() { this.cur = -1; }
  update(T: number): boolean {
    const f = this.f, pipe = this.s.pipe; if (T >= this.end) return false; const b = T / BAR; let i = this.shots.findIndex(s => b < s.b); if (i < 0) i = this.shots.length - 1; const S = this.shots[i], t = T - S.a * BAR, d = (S.b - S.a) * BAR, last = i === this.shots.length - 1; if (i !== this.cur) { this.cur = i; S.set?.(); }
    this.play(S, sat(t / d), t); f.fade = Math.min(S.in ? ss(0, S.in, t) : 1, S.out ? 1 - ss(d - S.out, d, t) : 1); pipe.look.fade = f.fade; f.caption = S.cap ?? ''; f.capA = S.cap ? ss(.45, 1.1, t) * (1 - ss(d - .7, d - .15, t)) : 0; f.title = last ? ss(5.2, 7.0, t) * (1 - ss(d - 2.2, d - .9, t)) : 0; f.bars = last ? 1 - ss(d - 1.6, d - .1, t) : 1; return true;
  }
}
