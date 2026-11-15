"""Centre the track that runs between the USB-C slot and the Zero's board window.

    python.exe tools/pcbgen/slot_corridor.py board.kicad_pcb

On the FCU the slot (usb_slot.py) and the Zero's window leave a corridor 1.62 mm wide
(board x 136.68 .. 138.30). Freerouting does not know the 0.5 mm copper-to-edge rule, so the
one track it puts there (SCL) ends up 0.47 mm from the window. Every straight track along
the corridor, over 2 mm long and beside the slot, moves onto the corridor's middle at 0.25
mm (0.69 mm from both edges); the tracks that share its ends follow.
"""
import sys
import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
T, M = pcbnew.ToMM, pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(M(x), M(y))
slot = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "USB_SLOT"]
if not slot:
    raise SystemExit("no USB_SLOT rule area")
zb = slot[0].GetBoundingBox()
SX0, SY0, SX1, SY1 = T(zb.GetLeft()) + 0.3, T(zb.GetTop()) + 0.3, T(zb.GetRight()) - 0.3, T(zb.GetBottom()) - 0.3
u = b.FindFootprintByReference("U1")
win = [g.GetBoundingBox() for g in u.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
WX0 = min(T(w.GetLeft()) for w in win)
if WX0 < SX1:                                     # the corridor only exists with the slot left of the window
    raise SystemExit("window not right of the slot: nothing to do")
mid = (SX1 + WX0) / 2
moved = 0
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_TRACK":
        continue
    x0, y0, x1, y1 = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
    if not (abs(x0 - x1) < 0.01 and SX1 < x0 < WX0 and abs(y1 - y0) > 2 and min(y0, y1) < SY1 and max(y0, y1) > SY0):
        continue
    for o in b.GetTracks():
        if o is t or o.GetClass() != "PCB_TRACK" or o.GetNetCode() != t.GetNetCode() or o.GetLayer() != t.GetLayer():
            continue
        for get, put in ((o.GetStart, o.SetStart), (o.GetEnd, o.SetEnd)):
            q = get()
            for yy in (y0, y1):
                if abs(T(q.x) - x0) < 0.01 and abs(T(q.y) - yy) < 0.01:
                    put(V(mid, yy))
    t.SetStart(V(mid, y0))
    t.SetEnd(V(mid, y1))
    t.SetWidth(M(0.25))
    moved += 1
    print("%s x %.2f -> %.2f, y %.2f..%.2f" % (t.GetNetname(), x0, mid, min(y0, y1), max(y0, y1)))
b.Save(PCB)
print("corridor tracks centred:", moved)
