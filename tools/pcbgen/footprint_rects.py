"""Write each footprint's courtyard rectangle, Fab outline box, pads, side and position to JSON, in the board's
drill-origin coordinates (X right, Y = -KiCad y): freecad/efis_clearance.py names the
solids of the board STEP with it.

    python.exe tools/pcbgen/footprint_rects.py EFIS_Back_L/EFIS_Back_L.kicad_pcb out.json
"""
import json, sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
o = b.GetDesignSettings().GetAuxOrigin()
ox, oy = o.x / 1e6, o.y / 1e6
out = {}
for fp in b.GetFootprints():
    back = fp.IsFlipped()
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    x1, x2 = bb.GetX() / 1e6 - ox, (bb.GetX() + bb.GetWidth()) / 1e6 - ox
    y1, y2 = oy - (bb.GetY() + bb.GetHeight()) / 1e6, oy - bb.GetY() / 1e6
    p = fp.GetPosition()
    fab = [g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer() == (pcbnew.B_Fab if back else pcbnew.F_Fab)]
    fabr = None
    if fab:
        fabr = [min(b.GetX() for b in fab) / 1e6 - ox, oy - max(b.GetY() + b.GetHeight() for b in fab) / 1e6,
                max(b.GetX() + b.GetWidth() for b in fab) / 1e6 - ox, oy - min(b.GetY() for b in fab) / 1e6]
    out[fp.GetReference()] = dict(back=back, rect=[x1, y1, x2, y2], pos=[p.x / 1e6 - ox, oy - p.y / 1e6],
                                  value=fp.GetValue(), fpid=fp.GetFPIDAsString(), fab=fabr,
                                  pads=[[q.GetPosition().x / 1e6 - ox, oy - q.GetPosition().y / 1e6] for q in fp.Pads()])
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(len(out), "footprints")
