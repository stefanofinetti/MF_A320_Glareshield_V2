"""Move every silkscreen text that touches the USB-C slot (usb_slot.py) out of it.

    python.exe tools/pcbgen/slot_silk.py board.kicad_pcb [REF:TEXT ...]

REF:TEXT places that text of that part again even if it is clear of the slot (e.g. U1:U1).

The DRC only reports text that straddles the edge; text wholly inside the slot is not
reported and would be milled away. Each text whose box comes within 0.5 mm of the slot
moves to the nearest free place on a 0.25 mm spiral from where it was: 0.5 mm off the slot
and every other Edge.Cuts, clear of the silk (texts and outlines) and the pads of its side (0.2 mm), off every
part body (Fab outline, its own too: silk under a body is hidden), within 2 mm of its own
part's courtyard, inside the board.
"""
import math, sys
import pcbnew

PCB = sys.argv[1]
FORCE = set(sys.argv[2:])
b = pcbnew.LoadBoard(PCB)
M, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(M(x), M(y))
slot = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "USB_SLOT"]
if not slot:
    raise SystemExit("no USB_SLOT rule area: run usb_slot.py first")
zb = slot[0].GetBoundingBox()
SL = (T(zb.GetLeft()) + 0.3, T(zb.GetTop()) + 0.3, T(zb.GetRight()) - 0.3, T(zb.GetBottom()) - 0.3)
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, False)


edges = []
for dr in list(b.GetDrawings()) + [g for f in b.GetFootprints() for g in f.GraphicalItems()]:
    if dr.GetLayer() != pcbnew.Edge_Cuts:
        continue
    poly = pcbnew.SHAPE_POLY_SET()
    dr.TransformShapeToPolygon(poly, pcbnew.Edge_Cuts, 0, M(0.005), pcbnew.ERROR_INSIDE)
    for k in range(poly.OutlineCount()):
        ol = poly.Outline(k)
        pts = [(T(ol.CPoint(i).x), T(ol.CPoint(i).y)) for i in range(ol.PointCount())]
        edges += [(p[0], p[1], q[0], q[1]) for p, q in zip(pts, pts[1:] + pts[:1])]


def segd(ax, ay, bx, by, x, y):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
    return math.hypot(x - ax - t * dx, y - ay - t * dy)


def edge_dist(bx):
    """smallest distance from the box's outline to any Edge.Cuts segment"""
    x0, y0, x1, y1 = bx
    pts = []
    n = max(2, int((x1 - x0) / 0.2)); m = max(2, int((y1 - y0) / 0.2))
    pts += [(x0 + (x1 - x0) * i / n, y) for i in range(n + 1) for y in (y0, y1)]
    pts += [(x, y0 + (y1 - y0) * j / m) for j in range(m + 1) for x in (x0, x1)]
    near_e = [e for e in edges if min(e[0], e[2]) < x1 + 1 and max(e[0], e[2]) > x0 - 1 and min(e[1], e[3]) < y1 + 1 and max(e[1], e[3]) > y0 - 1]
    return min((segd(*e, x, y) for e in near_e for x, y in pts), default=99.0)


def box(item):
    bb = item.GetBoundingBox()
    return (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))


def near(a, c, g):
    return a[0] - g < c[2] and c[0] - g < a[2] and a[1] - g < c[3] and c[1] - g < a[3]


texts = []
for f in b.GetFootprints():
    for t in [f.Reference(), f.Value()] + [g for g in f.GraphicalItems() if g.GetClass() == "PCB_TEXT"]:
        if t.IsVisible() and t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            texts.append((f, t))
for d in b.GetDrawings():
    if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        texts.append((None, d))
moved = []
for f, t in texts:
    if not near(box(t), SL, 0.5) and not (f and "%s:%s" % (f.GetReference(), t.GetText()) in FORCE):
        continue
    side = t.GetLayer()
    pads_layer = pcbnew.F_Cu if side == pcbnew.F_SilkS else pcbnew.B_Cu
    others = [box(o) for g, o in texts if o is not t and o.GetLayer() == side]
    others += [box(x) for g in b.GetFootprints() for x in g.GraphicalItems()
               if x.GetLayer() == side and x.GetClass() != "PCB_TEXT"]          # outlines, polygons
    others += [box(x) for x in b.GetDrawings() if x.GetLayer() == side and x.GetClass() != "PCB_TEXT"]
    fab = pcbnew.F_Fab if side == pcbnew.F_SilkS else pcbnew.B_Fab
    bodies = []                                  # part bodies on this side: silk there is hidden
    for g in b.GetFootprints():
        gs = [box(x) for x in g.GraphicalItems() if x.GetLayer() == fab and x.GetClass() != "PCB_TEXT"]
        if gs:
            bodies.append((min(q[0] for q in gs), min(q[1] for q in gs), max(q[2] for q in gs), max(q[3] for q in gs)))
    if f:
        cb = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
        own = (T(cb.GetLeft()), T(cb.GetTop()), T(cb.GetRight()), T(cb.GetBottom()))
    pads = [box(p) for g in b.GetFootprints() for p in g.Pads() if p.IsOnLayer(pads_layer)]
    x0, y0, x1, y1 = box(t)
    w, h = x1 - x0, y1 - y0
    p0 = t.GetPosition()
    ox, oy = T(p0.x), T(p0.y)
    cx, cy = ox, oy
    best = None
    for r in range(0, 120):
        for k in range(max(1, 8 * r)):
            a = 2 * math.pi * k / max(1, 8 * r)
            nx, ny = cx + r * 0.25 * math.cos(a), cy + r * 0.25 * math.sin(a)
            nb = (x0 + nx - ox, y0 + ny - oy, x1 + nx - ox, y1 + ny - oy)
            if near(nb, SL, 0.5):
                continue
            corners = [(nb[0], nb[1]), (nb[2], nb[1]), (nb[2], nb[3]), (nb[0], nb[3])]
            if not all(outline.Contains(V(x, y)) for x, y in corners):
                continue
            if edge_dist(nb) < 0.5:
                continue
            if any(near(nb, o, 0.2) for o in others) or any(near(nb, p, 0.2) for p in pads):
                continue
            if any(near(nb, q, 0.0) for q in bodies):
                continue
            if f and not near(nb, own, 2.0):             # stay next to its own part
                continue
            best = (nx, ny)
            break
        if best:
            break
    if best is None:
        print("no free place for %s %s" % (f.GetReference() if f else "board", t.GetText()))
        continue
    t.SetPosition(V(*best))
    moved.append("%s %s %.1f mm" % (f.GetReference() if f else "board", t.GetText(), math.hypot(best[0] - ox, best[1] - oy)))
b.Save(PCB)
print("moved:", moved)
