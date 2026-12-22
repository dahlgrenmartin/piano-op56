// Textures arrive as AVIF layers and are assembled into WebGL2 texture arrays, so every material can reach every surface without running out of samplers.
import * as THREE from 'three';
import { fetchBytes } from './pack';

type On = ((n: number) => void) | undefined;
export interface Tex { g: THREE.DataArrayTexture; s: THREE.DataArrayTexture; w: THREE.DataArrayTexture; v: THREE.DataArrayTexture; c: THREE.DataArrayTexture; d: THREE.DataArrayTexture; p: THREE.DataArrayTexture; mask: THREE.Texture; plate: THREE.Texture; relief: THREE.DataTexture; skyGolden: THREE.Texture; skyEvening: THREE.Texture; studio: THREE.Texture; floorAO: THREE.Texture }

const bitmap = async (url: string, on: On, flip = true, size?: number) => createImageBitmap(new Blob([await fetchBytes(url, on)], { type: 'image/avif' }), { imageOrientation: flip ? 'flipY' : 'from-image', premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...(size ? { resizeWidth: size, resizeHeight: size, resizeQuality: 'high' as const } : {}) });
function pixels(b: ImageBitmap) { const c = new OffscreenCanvas(b.width, b.height), x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(b, 0, 0); const d = x.getImageData(0, 0, b.width, b.height).data; b.close(); return d; }

export async function texture(url: string, o: { srgb?: boolean; repeat?: boolean; flipY?: boolean; aniso?: number; mip?: boolean; rg?: boolean; size?: number } = {}, on?: On) {
  const t = new THREE.Texture(await bitmap(url, on, o.flipY !== false, o.size)); t.flipY = false; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.rg) t.format = THREE.RGFormat; if (o.repeat !== false) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = o.aniso ?? 8; t.generateMipmaps = o.mip !== false; t.minFilter = o.mip === false ? THREE.LinearFilter : THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t;
}
async function layers(base: string, key: string, n: number, size: number, srgb: boolean, on: On, aniso = 8) {
  const L = await Promise.all(Array.from({ length: n }, async (_, i) => pixels(await bitmap(`${base}tex/${key}${i}.avif`, on, true, size)))), D = new Uint8Array(size * size * 4 * n); L.forEach((l, i) => D.set(l, i * size * size * 4));
  const t = new THREE.DataArrayTexture(D, size, size, n); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = aniso; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
/** the light of the studio is needed first: the materials are prepared with it while the rest arrives */
export const loadStudio = (base: string, on?: On) => texture(`${base}tex/studio.avif`, { mip: false }, on);
/** `half` loads everything at half resolution for small screens and modest GPUs */
export async function loadTextures(base: string, half: boolean, light: Promise<THREE.Texture>, on?: On): Promise<Tex> {
  const k = half ? 2 : 1, B = 2048 / k, S = 1024 / k, one = (n: string, o: Parameters<typeof texture>[1] = {}) => texture(`${base}tex/${n}.avif`, o, on);
  const relief = async () => { const [a, b] = await Promise.all(['relief', 'relief_ao'].map(async n => pixels(await bitmap(`${base}tex/${n}.avif`, on, true, B)))), D = new Uint8Array(a.buffer.slice(0)); for (let i = 3; i < D.length; i += 4) D[i] = b[i - 3]; const t = new THREE.DataTexture(D, B, B); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.generateMipmaps = true; t.needsUpdate = true; return t; };
  const [g, s, w, v, c, d, p, mask, plate, rel, skyGolden, skyEvening, studio, floorAO] = await Promise.all([
    layers(base, 'g', 3, B, false, on), layers(base, 's', 10, S, false, on), layers(base, 'w', 3, B, true, on, 16), layers(base, 'v', 3, B, false, on, 16), layers(base, 'c', 12, S, true, on, 16), layers(base, 'd', 12, S, false, on), layers(base, 'p', 5, S, false, on),
    one('mask', { rg: true, ...(half ? { size: 2048 } : {}) }), one('plate', { repeat: false }), relief(), one('sky_golden', { mip: false }), one('sky_evening', { mip: false }), light, one('floor_ao', { flipY: false, repeat: false })]);
  return { g, s, w, v, c, d, p, mask, plate, relief: rel, skyGolden, skyEvening, studio, floorAO };
}
export function occlusion(buf: ArrayBuffer, n: [number, number, number]) {
  const t = new THREE.Data3DTexture(new Uint8Array(buf), n[0], n[1], n[2]); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
