"""OLED carrier boards: bare 1.3in SH1106 glasses on a board right behind them.

  "C:/Program Files/KiCad/10.0/bin/python.exe" carrier_pcb.py <netlist> <out.kicad_pcb>          FCU strip of three
  "C:/Program Files/KiCad/10.0/bin/python.exe" carrier_pcb.py <netlist> <out.kicad_pcb> single   EFIS, one glass

The KiCad top side is the BACK of the carrier, the side that faces the section board;
the bottom side touches the glasses and stays empty. Coordinates below are as seen
from that back, Y up, origin at the centre of the strip, so left and right are swapped
compared with the front view: display A (front left) is on the right here.

Pin 1 (user's sample, 2026-11-05): seen from the front with the FPC down, pin 1 is the
first on the left. The FPC folds round the bottom edge, so from the back pin 1 is on
the RIGHT of each FPC footprint; the footprint is drawn that way. The parts of each
display sit above its pads, next to the pins they serve: flying caps by pins 2-5 on
the right, VDD/VBAT caps by pins 6-11, IREF/VCOMH/VCC by pins 26-28 on the left.
Below the pads the FPC lies folded: no parts there, only the GND pour, which joins the
GND pins at the bottom end of their pads.
"""
import sys
import pcbnew
from pcbkit import Kit, EDGE, OLED

NET, OUT = sys.argv[1], sys.argv[2]
SINGLE = len(sys.argv) > 3 and sys.argv[3] == "single"
k = Kit(NET, OUT, x0=100.0, y0=100.0)
H = 23.0
W = 34.5 if SINGLE else 103.5                            # glasses 34.5 x 23, butted
k.rect(-W / 2, -H / 2, W / 2, H / 2, EDGE)
FPC_Y = -H / 2 + 8.0                                     # FPC end: about 8 mm from the bottom edge
ROW_A, ROW_B = 4.0, 8.5

if SINGLE:
    k.poly([(-W / 2, -H / 2), (W / 2, -H / 2)], OLED, 0.05, closed=False)
    k.note("BACK of the EFIS carrier. FPC folds round the bottom edge, pin 1 on the right.", -W / 2, H / 2 + 3, OLED, 1.0)
    # header 15.0 right of the glass centre seen from the front (efis_pcb.py CARRIER_DX), so
    # left here; GY + 0.5 like the header on the section board. Only the plated holes here.
    k.put("J1", -15.0, 0.5).Models().clear()
    k.put("J3", 0.0, FPC_Y)
    cols = (13.2, 7.4, 1.6, -4.2, -10.0)
    # R1 alone in its row, so its longer label (560k) does not run into the next part's
    slots = {"C11": (0, ROW_A), "C10": (1, ROW_A), "C14": (2, ROW_A), "C13": (3, ROW_A), "C12": (4, ROW_A),
             "C1": (0, ROW_B), "C15": (1, ROW_B), "C2": (2, ROW_B), "R1": (4, ROW_B)}
    for r, (c, y) in slots.items():
        k.put(r, cols[c], y)
else:
    for n in (-1, 1):
        k.poly([(n * 17.25, -H / 2), (n * 17.25, H / 2)], OLED, 0.05, closed=False)
    k.note("BACK of the carrier (faces the section board). The other side touches the glasses: no parts.", -W / 2, H / 2 + 3, OLED, 1.2)
    k.note("Each FPC folds round the bottom edge; its 22 mm wide end lies on the pads, pin 1 on the right.",
           -W / 2, -H / 2 - 3, OLED, 1.2)
    # header holes on the glass seams, 17.25 from the centre, in the gaps between the FPC ends:
    # J1 is front-left, so right in this view
    for r, x in (("J1", 17.25), ("J2", -17.25)):
        k.put(r, x, 0.0).Models().clear()
    k.put("C1", 17.25, 9.3)
    k.put("C2", -17.25, 9.3)
    # the bulk caps sit between the header and the top edge, so their labels go beside them
    # (below); the headers' references go beside the pins, clear of the caps
    for n in (-1, 1):
        f = k.placed["J1" if n > 0 else "J2"].Reference()
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0 + n * 17.25 + n * 2.6), pcbnew.FromMM(k.Y0)))
        f.SetTextAngleDegrees(90)
    # per display: C*0/C*1 flying caps, C*2 VCC, C*3 VCOMH, C*4 VDD (+3V3), C*5 VBAT (+3V8), R IREF
    # the slot right of R stays empty: its label (R1 560k) would run into the next one's
    rel = {0: (4.5, ROW_A), 1: (10.5, ROW_A), 2: (-7.5, ROW_B), 3: (-1.5, ROW_B), 4: (4.5, ROW_B), 5: (10.5, ROW_B)}
    for i, d in enumerate("ABC"):
        X = 34.5 - 34.5 * i                              # A front-left = right here
        k.put(f"J{3 + i}", X, FPC_Y)
        base = 10 * (i + 1)
        for n, (dx, y) in rel.items():
            k.put(f"C{base + n}", X + dx, y)
        k.put(f"R{i + 1}", X - 7.5, ROW_A)

# Silkscreen: silk_values.py is NOT run on the carriers. Its first free spot round a part is
# often next to the neighbouring part here (rows 4.5 mm apart), so a value could be read as
# the wrong part's. Instead every passive gets one line right above it: reference and the
# value in short form (all the caps are 25 V parts, the full value stays on F.Fab).
SHORT = {"1uF": "1u", "1uF/25V": "1u", "2.2uF/25V": "2u2", "4.7uF/25V": "4u7", "10uF": "10u", "560k": "560k"}
TXT, TH = pcbnew.FromMM(0.8), pcbnew.FromMM(0.12)


def silk(fp, s, x, y, just, angle=0):
    t = pcbnew.PCB_TEXT(fp)
    t.SetText(s)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(TXT, TXT))
    t.SetTextThickness(TH)
    t.SetHorizJustify(just)
    t.SetTextAngleDegrees(angle)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    fp.Add(t)


L, R = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT
for ref, fp in k.placed.items():
    v = fp.Value()
    if ref[0] == "J":                                    # headers keep their reference and value
        continue
    p = fp.GetPosition()
    x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
    v.SetLayer(pcbnew.F_Fab)
    f = fp.Reference()
    f.SetTextSize(pcbnew.VECTOR2I(TXT, TXT))
    f.SetTextThickness(TH)
    if not SINGLE and ref in ("C1", "C2"):                # beside the cap, vertical (see above)
        # both on the +x side: there the next part is 7 mm away (C1: display A's VCC cap;
        # C2: display B's, past the empty slot), on the -x side a VBAT cap is 3 mm away
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + 3.0), pcbnew.FromMM(y)))
        silk(fp, SHORT[fp.GetValue()], x + 4.2, y, pcbnew.GR_TEXT_H_ALIGN_CENTER, 90)
        continue
    f.SetTextAngleDegrees(0)
    f.SetHorizJustify(R)
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x - 0.2), pcbnew.FromMM(y - 1.95)))
    silk(fp, SHORT[fp.GetValue()], x + 0.4, y - 1.95, L)
# which glass goes on which FPC footprint: under the pads, where the FPC end lies
for i, d in enumerate("A" if SINGLE else "ABC"):
    fp = k.placed[f"J{3 + i}"]
    p = fp.GetPosition()
    silk(fp, f"OLED {d} - pin 1 on the right", pcbnew.ToMM(p.x), pcbnew.ToMM(p.y) + 3.0, pcbnew.GR_TEXT_H_ALIGN_CENTER)
    fp.Value().SetLayer(pcbnew.F_Fab)
# STEP / drill origin at the strip centre, so the 3D export is centred on it
k.board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(k.X0), pcbnew.FromMM(k.Y0)))
k.save()
