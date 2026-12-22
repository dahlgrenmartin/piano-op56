// The finish of the instrument. A new one is laid over the last by a front that travels from the bench and the keyboard to the tail: before it the old finish, behind it
// the new. Fronts follow one another, so a change of mind half way sends a second one after the first and nothing ever jumps.
import { UD } from './materials';

export type Finish = 'ebony' | 'ivory' | 'walnut' | 'bisque';
const ID: Record<Finish, number> = { ebony: 0, ivory: 1, walnut: 2, bisque: 3 }, OFF = -9;
/** where a front stands (m along the instrument) after the fraction u of its journey: clear of bench and piano at both ends, soft at both ends */
export const reach = (u: number) => { const t = Math.min(1, Math.max(0, u)); return -.80 + 3.85 * (.55 * t + .45 * t * t * (3 - 2 * t)); };
/** the finish the piano starts from, then up to three fronts, first to last */
export function layFinish(base: Finish, fronts: { f: Finish; at: number }[] = []) {
  const g = (i: number) => fronts[i], last = fronts.length ? fronts[fronts.length - 1].f : base; UD.uFin.value.set(ID[base], ID[g(0)?.f ?? last], ID[g(1)?.f ?? last], ID[g(2)?.f ?? last]); UD.uFront.value.set(g(0)?.at ?? OFF, g(1)?.at ?? OFF, g(2)?.at ?? OFF);
}

export class Finisher {
  /** the finish last asked for */
  wanted: Finish = 'ebony'; private base: Finish = 'ebony'; private run: { f: Finish; t: number }[] = []; private readonly T = 3.0; private readonly GAP = .42;
  set(f: Finish, at_once = false) { this.wanted = f; if (at_once) { this.base = f; this.run = []; } this.write(); }
  update(dt: number) {
    const R = this.run, top = R.length ? R[R.length - 1] : null; if (!R.length && this.wanted === this.base) return;
    for (const r of R) r.t += dt / this.T; while (R.length && R[0].t >= 1) this.base = R.shift()!.f;
    if (this.wanted !== (top?.f ?? this.base) && R.length < 3 && (!R.length || R[R.length - 1].t * this.T > this.GAP)) R.push({ f: this.wanted, t: 0 }); this.write();
  }
  write() { layFinish(this.base, this.run.map(r => ({ f: r.f, at: reach(r.t) }))); }
  /** changes whenever the instrument looks different enough for its reflections to be photographed again */
  get sign() { return this.base + this.run.map(r => r.f + r.t.toFixed(1)).join(); }
}
