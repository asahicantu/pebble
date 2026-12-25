"""Generate AniCraft macro steps (motion keys) for Pebble the penguin.

Usage: python gen.py <anim> <out.json> <layer ids top->bottom...> [prop layer id]
Layer order (as AniCraft lists them after scene.duplicate):
  flipper_R flipper_L beak_upper beak_lower face scarf body foot_R foot_L
"""
import json, math, sys

P = (300.0, 548.0)  # body pivot (bottom centre): lean/squash happen about it
NAMES = ["flipper_R", "flipper_L", "beak_upper", "beak_lower", "face", "scarf", "body", "foot_R", "foot_L"]
# registration position (what motion x/y key) and transformation point (rotation/scale pivot), v2 design
RIG = {
    "flipper_R": ((425, 421), (400, 360)),
    "flipper_L": ((175, 421), (200, 360)),
    "beak_upper": ((300, 327), (300, 327)),
    "beak_lower": ((300, 346), (300, 337)),
    "face": ((300, 293.5), (300, 330)),
    "scarf": ((300, 414), (300, 414)),
    "body": ((300, 363.25), P),
    "foot_R": ((340, 540), (342, 540)),
    "foot_L": ((260, 540), (258, 540)),
}
UPPER = {"flipper_R", "flipper_L", "beak_upper", "beak_lower", "face", "scarf"}
TIP_R = (450.0, 482.0)  # right flipper tip at rest: props are held here
FPS_SCALE = 2  # poses are timed at 24 fps; the document runs at 48
LAG = {"flipper_R": 1.0, "flipper_L": 1.0, "face": 0.5, "prop": 1.0}  # follow-through, in 24 fps frames
STEP = 2  # key every 2nd frame at 48 fps; linear in between


def rot(v, deg):
    a = math.radians(deg)  # screen space (y down): positive = clockwise, as AniCraft rotation
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def group(p, b):
    """Body transform: scale then rotate about P, then offset."""
    v = ((p[0] - P[0]) * b["sx"], (p[1] - P[1]) * b["sy"])
    v = rot(v, b["rot"])
    return (P[0] + v[0] + b["dx"], P[1] + v[1] + b["dy"])


D = dict(dx=0, dy=0, rot=0, sx=1, sy=1)


def solve(pose):
    """pose -> {layer: (x, y, rotation, scale_x%, scale_y%)} plus 'prop' if held."""
    b = {**D, **pose.get("body", {})}
    out = {}
    for n in NAMES:
        pos, t = RIG[n]
        loc = {**D, **pose.get(n, {})}
        if n == "beak_lower":  # jaw opening in px: drop and stretch the lower beak
            j = pose.get("jaw", 0)
            loc["dy"] += j * 0.6
            loc["sy"] *= 1 + j / 14
        if n == "body":
            nt, r, sx, sy = (P[0] + b["dx"], P[1] + b["dy"]), b["rot"], b["sx"], b["sy"]
        elif n in UPPER:
            nt = group((t[0] + loc["dx"], t[1] + loc["dy"]), b)
            r, sx, sy = b["rot"] + loc["rot"], b["sx"] * loc["sx"], b["sy"] * loc["sy"]
        else:  # feet stand on the ground on their own
            nt = (t[0] + loc["dx"], t[1] + loc["dy"])
            r, sx, sy = loc["rot"], loc["sx"], loc["sy"]
        out[n] = (pos[0] + nt[0] - t[0], pos[1] + nt[1] - t[1], r, sx * 100, sy * 100)
    if "prop" in pose:
        pr = {**D, "alpha": 100, **pose["prop"]}
        fl = {**D, **pose.get("flipper_R", {})}
        sh0 = RIG["flipper_R"][1]
        sh = group((sh0[0] + fl["dx"], sh0[1] + fl["dy"]), b)
        total = b["rot"] + fl["rot"]
        tv = rot((TIP_R[0] - sh0[0], TIP_R[1] - sh0[1]), total)
        out["prop"] = (sh[0] + tv[0] + pr["dx"], sh[1] + tv[1] + pr["dy"], total + pr["rot"],
                       pr["sx"] * 100, pr["sy"] * 100, pr["alpha"])
    return out


PROPS = ["x", "y", "rotation", "scale_x", "scale_y", "alpha"]


def flat(pose, out=None, pre=""):
    out = {} if out is None else out
    for k, v in pose.items():
        if isinstance(v, dict):
            flat(v, out, pre + k + ".")
        else:
            out[pre + k] = v
    return out


def unflat(d):
    out = {}
    for k, v in d.items():
        if "." in k:
            a, b = k.split(".", 1)
            out.setdefault(a, {})[b] = v
        else:
            out[k] = v
    return out


def default(k):
    leaf = k.rsplit(".", 1)[-1]
    return {"sx": 1, "sy": 1, "alpha": 100}.get(leaf, 0)


def sampler(keys, length):
    """Pose at any time t (24 fps frames), eased (sine in-out) between keys, wrapping as a loop."""
    fk = [(f, flat(p)) for f, p in keys]
    names = sorted({k for _, p in fk for k in p})
    has_prop = any(k == "prop" for _, p in keys for k in p)

    def at(t):
        t %= length
        for (f0, a), (f1, b) in zip(fk, fk[1:]):
            if f0 <= t <= f1:
                u = (t - f0) / (f1 - f0)
                e = 0.5 - 0.5 * math.cos(math.pi * u)
                d = {k: a.get(k, default(k)) + (b.get(k, default(k)) - a.get(k, default(k))) * e for k in names}
                p = unflat(d)
                if has_prop:
                    p.setdefault("prop", {})
                return p
        raise ValueError(t)
    return at


def steps(keys, length, ids, prop_id=None):
    """keys: [(frame, pose)] at 24 fps, first at 0 and last at `length` (equal to frame 0 for a loop)."""
    at = sampler(keys, length)
    n = length * FPS_SCALE
    frames = sorted(set(range(0, n, STEP)) | {n - 1})
    solved = []
    for f in frames:
        t = f / FPS_SCALE
        pose = at(t)
        for name, lag in LAG.items():  # overlapping action: these parts trail the body
            if lag:
                late = at(t - lag)
                if name in late:
                    pose[name] = late[name]
        solved.append((f, solve(pose)))
    layer_ids = dict(zip(NAMES, ids))
    if prop_id:
        layer_ids["prop"] = prop_id
    out = []
    for name, lid in layer_ids.items():
        vals = list(zip(*[s[name] for _, s in solved]))  # per property, its value at each key
        keyed = [i for i, p in enumerate(vals) if max(p) - min(p) >= 0.01]  # constant: the base pose has it
        for f, s in solved:
            for i in keyed:
                out.append({"cmd": "motion.set_key", "params": {"layer": lid, "property": PROPS[i], "value": round(s[name][i], 2), "frame": f}})
    return out


# ---------------------------------------------------------------- animations
def walk():
    up = lambda s: {"dy": -18, "dx": -12 * s, "rot": -14 * s}
    return 24, [
        (0, {}),
        (6, {"body": {"rot": 6, "dy": -6}, "foot_L": up(1), "flipper_L": {"rot": 20}, "flipper_R": {"rot": -5}}),
        (12, {}),
        (18, {"body": {"rot": -6, "dy": -6}, "foot_R": up(-1), "flipper_L": {"rot": 5}, "flipper_R": {"rot": -20}}),
        (24, {}),
    ]


def run():
    land = {"body": {"sy": 0.93, "sx": 1.05}, "flipper_L": {"rot": 30}, "flipper_R": {"rot": -30}}
    return 12, [
        (0, land),
        (3, {"body": {"rot": 10, "dy": -22, "sy": 1.05, "sx": 0.97}, "foot_L": {"dy": -38, "dx": 6, "rot": -20},
             "flipper_L": {"rot": 60}, "flipper_R": {"rot": -15}}),
        (6, land),
        (9, {"body": {"rot": -10, "dy": -22, "sy": 1.05, "sx": 0.97}, "foot_R": {"dy": -38, "dx": -6, "rot": 20},
             "flipper_L": {"rot": 15}, "flipper_R": {"rot": -60}}),
        (12, land),
    ]


def talk():
    jaws = [0, 7, 2, 8, 1, 6, 0, 7, 0]
    keys = []
    for i, j in enumerate(jaws):
        f = i * 3
        g = -28 if 3 <= f <= 18 else -4  # right flipper gestures while talking
        keys.append((f, {"jaw": j, "body": {"rot": 2 if i % 2 else -2, "sy": 1.01 if j > 4 else 1},
                         "face": {"dy": -2 if j > 4 else 0}, "flipper_R": {"rot": g + (6 if i % 2 else 0)}}))
    return 24, keys


def shout():
    wide = {"jaw": 18, "flipper_L": {"rot": 75}, "flipper_R": {"rot": -75}, "face": {"dy": -6}}
    keys = [(0, {}), (6, {"body": {"sy": 0.9, "sx": 1.06}, "flipper_L": {"rot": -8}, "flipper_R": {"rot": 8}, "jaw": 2})]
    for i, f in enumerate(range(9, 20, 2)):
        keys.append((f, {**wide, "body": {"sy": 1.1, "sx": 0.95, "rot": 3 if i % 2 else -3}}))
    keys += [(22, {"jaw": 4, "body": {"sy": 0.97}}), (24, {})]
    return 24, keys


def jump():
    def air(dy, sy, sx, fl):
        return {"body": {"dy": dy, "sy": sy, "sx": sx}, "foot_L": {"dy": dy, "rot": -15, "dx": -4},
                "foot_R": {"dy": dy, "rot": 15, "dx": 4}, "flipper_L": {"rot": fl}, "flipper_R": {"rot": -fl}}
    crouch = {"body": {"sy": 0.84, "sx": 1.1}, "flipper_L": {"rot": -12}, "flipper_R": {"rot": 12}, "face": {"dy": 3}}
    return 24, [
        (0, {}),
        (5, crouch),
        (8, {**air(-70, 1.15, 0.92, 110), "jaw": 5}),
        (12, {**air(-130, 1.0, 1.0, 80), "jaw": 6}),
        (16, air(-60, 1.08, 0.95, 40)),
        (18, {**crouch, "body": {"sy": 0.86, "sx": 1.1}}),
        (21, {"body": {"sy": 1.04, "sx": 0.98}}),
        (24, {}),
    ]


def eat():
    lift = 112  # right flipper swings across to bring the fish to the beak
    hold = lambda j, s, a=100, extra=None: {"jaw": j, "flipper_R": {"rot": lift}, "prop": {"sx": s, "sy": s, "alpha": a, "rot": -lift},
                                             "face": {"dy": 2}, **(extra or {})}
    return 36, [
        (0, {"prop": {}}),
        (8, hold(10, 1)),
        (11, hold(0, 0.75)),
        (14, hold(10, 0.75)),
        (17, hold(0, 0.45)),
        (20, hold(10, 0.45)),
        (23, hold(0, 0.15, 0)),
        (28, {"prop": {"alpha": 0}, "body": {"rot": 4, "dy": -6}, "jaw": 3}),
        (31, {"prop": {"alpha": 0}, "body": {"rot": -4}, "jaw": 0}),
        (34, {"prop": {"alpha": 0}, "body": {"rot": 2, "dy": -3}}),
        (36, {"prop": {}}),
    ]


def drink():
    lift = 118
    sip = lambda tilt, j, fdy: {"jaw": j, "flipper_R": {"rot": lift}, "prop": {"rot": -lift - tilt}, "face": {"dy": fdy},
                                "body": {"sy": 1.02}}
    return 36, [
        (0, {"prop": {}}),
        (8, sip(10, 4, -3)),
        (12, sip(45, 4, -6)),
        (15, sip(55, 2, -4)),
        (18, sip(55, 4, -6)),
        (21, sip(60, 2, -4)),
        (24, sip(45, 4, -6)),
        (28, {"prop": {}, "jaw": 8, "body": {"sy": 0.96, "sx": 1.03}}),
        (32, {"prop": {}, "jaw": 2}),
        (36, {"prop": {}}),
    ]


ANIMS = dict(walk=walk, run=run, talk=talk, shout=shout, jump=jump, eat=eat, drink=drink)

if __name__ == "__main__":
    name, path, *ids = sys.argv[1:]
    ids = [int(i) for i in ids]
    length, keys = ANIMS[name]()
    needs_prop = any("prop" in p for _, p in keys)
    prop = ids[9] if needs_prop and len(ids) > 9 else None  # an extra id is ignored where there is no prop
    assert len(ids) >= 9 and (prop or not needs_prop), "need 9 layer ids (+ prop id for eat/drink)"
    with open(path, "w") as f:
        json.dump(steps(keys, length, ids[:9], prop), f)
    print(length * FPS_SCALE, len(json.load(open(path))), "steps")
