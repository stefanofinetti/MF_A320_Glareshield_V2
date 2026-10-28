"""Rule areas the FCU router needs. Run once on a freshly generated board.

    python.exe tools/pcbgen/keepouts.py FCU/FCU.kicad_pcb

* No front-copper tracks under the Korry case walls (0.9 mm ring round each
  cavity), drawn as four rectangles per case: Freerouting fills a keepout
  polygon's hole, which locks the Korry LEDs in.
* No copper within 0.7 mm of the round board cut-outs (the shaft holes): the
  router ignores the board-edge clearance on inner cut-outs.
* No copper within 0.7 mm of the RP2040-Zero window (U1's Edge.Cuts).
Existing rule areas with these names are replaced, so the script can rerun.
"""
import math, sys
import pcbnew

f = sys.argv[1]
b = pcbnew.LoadBoard(f)
for z in [b.GetArea(i) for i in range(b.GetAreaCount())]:
    if z.GetIsRuleArea() and z.GetZoneName().split("_")[0] in ("KORRY", "HOLE", "ZERO"):
        b.Remove(z)

def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x + 150), pcbnew.FromMM(110 - y))

def area(name, layer, pts, vias=False):
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
    z.SetLayer(layer); z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for p in pts:
        o.Append(p)
    b.Add(z)

# Korry cavities (panel coordinates): name, centre x, centre y, inner width, inner height
K = [("LOC", -45.5, -35.5, 17.2, 13.2), ("EXPED", 46, -35.5, 17.2, 13.2), ("APPR", 99, -35.5, 17.2, 13.2),
     ("AP1", -11.55, -13.25, 17.7, 17.7), ("AP2", 11.55, -13.25, 17.7, 17.7), ("ATHR", 0, -33.25, 17.7, 17.7)]
W = 0.9
for n, cx, cy, w, h in K:
    ow, oh, iw, ih = w / 2 + W, h / 2 + W, w / 2, h / 2
    for tag, (x0, y0, x1, y1) in (("T", (cx - ow, cy + ih, cx + ow, cy + oh)), ("B", (cx - ow, cy - oh, cx + ow, cy - ih)),
                                  ("L", (cx - ow, cy - ih, cx - iw, cy + ih)), ("R", (cx + iw, cy - ih, cx + ow, cy + ih))):
        area(f"KORRY_WALL_{n}_{tag}", pcbnew.F_Cu, [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)])

circ = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_CIRCLE]
for i, c in enumerate(circ):
    cx, cy = c.GetCenter().x, c.GetCenter().y; r = c.GetRadius() + pcbnew.FromMM(0.7)
    pts = [pcbnew.VECTOR2I(int(cx + r * math.cos(2 * math.pi * k / 48)), int(cy + r * math.sin(2 * math.pi * k / 48)))
           for k in range(48)]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        area(f"HOLE_{i}", layer, pts, vias=True)

u = [fp for fp in b.GetFootprints() if fp.GetReference() == "U1"][0]
cut = [g for g in u.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
if cut:
    bb = cut[0].GetBoundingBox(); m = pcbnew.FromMM(0.7)
    x0, y0, x1, y1 = bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()
    V = pcbnew.VECTOR2I
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        for a, c_, d, e in ((x0 - m, y0 - m, x1 + m, y0), (x0 - m, y1, x1 + m, y1 + m), (x0 - m, y0, x0, y1), (x1, y0, x1 + m, y1)):
            area("ZERO_WINDOW", L, [V(a, c_), V(d, c_), V(d, e), V(a, e)], vias=True)
b.Save(f)
print("rule areas", sum(1 for i in range(b.GetAreaCount()) if b.GetArea(i).GetIsRuleArea()))
