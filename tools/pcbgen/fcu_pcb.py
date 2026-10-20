"""First FCU board: outline, holes and every part whose place the panel fixes.

  "C:/Program Files/KiCad/10.0/bin/python.exe" fcu_pcb.py <netlist> <geo.json> <out.kicad_pcb>

The netlist is `kicad-cli sch export netlist --format kicadsexpr` of FCU.kicad_sch, and
geo.json comes from fc_export.py. The KiCad top side faces the panel, so the top view
is the front view. Parts with no fixed place yet are parked off the board, on the side
they belong to. Regenerating overwrites the board: once it is edited by hand, the
.kicad_pcb is the source.
"""
import json, sys
from pcbkit import Kit, refkey, EDGE, LEG, KOR, OLED, STK

NET, GEO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
k = Kit(NET, OUT)
geo = json.load(open(GEO))

# outline = the clear diffuser, shaft holes as cut-outs
k.poly(geo["outline"][0], EDGE)
for X, Y, r in geo["knob_holes"]:
    k.circle(X, Y, r, EDGE)
# reference drawings, all seen from the front
for p in geo["legends"]:
    k.poly(p, LEG, 0.05)
for X, Y, r in geo["button_holes"]:
    k.circle(X, Y, r, LEG, 0.05)
for p in geo["korry"]:
    k.poly(p, KOR, 0.1)
for p in geo["oled_pocket"]:
    k.poly(p, OLED, 0.1)
for x1, x2 in [(-106.75, -3.25), (3.25, 106.75)]:       # three 34.5 mm glasses butted, per strip
    k.rect(x1, 16.35, x2, 39.35, OLED, 0.15)
    for n in (1, 2):
        k.poly([(x1 + 34.5 * n, 16.35), (x1 + 34.5 * n, 39.35)], OLED, 0.05, closed=False)
    k.note("OLED carrier = glass strip, parts on its back, FPCs fold round the bottom edge", x1 + 3, 41.5, OLED, 1.2)
for X, Y, r in geo["knob_holes"]:
    k.circle(X, Y, 14.0, STK, 0.1)                       # disc Ø26 + 1 mm, back side
    k.note("disc zone", X - 3, Y - 15.5, STK, 1.0)
k.note("Dwgs.User = panel legends and button holes · Cmts.User = Korry walls (copper + vias under them, no pads) · "
       "Eco1.User = OLED glasses / carriers · Eco2.User = push/pull disc Ø26 + 1 mm, back side: G-Switches only",
       -128, -50, LEG, 1.5)

# mounting holes: H1-H6 panel bosses, H7-H22 stack pillars
bosses = sorted(b for b in geo["bosses"] if b[2] > 2.9)
pillars = [b for b in geo["bosses"] if b[2] < 2.9]
knobs = sorted(geo["knob_holes"])                          # SPD, HDG, ALT, V/S from left
pillars.sort(key=lambda b: (min(range(4), key=lambda i: abs(b[0] - knobs[i][0])), -b[1], b[0]))
for i, (X, Y, _) in enumerate(bosses + pillars):
    k.put(f"H{i + 1}", X, Y)

# Korry: switch under the septum, green annunciator above, legend LED below (as on the real unit)
KORRY = {"LOC": (-45.5, -35.5, 3.9), "AP1": (-11.55, -13.25, 5.6), "AP2": (11.55, -13.25, 5.6),
         "ATHR": (0.0, -33.25, 5.6), "EXPED": (46.0, -35.5, 3.9), "APPR": (99.0, -35.5, 3.9)}
for name, (X, Y, d) in KORRY.items():
    k.put(k.one(f"KORRY {name}"), X, Y)
    k.put(k.one(f"green {name}"), X, Y + d)
    k.put(k.one(f"orange {name}"), X, Y - d)

# 6 x 6 tactiles in the button holes
for v, (X, Y, _) in zip(["SPD/MACH", "HDG/TRK", "METRIC ALT"], sorted(geo["button_holes"])):
    k.put(k.one(v), X, Y)

# push/pull: PULL G-Switch pair above and below each shaft on the back, stack headers above
for name, (X, Y, _) in zip(["SPD", "HDG", "ALT", "VS"], knobs):
    refs = sorted(k.comps, key=refkey)
    pulls = [r for r in refs if r.startswith("SW") and k.comps[r]["value"].upper().startswith(name + " PULL")]
    for r, dy in zip(pulls, (10.0, -10.0)):
        k.put(r, X, Y + dy, back=True)
    hdr = [r for r in refs if r.startswith("J") and k.comps[r]["value"].upper().startswith(name + " ")]
    for r, dx in zip(hdr, (-5.0, 5.0)):                    # clear of the pillars and the Korry
        k.put(r, X + dx, Y + 18.5, rot=90, back=True)

# OLED carrier headers on the glass seams (strip centre ± 17.25)
for r, X in zip(["J15", "J16", "J17", "J18"], [-72.25, -37.75, 37.75, 72.25]):
    k.put(r, X, 27.85)

# ---- panel backlight LEDs under the legends ----------------------------------------
# Weighted k-means on the white legend area (1 mm bins), one cluster per LED, then each
# centre moves to the nearest free spot: clear of THT pads, Korry walls, holes, bosses,
# the OLED zone and the edge, and at least 5.5 mm from the other LEDs.
import math, random
panel = sorted((r for r in k.comps if r.startswith("D") and k.comps[r]["value"] == "orange"), key=refkey)
bins = {}
for x, y, a in geo["legend_samples"]:
    key = (round(x), round(y))
    bx, by, ba = bins.get(key, (0.0, 0.0, 0.0))
    bins[key] = (bx + x * a, by + y * a, ba + a)
pts = [(bx / ba, by / ba, ba) for bx, by, ba in bins.values() if ba > 0]
def kmeans(seed):
    """Weighted k-means, k-means++ seeding; returns (cost, centres)."""
    rnd = random.Random(seed)
    cent = [rnd.choices(pts, weights=[a for *_, a in pts])[0][:2]]
    while len(cent) < len(panel):
        d2 = [a * min((x - cx) ** 2 + (y - cy) ** 2 for cx, cy in cent) for x, y, a in pts]
        cent.append(rnd.choices(pts, weights=d2)[0][:2])
    for _ in range(40):
        acc = [[0.0, 0.0, 0.0] for _ in cent]
        for x, y, a in pts:
            i = min(range(len(cent)), key=lambda j: (x - cent[j][0]) ** 2 + (y - cent[j][1]) ** 2)
            acc[i][0] += x * a; acc[i][1] += y * a; acc[i][2] += a
        cent = [(ax / aa, ay / aa) if aa else c for (ax, ay, aa), c in zip(acc, cent)]
    cost = sum(a * min((x - cx) ** 2 + (y - cy) ** 2 for cx, cy in cent) for x, y, a in pts)
    return cost, cent


cent = min((kmeans(seed) for seed in range(6)), key=lambda r: r[0])[1]

thts = []                                    # every through-hole pad already on the board
for fp in k.placed.values():
    for pad in fp.Pads():
        if pad.HasHole():
            pos = pad.GetPosition()
            thts.append((pos.x / 1e6 - k.X0, k.Y0 - pos.y / 1e6))
walls = [p for p in geo["korry"]]
xs = [x for x, _ in geo["outline"][0]]
def in_poly(x, y, poly):
    c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c
def edge_dist(x, y, poly):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return best
outline = [tuple(p) for p in geo["outline"][0]]
def free(x, y, taken):
    if not in_poly(x, y, outline) or edge_dist(x, y, outline) < 3.5:
        return False
    if any(math.hypot(x - px, y - py) < 3.5 for px, py in thts):
        return False
    for wp in walls:                               # inside a Korry or within 3.5 mm of its walls
        if in_poly(x, y, [tuple(q) for q in wp]) or edge_dist(x, y, [tuple(q) for q in wp]) < 3.5:
            return False
    if any(math.hypot(x - X, y - Y) < r + 2.5 for X, Y, r in geo["knob_holes"]):      # shaft cut-out
        return False
    if any(math.hypot(x - X, y - Y) < r + 1.5 for X, Y, r in geo["button_holes"]):    # cap hole in the diffuser
        return False
    if any(math.hypot(x - X, y - Y) < r + 3.0 for X, Y, r in geo["bosses"]):
        return False
    if 14.8 - 2.5 < y < 39.9 + 2.5 and 1.5 - 2.5 < abs(x) < 108.5 + 2.5:     # OLED zone
        return False
    return all(math.hypot(x - tx, y - ty) >= 5.5 for tx, ty in taken)
spots = []
order = sorted(range(len(cent)), key=lambda i: -sum(a for x, y, a in pts
                                                    if math.hypot(x - cent[i][0], y - cent[i][1]) < 5))
for i in order:
    cx, cy = cent[i]
    cands = sorted(((cx + dx * 0.5, cy + dy * 0.5) for dx in range(-30, 31) for dy in range(-30, 31)),
                   key=lambda q: math.hypot(q[0] - cx, q[1] - cy))
    spot = next((q for q in cands if free(q[0], q[1], spots)), None)
    if spot is None:
        raise SystemExit(f"no free spot within 15 mm of legend cluster at {cent[i]}")
    spots.append(spot)
# strings of 4 LEDs (consecutive refs): chunks of spots ordered left to right
spots.sort(key=lambda q: (q[0], q[1]))
for s in range(0, len(spots), 4):
    grp = sorted(spots[s:s + 4], key=lambda q: -q[1])
    for r, (x, y) in zip(panel[s:s + 4], grp):
        k.put(r, x, y)
moved = [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(sorted(cent), sorted(spots))]
print(f"{len(spots)} panel LEDs placed under the legends")

# everything else waits off the board, on the back, to the right
for r in sorted(k.comps, key=refkey):
    if r not in k.placed:
        k.park(r, 140, 260, 44)
k.save()
