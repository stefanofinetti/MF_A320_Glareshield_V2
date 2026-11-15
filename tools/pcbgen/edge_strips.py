"""No tracks or vias within W mm of any board-outline line, for the router.

    python.exe tools/pcbgen/edge_strips.py board.kicad_pcb [W]
    python.exe tools/pcbgen/edge_strips.py board.kicad_pcb --remove     (after the SES import)

Freerouting ignores the board-edge copper clearance (FCU: 0.5 mm). edge_keepout.py covers
a rectangular board; this one follows every Edge.Cuts line drawn on the board (outline,
notches, the USB-C slot), as a rule-area strip W wide (default 0.6) on both layers.
Footprint cut-outs (the Zero window) have their own rule areas from keepouts.py.
Rerunnable: replaces the EDGE_STRIP areas. Pads may sit in them.
"""
import math, sys
import pcbnew

PCB = sys.argv[1]
W = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != "--remove" else 0.6
b = pcbnew.LoadBoard(PCB)
M, T = pcbnew.FromMM, pcbnew.ToMM
old = [b.GetArea(i) for i in range(b.GetAreaCount())]
old = [z for z in old if z.GetIsRuleArea() and z.GetZoneName() == "EDGE_STRIP"]
for z in old:
    b.Remove(z)
if sys.argv[2:3] == ["--remove"]:                 # thousands of areas slow the DRC down: router only
    b.Save(PCB)
    raise SystemExit("EDGE_STRIP rule areas removed: %d" % len(old))

segs = []
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    poly = pcbnew.SHAPE_POLY_SET()
    d.TransformShapeToPolygon(poly, pcbnew.Edge_Cuts, 0, M(0.01), pcbnew.ERROR_INSIDE)
    if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        segs.append((T(d.GetStart().x), T(d.GetStart().y), T(d.GetEnd().x), T(d.GetEnd().y)))
    elif d.GetShape() == pcbnew.SHAPE_T_ARC:
        c, r = d.GetCenter(), T(d.GetRadius())
        a0 = math.atan2(T(d.GetStart().y) - T(c.y), T(d.GetStart().x) - T(c.x))
        a1 = math.atan2(T(d.GetEnd().y) - T(c.y), T(d.GetEnd().x) - T(c.x))
        am = math.atan2(T(d.GetArcMid().y) - T(c.y), T(d.GetArcMid().x) - T(c.x))
        span = (a1 - a0) % (2 * math.pi)
        if (am - a0) % (2 * math.pi) > span:
            span -= 2 * math.pi
        n = 8
        pts = [(T(c.x) + r * math.cos(a0 + span * k / n), T(c.y) + r * math.sin(a0 + span * k / n)) for k in range(n + 1)]
        segs += [(p[0], p[1], q[0], q[1]) for p, q in zip(pts, pts[1:])]
    else:                                             # rectangle / polygon drawn on Edge.Cuts
        for k in range(poly.OutlineCount()):
            ol = poly.Outline(k)
            pts = [(T(ol.CPoint(i).x), T(ol.CPoint(i).y)) for i in range(ol.PointCount())]
            segs += [(p[0], p[1], q[0], q[1]) for p, q in zip(pts, pts[1:] + pts[:1])]

ls = pcbnew.LSET()
ls.AddLayer(pcbnew.F_Cu)
ls.AddLayer(pcbnew.B_Cu)
for ax, ay, bx, by in segs:
    L = math.hypot(bx - ax, by - ay)
    if L < 1e-3:
        continue
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy * W, ux * W
    ex, ey = ux * W, uy * W                       # run past the ends so corners are covered
    pts = [(ax - ex + nx, ay - ey + ny), (bx + ex + nx, by + ey + ny), (bx + ex - nx, by + ey - ny), (ax - ex - nx, ay - ey - ny)]
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetZoneName("EDGE_STRIP")
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowZoneFills(False)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(M(x), M(y))
    b.Add(z)
b.Save(PCB)
print("EDGE_STRIP rule areas: %d, %.2f mm" % (len(segs), W))
