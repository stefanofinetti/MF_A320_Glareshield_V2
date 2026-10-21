"""Push/pull stack boards: PushPull_Buttons (the PUSH pair) and PushPull_Encoder (the EC11).

  "C:/Program Files/KiCad/10.0/bin/python.exe" pp_pcb.py <buttons|encoder> <netlist> <out.kicad_pcb>

Origin on the knob axis, Y up, seen from the front: the KiCad top side of both boards faces
the panel. Both boards are 32 x 32 mm, the square the section board keeps free behind
each shaft, with M2.5 holes for the stack pillars at the corners of a 25 x 25 square.
* buttons: the two PUSH G-Switches on the front, 10 mm above and below the axis, facing the
  PULL pair on the back of the section board; the disc on the knob stem runs between them.
  A Ø12 hole lets the stem through.
* encoder: the EC11 on the front, its shaft on the axis.
Each has a right-angle header on the back, along the top edge, pointing up to the stack
header on the section board (ENC at x -5, PUSH at x +5, as there). The drill / STEP origin
is the axis, so each STEP drops onto a knob with a plain translation.
"""
import sys
import pcbnew
from pcbkit import Kit, EDGE, OLED

KIND, NET, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
k = Kit(NET, OUT, x0=100.0, y0=100.0)
S = 16.0
k.rect(-S, -S, S, S, EDGE)
for i, (x, y) in enumerate([(-12.5, 12.5), (12.5, 12.5), (-12.5, -12.5), (12.5, -12.5)]):
    k.put(f"H{i + 1}", x, y)

if KIND == "buttons":
    k.circle(0.0, 0.0, 6.0, EDGE)                       # the knob stem passes through
    k.put("SW1", 0.0, 10.0)
    k.put("SW2", 0.0, -10.0)
    k.put("J1", 6.5, 12.0, rot=90, back=True)        # clear of the G-Switch pins
    k.note("PUSH board - front faces the section board; disc Ø26 runs between the two G-Switch pairs",
           -S, S + 2.5, OLED, 1.0)
else:
    enc = k.put("SW1", 0.0, 0.0)
    # put() centres the pads; move so the shaft (the footprint's Fab circle) is on the axis
    shaft = [g for g in enc.GraphicalItems() if isinstance(g, pcbnew.PCB_SHAPE)
             and g.GetShape() == pcbnew.SHAPE_T_CIRCLE and g.GetLayer() == pcbnew.F_Fab]
    c = shaft[0].GetCenter()
    tx, ty = k.P(0.0, 0.0)
    enc.Move(pcbnew.VECTOR2I(int(pcbnew.FromMM(tx) - c.x), int(pcbnew.FromMM(ty) - c.y)))
    k.put("J1", -5.0, 12.0, rot=90, back=True)
    k.note("ENCODER board - front faces the PUSH board; EC11 shaft on the axis", -S, S + 2.5, OLED, 1.0)

k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))
k.save()
