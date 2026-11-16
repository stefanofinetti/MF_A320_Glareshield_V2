"""Add length to one track segment with a trombone meander (USB pair length matching).

    python.exe meander.py BOARD NET X1,Y1 X2,Y2 EXTRA [SIDE] [AMP] [PITCH]

Finds the straight segment of NET between X1,Y1 and X2,Y2 (mm, either order) and replaces
its middle with rectangular bumps of height AMP (default 0.9 mm) on side SIDE (+1 left of
the X1->X2 direction, -1 right; default: try both, keep the one that fits). PITCH is the
centre distance between neighbouring meander legs (default 0.7). The number of bumps is
the least that gives EXTRA mm; the last bump is cut down so the added length is EXTRA
within 0.05 mm. AMP is tried first, then smaller down to 0.3 mm. MAXFIT=1 (env) only prints
the most length each side can take. Every new track is checked against the other nets' copper on its layer
(tracks, vias, pads) with the board's clearance CLR (env, default 0.2) before anything is
written; when it does not fit it prints why and leaves the board as it was.
Turn the bumps away from the pair mate, so the coupling is lost over the meander only.
"""
import pcbnew, math, sys, os

f, netname = sys.argv[1], sys.argv[2]
P1 = [float(v) for v in sys.argv[3].split(',')]
P2 = [float(v) for v in sys.argv[4].split(',')]
EXTRA = float(sys.argv[5])
SIDES = [int(sys.argv[6])] if len(sys.argv) > 6 and sys.argv[6] in ('1', '-1', '+1') else [1, -1]
AMP = float(sys.argv[7]) if len(sys.argv) > 7 else 0.9
PITCH = float(sys.argv[8]) if len(sys.argv) > 8 else 0.7
CLR = float(os.environ.get("CLR", "0.2"))
mm = pcbnew.ToMM

b = pcbnew.LoadBoard(f)
net = b.FindNet(netname).GetNetCode()
seg = None
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK" or t.GetNetCode() != net: continue
    s = (mm(t.GetStart().x), mm(t.GetStart().y)); e = (mm(t.GetEnd().x), mm(t.GetEnd().y))
    for a, c in ((s, e), (e, s)):
        if math.hypot(a[0] - P1[0], a[1] - P1[1]) < 0.03 and math.hypot(c[0] - P2[0], c[1] - P2[1]) < 0.03:
            seg = t; A, B = a, c
if seg is None: sys.exit("no %s segment from %s to %s" % (netname, sys.argv[3], sys.argv[4]))
W = mm(seg.GetWidth()); layer = seg.GetLayer()
L = math.hypot(B[0] - A[0], B[1] - A[1])
ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L

def build(side, amp, EXTRA=EXTRA):
    nx, ny = -uy * side, ux * side   # +1: left of A->B in KiCad coordinates (y down) seen on screen
    nfull = int(EXTRA // (2 * amp))
    rest = EXTRA - nfull * 2 * amp
    bumps = [amp] * nfull + ([rest / 2] if rest > 0.05 else [])
    span = len(bumps) * 2 * PITCH - PITCH       # each bump: up leg, PITCH along, down leg, PITCH gap
    if span > L - 2 * PITCH: return None, "segment %.2f mm too short for %d bumps (%.2f mm)" % (L, len(bumps), span)
    t0 = (L - span) / 2
    pts = [A]
    t = t0
    for h in bumps:
        p = (A[0] + ux * t, A[1] + uy * t)
        pts += [p, (p[0] + nx * h, p[1] + ny * h)]
        t += PITCH
        p = (A[0] + ux * t, A[1] + uy * t)
        pts += [(p[0] + nx * h, p[1] + ny * h), p]
        t += PITCH
    pts.append(B)
    return pts, None

def segdist(a, c, x, y):
    dx, dy = c[0] - a[0], c[1] - a[1]; LL = dx * dx + dy * dy
    t = 0 if LL == 0 else max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / LL))
    return math.hypot(x - (a[0] + t * dx), y - (a[1] + t * dy))

def segseg(a, c, p, q):
    # distance between two segments (they are never crossing here unless that is the fault)
    def inter(a, c, p, q):
        d = lambda o, r, s: (r[0] - o[0]) * (s[1] - o[1]) - (r[1] - o[1]) * (s[0] - o[0])
        return d(a, c, p) * d(a, c, q) < 0 and d(p, q, a) * d(p, q, c) < 0
    if inter(a, c, p, q): return 0.0
    return min(segdist(a, c, *p), segdist(a, c, *q), segdist(p, q, *a), segdist(p, q, *c))

obst = []   # (kind, geometry, half width, label)
for t in b.GetTracks():
    if t.GetNetCode() == net: continue
    if t.GetClass() == "PCB_TRACK":
        if t.GetLayer() != layer: continue
        obst.append(("s", ((mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))), mm(t.GetWidth()) / 2, t.GetNetname()))
    else:
        obst.append(("c", (mm(t.GetPosition().x), mm(t.GetPosition().y)), mm(t.GetWidth(layer)) / 2, "via " + t.GetNetname()))
for fp in b.GetFootprints():
    for p in fp.Pads():
        if not p.IsOnLayer(layer) or (p.GetNetCode() == net and net != 0): continue
        poly = p.GetEffectivePolygon(layer).Outline(0)
        ring = [(mm(poly.CPoint(k).x), mm(poly.CPoint(k).y)) for k in range(poly.PointCount())]
        obst.append(("p", ring, 0.0, "%s.%s %s" % (fp.GetReference(), p.GetNumber(), p.GetNetname())))

def inside(ring, x, y):
    c = False
    for k in range(len(ring)):
        (x1, y1), (x2, y2) = ring[k], ring[k - 1]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c

def check(pts):
    worst = (9, "")
    for k in range(len(pts) - 1):
        a, c = pts[k], pts[k + 1]
        for kind, g, hw, lab in obst:
            if kind == "s": d = segseg(a, c, g[0], g[1]) - hw
            elif kind == "c": d = segdist(a, c, *g) - hw
            else:
                if inside(g, *a) or inside(g, *c): d = -1
                else: d = min(segseg(a, c, g[i], g[i - 1]) for i in range(len(g)))
            d -= W / 2
            if d < worst[0]: worst = (d, lab)
    return worst

AMPS = [round(AMP - 0.05 * k, 2) for k in range(int((AMP - 0.3) / 0.05) + 1)]
if os.environ.get("MAXFIT"):   # only report the most length each side can take, write nothing
    for side in SIDES:
        top = 0.0
        for amp in AMPS:
            lo, hi = 0.0, EXTRA
            while hi - lo > 0.05:
                mid = (lo + hi) / 2; pts, err = build(side, amp, mid)
                if pts is not None and check(pts)[0] >= CLR + 0.005: lo = mid
                else: hi = mid
            if lo > top: top, ta = lo, amp
        print("side %+d: up to %.2f mm%s" % (side, top, " (amp %.2f)" % ta if top else ""))
    sys.exit(0)
best = None
for side in SIDES:
    for amp in AMPS:
        pts, err = build(side, amp)
        if pts is None: continue
        d, lab = check(pts)
        if d >= CLR + 0.005: best = pts; print("side %+d amp %.2f: %d points, closest copper %.3f mm (%s)" % (side, amp, len(pts), d, lab)); break
    if best: break
if not best: sys.exit("does not fit: board left as it was")
nobj = seg.GetNet(); b.Remove(seg)
V = lambda p: pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1]))
added = 0.0
for k in range(len(best) - 1):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(best[k])); t.SetEnd(V(best[k + 1])); t.SetWidth(pcbnew.FromMM(W)); t.SetLayer(layer); t.SetNet(nobj); b.Add(t)
    added += math.hypot(best[k + 1][0] - best[k][0], best[k + 1][1] - best[k][1])
b.Save(f)
print("meander on %s: +%.2f mm" % (netname, added - L))
