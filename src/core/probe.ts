// Image based light. Three environments: a photographic studio for the black stage, and the hall itself, photographed from where the piano stands
// in afternoon and in evening light, prefiltered, so lacquer mirrors the very windows, columns and carpet that surround it.
// A last, small one sits just above the strings: whatever the case hides from the hall reflects gilded iron, felt and maple instead of nothing.
import * as THREE from 'three';
import { U } from './glsl';
import { LAYER } from './pipeline';
import { HU } from '../hall/Hall';

export type EnvId = 'studio' | 'stage' | 'golden' | 'evening';
const CUBE = { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true };
export class Probes {
  env = {} as Record<EnvId, THREE.Texture>; private genHall: THREE.PMREMGenerator; private genCase: THREE.PMREMGenerator; private room: THREE.WebGLCubeRenderTarget; private near = new THREE.WebGLCubeRenderTarget(256, CUBE); private out: Partial<Record<EnvId | 'case', THREE.WebGLCubeRenderTarget>> = {}; private fill = new THREE.Color(0, 0, 0); private black = new THREE.WebGLCubeRenderTarget(4, { ...CUBE, depthBuffer: false });
  constructor(private r: THREE.WebGLRenderer, private scene: THREE.Scene, size = 512) { this.genHall = new THREE.PMREMGenerator(r); this.genCase = new THREE.PMREMGenerator(r); this.room = new THREE.WebGLCubeRenderTarget(size, CUBE); U.uEnvA.value = U.uEnvB.value = U.uEnvL.value = HU.uEnvG.value = HU.uEnvE.value = this.black.texture; }
  private filter(gen: THREE.PMREMGenerator, id: EnvId | 'case', src: THREE.WebGLCubeRenderTarget) { const t = gen.fromCubemap(src.texture, (this.out[id] ?? null) as never) as unknown as THREE.WebGLCubeRenderTarget; this.out[id] = t; const lod = t.texture.mipmaps!.length - 1; if (id === 'case') U.uEnvLod.value.y = lod; else U.uEnvLod.value.x = lod; return t.texture; }
  private shoot(rt: THREE.WebGLCubeRenderTarget, at: THREE.Vector3, layer: number, near: number, far: number, bg: THREE.Color) {
    const c = new THREE.CubeCamera(near, far, rt); c.layers.set(layer); c.children.forEach(k => k.layers.set(layer)); c.position.copy(at); c.updateMatrixWorld(true); const lid = U.uLidP.value.w, tl = U.tLid.value; U.uMirror.value = 3; U.uLidP.value.w = -99; U.tLid.value = null; this.r.setClearColor(bg, 1); c.update(this.r, this.scene); this.r.setClearColor(0, 1); U.uMirror.value = 0; U.uLidP.value.w = lid; U.tLid.value = tl; this.r.setRenderTarget(null);
  }
  /** a real softbox set for the black stage, straight from an HDRI, turned so the white cyclorama stands on the bass side and draws a long gradient over the lacquer.
      Its pale floor and grey flats are hung with black cloth: left as they were, they lay on everything polished as one even grey veil */
  studio(map: THREE.Texture, ceiling: number) {
    const u = { t: { value: map }, k: { value: ceiling }, stage: { value: 0 } }, m = new THREE.ShaderMaterial({ uniforms: u, depthTest: false, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: /* glsl */`varying vec2 v; uniform sampler2D t; uniform float k, stage;
      float strip(vec2 d, float az, float w, float lo, float hi){ float x = abs(mod(d.x - az + 540., 360.) - 180.); return smoothstep(w, w * .72, x) * smoothstep(lo, lo + 5., d.y) * smoothstep(hi, hi - 3., d.y) * mix(.30, 1., smoothstep(lo, hi, d.y)); }
      void main(){ vec3 c = pow(texture2D(t, vec2(v.x + .27, v.y)).rgb, vec3(2.6)) * k; float l = dot(c, vec3(.2126, .7152, .0722)); c *= mix(.22, 1., smoothstep(.15, 1.15, l)) * mix(.05, 1., smoothstep(.31, .54, v.y));
        // the stage one walks round: tall strip lights in a ring, so that some edge of the case always carries a clean line, a long bank overhead for everything that lies flat, and a graded scrim before the keyboard for the desk and the fallboard
        if (stage > .5) { vec2 d = (v - .5) * vec2(360., 180.); c = c * .55 + vec3(1., .965, .92) * (strip(d, -49., 1.7, -9., 60.) * 15. + strip(d, -68., 1.0, -9., 54.) * 9. + strip(d, -98., 1.1, -9., 54.) * 10. + strip(d, -141., 1.7, -9., 60.) * 14. + strip(d, 169., 1.5, -9., 60.) * 13. + strip(d, 126., 1.6, -9., 52.) * 12. + strip(d, 38., 1.3, -9., 44.) * 8.) + vec3(.92, .96, 1.) * 1.7 * smoothstep(60., 78., d.y) + vec3(1., .97, .93) * 1.25 * smoothstep(40., 8., abs(d.x - 90.)) * smoothstep(2., 34., d.y) * smoothstep(66., 38., d.y); }
        gl_FragColor = vec4(c, 1.); }` });
    const s = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m), gen = new THREE.PMREMGenerator(this.r); q.frustumCulled = false; s.add(q);
    for (const id of ['studio', 'stage'] as const) {
      const rt = new THREE.WebGLRenderTarget(2048, 1024, { type: THREE.HalfFloatType, depthBuffer: false }); u.stage.value = id === 'stage' ? 1 : 0; this.r.setRenderTarget(rt); this.r.render(s, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); this.r.setRenderTarget(null); rt.texture.mapping = THREE.EquirectangularReflectionMapping;
      const t = gen.fromEquirectangular(rt.texture) as unknown as THREE.WebGLCubeRenderTarget; this.out[id] = t; this.env[id] = t.texture; U.uEnvLod.value.x = t.texture.mipmaps!.length - 1; rt.dispose();
    }
    gen.dispose(); m.dispose(); q.geometry.dispose();
  }
  /** photograph the hall in the light that is on now. In the second exposure the gilding reflects the first */
  hall(id: 'golden' | 'evening', passes = 2) { const u = id === 'golden' ? HU.uEnvG : HU.uEnvE; u.value = this.black.texture; for (let i = 0; i < passes; i++) { this.shoot(this.room, new THREE.Vector3(0, 1.3, 0), LAYER.PROBE, .1, 90, new THREE.Color(0, 0, 0)); this.env[id] = this.filter(this.genHall, id, this.room); u.value = this.env[id]; } }
  /** the same from inside the open case. Rays that slip past the parts find the mean tone of the interior */
  case(tone: THREE.Color, passes = 1) { for (let i = 0; i < passes; i++) { this.fill.copy(tone); this.shoot(this.near, U.uLP.value, LAYER.CASE, .012, 6, this.fill); U.uEnvL.value = this.filter(this.genCase, 'case', this.near); } }
}
