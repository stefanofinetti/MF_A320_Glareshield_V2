"""What the OLED spacers must keep clear of on the back of each carrier, as JSON.

    "C:/Program Files/KiCad/10.0/bin/python.exe" carrier_keepouts.py out.json

Coordinates are the carrier's, seen from its back (the KiCad top view), origin at the
board centre, x right and y UP (KiCad y flipped). tools/freecad/oled_spacers.py maps
them onto each panel: X = carrier centre X - x (the back view is mirrored), Y = centre Y + y.

* outline: [W, H] of the board;
* parts: courtyard boxes [x0, y0, x1, y1] of every part on the back, the headers apart;
* fpc: [x0, x1, y_top] of each FPC footprint: from the bottom edge up to the top of its
  pads the folded FPC lies on the back;
* headers: [x, y] of every pin of the 1x6 headers that come up from the section board.
"""
import json
import os
import sys
import pcbnew

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = {}
for name in ("OLED_Carrier", "OLED_Carrier_1"):
    b = pcbnew.LoadBoard(os.path.join(REPO, name, name + ".kicad_pcb"))
    o = b.GetDesignSettings().GetAuxOrigin()
    ox, oy = pcbnew.ToMM(o.x), pcbnew.ToMM(o.y)
    P = lambda v: (round(pcbnew.ToMM(v.x) - ox, 3), round(oy - pcbnew.ToMM(v.y), 3))
    e = b.GetBoardEdgesBoundingBox()
    d = {"outline": [round(pcbnew.ToMM(e.GetWidth()), 3), round(pcbnew.ToMM(e.GetHeight()), 3)],
         "parts": [], "fpc": [], "headers": []}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        (x0, y1), (x1, y0) = P(bb.GetOrigin()), P(bb.GetEnd())
        if "PinHeader" in fp.GetFPIDAsString():
            d["headers"] += [list(P(q.GetPosition())) for q in fp.Pads()]
        elif "FPC_SH1106" in fp.GetFPIDAsString():
            ys = [P(q.GetPosition())[1] + pcbnew.ToMM(q.GetSize().y) / 2 for q in fp.Pads()]
            d["fpc"].append([x0, x1, round(max(ys), 3)])
        else:
            d["parts"].append([x0, y0, x1, y1])
    OUT[name] = d
    print(name, d["outline"], len(d["parts"]), "parts,", len(d["fpc"]), "FPC,", len(d["headers"]), "header pins")
json.dump(OUT, open(sys.argv[1], "w"), indent=1)
