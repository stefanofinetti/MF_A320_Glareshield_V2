"""Lead tails on the panel side of the section boards, as JSON, for the printed parts that rest
on the board front (tools/freecad/oled_spacers.py).

    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/pcbgen/tail_pads.py out.json

A THT part mounted on the back (J6 / J10 power headers, the PULL G-Switches...) has its
leads and solder joints on the front, under whatever sits there. For each board
(FCU, EFIS_Left, EFIS_Right): [ref, pad, X, Y, r] of every plated pad of a back-side part,
in panel coordinates (X = board x - 150, Y = 110 - board y), r = half the larger pad size.
"""
import json
import os
import sys
import pcbnew

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
T = pcbnew.ToMM
out = {}
for unit, path in (("FCU", "FCU/FCU.kicad_pcb"), ("EFIS_L", "EFIS_Left/EFIS_Left.kicad_pcb"),
                   ("EFIS_R", "EFIS_Right/EFIS_Right.kicad_pcb")):
    b = pcbnew.LoadBoard(os.path.join(REPO, path))
    pads = []
    for f in b.GetFootprints():
        if not f.IsFlipped():
            continue
        for p in f.Pads():
            if p.HasHole():
                q = p.GetPosition()
                pads.append([f.GetReference(), p.GetNumber(), round(T(q.x) - 150, 3), round(110 - T(q.y), 3),
                             round(T(max(p.GetSize().x, p.GetSize().y)) / 2, 3)])
    out[unit] = pads
json.dump(out, open(sys.argv[1], "w"), indent=1)
print({k: len(v) for k, v in out.items()})
