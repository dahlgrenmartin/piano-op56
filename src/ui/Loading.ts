// The curtain before the piano: what is arriving, what is being prepared, and how far it has come.
// A golden line crosses the page with the progress, turns the wireframe into the finished hall and passes over the 88 keys below
import { net } from '../core/pack';

type Step = 'get' | 'mats' | 'light';
/** how much of the way each step is */
const SHARE: Record<Step, number> = { get: .70, mats: .17, light: .13 };
const mb = (n: number) => Math.round(n / 1e6);
const span = (s: number) => s >= 90 ? `about ${Math.round(s / 60)} minutes left` : s >= 55 ? 'about a minute left' : s >= 4 ? `about ${s > 20 ? Math.round(s / 5) * 5 : Math.round(s)} seconds left` : 'a few seconds left';

export class Loading {
  private got = 0; private at: Record<Step, number> = { get: 0, mats: 0, light: 0 }; private p = 0; private log: [number, number][] = []; private told = 0; private bar: HTMLElement; private timer: number; private last = '';
  constructor(private root: HTMLElement, private total: number) { this.bar = root.querySelector('.keys')!; this.bar.querySelector('.rev > div')!.append(this.bar.querySelector('svg')!.cloneNode(true)); this.timer = window.setInterval(() => this.draw(), 200); this.draw(); }
  /** bytes arrived. Negative when a file has to start over */
  bytes = (n: number) => { this.got += n; };
  step(id: Step, done: number, all: number, text = '') { this.at[id] = all ? done / all : 1; this.say(id, text); this.draw(); }
  private row(id: Step) { return this.root.querySelector<HTMLElement>(`[data-step=${id}]`)!; }
  private say(id: Step, t: string) { const e = this.row(id).querySelector('span')!; if (e.textContent !== t) e.textContent = t; }
  private draw() {
    const now = performance.now(), get = Math.min(1, this.got / this.total), L = this.log; if (this.at.get < 1) { L.push([now, this.got]); while (L.length > 2 && now - L[0][0] > 6000) L.shift(); if (now - this.told > 900 || !this.told) { this.told = now; this.say('get', this.network(now)); } }
    const v = { ...this.at, get: Math.max(this.at.get, get) }; let p = 0; for (const k of ['get', 'mats', 'light'] as const) { const e = this.row(k), s = v[k]; p += SHARE[k] * s; e.style.setProperty('--s', s.toFixed(3)); e.dataset.now = s >= 1 ? 'done' : s > 0 || k === 'get' ? 'on' : 'wait'; }
    this.p = Math.max(this.p, p); const t = this.p.toFixed(4); if (t !== this.last) { this.last = t; this.root.style.setProperty('--p', t); this.bar.setAttribute('aria-valuenow', String(Math.round(this.p * 100))); }
  }
  private network(now: number) {
    const of = `${mb(this.got)} of ${mb(this.total)} MB`, [t0, n0] = this.log[0]; if (!navigator.onLine) return `${of}, no network. It goes on when you are back online`; if (now - net.last > 5000) return `${of}, waiting for the network`;
    const v = (this.got - n0) / Math.max(1, now - t0) * 1000; return now - t0 < 1500 || v <= 0 ? of : `${of}, ${span((this.total - this.got) / v)}`;
  }
  /** everything has arrived */
  arrived() { this.step('get', 1, 1, `${mb(this.total)} MB`); }
  end() { clearInterval(this.timer); for (const k of ['get', 'mats', 'light'] as const) this.at[k] = 1; this.draw(); }
  /** says what went wrong in place of the steps, and offers another try where that can help */
  fail(msg: string, again: boolean) {
    clearInterval(this.timer); this.root.classList.add('failed'); const s = this.root.querySelector('.steps')!; s.replaceChildren(); const p = document.createElement('li'); p.textContent = msg; p.setAttribute('role', 'alert'); s.append(p);
    if (again) { const b = document.createElement('button'); b.className = 'main'; b.textContent = 'Try again'; b.onclick = () => location.reload(); this.root.querySelector('.go')!.append(b); }
  }
}
