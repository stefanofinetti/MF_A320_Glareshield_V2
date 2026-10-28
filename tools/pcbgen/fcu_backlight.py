"""Re-place the FCU panel backlight on the existing board, keeping everything else.

    python.exe tools/pcbgen/fcu_backlight.py fcu.net fcu_geo.json FCU/FCU.kicad_pcb

Use after the backlight strings change in the schematic (count, string length,
values). Every other part keeps its place and silkscreen. The script:
  * strips the routing and the GND pours (rule areas stay), as a re-route needs;
  * drops the panel LEDs (D107 and up) and their string resistors (R103 and up);
  * brings every pad net, value and field in line with the netlist;
  * places the panel LEDs again with the fcu_pcb.py method, now also clear of
    every front SMD pad and of the ALT ring rotor disc, in strings of STR;
  * packs the string resistors on the back, nearest their string.
Then route as in README.md (DSN, Freerouting, SES, fence, pour, DRC).
"""
import math, os, random, re, sys, json, tempfile
import pcbnew
from pcbkit import Kit, refkey

NET, GEO, PCB = sys.argv[1:4]
STR = 3                       # LEDs per panel string
geo = json.load(open(GEO))
# Kit creates a new board at its output path: point it at a scratch file, never at PCB.
# It must come before LoadBoard, or the new board's project invalidates the loaded one.
k = Kit(NET, os.path.join(tempfile.mkdtemp(), "scratch.kicad_pcb"))

def num(ref):
    m = re.match(r"([A-Z]+)(\d+)$", ref)
    return m.group(1), int(m.group(2))

# ---- 1. strip copper, drop the old panel strings ------------------------------------
# Done on the file text: removing items through pcbnew leaves the SWIG wrappers of every
# later GetFootprints()/GetArea() call untyped (KiCad 10).
def blocks(text, pat):
    out = []
    for m in re.finditer(pat, text):
        i, d = m.start(), 0
        for j in range(i, len(text)):
            if text[j] == "(":
                d += 1
            elif text[j] == ")":
                d -= 1
                if d == 0:
                    out.append((i, j + 1)); break
    return out

t = open(PCB, encoding="utf-8").read()
cut = []
for pat in (r"\n\t\(segment\b", r"\n\t\(arc\b", r"\n\t\(via\b", r"\n\t\(zone\b"):
    for a, e in blocks(t, pat):
        if "zone" in pat and "(keepout" in t[a:e]:
            continue
        cut.append((a, e))
for a, e in blocks(t, r"\n\t\(footprint "):
    ref = re.search(r'\(property "Reference" "([^"]+)"', t[a:e]).group(1)
    p, n = num(ref)
    if (p == "D" and n >= 107) or (p == "R" and n >= 103) or ref not in k.comps:
        cut.append((a, e))
for a, e in sorted(cut, reverse=True):
    t = t[:a] + t[e:]
open(PCB, "w", encoding="utf-8", newline="\n").write(t)
print(f"stripped {len(cut)} items")
b = pcbnew.LoadBoard(PCB)
k.board = b

# ---- 2. nets, values and fields from the netlist ------------------------------------
k.nets = {}
for name in sorted(set(k.pinnet.values())):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
    k.nets[name] = ni
k.placed = {}
for fp in b.GetFootprints():
    ref = fp.GetReference(); c = k.comps[ref]
    fp.SetValue(c["value"])
    for f in fp.GetFields():
        if f.GetName() == "Description":
            f.SetText(c["desc"])
    for pad in fp.Pads():
        n = k.pinnet.get((ref, pad.GetNumber()))
        pad.SetNet(k.nets[n] if n else b.FindNet(""))
    k.placed[ref] = fp

# ---- 3. panel LEDs under the legends (method of fcu_pcb.py) -------------------------
panel = sorted((r for r in k.comps if num(r)[0] == "D" and num(r)[1] >= 107), key=refkey)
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

def P(v):
    return v.x / 1e6 - k.X0, k.Y0 - v.y / 1e6
thts, smd_front = [], []
for fp in b.GetFootprints():
    for pad in fp.Pads():
        if pad.HasHole():
            thts.append(P(pad.GetPosition()))
        elif not fp.IsFlipped():
            smd_front.append(P(pad.GetPosition()))
walls = [[tuple(q) for q in wp] for wp in geo["korry"]]
outline = [tuple(p) for p in geo["outline"][0]]
AX, AY = sorted(geo["knob_holes"])[2][:2]          # ALT shaft: its ring rotor (R 14.3) rides at -8 ... -10.5
ROTOR = 14.3 + 1.0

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
    if any(math.hypot(x - X, y - Y) < r + 2.5 for X, Y, r in geo["knob_holes"]):
        return False
    if math.hypot(x - AX, y - AY) < ROTOR:
        return False
    if any(math.hypot(x - X, y - Y) < r + 1.5 for X, Y, r in geo["button_holes"]):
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
spots.sort(key=lambda q: (q[0], q[1]))
for s in range(0, len(spots), STR):
    grp = sorted(spots[s:s + STR], key=lambda q: -q[1])
    for r, (x, y) in zip(panel[s:s + STR], grp):
        k.put(r, x, y)
print(f"{len(spots)} panel LEDs placed, strings of {STR}")

# ---- 4. string resistors on the back, nearest their string --------------------------
occupied = []
for X, Y, _ in geo["knob_holes"]:
    occupied.append((X - 16, Y - 16, X + 16, Y + 16))
for X, Y, _ in geo["bosses"]:
    occupied.append((X - 3.5, Y - 3.5, X + 3.5, Y + 3.5))
for ref, fp in k.placed.items():
    if fp.IsFlipped():
        occupied.append(k.rect_of(fp, pcbnew.B_CrtYd))
    for pad in fp.Pads():
        if pad.HasHole():
            bb = pad.GetBoundingBox()
            occupied.append((bb.GetX() / 1e6 - k.X0 - 0.3, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - 0.3,
                             (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + 0.3, k.Y0 - bb.GetY() / 1e6 + 0.3))
GX0, GY0, GS = -130.0, -46.0, 0.5
mask = [[in_poly(GX0 + i * GS, GY0 + j * GS, outline) and edge_dist(GX0 + i * GS, GY0 + j * GS, outline) >= 1.0
         for j in range(int(92 / GS) + 1)] for i in range(int(260 / GS) + 1)]
for fp in b.GetFootprints():                        # board windows (the Zero) are not courtyard space
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.Edge_Cuts:
            bb = g.GetBoundingBox()
            occupied.append((bb.GetX() / 1e6 - k.X0 - 1, k.Y0 - (bb.GetY() + bb.GetHeight()) / 1e6 - 1,
                             (bb.GetX() + bb.GetWidth()) / 1e6 - k.X0 + 1, k.Y0 - bb.GetY() / 1e6 + 1))

def inside(x1, y1, x2, y2):
    i1, i2 = int((x1 - GX0) / GS), int((x2 - GX0) / GS) + 1
    j1, j2 = int((y1 - GY0) / GS), int((y2 - GY0) / GS) + 1
    if i1 < 0 or j1 < 0 or i2 >= len(mask) or j2 >= len(mask[0]):
        return False
    return all(mask[i][j] for i in range(i1, i2 + 1) for j in (j1, j2)) and \
        all(mask[i][j] for i in (i1, i2) for j in range(j1, j2 + 1))

POWER = {"GND", "/+3V3", "/+5V_LED", "/+12V_SEC", "/+3V8", "/BL_RET"}
for ref in sorted((r for r in k.comps if r not in k.placed), key=refkey):
    xs = []
    for pad in k.load(ref).Pads():
        n = pad.GetNetname()
        if n and n not in POWER:
            for r, fp in k.placed.items():
                if r != ref:
                    xs += [P(q.GetPosition()) for q in fp.Pads() if q.GetNetname() == n]
    t = (sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)) if xs else (0.0, 0.0)
    k.pack(ref, *t, occupied + k.packed, inside)
missing = set(k.comps) - set(fp.GetReference() for fp in b.GetFootprints())
if missing:
    raise SystemExit(f"not placed: {sorted(missing)}")
b.Save(PCB)
print(f"saved {PCB}: {len(list(b.GetFootprints()))} footprints")
