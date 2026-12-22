// OP56 pack: [magic u32][json length u32][json][meshopt streams]
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer';

export type Stream = { o: number; l: number; b?: number; lo?: number[]; hi?: number[]; e?: number; s?: number };
type MeshHead = { nv: number; ni: number; p: Stream; n: Stream; uv: Stream; i: Stream; uv1?: Stream; aux?: Stream; L?: [Stream, Stream][] };

export interface Pack<H> { head: H; names: string[]; geometry: (name: string) => THREE.BufferGeometry; light: (name: string, variant: number) => [THREE.BufferAttribute, THREE.BufferAttribute]; texels: (s: Stream, n: number) => Uint16Array }

/** when the last byte of any file came in (ms) */
export const net = { last: performance.now() };
/** the network gave up. Trying again may help, unlike with every other error */
export class NetError extends Error {}
const pause = (ms: number) => new Promise(r => setTimeout(r, ms)), online = () => new Promise<void>(r => navigator.onLine ? r() : addEventListener('online', () => r(), { once: true }));

/** Fetches a file whole. When the connection breaks it goes on from where it was. Files that the server compresses on the way start over: `onBytes` then hears a negative number */
export async function fetchBytes(url: string, onBytes?: (n: number) => void): Promise<ArrayBuffer> {
  let parts: Uint8Array[] = [], n = 0, tag = '', tries = 0; const over = () => { onBytes?.(-n); parts = []; n = 0; };
  for (;;) {
    const stop = new AbortController(), t0 = performance.now(), watch = setInterval(() => { if (performance.now() - Math.max(net.last, t0) > 20000) stop.abort(); }, 1000); let fatal = '';      // nothing at all for 20 seconds: this connection is dead. A file that only waits its turn is left in peace
    try {
      const r = await fetch(url, { signal: stop.signal, headers: n ? { Range: `bytes=${n}-`, 'If-Range': tag } : {} }); if (!r.ok || !r.body) { if (r.status >= 400 && r.status < 500 && r.status !== 408 && r.status !== 429) fatal = `${url}: HTTP ${r.status}`; throw new Error(`HTTP ${r.status}`); }
      if (n && r.status !== 206) over(); const e = r.headers.get('etag') ?? ''; tag = r.headers.get('content-encoding') || !e.startsWith('"') ? '' : e; const rd = r.body.getReader();
      for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; tries = 0; net.last = performance.now(); onBytes?.(value.length); }
      const out = new Uint8Array(n); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; } return out.buffer;
    } catch (e) { if (fatal) throw new Error(fatal); if (++tries > 6) throw new NetError(`${url}: ${e}`); if (n && !tag) over(); await online(); await pause(Math.min(8000, 250 * 2 ** tries)); }
    finally { clearInterval(watch); }
  }
}

export async function loadPack<H extends object>(url: string, onBytes?: (n: number) => void): Promise<Pack<H>> {
  await MeshoptDecoder.ready;
  const buf = await fetchBytes(url, onBytes), dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 0x3635504f) throw new Error(`${url}: not an OP56 pack`);
  const jl = dv.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, jl))) as H & { meshes: Record<string, MeshHead> };
  const base = 8 + jl, src = (s: Stream) => new Uint8Array(buf, base + s.o, s.l);
  const vtx = (s: Stream, nv: number, stride: number) => { const t = new Uint8Array(nv * stride); MeshoptDecoder.decodeVertexBuffer(t, nv, stride, src(s)); return t; };
  const mesh = (name: string) => { const m = head.meshes[name]; if (!m) throw new Error(`mesh ${name} missing from ${url}`); return m; };
  const uvOf = (s: Stream, nv: number) => { const q = new Uint16Array(vtx(s, nv, 4).buffer), mx = (1 << s.b!) - 1, lo = s.lo!, hi = s.hi!, u = new Float32Array(nv * 2); for (let i = 0; i < nv; i++) for (let j = 0; j < 2; j++) u[i * 2 + j] = lo[j] + (q[i * 2 + j] / mx) * (hi[j] - lo[j]); return new THREE.BufferAttribute(u, 2); };
  /** light is stored in eleven bits; widen it so the attribute normalises to 0..1 */
  const texels = (s: Stream, n: number) => { const q = new Uint16Array(vtx(s, n, 8).buffer); for (let i = 0; i < q.length; i++) q[i] = (q[i] << 5) | (q[i] >> 6); return q; };
  const geometry = (name: string) => {
    const m = mesh(name), g = new THREE.BufferGeometry(), nv = m.nv;
    { const q = new Uint16Array(vtx(m.p, nv, 8).buffer), k = m.p.e! / ((1 << m.p.b!) - 1), lo = m.p.lo!, p = new Float32Array(nv * 3); for (let i = 0; i < nv; i++) for (let j = 0; j < 3; j++) p[i * 3 + j] = lo[j] + q[i * 4 + j] * k; g.setAttribute('position', new THREE.BufferAttribute(p, 3)); }
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int16Array(vtx(m.n, nv, 8).buffer), 4), 3, 0, true)); g.setAttribute('uv', uvOf(m.uv, nv));
    if (m.uv1) g.setAttribute('uv1', new THREE.BufferAttribute(new Uint16Array(vtx(m.uv1, nv, 4).buffer), 2, true));
    if (m.aux) g.setAttribute('aux', new THREE.BufferAttribute(vtx(m.aux, nv, 4), 4));
    const ix = new Uint8Array(m.ni * 4); if (m.i.s) MeshoptDecoder.decodeIndexSequence(ix, m.ni, 4, src(m.i)); else MeshoptDecoder.decodeIndexBuffer(ix, m.ni, 4, src(m.i));
    const ia = new Uint32Array(ix.buffer); g.setIndex(new THREE.BufferAttribute(nv < 65536 ? new Uint16Array(ia) : ia, 1));
    return g;
  };
  const light = (name: string, v: number) => { const m = mesh(name), l = m.L?.[v]; if (!l) throw new Error(`no light for ${name} ${v}`); return l.map(s => new THREE.BufferAttribute(texels(s, m.nv), 4, true)) as [THREE.BufferAttribute, THREE.BufferAttribute]; };
  return { head, geometry, light, texels, names: Object.keys(head.meshes) };
}
