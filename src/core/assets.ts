import * as THREE from 'three';
import { fetchBytes } from './pack';
import type { Tex } from './materials';

export async function texture(url: string, o: { srgb?: boolean; repeat?: boolean; flipY?: boolean; aniso?: number; mip?: boolean } = {}, onBytes?: (n: number) => void) {
  const b = await fetchBytes(url, onBytes), bm = await createImageBitmap(new Blob([b], { type: 'image/webp' }), { imageOrientation: o.flipY === false ? 'none' : 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const t = new THREE.Texture(bm); t.flipY = false; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.repeat !== false) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = o.aniso ?? 8; t.generateMipmaps = o.mip !== false; t.minFilter = o.mip === false ? THREE.LinearFilter : THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t;
}
const SRGB = new Set(['marble_white', 'marble_black', 'marble_grey', 'spruce', 'maple', 'walnut']);
export async function loadTextures(base: string, onBytes?: (n: number) => void): Promise<Tex> {
  const names = ['marble_white', 'marble_white_r', 'marble_black', 'marble_grey', 'spruce', 'spruce_h', 'felt_n', 'felt_h', 'cast_n', 'micro', 'streak', 'maple', 'maple_n', 'walnut'] as const;
  const t = await Promise.all(names.map(n => texture(`${base}tex/${n}.webp`, { srgb: SRGB.has(n) }, onBytes))); return Object.fromEntries(names.map((n, i) => [n, t[i]])) as Tex;
}
/** LDR + highlight pair -> half-float equirect -> prefiltered cube */
export async function loadEnv(r: THREE.WebGLRenderer, base: string, name: string, hi: number, onBytes?: (n: number) => void) {
  const [a, b] = await Promise.all([texture(`${base}${name}_lo.webp`, { mip: false }, onBytes), texture(`${base}${name}_hi.webp`, { mip: false }, onBytes)]);
  const rt = new THREE.WebGLRenderTarget(2048, 1024, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); rt.texture.wrapS = THREE.RepeatWrapping;
  const m = new THREE.ShaderMaterial({ uniforms: { a: { value: a }, b: { value: b }, k: { value: hi } }, depthTest: false, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: `varying vec2 v; uniform sampler2D a, b; uniform float k; void main(){ vec2 u = vec2(v.x + .25, v.y); vec3 l = pow(texture2D(a, u).rgb, vec3(2.2)), h = pow(texture2D(b, u).rgb, vec3(2.2)) * k; float w = smoothstep(.8, .97, max(l.r, max(l.g, l.b))); gl_FragColor = vec4(mix(l, max(h, l), w), 1.); }` });
  const s = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; s.add(q); r.setRenderTarget(rt); r.render(s, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); r.setRenderTarget(null); rt.texture.mapping = THREE.EquirectangularReflectionMapping;
  const g = new THREE.PMREMGenerator(r), out = g.fromEquirectangular(rt.texture); rt.dispose(); a.dispose(); b.dispose(); m.dispose(); g.dispose(); return out.texture;
}
export async function loadOcclusion(url: string, n: [number, number, number], onBytes?: (n: number) => void) {
  const t = new THREE.Data3DTexture(new Uint8Array(await fetchBytes(url, onBytes)), n[0], n[1], n[2]); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
