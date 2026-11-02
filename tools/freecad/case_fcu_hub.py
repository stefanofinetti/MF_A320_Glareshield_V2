"""Add the hub board's features to the FCU case (3D Files/Case_FCU.FCStd).

    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/case_fcu_hub.py').read())"

Run from the repository root. Every feature this script adds is labelled
"Hub_..."; they are removed and drawn again on each run, so the script is the
source for them and the rest of the case is left alone. A dated .FCBak copy is
written first. Case coordinates: X right seen from the front, Y up, Z towards
the back (negative); floor inner face Y -43, back wall Z -66 ... -69.

Positions come from Hub_Power.kicad_pcb (KiCad x = 100 + X, y = 166 + Z) and
its STEP; the board's underside is at Y -30.6, its top at -29.0.
"""
import os, shutil, time
import FreeCAD as App

V, R = App.Vector, App.Rotation
DOC = os.path.abspath(os.path.join("3D Files", "Case_FCU.FCStd"))

FLOOR_IN = -43.0          # inner face of the floor
BOARD_UNDER = -30.6       # hub underside
BOARD_TOP = -29.0
WALL_IN, WALL_OUT = -66.0, -69.0

# Hub fixing: 4 bosses under the board's M2.5 holes, with a heat-set insert.
HOLES = [(-58.5, -23.0), (56.5, -23.0), (-58.5, -62.0), (56.5, -62.0)]   # (X, Z)
BOSS_D = 6.0
INSERT_HOLE_D, INSERT_HOLE_DEPTH = 3.35, 6.0    # same as every boss: M2.5 insert 3.5 x 3.0 (docs/assembly.md)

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


def backup():
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(DOC, f"{DOC}.{stamp}.bak")       # not *.FCBak: FreeCAD prunes those on save


def place(f, base, axis_y=False):
    f.MapMode = "Deactivated"
    f.Placement = App.Placement(base, R(V(1, 0, 0), -90) if axis_y else R())


def add(body, kind, label):
    f = body.newObject("PartDesign::" + kind, label)
    f.Label = label
    return f


backup()
doc = App.openDocument(DOC)
body = doc.getObject("Body")
for o in list(body.Group):                          # drop the previous run's features
    if o.Label.startswith("Hub_"):
        body.removeObject(o)
        doc.removeObject(o.Name)
doc.recompute()

for i, (x, z) in enumerate(HOLES, 1):
    c = add(body, "AdditiveCylinder", f"Hub_Boss{i}")
    c.Radius, c.Height = BOSS_D / 2, BOARD_UNDER - (FLOOR_IN - 0.5)
    place(c, V(x, FLOOR_IN - 0.5, z), axis_y=True)
    h = add(body, "SubtractiveCylinder", f"Hub_Insert{i}")
    h.Radius, h.Height = INSERT_HOLE_D / 2, INSERT_HOLE_DEPTH + 0.1
    place(h, V(x, BOARD_UNDER - INSERT_HOLE_DEPTH, z), axis_y=True)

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

doc.recompute()
bad = [o.Label for o in body.Group if o.Label.startswith("Hub_") and not o.isValid()]
print("invalid:", bad or "none", "| tip:", body.Tip.Label, "| volume %.0f" % body.Shape.Volume)
doc.save()
print("saved", DOC)
