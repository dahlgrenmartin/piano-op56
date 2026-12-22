// The last link before the sound card, which cuts off whatever is louder than full scale: that is what clipping is.
// This one sees every peak 6 ms ahead and has eased the level down by the time it arrives, so the wave keeps its shape. It lets go quickly after a single strike and slowly after a thick passage, or a held chord would swell.
const CEIL = .88, AHEAD = .006, QUICK = .15, CHARGE = .3, SLOW = 1.4;                  // -1.1 dBFS, seconds
class Limiter extends AudioWorkletProcessor {
  constructor() {
    super(); const h = (this.h = Math.round(sampleRate * AHEAD / 2)), w = (this.w = 2 * h - 1); this.t = 0; this.quick = 1; this.slow = 1; const k = s => 1 - Math.exp(-1 / (s * sampleRate)); this.kq = k(QUICK); this.kc = k(CHARGE); this.ks = k(SLOW);
    this.l = new Float32Array(w); this.r = new Float32Array(w); this.qv = new Float64Array(w + 1); this.qt = new Float64Array(w + 1); this.head = 0; this.size = 0;      // the sound on its way, and the least gain asked for within that time
    this.a = new Float64Array(h).fill(1); this.b = new Float64Array(h).fill(1); this.sa = this.sb = h;                                                                  // two running means turn its steps into a smooth curve
  }
  process([input], [[L, R]]) {
    const { h, w, l, r, qv, qt, a, b } = this, Q = w + 1, il = input[0], ir = input[1] ?? il; let { t, head, size, quick, slow, sa, sb } = this;
    for (let i = 0; i < L.length; i++, t++) {
      const x = il ? il[i] : 0, y = ir ? ir[i] : 0, p = Math.max(Math.abs(x), Math.abs(y)), ask = p > CEIL ? CEIL / p : 1;
      while (size && qv[(head + size - 1) % Q] >= ask) size--; qv[(head + size) % Q] = ask; qt[(head + size) % Q] = t; size++; if (qt[head] <= t - w) { head = (head + 1) % Q; size--; } const least = qv[head];
      quick = Math.min(least, quick + (1 - quick) * this.kq); slow += (quick - slow) * (quick < slow ? this.kc : this.ks); const g = Math.min(quick, slow), j = t % h;
      sa += g - a[j]; a[j] = g; const m = sa / h; sb += m - b[j]; b[j] = m; const e = sb / h, o = t % w, n = (t + 1) % w; l[o] = x; r[o] = y; L[i] = l[n] * e; R[i] = r[n] * e;
    }
    Object.assign(this, { t, head, size, quick, slow, sa, sb }); return true;
  }
}
registerProcessor('limiter', Limiter);
