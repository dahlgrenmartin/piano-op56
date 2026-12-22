"""Dump everything Blender + runtime need from the scale design."""
import sys; sys.path.insert(0, 'tools')
import json, numpy as np, scale as S
r = lambda a: np.round(np.asarray(a, float), 3).tolist()
L = dict(
    KB=S.KB, ZS=S.ZS, STRIKE=S.STRIKE, RIM_BOT=S.RIM_BOT, RIM_TOP=S.RIM_TOP, SB_TOP=S.SB_TOP, WEB_TOP=S.WEB_TOP, SECTIONS=S.SECTIONS, LAST_DAMPER=S.LAST_DAMPER,
    outline={str(o): r(S.outline(o, 3.0 if o in (0,) else 6.0)) for o in (-10, 0, 24, 26, 29, 70, 74)},
    strings=[{**s, **{k: r(s[k]) for k in ('pin', 'f', 'h', 'b1', 'b2', 'hitch')}} for s in S.strings()],
    ax=r([S.action_x(n) for n in range(1, 89)]), wx=r([S.white_x(n) for n in range(1, 89)]), black=[S.is_black(n) for n in range(1, 89)], names=[S.name(n) for n in range(1, 89)],
    angle=r([S.angle(n) for n in range(1, 89)]), breaks=r([S.break_x(i) for i in range(4)]),
    bridgeT=r(S.bridge_line(21, 88)), bridgeB=r(S.bridge_line(1, 20)))
json.dump(L, open('.cache/geo/layout.json', 'w'))
