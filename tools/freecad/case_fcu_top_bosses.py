"""Join the two top panel-insert bosses of Case_FCU.FCStd to the side and top walls.

The Ø6 top bosses stood free in the PCB lip (Z -12 ... -15.5), where the walls step out
to 128.85 / 44.35: on the first print one split there and pulled its insert out. This adds
a sketch and a Pad right after the boss Pad (Pad001), filling each top corner from the
boss to the walls: a rectangle with only the corner towards the board rounded. The faces
towards the board stay where the Ø6 circle was, so the clearance to the FCU board notch
(x beyond ±122, y above 37) does not change.

Run with FreeCADCmd from the repo root (FreeCAD closed):
    FreeCADCmd -c "exec(open('tools/freecad/case_fcu_top_bosses.py').read())"
It is idempotent: an existing TopBossWall sketch and pad are replaced.
"""
import math
import os
import FreeCAD as App
import sys
sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "freecad"))
import keep_gui                      # keeps the user's colours and visibility
import Part
import Sketcher

V = App.Vector
PATH = os.path.join(os.path.abspath("."), "3D Files", "Case_FCU.FCStd")
BOSS_R = 3.0                    # the Ø6 bosses of Sketch003
CORNER_R = 1.5                  # rounded corner towards the board
WALL_X, WALL_Y = 129.5, 45.0    # 0.5 inside the outer faces (130, 45.5): the fill fuses into the walls

gui = keep_gui.take(PATH)
doc = App.openDocument(PATH)
body = doc.getObject("Body")
boss_sk, boss_pad = doc.getObject("Sketch003"), doc.getObject("Pad001")
for n in ("TopBossWall_Pad", "TopBossWall"):
    o = doc.getObject(n)
    if o:
        body.removeObject(o)
        doc.removeObject(n)
doc.recompute()

# fillet edges (outer vertical corners) by position, to find them again after the insert
fillet = doc.getObject("Fillet")
fil_base = fillet.Base[0]
want = []
for name in fillet.Base[1]:
    bb = fil_base.Shape.getElement(name).BoundBox
    want.append((bb.XMin, bb.YMin))

tops = [g for g in boss_sk.Geometry if isinstance(g, Part.Circle) and abs(g.Radius - BOSS_R) < 1e-6 and g.Center.y > 0]
assert len(tops) == 2, tops

tip = body.Tip
body.Tip = boss_pad                     # new features go right after the boss pad
sk = body.newObject("Sketcher::SketchObject", "TopBossWall")
sk.Label = "TopBossWall"
sk.AttachmentSupport = boss_sk.AttachmentSupport
sk.MapMode = boss_sk.MapMode
sk.AttachmentOffset = boss_sk.AttachmentOffset

for c in tops:
    s = 1 if c.Center.x > 0 else -1     # +1 right corner, -1 left corner
    cx, cy = c.Center.x, c.Center.y
    xi, yb = cx - s * BOSS_R, cy - BOSS_R           # inner side and bottom of the old circle
    xo = s * WALL_X
    ac = V(xi + s * CORNER_R, yb + CORNER_R, 0)     # rounded corner centre
    p_top_o, p_top_i = V(xo, WALL_Y, 0), V(xi, WALL_Y, 0)
    p_i_low, p_b_in, p_b_o = V(xi, ac.y, 0), V(ac.x, yb, 0), V(xo, yb, 0)
    a0, a1 = (180, 270) if s > 0 else (270, 360)
    g = [sk.addGeometry(Part.LineSegment(p_top_o, p_top_i), False),
         sk.addGeometry(Part.LineSegment(p_top_i, p_i_low), False),
         sk.addGeometry(Part.ArcOfCircle(Part.Circle(ac, V(0, 0, 1), CORNER_R), math.radians(a0), math.radians(a1)), False),
         sk.addGeometry(Part.LineSegment(p_b_in, p_b_o), False),
         sk.addGeometry(Part.LineSegment(p_b_o, p_top_o), False)]
    L0, L1, A, L3, L4 = g
    # the arc runs CCW: on the right corner from the bottom line (270) back to the inner side (180)
    # is the other way round, so pick the matching arc ends
    a_side, a_bot = (1, 2) if s > 0 else (2, 1)
    C = Sketcher.Constraint
    for k in (C("Coincident", L0, 2, L1, 1), C("Tangent", L1, 2, A, a_side), C("Tangent", A, a_bot, L3, 1),
              C("Coincident", L3, 2, L4, 1), C("Coincident", L4, 2, L0, 1),
              C("Horizontal", L0), C("Vertical", L1), C("Horizontal", L3), C("Vertical", L4),
              C("Radius", A, CORNER_R),
              C("DistanceX", -1, 1, L1, 1, xi), C("DistanceY", -1, 1, L3, 1, yb),
              C("DistanceX", -1, 1, L4, 1, xo), C("DistanceY", -1, 1, L0, 1, WALL_Y)):
        sk.addConstraint(k)

pad = body.newObject("PartDesign::Pad", "TopBossWall_Pad")
pad.Label = "TopBossWall_Pad"
pad.Profile = sk
pad.Length = boss_pad.Length
pad.Reversed = boss_pad.Reversed
pad.Refine = True
sk.Visibility = False
body.Tip = tip
doc.recompute()

# re-point the fillet at the same four outer corners
shape = fil_base.Shape
names = []
for x, y in want:
    for i, e in enumerate(shape.Edges):
        bb = e.BoundBox
        if abs(bb.XMin - x) < 1e-4 and abs(bb.XMax - x) < 1e-4 and abs(bb.YMin - y) < 1e-4 and abs(bb.YMax - y) < 1e-4 and bb.ZLength > 50:
            names.append("Edge%d" % (i + 1))
            break
assert len(names) == len(want), names
fillet.Base = (fil_base, names)
doc.recompute()

bad = [o.Label for o in body.Group if hasattr(o, "isValid") and not o.isValid()]
chain = [o.Name for o in body.Group if o.isDerivedFrom("PartDesign::Feature")]
print("dof", sk.solve(), "invalid", bad or "none", "valid", body.Shape.isValid(), "solids", len(body.Shape.Solids))
print("after Pad001:", chain[chain.index("Pad001") + 1: chain.index("Pad001") + 4],
      "Pocket002 base", doc.getObject("Pocket002").BaseFeature.Name, "fillet", names, "tip", body.Tip.Name)
doc.save()
App.closeDocument(doc.Name)
keep_gui.put(PATH, gui)
