"""Parametric source, in studs. Z up, -Y display front. Run from starter-v1."""

import json, os
from math import pi, cos, sin
import numpy as np
from atlas import tiles

V = np.array
X, Y, Z = np.eye(3)
O = Z * 0
S, E, B, I, K, H, W, L, U, G = tiles
sets = {}


def start(id, title, kind="medium"):
    global asset
    asset = sets[id] = dict(title=title, kind=kind, parts={})
    part("Right")


def part(name, origin=O, offset=O):
    global m
    m = asset["parts"][name] = dict(
        origin=list(origin), offset=list(offset), verts=[], faces=[], uv=[], tiles=[]
    )


def unit(v):
    return v / np.linalg.norm(v)


def angles(n):
    return [i * 2 * pi / n for i in range(n)]


def face(f, t, uv=None):
    if uv is None:
        uv = [(0.5 + 0.49 * cos(a), 0.5 + 0.49 * sin(a)) for a in angles(len(f))]
    if t in (U, G):
        # Jitter facets inside the crystal patch to avoid concentric stripes.
        k = len(m["faces"])
        uv = [
            (
                0.12 + 0.74 * ((k * 0.618) % 1) + 0.19 * (a - 0.5),
                0.115 + 0.755 * ((k * 0.337) % 1) + 0.18 * (b - 0.5),
            )
            for a, b in uv
        ]
    x, y, w, h = tiles[t]
    m["faces"].append(f)
    m["uv"].append(
        [
            ((x + 5 + u * (w - 10)) / 256, 1 - (y + 5 + v * (h - 10)) / 256)
            for u, v in uv
        ]
    )
    m["tiles"].append(t)


def chain(rings, t, cap=3, closed=False, across=None, capmat=None):
    n = len(rings[0])
    ids = []
    for ring in rings:
        ids.append(list(range(len(m["verts"]), len(m["verts"]) + n)))
        m["verts"].extend(list(map(list, ring)))
    ts = t if isinstance(t, list) else [t] * len(ids)
    if cap & 1:
        face(ids[0][::-1], capmat or (ts[0] if isinstance(ts[0], str) else ts[0][0]))
    if cap & 2:
        face(ids[-1], capmat or (ts[-1] if isinstance(ts[-1], str) else ts[-1][0]))
    for k in range(len(ids) - 1 + closed):
        p, q = ids[k], ids[(k + 1) % len(ids)]
        for j in range(n):
            b = (j + 1) % n
            mat = ts[k] if isinstance(ts[k], str) else ts[k][j]
            if mat is None:
                continue
            count = across or min(n, 4)
            u = (j % count) / count
            end = u + 1 / count
            face([p[j], p[b], q[b], q[j]], mat, [(u, 1), (end, 1), (end, 0), (u, 0)])


def frame(axis):
    d = unit(axis)
    a = unit(np.cross(Y if abs(d[1]) < 0.98 else Z, d))
    return a, np.cross(d, a)


def lathe(base, d, profile, t, n=10, cap=3, closed=False, ratio=1, phase=0):
    a, b = frame(d)
    chain(
        [
            [
                base + d * z + r * (cos(f + phase) * a + ratio * sin(f + phase) * b)
                for f in angles(n)
            ]
            for z, r in profile
        ],
        t,
        cap,
        closed,
    )


def rod(a, b, r, t, n=10, end=None, cap=3):
    a, b = V(a), V(b)
    lathe(
        a,
        unit(b - a),
        [(0, r), (np.linalg.norm(b - a), r if end is None else end)],
        t,
        n,
        cap,
    )


def band(p, d, r, h, t=I, n=10, trim=None, cap=3, ratio=1):
    be = min(r * 0.14, h * 0.22)
    lathe(
        p,
        d,
        [(-h / 2, r - be), (-h / 2 + be, r), (h / 2 - be, r), (h / 2, r - be)],
        [trim or t, t, trim or t],
        n,
        cap,
        ratio=ratio,
    )


def ring(p, d, r, w, h, t, n=16, side=None, ratio=1):
    lathe(
        p,
        d,
        [(-h / 2, r - w), (-h / 2, r), (h / 2, r), (h / 2, r - w)],
        [side or t, t, side or t, t],
        n,
        0,
        True,
        ratio,
    )


def riv(p, r=0.025, t=B, d=-Y, n=7):
    lathe(p, d, [(-0.2 * r, r), (0.32 * r, r), (0.72 * r, r * 0.61)], t, n, 2)


def rect(w, h, c):
    x, y = w / 2, h / 2
    return [
        (x - c, y),
        (-x + c, y),
        (-x, y - c),
        (-x, -y + c),
        (-x + c, -y),
        (x - c, -y),
        (x, -y + c),
        (x, y - c),
    ]


def block(p, sz, t, be=0.01, trim=None, d=Z, cap=3):
    a, b = frame(d)
    w, h, l = sz
    be = min(be, min(sz) * 0.24)
    chain(
        [
            [V(p) + z * d + x * a + y * b for x, y in rect(w - 2 * k, h - 2 * k, be)]
            for z, k in [(-l / 2, be), (-l / 2 + be, 0), (l / 2 - be, 0), (l / 2, be)]
        ],
        [trim or t, t, trim or t],
        cap,
        across=1,
        capmat=t,
    )


def rail(sections, t, cap=3, axis=Z):
    # (centre, width, depth, chamfer), along X or Z
    a, b = (X, Y) if axis is Z else (Y, Z)
    chain(
        [[V(p) + x * a + y * b for x, y in rect(w, h, c)] for p, w, h, c in sections],
        t,
        cap,
        across=1,
    )


def grip(lo, hi, r=0.077, count=9, axis=Z, base=O, n=10):
    # Angled overlapping-looking seams share boundary rings
    rings = []
    ts = []
    for i in range(count):
        for f, scale, mat in [(0, 0.94, K), (0.12, 1, H), (0.84, 1, H)]:
            rings.append(
                [
                    base
                    + axis
                    * (
                        lo
                        + (hi - lo)
                        * (
                            i
                            + f
                            + (
                                0.22
                                * sin(a)
                                * min(1, (i + f) * 1.6, (count - i - f) * 1.6)
                            )
                        )
                        / count
                    )
                    + r * scale * (cos(a) * frame(axis)[0] + sin(a) * frame(axis)[1])
                    for a in angles(n)
                ]
            )
            ts.append(mat)
    rings.append(
        [
            base
            + axis * hi
            + r * 0.94 * (cos(a) * frame(axis)[0] + sin(a) * frame(axis)[1])
            for a in angles(n)
        ]
    )
    chain(rings, ts, 0)
    for z in [lo, hi]:
        band(base + axis * z, axis, r * 1.11, 0.055, I, n, B, 0)


def gem(p, d, w, h, t=U, n=6):
    a, b = frame(d)
    chain(
        [
            [p + d * z * w + s * (w * cos(f) * a + h * sin(f) * b) for f in angles(n)]
            for z, s in [
                (-0.62, 0.12),
                (0, 1),
                (0.17, 0.96),
                (0.59, 0.54),
                (0.68, 0.31),
            ]
        ],
        t,
        across=n,
    )


def blade(z, l, w, curve=0, wide=False):
    # fuller, raised shoulders and honed cutting planes
    profile = [
        (-1, 0),
        (-0.65, -0.82),
        (-0.25, -1),
        (-0.17, -0.63),
        (0.17, -0.63),
        (0.25, -1),
        (0.65, -0.82),
        (1, 0),
    ]
    profile += [(x, -y) for x, y in profile[-2:0:-1]]
    sections = [
        (0, 0.78),
        (0.045, 0.8),
        (0.07, 1),
        (0.21, 0.91),
        (0.7, 0.68),
        (0.88, 0.48),
        (0.995, 0.018),
    ]
    if curve:
        sections = [
            (0, 0.7),
            (0.10, 0.79),
            (0.155, 1.2),
            (0.21, 1),
            (0.38, 0.95),
            (0.56, 0.86),
            (0.72, 0.68),
            (0.86, 0.424),
            (0.995, 0.018),
        ]
    mats = [E, S, S, I, S, S, E] * 2
    chain(
        [
            [
                V(
                    [
                        curve * f * f + x * w * r,
                        y * 0.028 * min(1, r * 2),
                        z + f * l - x * w * r * 2 * curve * f / l,
                    ]
                )
                for x, y in profile
            ]
            for f, r in sections
        ],
        [[I, S, I, I, I, S, I] * 2] + [mats] * (len(sections) - 2),
        2,
        across=1,
    )


def sword(dagger=False, curve=False, short=False):
    r = 0.071 if dagger else 0.082
    a = 0.30 if dagger else 0.42
    grip(-a, a, r, 6 if dagger else 9, n=8 if dagger else 10)
    lathe(
        O,
        Z,
        [
            (-a - 0.19, 0.062),
            (-a - 0.15, 0.107),
            (-a - 0.08, 0.109),
            (-a - 0.054, 0.083),
            (-a, 0.079),
        ],
        [S, I, E, I],
        8,
        1,
    )
    riv(-Z * (a + 0.12) - Y * 0.103, 0.034, B)
    span = 0.235 if dagger else 0.405
    rail(
        [
            (V([span * f, 0, a + 0.055 + 0.093 * abs(f) ** 2]), w, h, 0.016)
            for f, w, h in [
                (-1, 0.105, 0.065),
                (-0.9, 0.135, 0.10),
                (-0.74, 0.115, 0.073),
                (0, 0.184, 0.145),
                (0.74, 0.115, 0.073),
                (0.9, 0.135, 0.1),
                (1, 0.105, 0.065),
            ]
        ],
        [[I, S, E, I, I, S, S, I]] * 6,
        axis=X,
    )
    band(Z * (a + 0.1), Z, 0.124, 0.125, I, 8, S, 0, ratio=0.81)
    riv(Z * (a + 0.086) - Y * 0.095, 0.041, B)
    blade(
        a + 0.127,
        1.22 if curve else 1.31 if dagger else 2.48 if short else 3.29,
        0.145 if curve else 0.106 if dagger else 0.133,
        0.52 if curve else 0,
    )


start("F1", "Longsword")
sword()
start("F2", "Battle axe")


def haft(top, lo=-0.77):
    grip(lo, 0.48, 0.085, 10, n=8)
    lathe(
        O,
        Z,
        [
            (0.48, 0.077),
            (0.63, 0.088),
            (top - 0.34, 0.092),
            (top - 0.26, 0.105),
            (top, 0.105),
        ],
        W,
        10,
        0,
    )
    lathe(
        O,
        Z,
        [
            (lo - 0.17, 0.068),
            (lo - 0.125, 0.12),
            (lo - 0.06, 0.117),
            (lo - 0.04, 0.095),
            (lo, 0.086),
        ],
        [S, I, S, K],
        10,
        1,
    )
    for h in [0.57, top - 0.42, top - 0.325]:
        band(Z * h, Z, 0.102, 0.05, I, 10, S, 0)


haft(2.56)
lathe(
    O,
    Z,
    [
        (2.22, 0.11),
        (2.28, 0.15),
        (2.67, 0.15),
        (2.74, 0.11),
        (2.81, 0.076),
        (2.935, 0.012),
    ],
    [E, I, S, K, S],
    10,
    2,
)
for s in [-1, 1]:
    # Scalloped shoulder converges into a crescent edge
    rings = []
    for a in np.linspace(-1, 1, 11):
        cross = [
            (0.09, 0.084, 0.168),
            (0.331, 0.07, 0.195),
            (0.54 - 0.23 * a * a, 0.047, 0.514),
            (0.68 - 0.248 * a * a, 0.024, 0.604),
            (0.78 - 0.307 * a * a, 0.004, 0.667),
        ]
        rings.append(
            [V([s * x, s * y, 2.49 + a * z]) for x, y, z in cross]
            + [V([s * x, -s * y, 2.49 + a * z]) for x, y, z in cross[::-1]]
        )
    # first side travels +x on +y, reverse for outward normals
    chain([r[::-1] for r in rings], [[I, S, S, E, E, E, S, S, I, None]] * 10, across=1)
    riv(Z * (2.49 + s * 0.125) - Y * 0.142, 0.038)
start("F3", "Gauntlets", "complex")


def glove(sign):
    # Hollow roll over a 1 x 1 R6 sleeve, closed steel knuckles below it
    chain(
        [
            [V([x, y, z]) for x, y in rect(w, w, c)]
            for z, w, c in [
                (-0.49, 1.12, 0.069),
                (-0.42, 1.21, 0.1),
                (-0.35, 1.19, 0.085),
                (-0.28, 1.13, 0.07),
                (0.31, 1.21, 0.092),
                (0.35, 1.25, 0.087),
                (0.43, 1.25, 0.087),
                (0.47, 1.19, 0.07),
                (0.47, 1.064, 0.034),
                (-0.49, 1.064, 0.034),
            ]
        ],
        [S, I, E, I, S, K, E, S, H, K],
        0,
        True,
        across=1,
    )
    rail(
        [
            ([0, 0, z], w, d, 0.123)
            for z, w, d in [
                (-0.97, 0.91, 0.62),
                (-0.8, 1.06, 0.8),
                (-0.55, 1.095, 1.03),
                (-0.47, 1.10, 1.10),
            ]
        ],
        [K, H, K],
        3,
    )
    for z, w, y in [
        (-0.78, 1.04, -0.429),
        (-0.6, 1.055, -0.515),
        (-0.15, 0.98, -0.587),
    ]:
        block([0, y, z], (w, 0.118, 0.201 if z < -0.2 else 0.39), I, 0.032, S)
        for x in [-0.39, 0.39]:
            riv(V([x, y - 0.055, z]), 0.036, B, n=5)
    for i in range(4):
        x = (i - 1.5) * 0.246
        shift = [0.03, 0, 0.041, 0.126][i]
        rail(
            [
                ([x, y, z + shift], 0.218, w, 0.046)
                for y, z, w in [
                    (-0.092, -1.36, 0.29),
                    (-0.226, -1.24, 0.35),
                    (-0.31, -1.168, 0.31),
                    (-0.32, -1.126, 0.37),
                    (-0.297, -0.953, 0.41),
                    (-0.255, -0.891, 0.40),
                    (-0.238, -0.813, 0.33),
                ]
            ],
            [K, S, H, I, E, I],
            1,
        )
    rail(
        [
            ([sign * x, y, z], 0.275, 0.42, 0.068)
            for x, y, z in [
                (0.61, -0.033, -1.191),
                (0.64, -0.095, -1.037),
                (0.608, -0.116, -0.989),
                (0.399, -0.13, -0.685),
            ]
        ],
        [I, E, K],
        1,
    )


glove(1)
part("Left", offset=1.79 * X)
glove(-1)
start("A1", "Straight dagger", "dagger")
sword(True)
start("A2", "Twin daggers", "pair")
sword(True)
part("Left", offset=-0.82 * X)
sword(True)
start("A3", "Curved dagger", "dagger")
sword(True, True)


def buckler(tower):
    part("Shield", offset=V([-1.479, 0, 1.043]))
    rod(-Z * 0.41, Z * 0.41, 0.079, H, 8, cap=0)
    for z in [-0.39, 0.39]:
        rod(Z * z, Z * z - Y * 0.563, 0.086, I, 8, cap=1)
        band(Z * z - Y * 0.51, Y, 0.133, 0.09, S, 8, K)
    if tower:
        shape = [
            (0.894, 0.974),
            (0.791, 1.089),
            (0, 1.26),
            (-0.791, 1.089),
            (-0.894, 0.974),
            (-0.818, -0.762),
            (-0.717, -0.921),
            (0, -1.286),
            (0.717, -0.921),
            (0.818, -0.762),
        ]
    else:
        shape = [(cos(f) * 1.025, sin(f) * 1.025) for f in angles(20)]
    chain(
        [
            [
                V(
                    [
                        r * x,
                        -d + 0.112 * r * r * (x * x + (0 if tower else z * z)),
                        r * z,
                    ]
                )
                for x, z in shape
            ]
            for r, d in [
                (0.48, 0.55),
                (0.93, 0.555),
                (0.958, 0.52),
                (1, 0.55),
                (1, 0.669),
                (0.98, 0.69),
                (0.909, 0.69),
                (0.894, 0.65),
                (0.844, 0.65),
                (0.827, 0.654),
                (0.29, 0.686),
            ]
        ],
        [W, K, I, E, I, S, E, K, S, I],
        across=1,
    )
    if tower:
        rail(
            [
                ([0, y, z], w, 0.081, 0.019)
                for z, y, w in [
                    (-1.24, -0.689, 0.067),
                    (-0.28, -0.69, 0.154),
                    (0, -0.69, 0.43),
                    (0.28, -0.69, 0.154),
                    (1.213, -0.686, 0.067),
                ]
            ],
            [[I, E, S, E, I, S, S, S]] * 4,
        )
        for s in [-1, 1]:
            for z in [-0.59, 0.52]:
                rod([s * 0.05, -0.686, z], [s * 0.73, -0.593, z], 0.024, K, 5)
        riv(-Y * 0.729, 0.078, B)
    else:
        lathe(
            O,
            -Y,
            [
                (0.66, 0.316),
                (0.71, 0.315),
                (0.728, 0.274),
                (0.742, 0.225),
                (0.816, 0.187),
                (0.878, 0.121),
                (0.898, 0.047),
            ],
            [I, E, K, S, S, I],
            14,
            2,
        )
        for f in angles(8):
            a = V([cos(f), 0, sin(f)])
            rod(a * 0.292 - Y * 0.683, a * 0.856 - Y * 0.573, 0.018, K, 5, cap=0)
            riv(a * 0.274 - Y * 0.721, 0.027, B, n=4)
    for x, z in shape[:: 1 if tower else 2]:
        riv(
            V([x * 0.947, -0.694 + 0.1 * (x * x + (0 if tower else z * z)), z * 0.947]),
            0.034,
            S,
            n=6,
        )


start("T1", "Sword & shield", "complex")
sword(short=True)
buckler(False)
start("T2", "Mace & shield", "complex")
haft(1.86, -0.5)
lathe(
    O,
    Z,
    [
        (1.56, 0.105),
        (1.64, 0.153),
        (1.73, 0.136),
        (1.89, 0.297),
        (2.087, 0.297),
        (2.242, 0.136),
        (2.301, 0.14),
        (2.354, 0.106),
        (2.484, 0.016),
    ],
    [S, K, I, I, S, K, S, I],
    12,
    2,
)
for i, f in enumerate(angles(8)):
    v = X * cos(f) + Y * sin(f)
    lathe(
        Z * (1.947 + 0.082 * (i % 2)),
        v,
        [(0.267, 0.096), (0.315, 0.099), (0.334, 0.073), (0.458, 0.012)],
        [K, S, S],
        6,
        2,
    )
buckler(True)
start("T3", "Warhammer", "complex")
haft(2.89)
block([0, 0, 2.82], (0.405, 0.415, 0.535), I, 0.058, S)
for s in [-1, 1]:
    lathe(
        Z * 2.82,
        X * s,
        [
            (0.174, 0.25),
            (0.284, 0.23),
            (0.357, 0.222),
            (0.414, 0.281),
            (0.467, 0.323),
            (0.643, 0.323),
            (0.691, 0.282),
        ],
        [K, I, S, K, I, E],
        8,
        2,
        phase=pi / 8,
    )
    band(Z * 2.82 + X * s * 0.289, X, 0.245, 0.048, I, 8, B, 0)
    for d in [Y, -Y]:
        riv(Z * (2.82 + 0.154 * s) + d * 0.206, 0.034, S, d)
band(Z * 3.128, Z, 0.154, 0.113, I, 10, S, 2)
riv(Z * 2.82 - Y * 0.201, 0.092, B)
# pairs of long steel cheek straps and through pins
for s in [-1, 1]:
    rail(
        [
            ([0, s * y, z], w, 0.045, 0.01)
            for z, w, y in [
                (1.844, 0.046, 0.092),
                (1.973, 0.109, 0.081),
                (2.332, 0.12, 0.099),
                (2.578, 0.19, 0.132),
            ]
        ],
        I,
    )
    for z in [2.022, 2.23]:
        riv(Z * z + Y * s * 0.102, 0.025, S, Y * s)
start("M1", "Mana ring", "small")
part0 = asset["parts"].pop("Right")
asset["parts"]["Band"] = part0
# Ring blank scaled below for a 21 mm bore
lathe(
    O,
    Z,
    [
        (-0.033, 0.075),
        (-0.033, 0.089),
        (-0.029, 0.095),
        (-0.022, 0.095),
        (-0.019, 0.092),
        (0.019, 0.092),
        (0.022, 0.095),
        (0.029, 0.095),
        (0.033, 0.089),
        (0.033, 0.075),
    ],
    [I, E, S, E, I, E, S, E, I, H],
    20,
    0,
    True,
)
band(-Y * 0.095, -Y, 0.048, 0.023, I, 10, B, 2)
gem(-Y * 0.111, -Y, 0.038, 0.038, U, 8)
for s in [-1, 1]:
    for f in [0.64, 0.96, 1.28]:
        d = sin(f) * X * s - cos(f) * Y
        riv(d * 0.091, 0.009, E, d, 5)
m["verts"] = (V(m["verts"]) * 0.5).tolist()
start("M2", "Mana lantern")
# Carry loop centred on the grip
ring(O, Y, 0.29, 0.049, 0.078, I, 20, E)
lathe(
    O,
    Z,
    [
        (-0.657, 0.406),
        (-0.62, 0.41),
        (-0.596, 0.391),
        (-0.574, 0.335),
        (-0.423, 0.194),
        (-0.389, 0.118),
        (-0.345, 0.098),
        (-0.322, 0.127),
        (-0.254, 0.101),
    ],
    [S, I, E, K, I, S, I, B],
    8,
)
lathe(
    O,
    Z,
    [
        (-1.642, 0.137),
        (-1.598, 0.268),
        (-1.487, 0.389),
        (-1.456, 0.407),
        (-1.39, 0.407),
        (-1.362, 0.381),
    ],
    [I, K, S, I, E],
    8,
)
for i, f in enumerate(angles(8)):
    v = cos(f) * X + sin(f) * Y
    p = v * 0.361
    rod(p - Z * 1.394, p - Z * 0.635, 0.034, I, 6, cap=0)
    for z, s in [(-1.39, 1), (-0.64, -1)]:
        rod(p + Z * z, p + Z * (z + s * 0.141), 0.063, S, 6, 0.032, 0)
        if i % 2 == 0:
            riv(v * 0.405 + Z * (z - 0.032 * s), 0.029, B, v, 5)
    rod(v * 0.337 - Z * 0.58, v * 0.116 - Z * 0.397, 0.018, S, 5, cap=0)
part("Core", origin=-Z * 1.018)
lathe(
    -Z * 1.018,
    Z,
    [(-0.339, 0.009), (-0.043, 0.179), (0.035, 0.162), (0.214, 0.082), (0.34, 0.008)],
    U,
    7,
)
start("M3", "Grimoire")
# pivot sits on spine
block([0.537, 0.035, 0], (1.018, 1.426, 0.25), L, 0.024, d=-Y)
block([0.539, 0.188, 0], (1.114, 1.536, 0.081), H, 0.019, I, d=-Y)
band(O, Z, 0.151, 1.543, H, 10, K, ratio=1.49)
for z in [-0.67, -0.48, 0.48, 0.67]:
    band(Z * z, Z, 0.165, 0.046, I, 10, B, 0, ratio=1.48)
for i in range(6):
    rod(
        [1.046, -0.063 + i * 0.033, -0.668],
        [1.046, -0.063 + i * 0.033, 0.672],
        0.004,
        H,
        4,
        cap=0,
    )
block([0.824, 0.028, -0.786], (0.107, 0.014, 0.208), H, 0.003)
part("Cover", origin=V([0.074, -0.146, 0]))
block([0.567, -0.151, 0], (1.066, 1.536, 0.094), H, 0.019, I, d=-Y)
for x in [0.182, 1.022]:
    rod([x, -0.198, -0.683], [x, -0.198, 0.683], 0.009, B, 5)
for z in [-0.683, 0.683]:
    rod([0.182, -0.198, z], [1.022, -0.198, z], 0.009, B, 5)
for x, s in [(0.114, 1), (1.109, -1)]:
    for z in [-1, 1]:
        pts = [
            V([x + s * a, -0.19, z * (0.773 - b)])
            for a, b in [(0, 0), (0.257, 0), (0.231, 0.063), (0.074, 0.21), (0, 0.267)]
        ]
        if s * z > 0:
            pts.reverse()
        chain([pts, [p - Y * 0.032 for p in pts]], I, 2)
        riv(V([x + s * 0.067, -0.222, z * 0.709]), 0.026, B, n=6)
p = X * 0.598 - Y * 0.2
ring(p, -Y, 0.238, 0.022, 0.028, B, 16)
for i, a in enumerate(angles(8)):
    d = cos(a) * X + sin(a) * Z
    rod(p + d * 0.072, p + d * (0.346 if i % 2 == 0 else 0.191), 0.053, S, 4, 0.005)
band(p - Y * 0.03, Y, 0.087, 0.059, K, 8, E)
gem(p - Y * 0.072, -Y, 0.053, 0.071, U, 4)


def bow(compound):
    grip(-0.299, 0.299, 0.084, 7, n=8)
    for sign in [-1, 1]:
        if compound:
            data = [
                (0.291, 0, 0.141),
                (0.396, 0.038, 0.192),
                (0.668, 0.219, 0.182),
                (0.837, 0.227, 0.146),
                (0.961, 0.159, 0.172),
                (1.067, 0.131, 0.194),
                (1.166, 0.148, 0.126),
                (1.476, -0.029, 0.09),
                (1.737, -0.313, 0.104),
                (1.835, -0.499, 0.091),
            ]
        else:
            data = [
                (0.291, 0, 0.141),
                (0.382, -0.024, 0.161),
                (0.544, 0.064, 0.123),
                (0.653, 0.083, 0.101),
                (0.916, 0.061, 0.09),
                (1.261, -0.043, 0.077),
                (1.512, -0.178, 0.073),
                (1.823, -0.373, 0.064),
                (2.06, -0.409, 0.063),
                (2.208, -0.404, 0.06),
                (2.36, -0.367, 0.049),
                (2.447, -0.293, 0.041),
            ]
        sections = [([x * sign, 0, z], w, 0.166 - 0.035 * z, 0.015) for z, x, w in data]
        # Same winding on both limbs, reversing the order for the lower limb.
        sections = [
            ([x * sign, y, z * sign], w, h, c) for (x, y, z), w, h, c in sections
        ][::sign]
        ts = [
            [I, S, I, S, K, S, W, E] if compound and i < 6 else [W, B, I, W, W, W, K, W]
            for i in range(len(data) - 1)
        ]
        rail(sections, ts[::sign])
        for i in [1, 5] if compound else [1, 3, 9]:
            z, x, w = data[i]
            block(
                [x, 0, z * sign],
                (w + 0.037, 0.201 - 0.035 * z, 0.089 if i != 9 else 0.055),
                I,
                0.015,
                B,
            )
            if i < 6:
                riv(V([x, -(0.201 - 0.035 * z) * 0.5, z * sign]), 0.026, S, n=6)
        if compound:
            rod([0.019, 0, sign * 0.419], [0.117, 0, sign * 1.084], 0.034, K, 6)
            p = V([-0.499, 0, sign * 1.835])
            part("CamTop" if sign == 1 else "CamBottom", p)
            ring(p, Y, 0.331, 0.057, 0.098, I, 18, S)
            band(p, Y, 0.081, 0.186, I, 8, B)
            for f in angles(6):
                d = X * cos(f) + Z * sin(f)
                rod(p + d * 0.055, p + d * 0.294, 0.029, S, 5, 0.019, 0)
            # switch back to rigid limbs
            global m
            m = asset["parts"]["Right"]
    part("String", -X * (0.826 if compound else 0.437))
    if compound:
        rod([-0.826, 0, -1.835], [-0.826, 0, 1.835], 0.01, L, 6)
        for s in [-1, 1]:
            rod([-0.64, 0.058, s * 1.81], [-0.325, 0.058, -s * 1.819], 0.009, H, 5)
    else:
        rod([-0.437, 0, -2.14], [-0.437, 0, 2.14], 0.009, L, 6)
        for sign in [-1, 1]:
            rod([-0.437, 0, sign * 2.14], [-0.365, 0, sign * 2.363], 0.01, L, 5)
    band(-X * (0.826 if compound else 0.437), Z, 0.017, 0.237, K, 6, cap=0)


start("R1", "Recurve bow")
bow(False)
start("R2", "Compound bow", "complex")
bow(True)
start("R3", "Crossbow", "complex")
# Stock along Z, vertical handgrip along -Y
rail(
    [
        ([0, y, z], w, h, 0.042)
        for z, y, w, h in [
            (-1.02, 0.124, 0.231, 0.389),
            (-0.943, 0.115, 0.246, 0.396),
            (-0.395, 0.192, 0.185, 0.223),
            (-0.136, 0.215, 0.193, 0.226),
            (0.298, 0.192, 0.246, 0.266),
            (0.834, 0.189, 0.216, 0.252),
            (1.482, 0.183, 0.188, 0.218),
            (1.726, 0.194, 0.213, 0.217),
        ]
    ],
    [[W, I, W, W, W, W, W, W]] * 7,
)
block([0, 0.121, -1.002], (0.257, 0.412, 0.098), K, 0.021, S)
grip(0.288, 0.87, 0.09, 6, axis=Y, n=8)
band(Y * 0.88, Y, 0.104, 0.086, I, 8, S)
block([0, 0.298, 0.881], (0.23, 0.128, 0.518), W, 0.032, H)
for z in [0.606, 1.133, 1.488]:
    block([0, 0.209, z], (0.251, 0.343, 0.093), I, 0.018, B)
for x in [-0.089, 0.089]:
    rod([x, 0.052, -0.225], [x, 0.052, 1.697], 0.031, I, 6)
    for z in [-0.057, 1.387]:
        riv(V([x, 0.048, z]), 0.023, B)
for s in [-1, 1]:
    rail(
        [
            ([x * s, 0.116, z], w, h, 0.014)
            for x, z, w, h in [
                (0.065, 1.48, 0.155, 0.169),
                (0.389, 1.421, 0.141, 0.112),
                (0.813, 1.241, 0.124, 0.089),
                (1.186, 0.887, 0.096, 0.079),
                (1.319, 0.741, 0.077, 0.066),
                (1.443, 0.721, 0.072, 0.056),
            ][::s]
        ],
        [[W, I, W, E, W, I, W, S]] * 5,
        axis=X,
    )
    band(V([s * 1.354, 0.117, 0.734]), X, 0.068, 0.065, I, 8, B)
    rod([0.099 * s, 0.19, 1.651], [0.23 * s, 0.19, 1.96], 0.028, I, 6)
rod([-0.25, 0.19, 1.958], [0.25, 0.19, 1.958], 0.029, I, 6)
part("String", Z * 0.748 + Y * 0.035)
rod([-1.363, 0.041, 0.743], [1.363, 0.041, 0.743], 0.014, L, 6)
part("Trigger", Y * 0.303 + Z * 0.179)
rod([0, 0.303, 0.179], [0, 0.477, 0.115], 0.032, S, 6)
part("Bolt", Z * 0.768)
rod([0, -0.006, 0.756], [0, -0.006, 1.831], 0.022, W, 7)
rod([0, -0.006, 1.775], [0, -0.006, 1.974], 0.061, S, 4, 0.004)
for s in [-1, 1]:
    rod([0, -0.007, 1.102], [s * 0.044, -0.026, 0.773], 0.013, H, 4, 0.036)
for key, o in asset["parts"].items():
    o["verts"] = (V(o["verts"]) - 0.579 * Y).tolist()
    if key != "Right":
        o["origin"] = list(V(o["origin"]) - 0.579 * Y)
start("H1", "Healing bracelet", "small")
asset["parts"]["Band"] = asset["parts"].pop("Right")
chain(
    [
        [V([x, y, z]) for x, y in rect(w, w, c)]
        for z, w, c in [
            (-0.107, 1.066, 0.048),
            (-0.107, 1.177, 0.113),
            (-0.091, 1.204, 0.124),
            (-0.059, 1.204, 0.124),
            (-0.046, 1.179, 0.112),
            (0.046, 1.179, 0.112),
            (0.059, 1.204, 0.124),
            (0.091, 1.204, 0.124),
            (0.107, 1.177, 0.113),
            (0.107, 1.066, 0.048),
        ]
    ],
    [I, S, E, S, I, S, E, S, I, H],
    0,
    True,
    across=1,
)
for s in [-1, 1]:
    for x in [0.213, 0.372]:
        riv(V([s * x, -0.584, 0]), 0.041, B, n=6)
    for j in [-1, 0, 1]:
        riv(V([s * 0.584, 0.31 * j, 0]), 0.035, S, X * s, n=6)
p = -Y * 0.609
band(p, -Y, 0.177, 0.107, I, 4, B, 2)
gem(p - Y * 0.064, -Y, 0.129, 0.152, G, 4)
start("H2", "Restoration pendant", "small")
asset["parts"]["Chest"] = asset["parts"].pop("Right")
# Two strands meet at a bail, terminate at the neckline
for s in [-1, 1]:
    for i in range(3):
        points = [
            V([s * x, -0.026, z])
            for x, z in [(0, -0.025), (0.091, 0.061), (0.269, 0.187), (0.466, 0.291)]
        ]
        rod(points[i], points[i + 1], 0.014, H, 6)
    band(V([s * 0.09, -0.026, 0.061]), unit(V([s, 0, 0.83])), 0.026, 0.059, B, 6)
part("Drop", V([0, -0.026, -0.018]))
ring(V([0, -0.026, -0.041]), Y, 0.057, 0.019, 0.043, S, 10)
p = -Z * 0.318 - Y * 0.039
ring(p, -Y, 0.175, 0.033, 0.057, I, 12, B, 1.397)
gem(p, -Y, 0.129, 0.197, G, 6)
for f in angles(4):
    v = X * 0.148 * cos(f) + Z * 0.212 * sin(f)
    riv(p + v - Y * 0.027, 0.028, E, n=6)
start("H3", "Healing staff", "complex")
grip(-0.632, 0.632, 0.087, 11, n=9)
lathe(O, Z, [(-2.194, 0.059), (-1.608, 0.067), (-0.633, 0.079)], W, 10, 0)
lathe(
    O,
    Z,
    [(0.631, 0.083), (1.423, 0.076), (2.325, 0.102), (2.571, 0.136), (2.769, 0.126)],
    W,
    10,
    0,
)
lathe(
    O,
    Z,
    [
        (-2.526, 0.022),
        (-2.345, 0.079),
        (-2.26, 0.084),
        (-2.227, 0.099),
        (-2.176, 0.097),
        (-2.146, 0.068),
    ],
    [S, I, B, I, E],
    9,
    1,
)
for z, r in [(-0.774, 0.084), (0.716, 0.092), (2.206, 0.11), (2.345, 0.12)]:
    band(Z * z, Z, r, 0.052, I, 10, B, 0)
lathe(
    O,
    Z,
    [
        (2.409, 0.108),
        (2.517, 0.149),
        (2.563, 0.146),
        (2.692, 0.101),
        (2.822, 0.163),
        (2.884, 0.176),
        (2.954, 0.091),
    ],
    [I, B, K, I, S, B],
    10,
    2,
)
for i, a in enumerate(angles(4)):
    d = cos(a) * X + sin(a) * Y
    chain(
        [
            [Z * z + d * (r + x) + np.cross(Z, d) * y for x, y in rect(w, h, 0.012)]
            for z, r, w, h in [
                (2.571, 0.094, 0.074, 0.081),
                (2.759, 0.135, 0.083, 0.091),
                (2.928, 0.224, 0.078, 0.089),
                (3.123, 0.277, 0.062, 0.069),
                (3.261, 0.268, 0.055, 0.06),
                (3.426 if i % 2 == 0 else 3.32, 0.182, 0.031, 0.032),
            ]
        ],
        [[I, E, S, S, I, S, S, E]] * 5,
        2,
    )
    riv(d * 0.245 + Z * 2.951, 0.035, B, d)
lathe(O, Z, [(2.881, 0.02), (3.113, 0.172), (3.241, 0.201), (3.589, 0.009)], G, 7)
if __name__ == "__main__":
    with open(os.environ.get("FORGE_DATA", "/tmp/forge.json"), "w") as fp:
        json.dump(sets, fp)
