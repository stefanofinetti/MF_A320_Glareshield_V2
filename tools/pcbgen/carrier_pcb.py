"""OLED carrier board: one strip of three bare 1.3in SH1106 glasses.

  "C:/Program Files/KiCad/10.0/bin/python.exe" carrier_pcb.py <netlist> <out.kicad_pcb>

The KiCad top side is the BACK of the carrier, the side that faces the section board;
the bottom side touches the glasses and stays empty. Coordinates below are as seen
from that back, origin at the centre of the strip, so left and right are swapped
compared with the front view: display A (front left) is on the right here.
"""
import sys
import pcbnew
from pcbkit import Kit, EDGE, OLED

NET, OUT = sys.argv[1], sys.argv[2]
k = Kit(NET, OUT, x0=100.0, y0=100.0)
W, H = 103.5, 23.0                                       # three 34.5 x 23 glasses butted
k.rect(-W / 2, -H / 2, W / 2, H / 2, EDGE)
for n in (-1, 1):
    k.poly([(n * 17.25, -H / 2), (n * 17.25, H / 2)], OLED, 0.05, closed=False)
k.note("BACK of the carrier (faces the section board). The other side touches the glasses: no parts.", -W / 2, H / 2 + 3, OLED, 1.2)
k.note("Each FPC folds round the bottom edge; its 22 mm wide end lies on the pads. Pin 1 side: check on a sample.",
       -W / 2, -H / 2 - 3, OLED, 1.2)

# header holes on the glass seams, 17.25 from the centre, in the gaps between the FPC ends:
# J1 is front-left, so right in this view
# the header itself sits on the section board: here only its plated holes, so no 3D body
for r, x in (("J1", 17.25), ("J2", -17.25)):
    k.put(r, x, 0.0).Models().clear()
k.put("C1", 17.25, 9.3)
k.put("C2", -17.25, 9.3)

for i, d in enumerate("ABC"):
    X = 34.5 - 34.5 * i                                  # A front-left = right here
    k.put(f"J{3 + i}", X, -H / 2 + 8.0)                  # FPC end: about 8 mm from the bottom edge
    base = 10 * (i + 1)
    parts = [f"C{base + n}" for n in range(6)] + [f"R{i + 1}"]
    for j, r in enumerate(parts):
        k.put(r, X - 9.0 + 6.0 * (j % 4), 4.0 + 4.5 * (j // 4))
# STEP / drill origin at the strip centre, so the 3D export is centred on it
k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))
k.save()
