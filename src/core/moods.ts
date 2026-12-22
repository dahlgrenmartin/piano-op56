import * as THREE from 'three';
import { U } from './glsl';
import { AIM, HU, LANTERN } from '../hall/Hall';
import type { Pipeline } from './pipeline';
import type { EnvId, Probes } from './probe';

export type KeyId = 'none' | 'sun' | 'lantern';
/** Everything that defines a lighting state; states can be mixed freely. `hall` weighs the two light bakes, `env` the three captures (studio, afternoon, evening). */
export interface Mood { hall: [number, number]; env: [number, number, number]; envGain: number; key: KeyId; keyI: number; lamps: number; fog: number; softA: number; softB: number; softCol: [number, number, number]; exposure: number; /** how far the iris follows the light meter */ meter: number; sat: number; contrast: number; vignette: number; bloom: number; floor: number; grain: number; tint: [number, number, number]; shadow: [number, number, number] }
/** The bakes are in physical proportion to the sun (80) and the chandelier (2600 W); these bring them to screen range.
    The afternoon's bounce is printed a stop up against the sun, the way a film crew would fill it. */
export const GOLD = .24, EVE = .62, SUNK = 13, LAMPK = 8;
/** towards the sun in the afternoon hall: 23 degrees above the garden, behind the tail of the instrument */
export const SUN = new THREE.Vector3(.4463, .3907, -.8051).normalize();
export const MOODS: Record<'void' | 'day' | 'evening', Mood> = {
  void: { hall: [0, 0], env: [.62, 0, 0], envGain: 1, key: 'none', keyI: 0, lamps: 0, fog: 0, softA: 9, softB: 6, softCol: [1, .955, .90], exposure: 1.25, meter: .12, sat: .84, contrast: .34, vignette: .50, bloom: .07, floor: 0, grain: .020, tint: [1, .995, .985], shadow: [.98, .99, 1.03] },
  day: { hall: [GOLD, 0], env: [0, 1, 0], envGain: 1.35, key: 'sun', keyI: 1, lamps: 0, fog: 1, softA: 0, softB: 2.8, softCol: [1, .95, .86], exposure: 2.55, meter: .55, sat: .95, contrast: .26, vignette: .26, bloom: .085, floor: 1, grain: .014, tint: [1, 1, 1], shadow: [1.03, .99, .95] },
  evening: { hall: [0, EVE], env: [0, 0, 1], envGain: 1.7, key: 'lantern', keyI: 1, lamps: 1, fog: 1, softA: 0, softB: 1.5, softCol: [1, .82, .60], exposure: 2.3, meter: .45, sat: .93, contrast: .40, vignette: .40, bloom: .115, floor: 1, grain: .016, tint: [1, .985, .965], shadow: [1.0, .985, 1.0] },
};
const mixV = (a: number[], b: number[], t: number) => a.map((x, i) => x + (b[i] - x) * t);
export function mixMood(a: Mood, b: Mood, t: number): Mood {
  const o = {} as Record<string, unknown>; for (const k of Object.keys(a) as (keyof Mood)[]) { const x = a[k], y = b[k]; o[k] = Array.isArray(x) ? mixV(x, y as number[], t) : typeof x === 'number' ? x + ((y as number) - x) * t : x; }
  const m = o as unknown as Mood; if (a.key !== b.key) { const first = a.key === 'none' ? false : b.key === 'none' ? true : t < .5; m.key = first ? a.key : b.key; m.keyI = first ? a.keyI * Math.max(0, 1 - (b.key === 'none' ? t : t * 2)) : b.keyI * Math.max(0, a.key === 'none' ? t : t * 2 - 1); } return m;
}
const ENV: EnvId[] = ['studio', 'golden', 'evening'];
export class Lights {
  a = new THREE.RectAreaLight(0xffffff, 0, 1.6, .7); b = new THREE.RectAreaLight(0xffffff, 0, 1.5, 2.6); cur: Mood = { ...MOODS.day }; probes: Probes | null = null; /** the black stage one can walk round has its own ring of strip lights; the film's macro shots keep the plain studio */ stage = false; private key: KeyId | '' = ''; private lift = -1; private lamps: { p: THREE.Vector3; w: number }[] = [];
  constructor(scene: THREE.Scene, lights: { id: string; pos: [number, number, number]; w: number }[]) {
    scene.add(this.a, this.b); this.home(); this.a.layers.enableAll(); this.b.layers.enableAll(); const c = new THREE.Vector3(); let w = 0; for (const l of lights) { const p = new THREE.Vector3(l.pos[0], l.pos[2], -l.pos[1]); if (/bulb/.test(l.id)) { c.addScaledVector(p, l.w); w += l.w; } else this.lamps.push({ p, w: l.w / 12.566 }); } this.lamps.unshift({ p: c.multiplyScalar(1 / w), w: w / 12.566 });
  }
  /** The two softboxes of the black stage. In the hall the second one becomes a bounce card carried round beside the camera,
      so the side of the case one looks at never falls to plain black; `m.env[0]` says how much of the stage is standing. */
  home(m: Mood = MOODS.void, cam?: THREE.Vector3) {
    this.a.width = 3; this.a.height = 1.6; this.a.position.set(-3.2, 4.6, -2.6); this.a.lookAt(0, 1, .3); const k = cam ? Math.min(1, m.env[0] / .4) : 1, z = (cam ? Math.atan2(cam.x, cam.z) : 0) - .42;
    this.b.width = 4.4 + (1.5 - 4.4) * k; this.b.height = 2.4 + (2.6 - 2.4) * k; this.b.position.set(Math.sin(z) * 5.8, 3.4, Math.cos(z) * 5.8).lerp(new THREE.Vector3(5.2, 3, .2), k); this.b.lookAt(0, .7 + .2 * k, .4 - .3 * k);
  }
  /** `lift`: how high the parts hang (0..1), widens the shadow map */
  apply(m: Mood, p: Pipeline, lift = 0) {
    this.cur = m; p.room = Math.min(1, m.hall[0] / GOLD + m.hall[1] / EVE); U.uHallW.value.set(m.hall[0], m.hall[1]); const e = m.env.map((w, i) => ({ w, id: i ? ENV[i] : this.stage ? 'stage' as const : ENV[0] })).sort((x, y) => y.w - x.w), E = this.probes?.env; if (E) { U.uEnvA.value = E[e[0].id] ?? null; U.uEnvB.value = E[e[1].id] ?? E[e[0].id] ?? null; } U.uEnvW.value.x = e[0].w; U.uEnvW.value.y = e[1].w; { const s = 1 - .80 * Math.min(1, (m.env[1] + m.env[2]) * 1.8), f = (i: number) => e[i].w * (e[i].id === 'studio' || e[i].id === 'stage' ? s : 1); U.uEnvP.value.set(f(0), f(1)); } U.uEnvW.value.z = m.envGain; U.uEnvW.value.w = 1 + .25 * m.hall[0] / GOLD + .75 * m.hall[1] / EVE;
    const q = Math.round(lift * 4) / 4; if (m.key !== this.key || q !== this.lift) { this.key = m.key; this.lift = q; if (m.key === 'sun') { const t = new THREE.Vector3(0, .85 + 1.3 * q, -.05); p.setKey(t.clone().addScaledVector(SUN, 45), t, 2.35 + 1.5 * q, .72, 36, 62); } else if (m.key === 'lantern') { const t = AIM.clone().setY(AIM.y + 1.5 * q); p.setKey(LANTERN, t, 3.6 + q, .42, 4, 20, 2.0 + q, 3.5 + q); } U.uKeyFall.value = m.key === 'lantern' ? LANTERN.lengthSq() : 0; U.uSunK.value.x = m.key === 'sun' ? 1 : 0; }
    if (m.key === 'sun') U.uKeyColor.value.setRGB(1, .72, .42).multiplyScalar(SUNK * m.keyI); else if (m.key === 'lantern') U.uKeyColor.value.setRGB(1, .83, .62).multiplyScalar(LAMPK * m.keyI); else U.uKeyColor.value.setRGB(0, 0, 0);
    HU.uFloorVis.value = m.floor; HU.uLamp.value = m.lamps; HU.uSkyW.value.set(m.hall[0] / GOLD, m.hall[1] / EVE); p.glowC.value.setRGB(1, .64, .34).multiplyScalar(EVE * m.lamps); this.lamps.slice(0, 9).forEach((l, i) => p.glow.value[i].set(l.p.x, l.p.y, l.p.z, l.w));
    this.a.intensity = m.softA; this.b.intensity = m.softB; { const k = Math.min(1, m.env[0] / .4), h = Math.min(1, (m.env[1] + m.env[2]) * 1.8); U.uCard.value = .30 + .70 * k; U.uCardP.value = 1 - h * (1 - .30 * (1 - .65 * k)); } U.uFill.value.set(this.b.position.x, this.b.position.y, this.b.position.z, m.softB * this.b.width * this.b.height); this.a.color.setRGB(...m.softCol); this.b.color.setRGB(...m.softCol); const L = p.look; L.exposure = m.exposure; L.meter = m.meter; L.sat = m.sat; L.contrast = m.contrast; L.vignette = m.vignette; L.bloom = m.bloom; L.grain = m.grain; L.fog = m.fog; L.tint.setRGB(...m.tint); L.shadowTint.setRGB(...m.shadow);
  }
}
