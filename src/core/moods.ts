import * as THREE from 'three';
import { U } from './glsl';
import { HU } from '../hall/Hall';
import type { Pipeline } from './pipeline';

/** Everything that defines a lighting state; states can be mixed freely. */
export interface Mood { day: number; sun: number; night: number; envD: number; envN: number; envGain: number; win: number; winN: number; key: [number, number, number]; keyI: number; fog: number; softA: number; softB: number; softCol: [number, number, number]; exposure: number; sat: number; contrast: number; vignette: number; bloom: number; floor: number; grain: number; tint: [number, number, number]; shadow: [number, number, number] }
export const MOODS: Record<'void' | 'day' | 'evening', Mood> = {
  void: { day: 0, sun: 0, night: 0, envD: .010, envN: .0, envGain: 1, win: 0, winN: 0, key: [.93, .97, 1], keyI: .0, fog: .0, softA: 26, softB: 12, softCol: [.93, .97, 1], exposure: 1, sat: .22, contrast: .55, vignette: .55, bloom: .07, floor: 0, grain: .05, tint: [.97, 1, 1.03], shadow: [.94, .99, 1.06] },
  day: { day: 1.35, sun: 3.2, night: 0, envD: 1.2, envN: 0, envGain: 1, win: 1, winN: 0, key: [1, .955, .87], keyI: 4.6, fog: 1.35, softA: 0, softB: 8, softCol: [1, .985, .96], exposure: 1.85, sat: .84, contrast: .46, vignette: .38, bloom: .075, floor: 1, grain: .032, tint: [1.0, 1.0, 1.0], shadow: [.97, .99, 1.04] },
  evening: { day: 0, sun: .55, night: 1.25, envD: 0, envN: 1.25, envGain: 1, win: 0, winN: 1.6, key: [1, .86, .68], keyI: 4.4, fog: 1.5, softA: 0, softB: 5, softCol: [1, .88, .72], exposure: 1.95, sat: .84, contrast: .42, vignette: .45, bloom: .08, floor: 1, grain: .035, tint: [1.0, .985, .97], shadow: [.95, .98, 1.08] },
};
const mixV = (a: number[], b: number[], t: number) => a.map((x, i) => x + (b[i] - x) * t) as [number, number, number];
export function mixMood(a: Mood, b: Mood, t: number): Mood { const o = {} as Record<string, unknown>; for (const k of Object.keys(a) as (keyof Mood)[]) { const x = a[k], y = b[k]; o[k] = Array.isArray(x) ? mixV(x, y as number[], t) : (x as number) + ((y as number) - (x as number)) * t; } return o as unknown as Mood; }
export class Lights {
  a = new THREE.RectAreaLight(0xffffff, 0, 1.6, .7); b = new THREE.RectAreaLight(0xffffff, 0, 1.5, 2.6); cur: Mood = { ...MOODS.day }; dirty = true;
  constructor(scene: THREE.Scene) { scene.add(this.a, this.b); this.a.position.set(-1.6, 2.4, -1.8); this.a.lookAt(0, .8, .6); this.b.position.set(5.2, 3.0, .2); this.b.lookAt(0, .9, .1); this.a.layers.enableAll(); this.b.layers.enableAll(); }
  apply(m: Mood, p: Pipeline) {
    this.cur = m; U.uHallW.value.set(m.day, m.sun, m.night); U.uEnvW.value.set(m.envD, m.envN, m.envGain); U.uKeyColor.value.setRGB(m.key[0] * m.keyI, m.key[1] * m.keyI, m.key[2] * m.keyI); HU.uWin.value.set(m.win, m.winN); HU.uFloorVis.value = m.floor; U.uFloorAmb.value.set(.215 * m.day + .021 * m.sun + .125 * m.night, .215 * m.day + .020 * m.sun + .098 * m.night, .215 * m.day + .017 * m.sun + .072 * m.night).multiplyScalar(m.floor);
    this.a.intensity = m.softA; this.b.intensity = m.softB; this.a.color.setRGB(...m.softCol); this.b.color.setRGB(...m.softCol); this.a.visible = this.b.visible = true; const L = p.look; L.exposure = m.exposure; L.sat = m.sat; L.contrast = m.contrast; L.vignette = m.vignette; L.bloom = m.bloom; L.grain = m.grain; L.fog = m.fog; L.tint.setRGB(...m.tint); L.shadowTint.setRGB(...m.shadow);
  }
}
