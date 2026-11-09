"""Move the hPa/inHg Hall switch U7 of an EFIS section board under the ring magnet (2026-11-09).

    "C:/Program Files/KiCad/10.0/bin/python.exe" efis_move_u7.py EFIS_Left/EFIS_Left.kicad_pcb

efis_pcb.py put U7 at the panel's "HallChannel", which is the detent ball pocket
(r 13.8 straight below the shaft, as Pocket019 on the FCU), not where the magnet passes.

The BARO ring works as the FCU ALT ring, with the magnet at r 12 in the rotor. On the EFIS
the board under the rotor is crossed by front tracks (BL_RET, BARO_ENC_B, KORRY_LS) at the
"hPa" pointer angle (46.6 deg), so the magnet does not ride under the pointer here:
U7 goes to r 12, 100 deg (0 deg to the right, counter-clockwise, seen from the front): the
first place free on both boards, clear of the front tracks and of the halo LEDs at r 15.5,
+-25 and +-155 deg. The rotor carries the magnet 53.4 deg counter-clockwise of the pointer.
With the ring on "hPa" the magnet is over U7 and the input reads low; on "inHg" it has
moved 86.8 deg on (to 186.8 deg, 16.5 mm from U7), and it never comes near the detent ball
at 270 deg.

The board is already routed and edited by hand, so only this corner is redone:
* the tracks from U7's and C8's +3V3 / BARO_UNIT pads are removed back to the first
  junction or pad (the rest of each net stays as it is);
* U7 moves; its decoupling cap C8 (back side) moves to the nearest place behind it where
  its pads clear all copper, outside the push/pull disc zone (r 14, G-Switches only) and
  the pillar spacers;
* +3V3 and BARO_UNIT are routed again with astar_route.py. GND comes from the pours: refill,
  then gnd_islands.py for a pad left cut off.
"""
import math
import os
import subprocess
import sys
import pcbnew

PCB = os.path.abspath(sys.argv[1])
HERE = os.path.dirname(os.path.abspath(__file__))
KPY = sys.executable
mm, MM = pcbnew.FromMM, pcbnew.ToMM
R_MAG, ANG = 12.0, 100.0       # magnet radius; U7 angle, under the magnet on "hPa"
DISC = 14.0                    # back side: only the G-Switches inside this radius
SPACER = 3.0 + 0.3             # pillar spacer, Ø6, on the back round each stack hole
CLR = 0.3                      # C8 pads to other copper

b = pcbnew.LoadBoard(PCB)
stem = [d for d in b.GetDrawings() if d.GetLayerName() == "Edge.Cuts" and d.GetShape() == pcbnew.SHAPE_T_CIRCLE
        and abs(MM(d.GetRadius()) - 6.0) < 0.05]
assert len(stem) == 1, "expected one Ø12 stem hole"
BX, BY = MM(stem[0].GetCenter().x), MM(stem[0].GetCenter().y)
pillars = [(MM(f.GetPosition().x), MM(f.GetPosition().y)) for f in b.GetFootprints()
           if f.GetReference() in ("H6", "H7", "H8", "H9")]
assert len(pillars) == 4
u7, c8 = b.FindFootprintByReference("U7"), b.FindFootprintByReference("C8")

# ---- 1. move U7, park C8 off the board, and cut the copper left hanging -------------------
ux, uy = BX + R_MAG * math.cos(math.radians(ANG)), BY - R_MAG * math.sin(math.radians(ANG))   # KiCad y down
u7.SetPosition(pcbnew.VECTOR2I(mm(ux), mm(uy)))
c8.SetPosition(pcbnew.VECTOR2I(mm(BX), mm(BY - 200)))
NETS = {p.GetNetname() for f in (u7, c8) for p in f.Pads()} - {"GND"}
TOL = 1000                                   # 1 um


def prune(board, snapshot=None):
    """Drop, on NETS, every dangling track or via and every piece that reaches no pad.
    KiCad's own connectivity decides: it joins tracks only at their anchors."""
    tracks = [t for t in (snapshot or list(board.GetTracks())) if t.GetNetname() in NETS]
    gone = []
    while True:
        board.BuildConnectivity()
        c = board.GetConnectivity()
        live = [t for t in tracks if t not in gone]
        drop = []
        for t in live:
            if t.GetClass() == "PCB_VIA":
                lays = {o.GetLayer() for o in c.GetConnectedTracks(t) if o.GetClass() == "PCB_TRACK"}
                if len(c.GetConnectedPads(t)) == 0 and len(lays) < 2:      # DRC: joined on one layer only
                    drop.append(t)
            elif c.TestTrackEndpointDangling(t, False):
                drop.append(t)
        if not drop:
            for t in live:
                if t not in drop and not any(i.GetClass() == "PAD" for i in c.GetConnectedItems(t)):
                    drop.append(t)
        if not drop:
            break
        for t in drop:
            board.Remove(t)
        gone += drop
    return gone


snapshot = list(b.GetTracks())               # GetTracks() fails after a Remove (KiCad 10)
gone = prune(b, snapshot)
print("removed %d old segments and vias" % len(gone))
tracks = [t for t in snapshot if t not in gone]
allpads = [p for f in b.GetFootprints() for p in f.Pads()]

CLI = os.path.join(os.path.dirname(KPY), "kicad-cli.exe")


def drc_clean(pcb):
    """Remove what KiCad's DRC calls dangling on NETS, until it finds none."""
    import json
    import tempfile
    rep = os.path.join(tempfile.gettempdir(), "efis_move_u7_drc.json")
    for _ in range(10):
        subprocess.run([CLI, "pcb", "drc", "--refill-zones", "--format", "json", "-o", rep, pcb], capture_output=True)
        pts = [(i["pos"]["x"], i["pos"]["y"]) for v in json.load(open(rep))["violations"]
               if v["type"] in ("via_dangling", "track_dangling")
               for i in v["items"] if any(n in i["description"] for n in NETS)]
        if not pts:
            return
        bd = pcbnew.LoadBoard(pcb)
        tl = [t for t in bd.GetTracks() if t.GetNetname() in NETS]
        hit = []
        for x, y in pts:
            q = pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6))
            hit += [t for t in tl if t not in hit and t.HitTest(q, 2000)][:1]
        for t in hit:
            bd.Remove(t)
        bd.Save(pcb)
        print("  DRC: removed %d dangling items" % len(hit))


# ---- 2. C8 behind U7 -------------------------------------------------------------------------
def courtyard(f):
    bb = None
    for g in f.GraphicalItems():
        if g.GetLayerName() in ("F.Courtyard", "B.Courtyard"):
            if bb is None:
                bb = g.GetBoundingBox()
            else:
                bb.Merge(g.GetBoundingBox())
    return bb or f.GetBoundingBox(False)


edges = b.GetBoardEdgesBoundingBox()


def c8_free():
    cb = courtyard(c8)
    x0, y0, x1, y1 = MM(cb.GetX()), MM(cb.GetY()), MM(cb.GetRight()), MM(cb.GetBottom())
    if min(math.hypot(x - BX, y - BY) for x in (x0, (x0 + x1) / 2, x1) for y in (y0, (y0 + y1) / 2, y1)) < DISC:
        return False
    for px, py in pillars:     # circle against box
        if math.hypot(max(x0 - px, 0, px - x1), max(y0 - py, 0, py - y1)) < SPACER:
            return False
    if not all(edges.Contains(pcbnew.VECTOR2I(mm(x), mm(y))) for x in (x0, x1) for y in (y0, y1)):
        return False
    for f in b.GetFootprints():
        if f.GetReference() != "C8" and f.IsFlipped() and courtyard(f).Intersects(cb):
            return False
    for p in c8.Pads():                   # plain geometry: GetClearance() pops KiCad assert dialogs
        pb = p.GetBoundingBox()
        px0, py0, px1, py1 = MM(pb.GetX()), MM(pb.GetY()), MM(pb.GetRight()), MM(pb.GetBottom())

        def gap(x, y):
            return math.hypot(max(px0 - x, 0, x - px1), max(py0 - y, 0, y - py1))
        for t in tracks:
            if t.GetClass() == "PCB_VIA":
                if gap(MM(t.GetPosition().x), MM(t.GetPosition().y)) < MM(t.GetWidth(pcbnew.B_Cu)) / 2 + CLR:
                    return False
            elif t.GetLayer() == pcbnew.B_Cu:
                ax, ay, bx, by = MM(t.GetStart().x), MM(t.GetStart().y), MM(t.GetEnd().x), MM(t.GetEnd().y)
                n = max(2, int(math.hypot(bx - ax, by - ay) / 0.1) + 1)
                if min(gap(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n + 1)) < MM(t.GetWidth()) / 2 + CLR:
                    return False
        for q in allpads:
            if q.GetParentFootprint().GetReference() != "C8" and q.IsOnLayer(pcbnew.B_Cu):
                qb = q.GetBoundingBox()
                if math.hypot(max(MM(qb.GetX()) - px1, 0, px0 - MM(qb.GetRight())),
                              max(MM(qb.GetY()) - py1, 0, py0 - MM(qb.GetBottom()))) < CLR:
                    return False
    return True


cands = []
for r10 in range(140, 220, 2):
    for a in range(0, 360, 3):
        x = BX + r10 / 10 * math.cos(math.radians(a))
        y = BY - r10 / 10 * math.sin(math.radians(a))
        cands.append((math.hypot(x - ux, y - uy), x, y))
best = None
for d, x, y in sorted(cands):
    for rot in (0, 90, 45, 135):
        c8.SetOrientationDegrees(rot)
        c8.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        if c8_free():
            best = (d, x, y, rot)
            break
    if best:
        break
assert best, "no place for C8"
print("U7 at (%.2f, %.2f); C8 at (%.2f, %.2f) rot %d, %.1f mm from U7" % (ux, uy, best[1], best[2], best[3], best[0]))
C8_AT = c8.GetPosition()
c8.SetPosition(pcbnew.VECTOR2I(mm(BX), mm(BY - 200)))      # parked while U7 is routed
b.Save(PCB)
drc_clean(PCB)
if os.environ.get("NOROUTE"):
    sys.exit(0)


def route(ref, pad, w, clr):
    r = subprocess.run([KPY, os.path.join(HERE, "astar_route.py"), PCB, ref, pad, str(w), str(clr)],
                       capture_output=True, text=True)
    out = [l for l in r.stdout.splitlines() if l.startswith(("path", "saved", "NO PATH"))]
    print(ref, pad, " / ".join(out) or "?")


# ---- 3. route again: power at 0.4, the signal at 0.25 -------------------------------------
# U7 first, with C8 away, so its +3V3 reaches the rest of the net and not just C8's pad
route("U7", "1", 0.4, 0.25)
route("U7", "2", 0.25, 0.2)
b = pcbnew.LoadBoard(PCB)
b.FindFootprintByReference("C8").SetPosition(C8_AT)
b.Save(PCB)
route("C8", "1", 0.4, 0.25)

# astar_route.py stops on the first grid cell inside the target copper; KiCad joins a track
# only at an anchor (track end, via centre, pad), so close each such end to the anchor
b = pcbnew.LoadBoard(PCB)
tr = [t for t in b.GetTracks() if t.GetNetname() in NETS]
pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() in NETS]
added = 0
for t in [t for t in tr if t.GetClass() == "PCB_TRACK"]:
    for q in (t.GetStart(), t.GetEnd()):
        if any(p.HitTest(q, TOL) and p.IsOnLayer(t.GetLayer()) for p in pads if p.GetNetname() == t.GetNetname()):
            continue
        # in a round pad's bounding box but off the pad (the router marks pads by their box)
        near = [p for p in pads if p.GetNetname() == t.GetNetname() and p.IsOnLayer(t.GetLayer())
                and p.GetBoundingBox().Contains(q)]
        if near:
            s = pcbnew.PCB_TRACK(b)
            s.SetStart(q); s.SetEnd(near[0].GetPosition()); s.SetWidth(t.GetWidth()); s.SetLayer(t.GetLayer())
            s.SetNet(t.GetNet())
            b.Add(s)
            added += 1
            continue
        mates = [o for o in tr if o is not t and o.GetNetname() == t.GetNetname()
                 and (o.GetClass() == "PCB_VIA" or o.GetLayer() == t.GetLayer())]
        anchors = [o.GetPosition() for o in mates if o.GetClass() == "PCB_VIA"] +                   [e for o in mates if o.GetClass() == "PCB_TRACK" for e in (o.GetStart(), o.GetEnd())]
        if any((a - q).EuclideanNorm() <= TOL for a in anchors):
            continue
        inside = [o for o in mates if o.HitTest(q, 0)]
        if not inside:
            continue
        a = min(anchors, key=lambda a: (a - q).EuclideanNorm())
        if (a - q).EuclideanNorm() > mm(1.0):
            continue
        s = pcbnew.PCB_TRACK(b)
        s.SetStart(q); s.SetEnd(a); s.SetWidth(t.GetWidth()); s.SetLayer(t.GetLayer()); s.SetNet(t.GetNet())
        b.Add(s)
        added += 1
print("closed %d ends onto their anchors" % added)
b.Save(PCB)
b = pcbnew.LoadBoard(PCB)
print("removed %d leftover segments and vias" % len(prune(b)))
b.Save(PCB)
