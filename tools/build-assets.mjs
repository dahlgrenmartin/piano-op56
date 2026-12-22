// Quantise + meshopt-compress geometry into two self-contained packs.
import { NodeIO } from '@gltf-transform/core';
import { MeshoptEncoder } from 'meshoptimizer';
import fs from 'node:fs';
await MeshoptEncoder.ready;
const OUT = process.env.ASSETS ?? 'public/assets';
const chunks = []; let off = 0;
const push = (u8, extra) => { const pad = (4 - (u8.length % 4)) % 4; chunks.push(Buffer.from(u8.buffer, u8.byteOffset, u8.length), Buffer.alloc(pad)); const r = { o: off, l: u8.length, ...extra }; off += u8.length + pad; return r; };
const light = s => { const q = new Uint16Array(s.length); for (let i = 0; i < s.length; i++) q[i] = Math.min(2047, Math.round(s[i] * 2047)); return new Uint8Array(q.buffer); };        // eleven bits, shifted up again on load
function encodeMesh(m, { posBits = 15, nrmBits = 13, reorder = true } = {}) {
  let idx = new Uint32Array(m.idx), nv = m.p.length / 3; const A = { p: [m.p, 3], n: [m.n, 3], uv: [m.uv, 2], ...(m.uv1 ? { uv1: [m.uv1, 2] } : {}), ...(m.aux ? { aux: [m.aux, 2] } : {}) }; (m.L ?? []).forEach(([a, b], k) => { A['a' + k] = [a, 4]; A['b' + k] = [b, 4]; });
  if (reorder) {
    const [remap, unique] = MeshoptEncoder.reorderMesh(idx, true, true);
    for (const k in A) { const [s, c] = A[k], d = new Float32Array(unique * c); for (let i = 0; i < nv; i++) if (remap[i] !== 0xffffffff) for (let j = 0; j < c; j++) d[remap[i] * c + j] = s[i * c + j]; A[k][0] = d; } nv = unique;
  }
  const out = { nv, ni: idx.length };
  const quant = (s, c, bits, lo, hi, stride) => { const q = new Uint16Array(nv * (stride / 2)), mx = (1 << bits) - 1; for (let i = 0; i < nv; i++) for (let j = 0; j < c; j++) q[i * (stride / 2) + j] = Math.round(((s[i * c + j] - lo[j]) / (hi[j] - lo[j] || 1)) * mx); return new Uint8Array(q.buffer); };
  const range = (s, c) => { const lo = Array(c).fill(1e9), hi = Array(c).fill(-1e9); for (let i = 0; i < nv; i++) for (let j = 0; j < c; j++) { const v = s[i * c + j]; if (v < lo[j]) lo[j] = v; if (v > hi[j]) hi[j] = v; } return [lo, hi]; };
  { const [lo, hi] = range(A.p[0], 3), e = Math.max(...hi.map((h, i) => h - lo[i])); const h2 = lo.map(l => l + e); out.p = push(MeshoptEncoder.encodeVertexBuffer(quant(A.p[0], 3, posBits, lo, h2, 8), nv, 8), { lo, e, b: posBits }); }
  { const s = A.n[0], q = new Int16Array(nv * 4), sh = 16 - nrmBits, mx = (1 << (nrmBits - 1)) - 1; for (let i = 0; i < nv; i++) for (let j = 0; j < 3; j++) q[i * 4 + j] = Math.round(Math.max(-1, Math.min(1, s[i * 3 + j])) * mx) << sh; out.n = push(MeshoptEncoder.encodeVertexBuffer(new Uint8Array(q.buffer), nv, 8), {}); }
  { const [lo, hi] = range(A.uv[0], 2), b = m.aux ? 16 : 14; out.uv = push(MeshoptEncoder.encodeVertexBuffer(quant(A.uv[0], 2, b, lo, hi, 4), nv, 4), { lo, hi, b }); }
  if (A.uv1) out.uv1 = push(MeshoptEncoder.encodeVertexBuffer(quant(A.uv1[0], 2, 16, [0, 0], [1, 1], 4), nv, 4), { lo: [0, 0], hi: [1, 1], b: 16 });
  if (A.aux) { const s = A.aux[0], q = new Uint8Array(nv * 4); for (let i = 0; i < nv; i++) { q[i * 4] = s[i * 2]; q[i * 4 + 1] = s[i * 2 + 1]; } out.aux = push(MeshoptEncoder.encodeVertexBuffer(q, nv, 4), {}); }
  if (m.L) out.L = m.L.map((_, k) => ['a', 'b'].map(c => push(MeshoptEncoder.encodeVertexBuffer(light(A[c + k][0]), nv, 8), {})));
  const ix = new Uint8Array(idx.buffer, idx.byteOffset, idx.byteLength); out.i = push(reorder ? MeshoptEncoder.encodeIndexBuffer(ix, idx.length, 4) : MeshoptEncoder.encodeIndexSequence(ix, idx.length, 4), { s: reorder ? 0 : 1 });
  return out;
}
/** a closed shell whose volume comes out negative was modelled inside out: turn it round */
function outward(m, name) {
  const { p, n, idx } = m; let v = 0; for (let t = 0; t < idx.length; t += 3) { const [a, b, c] = [idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3]; v += p[a] * (p[b + 1] * p[c + 2] - p[b + 2] * p[c + 1]) - p[a + 1] * (p[b] * p[c + 2] - p[b + 2] * p[c]) + p[a + 2] * (p[b] * p[c + 1] - p[b + 1] * p[c]); }
  if (v >= 0) return m; console.log('turned outward:', name); const i = Uint32Array.from(idx); for (let t = 0; t < i.length; t += 3) [i[t + 1], i[t + 2]] = [i[t + 2], i[t + 1]]; return { ...m, idx: i, n: n.map(x => -x) };
}
/** Lacquer is a mirror, and a mirror shows every hundredth of a degree. Outlines were rounded on the way here, so their normals jitter: relax each one
    towards the neighbours that face almost the same way (within `deg`), by no more than the size of the error (`cap`). Arrises and true flats are left alone,
    vertices split along a uv seam stay together. */
function polish(m, deg = 4, passes = 40, cap = 1.2) {
  const { p, n, idx } = m, nv = p.length / 3, at = new Map(), id = new Uint32Array(nv), G = [], cs = Math.cos(deg * Math.PI / 180);
  for (let i = 0; i < nv; i++) { const k = `${Math.round(p[i * 3] * 1e6)},${Math.round(p[i * 3 + 1] * 1e6)},${Math.round(p[i * 3 + 2] * 1e6)}`, l = at.get(k) ?? at.set(k, []).get(k); let g = l.find(q => { const j = G[q] * 3; return n[j] * n[i * 3] + n[j + 1] * n[i * 3 + 1] + n[j + 2] * n[i * 3 + 2] > .9995; }); if (g === undefined) { g = G.length; G.push(i); l.push(g); } id[i] = g; }
  let N = new Float64Array(G.length * 3); G.forEach((i, g) => { for (let j = 0; j < 3; j++) N[g * 3 + j] = n[i * 3 + j]; }); const E = new Map(), add = (a, b) => { if (a === b) return; const k = a < b ? a * G.length + b : b * G.length + a; if (!E.has(k)) { const i = G[a] * 3, j = G[b] * 3; E.set(k, [a, b, 1 / (.0005 + Math.hypot(p[i] - p[j], p[i + 1] - p[j + 1], p[i + 2] - p[j + 2]))]); } };
  for (let t = 0; t < idx.length; t += 3) { const [a, b, c] = [id[idx[t]], id[idx[t + 1]], id[idx[t + 2]]]; add(a, b); add(b, c); add(c, a); }
  const fa = new Float64Array(G.length), fd = new Float64Array(G.length); for (let t = 0; t < idx.length; t += 3) { const [a, b, c] = [idx[t] * 3, idx[t + 1] * 3, idx[t + 2] * 3], u = [0, 1, 2].map(j => p[b + j] - p[a + j]), v = [0, 1, 2].map(j => p[c + j] - p[a + j]), f = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...f); if (l < 1e-12) continue; for (const k of [0, 1, 2]) { const g = id[idx[t + k]], d = (f[0] * N[g * 3] + f[1] * N[g * 3 + 1] + f[2] * N[g * 3 + 2]) / l; fa[g] += l; fd[g] += l * Math.acos(Math.min(1, Math.abs(d))); } }
  const flat = Uint8Array.from(fa, (a, g) => (a > 0 && fd[g] / a < .04 * Math.PI / 180 ? 1 : 0)), ed = [...E.values()].filter(([a, b]) => N[a * 3] * N[b * 3] + N[a * 3 + 1] * N[b * 3 + 1] + N[a * 3 + 2] * N[b * 3 + 2] > cs); let worst = 0; const N0 = N.slice();
  for (let q = 0; q < passes; q++) { const S = new Float64Array(N.length), W = new Float64Array(G.length); for (const [a, b, w] of ed) { for (let j = 0; j < 3; j++) { S[a * 3 + j] += N[b * 3 + j] * w; S[b * 3 + j] += N[a * 3 + j] * w; } W[a] += w; W[b] += w; } for (let g = 0; g < G.length; g++) if (W[g] && !flat[g]) { const v = [0, 1, 2].map(j => N[g * 3 + j] * .5 + S[g * 3 + j] / W[g] * .5), l = Math.hypot(...v); for (let j = 0; j < 3; j++) N[g * 3 + j] = v[j] / l; } }
  for (let g = 0; g < G.length; g++) { const a = Math.acos(Math.min(1, N[g * 3] * N0[g * 3] + N[g * 3 + 1] * N0[g * 3 + 1] + N[g * 3 + 2] * N0[g * 3 + 2])) * 180 / Math.PI; worst = Math.max(worst, Math.min(a, cap)); if (a > cap) { const k = cap / a, v = [0, 1, 2].map(j => N0[g * 3 + j] * (1 - k) + N[g * 3 + j] * k), l = Math.hypot(...v); for (let j = 0; j < 3; j++) N[g * 3 + j] = v[j] / l; } } const out = new Float32Array(n.length); for (let i = 0; i < nv; i++) for (let j = 0; j < 3; j++) out[i * 3 + j] = N[id[i] * 3 + j]; return { m: { ...m, n: out }, worst };
}
function write(file, head) { const j = Buffer.from(JSON.stringify(head)), pad = (4 - (j.length % 4)) % 4, h = Buffer.alloc(8); h.writeUInt32LE(0x3635504f, 0); h.writeUInt32LE(j.length + pad, 4); fs.writeFileSync(file, Buffer.concat([h, j, Buffer.alloc(pad, 32), ...chunks])); console.log(file, (fs.statSync(file).size / 1048576).toFixed(2), 'MB'); chunks.length = 0; off = 0; }
// piano -------------------------------------------------------------------------------------------------------------
{
  const doc = await new NodeIO().read('.cache/geo/piano_raw.glb'), J = JSON.parse(fs.readFileSync('.cache/geo/piano.json', 'utf8')), L = JSON.parse(fs.readFileSync('.cache/geo/layout.json', 'utf8')), meshes = {}; let tris = 0;
  for (const node of doc.getRoot().listNodes()) {
    const nm = node.getName(), me = node.getMesh(); if (!me || !J.parts[nm]) continue; const pr = me.listPrimitives(); if (pr.length !== 1) throw new Error(nm + ' prims ' + pr.length); const g = k => pr[0].getAttribute(k).getArray(), part = J.parts[nm], mat = part.mat;
    let M = outward({ p: g('POSITION'), n: g('NORMAL'), uv: g('TEXCOORD_0'), uv1: g('TEXCOORD_1').map((v, i) => (i & 1 ? 1 - v : v)),                                    // glTF counts V from the top, the atlas from the bottom
      idx: pr[0].getIndices().getArray() }, nm);
    if (/lacquer/.test(mat)) { const q = polish(M); M = q.m; if (q.worst > .05) console.log('polished', nm, `up to ${q.worst.toFixed(2)}°`); if (process.env.DUMP === nm) fs.writeFileSync('.cache/polish.json', JSON.stringify({ p: [...M.p], n: [...M.n] })); }
    meshes[nm] = encodeMesh(M, { posBits: 16, nrmBits: /lacquer|brass|gold/.test(mat) ? 15 : 12, reorder: !part.headFaces }); tris += meshes[nm].ni / 3;
  }
  const layout = { KB: L.KB, ZS: L.ZS, STRIKE: L.STRIKE, WEB: L.WEB_TOP, ax: L.ax, wx: L.wx, black: L.black, names: L.names, angle: L.angle, breaks: L.breaks, sections: L.SECTIONS, lastDamper: L.LAST_DAMPER, strings: L.strings.map(s => ({ n: s.n, j: s.j, w: s.wound ? 1 : 0, r: s.r, rc: s.rc, L: +s.L.toFixed(1), k: +s.k.toFixed(4), pin: s.pin, f: s.f, h: s.h, b1: s.b1, b2: s.b2, hi: s.hitch })), occ: JSON.parse(fs.readFileSync('.cache/geo/occ.json', 'utf8')) };
  console.log(Object.keys(meshes).length, 'meshes', tris, 'tris'); write(`${OUT}/piano.pack`, { meshes, parts: J.parts, inst: J.inst, layout, rig: J.rig });
}
// hall --------------------------------------------------------------------------------------------------------------
{
  const M = JSON.parse(fs.readFileSync('.cache/geo/hall_raw.json', 'utf8')), b = fs.readFileSync('.cache/geo/hall_raw.bin'), at = (T, [o, n]) => new T(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + n * T.BYTES_PER_ELEMENT)), F = r => at(Float32Array, r), meshes = {};
  for (const m of M.meshes) meshes[m.name] = encodeMesh({ p: F(m.p), n: F(m.n), uv: F(m.uv), aux: at(Uint8Array, m.aux), idx: at(Uint32Array, m.idx), L: m.L.map(l => l.map(F)) }, { posBits: 16, nrmBits: 12 });
  const n = M.floor.n * M.floor.n, floor = { ...M.floor, data: M.floor.data.map(r => push(MeshoptEncoder.encodeVertexBuffer(light(F(r)), n, 8), {})) };
  write(`${OUT}/hall.pack`, { meshes, floor, maxL: M.maxL, items: M.items, lights: M.lights });
}
