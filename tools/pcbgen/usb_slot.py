"""Cut the slot for the Zero's 90-degree USB-C plug into a routed EFIS section board.

    python.exe tools/pcbgen/usb_slot.py board.kicad_pcb [LED_REF ...]

The Zero (U1) lies flat on the back; the way its USB-C points comes from the footprint's
"USB-C" Fab text (EFIS: down, FCU: left). `--dry` lists what is in the way and stops. The centre of its
receptacle stands only 2.34 mm off the board's back face, so the body of any real plug
(5.5-6.5 mm thick) would sit on the board. A through slot under the plug lets the plug
body sink into the board: 13 mm wide on the receptacle's centre line, from 1.0 mm past the
module's USB-end edge (the receptacle mouth is 1.2 mm past it) 10.2 mm down, 1 mm corners.

Then:
  * each LED_REF (a front backlight LED in the way) moves to the nearest spot that keeps
    the efis_pcb.py rules (5.5 mm from other panel LEDs, 3 mm from front SMD pads,
    3.5 mm from plated holes, 3 mm from the Zero window, 3.5 mm from the edge) and
    1.0 mm of copper off the slot;
  * every track or via within 0.3 mm (the board's copper-to-edge rule) of the slot is
    removed, and so is whatever is left dangling (repeatedly), so that each net is back
    to whole islands. join_islands.py routes them again.
"""
import math, sys
import pcbnew

PCB = sys.argv[1]
LEDS = sys.argv[2:]
b = pcbnew.LoadBoard(PCB)
M, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(M(x), M(y))

def hits(b, tracks, t, x, y, layer, net):
    p = V(x, y)
    for o in tracks:
        if o is t or o.GetNetCode() != net:
            continue
        if o.GetClass() == "PCB_VIA":
            if o.HitTest(p, M(0.01)):
                return True
        elif o.GetLayer() == layer and o.HitTest(p, M(0.01)):
            return True
    for g in b.GetFootprints():
        for pd in g.Pads():
            if pd.GetNetCode() == net and pd.IsOnLayer(layer) and pd.HitTest(p, M(0.01)):
                return True
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetCode() == net and z.IsOnLayer(layer) and z.HitTestFilledArea(layer, p):
            return True
    return False


if LEDS[:1] == ["--dangle"]:
    # one clean-up pass, run as its own process: GND ends in a pour count as connected
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    tracks = list(b.GetTracks())
    ends = []
    for t in tracks:
        if t.GetClass() == "PCB_VIA":
            ends.append((t, [(T(t.GetPosition().x), T(t.GetPosition().y))]))
        else:
            ends.append((t, [(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]))
    dead = []
    for t, pts in ends:
        net = t.GetNetCode()
        if t.GetClass() == "PCB_VIA":
            # a via needs two things to join: tracks on it, pads, or pours
            x, y = pts[0]
            q = V(x, y)
            n = sum(1 for o in tracks if o is not t and o.GetNetCode() == net and o.GetClass() != "PCB_VIA"
                    and any(math.hypot(T(e.x) - x, T(e.y) - y) < T(t.GetWidth(pcbnew.F_Cu)) / 2
                            for e in (o.GetStart(), o.GetEnd())))
            n += sum(1 for g in b.GetFootprints() for pd in g.Pads() if pd.GetNetCode() == net and pd.HitTest(q, M(0.01)))
            n += sum(1 for z in b.Zones() for L in (pcbnew.F_Cu, pcbnew.B_Cu)
                     if not z.GetIsRuleArea() and z.GetNetCode() == net and z.IsOnLayer(L) and z.HitTestFilledArea(L, q))
            if n < 2:
                dead.append(t)
        elif not all(hits(b, tracks, t, x, y, t.GetLayer(), net) for x, y in pts):
            dead.append(t)
    for t in dead:
        b.Remove(t)
    b.Save(PCB)
    print("DEAD %d" % len(dead))
    sys.exit(0)

u = b.FindFootprintByReference("U1")
ux, uy = T(u.GetPosition().x), T(u.GetPosition().y)
# which way the USB-C points: the footprint's "USB-C" Fab text sits at its end
usbt = [g for g in u.GraphicalItems() if g.GetClass() == "PCB_TEXT" and g.GetText() == "USB-C"][0]
dx, dy = T(usbt.GetPosition().x) - ux, T(usbt.GetPosition().y) - uy
DX, DY = (int(math.copysign(1, dx)), 0) if abs(dx) > abs(dy) else (0, int(math.copysign(1, dy)))
EDGE = 11.75                                 # module edge at the USB end (module 18 x 23.5)
a0, a1 = EDGE + 1.0, EDGE + 11.2             # along the USB direction, from the module centre
if DX:
    xs = sorted((ux + DX * a0, ux + DX * a1)); SX0, SX1 = xs; SY0, SY1 = uy - 6.5, uy + 6.5
else:
    ys = sorted((uy + DY * a0, uy + DY * a1)); SY0, SY1 = ys; SX0, SX1 = ux - 6.5, ux + 6.5
RAD = 1.0
print("USB-C points (%d, %d); slot X %.2f..%.2f Y %.2f..%.2f (board)" % (DX, DY, SX0, SX1, SY0, SY1))
if "--dry" in LEDS:
    for g in b.GetFootprints():
        for L in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            c = g.GetCourtyard(L)
            if c.OutlineCount():
                bb = c.BBox()
                r = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
                if r[0] < SX1 + 0.3 and SX0 - 0.3 < r[2] and r[1] < SY1 + 0.3 and SY0 - 0.3 < r[3]:
                    print("  in the way:", g.GetReference(), g.GetValue(), b.GetLayerName(L), [round(v, 2) for v in r])
    sys.exit(0)

# ---- the slot on Edge.Cuts: 4 lines + 4 arcs
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        bb = d.GetBoundingBox()
        if T(bb.GetLeft()) >= SX0 - 0.01 and T(bb.GetRight()) <= SX1 + 0.01 and T(bb.GetTop()) >= SY0 - 0.01 and T(bb.GetBottom()) <= SY1 + 0.01:
            raise SystemExit("the slot is already there")


def line(x0, y0, x1, y1):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(M(0.1)); b.Add(s)


def arc(cx, cy, a0):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
    p = lambda a: V(cx + RAD * math.cos(math.radians(a)), cy + RAD * math.sin(math.radians(a)))
    s.SetArcGeometry(p(a0), p(a0 + 45), p(a0 + 90))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(M(0.1)); b.Add(s)


line(SX0 + RAD, SY0, SX1 - RAD, SY0)
line(SX1, SY0 + RAD, SX1, SY1 - RAD)
line(SX1 - RAD, SY1, SX0 + RAD, SY1)
line(SX0, SY1 - RAD, SX0, SY0 + RAD)
arc(SX1 - RAD, SY0 + RAD, 270)
arc(SX1 - RAD, SY1 - RAD, 0)
arc(SX0 + RAD, SY1 - RAD, 90)
arc(SX0 + RAD, SY0 + RAD, 180)

# a rule area over the slot and its 0.3 mm edge clearance: Freerouting's DSN does not see
# a cut inside the board (as ZERO_WINDOW for the Zero's window)
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetZoneName("USB_SLOT")
    z.SetLayer(L)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in ((SX0 - 0.3, SY0 - 0.3), (SX1 + 0.3, SY0 - 0.3), (SX1 + 0.3, SY1 + 0.3), (SX0 - 0.3, SY1 + 0.3)):
        o.Append(V(x, y))
    b.Add(z)


def rect_dist(x, y, x0=SX0, y0=SY0, x1=SX1, y1=SY1):
    return math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))


def seg_rect_dist(ax, ay, bx, by):
    if (SX0 <= ax <= SX1 and SY0 <= ay <= SY1) or (SX0 <= bx <= SX1 and SY0 <= by <= SY1):
        return 0.0
    n = max(2, int(math.hypot(bx - ax, by - ay) / 0.05))
    return min(rect_dist(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1))


# ---- move the LEDs in the way
def outline_segs():
    segs = []
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            segs.append((T(d.GetStart().x), T(d.GetStart().y), T(d.GetEnd().x), T(d.GetEnd().y)))
        else:
            pts = [d.GetStart()] + [p for p in (d.GetArcMid(),) if d.GetShape() == pcbnew.SHAPE_T_ARC] + [d.GetEnd()]
            bb = d.GetBoundingBox()
            if d.GetShape() not in (pcbnew.SHAPE_T_ARC,):
                x0, y0, x1, y1 = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())
                segs += [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]
            else:
                for p, q in zip(pts, pts[1:]):
                    segs.append((T(p.x), T(p.y), T(q.x), T(q.y)))
    return segs


def pseg(x, y, s):
    ax, ay, bx, by = s
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


edges = outline_segs()
win = [g for g in u.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
wbb = None
for g in win:
    bb = g.GetBoundingBox()
    r = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
    wbb = r if wbb is None else (min(wbb[0], r[0]), min(wbb[1], r[1]), max(wbb[2], r[2]), max(wbb[3], r[3]))
for ref in LEDS:
    f = b.FindFootprintByReference(ref)
    ox, oy = T(f.GetPosition().x), T(f.GetPosition().y)
    leds = [(T(g.GetPosition().x), T(g.GetPosition().y)) for g in b.GetFootprints()
            if g.GetValue() == "warm white" and g.GetReference() != ref]
    thts, smd = [], []
    for g in b.GetFootprints():
        if g.GetReference() == ref:
            continue
        for p in g.Pads():
            q = (T(p.GetPosition().x), T(p.GetPosition().y))
            if p.HasHole():
                thts.append(q)
            elif not g.IsFlipped():
                smd.append(q)
    # LED copper reach from its centre, at its rotation
    reach = max(T(p.GetBoundingBox().GetRight()) - ox for p in f.Pads()) if f.GetOrientationDegrees() in (0.0, 180.0) else 2.2
    padrel = []
    for p in f.Pads():
        bb = p.GetBoundingBox()
        padrel.append((T(bb.GetLeft()) - ox, T(bb.GetTop()) - oy, T(bb.GetRight()) - ox, T(bb.GetBottom()) - oy, p.GetNetCode()))
    copper = []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            r = T(t.GetWidth(pcbnew.F_Cu)) / 2
            x, y = T(t.GetPosition().x), T(t.GetPosition().y)
            copper.append((x - r, y - r, x + r, y + r, t.GetNetCode()))
        elif t.GetLayer() == pcbnew.F_Cu:
            w = T(t.GetWidth()) / 2
            ax, ay, bx, by = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
            n = max(1, int(math.hypot(bx - ax, by - ay) / 0.2))
            for k in range(n + 1):
                x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                copper.append((x - w, y - w, x + w, y + w, t.GetNetCode()))
    for g in b.GetFootprints():
        if g.GetReference() == ref:
            continue
        for p in g.Pads():
            if p.IsOnLayer(pcbnew.F_Cu):
                bb = p.GetBoundingBox()
                copper.append((T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()), p.GetNetCode()))
    best = None
    for i in range(-48, 49):
        for j in range(-48, 49):
            x, y = ox + i * 0.25, oy + j * 0.25
            if any(math.hypot(x - a, y - c) < 5.5 for a, c in leds):
                continue
            if any(math.hypot(x - a, y - c) < 3.5 for a, c in thts) or any(math.hypot(x - a, y - c) < 3.0 for a, c in smd):
                continue
            if rect_dist(x, y) < reach + 1.0 or rect_dist(x, y, *wbb) < 3.0:
                continue
            if min(pseg(x, y, s) for s in edges) < 3.5:
                continue
            d = math.hypot(x - ox, y - oy)
            if best is None or d < best[0]:
                best = (d, x, y)
    if best is None:
        raise SystemExit("no spot for %s" % ref)
    f.SetPosition(V(best[1], best[2]))
    # the board is routed: tracks and vias of other nets under the moved pads go too
    newpads = [(x0 + best[1], y0 + best[2], x1 + best[1], y1 + best[2], net) for x0, y0, x1, y1, net in padrel]
    under = []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            r = T(t.GetWidth(pcbnew.F_Cu)) / 2 + 0.3
            pts = [(T(t.GetPosition().x), T(t.GetPosition().y))]
        elif t.GetLayer() == pcbnew.F_Cu:
            r = T(t.GetWidth()) / 2 + 0.3
            ax, ay, bx, by = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
            n = max(1, int(math.hypot(bx - ax, by - ay) / 0.05))
            pts = [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n + 1)]
        else:
            continue
        if any(t.GetNetCode() != net and x0 - r < x < x1 + r and y0 - r < y < y1 + r
               for x0, y0, x1, y1, net in newpads for x, y in pts):
            under.append(t)
    for t in under:
        b.Remove(t)
    b.Save(PCB)
    b = pcbnew.LoadBoard(PCB)
    u = b.FindFootprintByReference("U1")
    print("%s moved %.2f mm: (%.2f, %.2f) -> (%.2f, %.2f) board, case X %.2f Y %.2f; %d tracks/vias under it removed" %
          (ref, best[0], ox, oy, best[1], best[2], best[1] - 150, 110 - best[2], len(under)))

# ---- rip up what the slot cuts (KiCad 10: after a Remove, GetTracks() returns untyped
# wrappers, so collect first, remove, save and reload between passes)
cut = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        x, y = T(t.GetPosition().x), T(t.GetPosition().y)
        d = rect_dist(x, y) - T(t.GetWidth(pcbnew.F_Cu)) / 2
    else:
        d = seg_rect_dist(T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)) - T(t.GetWidth()) / 2
    if d < 0.35:
        cut.append(t)
for t in cut:
    b.Remove(t)
print("removed %d tracks/vias at the slot" % len(cut))
b.Save(PCB)


# ---- dangling clean-up: one process per pass until nothing is left
import subprocess
total = 0
while True:
    r = subprocess.run([sys.executable, "-u", __file__, PCB, "--dangle"], capture_output=True, text=True)
    n = [int(l.split()[1]) for l in r.stdout.splitlines() if l.startswith("DEAD ")]
    if not n:
        raise SystemExit("dangling pass failed: " + r.stdout + r.stderr)
    total += n[0]
    if n[0] == 0:
        break
print("removed %d dangling tracks/vias" % total)
print("saved", PCB)
