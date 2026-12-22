// Weighted orbit camera: drag, wheel, pinch, focus pulls, and eased moves between presets.
import * as THREE from 'three';
export interface Preset { p: [number, number, number]; q: [number, number, number]; fov: number }
const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt)), ez = (t: number) => t < .5 ? 16 * t ** 5 : 1 - Math.pow(-2 * t + 2, 5) / 2;
export class Rig {
  target = new THREE.Vector3(0, .85, 0); th = .66; ph = 1.24; r = 5.6; fov = 32; private g = { t: new THREE.Vector3(0, .85, 0), th: .66, ph: 1.24, r: 5.6, fov: 32 }; private mv: { a: Rig['snap'] extends () => infer R ? R : never; b: ReturnType<Rig['snap']>; t: number; d: number } | null = null; idle = 0; autoSpin = 0; minR = .14; maxR = 7.4; enabled = true; private ptr = new Map<number, [number, number]>(); private pinch = 0; vel = 0;
  onDown?: (e: PointerEvent) => boolean; onTap?: (e: PointerEvent) => void; private moved = 0;
  constructor(public cam: THREE.PerspectiveCamera, el: HTMLElement) {
    el.style.touchAction = 'none'; el.addEventListener('contextmenu', e => e.preventDefault());
    el.addEventListener('pointerdown', e => { this.idle = 0; this.moved = 0; if (this.onDown?.(e)) return; if (!this.enabled) return; el.setPointerCapture(e.pointerId); this.ptr.set(e.pointerId, [e.clientX, e.clientY]); if (this.ptr.size === 2) this.pinch = this.dist(); });
    el.addEventListener('pointermove', e => { const p = this.ptr.get(e.pointerId); if (!p || !this.enabled) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; this.moved += Math.abs(dx) + Math.abs(dy); this.idle = 0; if (this.moved > 3) this.mv = null; if (this.ptr.size === 2) { const d = this.dist(); this.zoom(Math.pow(this.pinch / d, 1.2)); this.pinch = d; this.pan(dx * .5, dy * .5); } else if (e.buttons & 6 || e.shiftKey) this.pan(dx, dy); else { this.g.th -= dx * .0042; this.g.ph = THREE.MathUtils.clamp(this.g.ph - dy * .0036, .12, 2.6); } });
    const up = (e: PointerEvent) => { if (this.ptr.delete(e.pointerId) && this.moved < 6 && e.type === 'pointerup') this.onTap?.(e); }; el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
    el.addEventListener('wheel', e => { e.preventDefault(); if (!this.enabled) return; this.idle = 0; this.mv = null; this.zoom(Math.exp(THREE.MathUtils.clamp(e.deltaY, -160, 160) * .0011)); }, { passive: false });
  }
  private dist() { const [a, b] = [...this.ptr.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; }
  zoom(k: number) { this.g.r = THREE.MathUtils.clamp(this.g.r * k, this.minR, this.maxR); }
  pan(dx: number, dy: number) { const s = this.g.r * Math.tan(THREE.MathUtils.degToRad(this.fov / 2)) * 2 / innerHeight, x = new THREE.Vector3().setFromMatrixColumn(this.cam.matrixWorld, 0), y = new THREE.Vector3().setFromMatrixColumn(this.cam.matrixWorld, 1); this.g.t.addScaledVector(x, -dx * s).addScaledVector(y, dy * s); this.g.t.x = THREE.MathUtils.clamp(this.g.t.x, -2.4, 2.4); this.g.t.z = THREE.MathUtils.clamp(this.g.t.z, -2.4, 2.8); this.g.t.y = THREE.MathUtils.clamp(this.g.t.y, .05, 5); }
  snap() { return { t: this.target.clone(), th: this.th, ph: this.ph, r: this.r, fov: this.fov }; }
  static of(p: Preset) { const q = new THREE.Vector3(...p.q), d = new THREE.Vector3(...p.p).sub(q), r = d.length(); return { t: q, th: Math.atan2(d.x, d.z), ph: Math.acos(d.y / r), r, fov: p.fov }; }
  /** adopt the current camera (after the film) */
  adopt(look: THREE.Vector3) { Object.assign(this.g, Rig.of({ p: this.cam.position.toArray(), q: look.toArray() as [number, number, number], fov: this.cam.fov })); this.jump(); }
  private jump() { this.target.copy(this.g.t); this.th = this.g.th; this.ph = this.g.ph; this.r = this.g.r; this.fov = this.g.fov; }
  go(p: Preset, d = 2.4) { const b = Rig.of(p), a = this.snap(); while (b.th - a.th > Math.PI) b.th -= Math.PI * 2; while (b.th - a.th < -Math.PI) b.th += Math.PI * 2; if (d <= 0) { Object.assign(this.g, b); this.jump(); this.mv = null; return; } this.mv = { a, b, t: 0, d }; }
  /** keep the viewpoint, pull focus to a point and move in */
  focus(p: THREE.Vector3, r: number, inside = false) { const a = this.snap(); this.mv = { a, b: { t: p.clone(), th: a.th, ph: inside ? Math.min(a.ph, .82) : a.ph, r, fov: Math.min(a.fov, 30) }, t: 0, d: 1.7 }; }
  get moving() { return !!this.mv; }
  update(dt: number) {
    this.idle += dt; if (this.mv) { const m = this.mv; m.t += dt; const k = ez(Math.min(1, m.t / m.d)); this.target.lerpVectors(m.a.t, m.b.t, k); this.th = m.a.th + (m.b.th - m.a.th) * k; this.ph = m.a.ph + (m.b.ph - m.a.ph) * k; this.r = Math.exp(Math.log(m.a.r) + (Math.log(m.b.r) - Math.log(m.a.r)) * k); this.fov = m.a.fov + (m.b.fov - m.a.fov) * k; Object.assign(this.g, { t: this.target.clone(), th: this.th, ph: this.ph, r: this.r, fov: this.fov }); if (m.t >= m.d) this.mv = null; }
    else { if (this.autoSpin && this.idle > 6 && this.ptr.size === 0) this.g.th += dt * this.autoSpin * Math.min(1, (this.idle - 6) / 4); const o = this.th; this.target.lerp(this.g.t, 1 - Math.exp(-7 * dt)); this.th = damp(this.th, this.g.th, 7, dt); this.ph = damp(this.ph, this.g.ph, 7, dt); this.r = Math.exp(damp(Math.log(this.r), Math.log(this.g.r), 7, dt)); this.fov = damp(this.fov, this.g.fov, 5, dt); this.vel = Math.abs(this.th - o); }
    const c = this.cam, s = Math.sin(this.ph); c.position.set(this.target.x + Math.sin(this.th) * s * this.r, this.target.y + Math.cos(this.ph) * this.r, this.target.z + Math.cos(this.th) * s * this.r); c.position.y = Math.max(c.position.y, .06); const rr = Math.hypot(c.position.x, c.position.z); const lim = 7.4 - .95 * THREE.MathUtils.smoothstep(-c.position.z, 4.5, 6.2) * THREE.MathUtils.smoothstep(2.6 - Math.abs(c.position.x), 0, 1.4); if (rr > lim) { c.position.x *= lim / rr; c.position.z *= lim / rr; } c.fov = this.fov; c.lookAt(this.target);
  }
}
