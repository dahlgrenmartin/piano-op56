// A slender seven-axis arm in white enamel: the hands that build the instrument in the film. Two-bone IK, modelled entirely from primitives.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { LAYER } from '../core/pipeline';

export type Tool = 'needle' | 'driver' | 'lever' | 'grip';
const Y = new THREE.Vector3(0, 1, 0), v = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const lathe = (p: [number, number][], seg = 40) => new THREE.LatheGeometry(p.map(([r, y]) => new THREE.Vector2(r, y)), seg);
/** rounded profile between radii along Y */
function shell(L: number, r0: number, r1: number, waist: number): THREE.BufferGeometry { const p: [number, number][] = [[0, 0], [r0 * .6, 0]], n = 40; for (let i = 0; i <= n; i++) { const u = i / n, cap = Math.min(1, Math.sqrt(1 - Math.pow(1 - Math.min(1, Math.min(u, 1 - u) / .055), 2))), r = r0 + (r1 - r0) * u - waist * Math.sin(Math.PI * Math.min(1, u * 1.08)) * .5; p.push([Math.max(r * (.62 + .38 * cap), 1e-4), u * L]); } p.push([r1 * .6, L], [0, L]); return lathe(p, 48); }
const cyl = (r: number, h: number, x = 0, y = 0, z = 0, ax: 'x' | 'y' | 'z' = 'y', r2 = r) => { const b = Math.min(r, h) * .12, g = lathe([[0, -h / 2], [r - b, -h / 2], [r, -h / 2 + b], [r2, h / 2 - b], [r2 - b, h / 2], [0, h / 2]], 36); if (ax === 'x') g.rotateZ(Math.PI / 2); if (ax === 'z') g.rotateX(Math.PI / 2); g.translate(x, y, z); return g; };

export class Arm {
  root = new THREE.Group(); private a = new THREE.Group(); private b = new THREE.Group(); private w = new THREE.Group(); private tool = new THREE.Group(); private L1 = .46; private L2 = .40; private LT = .115; tip = v(); dir = v(0, -1, 0); base = v(0, 1.8, 0); pole = v(1, 0, 0); spin = 0; private tools = new Map<Tool, THREE.Group>();
  constructor(mats: Map<string, THREE.MeshPhysicalMaterial>) {
    const W = mats.get('armWhite')!, D = mats.get('armDark')!, S = mats.get('armSteel')!, add = (g: THREE.Object3D, m: THREE.Material, ...geo: THREE.BufferGeometry[]) => { const q = new THREE.Mesh(mergeGeometries(geo.map(x => x.index ? x.toNonIndexed() : x)), m); q.frustumCulled = false; q.layers.enable(LAYER.SHADOW); q.layers.enable(LAYER.MIRROR); g.add(q); }; const { L1, L2 } = this;
    const ring = (r: number, y: number) => cyl(r, .0035, 0, y), bolts = (r: number, x: number, n = 6) => Array.from({ length: n }, (_, i) => cyl(.0021, .003, x, Math.cos(i / n * 6.283) * r, Math.sin(i / n * 6.283) * r, 'x'));
    // upper arm (origin at shoulder, +Y towards elbow)
    { const s = shell(L1 - .085, .036, .027, .012); s.translate(0, .045, 0); add(this.a, W, s); add(this.a, D, cyl(.041, .064, 0, 0, 0, 'x'), ring(.0335, .12), ring(.0285, L1 - .115), cyl(.0195, .05, 0, L1 - .03, 0)); add(this.a, S, cyl(.034, .070, 0, 0, 0, 'x'), cyl(.0035, L1 - .16, .029, L1 * .5, .017), cyl(.0024, L1 - .10, .029, L1 * .5 + .02, .017), ...bolts(.025, .0355), ...bolts(.025, -.0355)); }
    { const s = shell(L2 - .075, .0265, .0165, .010); s.translate(0, .036, 0); add(this.b, W, s); add(this.b, D, cyl(.0305, .054, 0, 0, 0, 'x'), ring(.0245, .085), ring(.0185, L2 - .09), cyl(.0125, .05, 0, L2 - .022, 0)); add(this.b, S, cyl(.025, .060, 0, 0, 0, 'x'), cyl(.0022, L2 - .13, -.0205, L2 * .48, -.010), cyl(.0022, L2 - .13, .0205, L2 * .48, -.010), ...bolts(.0185, .0305), ...bolts(.0185, -.0305)); }
    add(this.w, D, cyl(.0165, .034, 0, 0, 0, 'x')); add(this.w, S, cyl(.0125, .040, 0, 0, 0, 'x'), ...bolts(.0085, .0205, 5), ...bolts(.0085, -.0205, 5)); { const s = shell(.050, .0150, .0095, .002); s.translate(0, .010, 0); add(this.w, W, s); add(this.w, D, cyl(.0100, .007, 0, .062, 0)); }
    const mk = (k: Tool, f: (g: THREE.Group) => void) => { const g = new THREE.Group(); f(g); g.visible = false; this.tools.set(k, g); this.tool.add(g); }; const LT = this.LT;
    mk('needle', g => { add(g, S, cyl(.0045, .018, 0, .074, 0), cyl(.0026, .020, 0, .092, 0, 'y', .0008), cyl(.0007, .014, 0, LT - .007, 0)); add(g, D, cyl(.0052, .004, 0, .081, 0)); });
    mk('driver', g => { add(g, S, cyl(.0062, .024, 0, .078, 0), cyl(.0036, .024, 0, .100, 0)); const bl = new THREE.BoxGeometry(.0062, .006, .0011); bl.translate(0, LT - .003, 0); add(g, S, bl); add(g, D, cyl(.0068, .004, 0, .070, 0)); });
    mk('lever', g => { add(g, S, cyl(.0052, .018, 0, .074, 0), cyl(.0038, .016, 0, .087, 0), cyl(.0072, .024, 0, LT - .012, 0)); add(g, D, cyl(.0076, .003, 0, .092, 0)); });
    mk('grip', g => { for (const s of [-1, 1]) { const f = new THREE.CylinderGeometry(.0009, .0020, .046, 12); f.rotateZ(s * .06); f.translate(s * .0038, .090, 0); add(g, S, f); } add(g, D, cyl(.0070, .012, 0, .070, 0)); });
    this.root.add(this.a, this.b, this.w); this.w.add(this.tool); this.root.visible = false;
  }
  use(t: Tool) { for (const [k, g] of this.tools) g.visible = k === t; }
  private q = new THREE.Quaternion(); private m = new THREE.Matrix4();
  private aim(g: THREE.Object3D, from: THREE.Vector3, to: THREE.Vector3, side: THREE.Vector3) { const y = to.clone().sub(from).normalize(), x = side.clone().addScaledVector(y, -side.dot(y)).normalize(), z = x.clone().cross(y); g.position.copy(from); g.quaternion.setFromRotationMatrix(this.m.makeBasis(x, y, z)); }
  solve() {
    const W = this.tip.clone().addScaledVector(this.dir, -this.LT), d = W.clone().sub(this.base), D = Math.min(d.length(), (this.L1 + this.L2) * .9995), u = d.clone().normalize(); const B = D < d.length() - 1e-4 ? W.clone().addScaledVector(u, -D) : this.base.clone();
    const c = (this.L1 * this.L1 + D * D - this.L2 * this.L2) / (2 * this.L1 * D), s = Math.sqrt(Math.max(0, 1 - c * c)), pl = this.pole.clone().addScaledVector(u, -this.pole.dot(u)).normalize(), E = B.clone().addScaledVector(u, this.L1 * c).addScaledVector(pl, this.L1 * s), side = pl.clone().cross(u).normalize();
    this.aim(this.a, B, E, side); this.aim(this.b, E, W, side); this.aim(this.w, W, this.tip, side); this.tool.quaternion.copy(this.q.setFromAxisAngle(Y, this.spin));
  }
}
