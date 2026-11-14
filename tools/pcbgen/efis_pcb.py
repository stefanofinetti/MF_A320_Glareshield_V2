"""EFIS section board, Captain (EFIS_Left) or F/O (EFIS_Right): outline, holes, every part.

  "C:/Program Files/KiCad/10.0/bin/python.exe" efis_pcb.py <netlist> <geo.json> <out.kicad_pcb>

geo.json comes from efis_export.py run on that side's panel; the side follows from it
(BARO left of centre = Captain). As on the FCU the KiCad top side faces the panel, so the
top view is the front view; panel coordinates map to KiCad as x = 150 + X, y = 110 - Y,
and the drill origin is the panel origin (STEP with --drill-origin, link at Z -14.6).
The F/O board puts each block at its mirrored X, unmirrored, as the panel does.
Regenerating overwrites the board: once it is edited by hand, the .kicad_pcb is the source.
"""
import json, math, random, sys
import pcbnew
from pcbkit import Kit, refkey, EDGE, LEG, KOR, OLED, STK

NET, GEO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
geo = json.load(open(GEO))
BX, BY = geo["baro"]
s = 1 if BX < 0 else -1                      # +1 Captain, -1 F/O
STR = 3                                      # LEDs per panel string, as the backlight sheet
# The back board (EFIS_Back) lies under this board, its front edge 4.9 mm behind our back
# face. Where it sits along X follows its SATA socket J1. The real 15 cm cable sticks out
# 95 mm from the FCU case's RIGHT side to the far end of its plug head (measured 2026-11-13);
# both cables are 181 mm head to head, and the FCU's pockets end 84.4 (left) and 88.4 mm (right)
# from their flanks: so the pocket ends are 181.8 apart on both joints, J1 94 mm from the
# FCU-side flank on the Captain's unit (X -17.5) and 90 mm on the F/O's (X +13.5), 2026-11-14
# (see case_efis.py), at -14 on the board; the board is translated, never mirrored. The routed
# boards were placed with J1 at 92 mm: J6 is 2 mm off the back board's J3 (a cable, no
# matter); the back board's new place was checked. Since 2026-11-14 each unit has its own
# back board (EFIS_Back_L / _R, efis_back_layout.py): J1 as above, J2 at X -13.0 (Captain)
# and +12.0 (F/O), checked against this board with efis_clearance.py; the zone below is the
# one these boards were placed with.
SATA_X = -17.5 if s == 1 else 13.5
BACK_C = SATA_X + 14.0                       # back board centre
J2X, J3X = BACK_C - 14.0, BACK_C + 10.0      # its USB-A to the Zero and its power header
TALL_Y = -10.0                               # back parts taller than 4.5 mm stay above this Y:
TALL = {"C12", "C13", "J6", "RN1", "RN2", "RN3", "RN4"}     # below it the back board is 4.9 mm away
USB_A = (J2X - 10.0, -46.0, J2X + 10.0, 8.0)  # and out of the straight USB-A plug rising from J2
k = Kit(NET, OUT)
k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))

def simplify(pts, eps=0.01):
    """Douglas-Peucker: the export samples every 0.2 mm, and Freerouting fails on the
    hundreds of nearly collinear corners of the sloping top edge (F/O board)."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    L = math.hypot(bx - ax, by - ay) or 1e-9
    d = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / L for x, y in pts[1:-1]]
    i = max(range(len(d)), key=d.__getitem__) + 1
    if d[i - 1] <= eps:
        return [pts[0], pts[-1]]
    return simplify(pts[:i + 1], eps)[:-1] + simplify(pts[i:], eps)


raw = [tuple(p) for p in geo["outline"][0]]
if raw[0] == raw[-1]:
    raw = raw[:-1]
far = max(range(len(raw)), key=lambda i: math.hypot(raw[i][0] - raw[0][0], raw[i][1] - raw[0][1]))
outline = simplify(raw[:far + 1])[:-1] + simplify(raw[far:] + [raw[0]])[:-1]      # a closed loop: two halves
k.poly(outline, EDGE)
k.circle(BX, BY, 6.0, EDGE)                  # BARO stem, Ø12 as the FCU shafts
for p in geo["legends"]:
    k.poly(p, LEG, 0.05)
for p in geo["korry"]:
    k.poly(p, KOR, 0.1)
for p in geo["glass_pocket"]:
    k.poly(p, OLED, 0.1)
k.circle(BX, BY, 14.0, STK, 0.1)
k.note("disc zone", BX - 3, BY - 15.5, STK, 1.0)
k.note("Dwgs.User = panel legends · Cmts.User = Korry walls (copper + vias under them, no pads) · "
       "Eco1.User = glass pocket · Eco2.User = BARO disc Ø26 + 1 mm, back side: G-Switches only",
       -75, -50, LEG, 1.2)

# ---- holes: H1-H5 panel bosses, H6-H9 BARO stack pillars ------------------------------
near_baro = lambda b: math.hypot(b[0] - BX, b[1] - BY) < 20
bosses = sorted(b for b in geo["bosses"] if not near_baro(b))
pillars = sorted((b for b in geo["bosses"] if near_baro(b)), key=lambda b: (-b[1], b[0]))
for i, (X, Y, _) in enumerate(bosses + pillars):
    k.put(f"H{i + 1}", X, Y)

# ---- Korry: switch at the cavity centre, green bar above, legend LED below ---------------
cav = []
for p in geo["korry"]:
    xs, ys = [x for x, _ in p], [y for _, y in p]
    if abs(max(xs) - min(xs) - 17.2) < 0.2 and abs(max(ys) - min(ys) - 13.2) < 0.2:
        cav.append(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2))
top = sorted((c for c in cav if c[1] > 0), key=lambda c: s * c[0])
low = sorted((c for c in cav if c[1] < 0), key=lambda c: s * c[0])
KORRY = dict(zip(["CSTR", "WPT", "VORD", "NDB", "ARPT"], top)) | dict(zip(["FD", "LS"], low))
assert len(KORRY) == 7, cav
for name, (X, Y) in KORRY.items():
    k.put(k.one(f"KORRY {name}"), X, Y)
    k.put(k.one(f"green {name}"), X, Y + 3.9)
    k.put(k.one(f"warm white {name}"), X, Y - 3.9)

# ---- rotaries and levers, on the panel side (their bodies stand in the diffuser) ---------
# The ADR rotary as it comes: seen from the front its locating tab (about 2 x 1, lying
# horizontal) is left of the shaft, pin 1 just above the tab and the positions run
# clockwise (the user, on the part, 2026-11-03). Position 1, against the stop, is pin 1
# at 157.5 degrees: the printed knob's pointer is set to show LS / 10 there.
MODE, RANGE = sorted(geo["rotaries"], key=lambda c: s * c[0])
k.put("SW8", *MODE)
k.put("SW9", *RANGE)
# Lever 1 is the left one on both panels. A toggle connects the terminal opposite its
# lever, so pin 1 (ADF, lever to the left) goes on the right: turned 180 degrees.
L1, L2 = sorted(geo["levers"])
k.put("SW10", *L1, rot=180)
k.put("SW11", *L2, rot=180)

# ---- BARO: Hall switch under its channel, PULL pair and stack headers on the back --------
# geo["hall"] is the panel's "HallChannel", which is the detent ball pocket, not the magnet's
# path: U7 goes to r 12, 100 deg from the shaft, under the magnet when the ring is on hPa
# (efis_move_u7.py moved it there on the routed boards, 2026-11-09)
k.put("U7", BX + 12.0 * math.cos(math.radians(100)), BY + 12.0 * math.sin(math.radians(100)))
# The PULL pair sits left and right of the shaft, turned 90 degrees (on the FCU it is above
# and below): the Hall channel is right under the shaft and the lower switch's pins hit it.
# The disc is round, so it is held level the same way.
k.put("SW12", BX - 10.0, BY, rot=90, back=True)
k.put("SW13", BX + 10.0, BY, rot=90, back=True)
k.put("J2", BX - 5.0, BY + 18.5, rot=90, back=True)     # BARO ENC, as the FCU stacks
k.put("J7", BX + 5.0, BY + 18.5, rot=90, back=True)     # BARO PUSH

# ---- OLED carrier header: body on the panel side, its pins into the carrier ---------------
# The glass pocket is the glass plus 1.75 a side and 1.65 below (FPC fold), 0.55 above.
gp = geo["glass_pocket"][0]
GX = (min(x for x, _ in gp) + max(x for x, _ in gp)) / 2
GY = min(y for _, y in gp) + 1.65 + 23.0 / 2
CARRIER_DX = 15.0                            # right of the glass centre (seen from the front),
k.put("J1", GX + CARRIER_DX, GY + 0.5)       # clear of the FPC end (22 wide, centred); pin 1 up
k.rect(GX - 17.25, GY - 11.5, GX + 17.25, GY + 11.5, OLED, 0.15)
k.note("OLED_Carrier_1 = the glass, header 15.0 right of its centre", GX - 17, GY + 13, OLED, 1.0)

# ---- geometry helpers ------------------------------------------------------------------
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


def P(v):
    return v.x / 1e6 - k.X0, k.Y0 - v.y / 1e6


def box(bb, grow=0.0):
    return (bb.GetX() / 1e6 - k.X0 - grow, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - grow,
            (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + grow, k.Y0 - bb.GetY() / 1e6 + grow)


# ---- RP2040-Zero on the back, between MODE and RANGE and below the Korry walls ------------
# Its USB-C points down: a 90-degree USB-C plug leaves straight back, down to the back
# board's USB-A. Placed before the LEDs, so they keep clear of its castellated pins.
ZX, ZY = s * 27.0, 2.5
k.put("U1", ZX, ZY, back=True)               # flip it once: a flip turns the orientation into 180 - rot
for rot in (0, 90, 180, 270):
    zero = k.put("U1", ZX, ZY, rot=rot, back=True)
    pads = {p.GetNumber(): p.GetPosition() for p in zero.Pads()}
    (ux, uy), (vx, vy) = P(pads["1"]), P(pads["23"])
    if abs(ux - vx) > abs(uy - vy) and (uy + vy) / 2 < ZY:
        break
edge = (uy + vy) / 2 - 1.6                   # module edge: pads 1/23 sit 1.6 mm inside it
USB_ZONE = ((ux + vx) / 2 - 7.0, edge - 16.0, (ux + vx) / 2 + 7.0, edge)
k.rect(*USB_ZONE, STK, 0.15)
k.note("USB-C plug zone (back): 90-degree cable down to the back board", USB_ZONE[0], USB_ZONE[1] - 1.5, STK, 1.0)

# bodies standing on the panel side, as boxes: the rotaries (Ø18.6), the levers
# (12.7 x 6.86), the carrier header, the Zero's window; an LED centre keeps 3 mm from
# them (its pads reach 2.2 mm out)
bodies = [(X - 9.3, Y - 9.3, X + 9.3, Y + 9.3) for X, Y in (MODE, RANGE)]
bodies += [(X - 6.35, Y - 3.43, X + 6.35, Y + 3.43) for X, Y in (L1, L2)]
bodies.append(k.rect_of(k.placed["J1"], pcbnew.F_CrtYd))
bodies += [box(g.GetBoundingBox()) for g in k.placed["U1"].GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]

# ---- panel backlight under the legends (the FCU method) -----------------------------------
panel = sorted((r for r in k.comps if k.comps[r]["value"] == "warm white"), key=refkey)
bins = {}
for x, y, a in geo["legend_samples"]:
    key = (round(x), round(y))
    bx, by, ba = bins.get(key, (0.0, 0.0, 0.0))
    bins[key] = (bx + x * a, by + y * a, ba + a)
pts = [(bx / ba, by / ba, ba) for bx, by, ba in bins.values() if ba > 0]


def kmeans(seed):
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
thts, smd_front = [], []
for fp in k.placed.values():
    for pad in fp.Pads():
        if pad.HasHole():
            thts.append(P(pad.GetPosition()))
        elif not fp.IsFlipped():
            smd_front.append(P(pad.GetPosition()))
walls = [[tuple(q) for q in wp] for wp in geo["korry"]]
gpoly = [tuple(q) for q in gp]
ROTOR = 14.3 + 1.0                           # the BARO ring rotor, as the FCU ALT (Z -8 ... -10.5)


def free(x, y, taken):
    if not in_poly(x, y, outline) or edge_dist(x, y, outline) < 3.5:
        return False
    if any(math.hypot(x - px, y - py) < 3.5 for px, py in thts):
        return False
    if any(math.hypot(x - px, y - py) < 3.0 for px, py in smd_front):
        return False
    for wp in walls:
        if in_poly(x, y, wp) or edge_dist(x, y, wp) < 3.5:
            return False
    if math.hypot(x - BX, y - BY) < ROTOR:
        return False
    if any(b[0] - 3.0 < x < b[2] + 3.0 and b[1] - 3.0 < y < b[3] + 3.0 for b in bodies):
        return False
    if in_poly(x, y, gpoly) or edge_dist(x, y, gpoly) < 2.5:          # under the glass: no legend
        return False
    if any(math.hypot(x - X, y - Y) < r + 3.0 for X, Y, r in geo["bosses"]):
        return False
    return all(math.hypot(x - tx, y - ty) >= 5.5 for tx, ty in taken)


spots = []
order = sorted(range(len(cent)), key=lambda i: -sum(a for x, y, a in pts
                                                    if math.hypot(x - cent[i][0], y - cent[i][1]) < 5))
for i in order:
    cx, cy = cent[i]
    # up to 20 mm: the BARO halo's cluster sits between the ring rotor and the FD/LS cases
    cands = sorted(((cx + dx * 0.5, cy + dy * 0.5) for dx in range(-40, 41) for dy in range(-40, 41)),
                   key=lambda q: math.hypot(q[0] - cx, q[1] - cy))
    spot = next((q for q in cands if free(q[0], q[1], spots)), None)
    if spot is None:
        raise SystemExit(f"no free spot within 20 mm of legend cluster at {cent[i]}")
    spots.append(spot)
spots.sort(key=lambda q: (q[0], q[1]))
for n in range(0, len(spots), STR):
    grp = sorted(spots[n:n + STR], key=lambda q: -q[1])
    for r, (x, y) in zip(panel[n:n + STR], grp):
        k.put(r, x, y)
moved = max(min(math.hypot(a[0] - b[0], a[1] - b[1]) for b in spots) for a in cent)
print(f"{len(spots)} panel LEDs, strings of {STR}; farthest from its legend cluster {moved:.1f} mm")

# ---- back side: the logic ------------------------------------------------------------------
occupied = [(BX - 16, BY - 16, BX + 16, BY + 16)]                  # the push/pull stack
for X, Y, _ in geo["bosses"]:
    occupied.append((X - 3.5, Y - 3.5, X + 3.5, Y + 3.5))          # screw heads and pillars
occupied.append(USB_ZONE)
for p in k.placed["U1"].GraphicalItems():    # the Zero's window is not courtyard space
    if p.GetLayer() == pcbnew.Edge_Cuts:
        occupied.append(box(p.GetBoundingBox(), 1.0))
for ref, fp in k.placed.items():
    if fp.IsFlipped():
        occupied.append(k.rect_of(fp, pcbnew.B_CrtYd))
    for pad in fp.Pads():
        if pad.HasHole():                                           # pins come through
            occupied.append(box(pad.GetBoundingBox(), 0.3))
GX0, GY0, GS = -78.0, -46.0, 0.5
mask = [[in_poly(GX0 + i * GS, GY0 + j * GS, outline) and edge_dist(GX0 + i * GS, GY0 + j * GS, outline) >= 1.0
         and math.hypot(GX0 + i * GS - BX, GY0 + j * GS - BY) >= 7.0
         for j in range(int(92 / GS) + 1)] for i in range(int(156 / GS) + 1)]
front = []                                   # THT pins also avoid the panel-side SMD pads and parts
for ref, fp in k.placed.items():
    if not fp.IsFlipped():
        for pad in fp.Pads():
            if not pad.HasHole():
                front.append(box(pad.GetBoundingBox(), 1.0))
for p in geo["korry"]:
    front.append((min(x for x, _ in p) - 1.0, min(y for _, y in p) - 1.0, max(x for x, _ in p) + 1.0, max(y for _, y in p) + 1.0))
front += bodies


def inside(x1, y1, x2, y2):
    i1, i2 = int((x1 - GX0) / GS), int((x2 - GX0) / GS) + 1
    j1, j2 = int((y1 - GY0) / GS), int((y2 - GY0) / GS) + 1
    if i1 < 0 or j1 < 0 or i2 >= len(mask) or j2 >= len(mask[0]):
        return False
    return all(mask[i][j] for i in range(i1, i2 + 1) for j in (j1, j2)) and \
        all(mask[i][j] for i in (i1, i2) for j in range(j1, j2 + 1))


def inside_high(x1, y1, x2, y2):
    a = USB_A
    clear = not (x1 < a[2] and a[0] < x2 and y1 < a[3] and a[1] < y2)
    return y1 > TALL_Y and clear and inside(x1, y1, x2, y2)


POWER = {"GND", "/+3V3", "/+5V_LED", "/+12V_SEC", "/+3V8", "/BL_RET"}


def target(ref):
    xs = []
    fp = k.placed.get(ref) or k.load(ref)
    for pad in fp.Pads():
        n = pad.GetNetname()
        if not n or n in POWER:
            continue
        for r, q in k.placed.items():
            if r != ref:
                xs += [P(p.GetPosition()) for p in q.Pads() if p.GetNetname() == n]
    if not xs:
        return None
    return sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)


def pack(ref, X, Y, rots=(0, 90)):
    k.pack(ref, X, Y, occupied + k.packed, inside_high if ref in TALL else inside, rots=rots, tht_extra=front)


k.rect(*USB_A, STK, 0.1)
k.note("back board USB-A plug: low parts only", USB_A[0], USB_A[1] + 2, STK, 1.0)
FIXED = {"J6": (J3X, -4.0),                  # power from the back board's J3, just above TALL_Y
         "U6": (s * 25.0, 14.0),             # TLC5927 under the Korry row
         "U8": (GX + CARRIER_DX, GY - 9.0)}    # 3.8 V LDO by the carrier header
# decoupling by its IC (C2-C8 and C14 are all 100 nF on +3V3, C1/C3/C9 10 uF)
NEAR = {"C1": "U1", "C2": "U2", "C4": "U3", "C5": "U4", "C6": "U5", "C7": "U6", "C3": "U6", "C8": "U7",
        "C9": "J1", "C14": "J1", "C16": "J1", "C15": "U8", "C12": "J6", "C13": "J6"}
for ref, (X, Y) in FIXED.items():
    pack(ref, X, Y)
for ref in ["U2", "U3", "U4", "U5", "RN1", "RN2", "RN3", "RN4"]:
    pack(ref, *(target(ref) or (s * 10.0, 10.0)))
for ref in sorted((r for r in k.comps if r not in k.placed), key=refkey):
    if ref in NEAR:
        t = P(k.placed[NEAR[ref]].GetPosition())
    else:
        t = target(ref) or (0.0, 0.0)
    pack(ref, *t)
print(f"EFIS {'L' if s > 0 else 'R'}: {len(k.placed)} parts placed")
k.save()
