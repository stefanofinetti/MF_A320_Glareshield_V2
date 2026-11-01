"""No tracks or vias within W mm of a rectangular board's outline, for the router.

    python.exe tools/pcbgen/edge_keepout.py Hub_Power/Hub_Power.kicad_pcb [W]

Freerouting ignores the board-edge copper clearance, so it is given as four rule
areas (both layers) along the inside of the Edge.Cuts bounding box. Pads may sit
in them (connectors that overhang the edge). Rerunnable: replaces EDGE_* areas.
"""
import sys
import pcbnew

f = sys.argv[1]
W = pcbnew.FromMM(float(sys.argv[2]) if len(sys.argv) > 2 else 0.6)
b = pcbnew.LoadBoard(f)
old = [b.GetArea(i) for i in range(b.GetAreaCount())]
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()
V = pcbnew.VECTOR2I
n = 0
for z in old:
    if z.GetIsRuleArea() and z.GetZoneName().startswith("EDGE_"):
        n += 1
if n:
    raise SystemExit(f"{n} EDGE_ rule areas already on the board: start from the placed board")
for name, (a, c, d, e) in (("EDGE_T", (x0, y0, x1, y0 + W)), ("EDGE_B", (x0, y1 - W, x1, y1)),
                           ("EDGE_L", (x0, y0, x0 + W, y1)), ("EDGE_R", (x1 - W, y0, x1, y1))):
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
        z.SetLayer(layer); z.SetZoneName(name)
        o = z.Outline(); o.NewOutline()
        for p in ((a, c), (d, c), (d, e), (a, e)):
            o.Append(V(p[0], p[1]))
        b.Add(z)
b.Save(f)
print("edge keep-out", pcbnew.ToMM(W), "mm")
