"""Joint plate seats on the FCU case (3D Files/Case_FCU.FCStd) and the plate itself
(3D Files/Joint_Plate.FCStd).

The units are held together by a flat plate ("biscuit") across each joint, screwed into
both cases; the Ø4 dowels in the flanks only align them. Each flank of the FCU case gets
two seats, one in the bottom face and one in the back face:
  * a recess open to the flank, half a plate long, PLATE_T deep;
  * an M3 heat-set insert pushed in from the recess (the recess hides it);
  * a boss inside, joined to the flank, that carries the insert. The bottom boss has a
    45 deg underside towards -Z, as it prints with the back wall on the bed.

Run from the repository root, FreeCAD closed:
    "C:/Program Files/FreeCAD 1.1/bin/FreeCADCmd.exe" -c "exec(open('tools/freecad/case_fcu_joints.py').read())"
Every feature it adds to the case is named "Joint_..."; they are removed and drawn
again on each run. Sketch + Pad/Pocket only. Case coordinates: X right seen from the
front, Y up, Z towards the back (negative); outer faces X ±130, Y -45.5, Z -69.
"""
import os
import FreeCAD as App
import sys
sys.path.insert(0, os.path.join(os.path.abspath("."), "tools", "freecad"))
import keep_gui                      # keeps the user's colours and visibility
import Part
import Sketcher

V = App.Vector
CASE = os.path.abspath(os.path.join("3D Files", "Case_FCU.FCStd"))
PLATE_DOC = os.path.abspath(os.path.join("3D Files", "Joint_Plate.FCStd"))

HALF_X, FLOOR_OUT, FLOOR_IN, BACK_OUT, BACK_IN, FLANK_IN = 130.0, -45.5, -43.0, -69.0, -66.0, 127.5
# the plate: 30 x 12 x 3, two M3 countersunk screws (DIN 7991 M3 x 8) 7.5 from the joint
PLATE_L, PLATE_W, PLATE_T, PLATE_R = 30.0, 12.0, 3.0, 2.0
SCREW_IN = 7.5
FIT = 0.2                                   # recess clearance per side
INSERT_D, INSERT_DEPTH = 4.0, 6.0           # M3 insert OD 4.2 x 3.0, hole as the panel top bosses
BOSS_FLOOR = 1.5                            # material behind the insert hole
BOSS_HALF = 5.25                            # boss half width round the screw (10.5 across)
BOTTOM_Z = -31.0                            # bottom seat: behind the board screws (Z -17), over the
                                            # dowel boss (Y -34) and ahead of the SATA rib (Z -42.85)
BACK_Y = 20.0                               # back seat: high, far from the bottom one


def sketch(body, name, plane, offset):
    """A sketch on an origin plane, moved `offset` along its normal; returns it recomputed."""
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.Label = name
    feat = [o for o in body.Origin.OriginFeatures if o.Role == plane][0]
    sk.AttachmentSupport = [(feat, "")]
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(V(0, 0, offset), App.Rotation())
    sk.recompute()
    return sk


def local(sk, p):
    q = sk.Placement.inverse().multVec(V(*p))
    return q.x, q.y


def poly(sk, pts):
    """Closed polygon through global points (all on the sketch plane), fully constrained."""
    P = [local(sk, p) for p in pts]
    n = len(P)
    ids = [sk.addGeometry(Part.LineSegment(V(*P[k], 0), V(*P[(k + 1) % n], 0)), False) for k in range(n)]
    for k in range(n):
        sk.addConstraint(Sketcher.Constraint("Coincident", ids[k], 2, ids[(k + 1) % n], 1))
    for k in range(n):
        sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, ids[k], 1, P[k][0]))
        sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, ids[k], 1, P[k][1]))
    return ids


def circle(sk, c, r):
    x, y = local(sk, c)
    i = sk.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), r), False)
    sk.addConstraint(Sketcher.Constraint("Diameter", i, 2 * r))
    sk.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, i, 3, x))
    sk.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, i, 3, y))


def normal(sk):
    return sk.Placement.Rotation.multVec(V(0, 0, 1))


def extrude(body, kind, name, sk, length, direction):
    """Pad or Pocket `length` along the global unit vector `direction`."""
    f = body.newObject("PartDesign::" + kind, name)
    f.Label = name
    f.Profile = sk
    f.Length = length
    along = normal(sk).dot(direction) > 0          # a Pad goes along the normal, a Pocket against it
    f.Reversed = (not along) if kind == "Pad" else along
    sk.Visibility = False
    return f


# ---------------------------------------------------------------------------------------------
gui = keep_gui.take(CASE)
doc = App.openDocument(CASE)
body = doc.getObject("Body")
for o in [o for o in body.Group if o.Label.startswith("Joint_")][::-1]:
    body.removeObject(o)
    doc.removeObject(o.Name)
doc.recompute()
tip = body.Tip
seat_l = PLATE_L / 2 + FIT                  # recess length from the flank
seat_w = PLATE_W + 2 * FIT
feats = []

for s in (-1, 1):
    side = "R" if s > 0 else "L"
    sx = s * (HALF_X - SCREW_IN)            # screw axis X
    x_in = s * (HALF_X - SCREW_IN - BOSS_HALF)
    # bottom boss: section in the YZ plane, padded from inside the flank wall to x_in
    y_top = FLOOR_OUT + PLATE_T + INSERT_DEPTH + BOSS_FLOOR
    z0, z1 = BOTTOM_Z + BOSS_HALF + 1.5, BOTTOM_Z - BOSS_HALF - 1.5
    y_wall = FLOOR_IN - 1.0
    sk = sketch(body, "Joint_BottomBoss_%s" % side, "YZ_Plane", s * (FLANK_IN + 0.5))
    x_s = s * (FLANK_IN + 0.5)
    z_foot = z1 - (y_top - FLOOR_IN)                           # 45 deg underside towards -Z, ending on the
    poly(sk, [(x_s, y_wall, z0), (x_s, y_top, z0), (x_s, y_top, z1),   # floor face, clear of the SATA
              (x_s, FLOOR_IN, z_foot), (x_s, y_wall, z_foot)])          # channel's 45 deg roof (Z -46.5)
    feats.append(extrude(body, "Pad", "Joint_BottomBoss_%s_Pad" % side, sk, abs(x_s - x_in), V(-s, 0, 0)))
    # back boss: footprint in the XY plane, from inside the back wall forwards
    sk = sketch(body, "Joint_BackBoss_%s" % side, "XY_Plane", BACK_IN - 0.5)
    z_s = BACK_IN - 0.5
    xa, xb = x_in, s * (FLANK_IN + 0.5)
    poly(sk, [(xa, BACK_Y - BOSS_HALF - 1.5, z_s), (xb, BACK_Y - BOSS_HALF - 1.5, z_s),
              (xb, BACK_Y + BOSS_HALF + 1.5, z_s), (xa, BACK_Y + BOSS_HALF + 1.5, z_s)])
    feats.append(extrude(body, "Pad", "Joint_BackBoss_%s_Pad" % side, sk,
                         BACK_OUT + PLATE_T + INSERT_DEPTH + BOSS_FLOOR - z_s, V(0, 0, 1)))
    # bottom recess: section in the YZ plane outside the flank, cut inwards
    x_o = s * (HALF_X + 1.0)
    sk = sketch(body, "Joint_BottomSeat_%s" % side, "YZ_Plane", x_o)
    poly(sk, [(x_o, FLOOR_OUT - 1.0, BOTTOM_Z - seat_w / 2), (x_o, FLOOR_OUT + PLATE_T, BOTTOM_Z - seat_w / 2),
              (x_o, FLOOR_OUT + PLATE_T, BOTTOM_Z + seat_w / 2), (x_o, FLOOR_OUT - 1.0, BOTTOM_Z + seat_w / 2)])
    feats.append(extrude(body, "Pocket", "Joint_BottomSeat_%s_Pocket" % side, sk, seat_l + 1.0, V(-s, 0, 0)))
    # back recess: footprint in the XY plane behind the back face, cut forwards
    sk = sketch(body, "Joint_BackSeat_%s" % side, "XY_Plane", BACK_OUT - 1.0)
    z_s = BACK_OUT - 1.0
    xa, xb = s * (HALF_X - seat_l), x_o
    poly(sk, [(xa, BACK_Y - seat_w / 2, z_s), (xb, BACK_Y - seat_w / 2, z_s),
              (xb, BACK_Y + seat_w / 2, z_s), (xa, BACK_Y + seat_w / 2, z_s)])
    feats.append(extrude(body, "Pocket", "Joint_BackSeat_%s_Pocket" % side, sk, PLATE_T + 1.0, V(0, 0, 1)))
    # insert holes from the recess floors
    sk = sketch(body, "Joint_BottomInsert_%s" % side, "XZ_Plane", 0.0)
    off = FLOOR_OUT + PLATE_T                                   # the plane must sit at Y = off
    sk.AttachmentOffset = App.Placement(V(0, 0, off * normal(sk).y), App.Rotation())
    sk.recompute()
    circle(sk, (sx, off, BOTTOM_Z), INSERT_D / 2)
    feats.append(extrude(body, "Pocket", "Joint_BottomInsert_%s_Pocket" % side, sk, INSERT_DEPTH, V(0, 1, 0)))
    sk = sketch(body, "Joint_BackInsert_%s" % side, "XY_Plane", BACK_OUT + PLATE_T)
    circle(sk, (sx, BACK_Y, BACK_OUT + PLATE_T), INSERT_D / 2)
    feats.append(extrude(body, "Pocket", "Joint_BackInsert_%s_Pocket" % side, sk, INSERT_DEPTH, V(0, 0, 1)))

body.Tip = feats[-1]
doc.recompute()
bad = [o.Label for o in body.Group if hasattr(o, "isValid") and not o.isValid()]
dof = [o.Label for o in body.Group if o.TypeId == "Sketcher::SketchObject" and o.Label.startswith("Joint_") and o.solve() != 0]
print("case: invalid", bad or "none", "dof", dof or "all 0", "valid", body.Shape.isValid(), "solids", len(body.Shape.Solids),
      "tip", body.Tip.Label, "was", tip.Label)
for f in feats:
    bb = f.AddSubShape.BoundBox
    print("  %-30s X %7.2f..%7.2f Y %6.2f..%6.2f Z %6.2f..%6.2f" % (f.Label, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
doc.save()
App.closeDocument(doc.Name)
keep_gui.put(CASE, gui)

# ---- the plate --------------------------------------------------------------------------------
plate_gui = keep_gui.take(PLATE_DOC)
pd = App.newDocument("Joint_Plate")
part = pd.addObject("App::Part", "Joint_Plate")
pb = pd.addObject("PartDesign::Body", "Plate")
pb.Label = "Joint Plate"
part.addObject(pb)
sk = sketch(pb, "Outline", "XY_Plane", 0.0)
x0, x1, y0, y1, r = -PLATE_L / 2, PLATE_L / 2, -PLATE_W / 2, PLATE_W / 2, PLATE_R
L = [sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)), False) for a, b in
     (((x0 + r, y0), (x1 - r, y0)), ((x1, y0 + r), (x1, y1 - r)), ((x1 - r, y1), (x0 + r, y1)), ((x0, y1 - r), (x0, y0 + r)))]
import math
A = [sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(c[0], c[1], 0), V(0, 0, 1), r), math.radians(a0), math.radians(a1)), False)
     for c, a0, a1 in (((x1 - r, y0 + r), -90, 0), ((x1 - r, y1 - r), 0, 90), ((x0 + r, y1 - r), 90, 180), ((x0 + r, y0 + r), 180, 270))]
C = Sketcher.Constraint
for k in range(4):
    sk.addConstraint(C("Tangent", L[k], 2, A[k], 1))
    sk.addConstraint(C("Tangent", A[k], 2, L[(k + 1) % 4], 1))
for k in (C("Horizontal", L[0]), C("Horizontal", L[2]), C("Vertical", L[1]), C("Vertical", L[3]),
          C("Equal", A[0], A[1]), C("Equal", A[0], A[2]), C("Equal", A[0], A[3]), C("Radius", A[0], r),
          C("DistanceX", A[3], 3, A[0], 3, PLATE_L - 2 * r), C("DistanceY", A[0], 3, A[1], 3, PLATE_W - 2 * r),
          C("DistanceX", -1, 1, A[3], 3, x0 + r), C("DistanceY", -1, 1, A[3], 3, y0 + r)):
    sk.addConstraint(k)
pad = pb.newObject("PartDesign::Pad", "Pad")
pad.Profile = sk
pad.Length = PLATE_T
sk.Visibility = False
hs = sketch(pb, "ScrewHoles", "XY_Plane", PLATE_T)
for x in (-SCREW_IN, SCREW_IN):
    circle(hs, (x, 0, PLATE_T), 1.7)
pd.recompute()
hole = pb.newObject("PartDesign::Hole", "Hole")
hole.Profile = hs
hole.Diameter = 3.4
hole.DepthType = "ThroughAll"
hole.Threaded = False
hole.HoleCutType = "Countersink"
hole.HoleCutDiameter = 6.5
hole.HoleCutCountersinkAngle = 90.0
hs.Visibility = False
pd.recompute()
print("plate: valid", pb.Shape.isValid(), "solids", len(pb.Shape.Solids), "vol %.1f" % pb.Shape.Volume, pb.Shape.BoundBox)
pd.saveAs(PLATE_DOC)
App.closeDocument(pd.Name)
keep_gui.put(PLATE_DOC, plate_gui)
