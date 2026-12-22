"""Minimal SMF reader -> compact score JSON [[t_ms, midi, dur_ms, vel], ...] with a little human phrasing."""
import struct, sys, json, math, random
def read(p):
    d = open(p, 'rb').read(); n, div = struct.unpack('>HH', d[10:14]); i = 14; ev = []
    for tr in range(n):
        assert d[i:i + 4] == b'MTrk'; L = struct.unpack('>I', d[i + 4:i + 8])[0]; j = i + 8; end = j + L; t = 0; st = 0
        def var(j):
            v = 0
            while True:
                b = d[j]; j += 1; v = v << 7 | b & 127
                if not b & 128: return v, j
        while j < end:
            dt, j = var(j); t += dt; b = d[j]
            if b & 128: st = b; j += 1
            if st == 0xff: ty = d[j]; l, j = var(j + 1); (ev.append((t, 'tempo', int.from_bytes(d[j:j + 3], 'big'), 0, tr)) if ty == 0x51 else None); j += l
            elif st in (0xf0, 0xf7): l, j = var(j); j += l
            else:
                k = st & 0xf0; a = d[j]; j += 1; v = 0
                if k not in (0xc0, 0xd0): v = d[j]; j += 1
                if k == 0x90 and v: ev.append((t, 'on', a, v, tr))
                elif k in (0x80, 0x90): ev.append((t, 'off', a, 0, tr))
                elif k == 0xb0 and a == 64: ev.append((t, 'ped', v, 0, tr))
        i = end
    ev.sort(key=lambda e: (e[0], {'tempo': 0, 'off': 1, 'ped': 2, 'on': 3}[e[1]])); us = 500000; T = 0; lt = 0; on = {}; out = []
    for t, k, a, v, tr in ev:
        T += (t - lt) * us / div / 1e6; lt = t
        if k == 'tempo': us = a
        elif k == 'on': on.setdefault((a, tr), []).append((T, v))
        elif k == 'off' and on.get((a, tr)): s, vv = on[(a, tr)].pop(0); out.append([s, a, T - s, vv, tr])
    return sorted(out), div
def shape(N, scale, limit, base, melody, seed=5):
    rnd = random.Random(seed); out = []; seen = set()
    by = {}
    for s, a, dur, v, tr in N: by.setdefault(round(s, 3), []).append(a)
    for s, a, dur, v, tr in N:
        t = s * scale
        if t > limit: break
        if (round(s, 3), a) in seen: continue
        seen.add((round(s, 3), a)); top = a == max(by[round(s, 3)]) and a >= melody; low = a == min(by[round(s, 3)]) and a < 50
        ph = .06 * math.sin(t / 7.5) + .04 * math.sin(t / 2.9 + 1); vel = base + (.17 if top else 0) + (.04 if low else -.03) + ph + rnd.uniform(-.025, .025); out.append([round((t + rnd.uniform(0, .014) + (.018 if not top else 0) + .05 * math.sin(t / 3.7)) * 1000), a, round(max(dur * scale, .12) * 1000), round(min(max(vel, .12), .95), 2)])
    return sorted(out)
if __name__ == '__main__':
    M = '.cache/midi/'; res = {}
    for k, f, sc, lim, base, mel in (('satie', 'gymnopedie_1.mid', 1, 400, .30, 64), ('bach', 'wtk1-prelude1.mid', 1, 400, .34, 71), ('debussy', 'clair.mid', 1, 400, .30, 64)):
        N, div = read(M + f); print(k, len(N), 'dur', round(N[-1][0] + N[-1][2], 1), 'range', min(n[1] for n in N), max(n[1] for n in N), 'first', [(round(n[0], 2), n[1], round(n[2], 2)) for n in N[:8]]); res[k] = (N, sc, lim, base, mel)
    json.dump({k: shape(*v) for k, v in res.items()}, open('src/audio/pieces.json', 'w'), separators=(',', ':')); import os; print(os.path.getsize('src/audio/pieces.json'))
