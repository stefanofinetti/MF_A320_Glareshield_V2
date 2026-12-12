"""Add the hub board's features to the FCU case (3D Files/Case_FCU.FCStd).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/case_fcu_hub.py').read())"

Run from the repository root. Every feature this script adds is labelled
"Hub_..."; they are removed and drawn again on each run, so the script is the
source for them and the rest of the case is left alone. A dated .FCBak copy is
written first. Case coordinates: X right seen from the front, Y up, Z towards
the back (negative); floor inner face Y -43, back wall Z -66 ... -69.

Positions come from Hub_Power.kicad_pcb (KiCad x = 100 + X, y = 166 + Z) and
its STEP; the board's underside is at Y -30.6, its top at -29.0.

The case prints with its back wall on the bed (Z up in the printer), so nothing
may overhang towards -Z by more than a 45 deg slope: the bosses are teardrops
pointing to -Z (like the dowel bosses on the flanks), the SATA ribs get a 45 deg
fillet on their -Z side and the cable channels a 45 deg roof towards the outer
floor face.
"""
import os, shutil, time
import FreeCAD as App
import sys
sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "freecad"))
import keep_gui                      # keeps the user's colours and visibility

V, R = App.Vector, App.Rotation
DOC = os.path.abspath(os.path.join("3D Files", "Case_FCU.FCStd"))

FLOOR_IN = -43.0          # inner face of the floor
BOARD_UNDER = -30.6       # hub underside
BOARD_TOP = -29.0
WALL_IN, WALL_OUT = -66.0, -69.0

# Hub fixing: a slide, no screws (the user's design, 2026-12-12: the screws into bosses were a
# pain and the back ones could not be started). Two rails the board rests on, a corner lip at
# the back end of each rail that its back edge goes under (1.5 mm, so it cannot lift), teeth in
# front of its front edge (the cables cannot push it forwards). It goes in slightly tilted,
# back corners under the lips, then the front down behind the teeth. As case_efis.py.
BOARD_X0, BOARD_X1, BOARD_FRONT, BOARD_BACK = -62.0, 60.0, -19.5, -65.5   # Hub_Power.kicad_pcb
RAIL_SUPPORT, RAIL_GAP, RAIL_WALL = 2.5, 0.3, 2.0
RAIL_WALL_TOP = BOARD_TOP - 0.2
LIP_OVER, LIP_UNDER, LIP_TOP, LIP_TO = 2.0, BOARD_TOP + 0.2, BOARD_TOP + 1.4, BOARD_BACK + 1.5
TOOTH_Z0, TOOTH_Z1, TOOTH_TOP = BOARD_FRONT + 0.3, BOARD_FRONT + 2.3, BOARD_UNDER + 1.2
TEETH = [(-64.3, -59.0), (57.0, 62.3)]       # on the front corners, over the rail wall too (merged, not edge to edge)

# Back wall openings: the connector body plus 0.5 mm all round (from the hub STEP).
OPENINGS = {
    "Jack": (16.9, 27.4, BOARD_TOP - 0.5, -17.5),            # PJ-102A, X 17.4 ... 26.9, top -18.0
    "USB_B": (-12.5, 0.5, BOARD_TOP - 0.5, -17.6),           # 12 wide on X -6, 10.9 tall
}

# KCD1 master rocker in the back wall, above J8 (its wires plug into J8 from above).
ROCKER_X, ROCKER_Y = -21.0, 0.0
ROCKER_CUT = (19.1, 13.2)          # panel cut-out
ROCKER_WALL = 2.5                  # the snap tabs sit 3 mm behind the bezel: wall thinned
ROCKER_THIN_MARGIN = 3.0           # around the cut-out, from the inside

# SATA outputs: the plugs hang from J4 (EFIS L) and J5 (EFIS R) under the hub, their far
# face 0.3 mm inside the outer floor face, and pass through the floor. The user's plug
# (2026-11-02): head 6 (X) x 14.3 (Z) x 6 tall, the same 14.3 as the receptacle; a strain
# relief 6.5 long (towards the flank), 10.7 wide (centred), 4.5 thick, flush with the far
# face; the 5.1 x 1.5 cable leaves its end 2 ... 3.5 mm from the far face. The pocket goes
# through the floor; the cable lies in a channel 6 wide and 4 deep open on the outer
# face, out through the flank. A rib on the inner face covers the channel and frames the pocket.
FLOOR_OUT = -45.5
SATA = {"L": (-49.0, -52.0, -1), "R": (45.0, -52.0, 1)}   # receptacle centre X, Z; side of the flank
HEAD = (6.0, 14.3)                 # X, Z
RELIEF = (6.5, 10.7)               # beyond the head towards the flank, and across
GAP = 0.4                          # clearance all round
CHANNEL_W, CHANNEL_TOP = 6.0, FLOOR_OUT + 4.0
RIB_TOP, RIB_WALL = CHANNEL_TOP + 1.5, 1.6
FLANK_OUT = 130.0
# Room to pull the plug out (the user, 2026-12-12: with 0.4 all round nothing could grip it).
# The head stands free between the floor and the receptacle (Y -45.2 ... -39.2), so the
# opening grows round it: PULL_END at both ends of the head (along Z) for the tips of a pair
# of pliers, PULL_SIDE on the face away from the cable for a thin blade, and a 45 deg
# chamfer on the outer edge to lead the tips in. The cable side (strain relief, channel,
# the stop that sets the 181.8 mm run) does not change. As case_efis.py, but only 1.5 on the
# side: a part under the hub (X -41.0 ... -36.5 by J4, 32.5 ... 37.0 by J5) hangs down to
# Y -41.5, and the frame must stay 1.5 from it, as the old rib did.
PULL_END, PULL_SIDE, PULL_CHAMFER = 3.0, 1.5, 0.8


def backup():
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(DOC, f"{DOC}.{stamp}.bak")       # not *.FCBak: FreeCAD prunes those on save


def place(f, base, axis_y=False):
    f.MapMode = "Deactivated"
    f.Placement = App.Placement(base, R(V(1, 0, 0), -90) if axis_y else R())


def place_rot(f, base, axis, angle):
    f.MapMode = "Deactivated"
    f.Placement = App.Placement(base, R(axis, angle))


def add(body, kind, label):
    f = body.newObject("PartDesign::" + kind, label)
    f.Label = label
    return f


backup()
gui = keep_gui.take(DOC)
doc = App.openDocument(DOC)
body = doc.getObject("Body")
for o in list(body.Group):                          # drop the previous run's features
    if o.Label.startswith("Hub_"):
        body.removeObject(o)
        doc.removeObject(o.Name)
doc.recompute()

def box(label, x0, x1, y0, y1, z0, z1):
    f = add(body, "AdditiveBox", label)
    f.Length, f.Width, f.Height = x1 - x0, y1 - y0, z1 - z0
    place(f, V(x0, y0, z0))


for tag, e, d in (("L", BOARD_X0, -1), ("R", BOARD_X1, 1)):
    xi, xg, xo = e - d * RAIL_SUPPORT, e + d * RAIL_GAP, e + d * (RAIL_GAP + RAIL_WALL)
    zb = WALL_IN - 0.5
    box(f"Hub_Rail_{tag}", min(xi, xg), max(xi, xg), FLOOR_IN - 0.5, BOARD_UNDER, zb, TOOTH_Z0)
    box(f"Hub_Rail_{tag}_Wall", min(xg, xo), max(xg, xo), FLOOR_IN - 0.5, RAIL_WALL_TOP, zb, TOOTH_Z0)
    xl = e - d * LIP_OVER
    box(f"Hub_Lip_{tag}", min(xl, xg), max(xl, xg), LIP_UNDER, LIP_TOP, zb, LIP_TO)
    box(f"Hub_Lip_{tag}_Wall", min(xg, xo), max(xg, xo), RAIL_WALL_TOP, LIP_TOP, zb, LIP_TO)
for i, (a, b) in enumerate(TEETH, 1):
    box(f"Hub_Tooth{i}", a, b, FLOOR_IN - 0.5, TOOTH_TOP, TOOTH_Z0, TOOTH_Z1)

for name, (x0, x1, y0, y1) in OPENINGS.items():
    b = add(body, "SubtractiveBox", f"Hub_{name}_Opening")
    b.Length, b.Width, b.Height = x1 - x0, y1 - y0, (WALL_IN + 1.0) - (WALL_OUT - 1.0)
    place(b, V(x0, y0, WALL_OUT - 1.0))

w, h = ROCKER_CUT
t = add(body, "SubtractiveBox", "Hub_Rocker_Thin")   # wall down to 2.5 mm round the cut-out
tw, th = w + 2 * ROCKER_THIN_MARGIN, h + 2 * ROCKER_THIN_MARGIN
t.Length, t.Width, t.Height = tw, th, (WALL_IN + 0.1) - (WALL_OUT + ROCKER_WALL)
place(t, V(ROCKER_X - tw / 2, ROCKER_Y - th / 2, WALL_OUT + ROCKER_WALL))
c = add(body, "SubtractiveBox", "Hub_Rocker_Cut")
c.Length, c.Width, c.Height = w, h, 5.0
place(c, V(ROCKER_X - w / 2, ROCKER_Y - h / 2, WALL_OUT - 1.0))

for side, (cx, cz, d) in SATA.items():
    hx0 = cx - HEAD[0] / 2 - GAP                        # pocket, X from the hub side to the relief end
    hx1 = cx + HEAD[0] / 2 + GAP
    rx = (hx0 - RELIEF[0]) if d < 0 else (hx1 + RELIEF[0])
    px0, px1 = min(hx0, hx1, rx), max(hx0, hx1, rx)
    rib = add(body, "AdditiveBox", f"Hub_SATA_{side}_Rib")           # frame round the pocket, then to the flank
    x0, x1 = (-FLANK_OUT + 1.0, px1 + RIB_WALL) if d < 0 else (px0 - RIB_WALL, FLANK_OUT - 1.0)
    z0, z1 = cz - HEAD[1] / 2 - GAP - RIB_WALL, cz + HEAD[1] / 2 + GAP + RIB_WALL
    rib.Length, rib.Width, rib.Height = x1 - x0, RIB_TOP - (FLOOR_IN - 0.5), z1 - z0
    place(rib, V(x0, FLOOR_IN - 0.5, z0))
    f = add(body, "AdditiveBox", f"Hub_SATA_{side}_Rib45")         # 45 deg fillet under the -Z face
    f.Length, f.Width, f.Height = x1 - x0, 3.6, 3.6
    place_rot(f, V(x0, RIB_TOP, z0), V(1, 0, 0), 135)
    ox0, ox1 = (hx0, hx1 + PULL_SIDE) if d < 0 else (hx0 - PULL_SIDE, hx1)   # away from the cable
    fx0, fx1 = ox0 - RIB_WALL, ox1 + RIB_WALL
    fz0 = cz - HEAD[1] / 2 - GAP - PULL_END - RIB_WALL
    fr = add(body, "AdditiveBox", f"Hub_SATA_{side}_PullFrame")      # the rib round the wider opening
    fr.Length, fr.Width, fr.Height = fx1 - fx0, RIB_TOP - (FLOOR_IN - 0.5), (HEAD[1] + 2 * (GAP + PULL_END + RIB_WALL))
    place(fr, V(fx0, FLOOR_IN - 0.5, fz0))
    f = add(body, "AdditiveBox", f"Hub_SATA_{side}_PullFrame45")    # 45 deg fillet under its -Z face
    f.Length, f.Width, f.Height = fx1 - fx0, 3.6, 3.6
    place_rot(f, V(fx0, RIB_TOP, fz0), V(1, 0, 0), 135)
    for part, (a0, a1, w) in (("Head", (ox0, ox1, HEAD[1] + 2 * PULL_END)),
                              ("Relief", ((rx, hx0) if d < 0 else (hx1, rx)) + (RELIEF[1],))):
        b = add(body, "SubtractiveBox", f"Hub_SATA_{side}_{part}")
        b.Length, b.Width, b.Height = a1 - a0, (RIB_TOP + 1.0) - (FLOOR_OUT - 1.0), w + 2 * GAP
        place(b, V(a0, FLOOR_OUT - 1.0, cz - w / 2 - GAP))
    ch = add(body, "SubtractiveBox", f"Hub_SATA_{side}_Channel")     # open below, out through the flank
    c0, c1 = (-FLANK_OUT - 1.0, rx) if d < 0 else (rx, FLANK_OUT + 1.0)
    ch.Length, ch.Width, ch.Height = c1 - c0, CHANNEL_TOP - (FLOOR_OUT - 1.0), CHANNEL_W
    place(ch, V(c0, FLOOR_OUT - 1.0, cz - CHANNEL_W / 2))
    r = add(body, "SubtractiveBox", f"Hub_SATA_{side}_Channel45")    # roof opens at 45 deg to the outer face
    r.Length, r.Width, r.Height = c1 - c0, 6.0, 6.0
    place_rot(r, V(c0, CHANNEL_TOP, cz + CHANNEL_W / 2), V(1, 0, 0), 135)
    w = add(body, "SubtractiveWedge", f"Hub_SATA_{side}_PullChamfer")  # 45 deg lead-in on the outer face
    c, oz0, oz1 = PULL_CHAMFER, cz - HEAD[1] / 2 - GAP - PULL_END, cz + HEAD[1] / 2 + GAP + PULL_END
    w.Ymin, w.Ymax = FLOOR_OUT - 1.0, FLOOR_OUT + c
    w.Xmin, w.Xmax, w.Zmin, w.Zmax = ox0 - c - 1.0, ox1 + c + 1.0, oz0 - c - 1.0, oz1 + c + 1.0
    w.X2min, w.X2max, w.Z2min, w.Z2max = ox0, ox1, oz0, oz1
    w.MapMode = "Deactivated"
    w.Placement = App.Placement()

doc.recompute()
bad = [o.Label for o in body.Group if o.Label.startswith("Hub_") and not o.isValid()]
print("invalid:", bad or "none", "| tip:", body.Tip.Label, "| volume %.0f" % body.Shape.Volume)
doc.save()
App.closeDocument(doc.Name)
keep_gui.put(DOC, gui)
print("saved", DOC)
