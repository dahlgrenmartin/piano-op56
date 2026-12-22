// The film's own music ("Prelude for Opus 56", written for this piece) and the player that drives both sound and mechanism from one clock.
import type { Piano } from '../piano/Piano';
import { FILM, SOLO, type Sound } from './Audio';
import pieces from './pieces.json';

export type Ev = [number, number, number, number];          // t (s), midi, duration (s), velocity
export interface PadEv { t: number; m: number[]; d: number; l: number; b: number }
export interface Score { notes: Ev[]; pedals: [number, number][]; pads: PadEv[]; fx: [number, 'click' | 'tick' | 'thud' | 'air' | 'turn', number][]; length: number; /** how loud it is mixed */ level: number }
export const BAR = 3.25;

export function filmScore(): Score {
  const N: Ev[] = [], P: [number, number][] = [], S: PadEv[] = [], F: Score['fx'] = [], q = BAR / 12; let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const n = (bar: number, step: number, m: number, v: number, d = 2.6) => N.push([bar * BAR + step * q + (rnd() - .5) * .012, m, d, Math.min(.98, v * (.94 + rnd() * .12))]);
  const C: Record<string, number[]> = { Dm: [38, 45, 53, 57, 64, 69], Bb: [34, 41, 50, 57, 62, 69], Gm: [31, 38, 46, 53, 57, 62], As: [33, 40, 50, 55, 62, 64], A: [33, 40, 49, 55, 61, 64], F: [29, 41, 48, 57, 60, 67], C: [36, 43, 52, 55, 62, 67], D: [38, 45, 54, 57, 64, 69], G: [31, 38, 50, 59, 62, 69], Bm: [35, 42, 50, 57, 62, 66], E9: [40, 47, 55, 62, 66, 71] };
  // I. one string at a time
  n(0, 3.2, 26, .50, 6); n(0, 9, 38, .34, 5); n(1, 1, 45, .36, 5); n(1, 6, 53, .30, 4); n(1, 9, 64, .28, 4);
  // II. pins and hammers: a sparse ticking figure that thickens
  const roll = (bar: number, ch: string, v: number, pat: number[]) => pat.forEach((k, i) => { if (k >= 0) n(bar, i * (12 / pat.length), C[ch][k], v * (i === 0 ? 1.22 : i % 3 === 0 ? 1 : .84)); });
  roll(2, 'Dm', .30, [0, 2, 4, 5, 4, 2]); roll(3, 'Bb', .32, [0, 2, 3, 5, 3, 2]); n(3, 9, 81, .26, 4);
  const p12 = [0, 1, 2, 3, 4, 5, 4, 3, 2, 3, 4, 5], q12 = [0, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 4];
  roll(4, 'Gm', .33, p12); roll(5, 'As', .35, q12); roll(6, 'Dm', .37, p12); roll(7, 'Bb', .38, q12); n(5, 6, 79, .34, 3); n(5, 9, 76, .30, 3); n(6, 0, 77, .40, 4); n(6, 8, 81, .36, 3); n(7, 0, 82, .40, 4); n(7, 8, 77, .32, 3);
  // III. the keyboard sings
  roll(8, 'Dm', .40, p12); roll(9, 'Bb', .40, q12); roll(10, 'F', .43, p12); ([[8, 0, 81, .56], [8, 6, 77, .46], [8, 9, 76, .46], [9, 0, 77, .52], [9, 6, 74, .44], [9, 9, 72, .42], [10, 0, 69, .46], [10, 3, 72, .48], [10, 6, 77, .54], [10, 9, 81, .58]] as const).forEach(([b, s, m, v]) => n(b, s, m, v, 1.6));
  // IV. everything falls into place
  roll(11, 'C', .44, q12); roll(12, 'Dm', .48, p12); roll(13, 'Bb', .52, q12); roll(14, 'Gm', .58, p12); roll(15, 'A', .62, [0, 1, 2, 3, 4, 5, 2, 3, 4, 5, 4, 5]);
  ([[11, 0, 79, .58], [11, 6, 76, .5], [11, 9, 74, .5], [12, 0, 81, .62], [12, 3, 86, .66], [12, 6, 84, .6], [12, 9, 81, .58], [13, 0, 82, .66], [13, 6, 81, .6], [13, 9, 77, .58], [14, 0, 79, .68], [14, 6, 82, .7], [14, 9, 86, .74], [15, 0, 85, .78], [15, 6, 88, .8]] as const).forEach(([b, s, m, v]) => { n(b, s, m, v, 1.6); if (b > 11) n(b, s, m - 12, v * .8, 1.6); });
  [69, 73, 76, 79, 81, 85, 88, 91].forEach((m, i) => n(15, 8 + i * .5, m, .5 + i * .05, .5));
  // V. the hall
  const big = (bar: number, lo: number, chord: number[], v: number) => { n(bar, 0, lo, v, 5); n(bar, 0, lo + 12, v * .92, 5); chord.forEach((m, i) => n(bar, .06 + i * .07, m, v * .82, 4)); };
  big(16, 26, [57, 62, 66, 69, 74, 78, 81, 86], .95); big(17, 31, [59, 62, 67, 71, 74, 79, 83], .84); big(18, 26, [57, 62, 66, 69, 74, 78], .84); big(19, 33, [57, 61, 64, 69, 73, 76, 81], .84);
  roll(16, 'D', .46, p12.map((k, i) => i < 2 ? -1 : k)); roll(17, 'G', .46, q12.map((k, i) => i < 2 ? -1 : k)); roll(18, 'D', .46, p12.map((k, i) => i < 2 ? -1 : k)); roll(19, 'A', .46, q12.map((k, i) => i < 2 ? -1 : k));
  ([[16, 6, 81, .64], [16, 9, 78, .6], [17, 3, 83, .7], [17, 6, 81, .66], [17, 9, 78, .6], [18, 3, 81, .7], [18, 6, 86, .78], [18, 9, 85, .7], [19, 3, 81, .7], [19, 6, 78, .62], [19, 9, 76, .6]] as const).forEach(([b, s, m, v]) => { n(b, s, m, v, 1.8); n(b, s, m - 12, v * .7, 1.8); });
  // VI. title
  roll(20, 'Bb', .42, p12); roll(21, 'C', .38, q12); ([[20, 0, 86, .62], [20, 6, 81, .54], [20, 9, 77, .48], [21, 0, 79, .52], [21, 6, 76, .44], [21, 9, 74, .4]] as const).forEach(([b, s, m, v]) => n(b, s, m, v, 2)); [26, 38, 45, 54, 57, 62, 66, 69, 76, 81].forEach((m, i) => n(22, i * .55, m, .5 - i * .018, 7)); n(23, 3, 93, .2, 4); n(23, 6, 90, .18, 4);
  for (let b = 0; b < 23; b++) if (b !== 1 && b !== 23) { P.push([b * BAR - .02, 0], [b * BAR + .14, 1]); } P.push([25.4 * BAR, 0]);
  const pad = (b: number, m: number[], l: number, br: number, len = 1) => S.push({ t: b * BAR, m, d: BAR * len, l, b: br });
  pad(0, [38, 50], .10, 260, 2); pad(2, [50, 57, 65], .10, 420); pad(3, [46, 57, 62], .11, 450); pad(4, [43, 55, 62, 70], .13, 520); pad(5, [45, 57, 62, 67], .14, 560); pad(6, [50, 57, 65, 69], .16, 620); pad(7, [46, 58, 65, 69], .17, 650); pad(8, [50, 57, 65, 74], .19, 760); pad(9, [46, 58, 65, 74], .20, 800); pad(10, [41, 57, 65, 72], .21, 850); pad(11, [48, 55, 64, 74], .23, 950); pad(12, [50, 57, 65, 74, 77], .26, 1150); pad(13, [46, 58, 65, 74, 77], .29, 1350); pad(14, [43, 58, 67, 74, 79], .33, 1650); pad(15, [45, 57, 69, 73, 76, 81], .38, 2100); pad(16, [38, 50, 57, 66, 74, 81], .46, 2600); pad(17, [43, 55, 62, 71, 74, 83], .42, 2300); pad(18, [38, 50, 57, 69, 74, 78], .40, 2100); pad(19, [45, 57, 64, 73, 76], .36, 1800); pad(20, [46, 58, 65, 74], .28, 1300); pad(21, [48, 60, 64, 74], .22, 1000); pad(22, [38, 50, 57, 66], .18, 700, 2);
  F.push([15.2 * BAR, 'air', 1.5], [16 * BAR, 'thud', 1]);
  N.sort((a, b) => a[0] - b[0]); return { notes: N, pedals: P, pads: S, fx: F, length: 25.4 * BAR, level: FILM };
}
/** public-domain repertoire (Mutopia Project engravings), pedalled on each new bass note */
export function pieceScore(k: keyof typeof pieces): Score {
  const N = (pieces[k] as number[][]).map(([t, m, d, v]) => [t / 1000 + .4, m, d / 1000, v] as Ev), P: [number, number][] = []; let last = -9; const low = k === 'bach' ? 61 : 52;
  if (k === 'bach') for (let t = 0; t < N[N.length - 1][0]; t += 4) P.push([t + .38, 0], [t + .55, 1]); else for (const e of N) if (e[1] < low && e[0] - last > 1.1) { P.push([e[0] - .03, 0], [e[0] + .16, 1]); last = e[0]; }
  const end = N[N.length - 1]; P.push([end[0] + end[2] + 2, 0]); return { notes: N, pedals: P, pads: [], fx: [], length: end[0] + end[2] + 4, level: SOLO };
}
export const PIECES: { id: keyof typeof pieces; title: string; by: string }[] = [{ id: 'satie', title: 'Gymnopédie No. 1', by: 'Satie' }, { id: 'debussy', title: 'Clair de lune', by: 'Debussy' }, { id: 'bach', title: 'Prelude in C', by: 'Bach' }];

/** plays a score: audio is scheduled a little ahead, the action is set in motion so that hammer and sound meet */
export class Player {
  t = 0; playing = false; score: Score | null = null; loop = false; onEnd?: () => void; private i = 0; private v = 0; private p = 0; private pv = 0; private s = 0; private f = 0; private off: [number, number][] = [];
  constructor(public piano: Piano, public sound: Sound) { }
  start(s: Score, at = 0) { this.stop(false); this.score = s; this.sound.level = s.level; this.t = at; this.playing = true; const idx = <T>(a: T[], g: (x: T) => number) => { const k = a.findIndex(x => g(x) >= at); return k < 0 ? a.length : k; }; this.i = this.v = idx(s.notes, x => x[0]); this.p = this.pv = idx(s.pedals, x => x[0]); this.s = idx(s.pads, x => x.t); this.f = idx(s.fx, x => x[0]); }
  stop(ring = true) { if (this.playing || !ring) { this.sound.silence(ring ? .5 : .12); this.piano.releaseAll(); this.piano.pedalT[2] = 0; } this.playing = false; this.off = []; this.sound.level = SOLO; }
  update(dt: number) {
    const S = this.score; if (!S || !this.playing) return; this.t += dt; const now = this.t, A = this.sound, c = A.ctx.currentTime, LA = .16;
    while (this.p < S.pedals.length && S.pedals[this.p][0] < now + .02) { A.setPedal(S.pedals[this.p][1] > 0, c + Math.max(0, S.pedals[this.p][0] - now)); this.p++; }
    while (this.i < S.notes.length && S.notes[this.i][0] < now + LA) { const [t, m, d, v] = S.notes[this.i++]; if (t > now - .2) { A.down(m, v, c + (t - now)); this.off.push([t + d, m]); } }
    while (this.s < S.pads.length && S.pads[this.s].t < now + LA) { const p = S.pads[this.s++]; A.pad(p.m, c + p.t - now, p.d, p.l, p.b); }
    while (this.f < S.fx.length && S.fx[this.f][0] < now + LA) { const [t, k, l] = S.fx[this.f++]; A.fx(k, c + t - now, l); }
    // mechanism: lead time is the key's own travel to let-off
    while (this.pv < S.pedals.length && S.pedals[this.pv][0] < now) { this.piano.pedalT[2] = S.pedals[this.pv][1]; this.pv++; }
    while (this.v < S.notes.length) { const [t, m, d, v] = S.notes[this.v], lead = .88 / (9 + 26 * v); if (t - lead > now) break; this.v++; const n = m - 20; this.piano.press(n, v); this.vis.push([t + Math.min(d, 1.6) * .82, n]); }
    this.off = this.off.filter(([t, m]) => { if (t <= now) { A.up(m); return false; } return true; }); this.vis = this.vis.filter(([t, n]) => { if (t <= now) { if (!this.vis.some(x => x[1] === n && x[0] > t)) this.piano.release(n); return false; } return true; });
    if (now > S.length) { if (this.loop) this.start(S); else { this.playing = false; this.sound.level = SOLO; this.piano.releaseAll(); this.piano.pedalT[2] = 0; this.onEnd?.(); } }
  }
  private vis: [number, number][] = [];
}
