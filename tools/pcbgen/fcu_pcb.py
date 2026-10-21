"""First FCU board: outline, holes and every part whose place the panel fixes.

  "C:/Program Files/KiCad/10.0/bin/python.exe" fcu_pcb.py <netlist> <geo.json> <out.kicad_pcb>

The netlist is `kicad-cli sch export netlist --format kicadsexpr` of FCU.kicad_sch, and
geo.json comes from fc_export.py. The KiCad top side faces the panel, so the top view
is the front view. Parts with no fixed place yet are parked off the board, on the side
they belong to. Regenerating overwrites the board: once it is edited by hand, the
.kicad_pcb is the source.
"""
import json, math, sys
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
knobs = sorted(geo["knob_holes"])                          # SPD, HDG, ALT, V/S from left
near_knob = lambda b: min(math.hypot(b[0] - X, b[1] - Y) for X, Y, _ in knobs) < 20
bosses = sorted(b for b in geo["bosses"] if not near_knob(b))     # board fixing
pillars = [b for b in geo["bosses"] if near_knob(b)]               # stack pillars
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

# ALT 100/1000 Hall switch, panel side, under the rotor magnet when the ring points at "100":
# the magnet rides at radius 12 at the pointer's angle, and the "100" legend is centred at 117 deg
# ("1000" at 58 deg, so the magnet moves 11.8 mm between the detents).
AX, AY = sorted(geo["knob_holes"])[2][:2]
k.put("U7", AX + 12.0 * math.cos(math.radians(117)), AY + 12.0 * math.sin(math.radians(117)))

thts = []                                    # every through-hole pad already on the board
for fp in k.placed.values():
    for pad in fp.Pads():
        if pad.HasHole():
            pos = pad.GetPosition()
            thts.append((pos.x / 1e6 - k.X0, k.Y0 - pos.y / 1e6))
for pad in k.placed["U7"].Pads():             # and the Hall switch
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

# ---- back side: the logic ------------------------------------------------------------
# Each part goes to the free spot nearest its target: fixed for the big parts, else the
# centre of the pads it shares a signal net with. Courtyards keep 1.5 mm apart (hand
# soldering). The 32 x 32 mm square behind each shaft is left to the push/pull stack.
import pcbnew
occupied = []
for X, Y, _ in geo["knob_holes"]:
    occupied.append((X - 16, Y - 16, X + 16, Y + 16))
for X, Y, _ in geo["bosses"]:
    occupied.append((X - 3.5, Y - 3.5, X + 3.5, Y + 3.5))          # screw heads and pillars
for ref, fp in k.placed.items():
    if fp.IsFlipped():
        occupied.append(k.rect_of(fp, pcbnew.B_CrtYd))
    for pad in fp.Pads():
        if pad.HasHole():                                           # pins come through
            bb = pad.GetBoundingBox()
            occupied.append((bb.GetX() / 1e6 - k.X0 - 0.3, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - 0.3,
                             (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + 0.3, k.Y0 - bb.GetY() / 1e6 + 0.3))


# board mask on a 0.5 mm grid: True where a courtyard may be (inside, 1 mm from the edge)
GX0, GY0, GS = -130.0, -46.0, 0.5
mask = [[in_poly(GX0 + i * GS, GY0 + j * GS, outline) and edge_dist(GX0 + i * GS, GY0 + j * GS, outline) >= 1.0
         for j in range(int(92 / GS) + 1)] for i in range(int(260 / GS) + 1)]


# what THT pins must also avoid on the panel side: SMD pads there and the Korry cases
front = []
for ref, fp in k.placed.items():
    if not fp.IsFlipped():
        for pad in fp.Pads():
            if not pad.HasHole():
                bb = pad.GetBoundingBox()
                front.append((bb.GetX() / 1e6 - k.X0 - 1.0, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - 1.0,
                              (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + 1.0, k.Y0 - bb.GetY() / 1e6 + 1.0))
for p in geo["korry"]:
    front.append((min(x for x, _ in p) - 1.0, min(y for _, y in p) - 1.0, max(x for x, _ in p) + 1.0, max(y for _, y in p) + 1.0))


def inside(x1, y1, x2, y2):
    i1, i2 = int((x1 - GX0) / GS), int((x2 - GX0) / GS) + 1
    j1, j2 = int((y1 - GY0) / GS), int((y2 - GY0) / GS) + 1
    if i1 < 0 or j1 < 0 or i2 >= len(mask) or j2 >= len(mask[0]):
        return False
    return all(mask[i][j] for i in range(i1, i2 + 1) for j in (j1, j2)) and         all(mask[i][j] for i in (i1, i2) for j in range(j1, j2 + 1))


POWER = {"GND", "/+3V3", "/+5V_LED", "/+12V_SEC", "/+3V8", "/BL_RET"}


def target(ref):
    xs = []
    for pad in k.load(ref).Pads() if ref not in k.placed else k.placed[ref].Pads():
        n = pad.GetNetname()
        if not n or n in POWER:
            continue
        for r, fp in k.placed.items():
            if r == ref:
                continue
            for q in fp.Pads():
                if q.GetNetname() == n:
                    xs.append((q.GetPosition().x / 1e6 - k.X0, k.Y0 - q.GetPosition().y / 1e6))
    if not xs:
        return None
    return sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)


# RP2040-Zero (castellated, SMD) at the top centre, its USB-C pointing left at a clear
# zone for the head of a 90-degree USB-C plug: the cable leaves straight back to the hub.
for rot in (90, 270):
    zero = k.put("U1", 0.0, 27.0, rot=rot, back=True)
    pads = {p.GetNumber(): p.GetPosition() for p in zero.Pads()}
    usb_x = (pads["1"].x + pads["23"].x) / 2 / 1e6 - k.X0
    if usb_x < 0:
        break
occupied.append(k.rect_of(zero, pcbnew.B_CrtYd))
usb_y = k.Y0 - (pads["1"].y + pads["23"].y) / 2 / 1e6
edge = usb_x - 1.6                                          # module edge: pads 1/23 sit 1.6 mm inside it
USB_ZONE = (edge - 16.0, usb_y - 7.0, edge, usb_y + 7.0)    # 16 mm past the module edge, 14 mm wide
occupied.append(USB_ZONE)
k.rect(*USB_ZONE, STK, 0.15)
k.note("USB-C plug zone (back): 90-degree cable to the hub", USB_ZONE[0], USB_ZONE[3] + 1.5, STK, 1.0)
FIXED = {
         "J10": (100.0, 37.0, (0, 90)),      # power from the hub, top right
         "U8": (-55.0, 30.0, (0, 90)),       # 3.8 V LDO between the left-strip headers
         "U5": (-20.0, 30.0, (0, 90)),       # TCA9548A next to the Zero
         "U6": (-24.0, -32.0, (0, 90))}      # TLC5927 behind the Korry row
NEAR = {"C1": "U1", "C2": "U1", "C3": "U2", "C4": "U3", "C5": "U4", "C6": "U5", "C7": "U5",
        "C8": "U6", "C9": "U6", "C12": "U7", "C13": "U8", "C14": "U8", "C10": "J10", "C11": "J10"}
for ref, (X, Y, rots) in FIXED.items():
    k.pack(ref, X, Y, occupied + k.packed, inside, rots=rots, tht_extra=front)
for ref in ["U2", "U3", "U4", "RN1", "RN2", "RN3"]:
    t = target(ref) or (30.0, 30.0)
    k.pack(ref, *t, occupied + k.packed, inside, tht_extra=front)
rest = sorted((r for r in k.comps if r not in k.placed or (r in NEAR and r not in k.placed)), key=refkey)
for ref in rest:
    if ref in k.placed:
        continue
    if ref in NEAR:
        fp = k.placed[NEAR[ref]]
        t = (fp.GetPosition().x / 1e6 - k.X0, k.Y0 - fp.GetPosition().y / 1e6)
    else:
        t = target(ref) or (0.0, 0.0)
    k.pack(ref, *t, occupied + k.packed, inside, tht_extra=front)
print(f"{len(k.placed)} parts placed, none parked")
k.save()
