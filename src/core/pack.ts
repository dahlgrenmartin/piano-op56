// OP56 pack: [magic u32][json length u32][json][meshopt streams]
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer';

type Stream = { o: number; l: number; b?: number; lo?: number[]; hi?: number[]; e?: number; s?: number };
type MeshHead = { nv: number; ni: number; p: Stream; n: Stream; uv: Stream; i: Stream; l0?: Stream; l1?: Stream };

export interface Pack<H> { head: H; geometry: (name: string) => THREE.BufferGeometry; names: string[] }

export async function fetchBytes(url: string, onBytes?: (n: number) => void): Promise<ArrayBuffer> {
  const r = await fetch(url);
  if (!r.ok || !r.body) throw new Error(`${url}: HTTP ${r.status}`);
  const rd = r.body.getReader(), parts: Uint8Array[] = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onBytes?.(value.length); }
  const out = new Uint8Array(n); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; }
  return out.buffer;
}

export async function loadPack<H extends object>(url: string, onBytes?: (n: number) => void): Promise<Pack<H>> {
  await MeshoptDecoder.ready;
  const buf = await fetchBytes(url, onBytes), dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 0x3635504f) throw new Error(`${url}: not an OP56 pack`);
  const jl = dv.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, jl))) as H & { meshes: Record<string, MeshHead> };
  const base = 8 + jl, src = (s: Stream) => new Uint8Array(buf, base + s.o, s.l);
  const vtx = (s: Stream, nv: number, stride: number) => { const t = new Uint8Array(nv * stride); MeshoptDecoder.decodeVertexBuffer(t, nv, stride, src(s)); return t; };
  const geometry = (name: string) => {
    const m = head.meshes[name]; if (!m) throw new Error(`mesh ${name} missing from ${url}`);
    const g = new THREE.BufferGeometry(), nv = m.nv;
    { const q = new Uint16Array(vtx(m.p, nv, 8).buffer), k = m.p.e! / ((1 << m.p.b!) - 1), lo = m.p.lo!, p = new Float32Array(nv * 3); for (let i = 0; i < nv; i++) for (let j = 0; j < 3; j++) p[i * 3 + j] = lo[j] + q[i * 4 + j] * k; g.setAttribute('position', new THREE.BufferAttribute(p, 3)); }
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int16Array(vtx(m.n, nv, 8).buffer), 4), 3, 0, true));
    { const q = new Uint16Array(vtx(m.uv, nv, 4).buffer), mx = (1 << m.uv.b!) - 1, lo = m.uv.lo!, hi = m.uv.hi!, u = new Float32Array(nv * 2); for (let i = 0; i < nv; i++) for (let j = 0; j < 2; j++) u[i * 2 + j] = lo[j] + (q[i * 2 + j] / mx) * (hi[j] - lo[j]); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); }
    if (m.l0 && m.l1) { g.setAttribute('l0', new THREE.BufferAttribute(new Uint16Array(vtx(m.l0, nv, 8).buffer), 4, true)); g.setAttribute('l1', new THREE.BufferAttribute(new Uint16Array(vtx(m.l1, nv, 8).buffer), 4, true)); }
    const ix = new Uint8Array(m.ni * 4); if (m.i.s) MeshoptDecoder.decodeIndexSequence(ix, m.ni, 4, src(m.i)); else MeshoptDecoder.decodeIndexBuffer(ix, m.ni, 4, src(m.i));
    const ia = new Uint32Array(ix.buffer); g.setIndex(new THREE.BufferAttribute(nv < 65536 ? new Uint16Array(ia) : ia, 1));
    return g;
  };
  return { head, geometry, names: Object.keys(head.meshes) };
}
