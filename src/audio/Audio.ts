// Sampled concert grand (Salamander Grand, A. Holm, CC-BY 3.0) in a synthesised marble rotunda, plus a small string pad and mechanical foley.
import { fetchBytes } from '../core/pack';
import limiterUrl from './limiter.worklet.js?url&no-inline';

const NOTES = 'A0 C1 Ds1 Fs1 A1 C2 Ds2 Fs2 A2 C3 Ds3 Fs3 A3 C4 Ds4 Fs4 A4 C5 Ds5 Fs5 A5 C6 Ds6 Fs6 A6 C7 Ds7 Fs7 A7 C8'.split(' ');
const SEMI: Record<string, number> = { C: 0, Ds: 3, Fs: 6, A: 9 };
const midiOf = (n: string) => SEMI[n.slice(0, -1)] + (Number(n.slice(-1)) + 1) * 12;
interface Voice { src: AudioBufferSourceNode; g: GainNode; t: number }
/** a piano by itself is brought up to the loudness of the film, where strings carry it */
export const SOLO = 2.2, FILM = .9;

export class Sound {
  ctx: AudioContext; master: GainNode; dry: GainNode; wet: GainNode; private bufs = new Map<number, AudioBuffer>(); private raw = new Map<number, ArrayBuffer>(); private voices = new Map<number, Voice>(); private held = new Set<number>(); pedal = false; muted = false; private noise!: AudioBuffer; ready = false;
  constructor() {
    this.ctx = new AudioContext({ latencyHint: 'interactive' }); const c = this.ctx; this.master = c.createGain(); this.gate = this.guard();
    this.dry = c.createGain(); this.dry.gain.value = .82; this.dry.connect(this.master); this.wet = c.createGain(); this.wet.gain.value = .34; const cv = c.createConvolver(); cv.normalize = true; cv.buffer = this.impulse(); this.wet.connect(cv).connect(this.master); this.noise = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const d = this.noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  get running() { return this.ctx.state === 'running'; }
  async unlock() { try { await this.ctx.resume(); } catch { /* stays silent until a gesture is accepted */ } }
  setMuted(m: boolean) { this.muted = m; this.master.gain.setTargetAtTime(m ? 0 : 1, this.ctx.currentTime, .06); }
  /** how loud whatever is struck from now on will be. What already rings keeps its level, or the end of the film would swell on the way out */
  level = SOLO; private gate: Promise<void>;
  /** many notes together are far louder than full scale. The limiter turns them down before they get there; where a page may not load one (served without https) the peaks are rounded off instead */
  private async guard() {
    const c = this.ctx; try { await c.audioWorklet.addModule(limiterUrl); this.master.connect(new AudioWorkletNode(c, 'limiter', { channelCount: 2, channelCountMode: 'explicit', outputChannelCount: [2] })).connect(c.destination); }
    catch { const s = c.createWaveShaper(), g = c.createGain(), N = 2049, R = 8; g.gain.value = 1 / R; s.oversample = '4x'; s.curve = Float32Array.from({ length: N }, (_, i) => { const x = (i / (N - 1) * 2 - 1) * R, a = Math.abs(x); return a < .5 ? x : Math.sign(x) * (.5 + .38 * Math.tanh((a - .5) / .38)); }); this.master.connect(g).connect(s).connect(c.destination); }
  }

  /** 5 s marble hall: discrete early reflections from the wall ring, then a diffuse tail whose highs die first */
  private impulse() {
    const c = this.ctx, sr = c.sampleRate, N = Math.floor(sr * 5), b = c.createBuffer(2, N, sr);
    for (let ch = 0; ch < 2; ch++) { const d = b.getChannelData(ch); let l1 = 0, l2 = 0, l3 = 0; for (let i = 0; i < N; i++) { const t = i / sr, w = Math.random() * 2 - 1; l1 += (w - l1) * .55; l2 += (w - l2) * .16; l3 += (w - l3) * .035; const on = 1 - Math.exp(-t * 26); d[i] = on * ((w - l1) * .20 * Math.exp(-t * 3.6) + (l1 - l2) * .55 * Math.exp(-t * 2.0) + (l2 - l3) * 1.1 * Math.exp(-t * 1.35) + l3 * 1.5 * Math.exp(-t * 1.6)); } const er = [.0131, .0197, .0263, .0331, .0419, .0477, .0593, .0671, .0797]; er.forEach((t, k) => { const i = Math.floor((t + ch * .0013 * ((k % 3) - 1)) * sr); for (let q = 0; q < 24; q++) d[i + q] += (Math.random() * 2 - 1) * .9 * Math.exp(-k * .22) * Math.exp(-q / 7); }); }
    return b;
  }
  async load(base: string, onBytes?: (n: number) => void) { await Promise.all(NOTES.map(async n => { this.raw.set(midiOf(n), await fetchBytes(`${base}audio/${n}.mp3`, onBytes)); })); await Promise.all([...this.raw].map(async ([m, b]) => { this.bufs.set(m, await this.ctx.decodeAudioData(b)); })); this.raw.clear(); await this.gate; this.ready = true; }

  play(midi: number, vel: number, when = 0) {
    if (!this.ready || !this.running) return; const c = this.ctx, t = Math.max(when, c.currentTime); let s = 60; for (const k of this.bufs.keys()) if (Math.abs(k - midi) < Math.abs(s - midi)) s = k; this.stop(midi, t, .05); const src = c.createBufferSource(); src.buffer = this.bufs.get(s)!; src.playbackRate.value = Math.pow(2, (midi - s) / 12);
    const g = c.createGain(), lp = c.createBiquadFilter(), pan = c.createStereoPanner(); g.gain.setValueAtTime(Math.pow(vel, 1.55) * 1.5 * this.level, t); lp.type = 'lowpass'; lp.Q.value = .2; lp.frequency.value = Math.min(19000, 700 + 13500 * Math.pow(vel, 1.25) + midi * 26); pan.pan.value = (midi - 64) / 90; src.connect(lp).connect(g).connect(pan); pan.connect(this.dry); pan.connect(this.wet); src.start(t); const v = { src, g, t }; this.voices.set(midi, v); src.onended = () => { if (this.voices.get(midi) === v) this.voices.delete(midi); };
  }
  /** damper falls on the string */
  stop(midi: number, when = 0, tau = .11) { const v = this.voices.get(midi); if (!v) return; const t = Math.max(when, this.ctx.currentTime, v.t + .02); v.g.gain.setTargetAtTime(0, t, tau); try { v.src.stop(t + tau * 9); } catch { /* already stopped */ } this.voices.delete(midi); }
  down(midi: number, vel: number, when = 0) { this.held.add(midi); this.play(midi, vel, when); }
  up(midi: number, when = 0) { this.held.delete(midi); if (!this.pedal && midi <= 89) this.stop(midi, when); }
  setPedal(on: boolean, when = 0) { if (on === this.pedal) return; this.pedal = on; if (!on) for (const m of [...this.voices.keys()]) if (!this.held.has(m) && m <= 89) this.stop(m, when); }
  silence(tau = .25) { this.held.clear(); this.pedal = false; for (const m of [...this.voices.keys()]) this.stop(m, 0, tau); for (const p of this.pads) { p.g.gain.cancelScheduledValues(this.ctx.currentTime); p.g.gain.setTargetAtTime(0, this.ctx.currentTime, tau); p.o.forEach(o => { try { o.stop(this.ctx.currentTime + tau * 8); } catch { /* ended */ } }); } this.pads = []; }

  private pads: { g: GainNode; o: OscillatorNode[] }[] = [];
  /** bowed-string pad for the film score */
  pad(midis: number[], when: number, dur: number, level: number, bright = 700) {
    if (!this.running) return; level *= this.level; const c = this.ctx, t = Math.max(when, c.currentTime), g = c.createGain(), lp = c.createBiquadFilter(), o: OscillatorNode[] = []; lp.type = 'lowpass'; lp.Q.value = .4; lp.frequency.setValueAtTime(bright * .5, t); lp.frequency.linearRampToValueAtTime(bright, t + dur * .6); lp.frequency.linearRampToValueAtTime(bright * .45, t + dur + 1.2); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + dur * .45); g.gain.setValueAtTime(level, t + dur * .8); g.gain.linearRampToValueAtTime(0, t + dur + 1.3);
    midis.forEach((m, i) => { for (const [k, det] of [[0, -7], [1, 6]] as const) { const s = c.createOscillator(), p = c.createStereoPanner(), a = c.createGain(), vib = c.createOscillator(), vg = c.createGain(); s.type = 'sawtooth'; s.frequency.value = 440 * Math.pow(2, (m - 69) / 12); s.detune.value = det + (Math.random() - .5) * 3; vib.frequency.value = 4.4 + Math.random() * .9; vg.gain.value = 4 + Math.random() * 2; vib.connect(vg).connect(s.detune); p.pan.value = (k ? .5 : -.5) + (i / midis.length - .5) * .5; a.gain.value = .16 / Math.sqrt(midis.length); s.connect(a).connect(p).connect(lp); s.start(t); vib.start(t); s.stop(t + dur + 1.5); vib.stop(t + dur + 1.5); o.push(s, vib); } });
    lp.connect(g); g.connect(this.dry); g.connect(this.wet); this.pads.push({ g, o }); setTimeout(() => { this.pads = this.pads.filter(p => p.g !== g); }, (dur + 3 + t - c.currentTime) * 1000);
  }
  /** foley: a felted click, a steel tick, a low impact, air */
  fx(kind: 'click' | 'tick' | 'thud' | 'air' | 'turn', when = 0, level = 1) {
    if (!this.running) return; level *= this.level; const c = this.ctx, t = Math.max(when, c.currentTime), s = c.createBufferSource(), g = c.createGain(), f = c.createBiquadFilter(); s.buffer = this.noise; s.connect(f).connect(g); g.connect(this.dry); g.connect(this.wet); const env = (a: number, pk: number, d: number) => { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(pk * level, t + a); g.gain.exponentialRampToValueAtTime(1e-4, t + a + d); s.start(t, Math.random()); s.stop(t + a + d + .05); };
    if (kind === 'click') { f.type = 'bandpass'; f.frequency.value = 1500; f.Q.value = 1.1; env(.001, .16, .035); } else if (kind === 'tick') { f.type = 'bandpass'; f.frequency.value = 5200 + Math.random() * 1500; f.Q.value = 9; env(.001, .30, .05); } else if (kind === 'turn') { f.type = 'bandpass'; f.frequency.value = 2600; f.Q.value = 5; env(.01, .05, .07); }
    else if (kind === 'air') { f.type = 'bandpass'; f.Q.value = .7; f.frequency.setValueAtTime(180, t); f.frequency.exponentialRampToValueAtTime(1300, t + 1.1); f.frequency.exponentialRampToValueAtTime(220, t + 2.6); env(1.1, .10, 1.7); }
    else { f.type = 'lowpass'; f.frequency.value = 160; env(.004, 1.1, .5); const o = c.createOscillator(), og = c.createGain(); o.frequency.setValueAtTime(72, t); o.frequency.exponentialRampToValueAtTime(34, t + .5); og.gain.setValueAtTime(.55 * level, t); og.gain.exponentialRampToValueAtTime(1e-3, t + 1.3); o.connect(og); og.connect(this.dry); og.connect(this.wet); o.start(t); o.stop(t + 1.4); }
  }
}
