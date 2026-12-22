// Quantise + meshopt-compress geometry into two self-contained packs.
import { NodeIO } from '@gltf-transform/core';
import { MeshoptEncoder } from 'meshoptimizer';
import fs from 'node:fs';
await MeshoptEncoder.ready;
const chunks = []; let off = 0;
const push = (u8, extra) => { const pad = (4 - (u8.length % 4)) % 4; chunks.push(Buffer.from(u8.buffer, u8.byteOffset, u8.length), Buffer.alloc(pad)); const r = { o: off, l: u8.length, ...extra }; off += u8.length + pad; return r; };
function encodeMesh(m, { posBits = 15, nrmBits = 13, reorder = true } = {}) {
  let idx = new Uint32Array(m.idx), nv = m.p.length / 3; const A = { p: [m.p, 3], n: [m.n, 3], uv: [m.uv, 2], ...(m.l0 ? { l0: [m.l0, 4], l1: [m.l1, 4] } : {}) };
  if (reorder) {
    const [remap, unique] = MeshoptEncoder.reorderMesh(idx, true, true);
    for (const k in A) { const [s, c] = A[k], d = new Float32Array(unique * c); for (let i = 0; i < nv; i++) if (remap[i] !== 0xffffffff) for (let j = 0; j < c; j++) d[remap[i] * c + j] = s[i * c + j]; A[k][0] = d; } nv = unique;
  }
  const out = { nv, ni: idx.length };
  const quant = (s, c, bits, lo, hi, stride) => { const q = new Uint16Array(nv * (stride / 2)), mx = (1 << bits) - 1; for (let i = 0; i < nv; i++) for (let j = 0; j < c; j++) q[i * (stride / 2) + j] = Math.round(((s[i * c + j] - lo[j]) / (hi[j] - lo[j] || 1)) * mx); return new Uint8Array(q.buffer); };
  const range = (s, c) => { const lo = Array(c).fill(1e9), hi = Array(c).fill(-1e9); for (let i = 0; i < nv; i++) for (let j = 0; j < c; j++) { const v = s[i * c + j]; if (v < lo[j]) lo[j] = v; if (v > hi[j]) hi[j] = v; } return [lo, hi]; };
  { const [lo, hi] = range(A.p[0], 3), e = Math.max(...hi.map((h, i) => h - lo[i])); const h2 = lo.map(l => l + e); out.p = push(MeshoptEncoder.encodeVertexBuffer(quant(A.p[0], 3, posBits, lo, h2, 8), nv, 8), { lo, e, b: posBits }); }
  { const s = A.n[0], q = new Int16Array(nv * 4), sh = 16 - nrmBits, mx = (1 << (nrmBits - 1)) - 1; for (let i = 0; i < nv; i++) for (let j = 0; j < 3; j++) q[i * 4 + j] = Math.round(Math.max(-1, Math.min(1, s[i * 3 + j])) * mx) << sh; out.n = push(MeshoptEncoder.encodeVertexBuffer(new Uint8Array(q.buffer), nv, 8), {}); }
  { const [lo, hi] = range(A.uv[0], 2); out.uv = push(MeshoptEncoder.encodeVertexBuffer(quant(A.uv[0], 2, 14, lo, hi, 4), nv, 4), { lo, hi, b: 14 }); }
  for (const k of ['l0', 'l1']) if (A[k]) { const s = A[k][0], q = new Uint16Array(nv * 4); for (let i = 0; i < nv * 4; i++) q[i] = Math.min(1023, Math.round(s[i] * 1023)) << 6; out[k] = push(MeshoptEncoder.encodeVertexBuffer(new Uint8Array(q.buffer), nv, 8), {}); }
  const ix = new Uint8Array(idx.buffer, idx.byteOffset, idx.byteLength); out.i = push(reorder ? MeshoptEncoder.encodeIndexBuffer(ix, idx.length, 4) : MeshoptEncoder.encodeIndexSequence(ix, idx.length, 4), { s: reorder ? 0 : 1 });
  return out;
}
function write(file, head) { const j = Buffer.from(JSON.stringify(head)), pad = (4 - (j.length % 4)) % 4, h = Buffer.alloc(8); h.writeUInt32LE(0x3635504f, 0); h.writeUInt32LE(j.length + pad, 4); fs.writeFileSync(file, Buffer.concat([h, j, Buffer.alloc(pad, 32), ...chunks])); console.log(file, (fs.statSync(file).size / 1048576).toFixed(2), 'MB'); chunks.length = 0; off = 0; }
// piano -------------------------------------------------------------------------------------------------------------
{
  const doc = await new NodeIO().read('.cache/geo/piano_raw.glb'), J = JSON.parse(fs.readFileSync('.cache/geo/piano.json', 'utf8')), L = JSON.parse(fs.readFileSync('.cache/geo/layout.json', 'utf8')), meshes = {}; let tris = 0;
  for (const node of doc.getRoot().listNodes()) {
    const nm = node.getName(), me = node.getMesh(); if (!me || !J.parts[nm]) continue; const pr = me.listPrimitives(); if (pr.length !== 1) throw new Error(nm + ' prims ' + pr.length); const g = k => pr[0].getAttribute(k).getArray(), part = J.parts[nm], mat = part.mat;
    meshes[nm] = encodeMesh({ p: g('POSITION'), n: g('NORMAL'), uv: g('TEXCOORD_0'), idx: pr[0].getIndices().getArray() }, { posBits: 16, nrmBits: /lacquer|brass|gold/.test(mat) ? 15 : 12, reorder: !part.headFaces }); tris += meshes[nm].ni / 3;
  }
  const layout = { KB: L.KB, ZS: L.ZS, STRIKE: L.STRIKE, WEB: L.WEB_TOP, ax: L.ax, wx: L.wx, black: L.black, names: L.names, angle: L.angle, breaks: L.breaks, sections: L.SECTIONS, lastDamper: L.LAST_DAMPER, strings: L.strings.map(s => ({ n: s.n, j: s.j, w: s.wound ? 1 : 0, r: s.r, rc: s.rc, L: +s.L.toFixed(1), k: +s.k.toFixed(4), pin: s.pin, f: s.f, h: s.h, b1: s.b1, b2: s.b2, hi: s.hitch })), occ: JSON.parse(fs.readFileSync('.cache/geo/occ.json', 'utf8')) };
  console.log(Object.keys(meshes).length, 'meshes', tris, 'tris'); write('public/assets/piano.pack', { meshes, parts: J.parts, inst: J.inst, layout });
}
// hall --------------------------------------------------------------------------------------------------------------
{
  const M = JSON.parse(fs.readFileSync('.cache/geo/hall_raw.json', 'utf8')), b = fs.readFileSync('.cache/geo/hall_raw.bin'), F = ([o, n]) => new Float32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + n * 4)), U = ([o, n]) => new Uint32Array(b.buffer.slice(b.byteOffset + o, b.byteOffset + o + n * 4)), meshes = {};
  for (const m of M.meshes) meshes[m.name] = encodeMesh({ p: F(m.p), n: F(m.n), uv: F(m.uv), l0: F(m.l0), l1: F(m.l1), idx: U(m.idx) }, { posBits: 15, nrmBits: 10 });
  const { meshes: _, ...rest } = M; write('public/assets/hall.pack', { meshes, ...rest });
}
