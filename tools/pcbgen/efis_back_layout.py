"""Where the EFIS back boards sit in their cases, shared by efis_back_pcb.py (placement)
and freecad/case_efis.py (bosses and back-wall openings). Case coordinates: X 0 = panel
centre, X to the right seen from the front, Z towards the back (negative).

The SATA cables fix J1 (X -17.5 Captain, +13.5 F/O, Z -52; case_efis.py). Each board
stops 1.4 mm short of its own BARO stack (X -64.4 ... -32.4 Captain, +32.4 ... +64.4 F/O,
from Y -27.7 up, 1.3 mm over the board top) and grows towards the other side.
"""
# j2: the USB-A to the Zero. Its straight plug (taken as 17 x 9, 30 mm above the receptacle)
# rises next to the section board: these X keep it 2.4 mm or more from the section board's
# tall parts (EFIS L: X -25.4 ... -22.9 from Y 10.2 up, Z to -20.0; EFIS R: X 23.0 ... 25.5).
UNIT = {
    "L": dict(x0=-31.0, x1=58.0, j1=-17.5, j2=-13.0, rocker=-8.0, usb_b=12.0, jack=31.0, j3=6.0),
    "R": dict(x0=-62.0, x1=31.0, j1=13.5, j2=12.0, rocker=8.0, usb_b=-12.0, jack=-31.0, j3=-8.0),
}
FRONT_Z, BACK_Z = -19.5, -65.5          # board front and back edges
HOLE_IN = 3.5                           # M2.5 holes from each corner


def holes(side):
    """The four M2.5 holes, (X, Z)."""
    u = UNIT[side]
    return [(u["x0"] + HOLE_IN, FRONT_Z - HOLE_IN), (u["x1"] - HOLE_IN, FRONT_Z - HOLE_IN),
            (u["x0"] + HOLE_IN, BACK_Z + HOLE_IN), (u["x1"] - HOLE_IN, BACK_Z + HOLE_IN)]
